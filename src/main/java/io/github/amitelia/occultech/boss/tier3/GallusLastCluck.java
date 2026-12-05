package io.github.amitelia.occultech.boss.tier3;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

import javax.annotation.Nullable;

import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.entity.Chicken;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Item;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.FloorDecals;
import io.github.amitelia.occultech.boss.Mechanic;
import io.github.amitelia.occultech.boss.Prop;
import io.github.amitelia.occultech.boss.tier2.Abyss;

/**
 * Gallus's last form, the Last Cluck (docs/design.md, "Gate: Gallus"; E5 in docs/art/bosses/gallus/effects): a
 * real-size chicken jockey to catch. It never attacks; it runs.
 * <ul>
 * <li><b>The chase</b>: it runs from the fighters in loops round the arena (never out of it), doubles back past a
 * chaser now and then, and flutters off every hit.</li>
 * <li><b>Seeds</b>: held, they draw it close, but it chickens out near the lurer - one player baits, the others close
 * in; dropped, it stops to peck them, then chickens out. It grows wise for a while after each trick.</li>
 * <li><b>Eggs</b>: it drops chicken-size eggs as it runs. A splat egg bursts into a small yolk puddle that slows; a
 * hatch egg wobbles under a timer ring and hatches a dino chick that bites, unless it's broken first.</li>
 * <li><b>Caught</b>: the last hit doesn't kill it. The Rider sulks, the hen lays the golden egg, the egg cracks open in
 * a burst of gold, a single feather drifts down - and only then is the fight won (the loot follows the victory).</li>
 * </ul>
 */
final class GallusLastCluck extends Gallus.FormLogic {

    static final Mechanic BITE = Mechanic.of("GALLUS", "Dino chick bite", 26, Mechanic.Kind.ADD, false);

    private static final Color YOLK = Color.fromRGB(255, 220, 90);
    private static final Color ORANGE = Color.fromRGB(255, 150, 50);

    /** Clip lengths and moments, in ticks (session 7 clips, E5 timings). */
    private static final int POP_TICKS = 32;
    private static final int DOUBLE_BACK_TICKS = 18;
    private static final int FLUTTER_TICKS = 22;
    private static final int PECK_TICKS = 60;
    private static final int CHICKEN_OUT_TICKS = 20;
    private static final int CAUGHT_TICKS = 56;
    private static final int LAY_TICKS = 52;
    /** From the golden egg being down to it cracking open (E5: laid 1.55 s, cracks 5.82 s into the scene). */
    private static final int GOLDEN_WAITS = 64;
    private static final int GOLD_BURST = 16;
    private static final int EGG_LANDS = 12;
    private static final int HATCH_TIMER = 60;
    private static final int CHICK_HATCH = 44;
    private static final int BITE_CONTACT = 7;

    private static final double RUN = 0.27;
    private static final double TROT = 0.14;
    private static final double WANDER = 0.06;
    private static final double BOLT = 0.32;
    private static final double MAX_TURN = 16;
    private static final int EGG_EVERY = 140;
    private static final int MAX_EGGS = 3;
    private static final int MAX_CHICKS = 6;
    private static final int SEED_COOLDOWN = 400;
    private static final int LURE_COOLDOWN = 200;
    private static final double CHICK_SPEED = 0.22;

    enum State { POP, RUN, DOUBLE_BACK, FLUTTER, LURED, TO_SEEDS, PECK, CHICKEN_OUT, CAUGHT, LAY, SULK }

    private record Timed(int at, Runnable run) {}

    /** A small yolk puddle (the egg model's own): slows whoever stands in it. */
    private record Puddle(Location at, double radius, int until) {}

    private final List<Timed> timed = new ArrayList<>();
    private final List<Puddle> puddles = new ArrayList<>();
    private final List<BossFight.FightObject> hatchEggs = new ArrayList<>();
    private final List<Chick> chicks = new ArrayList<>();

