package io.github.amitelia.occultech.boss.tier3;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

import javax.annotation.Nullable;

import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.entity.Player;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.FloorDecals;
import io.github.amitelia.occultech.boss.Mechanic;
import io.github.amitelia.occultech.boss.tier2.Abyss;

/**
 * Gallus's third form, the Broiler (docs/design.md, "Gate: Gallus"; E4 in docs/art/bosses/gallus/effects): a giant,
 * plump modern chicken, too fat to fly, with the rodeo Rider. It waddles after the fighters and:
 * <ul>
 * <li><b>belly-flops</b>: flaps, hops and lands on its belly - a squash under it and two shockwaves to jump;</li>
 * <li><b>charges</b> down a marked lane; a charge that ends in a wall leaves it winded;</li>
 * <li><b>slaps</b> with its right wing over a marked arc;</li>
 * <li><b>lays splat eggs</b>: break one before it bursts, or it leaves a yolk puddle that slows.</li>
 * </ul>
 * Every other belly-flop leaves it winded too: it sits down hard, stars circle its head (the damage window), and it
 * gets up. Everything lands with weight: wide waves, dust, feathers.
 */
final class GallusBroiler extends Gallus.FormLogic {

    static final Mechanic FLOP = Mechanic.of("GALLUS", "Belly flop", 54, Mechanic.Kind.AREA, true);
    static final Mechanic FLOP_WAVE = Mechanic.of("GALLUS", "Belly flop shockwave", 44, Mechanic.Kind.AREA, true);
    static final Mechanic CHARGE = Mechanic.of("GALLUS", "Charge", 48, Mechanic.Kind.MELEE, true);
    static final Mechanic SLAP = Mechanic.of("GALLUS", "Wing slap", 46, Mechanic.Kind.MELEE, true);

    private static final Color ORANGE = Color.fromRGB(255, 150, 50);
    private static final Color RED = Color.fromRGB(255, 90, 60);
    private static final Color YELLOW = Color.fromRGB(255, 200, 60);
    private static final Color YOLK = Color.fromRGB(255, 220, 90);
    private static final Color DIRT = Color.fromRGB(150, 110, 80);
    private static final Color PALE = Color.fromRGB(235, 225, 200);
    private static final Color GREY = Color.fromRGB(170, 170, 170);

    /** Clip lengths and moments, in ticks (session 7 clips, E4 timings). */
    private static final int FLOP_TICKS = 56;
    private static final int FLOP_JUMP = 18;
    private static final int FLOP_SPLAT = 30;
    private static final int FLOP_SECOND = 36;
    private static final int SLAP_TICKS = 38;
    private static final int SLAP_FROM = 19;
    private static final int CHARGE_SETS_OFF = 16;
    private static final int CHARGE_RUN = 36;
    private static final double CHARGE_SPEED = 0.45;
    private static final int LAY_TICKS = 60;
    private static final int[] PUSHES = { 20, 27, 34 };
    private static final int EGG_LANDS = 40;
    private static final int WINDED_TICKS = 40;
    private static final int WINDED_DROP = 20;
    private static final int DAZED_TICKS = 100;
    private static final int GET_UP_TICKS = 38;

    private static final int GAP = 30;
    private static final int LOW_GAP = 22;
    private static final double WADDLE_SPEED = 0.1;
    private static final double KEEP = 4;
    private static final int EGG_EVERY = 240;
    private static final int MAX_EGGS = 3;
    /** A splat egg bursts this long after it's down, unless broken first. */
    private static final int SPLAT_AFTER = 40;
    private static final float EGG_SIZE = 1.9F;

    private enum Attack { FLOP, CHARGE, SLAP, LAY_EGG }

    private record Timed(int at, Runnable run) {}

    private final List<Timed> timed = new ArrayList<>();
    private final List<Wave> waves = new ArrayList<>();
    private final List<BossFight.FightObject> eggs = new ArrayList<>();

    private int nextAttack;
    private int nextEgg;
    private Attack last;
    private float lockedYaw;
    private int flops;
    private boolean low;
    /** The charge under way: from when it runs, and who it has hit. */
    private int chargeFrom = -1;
    private int chargeStuck;
    private @Nullable Set<UUID> charged;
    private @Nullable Location chargeLast;
    private String state = "WADDLE";
    private @Nullable GallusFx.Orbit stars;

