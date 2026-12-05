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

/**
 * Gallus's second form, the Missing Link (docs/design.md, "Gate: Gallus"; E3 in docs/art/bosses/gallus/effects): a
 * lean feathered flier with clawed wings and the aviator Rider. It glides and banks over the arena at 9 blocks, and
 * attacks from the air:
 * <ul>
 * <li><b>the bomb run</b>: the Rider drops an egg over the side; its shadow on the floor marks where it lands, then a
 * yolk puddle slows;</li>
 * <li><b>the swoop</b>: a dive along a marked lane, skimming the floor;</li>
 * <li><b>the screech</b>: hovering low, a shockwave under it (and a hiccup).</li>
 * </ul>
 * Enough damage while it's low (skimming or hovering) and it crash-lands, stars circling its head: the big damage window
 * for melee fighters. It also comes down tired if it has flown too long. Then it takes off again.
 * <p>
 * The carrier flies with gravity off, moved by velocity every tick; the model's floor clips (crash, dazed, takeoff) run
 * with the carrier on the floor, flight clips with it in the air, and the two hand over 3 blocks apart (session 7's
 * HANDOVER). Its share of the pool can't run out in the air: it comes down first, and the feather ball takes it there.
 */
final class GallusMissingLink extends Gallus.FormLogic {

    static final Mechanic EGG_BOMB = Mechanic.of("GALLUS", "Egg bomb", 46, Mechanic.Kind.AREA, true);
    static final Mechanic SWOOP = Mechanic.of("GALLUS", "Swoop", 46, Mechanic.Kind.MELEE, true);
    static final Mechanic SCREECH = Mechanic.of("GALLUS", "Screech", 44, Mechanic.Kind.AREA, true);

    private static final Color YELLOW = Color.fromRGB(255, 200, 60);
    private static final Color YOLK = Color.fromRGB(255, 220, 90);
    private static final Color RED = Color.fromRGB(255, 90, 60);
    private static final Color SKY = Color.fromRGB(120, 200, 255);
    private static final Color GREY = Color.fromRGB(170, 170, 170);
    private static final Color DIRT = Color.fromRGB(150, 110, 80);

    /** The 3 blocks between a floor clip and flight (session 7). */
    private static final double HANDOVER = 3.0;
    private static final double CRUISE_ALT = 9;
    private static final double CRUISE_SPEED = 0.25;
    private static final double MAX_TURN = 3.0;
    private static final double BOMB_ALT = 9;
    private static final double BOMB_SPEED = 0.2;
    private static final double SWOOP_ALT = 8;
    private static final double HOVER_ALT = 5;

    /** Clip lengths and moments, in ticks (session 7 clips, E3 timings). */
    private static final int BOMB_TICKS = 52;
    private static final int EGG_GRAB = 24;
    private static final int EGG_RELEASE = 39;
    private static final int SWOOP_TICKS = 56;
    private static final int SWOOP_DIVE = 22;
    private static final int SKIM_FROM = 27;
    private static final int SKIM_TO = 37;
    private static final int SCREECH_TICKS = 48;
    private static final int SCREECH_AT = 20;
    private static final int HIC_AT = 34;
    private static final int CRASH_TICKS = 56;
    private static final int CRASH_HIT = 23;
    private static final int DAZED_TICKS = 120;
    private static final int TAKEOFF_TICKS = 36;
    private static final int[] TAKEOFF_BEATS = { 13, 19, 25, 31 };

    private static final int GAP = 50;
    private static final int LINEUP_TIMEOUT = 240;
    private static final int HOVER_TIMEOUT = 160;
    /** It comes down tired after this long in the air without a crash. */
    private static final int TIRED = 900;
    /** Damage taken while low (a share of its own health) that brings it down. */
    private static final double STAGGER = 0.12;
    private static final double LOW = 6;

    enum State { TAKEOFF, CRUISE, LINEUP, BOMB, SWOOP, TO_HOVER, SCREECH, DESCEND, READY, CRASH, DAZED }

