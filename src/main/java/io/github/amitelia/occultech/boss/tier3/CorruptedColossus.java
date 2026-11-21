package io.github.amitelia.occultech.boss.tier3;

import io.github.amitelia.occultech.boss.FloorDecals;

import java.util.ArrayList;
import java.util.List;

import org.bukkit.ChatColor;
import org.bukkit.Color;
import org.bukkit.EntityEffect;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.IronGolem;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossBehavior;
import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.Prop;
import io.github.amitelia.occultech.boss.tier2.Abyss;

/**
 * Tier-3 mini-boss (Infinity gear): an iron golem rebuilt by occult machinery - the boss the addon is named for.
 * <ul>
 * <li>Shockwave slam: it rears up, a ring warns for 1.2s, then the ground shakes - anyone on the ground inside is hurt
 * and thrown up. Jump to dodge.</li>
 * <li>Corrupted pylons: three pylons (hittable markers) fire beams at players and repair the Colossus while they
 * stand. They come back every 30s.</li>
 * <li>Overload below 30%: sparks everywhere, faster and more frequent slams.</li>
 * </ul>
 * Takes a tenth of the damage dealt.
 * <p>
 * The look comes from the Mythic body (Mobs/Skills CorruptedColossus.yml, model occultech_corrupted_colossus): the Wired
 * Brute, a knuckle-walking iron golem with a running V8 on its back. Each clip starts so it lands on the server's moment:
 * the slam clip starts with the ring and drives its fists into the ground on the impact (1.25 s); the haymaker (its
 * melee with the model) connects 0.5 s in. Its redstone glows are tinted calm, hot yellow through the slam's warning,
 * orange once it overloads. Without Mythic the fight plays as before on a scaled vanilla iron golem.
 */
public final class CorruptedColossus extends BossBehavior {

    private static final double HEALTH = 400;
    private static final double ARMOR = 0.1;
    private static final io.github.amitelia.occultech.boss.Mechanic SMASH = io.github.amitelia.occultech.boss.Mechanic.of("CORRUPTED_COLOSSUS", "Smash", 44, io.github.amitelia.occultech.boss.Mechanic.Kind.MELEE, false);
    private static final io.github.amitelia.occultech.boss.Mechanic SLAM_DAMAGE = io.github.amitelia.occultech.boss.Mechanic.of("CORRUPTED_COLOSSUS", "Slam", 58, io.github.amitelia.occultech.boss.Mechanic.Kind.AREA, true);
    private static final double SLAM_RADIUS = 7;
    private static final io.github.amitelia.occultech.boss.Mechanic PYLON_BEAM = io.github.amitelia.occultech.boss.Mechanic.of("CORRUPTED_COLOSSUS", "Pylon beam", 32, io.github.amitelia.occultech.boss.Mechanic.Kind.MAGIC, true);
    private static final int PYLONS = 3;
    private static final int PYLON_INTERVAL = 400;
    private static final double SPEED = 0.32;
    private static final Color CORRUPT = Color.fromRGB(150, 40, 200);
    /** The redstone glow, for the model's effects (its cracks and engine glow redstone red). */
    private static final Color REDSTONE = Color.fromRGB(255, 64, 44);

    // ---- the model's timing (session 7 clips, in ticks) ----
    /** The slam clip runs 2.6 s; its fists hit the ground at 1.25 s, the ring's 25 ticks. */
    private static final int SLAM_CLIP = 52;
    /** The haymaker: wound up, connects 0.5 s in; the clip is 1.2 s. */
    private static final int SMASH_CONTACT = 10;
    private static final int SMASH_CLIP = 24;
    private static final int SMASH_COOLDOWN = 44;
    private static final int SMASH_COOLDOWN_OVERLOADED = 34;
    /** It swings when its target is this close (blocks, horizontal from its feet), and stops this far away. */
    private static final double SMASH_REACH = 4.6;
    private static final double HOLD = 3.2;
    /** The haymaker hits everyone in front within this reach of its feet. */
    private static final double SMASH_RANGE = 5.2;
    private static final int OVERLOAD_CLIP = 64;
    private static final int SPAWN_CLIP = 68;
    /** BetterModel's hit flash restores the tint it found, so the state tint is put back after it. */
    private static final int RETINT_AFTER = 12;
    private static final int FLINCH_COOLDOWN = 20;
    private static final int DEAD = Color.fromRGB(70, 22, 18).asRGB();
    private static final String[] GLOWS = {"cracks", "engine", "eyes", "wire_arm_left", "wire_arm_right",
        "wire_fore_left", "wire_fore_right", "wire_thigh_left", "wire_thigh_right", "wire_shin_left",
        "lamp_left", "lamp_right", "lamp_chest"};

