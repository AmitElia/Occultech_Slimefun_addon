package io.github.amitelia.occultech.debug;

import io.github.amitelia.occultech.core.Tasks;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.Function;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.CustomModelData;
import io.papermc.paper.threadedregions.scheduler.ScheduledTask;

/**
 * The fog machine's effect spike (docs/art/decor/fog_machine, sessions 2 and 6): a stage fogger's jet, to try in game.
 * <ul>
 * <li>{@code particles}: vanilla cloud and white smoke, shaped into the jet;</li>
 * <li>{@code sprites}: soft fog cards (item displays showing occultech:fog_puff_*, billboarded) that glide out, grow
 * and fade through four strengths, moved by display interpolation; lit at least to block light 10;</li>
 * <li>{@code bright}: the same sprites drawn full-bright;</li>
 * <li>{@code mix}: a short particle jet at the nozzle, sprites for the cloud that settles.</li>
 * </ul>
 * A run fires from the block a player looks at, or from a fogger's real outlet ({@link #outlet}). Each run has its own
 * fog colour (session 6: the sprites are tinted through their custom model data colour; {@code party} steps through the
 * colours). Several runs can go at once. Sprites are never saved, and {@code stop} or the end of a run removes them.
 */
final class FogSpike {

    private static final int LIFE = 90;           // ticks a sprite lives
    private static final int STEP = 5;            // ticks between a sprite's moves (its interpolation time)
    private static final int EVERY = 2;           // ticks between new sprites
    private static final double REACH = 3.4;      // blocks the jet carries a sprite (each one 0.75-1.25 of it)
    private static final int MIN_LIGHT = 10;      // sprites are lit at least this much (fog glows a little at night)
    private static final int PARTY_TICKS = 30;    // party: ticks each colour lasts
    // session 7: the lean way. A sprite lives LEAN_LIFE ticks; it travels its path over the first PATH ticks in a few
    // long interpolated moves (one teleport + one transformation each, the client smooths them), fast near the nozzle
    // and slower as it settles, then hangs, fading.
    private static final int LEAN_LIFE = 120;
    private static final int PATH = 90;
    private static final int[] SEGMENTS = {1, 10, 25, 50, 90};
    // the cycle (tools/art/decor/fog_s7.py): warm-up, burst, pause, in ticks
    static final int CYCLE = 300;
    static final int WARM = 60;
    static final int BURST_END = 160;

    /** The fog colours (session 6): tints on the near-white puffs, so pale; white leans cool against the warm light. */
    static final Map<String, Integer> COLOURS = colours();
    static final List<String> PARTY = List.of("pink", "red", "orange", "yellow", "green", "cyan", "blue", "violet");

    private final Plugin plugin;
    private final Function<String, NamespacedKey> models;
    private final List<Run> runs = new ArrayList<>();

    private static Map<String, Integer> colours() {
        Map<String, Integer> m = new LinkedHashMap<>();
        m.put("white", 0xE2ECFF);
        m.put("pink", 0xFFAADC);
        m.put("red", 0xFF7A78);
        m.put("orange", 0xFFAA64);
        m.put("yellow", 0xFFE682);
        m.put("green", 0x8CFFA0);
        m.put("cyan", 0x82F0FF);
        m.put("blue", 0x8CAAFF);
        m.put("violet", 0xC896FF);
        return java.util.Collections.unmodifiableMap(m);
    }

    private static final class Sprite {
        final ItemDisplay display;
        final char shape;
        final double side;
        final double skip;
        final double reach;
        final float roll;
        final int rgb;
        int age;
        int stage;
        int updates;

        Sprite(ItemDisplay display, char shape, double side, double skip, double reach, float roll, int rgb) {
            this.display = display;
            this.shape = shape;
            this.side = side;
            this.skip = skip;
            this.reach = reach;
            this.roll = roll;
            this.rgb = rgb;
        }
    }

    private final class Run {
        final Location nozzle;
        final Vector dir;
        final String mode;
        final String colour;
        final List<Sprite> sprites = new ArrayList<>();
        @Nullable ScheduledTask task;
        long updates;
        long spawned;
        long finished;

