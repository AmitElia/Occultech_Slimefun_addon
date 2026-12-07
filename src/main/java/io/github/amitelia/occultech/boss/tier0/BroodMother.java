package io.github.amitelia.occultech.boss.tier0;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.CaveSpider;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.entity.Spider;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossBehavior;
import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.FloorDecals;
import io.github.amitelia.occultech.boss.Mechanic;

/**
 * Tier-0 mini-boss (iron gear). A giant candle-laden tarantula that hunts one player at a time.
 * <ul>
 * <li>Hunting: she picks her prey herself and keeps it (vanilla spiders turn neutral in daylight and drop their
 * target), runs it down at a sprinting player's pace, turns to face it and bites from her own jaws, not the small
 * carrier's reach. She switches prey when someone else is much closer or when her prey is out of reach and someone
 * hurts her.</li>
 * <li>Bite: a quick snap every ~1 s (0.8 s frenzied) while her prey is within her jaws' reach (the clip's rear-back is the tell).</li>
 * <li>Fang Slam: up close she rears up on her hind legs (a 1.2 s wedge on the floor) and slams her front legs down.</li>
 * <li>Pounce: at range she crouches for 1 s over a mark under her prey, then leaps and lands on the mark.</li>
 * <li>Egg sacs: lays 2 sacs every 10 s (one from her abdomen, one across the arena); each hatches 3 cave spiders
 * after 6 s unless smashed (3 hits). The spiderlings hunt too.</li>
 * <li>Web zone: marks a player's spot (1.5 s warning), then a web slows anyone inside for 8 s.</li>
 * <li>Below 40% health she is frenzied: she runs and bites faster.</li>
 * </ul>
 * Scripted: her vanilla goals are removed. {@link #tick()} decides (prey, attacks); {@link #move()} turns her every
 * tick, holds her still through a tell and flies the pounce.
 */
public final class BroodMother extends BossBehavior {

    private static final Mechanic BITE = Mechanic.of("BROOD_MOTHER", "Bite", 9, Mechanic.Kind.MELEE, false);
    private static final Mechanic SLAM = Mechanic.of("BROOD_MOTHER", "Fang slam", 13, Mechanic.Kind.AREA, true);
    private static final Mechanic POUNCE = Mechanic.of("BROOD_MOTHER", "Pounce", 12, Mechanic.Kind.AREA, true);
    private static final Mechanic SPIDERLING = Mechanic.of("BROOD_MOTHER", "Spiderling bite", 5, Mechanic.Kind.ADD, false);

    private static final Color WEB = Color.fromRGB(235, 235, 235);
    private static final Color DANGER = Color.fromRGB(150, 30, 30);
    /** The egg sac model; without BetterModel a sniffer egg stands in. */
    static final String EGG_MODEL = "occultech_brood_egg";

    // ---- pace (ticks). Decisions run every 5 ticks, so these are multiples of 5.
    /** The spawn clip: she unfolds into her threat display before the first attack. */
    private static final int SPAWN_CLIP = 45;
    private static final int SAC_INTERVAL = 200;
    private static final int HATCH_DELAY = 120;
    /** The last stretch before a sac hatches: it starts to quiver. */
    private static final int HATCH_QUIVER = 40;
    private static final int WEB_INTERVAL = 130;
    private static final int WEB_WARNING = 30;
    private static final int BITE_COOLDOWN = 20;
    private static final int BITE_COOLDOWN_FRENZIED = 16;
    /** From the start of the bite clip to the snap (the rear-back). */
    private static final int BITE_WINDUP = 5;
    private static final int SLAM_COOLDOWN = 110;
    private static final int SLAM_WARNING = 25;
    private static final int SLAM_RECOVER = 15;
    private static final int POUNCE_COOLDOWN = 100;
    private static final int POUNCE_WARNING = 20;
    /** Ticks in the air: the pounce clip's flight (launch at 1.0 s, touchdown at 1.9 s). */
    private static final int LEAP_TICKS = 18;
    private static final int LAND_RECOVER = 10;
    /** A new prey isn't dropped again for this long. */
    private static final int PREY_LOCK = 60;