    private IronGolem colossus;
    private final List<BossFight.FightObject> pylons = new ArrayList<>();
    /** Each pylon's stream of energy to the Colossus (Session O5). */
    private final java.util.Map<BossFight.FightObject, io.github.amitelia.occultech.boss.AirEffects.Streak> links = new java.util.HashMap<>();
    private final List<Abyss.Beam> beams = new ArrayList<>();
    private int slamAt = -1;
    /** A slam came due: it starts as soon as the Colossus is free (the model finishes a clip first). */
    private boolean slamDue;
    private Location slamCenter;
    private boolean overloaded;

    // ---- model only ----
    private boolean modelled;
    private int busyUntil;
    private int smashAt = -1;
    private Vector smashDirection;
    private int nextSmash;
    private int retintAt = -1;
    private int flinchReady;

    public CorruptedColossus(BossFight fight) {
        super(fight);
    }

    /** With the model it swings its own haymaker (see {@link #smash}); the vanilla body keeps vanilla melee. */
    @Override
    public boolean vanillaMelee() {
        return !modelled;
    }

    @Override
    public void spawn(Location at) {
        modelled = fight.usesMythicBody();
        colossus = fight.spawnBoss(IronGolem.class, at.clone().add(0, 1, 0), g -> {
            g.setCustomName(ChatColor.LIGHT_PURPLE + "Corrupted Colossus");
            g.setCustomNameVisible(true);
            g.setPlayerCreated(false);
            BossFight.setAttribute(g, Attribute.MAX_HEALTH, HEALTH);
            fight.label(g, SMASH);
            BossFight.setAttribute(g, Attribute.FOLLOW_RANGE, 48);
            BossFight.setAttribute(g, Attribute.MOVEMENT_SPEED, SPEED);
            BossFight.setAttribute(g, Attribute.KNOCKBACK_RESISTANCE, 1);
        });
        if (!modelled) {
            // the vanilla look: a big iron golem (the model is drawn at its own size on an unscaled carrier)
            BossFight.setAttribute(colossus, Attribute.SCALE, 1.8);
        }
        busyUntil = fight.elapsed() + (modelled ? SPAWN_CLIP : 0);
        nextSmash = busyUntil;
        raisePylons();
    }

    @Override
    public double modifyIncomingDamage(LivingEntity boss, double damage) {
        return damage * ARMOR;
    }

    @Override
    public void onDamagedBy(LivingEntity boss, Player player, double damage) {
        if (!modelled || boss != colossus) {
            return;
        }
        int now = fight.elapsed();
        retintAt = now + RETINT_AFTER;
        if (now >= busyUntil && slamAt < 0 && now >= flinchReady) {
            flinchReady = now + FLINCH_COOLDOWN;
            act("FLINCH");
        }
    }

    /** The model stays for its whole death clip: it collapses as its engine coughs to a stop, every glow out. */
    @Override
    public void onBossDeath(LivingEntity boss) {
        if (!modelled || boss != colossus) {
            return;
        }
        Prop corpse = fight.corpse(boss);
        if (corpse != null) {
            corpse.tint(DEAD, GLOWS);
        }
    }

    // ---- every tick (model): the haymaker's contact, the tint after a hit, steering and gaze -----------------------------

