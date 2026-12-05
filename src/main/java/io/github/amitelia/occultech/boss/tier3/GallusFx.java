package io.github.amitelia.occultech.boss.tier3;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.function.Consumer;
import java.util.function.Supplier;

import javax.annotation.Nullable;

import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.block.data.BlockData;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.TextDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import io.github.amitelia.occultech.boss.BossFight;

/**
 * Gallus's display effects (docs/art/bosses/gallus/effects, E1-E6): vanilla items on displays that move by their own
 * rules - feathers knocked off and drifting down (E1's drift), the feather ball of a transformation, a thrown pebble or
 * egg on a real arc, a block chip bouncing, the dazed stars, a word popping out of a beak.
 * <p>
 * Nothing is teleported: each display stays where it was spawned and moves by its transformation, updated every
 * {@link #UPDATE} ticks with client interpolation. {@link #step} runs every tick from the behavior's {@code move()}.
 * Everything is a fight extra, so whatever is still flying when the fight ends goes with it.
 */
final class GallusFx {

    /** Ticks between transformation updates (the client interpolates between them). */
    static final int UPDATE = 2;
    private static final double DT = 0.05;
    private static final double G = -20;            // blocks/s2: E3's ballistics

    private final BossFight fight;
    private final List<Thing> things = new ArrayList<>();
    private final Random random = new Random();
    private int ticks;

    GallusFx(BossFight fight) {
        this.fight = fight;
    }

    /** Every tick: everything moves; the displays are told every {@link #UPDATE} ticks. */
    void step() {
        ticks++;
        boolean push = ticks % UPDATE == 0;
        things.removeIf(thing -> {
            boolean alive = thing.step(DT);
            if (alive && push) {
                thing.show();
            }
            if (!alive) {
                thing.remove();
            }
            return !alive;
        });
    }

    /** Displays still up (for the budget). */
    int live() {
        int n = 0;
        for (Thing thing : things) {
            n += thing.displays();
        }
        return n;
    }

    void clear() {
        things.forEach(Thing::remove);
        things.clear();
    }

    // ---- feathers ---------------------------------------------------------------------------------------------------

    /**
     * A vanilla feather knocked off at {@code at}, thrown with {@code velocity} (blocks/s), {@code size} blocks long,
     * then E1's drift: v' = -2.6 (v - wind), the wind a slow fall ({@code fall} blocks/s) that sways; it lands flat,
     * lies a moment, shrinks to 0.3 and goes.
     */
    void feather(Location at, Vector velocity, double size, double fall) {
        things.add(new Drift(at, velocity, size, fall, 0, random.nextLong()));
    }

    /** {@code n} feathers knocked off round {@code at}: up and out at about {@code speed} (E4's {@code knocked}). */
    void knock(Location at, int n, double size, double speed, double fall) {
        for (int i = 0; i < n; i++) {
            Vector v = new Vector(random.nextGaussian() * speed, 2.5 + random.nextDouble() * 2.5, random.nextGaussian() * speed);
            feather(at.clone().add(random.nextGaussian() * 0.35, random.nextGaussian() * 0.35, random.nextGaussian() * 0.35), v, size, fall);
        }
    }

    /** {@code n} feathers thrown out in a ring round {@code at} (a shake, the low-health shed: E6's {@code shed}). */
    void shed(Location at, int n, double size, double speed, double reach, double fall) {
        for (int k = 0; k < n; k++) {
            double a = Math.PI * 2 * k / n + (random.nextDouble() - 0.5) * 0.4;
            Vector d = new Vector(Math.cos(a), 0.3 + random.nextDouble() * 0.5, Math.sin(a));
            feather(at.clone().add(d.clone().multiply(reach)), d.multiply(speed), size, fall);
        }
    }

    // ---- thrown things ----------------------------------------------------------------------------------------------