    // ---- reach (blocks, horizontal from the carrier's centre; her jaws sit about 2 blocks ahead of it)
    private static final double BITE_REACH = 4.0;
    /** She walks in until her prey is this close, then stands and bites. */
    private static final double HOLD = 2.8;
    private static final double SLAM_RANGE = 5.0;
    private static final double SLAM_REACH = 5.5;
    private static final double SLAM_ARC = 120;
    private static final double POUNCE_MIN = 6.0;
    private static final double POUNCE_MAX = 16.0;
    private static final double POUNCE_RADIUS = 2.6;
    private static final double LEAP_APEX = 2.2;
    /** Running speed as a pathfinder multiplier of her 0.37 movement speed: about 5.9 blocks/s, a sprinting player.s pace (6.9 frenzied). */
    private static final double CHASE = 1.0;
    private static final double CHASE_FRENZIED = 1.08;
    private static final double FRENZY_AT = 0.4;
    /** Degrees she can turn in one tick: quick, but a turn you can see. */
    private static final float TURN = 24F;
    /** Her candles go out as she weakens (the model's flame groups; Mythic hides them): knees and flank, then thorax and head, then the pile. */
    private static final double[] SNUFF_AT = {0.75, 0.5, 0.25};

    private record Sac(BossFight.FightObject object, int hatchAt) {}

    private final List<Sac> sacs = new ArrayList<>();
    private final List<CaveSpider> spiderlings = new ArrayList<>();
    private Spider mother;
    @Nullable private Player prey;
    private int preySince;
    /** Until then she stands still (a tell, a landing, the spawn). */
    private int busyUntil = SPAWN_CLIP;
    private int biteReadyAt = SPAWN_CLIP;
    private int biteAt = -1;
    private int slamReadyAt = SPAWN_CLIP + 60;
    private int slamAt = -1;
    @Nullable private Vector slamDirection;
    private int pounceReadyAt = SPAWN_CLIP + 20;
    private int pounceAt = -1;
    @Nullable private Location leapFrom;
    @Nullable private Location leapTo;
    private int leapTick = -1;
    private Location webTarget;
    private int webAt = -1;
    private int snuffed;
    private boolean frenzied;

    public BroodMother(BossFight fight) {
        super(fight);
    }

    @Override
    public void spawn(Location at) {
        mother = fight.spawnBoss(Spider.class, at, s -> {
            fight.label(s, BITE);
            if (!fight.usesMythicBody()) {   // the Mythic body sets these in its mob file and stays unscaled under the model
                s.setCustomName(ChatColor.DARK_RED + "Brood Mother");
                s.setCustomNameVisible(true);
                BossFight.setAttribute(s, Attribute.MAX_HEALTH, 400);
                BossFight.setAttribute(s, Attribute.SCALE, 2.2);
                BossFight.setAttribute(s, Attribute.MOVEMENT_SPEED, 0.37);
                BossFight.setAttribute(s, Attribute.KNOCKBACK_RESISTANCE, 0.6);
                BossFight.setAttribute(s, Attribute.FOLLOW_RANGE, 32);
            }
        });
        // the script hunts: vanilla's spider goals would drop her prey in daylight, wander and leap at random
        Bukkit.getMobGoals().removeAllGoals(mother);
    }

    /** She bites from her own jaws (scripted); the small carrier's vanilla swing never counts. */
    @Override
    public boolean vanillaMelee() {
        return false;
    }