    private enum Attack { BOMB, SWOOP, SCREECH }

    private static final Attack[] CYCLE = { Attack.BOMB, Attack.SWOOP, Attack.BOMB, Attack.SCREECH, Attack.SWOOP, Attack.SCREECH };

    private record Timed(int at, Runnable run) {}

    private final List<Timed> timed = new ArrayList<>();

    private State state = State.TAKEOFF;
    private int stateStart;
    private float yaw;
    private @Nullable Location waypoint;
    private int waypointSince;
    private int cycle;
    private Attack attack;
    private @Nullable Player target;
    private int nextAttack;
    private int airborneSince;
    private double stagger;
    private boolean forced;
    private boolean low;
    private @Nullable GallusFx.Orbit stars;

    /** The loop clip playing (glide, fly, a bank), and the one wanted for a few ticks before it's switched. */
    private @Nullable String loopClip;
    private @Nullable String wanted;
    private int wantedFor;
    private int reloopAt = -1;

    GallusMissingLink(Gallus g) {
        super(g);
    }

    /** Loads this class: its mechanics are declared. */
    static void declare() {}

    // ---- life -------------------------------------------------------------------------------------------------------

    @Override
    void begin(boolean arrival) {
        int now = fight().elapsed();
        g.body().setGravity(false);
        yaw = g.body().getBodyYaw();
        // out of the feather ball it takes off (Gallus plays the clip with the burst)
        enter(State.TAKEOFF, now);
        takeoffEffects();
        nextAttack = now + TAKEOFF_TICKS + GAP;
        airborneSince = now + TAKEOFF_TICKS;
    }

