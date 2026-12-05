package io.github.amitelia.occultech.boss.tier3;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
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
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.FloorDecals;
import io.github.amitelia.occultech.boss.Mechanic;
import io.github.amitelia.occultech.boss.Prop;
import io.github.amitelia.occultech.boss.tier2.Abyss;

/**
 * Gallus's first form, the Ancestor (docs/design.md, "Gate: Gallus"; E2 in docs/art/bosses/gallus/effects): a towering
 * feathered dinosaur with a chicken's face. It hatches from a fossil egg and wears half the shell as a hat; it stomps,
 * roars, jackhammer-pecks down a lane and whips its tail, while the stone-age Rider bonks climbers and throws pebbles.
 * Every hit is warned on the floor on its clip's timing; the hits come off the model's real parts ({@link GallusRig}).
 * <p>
 * Seeds: a fighter holding seeds draws a charge that ends in a stomp on them; seeds on the floor stop it to peck them, a
 * free damage window. It grows wise for a while after each trick.
 */
final class GallusAncestor extends Gallus.FormLogic {

    static final Mechanic STOMP = Mechanic.of("GALLUS", "Stomp", 52, Mechanic.Kind.AREA, true);
    static final Mechanic SHOCKWAVE = Mechanic.of("GALLUS", "Stomp shockwave", 44, Mechanic.Kind.AREA, true);
    static final Mechanic ROAR = Mechanic.of("GALLUS", "Roar", 44, Mechanic.Kind.AREA, true);
    static final Mechanic PECK = Mechanic.of("GALLUS", "Jackhammer peck", 46, Mechanic.Kind.MELEE, true);
    static final Mechanic TAIL_WHIP = Mechanic.of("GALLUS", "Tail whip", 44, Mechanic.Kind.MELEE, true);
    static final Mechanic CLUB = Mechanic.of("GALLUS", "Rider's club", 36, Mechanic.Kind.MELEE, false);
    static final Mechanic PEBBLE = Mechanic.of("GALLUS", "Rider's pebble", 44, Mechanic.Kind.PROJECTILE, true);

    private static final Color ORANGE = Color.fromRGB(255, 150, 50);
    private static final Color SKY = Color.fromRGB(120, 200, 255);
    private static final Color RED = Color.fromRGB(255, 90, 60);
    private static final Color YELLOW = Color.fromRGB(255, 200, 60);
    private static final Color DIRT = Color.fromRGB(150, 110, 80);
    private static final Color DARK_DIRT = Color.fromRGB(95, 70, 50);

    /** Clip lengths and moments, in ticks (session 7 clips, E2 timings). */
    private static final int SPAWN_TICKS = 52;
    private static final int EGG_BREAKS = 11;
    private static final int STOMP_TICKS = 46;
    private static final int STOMP_CONTACT = 24;
    private static final int ROAR_TICKS = 52;
    private static final int ROAR_GUST = 25;
    private static final int PECK_TICKS = 48;
    private static final int[] PECK_CONTACTS = { 15, 19, 24, 29, 34 };
    private static final int WHIP_TICKS = 44;
    private static final int WHIP_FROM = 16;
    private static final int BONK_TICKS = 18;
    private static final int BONK_CONTACT = 8;
    private static final int THROW_TICKS = 20;
    private static final int THROW_RELEASE = 9;
    private static final int PEBBLE_FLIGHT = 17;
    private static final int HAT_CRACK_TICKS = 14;
    private static final int HAT_OFF_TICKS = 38;
    private static final int DAZED_TICKS = 56;
    private static final int SEED_PECK_TICKS = 60;

    /** Between attacks; shorter once the Ancestor is low. */
    private static final int GAP = 30;
    private static final int LOW_GAP = 20;
    private static final int SEED_COOLDOWN = 600;
    private static final int CHARGE_TICKS = 60;
    private static final double WALK_SPEED = 0.16;
    private static final double CHARGE_SPEED = 0.34;
    private static final double KEEP = 5;