    @Override
    public void onDamagedBy(LivingEntity boss, Player player, double damage) {
        // whoever hurts her while her prey is out of reach becomes her prey
        if (boss != mother || mother == null || !fight.inArena(player) || !hunts(player)) {
            return;
        }
        if (prey == null || (horizontal(prey) > SLAM_RANGE && fight.elapsed() - preySince >= PREY_LOCK)) {
            setPrey(player);
        }
    }

    // ------------------------------------------------------------------------------------------------ every tick

    @Override
    public void move() {
        if (mother == null || !mother.isValid()) {
            return;
        }
        int now = fight.elapsed();
        if (leapTick >= 0) {
            fly();
            return;
        }
        Vector look = null;
        if (slamAt >= 0 && slamDirection != null) {
            look = slamDirection.clone();             // the slam is aimed when it's telegraphed: she doesn't track
        } else if (prey != null && prey.isValid()) {
            look = prey.getLocation().toVector().subtract(mother.getLocation().toVector());
        }
        boolean still = now < busyUntil || slamAt >= 0 || pounceAt >= 0;
        if (still) {
            mother.getPathfinder().stopPathfinding();
            mother.setVelocity(new Vector(0, Math.min(0, mother.getVelocity().getY()), 0));
        }
        // standing, she turns to her prey; running, the pathfinder already points her where she runs
        boolean close = prey != null && prey.isValid() && horizontal(prey) < SLAM_RANGE + 1;
        if (look != null && (still || close || !mother.getPathfinder().hasPath())) {
            turnTo(look, still ? TURN * 1.5F : TURN);
        }
        if (prey != null && prey.isValid()) {
            mother.lookAt(prey.getEyeLocation());     // the head (hi_head) follows within its 30-degree limit
        }
    }

    /** The pounce: a scripted arc from where she launched to the mark, LEAP_TICKS long, then the landing. */
    private void fly() {
        double s = Math.min(1.0, (leapTick + 1) / (double) LEAP_TICKS);
        Vector next = leapFrom.toVector().add(leapTo.toVector().subtract(leapFrom.toVector()).multiply(s));
        next.setY(next.getY() + 4 * LEAP_APEX * s * (1 - s));
        Vector step = next.subtract(mother.getLocation().toVector());
        if (step.length() > 1.6) {
            step.normalize().multiply(1.6);
        }
        mother.setVelocity(step);
        Vector flat = leapTo.toVector().subtract(leapFrom.toVector()).setY(0);
        turnTo(flat, TURN * 2);                     // in the air she faces the way she flies
        leapTick++;
        boolean down = leapTick > LEAP_TICKS / 2 && mother.isOnGround();
        if (leapTick >= LEAP_TICKS + 4 || (leapTick >= LEAP_TICKS && down)) {
            land();
        }
    }

    private void land() {
        leapTick = -1;
        leapFrom = null;
        leapTo = null;
        busyUntil = fight.elapsed() + LAND_RECOVER;
        Location at = mother.getLocation();
        mother.setVelocity(new Vector(0, Math.min(0, mother.getVelocity().getY()), 0));
        at.getWorld().playSound(at, Sound.ENTITY_SPIDER_STEP, 2F, 0.5F);
        at.getWorld().playSound(at, Sound.BLOCK_MUD_BREAK, 1.5F, 0.6F);
        at.getWorld().spawnParticle(Particle.BLOCK, at, 40, 1.8, 0.1, 1.8, 0.1, Material.COBWEB.createBlockData());
        at.getWorld().spawnParticle(Particle.CLOUD, at, 12, 1.5, 0.1, 1.5, 0.02);
        for (Player player : fight.players()) {
            Vector off = player.getLocation().toVector().subtract(at.toVector());
            if (Math.abs(off.getY()) < 2.5 && off.setY(0).length() <= POUNCE_RADIUS) {
                fight.hit(player, POUNCE, mother);
                Vector away = off.lengthSquared() > 1e-4 ? off.normalize() : new Vector(0, 0, 0);
                player.setVelocity(away.multiply(0.6).setY(0.35));
            }
        }
    }