    private State state = State.POP;
    private int stateStart;
    private float yaw;
    /** Which way round its loops go (1 or -1): it veers that way from straight away. */
    private int loopSide = 1;
    private int boltUntil;
    private int nextDoubleBack;
    private int nextEgg;
    private boolean nextHatch = true;
    private int lastFlutter = -100;
    private int seedReady;
    private int lureReady;
    private @Nullable Player lurer;
    private @Nullable Item seeds;
    private boolean low;
    private @Nullable String loopClip;
    private @Nullable Prop golden;

    GallusLastCluck(Gallus g) {
        super(g);
    }

    /** Loads this class: its mechanics are declared. */
    static void declare() {}

    // ---- life -------------------------------------------------------------------------------------------------------

    @Override
    void begin(boolean arrival) {
        int now = fight().elapsed();
        g.body().setGravity(true);
        yaw = g.body().getBodyYaw();
        loopSide = ThreadLocalRandom.current().nextBoolean() ? 1 : -1;
        enter(State.POP, now);
        nextEgg = now + POP_TICKS + 80;
        nextDoubleBack = now + 120;
    }

    @Override
    void resumed() {
        if (low) {
            later(10, () -> g.act("LOOK_LOW"));
        }
    }

    @Override
    void end() {
        timed.clear();
        puddles.clear();
        for (BossFight.FightObject egg : hatchEggs) {
            if (egg.isAlive()) {
                egg.remove();
            }
        }
        hatchEggs.clear();
        for (Chick c : chicks) {
            c.scatter();
        }
        chicks.clear();
    }

    @Override
    boolean hittable() {
        return state != State.CAUGHT && state != State.LAY && state != State.SULK;
    }

    @Override
    boolean free() {
        return false;     // no flinch: it flutters off hits (onHit)
    }

    @Override
    boolean calm() {
        return state == State.RUN;
    }

    @Override
    boolean readyToChange() {
        return false;     // no form after it: the last hit catches it
    }

    /** The last hit: caught. */
    @Override
    void forceLand() {
        if (state != State.CAUGHT && state != State.LAY && state != State.SULK) {
            caught();
        }
    }

    @Override
    String save() {
        return "l" + (low ? 1 : 0);
    }

    @Override
    void load(String data) {
        low = data.contains("l1");
    }

    @Override
    String stateName() {
        return state.name();
    }

    @Override
    void onAddDeath(Entity entity, @Nullable Player killer) {
        for (Iterator<Chick> it = chicks.iterator(); it.hasNext();) {
            Chick c = it.next();
            if (c.body == entity) {
                Location at = entity.getLocation();
                fx().cloud(at.clone().add(0, 0.3, 0), 5, 2, 0.3);
                fx().itemCrumbs(at.clone().add(0, 0.3, 0), 6, Material.EGG, 0.2);
                if (c.look != null) {
                    c.look.remove();
                }
                it.remove();
            }
        }
    }

    private void enter(State next, int now) {
        state = next;
        stateStart = now;
    }

    // ---- every tick -------------------------------------------------------------------------------------------------

    @Override
    void move(int now) {
        runTimed(now);
        stepChicks(now);
        stepPuddles(now);
        int t = now - stateStart;
        switch (state) {
            case POP -> {
                stand();
                if (t >= POP_TICKS) {
                    loopClip = null;
                    enter(State.RUN, now);
                }
            }
            case RUN -> run(now);
            case DOUBLE_BACK -> {
                // a quick turn on the spot, then a dash straight back past whoever was behind it
                yaw = (float) wrap(yaw + 180.0 / DOUBLE_BACK_TICKS);
                go(0.05);
                if (t >= DOUBLE_BACK_TICKS) {
                    boltUntil = now + 20;
                    loopClip = null;
                    enter(State.RUN, now);
                }
            }
            case FLUTTER -> {
                faceYaw();
                if (t >= FLUTTER_TICKS) {
                    loopClip = null;
                    boltUntil = now + 16;
                    enter(State.RUN, now);
                }
            }
            case LURED -> lured(now);
            case TO_SEEDS -> toSeeds(now);
            case PECK -> {
                stand();
                if (t > 0 && t % 12 == 6) {
                    eatOneSeed();
                }
                if (t >= PECK_TICKS) {
                    chickenOut(now);
                }
            }
            case CHICKEN_OUT -> {
                faceYaw();
                if (t >= CHICKEN_OUT_TICKS) {
                    boltUntil = now + 40;
                    loopClip = null;
                    enter(State.RUN, now);
                }
            }
            case CAUGHT, LAY, SULK -> stand();
        }
    }