        boolean lean() {
            return mode.equals("cycle") || mode.equals("steady");
        }

        boolean fogging(long now) {
            return !mode.equals("cycle") || (now % CYCLE >= WARM && now % CYCLE < BURST_END);
        }

        Run(Location nozzle, Vector dir, String mode, String colour) {
            this.nozzle = nozzle;
            this.dir = dir;
            this.mode = mode;
            this.colour = colour;
        }

        int rgb(long now) {
            if (colour.equals("party")) {
                return COLOURS.get(PARTY.get((int) ((now / PARTY_TICKS) % PARTY.size())));
            }
            return COLOURS.getOrDefault(colour, COLOURS.get("white"));
        }

        void stop() {
            if (task != null) {
                task.cancel();
                task = null;
            }
            sprites.forEach(s -> s.display.remove());
            sprites.clear();
        }
    }

    FogSpike(Plugin plugin, Function<String, NamespacedKey> models) {
        this.plugin = plugin;
        this.models = models;
    }

    /** The stage fogger's outlet (tools/art/decor/fog_s3.py OUTLET), in blocks from its block's floor centre, with the
     * nozzle facing north (the model's front, -z): x to the right, y up, z forward. */
    static final double OUTLET_X = -2.2 / 16;
    static final double OUTLET_Y = 2.4 / 16;
    static final double OUTLET_FORWARD = 7.3 / 16;

    /** Where the fogger standing in {@code block} with its nozzle towards {@code facing} lets its fog out. */
    static Location outlet(Block block, Vector facing) {
        Vector right = new Vector(-facing.getZ(), 0, facing.getX());      // north -> east, south -> west
        return block.getLocation().add(0.5, 0, 0.5).add(right.multiply(OUTLET_X)).add(0, OUTLET_Y, 0)
            .add(facing.clone().multiply(OUTLET_FORWARD));
    }

    /** Stops every run, then starts one from the block the player looks at, the way they face. */
    String start(Player player, String mode, int seconds) {
        stop();
        Block target = player.getTargetBlockExact(10);
        Location base = target != null ? target.getLocation().add(0.5, 1.0, 0.5) : player.getLocation();
        Vector dir = player.getLocation().getDirection().setY(0);
        if (dir.lengthSquared() < 1e-6) {
            dir = new Vector(0, 0, 1);
        }
        dir.normalize();
        return start(base.clone().add(0, 0.19, 0).add(dir.clone().multiply(0.45)), dir, mode, seconds, "white");
    }

    /** Adds a run from a fogger in {@code block} facing {@code facing} (the fog leaves its real outlet), in a colour. */
    String startAt(Block block, Vector facing, String mode, int seconds, String colour) {
        return start(outlet(block, facing), facing, mode, seconds, colour);
    }

    private String start(Location nozzle, Vector dir, String mode, int seconds, String colour) {
        mode = mode.toLowerCase(Locale.ROOT);
        colour = colour.toLowerCase(Locale.ROOT);
        if (!List.of("particles", "sprites", "bright", "mix", "cycle", "steady").contains(mode)) {
            return "Modes: particles, sprites, bright, mix, cycle, steady (or stop).";
        }
        if (!colour.equals("party") && !COLOURS.containsKey(colour)) {
            return "Colours: " + String.join(", ", COLOURS.keySet()) + ", party.";
        }
        if (!mode.equals("particles") && models.apply("FOG_PUFF_A0") == null) {
            return "The pack has no fog sprites (build_pack.py with docs/art/decor/fog_machine/s2_spike/fx).";
        }
        Run run = new Run(nozzle, dir, mode, colour);
        runs.add(run);
        final long end = seconds * 20L;
        final long[] tick = {0};
        run.task = Bukkit.getRegionScheduler().runAtFixedRate(plugin, nozzle, t -> {
            long now = tick[0]++;
            if (now < end) {
                emit(run, now);
            }
            move(run);
            if (now >= end && run.sprites.isEmpty()) {
                t.cancel();
                runs.remove(run);
                plugin.getLogger().info(String.format("Fog test %s done: %d sprites, %.1f updates each", run.mode,
                    run.finished, run.updates / (double) Math.max(1, run.finished)));
            }
        }, 1L, 1L);
        return "Fog test: " + mode + " (" + colour + ") for " + seconds + " s from " + nozzle.getBlockX() + " "
            + nozzle.getBlockY() + " " + nozzle.getBlockZ() + ".";
    }