    private void turnTo(Vector direction, float maxStep) {
        Vector flat = direction.clone().setY(0);
        if (flat.lengthSquared() < 1e-6) {
            return;
        }
        float want = (float) Math.toDegrees(Math.atan2(-flat.getX(), flat.getZ()));
        float have = mother.getBodyYaw();
        float delta = wrap(want - have);
        float yaw = have + Math.max(-maxStep, Math.min(maxStep, delta));
        mother.setRotation(yaw, 0F);
        mother.setBodyYaw(yaw);
    }

    private static float wrap(float degrees) {
        float d = degrees % 360F;
        if (d >= 180F) {
            d -= 360F;
        } else if (d < -180F) {
            d += 360F;
        }
        return d;
    }

    // ------------------------------------------------------------------------------------------------ decisions

    @Override
    public void tick() {
        int now = fight.elapsed();
        boolean alive = mother != null && mother.isValid();

        if (every(SAC_INTERVAL)) {
            layEggs(now);
        }
        if (alive) {
            double left = mother.getHealth() / mother.getAttribute(Attribute.MAX_HEALTH).getValue();
            // after a restart the resumed fight sees the low health again and puts the candles out again
            while (snuffed < SNUFF_AT.length && left < SNUFF_AT[snuffed]) {
                fight.playAction(mother, "SNUFF_" + Math.round(SNUFF_AT[snuffed] * 100));
                snuffed++;
            }
            if (!frenzied && left < FRENZY_AT) {
                frenzied = true;
                fight.playAction(mother, "FRENZY");
                fight.broadcast("&4The Brood Mother shrieks - she is frenzied!");
            }
        }
        tickSacs(now);
        tickSpiderlings();
        tickWeb(now);
        if (!alive) {
            return;
        }

        choosePrey(now);
        if (biteAt >= 0 && now >= biteAt) {
            snap();
        }
        if (slamAt >= 0 && now >= slamAt) {
            slam(now);
        }
        if (pounceAt >= 0 && now >= pounceAt) {
            launch();
        }
        if (prey == null) {
            mother.getPathfinder().stopPathfinding();
            return;
        }
        if (!busy(now)) {
            attack(now);
        }
        if (!busy(now) && leapTick < 0) {
            double distance = horizontal(prey);
            if (distance > HOLD) {
                mother.getPathfinder().moveTo(prey.getLocation(), frenzied ? CHASE_FRENZIED : CHASE);
            } else {
                mother.getPathfinder().stopPathfinding();
            }
        }
    }

    private boolean busy(int now) {
        return now < busyUntil || slamAt >= 0 || pounceAt >= 0 || leapTick >= 0;
    }

    /** Picks the attack for her prey's range, if one is ready. A bite doesn't stop her walking. */
    private void attack(int now) {
        double distance = horizontal(prey);
        double rise = Math.abs(prey.getLocation().getY() - mother.getLocation().getY());
        if (now >= slamReadyAt && distance <= SLAM_RANGE && rise < 2.5) {
            startSlam(now);
        } else if (now >= pounceReadyAt && distance >= POUNCE_MIN && distance <= POUNCE_MAX && rise < 4) {
            startPounce(now);
        } else if (biteAt < 0 && now >= biteReadyAt && distance <= BITE_REACH && rise < 2.5 && facing(prey, 75)) {
            biteAt = now + BITE_WINDUP;
            biteReadyAt = now + (frenzied ? BITE_COOLDOWN_FRENZIED : BITE_COOLDOWN);
            fight.playAction(mother, "BITE", prey);
        }
    }