    @Override
    void tick(int now) {
        if (state != State.RUN) {
            return;
        }
        if (!low && ownHealth() <= 0.3) {
            low = true;
            g.act("RUFFLED");
            later(20, () -> g.act("LOOK_LOW"));
            fx().knock(body().add(0, 0.5, 0), 14, Gallus.Form.LAST_CLUCK.feather, 2.5, 0.8);
            fx().cloud(body(), 6, 2, 0.4);
        }
        if (now >= seedReady) {
            Item dropped = droppedSeeds();
            if (dropped != null) {
                seeds = dropped;
                seedReady = now + SEED_COOLDOWN;
                loopClip = null;
                enter(State.TO_SEEDS, now);
                return;
            }
        }
        if (now >= lureReady) {
            Player p = seedHolder();
            if (p != null) {
                lurer = p;
                lureReady = now + LURE_COOLDOWN;
                loopClip = null;
                enter(State.LURED, now);
            }
        }
    }

    // ---- the chase --------------------------------------------------------------------------------------------------

    private void run(int now) {
        Location at = g.body().getLocation();
        Player nearest = null;
        double nd = Double.MAX_VALUE;
        Vector away = new Vector();
        for (Player p : near(at, 16)) {
            Vector from = at.toVector().subtract(p.getLocation().toVector()).setY(0);
            double d = Math.max(0.5, from.length());
            away.add(from.normalize().multiply(1 / (d * d)));
            if (d < nd) {
                nd = d;
                nearest = p;
            }
        }
        double speed;
        if (now < boltUntil) {
            speed = BOLT;
        } else if (nearest == null) {
            speed = WANDER;
        } else {
            speed = nd < 6 ? RUN : nd < 12 ? TROT : WANDER;
        }
        if (now >= boltUntil) {
            Vector want = away.lengthSquared() > 1e-6 ? away.normalize() : dirOf(yaw);
            // its loops: veer to one side of straight away, so a chase goes round and round
            want.rotateAroundY(Math.toRadians(35 * loopSide));
            // and never out of the arena: the centre pulls harder near the edge
            Location c = fight().center();
            Vector toCentre = c.toVector().subtract(at.toVector()).setY(0);
            double edge = toCentre.length() / Math.max(4, fight().radius());
            if (edge > 0.6 && toCentre.lengthSquared() > 1e-4) {
                want.add(toCentre.normalize().multiply((edge - 0.6) * 5));
            }
            if (nearest == null && ThreadLocalRandom.current().nextInt(40) == 0) {
                loopSide = -loopSide;
            }
            turnToward(want, MAX_TURN);
        }
        go(speed);
        loop(speed > 0.2 ? "RUN" : speed > 0.1 ? "TROT" : "IDLE");
        // doubles back past a close chaser now and then
        if (nearest != null && nd < 5 && now >= nextDoubleBack && now >= boltUntil) {
            Vector toChaser = nearest.getLocation().toVector().subtract(at.toVector()).setY(0);
            if (toChaser.lengthSquared() > 1e-4 && toChaser.normalize().dot(dirOf(yaw)) < -0.3) {
                nextDoubleBack = now + 100 + ThreadLocalRandom.current().nextInt(80);
                loopSide = -loopSide;
                g.act("DOUBLE_BACK");
                loopClip = null;
                enter(State.DOUBLE_BACK, now);
                return;
            }
        }
        // eggs dropped behind it as it runs
        if (nearest != null && nd < 12 && now >= nextEgg) {
            nextEgg = now + EGG_EVERY;
            boolean hatch = nextHatch && hatchEggs.size() < MAX_EGGS && chicks.size() < MAX_CHICKS;
            nextHatch = !nextHatch;
            dropEgg(hatch);
        }
    }

