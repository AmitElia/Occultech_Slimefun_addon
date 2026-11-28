package io.github.amitelia.occultech.boss.tier3;

import io.github.amitelia.occultech.core.Tasks;

import io.github.amitelia.occultech.boss.FloorDecals;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;

import org.bukkit.ChatColor;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.Arrow;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Mannequin;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EntityEquipment;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossBehavior;
import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.Prop;
import io.github.amitelia.occultech.boss.tier2.Abyss;
import io.github.amitelia.occultech.core.Keys;
import io.papermc.paper.datacomponent.item.ResolvableProfile;

/**
 * Tier-3 mini-boss (Infinity gear): a player model (Mannequin) that becomes whoever it fights.
 * <ul>
 * <li>The arrival: a blank porcelain mannequin floats down on glowing strings for 4.5 s and can't be hurt. On
 * touchdown the strings snap and its target's skin develops over it from the head down.</li>
 * <li>It wears the skin of the player hurting it most (or its target) with their gear - never their actual items - and
 * fights like the weapon they hold: melee for blades, arrows for bows, a fire cone for the flame weapons. Before each
 * blow a string drops onto its wrist and yanks the arm up (the tell); the blow lands as the slash comes down.</li>
 * <li>Echo: it remembers where its target walked for 5s. The path is marked on the floor, then a dark copy claws up out
 * of the floor and runs it, leaving fading afterimages, and strikes whoever is on it as it passes. Standing still or
 * retracing your steps is punished.</li>
 * <li>Reflection: it glows white for 3s; hits taken then do nothing and are partly thrown back. Stop attacking.</li>
 * <li>Shattered mirror at half health: one reflection per player, each wearing that player's face. Only its owner can
 * break it, and the Doppelganger can't be hurt until every reflection is gone.</li>
 * <li>Death: the skin drains back to porcelain and the strings come down and haul it up.</li>
 * </ul>
 * With BetterModel (and its player-animation module) the body is the model {@code occultech_doppelganger}, its
 * player-limb bones drawing the copied player's skin and armor; without, the Mannequin itself wears the skin and gear.
 * It carries the copied player's exact name. A Mannequin has no AI, so this script moves it. Takes a tenth of the
 * damage dealt.
 */
public final class Doppelganger extends BossBehavior {

    private static final io.github.amitelia.occultech.boss.Mechanic REFLECT = io.github.amitelia.occultech.boss.Mechanic.of("DOPPELGANGER", "Reflected damage", 22, io.github.amitelia.occultech.boss.Mechanic.Kind.MAGIC, false);
    private static final io.github.amitelia.occultech.boss.Mechanic REFLECTION = io.github.amitelia.occultech.boss.Mechanic.of("DOPPELGANGER", "Reflection's blow", 41, io.github.amitelia.occultech.boss.Mechanic.Kind.MELEE, false);

    private static final double HEALTH = 260;
    private static final double ARMOR = 0.1;
    private static final io.github.amitelia.occultech.boss.Mechanic MELEE_HIT = io.github.amitelia.occultech.boss.Mechanic.of("DOPPELGANGER", "Mirrored blow", 39, io.github.amitelia.occultech.boss.Mechanic.Kind.MELEE, false);
    private static final io.github.amitelia.occultech.boss.Mechanic ARROW_DAMAGE = io.github.amitelia.occultech.boss.Mechanic.of("DOPPELGANGER", "Mirrored arrow", 38, io.github.amitelia.occultech.boss.Mechanic.Kind.PROJECTILE, false);
    private static final io.github.amitelia.occultech.boss.Mechanic FIRE_DAMAGE = io.github.amitelia.occultech.boss.Mechanic.piercing("DOPPELGANGER", "Mirrored fire", 10, io.github.amitelia.occultech.boss.Mechanic.Kind.ZONE, false);
    private static final io.github.amitelia.occultech.boss.Mechanic ECHO_DAMAGE = io.github.amitelia.occultech.boss.Mechanic.of("DOPPELGANGER", "Echo", 34, io.github.amitelia.occultech.boss.Mechanic.Kind.MAGIC, true);
    private static final double REFLECT_SHARE = 0.3;
    private static final double REFLECTION_HEALTH = 60;
    private static final int ECHO_SAMPLES = 20;
    /** The marked path shows this long before the dark copy runs it. */
    private static final int ECHO_WARNING = 30;
    private static final double ECHO_REACH = 1.6;
    private static final double ECHO_SPEED = 0.45;
    /** The dark copy skips ahead to a point it hasn't reached in this many ticks (blocked, or a point taken mid-jump). */
    private static final int ECHO_POINT_TICKS = 20;