    @Override
    public void move() {
        if (colossus == null || !colossus.isValid() || !modelled) {
            return;
        }
        int now = fight.elapsed();
        if (smashAt >= 0 && now >= smashAt) {
            smashAt = -1;
            smash();
        }
        if (retintAt >= 0 && now >= retintAt) {
            retintAt = -1;
            act("STATE_" + state());
        }
        steer(now);
    }

    /** Body and head turned to the target every tick; it closes to {@link #HOLD} and stands still while a clip plays. */
    private void steer(int now) {
        Player target = colossus.getTarget() instanceof Player p && fight.players().contains(p) ? p : null;
        Vector facing = smashAt >= 0 && smashDirection != null ? smashDirection.clone()
            : target != null ? target.getLocation().toVector().subtract(colossus.getLocation().toVector()).setY(0) : null;
        if (facing != null && facing.lengthSquared() > 0.01) {
            float yaw = (float) Math.toDegrees(Math.atan2(-facing.getX(), facing.getZ()));
            colossus.setBodyYaw(yaw);
            colossus.setRotation(yaw, 0F);
        }
        boolean busy = now < busyUntil || slamAt >= 0 || smashAt >= 0;
        if (busy || target == null) {
            colossus.getPathfinder().stopPathfinding();
            colossus.setVelocity(new Vector(0, Math.min(0, colossus.getVelocity().getY()), 0));
            return;
        }
        if (horizontal(target) > HOLD) {
            colossus.getPathfinder().moveTo(target.getLocation(), 1.0);
        } else {
            colossus.getPathfinder().stopPathfinding();
        }
    }