    @Override
    void onHit(Player player, double damage) {
        int now = fight().elapsed();
        if (!hittable() || state == State.POP || now - lastFlutter < 8) {
            return;
        }
        lastFlutter = now;
        // flutters off: a hop away from the hitter, a burst of feathers from the puff, a puff where it lands
        Vector off = g.body().getLocation().toVector().subtract(player.getLocation().toVector()).setY(0);
        if (off.lengthSquared() < 1e-4) {
            off = dirOf(yaw);
        }
        off.normalize();
        yaw = (float) Math.toDegrees(Math.atan2(-off.getX(), off.getZ()));
        g.body().setVelocity(off.clone().multiply(0.75).setY(0.5));
        g.act("FLUTTER");
        loopClip = null;
        fx().knock(body().add(0, 0.6, 0), 8, Gallus.Form.LAST_CLUCK.feather, 2.5, 0.8);
        later(14, () -> fx().cloud(floor(g.body().getLocation()).add(0, 0.2, 0), 4, 1.5, 0.3));
        if (state == State.PECK || state == State.TO_SEEDS || state == State.LURED) {
            lurer = null;
            seeds = null;
        }
        enter(State.FLUTTER, now);
    }

    // ---- seeds ------------------------------------------------------------------------------------------------------

    /** Drawn to a lurer holding seeds; near them, it chickens out. */
    private void lured(int now) {
        Player p = lurer;
        if (p == null || !p.isValid() || !fight().inArena(p) || !holdsSeeds(p) || now - stateStart > 200) {
            lurer = null;
            loopClip = null;
            enter(State.RUN, now);
            return;
        }
        Location at = g.body().getLocation();
        Vector to = p.getLocation().toVector().subtract(at.toVector()).setY(0);
        turnToward(to, MAX_TURN);
        go(TROT);
        loop("TROT");
        if (to.length() <= 3) {
            lurer = null;
            chickenOut(now);
        }
    }

    private void toSeeds(int now) {
        Item item = seeds;
        if (item == null || !item.isValid() || now - stateStart > 160) {
            seeds = null;
            loopClip = null;
            enter(State.RUN, now);
            return;
        }
        Location at = g.body().getLocation();
        Vector to = item.getLocation().toVector().subtract(at.toVector()).setY(0);
        turnToward(to, MAX_TURN);
        if (to.length() <= 1.0) {
            g.act("PECK");
            loopClip = "PECK";
            enter(State.PECK, now);
            return;
        }
        go(TROT);
        loop("TROT");
    }

    private void eatOneSeed() {
        Location at = g.body().getLocation();
        for (Entity e : at.getWorld().getNearbyEntities(at, 2.5, 2, 2.5, e -> e instanceof Item i && GallusAncestor.isSeed(i.getItemStack()))) {
            Item item = (Item) e;
            var stack = item.getItemStack();
            if (stack.getAmount() > 1) {
                stack.setAmount(stack.getAmount() - 1);
                item.setItemStack(stack);
            } else {
                item.remove();
            }
            Gallus.sound(at, "block.grass.hit", 0.4F, 1.6F);
            return;
        }
    }

    private void chickenOut(int now) {
        g.act("CHICKEN_OUT");
        loopClip = null;
        Location at = g.body().getLocation();
        Player p = fight().nearestPlayer(at);
        Vector off = p == null ? dirOf(yaw).multiply(-1) : at.toVector().subtract(p.getLocation().toVector()).setY(0);
        if (off.lengthSquared() < 1e-4) {
            off = dirOf(yaw);
        }
        off.normalize();
        yaw = (float) Math.toDegrees(Math.atan2(-off.getX(), off.getZ()));
        g.body().setVelocity(off.multiply(0.5).setY(0.4));
        fx().knock(body().add(0, 0.5, 0), 3, Gallus.Form.LAST_CLUCK.feather, 2.0, 0.8);
        fx().cloud(body(), 4, 1.5, 0.3);
        enter(State.CHICKEN_OUT, now);
    }