    // ---- the models (session 8 of docs/art/bosses/doppelganger/overhaul): clip timings from session 7 -------------
    static final String MODEL = "occultech_doppelganger";
    static final String ECHO_MODEL = "occultech_doppelganger_echo";
    static final String GHOST_MODEL = "occultech_doppelganger_echo_ghost";
    /** The descent: touchdown at 4.5 s; it can be hurt from 5.0 s (skin developed); it fights from 5.9 s. */
    private static final int LAND = 90;
    private static final int HURTABLE = 100;
    private static final int READY = 118;
    /** The vanilla body floats down from this high (the model's own clip does it otherwise). */
    private static final double DROP = 4.0;
    private static final String[] STRANDS = {"knee_l", "knee_r", "wrist_l", "wrist_r", "back", "head"};
    /** Its shells from the head down, and the tick (from touchdown + 6) each one comes off as the skin develops. */
    private static final String[] SHELLS = {"head", "chest", "right_arm", "left_arm", "waist", "right_forearm",
        "left_forearm", "hip", "right_leg", "left_leg", "right_foreleg", "left_foreleg"};
    private static final int[] SHELL_OFF = {0, 2, 3, 3, 4, 5, 5, 6, 7, 7, 9, 9};
    /** The strike clip: the blow lands at 0.55 s; the wrist's string goes at 0.6 s. The bow looses at 1.18 s. */
    private static final int STRIKE_CONTACT = 11;
    private static final int STRIKE_LENGTH = 20;
    private static final int BOW_RELEASE = 24;
    // the strings' and eyes' tints (session 6), BetterModel names with the glow_ tag dropped
    private static final int CALM = 0xE8D6FF;
    private static final int TELL = 0xFFF6E0;
    private static final int DYING = 0xB08CFF;
    private static final int HUNTING = 0xCC78FF;
    private static final int STRIKING = 0xFFBAF6;
    private static final int[] GHOST_FADE = {0xFFFFFF, 0xB0A8CE, 0x686284};
    /** An afterimage every 6 ticks of the run, stepping its tint down every 6, gone after 1.5 s (its sink). */
    private static final int GHOST_EVERY = 6;
    private static final int GHOST_LIFE = 30;

    private enum Stance { MELEE, RANGED, FIRE }

    private static final org.bukkit.NamespacedKey SLIMEFUN_ID = new org.bukkit.NamespacedKey("slimefun", "slimefun_item");

    private Mannequin body;
    private Player target;
    private Stance stance = Stance.MELEE;
    private int nextMelee;
    private final Deque<Location> trail = new ArrayDeque<>();
    private List<Location> echo = List.of();
    private int echoIndex = -1;
    /** Ticks the dark copy has spent heading for its current point, and the tick its run must be over by. */
    private int shadeStepTicks;
    private int shadeDeadline;
    private int echoStart = -1;
    @javax.annotation.Nullable private Mannequin shade;
    @javax.annotation.Nullable private Prop shadeModel;
    private final Set<UUID> echoHit = new HashSet<>();
    private int reflectingUntil = -1;
    private double lastIncoming;
    private boolean shattered;
    private final Map<Mannequin, Player> reflections = new HashMap<>();

    /** The body's model (null: the Mannequin's own look), the tick of its arrival, and when it is free to act again. */
    @javax.annotation.Nullable private Prop model;
    private int born;
    private int busyUntil;
    private int nextFlinch;
    private final TreeMap<Integer, List<Runnable>> later = new TreeMap<>();
    private final List<Prop> ghosts = new ArrayList<>();
    private int ghostCount;
    private boolean glowOn;
    @javax.annotation.Nullable private UUID skinned;