    /** Stops every run; returns the updates each finished sprite cost (moves + texture swaps), per run. */
    String stop() {
        StringBuilder out = new StringBuilder();
        for (Run r : runs) {
            if (r.finished > 0) {
                out.append(String.format(" %s: %d sprites, %.1f updates each;", r.mode, r.finished,
                    r.updates / (double) r.finished));
            }
            r.stop();
        }
        runs.clear();
        return out.toString();
    }

    int alive() {
        return runs.stream().mapToInt(r -> r.sprites.size()).sum();
    }

    private void emit(Run run, long now) {
        ThreadLocalRandom r = ThreadLocalRandom.current();
        Location nozzle = run.nozzle;
        Vector dir = run.dir;
        String mode = run.mode;
        World world = nozzle.getWorld();
        if (mode.equals("particles") || mode.equals("mix")) {
            int jets = mode.equals("mix") ? 2 : 4;
            for (int i = 0; i < jets; i++) {
                Vector v = dir.clone().add(new Vector(r.nextGaussian() * 0.12, 0.05 + r.nextGaussian() * 0.05, r.nextGaussian() * 0.12));
                double speed = mode.equals("mix") ? 0.10 + r.nextDouble() * 0.05 : 0.18 + r.nextDouble() * 0.12;
                world.spawnParticle(Particle.CLOUD, nozzle, 0, v.getX(), v.getY(), v.getZ(), speed, null, true);
            }
            if (mode.equals("particles")) {
                for (int i = 0; i < 2; i++) {
                    Vector v = dir.clone().add(new Vector(r.nextGaussian() * 0.2, r.nextGaussian() * 0.05, r.nextGaussian() * 0.2));
                    world.spawnParticle(Particle.WHITE_SMOKE, nozzle, 0, v.getX(), v.getY(), v.getZ(), 0.08, null, true);
                }
                if (now % 4 == 0) {
                    Location cloud = nozzle.clone().add(dir.clone().multiply(2.0 + r.nextDouble() * 1.5)).add(0, -0.1, 0);
                    world.spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, cloud, 0, r.nextGaussian() * 0.02, 0.005, r.nextGaussian() * 0.02,
                        1.0, null, true);
                }
            }
        }
        if (!mode.equals("particles") && now % EVERY == 0 && run.fogging(now)) {
            char shape = r.nextBoolean() ? 'a' : 'b';
            double skip = mode.equals("mix") ? 0.18 : 0.0;
            double side = r.nextGaussian() * 0.9;
            double reach = REACH * (0.75 + r.nextDouble() * 0.5);
            float roll = (float) (r.nextDouble() * Math.PI * 2);
            int rgb = run.rgb(now);
            Location at = place(nozzle, dir, skip, side, reach);
            int block = Math.max(MIN_LIGHT, at.getBlock().getLightFromBlocks());
            int sky = at.getBlock().getLightFromSky();
            ItemDisplay display = world.spawn(at, ItemDisplay.class, e -> {
                e.setPersistent(false);
                e.setItemStack(puff(shape, 0, rgb));
                e.setBillboard(Display.Billboard.CENTER);
                e.setShadowRadius(0);
                e.setViewRange(1.0F);
                e.setTeleportDuration(run.lean() ? SEGMENTS[1] - SEGMENTS[0] : STEP);
                e.setInterpolationDuration(run.lean() ? SEGMENTS[1] - SEGMENTS[0] : STEP);
                e.setTransformation(transform(scale(skip), roll));
                e.setBrightness(mode.equals("bright") ? new Display.Brightness(15, 15) : new Display.Brightness(block, sky));
            });
            run.sprites.add(new Sprite(display, shape, side, skip, reach, roll, rgb));
            run.spawned++;
        }
    }

    /** The lean way: a few long moves along the path, then the sprite hangs and fades. */
    private void moveLean(Run run) {
        run.sprites.removeIf(s -> {
            s.age++;
            if (!s.display.isValid() || s.age >= LEAN_LIFE) {
                s.display.remove();
                run.updates += s.updates;
                run.finished++;
                return true;
            }
            for (int k = 0; k < SEGMENTS.length - 1; k++) {
                if (s.age == SEGMENTS[k]) {
                    int span = SEGMENTS[k + 1] - SEGMENTS[k];
                    double u = SEGMENTS[k + 1] / (double) PATH;
                    s.display.setTeleportDuration(span);
                    Tasks.teleport(s.display, place(run.nozzle, run.dir, u, s.side, s.reach));
                    s.display.setInterpolationDelay(0);
                    s.display.setInterpolationDuration(span);
                    s.display.setTransformation(transform(scale(u), s.roll + (float) (u * 0.6)));
                    s.updates++;
                }
            }
            double f = s.age / (double) LEAN_LIFE;
            int stage = f < 0.5 ? 0 : f < 0.67 ? 1 : f < 0.82 ? 2 : 3;
            if (stage != s.stage) {
                s.stage = stage;
                s.display.setItemStack(puff(s.shape, stage, s.rgb));
                s.updates++;
            }
            return false;
        });
    }

    /** Every STEP ticks each sprite glides to where it'll be STEP ticks on, grows and fades. */
    private void move(Run run) {
        if (run.lean()) {
            moveLean(run);
            return;
        }
        run.sprites.removeIf(s -> {
            s.age++;
            if (!s.display.isValid() || s.age >= LIFE) {
                s.display.remove();
                run.updates += s.updates;
                run.finished++;
                return true;
            }
            if (s.age % STEP != 0) {
                return false;
            }
            double u = s.skip + (1 - s.skip) * Math.min(1.0, (s.age + STEP) / (double) LIFE);
            Tasks.teleport(s.display, place(run.nozzle, run.dir, u, s.side, s.reach));
            s.display.setInterpolationDelay(0);
            s.display.setInterpolationDuration(STEP);
            s.display.setTransformation(transform(scale(u), s.roll + (float) (u * 0.6)));
            s.updates++;
            int stage = u < 0.55 ? 0 : u < 0.72 ? 1 : u < 0.86 ? 2 : 3;
            if (stage != s.stage) {
                s.stage = stage;
                s.display.setItemStack(puff(s.shape, stage, s.rgb));
                s.updates++;
            }
            return false;
        });
    }

    /**
     * Where a sprite is at u (0 = the nozzle, 1 = settled): fast out and slowing, a small rise, then sinking to lie at
     * about knee height (its centre; it's well over a block across by then), spreading out sideways.
     */
    private static Location place(Location nozzle, Vector dir, double u, double side, double reach) {
        double out = reach * (1 - Math.pow(1 - u, 2.2));
        double rise = 0.38 * Math.sin(Math.PI * Math.min(u * 1.6, 1.0)) + (0.3 - 0.19) * smooth(u);
        Vector across = new Vector(-dir.getZ(), 0, dir.getX());
        return nozzle.clone().add(dir.clone().multiply(out)).add(across.multiply(side * Math.pow(u, 1.3) * 1.6))
            .add(0, rise, 0);
    }

    private static double smooth(double u) {
        return u * u * (3 - 2 * u);
    }

    private static float scale(double u) {
        return (float) (0.3 + 2.4 * Math.pow(u, 0.7));
    }

    private static Transformation transform(float s, float roll) {
        return new Transformation(new Vector3f(), new AxisAngle4f(roll, 0, 0, 1), new Vector3f(s, s, s), new AxisAngle4f());
    }

    /** A puff at a fade stage, tinted {@code rgb} (the pack's item definition reads the colour as tint 0). */
    private ItemStack puff(char shape, int stage, int rgb) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta meta = item.getItemMeta();
        NamespacedKey model = models.apply("FOG_PUFF_" + Character.toUpperCase(shape) + stage);
        if (model != null) {
            meta.setItemModel(model);
        }
        item.setItemMeta(meta);
        item.setData(DataComponentTypes.CUSTOM_MODEL_DATA, CustomModelData.customModelData().addColor(Color.fromRGB(rgb)).build());
        return item;
    }
}