    @Override
    void resumed() {
        g.act("TAKEOFF");
        if (low) {
            later(TAKEOFF_TICKS + 2, () -> g.act("LOOK_LOW"));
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
    void end() {
        timed.clear();
        endStars();
        if (state == State.READY) {
            // the ball takes it 3 blocks up: the crash clip starts there, so the carrier drops to the floor with it
            g.body().setVelocity(new Vector(0, -HANDOVER, 0));
        } else {
            g.body().setVelocity(new Vector());
        }
    }

    @Override
    boolean free() {
        return state == State.CRUISE || state == State.LINEUP || state == State.TO_HOVER || state == State.DESCEND;
    }

    @Override
    void flinched() {
        reloopAt = fight().elapsed() + 10;
    }

    @Override
    void onHit(Player player, double damage) {
        if (altitude() < LOW && state != State.CRASH && state != State.DAZED && state != State.TAKEOFF) {
            stagger += damage;
        }
    }

    @Override
    boolean readyToChange() {
        return state == State.READY || state == State.DAZED || state == State.CRASH && age() >= 40;
    }

    @Override
    String changeClip(String planned) {
        return state == State.READY ? "CRASH" : "DAZED";
    }

    @Override
    void forceLand() {
        forced = true;
        if (state == State.BOMB || state == State.SWOOP || state == State.SCREECH || state == State.LINEUP
            || state == State.TO_HOVER || state == State.CRUISE) {
            timed.clear();
            enter(State.DESCEND, fight().elapsed());
        }
    }

    /** Comes down to crash now, as enough damage while low would (the self-test). */
    void comeDown() {
        if (state == State.CRUISE) {
            enter(State.DESCEND, fight().elapsed());
        }
    }

    @Override
    String stateName() {
        return state.name();
    }

    private void enter(State next, int now) {
        state = next;
        stateStart = now;
    }

    private int age() {
        return fight().elapsed() - stateStart;
    }

    // ---- every tick -------------------------------------------------------------------------------------------------

    @Override
    void move(int now) {
        runTimed(now);
        if (reloopAt >= 0 && now >= reloopAt) {
            reloopAt = -1;
            loopClip = null;     // a flinch played over the loop: put it back
        }
        int t = now - stateStart;
        switch (state) {
            case TAKEOFF -> {
                hold(0);
                if (t >= TAKEOFF_TICKS) {
                    // hand over to flight: the clip ends 3 blocks up, so the carrier goes up as the fly loop starts
                    g.body().setVelocity(new Vector(0, HANDOVER, 0));
                    loopClip = null;
                    loop("FLY");
                    airborneSince = now;
                    stagger = 0;
                    enter(State.CRUISE, now);
                }
            }
            case CRUISE -> cruise(now);
            case LINEUP -> lineup(now);
            case BOMB -> bomb(t);
            case SWOOP -> swoop(t);
            case TO_HOVER -> toHover(now);
            case SCREECH -> {
                hover(HOVER_ALT);
                if (target != null && target.isValid()) {
                    turnTo(target.getLocation(), MAX_TURN);
                }
                faceYaw();
                if (t >= SCREECH_TICKS) {
                    afterAttack(now);
                }
            }
            case DESCEND -> descend(now);
            case READY -> hover(HANDOVER);
            case CRASH -> {
                hold(0);
                if (t >= CRASH_TICKS) {
                    g.act("DAZED");
                    enter(State.DAZED, now);
                }
            }
            case DAZED -> {
                hold(0);
                if (t >= DAZED_TICKS && !forced) {
                    endStars();
                    g.act("TAKEOFF");
                    takeoffEffects();
                    enter(State.TAKEOFF, now);
                }
            }
        }
        if ("FLY".equals(loopClip) && now % 18 == 7) {
            Gallus.sound(g.body().getLocation(), "entity.ender_dragon.flap", 1.5F, 0.8F);
        }
    }

    @Override
    void tick(int now) {
        if (!low && state == State.CRUISE && ownHealth() <= 0.3) {
            // the shake in flight: its loose feathers go (the clip carries the sounds), then it looks ruffled
            low = true;
            g.act("FEATHERS_LOST");
            later(5, () -> fx().shed(g.point(GallusRig.MISSING_LINK_CHEST), 14, Gallus.Form.MISSING_LINK.feather, 3.5, 3.0, 2.0));
            later(18, () -> {
                g.act("LOOK_LOW");
                loopClip = null;
            });
        }
        if (state == State.CRUISE && (forced || stagger >= STAGGER * maxHealth() || now - airborneSince >= TIRED)) {
            if (!forced) {
                fight().broadcast(stagger >= STAGGER * maxHealth()
                    ? "&6Gallus, the Missing Link, loses its wind and comes down - &fget under it!"
                    : "&6Gallus, the Missing Link, is tired out and comes down - &fget under it!");
            }
            enter(State.DESCEND, now);
            return;
        }
        if (state == State.CRUISE && now >= nextAttack) {
            attack = CYCLE[cycle++ % CYCLE.length];
            target = pickTarget();
            if (target == null) {
                nextAttack = now + 20;
                return;
            }
            enter(attack == Attack.SCREECH ? State.TO_HOVER : State.LINEUP, now);
        }
    }

    // ---- flight -----------------------------------------------------------------------------------------------------

    private void cruise(int now) {
        Location at = g.body().getLocation();
        if (waypoint == null || flat(at, waypoint) < 4 || now - waypointSince > 120) {
            waypoint = nextWaypoint();
            waypointSince = now;
        }
        double turn = turnTo(waypoint, MAX_TURN);
        fly(CRUISE_SPEED, CRUISE_ALT, 0.15);
        bankFor(turn);
    }

    /** Turns toward the target until it lies ahead at a good distance for the run, then starts it. */
    private void lineup(int now) {
        Player p = target;
        if (p == null || !p.isValid() || !fight().inArena(p) || now - stateStart > LINEUP_TIMEOUT) {
            afterAttack(now);
            return;
        }
        Location at = g.body().getLocation();
        double d = flat(at, p.getLocation());
        double alt = attack == Attack.BOMB ? BOMB_ALT : SWOOP_ALT;
        double turn;
        if (d < 10) {
            // too close for the run-up: fly away from them first
            Location away = at.clone().add(at.toVector().subtract(p.getLocation().toVector()).setY(0));
            turn = turnTo(away, MAX_TURN);
        } else {
            turn = turnTo(p.getLocation(), MAX_TURN);
        }
        fly(CRUISE_SPEED, alt, 0.15);
        bankFor(turn);
        double off = Math.abs(wrap(yawTo(p.getLocation()) - yaw));
        double alt0 = altitude();
        if (d >= 10 && d <= 17 && off < 12 && Math.abs(alt0 - alt) < 1.5) {
            if (attack == Attack.BOMB) {
                startBomb(now);
            } else {
                startSwoop(now);
            }
        }
    }

    private void toHover(int now) {
        Location spot = crowd();
        if (spot == null || now - stateStart > HOVER_TIMEOUT) {
            startScreech(now);
            return;
        }
        Location at = g.body().getLocation();
        double d = flat(at, spot);
        turnTo(spot, MAX_TURN * 1.5);
        fly(Math.min(CRUISE_SPEED, d * 0.1), HOVER_ALT, 0.2);
        loop(d > 3 ? "GLIDE" : "FLY");
        if (d < 1.5 && Math.abs(altitude() - HOVER_ALT) < 0.6) {
            startScreech(now);
        }
    }

    /** Down to 3 blocks over open floor, then the crash (or, its share spent, the feather ball). */
    private void descend(int now) {
        Location at = g.body().getLocation();
        Location centre = fight().center();
        if (waypoint == null || flat(at, centre) > fight().radius() * 0.6) {
            waypoint = centre;
        }
        turnTo(waypoint, MAX_TURN);
        fly(flat(at, waypoint) > 3 ? 0.18 : 0.06, HANDOVER, 0.25);
        loop("GLIDE");
        if (Math.abs(altitude() - HANDOVER) < 0.3 || now - stateStart > 200) {
            if (forced) {
                enter(State.READY, now);
                return;
            }
            crash(now);
        }
    }

    // ---- the attacks ------------------------------------------------------------------------------------------------

    /** Gliding over at 9 blocks: the Rider drops an egg; its shadow grows where it will land; a yolk puddle slows. */
    private void startBomb(int now) {
        enter(State.BOMB, now);
        loopClip = null;
        g.act("BOMB_RUN");
        Vector dir = dir();
        Location release = g.body().getLocation().add(dir.clone().multiply(BOMB_SPEED * EGG_RELEASE));
        Location from = rigPoint(release, yaw, GallusRig.MISSING_LINK_EGG);
        Vector velocity = eggVelocity(dir);
        Location lands = GallusFx.landing(from, velocity);
        int fall = fallTicks(from, velocity);
        later(EGG_GRAB, () -> fight().telegraph(lands, 2.2, EGG_RELEASE - EGG_GRAB + fall, YELLOW, FloorDecals.Mark.TARGET));
        later(EGG_RELEASE, () -> {
            Location egg = g.point(GallusRig.MISSING_LINK_EGG);
            int[] n = { 0 };
            fx().throwItem(Material.EGG, egg, eggVelocity(dir()), 1.5, this::splat,
                at -> at.getWorld().spawnParticle(Particle.CLOUD, at, 0, 0, 0.4, 0, n[0]++ % 2 == 0 ? 0.02 : 0.01));
        });
    }

    private Vector eggVelocity(Vector dir) {
        // it keeps the bird's speed, tossed a little up (blocks a second)
        return dir.clone().multiply(BOMB_SPEED * 20).setY(1.0);
    }

    private static int fallTicks(Location from, Vector velocity) {
        double h = from.getY() - Gallus.floorY(from);
        double vy = velocity.getY();
        return (int) Math.ceil((vy + Math.sqrt(vy * vy + 2 * 20 * Math.max(0, h))) / 20 * 20);
    }

    private void splat(Location landed) {
        Location at = floor(landed);
        for (Player p : near(at, 3.5)) {
            if (flat(p.getLocation(), at) <= 2.2 && Math.abs(p.getLocation().getY() - at.getY()) < 2.5) {
                hit(p, EGG_BOMB);
            }
        }
        FloorDecals.splash(fight(), at, 2.4, YOLK);
        fx().itemCrumbs(at.clone().add(0, 0.3, 0), 26, Material.EGG, 0.6);
        fx().cloud(at.clone().add(0, 0.25, 0), 8, 3, 0.3);
        Gallus.sound(at, "entity.turtle.egg_break", 2F, 0.8F);
        later(2, () -> Gallus.sound(at, "block.honey_block.slide", 1.5F, 0.8F));
        fight().addHazard(at, 2.3, 120, YOLK, FloorDecals.Zone.YOLK,
            p -> p.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 30, 2, false, false, true)));
    }