    public Doppelganger(BossFight fight) {
        super(fight);
    }

    @Override
    public void spawn(Location at) {
        target = fight.nearestPlayer(at);
        born = fight.elapsed();
        body = fight.spawnBoss(Mannequin.class, at.clone().add(0, 1, 0), m -> {
            m.setCustomName(ChatColor.WHITE + "The Doppelganger");
            m.setCustomNameVisible(false);                 // no name while it descends: it isn't anyone yet
            m.setDescription(net.kyori.adventure.text.Component.empty());
            BossFight.setAttribute(m, Attribute.MAX_HEALTH, HEALTH);
        });
        model = fight.wearModel(MODEL, body, target);
        skinned = target == null ? null : target.getUniqueId();
        if (model != null) {
            descendModelled();
        } else {
            // the vanilla body floats down itself (no gravity, set down a little each tick)
            body.setGravity(false);
            Tasks.teleport(body, body.getLocation().add(0, DROP, 0));
        }
        body.getWorld().playSound(body.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_RESONATE, 1.6F, 0.6F);
    }

    /** The model's arrival: strings and porcelain shells shown, then snapped and shed on cue. */
    private void descendModelled() {
        for (String s : STRANDS) {
            model.showPart("strand_" + s);
        }
        for (String s : SHELLS) {
            model.showPart("blank_" + s);
        }
        tintStrands(CALM);
        model.brightness(12, 15);                       // lit by its own strings as it comes down
        model.animate("spawn");
        int land = born + LAND;
        for (int i = 0; i < STRANDS.length; i++) {
            String strand = "strand_" + STRANDS[i];
            at(land + 6 + i, () -> {
                model.hidePart(strand);
                body.getWorld().playSound(body.getLocation(), Sound.BLOCK_TRIPWIRE_DETACH, 1F, 1.4F + STRANDS.length * 0.05F);
            });
        }
        at(land, () -> body.getWorld().spawnParticle(Particle.END_ROD, body.getLocation().add(0, 1, 0), 30, 0.4, 0.6, 0.4, 0.06));
        for (int i = 0; i < SHELLS.length; i++) {
            String shell = "blank_" + SHELLS[i];
            at(land + 6 + SHELL_OFF[i], () -> model.hidePart(shell));
        }
        at(land + 16, () -> model.brightness(-1, -1));
    }

    /** Self-test: whether it is still descending (can't be hurt). */
    public boolean descending() {
        return fight.elapsed() < born + HURTABLE;
    }

    /** Self-test: whether the body is the model. */
    public boolean modelled() {
        return model != null;
    }

    @Override
    public double modifyIncomingDamage(LivingEntity boss, double damage) {
        if (boss != body) {
            return damage;
        }
        lastIncoming = damage;
        if (descending() || fight.elapsed() < reflectingUntil || liveReflections() > 0) {
            boss.getWorld().spawnParticle(Particle.END_ROD, boss.getLocation().add(0, 1.2, 0), 6, 0.3, 0.5, 0.3, 0.05);
            return 0;
        }
        return damage * ARMOR;
    }

    @Override
    public void onDamagedBy(LivingEntity boss, Player player, double damage) {
        if (boss != body) {
            return;
        }
        int now = fight.elapsed();
        if (now < reflectingUntil) {
            fight.hit(player, REFLECT, Math.min(REFLECT.damage(), lastIncoming * REFLECT_SHARE), body);
            player.getWorld().playSound(player.getLocation(), Sound.BLOCK_GLASS_BREAK, 1F, 1.6F);
        } else if (model != null && now >= busyUntil && now >= nextFlinch && !descending()) {
            nextFlinch = now + 20;
            model.animate("flinch");
        }
    }

    @Override
    public boolean usesAntiPillar() {
        return stance == Stance.MELEE;
    }