    private enum Attack { STOMP, ROAR, PECK, TAIL_WHIP, BONK, THROW }

    /** Things set to happen at a fight tick (each runs on the boss's region, inside {@link #move}). */
    private record Timed(int at, Runnable run) {}

    private final List<Timed> timed = new ArrayList<>();
    /** Shockwaves travelling out from a stomp: who each has hit. */
    private final List<Wave> waves = new ArrayList<>();

    private boolean arriving;
    private int arrivalEnds;
    private int nextAttack;
    private Attack last;
    private float lockedYaw;

    /** 0 whole, 1 cracked, 2 off. */
    private int hat;
    private boolean low;
    private int seedReady;
    /** The seeds on the floor it's walking to peck, or the lurer it's charging. */
    private @Nullable Item seedTarget;
    private @Nullable Player lurer;
    private int chargeEnds;
    private @Nullable GallusFx.Orbit stars;

    /** Loads this class: its mechanics are declared. */
    static void declare() {}

    GallusAncestor(Gallus g) {
        super(g);
    }

    // ---- life -------------------------------------------------------------------------------------------------------

    @Override
    void begin(boolean arrival) {
        int now = fight().elapsed();
        nextAttack = now + 40;
        if (!arrival) {
            // a resumed fight: the model may come on a moment late (Folia), so its looks go on after it
            later(10, this::look);
            return;
        }
        // the fossil egg stands in the circle; the Ancestor pops out of it (the mob's spawn clip, from its onSpawn)
        arriving = true;
        arrivalEnds = now + SPAWN_TICKS;
        busyFor(SPAWN_TICKS);
        nextAttack = now + SPAWN_TICKS + 20;
        Location feet = g.body().getLocation();
        Prop egg = fight().prop("occultech_gallus_fossil_egg", feet);
        Gallus.sound(feet, "block.sniffer_egg.crack", 2F, 0.7F);
        later(EGG_BREAKS, () -> {
            if (egg != null) {
                egg.remove();
            }
            Location shell = feet.clone().add(0, 2.5, 0);
            fx().crumbs(shell, 30, Material.TERRACOTTA.createBlockData(), 2.2);
            fx().itemCrumbs(shell, 12, Material.HONEYCOMB, 2.0);
            fx().cloud(shell, 20, 6, 1.5);
            shell.getWorld().spawnParticle(Particle.EXPLOSION, shell, 2, 1, 1, 1, 0);
            Gallus.sound(shell, "block.sniffer_egg.hatch", 3F, 0.6F);
            Gallus.sound(shell, "entity.turtle.egg_break", 3F, 0.5F);
        });
        fight().broadcast("&6A fossil egg cracks in the circle... &fGallus, the Ancestor&6, stomps out!");
    }

    @Override
    void end() {
        timed.clear();
        waves.clear();
        endStars();
        seedTarget = null;
        lurer = null;
    }

    @Override
    boolean hittable() {
        return !arriving;
    }

    @Override
    String save() {
        return "h" + hat + "/l" + (low ? 1 : 0);
    }

    @Override
    void load(String data) {
        for (String part : data.split("/")) {
            if (part.length() < 2) {
                continue;
            }
            try {
                int v = Integer.parseInt(part.substring(1));
                if (part.charAt(0) == 'h') {
                    hat = Math.max(0, Math.min(2, v));
                } else if (part.charAt(0) == 'l') {
                    low = v == 1;
                }
            } catch (NumberFormatException ignored) {
                // a damaged save: start whole
            }
        }
    }

    /** Puts a resumed Ancestor's looks back: the cracked hat or none, the low ruffles. */
    private void look() {
        if (hat == 1) {
            g.act("LOOK_CRACKED");
        } else if (hat == 2) {
            g.act("LOOK_HATLESS");
        }
        if (low) {
            g.act("LOOK_LOW");
        }
    }

    // ---- every tick: timed moments, waves, movement -----------------------------------------------------------------