    private void bomb(int t) {
        fly(BOMB_SPEED, BOMB_ALT, 0.1);
        if (t >= BOMB_TICKS) {
            afterAttack(fight().elapsed());
        }
    }

    /** In at 8 blocks, a dive along the marked lane at 16 blocks a second, a skim at 1.2, and a climb out. */
    private void startSwoop(int now) {
        enter(State.SWOOP, now);
        loopClip = null;
        g.act("SWOOP");
        Vector dir = dir();
        Location origin = floor(g.body().getLocation().add(dir.clone().multiply(6)));
        FloorDecals.lane(fight(), origin, dir, 16, 3, SWOOP_DIVE, RED, 14);
        Set<UUID> struck = new HashSet<>();
        for (int k = SKIM_FROM; k <= SKIM_TO; k++) {
            int tick = k;
            later(k, () -> skim(tick, struck));
        }
        for (int i = 0; i < 15; i++) {
            int index = i;
            later(SWOOP_DIVE + i, () -> {
                for (int side = 0; side < 2; side++) {
                    Location tip = g.point(GallusRig.MISSING_LINK_WINGTIPS[index * 2 + side]);
                    tip.getWorld().spawnParticle(Particle.CLOUD, tip, 1, 0, 0, 0, 0);
                }
            });
        }
        for (int i = 0; i < 4; i++) {
            later(30 + i, () -> fx().knock(g.point(GallusRig.MISSING_LINK_CHEST), 1, Gallus.Form.MISSING_LINK.feather, 3.0, 1.6));
        }
    }