    @Override
    public void onBossDeath(LivingEntity boss) {
        if (model == null || boss != body) {
            return;
        }
        Prop corpse = fight.corpse(boss);
        if (corpse == null) {
            return;
        }
        // the death clip (3.6 s): the porcelain comes back from the feet up, then the strings drop and haul it away
        Location at = boss.getLocation();
        for (int i = SHELLS.length - 1; i >= 0; i--) {
            String shell = "blank_" + SHELLS[i];
            long delay = 11 + (SHELL_OFF[SHELL_OFF.length - 1] - SHELL_OFF[i]);
            io.github.amitelia.occultech.core.Tasks.at(at, () -> corpse.showPart(shell), delay);
        }
        io.github.amitelia.occultech.core.Tasks.at(at, () -> {
            for (String s : STRANDS) {
                corpse.showPart("strand_" + s);
            }
            corpse.tint(DYING, strandNames());
        }, 20);
    }

    // ------------------------------------------------------------------ every tick: it walks

    @Override
    public void move() {
        int now = fight.elapsed();
        while (!later.isEmpty() && later.firstKey() <= now) {
            later.pollFirstEntry().getValue().forEach(Runnable::run);
        }
        if (now < born + READY) {
            if (model == null && body.isValid() && now <= born + LAND) {
                // the vanilla descent: an even drift down to the floor by touchdown
                Tasks.teleport(body, body.getLocation().subtract(0, DROP / LAND, 0));
                if (now == born + LAND) {
                    body.setGravity(true);
                }
            }
            if (alive(target) && body.isValid()) {
                Abyss.face(body, target.getLocation());
            }
        } else if (body.isValid() && alive(target)) {
            if (now < busyUntil) {
                Abyss.face(body, target.getLocation());     // stands its ground while it strikes or draws
            } else {
                double keep = switch (stance) {
                    case MELEE -> 1.5;
                    case RANGED -> 10;
                    case FIRE -> 4;
                };
                Abyss.walk(body, target.getLocation(), stance == Stance.MELEE ? 0.3 : 0.24, keep);
            }
        }
        runShade();
        reflections.entrySet().removeIf(entry -> !entry.getKey().isValid() || entry.getKey().isDead());
        reflections.forEach((reflection, owner) -> {
            if (alive(owner)) {
                Abyss.walk(reflection, owner.getLocation(), 0.28, 1.5);
            }
        });
    }

    private void at(int tick, Runnable action) {
        later.computeIfAbsent(tick, k -> new ArrayList<>()).add(action);
    }

    // ------------------------------------------------------------------ every step: it fights

    @Override
    public void tick() {
        if (!body.isValid()) {
            return;
        }
        int now = fight.elapsed();
        if (now < born + READY) {
            return;                                         // still arriving
        }
        if (!body.isCustomNameVisible()) {
            body.setCustomNameVisible(true);
            if (alive(target)) {
                become(target);
            }
        }
        if (every(200) || !alive(target)) {
            Player top = fight.topDamager();
            Player next = top != null ? top : fight.nearestPlayer(body.getLocation());
            if (next != null && next != target) {
                target = next;
                become(target);
            } else if (next != null) {
                stance = stanceFor(next);
            }
        }
        if (!alive(target)) {
            return;
        }
        if (every(40)) {
            // the target may have changed armor or weapon mid-fight: keep copying it (the model reads it live)
            if (model == null) {
                dress(body, target);
            }
            stance = stanceFor(target);
        }
        if (every(5)) {
            trail.addLast(target.getLocation());
            while (trail.size() > ECHO_SAMPLES) {
                trail.removeFirst();
            }
        }

        attack(now);
        reflectionsAttack(now);

        if (every(300) && echoIndex < 0 && echoStart < 0 && trail.size() >= ECHO_SAMPLES / 2) {
            echo = new ArrayList<>(trail);
            echoStart = now + ECHO_WARNING;
            for (int i = 0; i < echo.size(); i += 2) {
                FloorDecals.patch(fight, echo.get(i), 0.9, ECHO_WARNING + echo.size() * 3 + 20, FloorDecals.Zone.SHADOW);
            }
            echoHit.clear();
            fight.broadcast("&8Your echo is about to walk again - &fget off the dark path.");
        }
        if (echoStart >= 0 && now >= echoStart) {
            echoStart = -1;
            summonShade(target);
        }

        if (every(360) && now >= reflectingUntil && liveReflections() == 0) {
            reflectingUntil = now + 60;
            glowing(true);
            if (model != null) {
                model.animate("reflection");
                busyUntil = now + 60;
            }
            fight.broadcast("&fThe Doppelganger becomes a mirror - &7stop attacking!");
            body.getWorld().playSound(body.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_RESONATE, 2F, 1.4F);
        }
        if (reflectingUntil >= 0 && now >= reflectingUntil && liveReflections() == 0) {
            glowing(false);
        }

        if (!shattered && fight.healthFraction() < 0.5) {
            shattered = true;
            shatter();
        }
    }