    /**
     * Keeps her prey: a player in the arena she can hunt. With none, the nearest. She trades it for someone much nearer
     * (5 blocks), but never more often than every {@link #PREY_LOCK} ticks.
     */
    private void choosePrey(int now) {
        if (prey != null && (!prey.isValid() || prey.isDead() || !fight.inArena(prey) || !hunts(prey))) {
            prey = null;
        }
        Player nearest = null;
        double best = Double.MAX_VALUE;
        for (Player player : fight.players()) {
            if (!hunts(player)) {
                continue;
            }
            double d = horizontal(player);
            if (d < best) {
                best = d;
                nearest = player;
            }
        }
        if (prey == null) {
            if (nearest != null) {
                setPrey(nearest);
            }
        } else if (nearest != null && nearest != prey && now - preySince >= PREY_LOCK && best + 5 < horizontal(prey)) {
            setPrey(nearest);
        }
        if (prey != null && mother.getTarget() != prey) {
            mother.setTarget(prey);                   // for Mythic targeters and the engine's anti-pillar
        }
    }

    private void setPrey(Player player) {
        if (player == prey) {
            return;
        }
        prey = player;
        preySince = fight.elapsed();
        mother.setTarget(player);
    }

    private static boolean hunts(Player player) {
        return switch (player.getGameMode()) {
            case SURVIVAL, ADVENTURE -> true;
            default -> false;
        };
    }

    // ---- bite

    private void snap() {
        biteAt = -1;
        if (prey == null || !prey.isValid()) {
            return;
        }
        double rise = Math.abs(prey.getLocation().getY() - mother.getLocation().getY());
        if (horizontal(prey) <= BITE_REACH + 0.5 && rise < 2.5 && facing(prey, 80)) {
            fight.hit(prey, BITE, mother);
            prey.getWorld().playSound(prey.getLocation(), Sound.ENTITY_SPIDER_HURT, 1F, 0.6F);
        }
    }

    // ---- fang slam

    private void startSlam(int now) {
        slamAt = now + SLAM_WARNING;
        slamReadyAt = now + SLAM_COOLDOWN;
        biteAt = -1;
        slamDirection = prey.getLocation().toVector().subtract(mother.getLocation().toVector()).setY(0);
        if (slamDirection.lengthSquared() < 1e-4) {
            slamDirection = mother.getLocation().getDirection().setY(0);
        }
        FloorDecals.sector(fight, mother.getLocation(), slamDirection, SLAM_REACH, SLAM_ARC, SLAM_WARNING, DANGER);
        fight.playAction(mother, "SLAM_PREPARE", prey);
        mother.getWorld().playSound(mother.getLocation(), Sound.ENTITY_SPIDER_AMBIENT, 2F, 0.45F);
    }

    private void slam(int now) {
        slamAt = -1;
        busyUntil = now + SLAM_RECOVER;
        Location at = mother.getLocation();
        Vector dir = slamDirection == null ? at.getDirection().setY(0) : slamDirection.clone();
        slamDirection = null;
        if (dir.lengthSquared() < 1e-6) {
            return;
        }
        dir.normalize();
        double cos = Math.cos(Math.toRadians(SLAM_ARC / 2));
        for (Player player : fight.players()) {
            Vector off = player.getLocation().toVector().subtract(at.toVector());
            if (Math.abs(off.getY()) > 2.5) {
                continue;
            }
            off.setY(0);
            double d = off.length();
            if (d <= SLAM_REACH && (d < 1.0 || off.clone().normalize().dot(dir) >= cos)) {
                fight.hit(player, SLAM, mother);
                player.setVelocity(off.lengthSquared() > 1e-4 ? off.normalize().multiply(0.9).setY(0.4) : new Vector(0, 0.5, 0));
            }
        }
        Location impact = at.clone().add(dir.clone().multiply(3));
        at.getWorld().playSound(impact, Sound.ENTITY_RAVAGER_ATTACK, 1.5F, 0.7F);
        at.getWorld().playSound(impact, Sound.BLOCK_ROOTED_DIRT_BREAK, 2F, 0.5F);
        at.getWorld().spawnParticle(Particle.BLOCK, impact, 40, 1.4, 0.1, 1.4, 0.1, Material.COARSE_DIRT.createBlockData());
        at.getWorld().spawnParticle(Particle.SWEEP_ATTACK, impact.clone().add(0, 0.5, 0), 3, 1, 0.1, 1, 0);
    }