    /** E3's swoop path: the height (blocks over the floor) and speed (blocks a second) {@code s} seconds in. */
    private static double swoopHeight(double s) {
        if (s < 1.0) {
            return SWOOP_ALT;
        }
        if (s < 1.45) {
            return SWOOP_ALT + (1.2 - SWOOP_ALT) * Math.pow(GallusFx.smooth((s - 1.0) / 0.45), 0.8);
        }
        if (s < 1.75) {
            return 1.2;
        }
        return 1.2 + (7.5 - 1.2) * GallusFx.smooth(Math.min(1, (s - 1.75) / 0.8));
    }

    private static double swoopSpeed(double s) {
        return s < 1.0 ? 3 : s < 1.9 ? 16 : 9;
    }

    private void swoop(int t) {
        double s = (t + 1) / 20.0;
        Location at = g.body().getLocation();
        double wantY = Gallus.floorY(at) + swoopHeight(s);
        double dy = Math.max(-1.2, Math.min(1.2, wantY - at.getY()));
        g.body().setVelocity(dir().multiply(swoopSpeed(s) / 20).setY(dy));
        faceYaw();
        if (t >= SWOOP_TICKS) {
            afterAttack(fight().elapsed());
        }
    }

    /** Skimming the floor: it hits whoever it passes over, and the floor blows out sideways. */
    private void skim(int tick, Set<UUID> struck) {
        Location at = g.body().getLocation();
        Location ground = floor(at);
        if (at.getY() - ground.getY() < 3) {
            for (Player p : near(at, 4)) {
                if (!struck.contains(p.getUniqueId()) && flat(p.getLocation(), at) <= 2.0
                    && p.getLocation().getY() < at.getY() + 1.5 && p.getLocation().getY() > ground.getY() - 0.5) {
                    struck.add(p.getUniqueId());
                    hit(p, SWOOP);
                    p.setVelocity(dir().multiply(0.8).setY(0.5));
                }
            }
        }
        Vector right = new Vector(-dir().getZ(), 0, dir().getX());
        ThreadLocalRandom r = ThreadLocalRandom.current();
        for (int sd = -1; sd <= 1; sd += 2) {
            Location side = ground.clone().add(right.clone().multiply(sd * 1.2)).add(0, 0.25, 0);
            for (int i = 0; i < 2; i++) {
                Vector v = right.clone().multiply(sd).add(new Vector(0, 0.25, 0)).add(dir().multiply(0.3));
                side.getWorld().spawnParticle(Particle.CLOUD, side, 0, v.getX() + r.nextGaussian() * 0.1, v.getY(), v.getZ(), 0.3);
            }
        }
        if (tick % 2 == 0) {
            fx().crumbs(ground.clone().add(0, 0.2, 0), 4, ground(ground), 0.5);
        }
    }