    private @Nullable Item droppedSeeds() {
        Location c = fight().center();
        double r = fight().radius();
        for (Entity e : c.getWorld().getNearbyEntities(c, r, 8, r, e -> e instanceof Item i && i.isValid() && GallusAncestor.isSeed(i.getItemStack()))) {
            return (Item) e;
        }
        return null;
    }

    private @Nullable Player seedHolder() {
        Location at = g.body().getLocation();
        for (Player p : near(at, 14)) {
            if (holdsSeeds(p)) {
                return p;
            }
        }
        return null;
    }

    private static boolean holdsSeeds(Player p) {
        return GallusAncestor.isSeed(p.getInventory().getItemInMainHand()) || GallusAncestor.isSeed(p.getInventory().getItemInOffHand());
    }

    // ---- eggs -------------------------------------------------------------------------------------------------------

    /** Drops an egg behind it: a hatch egg (a timer, then a chick) or a splat egg (a small yolk puddle). */
    void dropEgg(boolean hatch) {
        Location spot = floor(g.body().getLocation().add(dirOf(yaw).multiply(-0.6)));
        if (hatch) {
            layHatchEgg(spot);
        } else {
            laySplatEgg(spot);
        }
    }

    private void laySplatEgg(Location at) {
        Prop egg = fight().prop("occultech_gallus_egg", at);
        if (egg != null) {
            egg.animate("land");
        }
        later(EGG_LANDS, () -> {
            if (egg != null) {
                egg.animate("splat");
            }
            later(2, () -> {
                if (egg != null) {
                    egg.hidePart("splat");
                    egg.showPart("burst");
                    egg.showPart("yolk");
                }
                fx().itemCrumbs(at.clone().add(0, 0.3, 0), 10, Material.EGG, 0.25);
                fx().cloud(at.clone().add(0, 0.2, 0), 3, 1.5, 0.3);
                FloorDecals.splash(fight(), at, 0.9, YOLK);
                Gallus.sound(at, "entity.turtle.egg_break", 1F, 1.2F);
                puddles.add(new Puddle(at, 0.75, fight().elapsed() + 160));
            });
            later(11, () -> {
                if (egg != null) {
                    egg.hidePart("burst");
                }
                Gallus.sound(at, "block.honey_block.slide", 0.7F, 1.2F);
            });
            later(160, () -> {
                if (egg != null) {
                    egg.remove();
                }
            });
        });
    }

    private void layHatchEgg(Location at) {
        BossFight.FightObject[] egg = new BossFight.FightObject[1];
        egg[0] = fight().spawnObject(at, "occultech_gallus_egg", Material.EGG, 0.6F, 0.5F, 0.75F, 1, () -> smashed(at)).quiet();
        egg[0].hidePart("splat");
        egg[0].showPart("hatch");
        egg[0].animate("land");
        hatchEggs.add(egg[0]);
        later(EGG_LANDS, () -> {
            if (!egg[0].isAlive()) {
                return;
            }
            egg[0].animate("wobble");
            // the hatch timer the fighters read: full as the chick comes out
            fight().telegraph(at, 1, HATCH_TIMER, ORANGE, FloorDecals.Mark.DANGER);
        });
        int[] bouts = { 18, 38, 58 };
        for (int k = 0; k < bouts.length; k++) {
            int chips = 3 + 3 * k;
            later(EGG_LANDS + bouts[k] - 12, () -> {
                if (egg[0].isAlive()) {
                    fx().itemCrumbs(at.clone().add(0, 0.5, 0), chips, Material.EGG, 0.15);
                    Gallus.sound(at, "block.sniffer_egg.crack", 0.8F, 1.4F);
                }
            });
        }
        later(EGG_LANDS + HATCH_TIMER, () -> {
            if (!egg[0].isAlive()) {
                return;
            }
            egg[0].remove();
            hatchEggs.remove(egg[0]);
            hatch(at);
        });
    }

    private void smashed(Location at) {
        at.getWorld().spawnParticle(Particle.CRIT, at.clone().add(0, 0.4, 0), 10, 0.2, 0.2, 0.2, 0.2);
        fx().itemCrumbs(at.clone().add(0, 0.4, 0), 12, Material.EGG, 0.2);
        fx().cloud(at.clone().add(0, 0.3, 0), 3, 1.5, 0.3);
        Gallus.sound(at, "entity.zombie.destroy_egg", 1F, 1.1F);
    }