    @Override
    void move(int now) {
        if (arriving && now >= arrivalEnds) {
            arriving = false;
        }
        runTimed(now);
        stepWaves(now);
        if (!free()) {
            // planted for the clip: no sliding, the facing held where the attack aimed
            g.body().setVelocity(new Vector(0, Math.min(0, g.body().getVelocity().getY()), 0));
            g.body().setBodyYaw(lockedYaw);
            g.body().setRotation(lockedYaw, 0F);
            return;
        }
        if (lurer != null) {
            charge(now);
            return;
        }
        if (seedTarget != null) {
            toSeeds(now);
            return;
        }
        Player target = fight().nearestPlayer(g.body().getLocation());
        if (target == null) {
            g.body().setVelocity(new Vector(0, Math.min(0, g.body().getVelocity().getY()), 0));
            return;
        }
        Abyss.walk(g.body(), target.getLocation(), WALK_SPEED, KEEP);
        g.face(flat(target.getLocation()));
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

    // ---- every 5 ticks: what next -----------------------------------------------------------------------------------

    @Override
    void tick(int now) {
        if (arriving || !free()) {
            return;
        }
        double own = ownHealth();
        if (hat == 0 && own <= 0.85) {
            hatCrack();
            return;
        }
        if (hat == 1 && own <= 0.6) {
            hatOff();
            return;
        }
        if (!low && own <= 0.3) {
            low = true;
            g.act("LOOK_LOW");
            g.fx().shed(g.point(GallusRig.ANCESTOR_CHEST), 14, 1.6, 3.5, 3.0, 2.0);
            g.shedSounds();
        }
        if (lurer != null || seedTarget != null) {
            return;
        }
        if (now >= seedReady && lookForSeeds(now)) {
            return;
        }
        if (now < nextAttack) {
            return;
        }
        Attack attack = choose();
        if (attack != null) {
            start(attack, now);
        }
    }

    private double ownHealth() {
        AttributeInstance max = g.body().getAttribute(Attribute.MAX_HEALTH);
        return max == null ? 1 : g.body().getHealth() / max.getValue();
    }

    /** By where the fighters stand: climbers get bonked, those behind whipped, a crowd in front roared at. */
    private @Nullable Attack choose() {
        Location at = g.body().getLocation();
        Vector ahead = g.ahead();
        List<Player> near = near(at, 16);
        if (near.isEmpty()) {
            return null;
        }
        int inFront = 0;
        boolean behind = false;
        boolean onBack = false;
        for (Player p : near) {
            Vector to = flat(p.getLocation());
            double d = to.length();
            double dy = p.getLocation().getY() - at.getY();
            if (d < 3.2 && dy > 4.5) {
                onBack = true;
                continue;
            }
            double cos = d < 0.01 ? 1 : to.clone().normalize().dot(ahead);
            if (d <= 9.5 && cos < -0.5) {
                behind = true;
            }
            if (d <= 10 && cos > Math.cos(Math.toRadians(35))) {
                inFront++;
            }
        }
        if (onBack) {
            return Attack.BONK;
        }
        if (behind && last != Attack.TAIL_WHIP) {
            return Attack.TAIL_WHIP;
        }
        if (inFront >= 2 && last != Attack.ROAR) {
            return Attack.ROAR;
        }
        Player target = fight().nearestPlayer(at);
        if (target == null) {
            return null;
        }
        Vector to = flat(target.getLocation());
        double d = to.length();
        if (d > 11) {
            return last == Attack.THROW ? null : Attack.THROW;
        }
        double cos = d < 0.01 ? 1 : to.normalize().dot(ahead);
        if (d <= 7 && cos > 0.85 && last != Attack.PECK) {
            return Attack.PECK;
        }
        if (d <= 8.5) {
            return last == Attack.STOMP ? Attack.PECK : Attack.STOMP;
        }
        return last == Attack.THROW ? null : Attack.THROW;
    }

    private void start(Attack attack, int now) {
        last = attack;
        lockedYaw = g.body().getBodyYaw();
        int ticks = switch (attack) {
            case STOMP -> stomp();
            case ROAR -> roar();
            case PECK -> peck();
            case TAIL_WHIP -> tailWhip();
            case BONK -> bonk();
            case THROW -> throwPebble();
        };
        busyFor(ticks);
        nextAttack = now + ticks + (low ? LOW_GAP : GAP);
    }

    // ---- the attacks ------------------------------------------------------------------------------------------------

    /** Rears onto one foot and slams it down: a squash where it lands, then two shockwaves along the floor. */
    private int stomp() {
        g.act("STOMP");
        Location foot = floor(g.point(GallusRig.ANCESTOR_STOMP));
        fight().telegraph(foot, 5, STOMP_CONTACT, ORANGE, FloorDecals.Mark.SLAM);
        later(STOMP_CONTACT, () -> {
            Set<UUID> squashed = new HashSet<>();
            for (Player p : near(foot, 6)) {
                if (flatDistance(p.getLocation(), foot) <= 5 && Math.abs(p.getLocation().getY() - foot.getY()) < 2.5) {
                    hit(p, STOMP);
                    p.setVelocity(new Vector(0, 0.5, 0));
                    squashed.add(p.getUniqueId());
                }
            }
            FloorDecals.wave(fight(), foot, 1.5, 11, 18, ORANGE);
            waves.add(new Wave(foot, fight().elapsed(), 1.5, 11, 18, squashed));
            impact(foot, 2.6, DIRT, 24);
            ringOfDust(foot, 2.2, 14);
            fx().cloud(foot, 16, 7, 0.4);
            foot.getWorld().spawnParticle(Particle.EXPLOSION, foot.clone().add(0, 0.5, 0), 1, 0, 0, 0, 0);
            fx().knock(g.point(GallusRig.ANCESTOR_CHEST), 3, Gallus.Form.ANCESTOR.feather, 3.0, 2.0);
        });
        later(STOMP_CONTACT + 5, () -> {
            FloorDecals.wave(fight(), foot, 1.5, 8, 16, ORANGE);
            waves.add(new Wave(foot, fight().elapsed(), 1.5, 8, 16, new HashSet<>()));
        });
        return STOMP_TICKS;
    }

    /** Rears up, a huge breath... a tiny "bawk", and a real gust down a cone that throws everyone in it back. */
    private int roar() {
        g.act("ROAR");
        Vector ahead = g.ahead();
        Location origin = floor(g.body().getLocation().add(ahead.clone().multiply(1.5)));
        FloorDecals.sector(fight(), origin, ahead, 10, 70, ROAR_GUST, SKY);
        later(ROAR_GUST, () -> {
            for (Player p : near(origin, 11)) {
                if (inSector(p.getLocation(), origin, ahead, 10, 70)) {
                    hit(p, ROAR);
                    p.setVelocity(flat(p.getLocation()).normalize().multiply(1.6).setY(0.55));
                }
            }
            Location beak = g.point(GallusRig.ANCESTOR_ROAR);
            fx().word("bawk.", beak.clone().add(0, 0.8, 0), 1.0);
            fx().knock(beak.clone().add(ahead.clone().multiply(-1.5)).add(0, -1.5, 0), 7, 1.2, 3.0, 1.6);
            ThreadLocalRandom r = ThreadLocalRandom.current();
            Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
            for (int row = 0; row < 4; row++) {
                for (int i = 0; i < 5; i++) {
                    double side = (i - 2) * (1 + row * 0.9);
                    Location gust = origin.clone().add(ahead.clone().multiply(2 + row * 2.2)).add(right.clone().multiply(side))
                        .add(0, 0.6 + r.nextDouble() * 1.5, 0);
                    gust.getWorld().spawnParticle(Particle.GUST, gust, 1, 0, 0, 0, 0);
                }
            }
            for (int i = 0; i < 24; i++) {
                double a = Math.toRadians((r.nextDouble() - 0.5) * 70);
                Vector dir = ahead.clone().rotateAroundY(a).add(new Vector(0, r.nextDouble() * 0.3 - 0.05, 0)).normalize();
                beak.getWorld().spawnParticle(Particle.CLOUD, beak, 0, dir.getX(), dir.getY(), dir.getZ(), 0.7);
            }
        });
        return ROAR_TICKS;
    }

    /** The jackhammer: five pecks down a marked lane in front of it. */
    private int peck() {
        g.act("PECK");
        Vector ahead = g.ahead();
        Location origin = floor(g.body().getLocation().add(ahead.clone().multiply(1)));
        FloorDecals.lane(fight(), origin, ahead, 5, 2.6, PECK_CONTACTS[0], RED, PECK_CONTACTS[PECK_CONTACTS.length - 1] - PECK_CONTACTS[0]);
        Map<UUID, Integer> struck = new HashMap<>();
        for (int i = 0; i < PECK_CONTACTS.length; i++) {
            double[] tip = GallusRig.ANCESTOR_PECKS[i];
            later(PECK_CONTACTS[i], () -> {
                Location at = floor(g.point(tip));
                for (Player p : near(at, 3)) {
                    // two pecks at most per fighter: the jackhammer punishes standing in the lane, not one-shots
                    if (flatDistance(p.getLocation(), at) <= 1.8 && Math.abs(p.getLocation().getY() - at.getY()) < 2
                        && struck.merge(p.getUniqueId(), 1, Integer::sum) <= 2) {
                        hit(p, PECK);
                    }
                }
                impact(at, 0.7, DARK_DIRT, 10);
                fx().cloud(at, 3, 3, 0.3);
                ThreadLocalRandom r = ThreadLocalRandom.current();
                fx().chip(ground(at), at.clone().add(0, 0.2, 0),
                    new Vector(r.nextGaussian() * 2, 4 + r.nextDouble() * 2, r.nextGaussian() * 2), 0.3);
            });
        }
        return PECK_TICKS;
    }

    /** A sweep of the tail over a marked arc behind it, from its right round to its left. */
    private int tailWhip() {
        g.act("TAIL_WHIP");
        Vector ahead = g.ahead();
        Vector left = new Vector(ahead.getZ(), 0, -ahead.getX());
        double c = Math.cos(Math.toRadians(30));
        double s = Math.sin(Math.toRadians(30));
        Vector arcDir = ahead.clone().multiply(-c).add(left.multiply(s)).normalize();
        Location origin = floor(g.body().getLocation());
        FloorDecals.sector(fight(), origin, arcDir, 9.5, 120, WHIP_FROM, YELLOW, 4);
        Set<UUID> struck = new HashSet<>();
        for (int i = 0; i < GallusRig.ANCESTOR_WHIP.length; i++) {
            double[] tipPoint = GallusRig.ANCESTOR_WHIP[i];
            boolean middle = i == GallusRig.ANCESTOR_WHIP.length / 2;
            later(WHIP_FROM + i, () -> {
                Location tip = g.point(tipPoint);
                tip.getWorld().spawnParticle(Particle.SWEEP_ATTACK, tip, 2, 0.4, 0.3, 0.4, 0);
                fx().cloud(floor(tip), 2, 3, 0.2);
                for (Player p : near(origin, 10.5)) {
                    if (!struck.contains(p.getUniqueId()) && inSector(p.getLocation(), origin, arcDir, 9.5, 120)) {
                        struck.add(p.getUniqueId());
                        hit(p, TAIL_WHIP);
                        Vector side = flat(p.getLocation()).normalize().multiply(1.3).setY(0.45);
                        p.setVelocity(side);
                    }
                }
                if (middle) {
                    fx().knock(tip, 5, 1.2, 3.5, 1.6);
                }
            });
        }
        return WHIP_TICKS;
    }

    /** The Rider clubs whoever climbed onto the back and knocks them off. */
    private int bonk() {
        g.act("BONK");
        later(BONK_CONTACT, () -> {
            Location club = g.point(GallusRig.ANCESTOR_BONK);
            club.getWorld().spawnParticle(Particle.CRIT, club, 20, 0.6, 0.6, 0.6, 0.3);
            Gallus.sound(club, "entity.player.attack.knockback", 1.5F, 0.6F);
            Location at = g.body().getLocation();
            for (Player p : near(at, 6)) {
                if (flatDistance(p.getLocation(), at) < 3.5 && p.getLocation().getY() - at.getY() > 4) {
                    hit(p, CLUB);
                    Vector off = flat(p.getLocation());
                    if (off.lengthSquared() < 0.01) {
                        off = g.ahead().multiply(-1);
                    }
                    p.setVelocity(off.normalize().multiply(1.1).setY(0.5));
                }
            }
        });
        return BONK_TICKS;
    }

    /** The Rider lobs a flint pebble at whoever keeps their distance: warned where it will land. */
    private int throwPebble() {
        g.act("THROW");
        Player target = farthest();
        if (target == null) {
            return THROW_TICKS;
        }
        Location spot = floor(target.getLocation());
        fight().telegraph(spot, 1.3, THROW_RELEASE + PEBBLE_FLIGHT, ORANGE, FloorDecals.Mark.TARGET);
        later(THROW_RELEASE, () -> {
            Location from = g.point(GallusRig.ANCESTOR_THROW);
            Vector velocity = GallusFx.aim(from, spot, PEBBLE_FLIGHT / 20.0);
            fx().throwItem(Material.FLINT, from, velocity, 0.8, landed -> {
                for (Player p : near(landed, 3)) {
                    if (p.getLocation().distance(landed) <= 1.6) {
                        hit(p, PEBBLE);
                    }
                }
                impact(landed, 1.0, DIRT, 12);
                fx().cloud(landed, 5, 3, 0.4);
                Gallus.sound(landed, "block.gravel.break", 1.5F, 0.6F);
            }, null);
        });
        return THROW_TICKS;
    }

    // ---- the hat ----------------------------------------------------------------------------------------------------

    private void hatCrack() {
        hat = 1;
        lockedYaw = g.body().getBodyYaw();
        g.act("HAT_CRACK");
        busyFor(HAT_CRACK_TICKS);
        later(2, () -> {
            Location top = g.point(GallusRig.ANCESTOR_HAT);
            fx().crumbs(top, 10, Material.TERRACOTTA.createBlockData(), 0.8);
            fx().cloud(top, 4, 2, 0.3);
            Gallus.sound(top, "entity.turtle.egg_crack", 2F, 0.6F);
        });
    }

    /** The first big hit takes the hat: it flies off, lands, crumbles; the Ancestor sits dazed (the damage window). */
    private void hatOff() {
        hat = 2;
        lockedYaw = g.body().getBodyYaw();
        g.act("HAT_OFF");
        busyFor(HAT_OFF_TICKS + DAZED_TICKS);
        later(2, () -> {
            Location top = g.point(GallusRig.ANCESTOR_HAT);
            top.getWorld().spawnParticle(Particle.EXPLOSION, top, 1, 0, 0, 0, 0);
            fx().crumbs(top, 14, Material.TERRACOTTA.createBlockData(), 1.0);
            Gallus.sound(top, "entity.turtle.egg_break", 2.5F, 0.5F);
        });
        Location lands = floor(g.point(GallusRig.ANCESTOR_HAT_LANDS));
        later(22, () -> {
            fx().cloud(lands, 6, 3, 0.3);
            Gallus.sound(lands, "block.decorated_pot.break", 1.5F, 0.6F);
        });
        later(HAT_OFF_TICKS, () -> {
            fx().crumbs(lands.clone().add(0, 0.4, 0), 26, Material.TERRACOTTA.createBlockData(), 1.2);
            g.act("DAZED");
            stars = fx().stars(() -> g.point(GallusRig.ANCESTOR_HEAD_DAZED), 1.2, 1.0, 0.5);
        });
        later(HAT_OFF_TICKS + DAZED_TICKS, () -> {
            endStars();
            g.act("IDLE");
        });
        fight().broadcast("&6The hat flies off! &fGallus is dazed&6 - hit it now!");
    }

    private void endStars() {
        if (stars != null) {
            stars.end();
            stars = null;
        }
    }

    // ---- seeds ------------------------------------------------------------------------------------------------------

    /** Seeds on the floor stop it to peck them; seeds in a fighter's hand draw a charge at them. */
    private boolean lookForSeeds(int now) {
        Location centre = fight().center();
        double r = fight().radius();
        for (org.bukkit.entity.Entity e : centre.getWorld().getNearbyEntities(centre, r, 10, r,
            e -> e instanceof Item i && i.isValid() && isSeed(i.getItemStack()))) {
            seedTarget = (Item) e;
            return true;
        }
        for (Player p : fight().players()) {
            if (fight().inArena(p) && (isSeed(p.getInventory().getItemInMainHand()) || isSeed(p.getInventory().getItemInOffHand()))) {
                lurer = p;
                chargeEnds = now + CHARGE_TICKS;
                seedReady = now + SEED_COOLDOWN;
                Gallus.sound(g.body().getLocation(), "entity.chicken.ambient", 3F, 0.55F);
                fight().broadcast("&6Gallus spots &f" + p.getName() + "&6's seeds and charges!");
                return true;
            }
        }
        return false;
    }

    private void charge(int now) {
        Player p = lurer;
        if (p == null || !p.isValid() || !fight().inArena(p) || now >= chargeEnds) {
            lurer = null;
            return;
        }
        Location at = g.body().getLocation();
        Abyss.walk(g.body(), p.getLocation(), CHARGE_SPEED, 3.5);
        g.face(flat(p.getLocation()));
        if (now % 6 == 0) {
            at.getWorld().spawnParticle(Particle.CLOUD, at.clone().add(0, 0.3, 0), 4, 1, 0.1, 1, 0.02);
        }
        if (flatDistance(p.getLocation(), at) <= 5.5) {
            // the charge ends in a stomp on the lurer: the lure costs whoever holds it
            lurer = null;
            start(Attack.STOMP, now);
        }
    }

    private void toSeeds(int now) {
        Item seeds = seedTarget;
        if (seeds == null || !seeds.isValid()) {
            seedTarget = null;
            return;
        }
        Location at = g.body().getLocation();
        Abyss.walk(g.body(), seeds.getLocation(), WALK_SPEED * 1.4, 3.2);
        g.face(flat(seeds.getLocation()));
        if (flatDistance(seeds.getLocation(), at) <= 4.2) {
            seedTarget = null;
            seedReady = now + SEED_COOLDOWN;
            lockedYaw = g.body().getBodyYaw();
            g.act("PECK_SEEDS");
            busyFor(SEED_PECK_TICKS);
            nextAttack = Math.max(nextAttack, now + SEED_PECK_TICKS + 10);
            Location spot = seeds.getLocation();
            for (int t = 4; t < SEED_PECK_TICKS; t += 10) {
                later(t, () -> {
                    fx().cloud(spot, 2, 2, 0.2);
                    Gallus.sound(spot, "entity.chicken.step", 1.5F, 0.6F);
                });
            }
            later(SEED_PECK_TICKS / 2, () -> {
                // eaten: every seed item near the spot goes
                for (org.bukkit.entity.Entity e : spot.getWorld().getNearbyEntities(spot, 3, 3, 3,
                    e -> e instanceof Item i && isSeed(i.getItemStack()))) {
                    e.remove();
                }
            });
            later(SEED_PECK_TICKS, () -> g.act("IDLE"));
            fight().broadcast("&6Gallus stops to peck the seeds - &fa free moment&6! It won't fall for that again soon.");
        }
    }

    static boolean isSeed(@Nullable ItemStack item) {
        if (item == null) {
            return false;
        }
        Material m = item.getType();
        return m == Material.WHEAT_SEEDS || m == Material.BEETROOT_SEEDS || m == Material.MELON_SEEDS
            || m == Material.PUMPKIN_SEEDS || m == Material.TORCHFLOWER_SEEDS;
    }

    // ---- shockwaves -------------------------------------------------------------------------------------------------

    /** A stomp's ring travelling out: it hits fighters on the ground as its front passes them (jump it). */
    private static final class Wave {
        final Location centre;
        final int start;
        final double from;
        final double to;
        final int ticks;
        final Set<UUID> hit;

        Wave(Location centre, int start, double from, double to, int ticks, Set<UUID> hit) {
            this.centre = centre;
            this.start = start;
            this.from = from;
            this.to = to;
            this.ticks = ticks;
            this.hit = hit;
        }
    }

    private void stepWaves(int now) {
        for (Iterator<Wave> it = waves.iterator(); it.hasNext();) {
            Wave w = it.next();
            double t = (now - w.start) / (double) w.ticks;
            if (t > 1) {
                it.remove();
                continue;
            }
            double front = w.from + (w.to - w.from) * t;
            for (Player p : near(w.centre, w.to + 1)) {
                if (w.hit.contains(p.getUniqueId())) {
                    continue;
                }
                double d = flatDistance(p.getLocation(), w.centre);
                boolean grounded = p.getLocation().getY() - Gallus.floorY(p.getLocation()) < 0.35;
                if (Math.abs(d - front) <= 0.8 && grounded && Math.abs(p.getLocation().getY() - w.centre.getY()) < 1.5) {
                    w.hit.add(p.getUniqueId());
                    hit(p, SHOCKWAVE);
                    p.setVelocity(flatFrom(w.centre, p.getLocation()).multiply(0.6).setY(0.35));
                }
            }
        }
    }

    // ---- helpers ----------------------------------------------------------------------------------------------------

    private BossFight fight() {
        return g.fight();
    }

    private GallusFx fx() {
        return g.fx();
    }

    private void hit(Player p, Mechanic mechanic) {
        fight().hit(p, mechanic, g.body());
    }

    /** Fighters in the arena near {@code at}. */
    private List<Player> near(Location at, double radius) {
        List<Player> out = new ArrayList<>();
        for (Player p : at.getWorld().getNearbyPlayers(at, radius)) {
            if (fight().inArena(p) && !p.isDead()) {
                out.add(p);
            }
        }
        return out;
    }

    private @Nullable Player farthest() {
        Location at = g.body().getLocation();
        Player best = null;
        double far = -1;
        for (Player p : fight().players()) {
            if (!fight().inArena(p) || p.getWorld() != at.getWorld()) {
                continue;
            }
            double d = p.getLocation().distanceSquared(at);
            if (d > far) {
                far = d;
                best = p;
            }
        }
        return best;
    }

    /** Flat vector from the body to {@code to}. */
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

    /** {@code at} dropped onto the floor below it. */
    private static Location floor(Location at) {
        Location out = at.clone();
        out.setY(Gallus.floorY(at));
        return out;
    }

    /** The block the floor at {@code at} is made of (for crumbs and chips). */
    private static BlockData ground(Location at) {
        Block below = at.clone().add(0, -0.5, 0).getBlock();
        return below.getType().isSolid() ? below.getBlockData() : Material.DIRT.createBlockData();
    }

    /** An impact on the floor: a splash decal and crumbs of the floor. */
    private void impact(Location at, double radius, Color color, int crumbs) {
        FloorDecals.splash(fight(), at, radius, color);
        fx().crumbs(at.clone().add(0, 0.2, 0), crumbs, ground(at), Math.max(0.6, radius * 0.6));
    }

    private static void ringOfDust(Location at, double radius, int points) {
        for (int i = 0; i < points; i++) {
            double a = Math.PI * 2 * i / points;
            Location p = at.clone().add(Math.cos(a) * radius, 0.1, Math.sin(a) * radius);
            p.getWorld().spawnParticle(Particle.DUST_PILLAR, p, 3, 0.1, 0.1, 0.1, 0, ground(at));
        }
    }
}