    /** Hovering 5 blocks up over the crowd: a warning under it, the screech, a shockwave, and a hiccup. */
    private void startScreech(int now) {
        enter(State.SCREECH, now);
        loopClip = null;
        g.act("SCREECH");
        Location under = floor(g.body().getLocation());
        fight().telegraph(under, 9, SCREECH_AT, SKY, FloorDecals.Mark.WIND);
        later(SCREECH_AT, () -> {
            Location floor = floor(g.body().getLocation());
            for (Player p : near(floor, 10)) {
                if (flat(p.getLocation(), floor) <= 9 && p.getLocation().getY() - floor.getY() < 3) {
                    hit(p, SCREECH);
                    Vector out = p.getLocation().toVector().subtract(floor.toVector()).setY(0);
                    if (out.lengthSquared() < 0.01) {
                        out = dir();
                    }
                    p.setVelocity(out.normalize().multiply(0.9).setY(0.4));
                }
            }
            FloorDecals.wave(fight(), floor, 1, 12, 14, SKY);
            Location head = g.point(GallusRig.MISSING_LINK_SCREECH);
            ThreadLocalRandom r = ThreadLocalRandom.current();
            for (int i = 0; i < 16; i++) {
                double a = Math.PI * 2 * i / 16 + (r.nextDouble() - 0.5) * 0.16;
                Location gust = head.clone().add(Math.cos(a) * 1.6, (r.nextDouble() - 0.6) * 0.5, Math.sin(a) * 1.6);
                gust.getWorld().spawnParticle(Particle.GUST, gust, 1, 0, 0, 0, 0);
            }
            later(2, () -> {
                for (int i = 0; i < 16; i++) {
                    double a = Math.PI * 2 * (i + 0.5) / 16;
                    Location gust = head.clone().add(Math.cos(a) * 3.2, -0.3, Math.sin(a) * 3.2);
                    gust.getWorld().spawnParticle(Particle.GUST, gust, 1, 0, 0, 0, 0);
                }
            });
            for (int i = 0; i < 10; i++) {
                double a = Math.PI * 2 * i / 10;
                Location p = floor.clone().add(Math.cos(a) * 3, 0.6, Math.sin(a) * 3);
                p.getWorld().spawnParticle(Particle.CLOUD, p, 0, Math.cos(a), 0, Math.sin(a), 0.4);
            }
        });
        later(HIC_AT, () -> fx().word("hic!", g.point(GallusRig.MISSING_LINK_HIC).add(0, 0.7, 0), 0.6));
    }

    private void afterAttack(int now) {
        loopClip = null;
        target = null;
        nextAttack = now + GAP;
        enter(State.CRUISE, now);
    }

    // ---- the crash, dazed, takeoff ----------------------------------------------------------------------------------