    private void glowing(boolean on) {
        if (glowOn == on) {
            return;
        }
        glowOn = on;
        if (model != null) {
            model.glow(on, 0xFFFFFF);
        } else {
            body.setGlowing(on);
        }
    }

    private void attack(int now) {
        switch (stance) {
            case MELEE -> {
                if (now >= nextMelee && now >= busyUntil && target.getLocation().distanceSquared(body.getLocation()) <= 9) {
                    if (model == null) {
                        nextMelee = now + 20;
                        body.swingMainHand();
                        fight.hit(target, MELEE_HIT, body);
                        return;
                    }
                    // the tell: a string drops onto its wrist and yanks the arm up; the blow lands as the slash comes down
                    nextMelee = now + STRIKE_LENGTH + 6;
                    busyUntil = now + STRIKE_LENGTH;
                    Player struck = target;
                    model.showPart("strand_wrist_r");
                    model.tint(TELL, "strand_wrist_r");
                    model.animate("strike");
                    body.getWorld().playSound(body.getLocation(), Sound.BLOCK_TRIPWIRE_ATTACH, 1.2F, 1.8F);
                    at(now + STRIKE_CONTACT, () -> {
                        if (alive(struck) && body.isValid() && struck.getLocation().distanceSquared(body.getLocation()) <= 3.4 * 3.4) {
                            body.swingMainHand();
                            fight.hit(struck, MELEE_HIT, body);
                        }
                    });
                    at(now + STRIKE_CONTACT + 1, () -> model.hidePart("strand_wrist_r"));
                }
            }
            case RANGED -> {
                if (every(30)) {
                    if (model == null) {
                        shoot();
                    } else {
                        busyUntil = now + 30;
                        model.animate("bow");
                        at(now + BOW_RELEASE, this::shoot);
                    }
                }
            }
            case FIRE -> {
                if (model != null && every(20)) {
                    model.animate("fire");
                }
                Location eye = body.getEyeLocation();
                Vector look = target.getEyeLocation().toVector().subtract(eye.toVector()).normalize();
                for (int i = 0; i < 6; i++) {
                    Vector spread = look.clone().add(new Vector(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiply(0.25));
                    eye.getWorld().spawnParticle(Particle.FLAME, eye, 0, spread.getX(), spread.getY(), spread.getZ(), 0.5);
                }
                if (every(10)) {
                    for (Player player : fight.players()) {
                        Vector to = player.getEyeLocation().toVector().subtract(eye.toVector());
                        if (to.length() <= 6.5 && Math.toDegrees(to.angle(look)) <= 30) {
                            fight.hit(player, FIRE_DAMAGE, body);
                            player.setFireTicks(Math.max(player.getFireTicks(), 60));
                        }
                    }
                }
            }
        }
    }

    private void shoot() {
        if (!alive(target) || !body.isValid()) {
            return;
        }
        Vector aim = target.getEyeLocation().toVector().subtract(body.getEyeLocation().toVector()).normalize().multiply(2.4);
        Arrow arrow = body.launchProjectile(Arrow.class, aim);
        arrow.getPersistentDataContainer().set(Keys.DAMAGE, PersistentDataType.DOUBLE, ARROW_DAMAGE.damage());
        fight.label(arrow, ARROW_DAMAGE);
        body.swingMainHand();
    }

    /**
     * The echo: a dark copy of the Doppelganger. With models, an ink figure with violet eyes that claws up out of the
     * floor, runs the marked path leaving fading afterimages, and sinks away at its end; without, the same face in
     * black with a dark outline. It can't be hurt, and it's gone at the end of the path.
     */
    private void summonShade(@javax.annotation.Nullable Player copied) {
        if (echo.isEmpty()) {
            return;
        }
        Location start = echo.get(0).clone();
        shade = fight.spawnExtra(Mannequin.class, start, m -> {
            m.setCustomNameVisible(false);
            m.setDescription(net.kyori.adventure.text.Component.empty());
            m.setInvulnerable(true);
            Keys.setUnhittable(m, true);
            m.setGlowing(true);
            org.bukkit.scoreboard.Team team = shadeTeam();
            if (team != null) {
                team.addEntity(m);
            }
        });
        shadeModel = fight.wearModel(ECHO_MODEL, shade, null);
        if (shadeModel != null) {
            shadeModel.brightness(15, 15);              // full-bright: the violet rim and drips read at night
            shadeModel.tint(HUNTING, "eyes");
            shadeModel.animate("rise");
            Prop risen = shadeModel;
            at(fight.elapsed() + 12, () -> risen.animate("run"));
        } else {
            if (copied != null) {
                shade.setProfile(ResolvableProfile.resolvableProfile(copied.getPlayerProfile()));
            }
            EntityEquipment gear = shade.getEquipment();
            gear.setChestplate(dark(Material.LEATHER_CHESTPLATE));
            gear.setLeggings(dark(Material.LEATHER_LEGGINGS));
            gear.setBoots(dark(Material.LEATHER_BOOTS));
        }
        echoIndex = 1;
        shadeStepTicks = 0;
        ghostCount = 0;
        shadeDeadline = fight.elapsed() + echo.size() * ECHO_POINT_TICKS + 40;   // it never outstays its path
        start.getWorld().playSound(start, Sound.ENTITY_WARDEN_SONIC_CHARGE, 1.5F, 1.6F);
    }

    /** Self-test: the dark copy runs this path now. */
    public void echoForTest(List<Location> path) {
        echo = new ArrayList<>(path);
        echoHit.clear();
        summonShade(null);
    }

    /** Self-test: whether the dark copy is out. */
    public boolean shadeActive() {
        return shade != null;
    }

    /** Every tick: the dark copy runs the path, striking whoever it passes (once each). */
    private void runShade() {
        if (shade == null) {
            return;
        }
        int now = fight.elapsed();
        if (!shade.isValid() || echoIndex < 0 || echoIndex >= echo.size() || now > shadeDeadline) {
            Mannequin gone = shade;
            if (gone.isValid()) {
                gone.getWorld().spawnParticle(Particle.LARGE_SMOKE, gone.getLocation().add(0, 1, 0), 20, 0.3, 0.6, 0.3, 0.02);
                if (shadeModel != null) {
                    shadeModel.animate("sink");             // it sinks back into the floor, then goes
                    at(now + 12, gone::remove);
                } else {
                    gone.remove();
                }
            }
            shade = null;
            shadeModel = null;
            echoIndex = -1;
            return;
        }
        Location next = echo.get(echoIndex);
        Location here = shade.getLocation();
        double dx = next.getX() - here.getX();
        double dz = next.getZ() - here.getZ();
        if (dx * dx + dz * dz < 0.8) {   // reached, by its feet on the floor: the point may be from mid-jump, or a step up
            echoIndex++;
            shadeStepTicks = 0;
        } else if (++shadeStepTicks > ECHO_POINT_TICKS) {
            // stuck on the way (a wall, a ledge): on to the point, so the run always finishes
            Tasks.teleport(shade, next);
            echoIndex++;
            shadeStepTicks = 0;
        } else {
            Abyss.walk(shade, next, ECHO_SPEED, 0);
        }
        Location at = shade.getLocation();
        at.getWorld().spawnParticle(Particle.SQUID_INK, at.clone().add(0, 0.3, 0), 2, 0.2, 0.1, 0.2, 0.01);
        if (shadeModel == null) {
            at.getWorld().spawnParticle(Particle.LARGE_SMOKE, at.clone().add(0, 1.2, 0), 1, 0.2, 0.4, 0.2, 0.01);
        } else if (now % GHOST_EVERY == 0 && shadeStepTicks >= 0 && echoIndex > 1) {
            afterimage(at, now);
        }
        for (Player player : fight.players()) {
            if (!echoHit.contains(player.getUniqueId()) && player.getLocation().distanceSquared(at) <= ECHO_REACH * ECHO_REACH) {
                echoHit.add(player.getUniqueId());
                shade.swingMainHand();
                fight.hit(player, ECHO_DAMAGE, body);
                if (shadeModel != null) {
                    Prop striking = shadeModel;
                    striking.animate("strike");
                    striking.tint(STRIKING, "eyes");
                    at(now + 10, () -> {
                        striking.animate("run");
                        striking.tint(HUNTING, "eyes");
                    });
                }
            }
        }
    }

    /** An afterimage where the echo is: a ghost frozen in its stride, dimming in three steps, then sinking away. */
    private void afterimage(Location at, int now) {
        Location spot = at.clone();
        spot.setPitch(0F);
        Prop ghost = fight.prop(GHOST_MODEL, spot);
        if (ghost == null) {
            return;
        }
        ghostCount++;
        ghost.brightness(15, 15);
        ghost.animate(ghostCount % 2 == 0 ? "fade_run" : "fade_run2");
        ghost.tint(HUNTING, "eyes");
        ghosts.add(ghost);
        for (int step = 0; step < GHOST_FADE.length; step++) {
            int rgb = GHOST_FADE[step];
            at(now + step * GHOST_EVERY, () -> ghost.tintAll(rgb));
        }
        at(now + GHOST_LIFE, () -> {
            ghost.remove();
            ghosts.remove(ghost);
        });
    }

    private static ItemStack dark(Material leather) {
        ItemStack item = new ItemStack(leather);
        org.bukkit.inventory.meta.LeatherArmorMeta meta = (org.bukkit.inventory.meta.LeatherArmorMeta) item.getItemMeta();
        meta.setColor(Color.fromRGB(16, 12, 22));
        item.setItemMeta(meta);
        return item;
    }

    /**
     * A scoreboard team only for the outline colour of the dark copy (violet). Folia has no scoreboard API: there the
     * outline stays the default white (null).
     */
    @javax.annotation.Nullable
    private static org.bukkit.scoreboard.Team shadeTeam() {
        if (io.github.amitelia.occultech.core.Tasks.folia()) {
            return null;
        }
        org.bukkit.scoreboard.Scoreboard board = org.bukkit.Bukkit.getScoreboardManager().getMainScoreboard();
        org.bukkit.scoreboard.Team team = board.getTeam("occultech_shade");
        if (team == null) {
            team = board.registerNewTeam("occultech_shade");
            team.color(net.kyori.adventure.text.format.NamedTextColor.DARK_PURPLE);
        }
        return team;
    }

    private void shatter() {
        glowing(true);
        if (model != null) {
            model.animate("shatter");
            busyUntil = fight.elapsed() + 24;
        }
        body.getWorld().playSound(body.getLocation(), Sound.BLOCK_GLASS_BREAK, 2F, 0.5F);
        fight.broadcast("&fThe mirror shatters - &7a reflection hunts each of you. Only you can break your own!");
        for (Player player : fight.players()) {
            Mannequin reflection = fight.spawnAdd(Mannequin.class, player.getLocation().add(player.getLocation().getDirection().setY(0).normalize().multiply(-3)), m -> {
                m.setCustomName(ChatColor.GRAY + player.getName() + "'s reflection");
                m.setCustomNameVisible(true);
                m.setDescription(net.kyori.adventure.text.Component.empty());
                m.setProfile(ResolvableProfile.resolvableProfile(player.getPlayerProfile()));
                dress(m, player);
                BossFight.setAttribute(m, Attribute.MAX_HEALTH, REFLECTION_HEALTH);
                m.setHealth(REFLECTION_HEALTH);
                m.getPersistentDataContainer().set(Keys.OWNED_BY, PersistentDataType.STRING, player.getUniqueId().toString());
            });
            if (reflection != null) {
                reflections.put(reflection, player);
            }
        }
    }

    private void reflectionsAttack(int now) {
        if (now % 20 != 0) {
            return;
        }
        reflections.forEach((reflection, owner) -> {
            if (alive(owner) && reflection.isValid() && owner.getLocation().distanceSquared(reflection.getLocation()) <= 9) {
                reflection.swingMainHand();
                fight.hit(owner, REFLECTION, reflection);
            }
        });
        if (shattered && liveReflections() == 0 && reflectingUntil != -1 && fight.elapsed() >= reflectingUntil) {
            glowing(false);
            fight.broadcast("&fEvery reflection is broken - &7the Doppelganger can be hurt again.");
            reflectingUntil = -1;
        }
    }

    /** Takes on a player's face, gear (cosmetic copies) and fighting style. */
    private void become(Player player) {
        if (model != null) {
            // the model is drawn in a profile: a new face means the model again, in the new skin (its armor follows live)
            if (!player.getUniqueId().equals(skinned)) {
                Prop worn = fight.wearModel(MODEL, body, player);
                if (worn != null) {
                    model = worn;
                    skinned = player.getUniqueId();
                    if (glowOn) {
                        model.glow(true, 0xFFFFFF);
                    }
                }
            }
        } else {
            body.setProfile(ResolvableProfile.resolvableProfile(player.getPlayerProfile()));
            dress(body, player);
        }
        // exactly the player's name, like their own name tag: nothing tells the copy from the real one
        body.customName(net.kyori.adventure.text.Component.text(player.getName()));
        stance = stanceFor(player);
        body.getWorld().spawnParticle(Particle.REVERSE_PORTAL, body.getLocation().add(0, 1, 0), 30, 0.4, 0.8, 0.4, 0.05);
    }

    private void tintStrands(int rgb) {
        model.tint(rgb, strandNames());
    }

    private static String[] strandNames() {
        String[] out = new String[STRANDS.length];
        for (int i = 0; i < STRANDS.length; i++) {
            out[i] = "strand_" + STRANDS[i];
        }
        return out;
    }

    /** Same-looking copies (material only): never the player's actual items, enchantments or data. */
    private static void dress(Mannequin mannequin, Player player) {
        EntityEquipment from = player.getEquipment();
        EntityEquipment to = mannequin.getEquipment();
        to.setHelmet(copy(from.getHelmet()));
        to.setChestplate(copy(from.getChestplate()));
        to.setLeggings(copy(from.getLeggings()));
        to.setBoots(copy(from.getBoots()));
        to.setItemInMainHand(copy(from.getItemInMainHand()));
    }

    private static ItemStack copy(ItemStack item) {
        return item == null || item.getType().isAir() ? null : new ItemStack(item.getType());
    }

    private static Stance stanceFor(Player player) {
        ItemStack held = player.getInventory().getItemInMainHand();
        Material type = held.getType();
        if (type == Material.BOW || type == Material.CROSSBOW) {
            return Stance.RANGED;
        }
        // boss/ stays free of the Slimefun API: read the item id Slimefun keeps in the item's data
        String id = held.hasItemMeta() ? held.getItemMeta().getPersistentDataContainer().get(SLIMEFUN_ID, PersistentDataType.STRING) : null;
        if (id != null && (id.endsWith("WYRMBREATH") || id.endsWith("SOULFIRE_CENSER"))) {
            return Stance.FIRE;
        }
        return Stance.MELEE;
    }

    private int liveReflections() {
        int count = 0;
        for (Mannequin reflection : reflections.keySet()) {
            if (reflection.isValid() && !reflection.isDead()) {
                count++;
            }
        }
        return count;
    }

    private static boolean alive(Player player) {
        return player != null && player.isValid() && !player.isDead();
    }
}