    /**
     * An item on a real arc from {@code from} (gravity 20 blocks/s2), tumbling, {@code size} blocks; {@code onLand} runs
     * where it lands. It hops once, lies a moment and shrinks away. {@code trail} runs every update while it flies.
     */
    void throwItem(Material item, Location from, Vector velocity, double size, @Nullable Consumer<Location> onLand,
        @Nullable Consumer<Location> trail) {
        things.add(new Thrown(display(from, new ItemStack(item)), from, velocity, size, onLand, trail, false));
    }

    /** A chip of {@code block} flung from {@code from} that bounces and goes (a peck's chip of the floor). */
    void chip(BlockData block, Location from, Vector velocity, double size) {
        BlockDisplay d = fight.spawnExtra(BlockDisplay.class, from, b -> {
            b.setBlock(block);
            b.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(0.01F), new Quaternionf()));
        });
        things.add(new Thrown(d, from, velocity, size, null, null, true));
    }

    /** The point where something thrown from {@code from} with {@code velocity} meets the floor (to warn there first). */
    static Location landing(Location from, Vector velocity) {
        double floor = Gallus.floorY(from) - from.getY();       // below the start: negative
        double vy = velocity.getY();
        // vy t + G t^2 / 2 = floor, the later root (G < 0)
        double t = (vy + Math.sqrt(Math.max(0, vy * vy + 2 * G * floor))) / -G;
        return from.clone().add(velocity.getX() * t, floor, velocity.getZ() * t);
    }

    /** The launch velocity that carries something from {@code from} to {@code to} in {@code seconds}. */
    static Vector aim(Location from, Location to, double seconds) {
        Vector d = to.toVector().subtract(from.toVector());
        return new Vector(d.getX() / seconds, (d.getY() - 0.5 * G * seconds * seconds) / seconds, d.getZ() / seconds);
    }

    // ---- stars and words --------------------------------------------------------------------------------------------

    /**
     * Four nether stars circling {@code head} (the dazed stars): they pop in one after another with an overshoot, turn
     * once per 1.3 s, bob and spin, and stay until {@link Orbit#end()}.
     */
    Orbit stars(Supplier<Location> head, double radius, double up, double size) {
        Orbit orbit = new Orbit(head, radius, up, size);
        things.add(orbit);
        return orbit;
    }

    /** A word popping out at {@code at} with an overshoot, rising and shrinking away ("bawk.", "hic!"). */
    void word(String text, Location at, double size) {
        TextDisplay d = fight.spawnExtra(TextDisplay.class, at, t -> {
            t.setText(text);
            t.setBillboard(Display.Billboard.CENTER);
            t.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
            t.setShadowed(true);
            t.setTransformation(scaled(0.01F));
        });
        things.add(new Word(d, size));
    }

    // ---- the transformation's feather ball (E1) ---------------------------------------------------------------------

    /**
     * A transformation's feathers (E1's {@code Storm}): torn off the old form's body from {@code shed}, spiralling onto a
     * two-layer ball by {@code ball}, the ball turning, breathing and drawing in, bursting at {@code burst} (seconds from
     * now), then each feather drifting down. Positions relative to {@code base} (the old form's feet), turned by
     * {@code yaw}: {ahead, up, right} in blocks.
     */
    Ball ball(Location base, float yaw, double[] centre, double[] endCentre, double radius, int n, double scale,
        double shed, double ball, double burst, double[] emitLo, double[] emitHi, double shrink, double burstSpeed) {
        Ball b = new Ball(base, yaw, centre, endCentre, radius, n, scale, shed, ball, burst, emitLo, emitHi, shrink, burstSpeed);
        things.add(b);
        return b;
    }

    // ---- particles --------------------------------------------------------------------------------------------------

    /** {@code n} cloud puffs pushed out from {@code at} at about {@code speed} blocks/s, mostly flat ({@code up}). */
    void cloud(Location at, int n, double speed, double up) {
        for (int i = 0; i < n; i++) {
            double a = random.nextDouble() * Math.PI * 2;
            Vector d = new Vector(Math.cos(a), up * (0.5 + random.nextDouble()), Math.sin(a));
            at.getWorld().spawnParticle(Particle.CLOUD, at, 0, d.getX(), d.getY(), d.getZ(), speed * 0.05 * (0.7 + 0.6 * random.nextDouble()));
        }
    }

    /** {@code n} block crumbs of {@code block} popping up from {@code at}. */
    void crumbs(Location at, int n, BlockData block, double spread) {
        at.getWorld().spawnParticle(Particle.BLOCK, at, n, spread, 0.15, spread, 0.4, block);
    }

    /** {@code n} crumbs of an item (eggshell: {@code minecraft:egg}). */
    void itemCrumbs(Location at, int n, Material item, double spread) {
        at.getWorld().spawnParticle(Particle.ITEM, at, n, spread, spread * 0.6, spread, 0.12, new ItemStack(item));
    }

    // ---- the things -------------------------------------------------------------------------------------------------

    private ItemDisplay display(Location at, ItemStack item) {
        Location spot = at.clone();
        spot.setYaw(0F);
        spot.setPitch(0F);
        return fight.spawnExtra(ItemDisplay.class, spot, d -> {
            d.setItemStack(item);
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            d.setShadowRadius(0F);
            d.setTransformation(scaled(0.01F));
        });
    }

    private static Transformation scaled(float size) {
        return new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(size), new Quaternionf());
    }

    private static void push(Display d, Vector3f at, Quaternionf turn, float size) {
        if (d == null || !d.isValid()) {
            return;
        }
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(UPDATE);
        d.setTransformation(new Transformation(at, turn, new Vector3f(Math.max(0.01F, size)), new Quaternionf()));
    }

    static double smooth(double x) {
        x = Math.max(0, Math.min(1, x));
        return x * x * (3 - 2 * x);
    }

    private interface Thing {
        /** Advances {@code dt} seconds; false once it's over. */
        boolean step(double dt);

        void show();

        void remove();

        default int displays() {
            return 1;
        }
    }

    /** E1's drift, for one feather (also a ball feather after the burst). */
    private final class Drift implements Thing {
        private final ItemDisplay d;
        private final Vector3f p = new Vector3f();
        private final Vector3f v;
        private final double size;
        private final double fall;
        private final double floor;
        private final double sway;
        private final double swayAmp;
        private final double swayDir;
        private final double phase;
        private final double yaw;
        private final double linger;
        private final Vector3f spinAxis;
        private final double spin0;
        private final Quaternionf start;
        private double t;
        private double landed = -1;
        private final double pull;

        Drift(Location at, Vector velocity, double size, double fall, double pull, long seed) {
            this(display(at, new ItemStack(Material.FEATHER)), new Vector3f(), velocity, size, fall, pull, seed,
                Gallus.floorY(at) - at.getY(), null);
        }

        Drift(ItemDisplay d, Vector3f p0, Vector velocity, double size, double fall, double pull, long seed, double floor,
            @Nullable Quaternionf start) {
            Random r = new Random(seed);
            this.d = d;
            this.p.set(p0);
            this.v = new Vector3f((float) velocity.getX(), (float) velocity.getY(), (float) velocity.getZ());
            this.size = size;
            this.fall = fall * (0.85 + 0.3 * r.nextDouble());
            this.pull = pull;
            this.floor = floor + 0.04;
            this.sway = 0.9 + 0.6 * r.nextDouble();
            this.swayAmp = 0.35 + 0.3 * r.nextDouble();
            this.swayDir = r.nextDouble() * Math.PI * 2;
            this.phase = r.nextDouble() * Math.PI * 2;
            this.yaw = r.nextDouble() * Math.PI * 2;
            this.linger = 0.5 + 0.7 * r.nextDouble();
            this.spinAxis = new Vector3f((float) r.nextGaussian(), (float) r.nextGaussian(), (float) r.nextGaussian()).normalize();
            this.spin0 = 5 + 6 * r.nextDouble();
            this.start = start != null ? start : new Quaternionf().rotateXYZ((float) (r.nextDouble() * 6.3), (float) (r.nextDouble() * 6.3), 0F);
        }

        @Override
        public boolean step(double dt) {
            t += dt;
            if (landed >= 0) {
                return t - landed < linger + 0.5;
            }
            for (int k = 0; k < 2; k++) {               // half steps: the drag is stiff
                double h = dt / 2;
                double w = Math.PI * 2 / sway;
                double s = swayAmp * w * Math.cos(w * t + phase);
                double wx = Math.cos(swayDir) * s;
                double wz = Math.sin(swayDir) * s;
                double wy = -fall;
                double g = -pull * Math.exp(-1.5 * t);
                v.x += (float) (-2.6 * (v.x - wx) * h);
                v.y += (float) ((-2.6 * (v.y - wy) + g) * h);
                v.z += (float) (-2.6 * (v.z - wz) * h);
                p.x += v.x * h;
                p.y += v.y * h;
                p.z += v.z * h;
            }
            if (p.y <= floor && t > 0.1) {
                p.y = (float) floor;
                landed = t;
            }
            return t < 14;
        }

        @Override
        public void show() {
            Quaternionf drift = new Quaternionf().rotateY((float) yaw).rotateX((float) (-Math.PI / 2 + (landed >= 0 ? 0
                : 0.6 * Math.cos(Math.PI * 2 / sway * t + phase))));
            float s = (float) size;
            if (landed >= 0) {
                double tl = t - landed;
                s *= (float) (1 - 0.7 * smooth((tl - linger) / 0.5));
                push(d, new Vector3f(p), drift, s);
                return;
            }
            Quaternionf spun = new Quaternionf().rotateAxis((float) (spin0 * (1 - Math.exp(-2 * t)) / 2), spinAxis).mul(start);
            Quaternionf turn = spun.slerp(drift, (float) smooth((t - 0.3) / 0.9));
            push(d, new Vector3f(p), turn, s);
        }

        @Override
        public void remove() {
            d.remove();
        }
    }

    /** Something thrown: a real arc, a hop on landing, a moment lying there, then it shrinks away. */
    private final class Thrown implements Thing {
        private final Display d;
        private final Vector3f p0 = new Vector3f();
        private Vector3f v;
        private final double size;
        private final Consumer<Location> onLand;
        private final Consumer<Location> trail;
        private final boolean block;
        private final Location origin;
        private final double floor;
        private final Vector3f spinAxis;
        private double t;
        private double landed = -1;
        private int hops;
        private final Vector3f p = new Vector3f();

        Thrown(Display d, Location from, Vector velocity, double size, @Nullable Consumer<Location> onLand,
            @Nullable Consumer<Location> trail, boolean block) {
            this.d = d;
            this.origin = from.clone();
            this.v = new Vector3f((float) velocity.getX(), (float) velocity.getY(), (float) velocity.getZ());
            this.size = size;
            this.onLand = onLand;
            this.trail = trail;
            this.block = block;
            this.floor = Gallus.floorY(from) - from.getY() + size * 0.3;
            this.spinAxis = new Vector3f((float) random.nextGaussian(), (float) random.nextGaussian(), (float) random.nextGaussian()).normalize();
        }

        @Override
        public boolean step(double dt) {
            t += dt;
            if (landed >= 0 && hops >= 1 && p.y <= floor) {
                return t - landed < 1.4;
            }
            v.y += (float) (G * dt);
            p.add(new Vector3f(v).mul((float) dt));
            if (p.y <= floor && v.y < 0) {
                p.y = (float) floor;
                if (landed < 0) {
                    landed = t;
                    if (onLand != null) {
                        onLand.accept(origin.clone().add(p.x, p.y - size * 0.3, p.z));
                    }
                    v.set(v.x * 0.25F, 2.2F, v.z * 0.25F);        // the one hop
                } else {
                    hops++;
                    v.set(0, 0, 0);
                }
            }
            return t < 8;
        }

        @Override
        public void show() {
            float s = (float) size;
            if (landed >= 0 && hops >= 1) {
                s *= (float) (1 - 0.7 * smooth((t - landed - 0.9) / 0.5));
            }
            float spin = (float) (landed >= 0 && hops >= 1 ? 0 : t * 9);
            Quaternionf turn = new Quaternionf().rotateAxis(spin, spinAxis);
            Vector3f at = new Vector3f(p);
            if (block) {
                at.sub(new Vector3f(s / 2).rotate(turn));      // a block display turns about its corner: centre it
            }
            push(d, at, turn, s);
            if (trail != null && landed < 0) {
                trail.accept(origin.clone().add(p.x, p.y, p.z));
            }
        }

        @Override
        public void remove() {
            d.remove();
        }
    }

    /** The dazed stars. */
    final class Orbit implements Thing {
        private final Supplier<Location> head;
        private final double radius;
        private final double up;
        private final double size;
        private final List<ItemDisplay> stars = new ArrayList<>();
        private final Location anchor;
        private double t;
        private double ending = -1;

        Orbit(Supplier<Location> head, double radius, double up, double size) {
            this.head = head;
            this.radius = radius;
            this.up = up;
            this.size = size;
            this.anchor = head.get().clone();
            for (int i = 0; i < 4; i++) {
                stars.add(display(anchor, new ItemStack(Material.NETHER_STAR)));
            }
        }

        /** The stars pop away (the bird is up, or swallowed). */
        void end() {
            if (ending < 0) {
                ending = t;
            }
        }

        @Override
        public boolean step(double dt) {
            t += dt;
            return ending < 0 || t - ending < 0.35;
        }

        @Override
        public void show() {
            Location h = head.get();
            Vector3f c = new Vector3f((float) (h.getX() - anchor.getX()), (float) (h.getY() - anchor.getY()), (float) (h.getZ() - anchor.getZ()));
            for (int i = 0; i < stars.size(); i++) {
                double ti = 0.08 * i;
                double a = Math.PI * 2 * (t / 1.3) + Math.PI * 2 * i / stars.size();
                Vector3f at = new Vector3f(c).add((float) (Math.cos(a) * radius),
                    (float) (up + 0.25 * Math.sin(Math.PI * 2 * t / 0.9 + i)), (float) (Math.sin(a) * radius));
                double u = (t - ti) / 0.3;
                double s = t < ti ? 0.01 : size * (0.3 + 0.7 * smooth(u) + 0.25 * Math.sin(Math.PI * Math.max(0, Math.min(1, u))));
                if (ending >= 0) {
                    s *= 1 - 0.7 * smooth((t - ending) / 0.3);
                }
                Quaternionf turn = new Quaternionf().rotateY((float) (-a + Math.PI / 2)).rotateZ((float) (3 * t + i));
                push(stars.get(i), at, turn, (float) s);
            }
        }

        @Override
        public void remove() {
            stars.forEach(ItemDisplay::remove);
        }

        @Override
        public int displays() {
            return stars.size();
        }
    }

    /** A word: pops in with an overshoot, rises, shrinks away (1.1 s). */
    private static final class Word implements Thing {
        private final TextDisplay d;
        private final double size;
        private double t;

        Word(TextDisplay d, double size) {
            this.d = d;
            this.size = size;
        }

        @Override
        public boolean step(double dt) {
            t += dt;
            return t < 1.1;
        }

        @Override
        public void show() {
            double s = t < 0.22 ? Math.min(1.2, 0.3 + 4 * t) : 1 - 0.7 * smooth((t - 0.62) / 0.3);
            push(d, new Vector3f(0F, (float) (0.5 * t), 0F), new Quaternionf(), (float) (size * s));
        }

        @Override
        public void remove() {
            d.remove();
        }
    }

    /** E1's Storm, its feathers spawned as they tear off the old form. */
    final class Ball implements Thing {
        private final Location base;
        private final double yaw;
        private final Vector3f c0;
        private final Vector3f c1;
        private final double radius;
        private final double scale;
        private final double shed;
        private final double ballAt;
        private final double burst;
        private final double shrink;
        private final double burstSpeed;
        private final Vector3f[] dirs;
        private final Vector3f[] emit;
        private final float[] layer;
        private final double[] emitAt;
        private final double[] sizes;
        private final Quaternionf[] tilt;
        private final ItemDisplay[] feathers;
        private final List<Drift> drifting = new ArrayList<>();
        private double t;
        private boolean burstDone;

        Ball(Location base, float yawDeg, double[] centre, double[] endCentre, double radius, int n, double scale,
            double shed, double ball, double burst, double[] emitLo, double[] emitHi, double shrink, double burstSpeed) {
            this.base = base.clone();
            this.base.setYaw(0F);
            this.base.setPitch(0F);
            this.yaw = Math.toRadians(yawDeg);
            this.c0 = local(centre);
            this.c1 = local(endCentre);
            this.radius = radius;
            this.scale = scale;
            this.shed = shed;
            this.ballAt = ball;
            this.burst = burst;
            this.shrink = shrink;
            this.burstSpeed = burstSpeed;
            this.dirs = new Vector3f[n];
            this.emit = new Vector3f[n];
            this.layer = new float[n];
            this.emitAt = new double[n];
            this.sizes = new double[n];
            this.tilt = new Quaternionf[n];
            this.feathers = new ItemDisplay[n];
            Random r = new Random(n * 31L + (long) (radius * 100));
            Vector3f lo = local(emitLo);
            Vector3f hi = local(emitHi);
            Vector3f mid = new Vector3f(lo).add(hi).mul(0.5F);
            Vector3f half = new Vector3f(hi).sub(lo).absolute().mul(0.5F);
            for (int i = 0; i < n; i++) {
                double k = i + 0.5;
                double phi = Math.acos(1 - 2 * k / n);
                double th = Math.PI * (1 + Math.sqrt(5)) * k;
                dirs[i] = new Vector3f((float) (Math.cos(th) * Math.sin(phi)), (float) Math.cos(phi), (float) (Math.sin(th) * Math.sin(phi)));
                layer[i] = i % 3 == 0 ? 0.8F : 1F;
                Vector3f axis = new Vector3f(dirs[i]).cross((float) r.nextGaussian(), (float) r.nextGaussian(), (float) r.nextGaussian());
                if (axis.lengthSquared() < 1e-6) {
                    axis.set(1, 0, 0);
                }
                tilt[i] = new Quaternionf().rotateAxis((float) (0.25 + 0.4 * r.nextDouble()), axis.normalize())
                    .mul(new Quaternionf().rotationTo(new Vector3f(0, 0, 1), dirs[i]).rotateZ((float) (r.nextDouble() * 6.28)));
                sizes[i] = scale * (0.8 + 0.4 * r.nextDouble());
                emitAt[i] = shed + Math.pow(r.nextDouble() * 0.8, 1.5);
                Vector3f d = dirs[i];
                float m = Math.max(Math.abs(d.x / Math.max(1e-6F, half.x)), Math.max(Math.abs(d.y / Math.max(1e-6F, half.y)),
                    Math.abs(d.z / Math.max(1e-6F, half.z))));
                emit[i] = new Vector3f(d).div(m).mul(0.9F).add(mid);
            }
        }

        /** {ahead, up, right} in blocks -> the display frame (x east, y up, z south) for the form's yaw. */
        private Vector3f local(double[] v) {
            double ax = -Math.sin(yaw);
            double az = Math.cos(yaw);
            return new Vector3f((float) (ax * v[0] - az * v[2]), (float) v[1], (float) (az * v[0] + ax * v[2]));
        }

        private Vector3f centre(double at) {
            float u = (float) smooth((at - ballAt) / Math.max(1e-6, burst - 0.3 - ballAt));
            return new Vector3f(c1).sub(c0).mul(u).add(c0);
        }

        double radiusAt(double at) {
            double r = radius * (1 - shrink * smooth((at - ballAt) / Math.max(1e-6, burst - 0.3 - ballAt)));
            double squeeze = at < burst ? 0.14 * smooth((at - (burst - 0.4)) / 0.32) : 0;
            return r * (1 - squeeze + 0.03 * Math.sin(Math.PI * 2 * 2.2 * at));
        }

        /** The ball's middle in the world (the cloud churn inside it, the burst's poof). */
        Location middle() {
            Vector3f c = centre(t);
            return base.clone().add(c.x, c.y, c.z);
        }

        double age() {
            return t;
        }

        boolean burst() {
            return burstDone;
        }

        @Override
        public boolean step(double dt) {
            t += dt;
            for (int i = 0; i < feathers.length; i++) {
                if (feathers[i] == null && t >= emitAt[i] && t < burst) {
                    Vector3f e = emit[i];
                    feathers[i] = display(base.clone().add(0, 0, 0), new ItemStack(Material.FEATHER));
                    push(feathers[i], new Vector3f(e), new Quaternionf(), (float) (sizes[i] * 0.3));
                }
            }
            if (!burstDone && t >= burst) {
                burstDone = true;
                float shrinkScale = shrink > 0 ? (float) Math.max(0.4, radiusAt(burst) / radius) : 1F;
                for (int i = 0; i < feathers.length; i++) {
                    if (feathers[i] == null) {
                        continue;
                    }
                    float a = (float) (2.2 * burst);
                    Vector3f d = new Vector3f(dirs[i]).rotateY(a);
                    Vector3f slot = new Vector3f(d).mul((float) (radiusAt(burst) * layer[i])).add(centre(burst));
                    double sp = burstSpeed * (0.75 + 0.5 * random.nextDouble());
                    Vector v = new Vector(d.x * sp, d.y * sp + 3.5, d.z * sp);
                    Quaternionf turn = new Quaternionf().rotateY(a).mul(tilt[i]);
                    drifting.add(new Drift(feathers[i], slot, v, sizes[i] * shrinkScale, Math.max(1.6, 0.4 * radius), 4,
                        random.nextLong(), Gallus.floorY(base) - base.getY() + 0.6, turn));
                    feathers[i] = null;
                }
            }
            if (burstDone) {
                drifting.removeIf(f -> {
                    boolean alive = f.step(dt);
                    if (!alive) {
                        f.remove();
                    }
                    return !alive;
                });
                return !drifting.isEmpty();
            }
            return true;
        }

        @Override
        public void show() {
            if (burstDone) {
                drifting.forEach(Drift::show);
                return;
            }
            float a = (float) (2.2 * t);
            Vector3f c = centre(t);
            double rad = radiusAt(t);
            float shrinkScale = shrink > 0 ? (float) Math.max(0.4, rad / radius) : 1F;
            for (int i = 0; i < feathers.length; i++) {
                if (feathers[i] == null) {
                    continue;
                }
                Vector3f d = new Vector3f(dirs[i]).rotateY(a);
                Vector3f slot = new Vector3f(d).mul((float) (rad * layer[i])).add(c);
                double u = smooth((t - emitAt[i]) / Math.max(0.2, ballAt - emitAt[i]));
                Vector3f e = new Vector3f(emit[i]).sub(c0).rotateY((float) (2.2 * (t - emitAt[i]))).add(c0);
                Vector3f out = new Vector3f(slot).sub(c);
                if (out.lengthSquared() > 1e-6) {
                    out.normalize();
                }
                Vector3f p = new Vector3f(slot).sub(e).mul((float) u).add(e)
                    .add(out.mul((float) (0.35 * radius * Math.sin(Math.PI * u))));
                Quaternionf turn = new Quaternionf().rotateY(a).mul(tilt[i])
                    .rotateZ((float) (0.25 * Math.sin(Math.PI * 2 * 1.7 * t + i)));
                if (u < 1) {
                    turn = new Quaternionf().rotateAxis((float) ((1 - u) * 6), new Vector3f(dirs[(i * 7) % dirs.length])).mul(turn);
                }
                push(feathers[i], p, turn, (float) (sizes[i] * shrinkScale * (0.6 + 0.4 * smooth(u * 2))));
            }
        }

        @Override
        public void remove() {
            for (ItemDisplay f : feathers) {
                if (f != null) {
                    f.remove();
                }
            }
            drifting.forEach(Drift::remove);
        }

        @Override
        public int displays() {
            int n = drifting.size();
            for (ItemDisplay f : feathers) {
                n += f == null ? 0 : 1;
            }
            return n;
        }
    }
}