    /** The crash clip starts 3 blocks up: the carrier drops to the floor as it plays. */
    private void crash(int now) {
        enter(State.CRASH, now);
        loopClip = null;
        g.body().setVelocity(new Vector(0, -HANDOVER, 0));
        g.act("CRASH");
        for (int i = 0; i < 4; i++) {
            later(5 + 3 * i, () -> fx().knock(g.point(GallusRig.MISSING_LINK_CHEST).add(0, HANDOVER, 0), 1,
                Gallus.Form.MISSING_LINK.feather, 3.0, 1.6));
        }
        later(CRASH_HIT, () -> {
            Location hit = floor(g.point(GallusRig.MISSING_LINK_CRASH));
            hit.getWorld().spawnParticle(Particle.EXPLOSION, hit.clone().add(0, 0.5, 0), 1, 0, 0, 0, 0);
            FloorDecals.splash(fight(), hit, 3, DIRT);
            FloorDecals.wave(fight(), hit, 2, 7, 12, GREY);
            fx().cloud(hit.clone().add(0, 0.2, 0), 18, 7, 0.15);
            fx().crumbs(hit.clone().add(0, 0.2, 0), 22, ground(hit), 1.2);
            fx().knock(hit.clone().add(0, 2, 0), 8, Gallus.Form.MISSING_LINK.feather, 4.0, 1.6);
        });
        for (int k = 24; k <= 34; k += 2) {
            later(k, () -> {
                Location skid = floor(g.point(GallusRig.MISSING_LINK_CRASH)).add(0, 0.2, 0);
                fx().cloud(skid, 2, 1.5, 0.4);
                if (fight().elapsed() % 4 == 0) {
                    Gallus.sound(skid, "block.rooted_dirt.break", 1.2F, 0.8F);
                }
            });
        }
        later(34, () -> stars = fx().stars(() -> g.point(GallusRig.MISSING_LINK_HEAD_DAZED), 1.6, 1.8, 1.2));
        later(37, () -> {
            Location rider = floor(g.point(GallusRig.MISSING_LINK_CRASH).add(dir().multiply(2.5)));
            fx().cloud(rider.add(0, 0.2, 0), 6, 2, 0.3);
            Gallus.sound(rider, "entity.player.small_fall", 1F, 1F);
        });
        fight().broadcast("&6Gallus crash-lands! &fHit it while it's down!");
    }

    /** The downdraft: a ring of dust blown out on the jump and each big beat, weaker each time. */
    private void takeoffEffects() {
        int[] counts = { 18, 12, 9, 6 };
        double[] speeds = { 7, 5, 4, 3 };
        for (int i = 0; i < TAKEOFF_BEATS.length; i++) {
            int k = i;
            later(TAKEOFF_BEATS[i], () -> {
                Location under = floor(g.body().getLocation()).add(dir().multiply(0.4)).add(0, 0.2, 0);
                fx().cloud(under, counts[k], speeds[k], 0.1);
                if (k == 0) {
                    fx().crumbs(under, 14, ground(under), 1.0);
                    FloorDecals.wave(fight(), under, 1.5, 6, 10, GREY);
                }
            });
        }
    }

    private void endStars() {
        if (stars != null) {
            stars.end();
            stars = null;
        }
    }

    // ---- moving the carrier -----------------------------------------------------------------------------------------

    /** Flies ahead along its yaw at {@code speed} (blocks a tick), easing to {@code altitude} over the floor. */
    private void fly(double speed, double altitude, double maxClimb) {
        Location at = g.body().getLocation();
        double dy = Math.max(-maxClimb, Math.min(maxClimb, (Gallus.floorY(at) + altitude - at.getY()) * 0.2));
        g.body().setVelocity(dir().multiply(speed).setY(dy));
        faceYaw();
    }