    /** The egg cracks and a dino chick comes out wearing the top of the shell; it bites, in a pack. */
    private void hatch(Location at) {
        fx().itemCrumbs(at.clone().add(0, 0.4, 0), 12, Material.EGG, 0.25);
        fx().cloud(at.clone().add(0, 0.3, 0), 4, 1.5, 0.3);
        Gallus.sound(at, "entity.turtle.egg_hatch", 1F, 1.2F);
        Location spot = at.clone();
        spot.setYaw(ThreadLocalRandom.current().nextFloat() * 360);
        Chicken chick = fight().spawnAdd(Chicken.class, spot, c -> {
            Abyss.puppet(c);
            c.setGravity(true);
            c.setBaby();
            c.setAgeLock(true);
            c.setEggLayTime(Integer.MAX_VALUE);
            c.setSilent(true);
            BossFight.setAttribute(c, Attribute.MAX_HEALTH, 12);
            c.setHealth(12);
        });
        if (chick == null) {
            return;     // the fight's add cap
        }
        Prop look = fight().wearModel("occultech_gallus_chick", chick, null);
        Chick c = new Chick(chick, look, fight().elapsed());
        chicks.add(c);
        if (look != null) {
            look.showPart("shell_hat");
            look.animate("hatch");
        }
        later(4, () -> Gallus.sound(at, "entity.baby_chicken.ambient", 1F, 1F));
        later(CHICK_HATCH, () -> {
            if (c.look != null) {
                c.look.hidePart("shell_hat");
                c.look.animate("run");
            }
            ThreadLocalRandom r = ThreadLocalRandom.current();
            fx().cloud(at.clone().add(r.nextGaussian() * 0.4, 0.2, r.nextGaussian() * 0.4), 2, 1, 0.2);
        });
    }

    /** A dino chick: runs at the nearest fighter in a pack and bites. */
    private final class Chick {
        final LivingEntity body;
        final @Nullable Prop look;
        final int born;
        int nextBite;
        int biteAt = -1;
        @Nullable Player biting;

        Chick(LivingEntity body, @Nullable Prop look, int born) {
            this.body = body;
            this.look = look;
            this.born = born;
        }

        void step(int now) {
            if (now - born < CHICK_HATCH) {
                body.setVelocity(new Vector(0, Math.min(0, body.getVelocity().getY()), 0));
                return;
            }
            if (biteAt >= 0 && now >= biteAt) {
                biteAt = -1;
                Player p = biting;
                if (p != null && p.isValid() && p.getLocation().distance(body.getLocation()) <= 1.9) {
                    fight().hit(p, BITE, body);
                }
            }
            if (biteAt < 0 && now == nextBite - 5 && look != null) {
                look.animate("run");
            }
            Player target = fight().nearestPlayer(body.getLocation());
            if (target == null) {
                body.setVelocity(new Vector(0, Math.min(0, body.getVelocity().getY()), 0));
                return;
            }
            double d = target.getLocation().distance(body.getLocation());
            if (d <= 1.5 && now >= nextBite) {
                nextBite = now + 20;
                biteAt = now + BITE_CONTACT;
                biting = target;
                if (look != null) {
                    look.animate("bite");
                }
            }
            // a pack: each keeps a little apart from the others as it runs in
            Location aim = target.getLocation().clone();
            for (Chick o : chicks) {
                if (o != this && o.body.isValid() && o.body.getLocation().distanceSquared(body.getLocation()) < 1.0) {
                    aim.add(body.getLocation().toVector().subtract(o.body.getLocation().toVector()).setY(0).multiply(1.5));
                }
            }
            Abyss.walk(body, aim, CHICK_SPEED, 1.0);
        }