    GallusBroiler(Gallus g) {
        super(g);
    }

    /** Loads this class: its mechanics are declared. */
    static void declare() {}

    // ---- life -------------------------------------------------------------------------------------------------------

    @Override
    void begin(boolean arrival) {
        int now = fight().elapsed();
        g.body().setGravity(true);
        lockedYaw = g.body().getBodyYaw();
        nextAttack = now + 50;
        nextEgg = now + 120;
    }

    @Override
    void end() {
        timed.clear();
        waves.clear();
        endStars();
        chargeFrom = -1;
        for (BossFight.FightObject egg : eggs) {
            if (egg.isAlive()) {
                egg.remove();
            }
        }
        eggs.clear();
    }

    @Override
    void resumed() {
        if (low) {
            later(10, () -> g.act("LOOK_LOW"));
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
        return state;
    }

    // ---- every tick -------------------------------------------------------------------------------------------------

    @Override
    void move(int now) {
        runTimed(now);
        stepWaves(now);
        if (chargeFrom >= 0) {
            charging(now);
            return;
        }
        if (!free()) {
            g.body().setVelocity(new Vector(0, Math.min(0, g.body().getVelocity().getY()), 0));
            g.body().setBodyYaw(lockedYaw);
            g.body().setRotation(lockedYaw, 0F);
            return;
        }
        state = "WADDLE";
        Player target = fight().nearestPlayer(g.body().getLocation());
        if (target == null) {
            g.body().setVelocity(new Vector(0, Math.min(0, g.body().getVelocity().getY()), 0));
            return;
        }
        Abyss.walk(g.body(), target.getLocation(), WADDLE_SPEED, KEEP);
        g.face(flat(target.getLocation()));
    }

    @Override
    void tick(int now) {
        eggs.removeIf(e -> !e.isAlive());
        if (!free() || chargeFrom >= 0) {
            return;
        }
        if (!low && ownHealth() <= 0.3) {
            // E4's shake: it throws its loose feathers out in a ring (the clip carries the sounds), then looks ruffled
            low = true;
            lockedYaw = g.body().getBodyYaw();
            g.act("FEATHERS_LOST");
            busyFor(20);
            later(5, () -> {
                g.fx().shed(g.point(GallusRig.BROILER_CHEST), 14, Gallus.Form.BROILER.feather, 3.5, 3.0, 2.5);
                fx().cloud(g.point(GallusRig.BROILER_CHEST), 6, 2, 0.4);
            });
            later(20, () -> g.act("LOOK_LOW"));
            return;
        }
        if (now < nextAttack) {
            return;
        }
        Attack attack = choose(now);
        if (attack != null) {
            start(attack, now);
        }
    }

    private @Nullable Attack choose(int now) {
        Location at = g.body().getLocation();
        Player target = fight().nearestPlayer(at);
        if (target == null) {
            return null;
        }
        if (now >= nextEgg && eggs.size() < MAX_EGGS && last != Attack.LAY_EGG) {
            return Attack.LAY_EGG;
        }
        Vector ahead = g.ahead();
        Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
        int close = 0;
        boolean onRight = false;
        for (Player p : near(at, 10)) {
            Vector to = flat(p.getLocation());
            double d = to.length();
            if (d <= 7) {
                close++;
            }
            if (d <= 8.5 && d > 0.5 && to.normalize().dot(right) > 0.5) {
                onRight = true;
            }
        }
        double d = flat(target.getLocation()).length();
        if (onRight && last != Attack.SLAP) {
            return Attack.SLAP;
        }
        if ((close >= 2 || d <= 5) && last != Attack.FLOP) {
            return Attack.FLOP;
        }
        if (d >= 7 && d <= 16 && last != Attack.CHARGE) {
            return Attack.CHARGE;
        }
        if (d <= 6) {
            return last == Attack.FLOP ? Attack.SLAP : Attack.FLOP;
        }
        return null;   // waddle closer
    }

    private void start(Attack attack, int now) {
        last = attack;
        lockedYaw = g.body().getBodyYaw();
        state = attack.name();
        int ticks = switch (attack) {
            case FLOP -> flop();
            case CHARGE -> charge();
            case SLAP -> slap();
            case LAY_EGG -> layEgg(now);
        };
        busyFor(ticks);
        nextAttack = now + ticks + (low ? LOW_GAP : GAP);
    }

    // ---- the attacks ------------------------------------------------------------------------------------------------

    /** Flaps, hops and belly-flops: a squash under it, then two shockwaves to jump. Every other one winds it. */
    private int flop() {
        g.act("BELLY_FLOP");
        flops++;
        Location belly = floor(g.point(GallusRig.BROILER_FLOP));
        fight().telegraph(belly, 7, FLOP_SPLAT, ORANGE, FloorDecals.Mark.SLAM);
        later(FLOP_JUMP, () -> {
            fx().cloud(floor(g.body().getLocation()).add(0, 0.2, 0), 12, 4, 0.1);
        });
        later(FLOP_SPLAT, () -> {
            Set<UUID> squashed = new HashSet<>();
            for (Player p : near(belly, 8)) {
                if (flatDistance(p.getLocation(), belly) <= 7 && Math.abs(p.getLocation().getY() - belly.getY()) < 2.5) {
                    hit(p, FLOP);
                    p.setVelocity(flatFrom(belly, p.getLocation()).multiply(0.5).setY(0.45));
                    squashed.add(p.getUniqueId());
                }
            }
            ThreadLocalRandom r = ThreadLocalRandom.current();
            for (int i = 0; i < 4; i++) {
                double a = Math.PI / 2 * i + r.nextDouble() * 0.5;
                Location puff = belly.clone().add(Math.cos(a) * 2.2, 0.6, Math.sin(a) * 2.2);
                puff.getWorld().spawnParticle(Particle.EXPLOSION, puff, 1, 0, 0, 0, 0);
            }
            FloorDecals.splash(fight(), belly, 5, DIRT);
            fx().cloud(belly.clone().add(0, 0.2, 0), 26, 8, 0.12);
            fx().crumbs(belly.clone().add(0, 0.2, 0), 30, ground(belly), 2.2);
            FloorDecals.wave(fight(), belly, 3, 15, 20, ORANGE);
            waves.add(new Wave(belly, fight().elapsed(), 3, 15, 20, squashed));
            fx().knock(g.point(GallusRig.BROILER_CHEST), 8, Gallus.Form.BROILER.feather, 4.0, 2.5);
        });
        later(FLOP_SECOND, () -> {
            FloorDecals.wave(fight(), belly, 3, 11, 16, ORANGE);
            waves.add(new Wave(belly, fight().elapsed(), 3, 11, 16, new HashSet<>()));
        });
        if (flops % 2 == 0) {
            later(FLOP_TICKS, this::winded);
            return FLOP_TICKS + WINDED_TICKS + DAZED_TICKS + GET_UP_TICKS;
        }
        return FLOP_TICKS;
    }

    /** A war cry, then a run down a marked lane at 9 blocks a second; a wall stops it and winds it. */
    private int charge() {
        g.act("CHARGE");
        Vector ahead = g.ahead();
        Location origin = floor(g.body().getLocation().add(ahead.clone().multiply(1.5)));
        FloorDecals.lane(fight(), origin, ahead, 16, 5, CHARGE_SETS_OFF, RED, CHARGE_RUN);
        later(CHARGE_SETS_OFF, () -> {
            chargeFrom = fight().elapsed();
            chargeStuck = 0;
            charged = new HashSet<>();
            chargeLast = g.body().getLocation();
        });
        return CHARGE_SETS_OFF + CHARGE_RUN;
    }

    private void charging(int now) {
        int t = now - chargeFrom;
        Location at = g.body().getLocation();
        Vector ahead = g.ahead();
        Vector v = ahead.clone().multiply(CHARGE_SPEED);
        v.setY(Math.min(0, g.body().getVelocity().getY()));
        g.body().setVelocity(v);
        g.body().setBodyYaw(lockedYaw);
        g.body().setRotation(lockedYaw, 0F);
        if (t % 7 == 0) {
            // a footfall: dust and grit under it, and the weight of it
            Location foot = floor(at).add(0, 0.2, 0);
            fx().cloud(foot, 4, 2.5, 0.2);
            fx().crumbs(foot, 4, ground(foot), 0.6);
            Gallus.sound(foot, "entity.ravager.step", 1.5F, 0.6F);
        }
        if (t % 12 == 6) {
            fx().knock(g.point(GallusRig.BROILER_CHEST), 1, Gallus.Form.BROILER.feather, 2.5, 2.0);
        }
        Location front = at.clone().add(ahead.clone().multiply(1.8));
        for (Player p : near(front, 4)) {
            if (charged != null && !charged.contains(p.getUniqueId()) && flatDistance(p.getLocation(), front) <= 2.4
                && Math.abs(p.getLocation().getY() - at.getY()) < 3) {
                charged.add(p.getUniqueId());
                hit(p, CHARGE);
                p.setVelocity(ahead.clone().multiply(1.2).setY(0.55));
                Gallus.sound(p.getLocation(), "entity.goat.ram_impact", 2F, 0.6F);
            }
        }
        // stuck against something: a wall stops the run and winds it
        if (chargeLast != null && t > 3) {
            double moved = flatDistance(at, chargeLast);
            chargeStuck = moved < 0.08 ? chargeStuck + 1 : 0;
        }
        chargeLast = at;
        if (chargeStuck >= 3) {
            chargeFrom = -1;
            Gallus.sound(at, "entity.goat.ram_impact", 2F, 0.5F);
            fx().cloud(at.clone().add(ahead.clone().multiply(1.5)).add(0, 1, 0), 10, 4, 0.3);
            busyUntil = fight().elapsed();
            winded();
            int ticks = WINDED_TICKS + DAZED_TICKS + GET_UP_TICKS;
            busyFor(ticks);
            nextAttack = fight().elapsed() + ticks + GAP;
            return;
        }
        if (t >= CHARGE_RUN) {
            chargeFrom = -1;
            g.act("IDLE");
        }
    }

    /** A swat of the right wing over a marked arc on its right. */
    private int slap() {
        g.act("SLAP");
        Vector ahead = g.ahead();
        Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
        Location origin = floor(g.body().getLocation());
        FloorDecals.sector(fight(), origin, right, 9, 120, SLAP_FROM + 1, YELLOW, 3);
        Set<UUID> struck = new HashSet<>();
        for (int i = 0; i < GallusRig.BROILER_SLAP.length; i++) {
            double[] tipPoint = GallusRig.BROILER_SLAP[i];
            boolean middle = i == GallusRig.BROILER_SLAP.length / 2;
            later(SLAP_FROM + i, () -> {
                Location tip = g.point(tipPoint);
                tip.getWorld().spawnParticle(Particle.SWEEP_ATTACK, tip, 2, 0.5, 0.3, 0.5, 0);
                Location under = floor(tip).add(0, 0.3, 0);
                Vector out = right.clone().add(ahead.clone().multiply(0.4));
                for (int k = 0; k < 3; k++) {
                    under.getWorld().spawnParticle(Particle.CLOUD, under, 0, out.getX(), 0.1, out.getZ(), 0.35);
                }
                for (Player p : near(origin, 10)) {
                    if (!struck.contains(p.getUniqueId()) && inSector(p.getLocation(), origin, right, 9, 120)) {
                        struck.add(p.getUniqueId());
                        hit(p, SLAP);
                        p.setVelocity(right.clone().multiply(1.3).setY(0.45));
                    }
                }
                if (middle) {
                    fx().knock(tip, 4, Gallus.Form.BROILER.feather, 3.5, 2.0);
                }
            });
        }
        return SLAP_TICKS;
    }

    /** Three pushes, the plop, and a splat egg sits behind it: break it before it bursts into a yolk puddle. */
    private int layEgg(int now) {
        g.act("LAY_EGG");
        nextEgg = now + EGG_EVERY;
        for (int k : PUSHES) {
            later(k, () -> {
                Location rump = g.point(GallusRig.BROILER_EGG).add(0, 1.6, 0);
                fx().cloud(floor(rump).add(0, 0.2, 0), 3, 1.5, 0.2);
                fx().knock(rump, 1, Gallus.Form.BROILER.feather, 2.0, 2.0);
            });
        }
        later(EGG_LANDS, () -> {
            Location egg = floor(g.point(GallusRig.BROILER_EGG));
            egg.getWorld().spawnParticle(Particle.EXPLOSION, egg.clone().add(0, 0.4, 0), 1, 0, 0, 0, 0);
            for (int i = 0; i < 10; i++) {
                double a = Math.PI * 2 * i / 10;
                Location p = egg.clone().add(Math.cos(a) * 0.8, 0.2, Math.sin(a) * 0.8);
                p.getWorld().spawnParticle(Particle.CLOUD, p, 0, Math.cos(a), 0.05, Math.sin(a), 0.2);
            }
            fx().crumbs(egg.clone().add(0, 0.2, 0), 8, ground(egg), 0.6);
            FloorDecals.splash(fight(), egg, 1.1, PALE);
        });
        later(LAY_TICKS, () -> {
            // the clip's own egg goes and a breakable one takes its place: one hit, a vanilla egg at the laid egg's size
            Location spot = floor(g.point(GallusRig.BROILER_EGG));
            g.act("LOOK_RESET");
            if (low) {
                g.act("LOOK_LOW");
            }
            BossFight.FightObject[] egg = new BossFight.FightObject[1];
            egg[0] = fight().spawnObject(spot, Material.EGG, EGG_SIZE, 1, () -> smashed(spot)).quiet();
            eggs.add(egg[0]);
            fight().telegraph(spot, 2.3, SPLAT_AFTER, YELLOW, FloorDecals.Mark.DANGER);
            later(SPLAT_AFTER, () -> {
                if (egg[0].isAlive()) {
                    egg[0].remove();
                    splat(spot);
                }
            });
        });
        return LAY_TICKS;
    }

    private void smashed(Location at) {
        fx().itemCrumbs(at.clone().add(0, 0.6, 0), 18, Material.EGG, 0.4);
        at.getWorld().spawnParticle(Particle.CRIT, at.clone().add(0, 0.8, 0), 12, 0.4, 0.4, 0.4, 0.2);
        fx().cloud(at.clone().add(0, 0.4, 0), 4, 2, 0.3);
        Gallus.sound(at, "entity.turtle.egg_crack", 1.5F, 0.8F);
    }

    private void splat(Location at) {
        FloorDecals.splash(fight(), at, 2.4, YOLK);
        fx().itemCrumbs(at.clone().add(0, 0.4, 0), 26, Material.EGG, 0.6);
        fx().cloud(at.clone().add(0, 0.3, 0), 8, 3, 0.3);
        Gallus.sound(at, "entity.turtle.egg_break", 2F, 0.8F);
        later(2, () -> Gallus.sound(at, "block.honey_block.slide", 1.5F, 0.8F));
        fight().addHazard(at, 2.3, 160, YOLK, FloorDecals.Zone.YOLK,
            p -> p.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 30, 2, false, false, true)));
    }

    // ---- winded: the damage window ----------------------------------------------------------------------------------

    /** It sits down hard, the Rider slides off, stars circle its head; then it gets up. */
    private void winded() {
        state = "WINDED";
        lockedYaw = g.body().getBodyYaw();
        g.act("WINDED");
        later(WINDED_DROP, () -> {
            Location thump = floor(g.point(GallusRig.BROILER_WINDED));
            fx().cloud(thump.clone().add(0, 0.2, 0), 18, 6, 0.1);
            fx().crumbs(thump.clone().add(0, 0.2, 0), 16, ground(thump), 1.6);
            FloorDecals.wave(fight(), thump, 3, 9, 12, GREY);
            fx().knock(g.point(GallusRig.BROILER_CHEST), 5, Gallus.Form.BROILER.feather, 3.0, 2.0);
        });
        later(32, () -> {
            Location rider = floor(g.body().getLocation().add(g.ahead().multiply(-3)));
            fx().cloud(rider.add(0, 0.2, 0), 5, 2, 0.3);
            stars = fx().stars(() -> g.point(GallusRig.BROILER_HEAD_DAZED), 2.0, 1.6, 1.5);
        });
        later(WINDED_TICKS, () -> {
            state = "DAZED";
            g.act("DAZED");
        });
        later(WINDED_TICKS + DAZED_TICKS, () -> {
            state = "GET_UP";
            endStars();
            g.act("GET_UP");
        });
        later(WINDED_TICKS + DAZED_TICKS + GET_UP_TICKS, () -> {
            state = "WADDLE";
            g.act("IDLE");
        });
        fight().broadcast("&6The Broiler is winded! &fHit it while it's down!");
    }

    private void endStars() {
        if (stars != null) {
            stars.end();
            stars = null;
        }
    }

    /** Winds it now, as a wall or a second belly-flop would (the self-test). */
    void windForTest() {
        if (free() && chargeFrom < 0) {
            int ticks = WINDED_TICKS + DAZED_TICKS + GET_UP_TICKS;
            winded();
            busyFor(ticks);
            nextAttack = fight().elapsed() + ticks + GAP;
        }
    }

    /** Lays an egg now (the self-test). */
    void layForTest() {
        if (free() && chargeFrom < 0) {
            start(Attack.LAY_EGG, fight().elapsed());
        }
    }

    int liveEggs() {
        eggs.removeIf(e -> !e.isAlive());
        return eggs.size();
    }

    // ---- shockwaves -------------------------------------------------------------------------------------------------

    /** A ring travelling out over the floor: it hits fighters on the ground as its front passes them (jump it). */
    private record Wave(Location centre, int start, double from, double to, int ticks, Set<UUID> hit) {}

    private void stepWaves(int now) {
        for (Iterator<Wave> it = waves.iterator(); it.hasNext();) {
            Wave w = it.next();
            double t = (now - w.start()) / (double) w.ticks();
            if (t > 1) {
                it.remove();
                continue;
            }
            double front = w.from() + (w.to() - w.from()) * t;
            for (Player p : near(w.centre(), w.to() + 1)) {
                if (w.hit().contains(p.getUniqueId())) {
                    continue;
                }
                double d = flatDistance(p.getLocation(), w.centre());
                boolean grounded = p.getLocation().getY() - Gallus.floorY(p.getLocation()) < 0.35;
                if (Math.abs(d - front) <= 0.9 && grounded && Math.abs(p.getLocation().getY() - w.centre().getY()) < 1.5) {
                    w.hit().add(p.getUniqueId());
                    hit(p, FLOP_WAVE);
                    p.setVelocity(flatFrom(w.centre(), p.getLocation()).multiply(0.7).setY(0.35));
                }
            }
        }
    }

    // ---- helpers ----------------------------------------------------------------------------------------------------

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

    private double ownHealth() {
        AttributeInstance max = g.body().getAttribute(Attribute.MAX_HEALTH);
        return max == null ? 1 : g.body().getHealth() / max.getValue();
    }

    private void hit(Player p, Mechanic mechanic) {
        fight().hit(p, mechanic, g.body());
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

    private Vector flat(Location to) {
        return to.toVector().subtract(g.body().getLocation().toVector()).setY(0);
    }

    private static Vector flatFrom(Location from, Location to) {
        Vector v = to.toVector().subtract(from.toVector()).setY(0);
        return v.lengthSquared() < 1e-4 ? new Vector(1, 0, 0) : v.normalize();
    }

    private static double flatDistance(Location a, Location b) {
        double dx = a.getX() - b.getX();
        double dz = a.getZ() - b.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }

    private static boolean inSector(Location p, Location origin, Vector direction, double reach, double arc) {
        Vector to = p.toVector().subtract(origin.toVector()).setY(0);
        double d = to.length();
        if (d > reach || Math.abs(p.getY() - origin.getY()) > 3) {
            return false;
        }
        if (d < 1) {
            return true;
        }
        Vector dir = direction.clone().setY(0).normalize();
        return to.normalize().dot(dir) >= Math.cos(Math.toRadians(arc / 2));
    }

    private static Location floor(Location at) {
        Location out = at.clone();
        out.setY(Gallus.floorY(at));
        return out;
    }

    private static BlockData ground(Location at) {
        Block below = at.clone().add(0, -0.5, 0).getBlock();
        return below.getType().isSolid() ? below.getBlockData() : Material.DIRT.createBlockData();
    }
}