    // ---- pounce

    private void startPounce(int now) {
        pounceAt = now + POUNCE_WARNING;
        pounceReadyAt = now + POUNCE_COOLDOWN;
        biteAt = -1;
        leapTo = prey.getLocation().clone();
        fight.telegraph(leapTo, POUNCE_RADIUS, POUNCE_WARNING + LEAP_TICKS, DANGER, FloorDecals.Mark.DIVE);
        fight.playAction(mother, "POUNCE_PREPARE", prey);
        mother.getWorld().playSound(mother.getLocation(), Sound.ENTITY_SPIDER_AMBIENT, 1.5F, 0.5F);
        mother.getWorld().spawnParticle(Particle.CRIT, mother.getLocation().add(0, 1, 0), 25, 0.6, 0.4, 0.6, 0.1);
    }

    private void launch() {
        pounceAt = -1;
        if (leapTo == null) {
            return;
        }
        leapFrom = mother.getLocation().clone();
        // she lands with her body on the mark; a mark beyond reach or off the arena is pulled in
        Vector reach = leapTo.toVector().subtract(leapFrom.toVector());
        if (reach.clone().setY(0).length() > POUNCE_MAX + 2) {
            leapTo = leapFrom.clone().add(reach.setY(0).normalize().multiply(POUNCE_MAX + 2));
        }
        leapTick = 0;
        mother.getWorld().playSound(leapFrom, Sound.ENTITY_SPIDER_STEP, 2F, 0.7F);
        mother.getWorld().spawnParticle(Particle.BLOCK, leapFrom, 20, 1.2, 0.1, 1.2, 0.1, Material.COBWEB.createBlockData());
    }

    // ---- web