    /** Hangs still at {@code altitude} over the floor. */
    private void hover(double altitude) {
        Location at = g.body().getLocation();
        double dy = Math.max(-0.2, Math.min(0.2, (Gallus.floorY(at) + altitude - at.getY()) * 0.3));
        g.body().setVelocity(new Vector(0, dy, 0));
        faceYaw();
    }

    /** Stays on the floor ({@code altitude} 0), facing where it faced. */
    private void hold(double altitude) {
        Location at = g.body().getLocation();
        double dy = Math.max(-0.5, Math.min(0.2, (Gallus.floorY(at) + altitude - at.getY()) * 0.5));
        g.body().setVelocity(new Vector(0, dy, 0));
        faceYaw();
    }

    /** Turns at most {@code maxTurn} degrees toward {@code to}; returns the turn (positive: to its right). */
    private double turnTo(Location to, double maxTurn) {
        double diff = wrap(yawTo(to) - yaw);
        double turn = Math.max(-maxTurn, Math.min(maxTurn, diff * 0.25));
        yaw = (float) wrap(yaw + turn);
        return turn;
    }

    /** Banks into a hard turn, glides on the straight (a choice held for 6 ticks before it changes). */
    private void bankFor(double turn) {
        String want = turn > 1.2 ? "BANK_RIGHT" : turn < -1.2 ? "BANK_LEFT" : "GLIDE";
        if (!want.equals(wanted)) {
            wanted = want;
            wantedFor = 0;
        }
        if (++wantedFor >= 6 || loopClip == null) {
            loop(want);
        }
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

    private double yawTo(Location to) {
        Location at = g.body().getLocation();
        return Math.toDegrees(Math.atan2(-(to.getX() - at.getX()), to.getZ() - at.getZ()));
    }

    private Vector dir() {
        double r = Math.toRadians(yaw);
        return new Vector(-Math.sin(r), 0, Math.cos(r));
    }

    private double altitude() {
        Location at = g.body().getLocation();
        return at.getY() - Gallus.floorY(at);
    }

    private double ownHealth() {
        return g.body().getHealth() / maxHealth();
    }

    private double maxHealth() {
        AttributeInstance max = g.body().getAttribute(Attribute.MAX_HEALTH);
        return max == null ? Gallus.Form.MISSING_LINK.health : max.getValue();
    }

    /** A point on a ring around the arena's middle, at cruising height. */
    private Location nextWaypoint() {
        Location c = fight().center();
        double r = Math.min(14, fight().radius() * 0.6);
        double a = ThreadLocalRandom.current().nextDouble() * Math.PI * 2;
        return c.clone().add(Math.cos(a) * r, 0, Math.sin(a) * r);
    }

    private @Nullable Player pickTarget() {
        List<Player> in = new ArrayList<>();
        for (Player p : fight().players()) {
            if (fight().inArena(p) && !p.isDead()) {
                in.add(p);
            }
        }
        return in.isEmpty() ? null : in.get(ThreadLocalRandom.current().nextInt(in.size()));
    }

    /** The middle of the fighters on the floor (where the screech hits most). */
    private @Nullable Location crowd() {
        double x = 0;
        double z = 0;
        int n = 0;
        Location ref = null;
        for (Player p : fight().players()) {
            if (fight().inArena(p) && !p.isDead()) {
                x += p.getLocation().getX();
                z += p.getLocation().getZ();
                ref = p.getLocation();
                n++;
            }
        }
        if (n == 0) {
            return null;
        }
        Location out = ref.clone();
        out.setX(x / n);
        out.setZ(z / n);
        return out;
    }

    private static Location rigPoint(Location base, float yaw, double[] v) {
        double r = Math.toRadians(yaw);
        Vector ahead = new Vector(-Math.sin(r), 0, Math.cos(r));
        Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
        return base.clone().add(ahead.multiply(v[0])).add(0, v[1], 0).add(right.multiply(v[2]));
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

    private static double flat(Location a, Location b) {
        double dx = a.getX() - b.getX();
        double dz = a.getZ() - b.getZ();
        return Math.sqrt(dx * dx + dz * dz);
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