    @Override
    public void tick() {
        if (!colossus.isValid()) {
            return;
        }
        int now = fight.elapsed();
        // iron golems never pick players on their own: keep it on the nearest one
        Player nearest = fight.nearestPlayer(colossus.getLocation());
        if (nearest != null && colossus.getTarget() != nearest) {
            colossus.setTarget(nearest);
        }

        if (!overloaded && fight.healthFraction() < 0.3) {
            overloaded = true;
            BossFight.setAttribute(colossus, Attribute.MOVEMENT_SPEED, 0.4);
            fight.broadcast("&dThe Colossus overloads - &fits slams come faster!");
            if (modelled && slamAt < 0) {
                // it rears up, roars and beats its chest; its engine races and its cracks turn orange
                act("OVERLOAD");
                busyUntil = Math.max(busyUntil, now + OVERLOAD_CLIP);
            } else {
                act("STATE_OVERLOAD");
            }
        }
        if (overloaded && every(10)) {
            Location sparks = modelled ? point(CorruptedColossusRig.ENGINE) : colossus.getLocation().add(0, 2.5, 0);
            colossus.getWorld().spawnParticle(Particle.ELECTRIC_SPARK, sparks, 12, 0.8, 1.2, 0.8, 0.1);
        }

        // pylons: beams at players, and repairs while they stand
        pylons.removeIf(p -> !p.isAlive());
        if (every(PYLON_INTERVAL) && pylons.isEmpty()) {
            raisePylons();
        }
        if (!pylons.isEmpty() && every(100)) {
            fight.healBoss(colossus, 0.01 * pylons.size());
            if (!io.github.amitelia.occultech.boss.AirEffects.enabled()) {
                for (BossFight.FightObject pylon : pylons) {
                    Abyss.line(pylon.location().clone().add(0, 1.5, 0), fed(), new Particle.DustOptions(CORRUPT, 0.8F), 0.6);
                }
            }
        }
        if (io.github.amitelia.occultech.boss.AirEffects.enabled()) {
            // each standing pylon feeds the Colossus (with the model: its engine) a stream of corrupt energy; it snaps
            // when the pylon breaks
            links.entrySet().removeIf(entry -> {
                boolean keep = entry.getKey().isAlive() && entry.getValue().valid();
                if (!keep) {
                    entry.getValue().snap();
                }
                return !keep;
            });
            for (BossFight.FightObject pylon : pylons) {
                Location from = pylon.location().clone().add(0, 1.5, 0);
                Location to = fed();
                io.github.amitelia.occultech.boss.AirEffects.Streak link = links.get(pylon);
                if (link == null) {
                    links.put(pylon, io.github.amitelia.occultech.boss.AirEffects.Streak.create(fight, "air_beam", from, to, CORRUPT, 0.18F));
                } else {
                    link.aim(from, to, 0.18F, io.github.amitelia.occultech.boss.BossService.STEP);
                }
            }
        }
        if (!pylons.isEmpty() && every(80)) {
            for (BossFight.FightObject pylon : pylons) {
                Player target = fight.randomPlayer();
                if (target != null) {
                    beams.add(new Abyss.Beam(colossus, () -> pylon.isAlive() ? pylon.location().clone().add(0, 1.8, 0) : null,
                        target, now, 30, PYLON_BEAM, CORRUPT));
                }
            }
        }
        beams.forEach(beam -> beam.step(fight, now));
        beams.removeIf(Abyss.Beam::done);

        if (every(overloaded ? 70 : 100)) {
            slamDue = true;
        }
        if (slamDue && slamAt < 0 && smashAt < 0 && now >= busyUntil) {
            slamDue = false;
            slamAt = now + 25;
            slamCenter = colossus.getLocation();
            slamCenter.setY(Abyss.groundY(slamCenter));
            fight.telegraph(slamCenter, SLAM_RADIUS, 30, CORRUPT, FloorDecals.Mark.SLAM);
            if (modelled) {
                // the clip rears up with the ring and drives its fists into the ground at 1.25 s, the slam's moment
                act("SLAM");
                busyUntil = now + SLAM_CLIP;
                retintAt = now + 32;
            } else {
                colossus.playEffect(EntityEffect.ENTITY_ATTACK);
                colossus.getWorld().playSound(colossus.getLocation(), Sound.ENTITY_IRON_GOLEM_ATTACK, 2F, 0.5F);
            }
        }
        if (slamAt >= 0 && now >= slamAt) {
            slamAt = -1;
            slam();
        }
        if (modelled && !slamDue && slamAt < 0 && smashAt < 0 && now >= busyUntil && now >= nextSmash) {
            Player target = colossus.getTarget() instanceof Player p && fight.players().contains(p) ? p : null;
            if (target != null && horizontal(target) <= SMASH_REACH) {
                smashDirection = target.getLocation().toVector().subtract(colossus.getLocation().toVector()).setY(0);
                if (smashDirection.lengthSquared() < 0.01) {
                    smashDirection = colossus.getLocation().getDirection().setY(0);
                }
                act("SMASH");
                smashAt = now + SMASH_CONTACT;
                busyUntil = now + SMASH_CLIP;
                nextSmash = now + (overloaded ? SMASH_COOLDOWN_OVERLOADED : SMASH_COOLDOWN);
            }
        }
    }

    private void slam() {
        slamCenter.getWorld().playSound(slamCenter, Sound.ENTITY_GENERIC_EXPLODE, 1.5F, 0.6F);
        slamCenter.getWorld().spawnParticle(Particle.BLOCK, slamCenter.clone().add(0, 0.3, 0), 120, SLAM_RADIUS / 2, 0.2, SLAM_RADIUS / 2,
            Material.IRON_BLOCK.createBlockData());
        slamCenter.getWorld().spawnParticle(Particle.EXPLOSION, slamCenter.clone().add(0, 0.5, 0), 3, 1.5, 0.2, 1.5);
        io.github.amitelia.occultech.boss.AirEffects.burst(fight, slamCenter.clone().add(0, 0.8, 0), io.github.amitelia.occultech.boss.AirEffects.Burst.IMPACT, CORRUPT, 5F);
        if (modelled) {
            // where its fists actually went into the ground: iron chips and a redstone flash
            Location fists = point(CorruptedColossusRig.SLAM);
            fists.setY(Abyss.groundY(fists));
            fists.getWorld().spawnParticle(Particle.BLOCK, fists.clone().add(0, 0.3, 0), 60, 0.9, 0.3, 0.9, Material.IRON_BLOCK.createBlockData());
            fists.getWorld().spawnParticle(Particle.DUST, fists.clone().add(0, 0.5, 0), 30, 0.9, 0.3, 0.9, new Particle.DustOptions(REDSTONE, 1.6F));
            fists.getWorld().playSound(fists, Sound.BLOCK_ANVIL_LAND, 1.4F, 0.5F);
        }
        for (Player player : fight.players()) {
            Location at = player.getLocation();
            boolean grounded = at.getY() - Abyss.groundY(at) < 0.6;
            if (grounded && at.distanceSquared(slamCenter) <= SLAM_RADIUS * SLAM_RADIUS) {
                fight.hit(player, SLAM_DAMAGE, colossus);
                player.setVelocity(new Vector(0, 0.9, 0));
            }
        }
    }