    private void tickWeb(int now) {
        if (every(WEB_INTERVAL) && mother != null && mother.isValid()) {
            Player target = fight.randomPlayer();
            if (target != null) {
                webTarget = target.getLocation();
                webAt = now + WEB_WARNING;
                fight.telegraph(webTarget, 3, WEB_WARNING, WEB, FloorDecals.Mark.WEB);
                fight.playAction(mother, "WEB_PREPARE", target);
                target.playSound(target.getLocation(), Sound.ENTITY_SPIDER_AMBIENT, 1F, 0.6F);
            }
        }
        if (now == webAt) {
            fight.addHazard(webTarget, 3, 160, WEB, FloorDecals.Zone.WEB,
                player -> player.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 40, 1, false, true)));
            webTarget.getWorld().spawnParticle(Particle.BLOCK, webTarget, 30, 1.5, 0.1, 1.5, Material.COBWEB.createBlockData());
        }
    }

    // ---- egg sacs and spiderlings

    private void layEggs(int now) {
        for (int i = 0; i < 2; i++) {
            Location spot = i == 0 ? behindHer() : null;
            Location at = spot != null ? spot : fight.randomPoint(3, Math.min(8, fight.radius() - 2));
            at.setYaw((float) (Math.random() * 360));
            BossFight.FightObject sac = fight.spawnObject(at, EGG_MODEL, Material.SNIFFER_EGG, 1.3F, 1.5F, 1.6F, 3,
                () -> burst(at));
            sac.sounds(Sound.BLOCK_SNIFFER_EGG_CRACK, Sound.ENTITY_TURTLE_EGG_BREAK, null);
            sacs.add(new Sac(sac, now + HATCH_DELAY));
        }
        fight.broadcast("&7The Brood Mother lays egg sacs. &fSmash them before they hatch!");
        if (mother != null && mother.isValid()) {
            fight.playAction(mother, "EGG_SAC");
        }
    }

    /** Where her abdomen is: 3 blocks behind her, if that's still well inside the arena. */
    @Nullable
    private Location behindHer() {
        if (mother == null || !mother.isValid()) {
            return null;
        }
        Location at = mother.getLocation();
        Vector back = at.getDirection().setY(0);
        if (back.lengthSquared() < 1e-4) {
            return null;
        }
        Location spot = at.clone().subtract(back.normalize().multiply(3));
        return spot.distance(fight.center()) <= fight.radius() - 2 ? spot.add(0, 1, 0) : null;
    }

    private void burst(Location at) {
        at.getWorld().playSound(at, Sound.ENTITY_SLIME_SQUISH, 1.2F, 0.6F);
        at.getWorld().spawnParticle(Particle.ITEM_SLIME, at.clone().add(0, 0.5, 0), 20, 0.4, 0.3, 0.4, 0.05);
    }

    private void tickSacs(int now) {
        sacs.removeIf(sac -> {
            if (!sac.object().isAlive()) {
                return true;
            }
            if (now >= sac.hatchAt()) {
                Location at = sac.object().location();
                sac.object().retire("hatch", 12L);   // the sac splits open as the spiderlings climb out
                hatch(at);
                return true;
            }
            if (now == sac.hatchAt() - HATCH_QUIVER) {
                sac.object().animate("quiver");
                at(sac).getWorld().playSound(at(sac), Sound.BLOCK_SNIFFER_EGG_CRACK, 0.8F, 1.4F);
            }
            at(sac).getWorld().spawnParticle(Particle.ITEM_SLIME, at(sac), 1, 0.2, 0.2, 0.2, 0);
            return false;
        });
    }

    private static Location at(Sac sac) {
        return sac.object().location();
    }

    private void hatch(Location at) {
        at.getWorld().playSound(at, Sound.ENTITY_TURTLE_EGG_HATCH, 1F, 0.8F);
        at.getWorld().spawnParticle(Particle.BLOCK, at, 20, 0.3, 0.3, 0.3, Material.COBWEB.createBlockData());
        for (int i = 0; i < 3; i++) {
            CaveSpider spider = fight.spawnAdd(CaveSpider.class, at, s -> {
                BossFight.setAttribute(s, Attribute.MAX_HEALTH, 16);
                s.setHealth(12);
                fight.label(s, SPIDERLING);
            });
            if (spider != null) {
                spiderlings.add(spider);
                Player target = fight.nearestPlayer(at);
                if (target != null && hunts(target)) {
                    spider.setTarget(target);
                }
            }
        }
    }

    /** Spiderlings drop their target in daylight like any spider: they get the nearest player back. */
    private void tickSpiderlings() {
        spiderlings.removeIf(spider -> !spider.isValid() || spider.isDead());
        for (CaveSpider spider : spiderlings) {
            if (!(spider.getTarget() instanceof Player p) || !p.isValid() || !fight.inArena(p) || !hunts(p)) {
                Player target = fight.nearestPlayer(spider.getLocation());
                if (target != null && hunts(target)) {
                    spider.setTarget(target);
                }
            }
        }
    }

    // ---- geometry

    private double horizontal(Player player) {
        Location a = player.getLocation();
        Location b = mother.getLocation();
        double dx = a.getX() - b.getX();
        double dz = a.getZ() - b.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }

    /** Whether {@code player} is within {@code degrees} of where her body faces. */
    private boolean facing(Player player, double degrees) {
        Vector to = player.getLocation().toVector().subtract(mother.getLocation().toVector()).setY(0);
        if (to.lengthSquared() < 1.0) {
            return true;
        }
        double yaw = Math.toRadians(mother.getBodyYaw());
        Vector ahead = new Vector(-Math.sin(yaw), 0, Math.cos(yaw));
        return to.normalize().dot(ahead) >= Math.cos(Math.toRadians(degrees));
    }
}