        /** Runs off and goes (the hen was caught, or the fight ends). */
        void scatter() {
            if (body.isValid()) {
                Location at = body.getLocation();
                fx().cloud(at.clone().add(0, 0.3, 0), 4, 1.5, 0.3);
                body.remove();
            }
            if (look != null) {
                look.remove();
            }
        }
    }

    private void stepChicks(int now) {
        chicks.removeIf(c -> !c.body.isValid() || c.body.isDead());
        for (Chick c : List.copyOf(chicks)) {
            c.step(now);
        }
    }

    private void stepPuddles(int now) {
        puddles.removeIf(p -> now >= p.until());
        if (now % 20 != 0 || puddles.isEmpty()) {
            return;
        }
        for (Puddle p : puddles) {
            for (Player player : near(p.at(), p.radius() + 1)) {
                Location l = player.getLocation();
                double dx = l.getX() - p.at().getX();
                double dz = l.getZ() - p.at().getZ();
                if (dx * dx + dz * dz <= p.radius() * p.radius() && Math.abs(l.getY() - p.at().getY()) < 1.5) {
                    player.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 30, 2, false, false, true));
                }
            }
        }
    }

    int liveChicks() {
        chicks.removeIf(c -> !c.body.isValid() || c.body.isDead());
        return chicks.size();
    }

    // ---- caught -----------------------------------------------------------------------------------------------------

    /** Caught: the Rider sulks, the hen lays the golden egg, the egg cracks open, a feather drifts down; then the win. */
    private void caught() {
        int now = fight().elapsed();
        enter(State.CAUGHT, now);
        loopClip = null;
        lurer = null;
        seeds = null;
        g.act("CAUGHT");
        g.voice("death", 1F);
        for (Chick c : chicks) {
            c.scatter();
        }
        chicks.clear();
        for (BossFight.FightObject egg : hatchEggs) {
            if (egg.isAlive()) {
                egg.remove();
            }
        }
        hatchEggs.clear();
        fight().broadcast("&6Caught! &fGallus, the Last Cluck, gives up - and lays one last egg...");
        later(CAUGHT_TICKS, () -> {
            enter(State.LAY, fight().elapsed());
            g.act("LAY_GOLDEN");
        });
        later(CAUGHT_TICKS + LAY_TICKS, this::goldenEgg);
    }

    private void goldenEgg() {
        enter(State.SULK, fight().elapsed());
        Location at = floor(g.point(GallusRig.LAST_CLUCK_GOLDEN_EGG));
        // the jockey's own golden egg goes, the egg model takes its place
        g.act("LOOK_RESET");
        if (low) {
            g.act("LOOK_LOW");
        }
        g.act("SULK");
        golden = fight().prop("occultech_gallus_egg", at);
        if (golden != null) {
            golden.hidePart("splat");
            golden.showPart("golden");
            golden.animate("golden_idle");
        }
        Location glint = at.clone().add(0, 0.4, 0);
        for (int k = 0; k < GOLDEN_WAITS; k += 3) {
            int tick = k;
            later(k, () -> {
                glint.getWorld().spawnParticle(Particle.WAX_ON, glint, 2, 0.3, 0.3, 0.3, 0);
                if (tick % 24 == 0) {
                    Gallus.sound(glint, "item.honeycomb.wax_on", 0.5F, 1.4F);
                }
            });
        }
        later(GOLDEN_WAITS, () -> {
            if (golden != null) {
                golden.animate("crack_open");
            }
            Gallus.sound(glint, "entity.turtle.egg_break", 1F, 1.1F);
        });
        later(GOLDEN_WAITS + GOLD_BURST, () -> {
            if (golden != null) {
                golden.hidePart("golden");
                golden.showPart("gold_burst");
            }
            ThreadLocalRandom r = ThreadLocalRandom.current();
            for (int i = 0; i < 9; i++) {
                double a = Math.PI * 2 * i / 9 + r.nextDouble() * 0.4;
                Vector v = new Vector(Math.cos(a) * (1.5 + r.nextDouble()), 4 + r.nextDouble() * 2, Math.sin(a) * (1.5 + r.nextDouble()));
                fx().throwItem(Material.GOLD_NUGGET, glint.clone(), v, 0.3, null, null);
            }
            glint.getWorld().spawnParticle(Particle.WAX_ON, glint, 14, 0.5, 0.5, 0.5, 0);
            fx().cloud(glint, 3, 1.5, 0.3);
            Gallus.sound(glint, "block.amethyst_block.chime", 1F, 1.2F);
            for (int i = 0; i < 3; i++) {
                later(1 + 2 * i, () -> Gallus.sound(glint, "entity.experience_orb.pickup", 1F, 0.9F));
            }
            // the last feather
            fx().feather(glint.clone().add(0, 3.5, 0), new Vector(0.2, -0.3, 0.1), Gallus.Form.LAST_CLUCK.feather, 0.8);
        });
        later(GOLDEN_WAITS + GOLD_BURST + 40, () -> {
            // the win: the loot follows the victory
            g.body().setHealth(0);
        });
    }

    // ---- moving the carrier -----------------------------------------------------------------------------------------

    /** Runs along its yaw at {@code speed} (blocks a tick), keeping the fall, hopping single blocks. */
    private void go(double speed) {
        LivingEntity body = g.body();
        Vector v = dirOf(yaw).multiply(speed);
        v.setY(body.getVelocity().getY());
        Location ahead = body.getLocation().add(dirOf(yaw).multiply(0.6));
        if (speed > 0.01 && body.isOnGround() && !ahead.getBlock().isPassable() && ahead.getBlock().getRelative(0, 1, 0).isPassable()) {
            v.setY(0.42);
        }
        body.setVelocity(v);
        faceYaw();
    }

    private void stand() {
        g.body().setVelocity(new Vector(0, Math.min(0, g.body().getVelocity().getY()), 0));
        faceYaw();
    }

    private void turnToward(Vector want, double maxTurn) {
        if (want.lengthSquared() < 1e-6) {
            return;
        }
        double target = Math.toDegrees(Math.atan2(-want.getX(), want.getZ()));
        double diff = wrap(target - yaw);
        yaw = (float) wrap(yaw + Math.max(-maxTurn, Math.min(maxTurn, diff)));
    }

    private void loop(String clip) {
        if (!clip.equals(loopClip)) {
            loopClip = clip;
            g.act(clip);
        }
    }

    private void faceYaw() {
        g.body().setBodyYaw(yaw);
        g.body().setRotation(yaw, 0F);
    }

    private static Vector dirOf(float yaw) {
        double r = Math.toRadians(yaw);
        return new Vector(-Math.sin(r), 0, Math.cos(r));
    }

    private Location body() {
        return g.point(GallusRig.LAST_CLUCK_BODY);
    }

    private double ownHealth() {
        AttributeInstance max = g.body().getAttribute(Attribute.MAX_HEALTH);
        return max == null ? 1 : g.body().getHealth() / max.getValue();
    }

    private static double wrap(double degrees) {
        double d = degrees % 360;
        if (d > 180) {
            d -= 360;
        } else if (d < -180) {
            d += 360;
        }
        return d;
    }

    private void runTimed(int now) {
        if (timed.isEmpty()) {
            return;
        }
        List<Timed> due = new ArrayList<>();
        for (Iterator<Timed> it = timed.iterator(); it.hasNext();) {
            Timed t = it.next();
            if (t.at() <= now) {
                due.add(t);
                it.remove();
            }
        }
        for (Timed t : due) {
            if (g.body() != null && g.body().isValid()) {
                t.run().run();
            }
        }
    }

    private void later(int ticks, Runnable run) {
        timed.add(new Timed(fight().elapsed() + ticks, run));
    }

    private BossFight fight() {
        return g.fight();
    }

    private GallusFx fx() {
        return g.fx();
    }

    private List<Player> near(Location at, double radius) {
        List<Player> out = new ArrayList<>();
        for (Player p : at.getWorld().getNearbyPlayers(at, radius)) {
            if (fight().inArena(p) && !p.isDead()) {
                out.add(p);
            }
        }
        return out;
    }

    private static Location floor(Location at) {
        Location out = at.clone();
        out.setY(Gallus.floorY(at));
        return out;
    }
}