    /** The haymaker (model): a backhand from its right across its front, hitting everyone in front within reach. */
    private void smash() {
        Location at = colossus.getLocation();
        Vector ahead = smashDirection.clone().normalize();
        Vector left = new Vector(ahead.getZ(), 0, -ahead.getX());
        Location fist = point(CorruptedColossusRig.SMASH);
        fist.getWorld().spawnParticle(Particle.SWEEP_ATTACK, fist, 3, 0.8, 0.4, 0.8);
        fist.getWorld().spawnParticle(Particle.DUST, fist, 14, 0.5, 0.4, 0.5, new Particle.DustOptions(REDSTONE, 1.2F));
        for (Player player : fight.players()) {
            Vector to = player.getLocation().toVector().subtract(at.toVector()).setY(0);
            double dist = to.length();
            if (dist > SMASH_RANGE || Math.abs(player.getLocation().getY() - at.getY()) > 3) {
                continue;
            }
            if (dist > 0.5 && to.clone().normalize().dot(ahead) < 0.15) {
                continue;                                      // behind or beside it: the swing never reaches there
            }
            fight.hit(player, SMASH, colossus);
            player.setVelocity(left.clone().multiply(0.9).add(ahead.clone().multiply(0.3)).setY(0.35));
        }
    }

    private void raisePylons() {
        for (int i = 0; i < PYLONS; i++) {
            Location at = fight.randomPoint(6, Math.min(fight.radius() - 3, 14));
            pylons.add(fight.spawnObject(at, Material.LIGHTNING_ROD, 2F, 5, () ->
                at.getWorld().playSound(at, Sound.BLOCK_COPPER_BULB_TURN_OFF, 2F, 0.6F)));
        }
        fight.broadcast("&dCorrupted pylons rise - &fthey repair the Colossus and fire at you. Break them!");
    }

    // ---- helpers ------------------------------------------------------------------------------------------------------------

    private void act(String action) {
        if (modelled) {
            fight.playAction(colossus, action);
        }
    }

    private String state() {
        if (slamAt >= 0) {
            return "TELL";
        }
        return overloaded ? "OVERLOAD" : "CALM";
    }

    /** Where the pylons' energy goes: the model's engine, or the vanilla golem's chest. */
    private Location fed() {
        return modelled ? point(CorruptedColossusRig.ENGINE) : colossus.getLocation().add(0, 2, 0);
    }

    private double horizontal(Player other) {
        return other.getLocation().toVector().subtract(colossus.getLocation().toVector()).setY(0).length();
    }

    /** A rig point ({ahead, up, right} in blocks) in the world, for the carrier facing its body yaw. */
    private Location point(double[] v) {
        Location at = colossus.getLocation();
        double yaw = Math.toRadians(colossus.getBodyYaw());
        Vector ahead = new Vector(-Math.sin(yaw), 0, Math.cos(yaw));
        Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
        return at.add(ahead.multiply(v[0])).add(0, v[1], 0).add(right.multiply(v[2]));
    }
}
