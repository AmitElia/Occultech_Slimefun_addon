package io.github.amitelia.occultech.boss;

import io.github.amitelia.occultech.core.Tasks;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DyedItemColor;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import javax.annotation.Nonnull;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Effects in the air for boss fights (Session O5, phase 1): beams, chains and plasma bolts - item displays with
 * crossed-plane models from the resource pack, stretched between two points and turned to face along them.
 *
 * <p>Minecraft runs animated textures on one global clock, so these textures are seamless loops that scroll along the
 * effect (any frame works as a start). What marks a start - a beam shooting out, a bolt dropping, a flash, a collapse - is
 * the display's own interpolated movement, done by each player's client; a tracking beam is re-aimed once a boss step.
 * Like the floor markings, they're spawned through the fight (gone with it), never saved, and only drawn with the pack
 * ({@link FloorDecals#enabled()}); without it fights keep their particles.
 */
public final class AirEffects {

    private static final int BOLT_LENGTH = 14;

    private AirEffects() {}

    public static boolean enabled() {
        return FloorDecals.enabled();
    }

    /**
     * A beam or chain between two points: a display at {@code from}, its model stretched to {@code to}. Re-aim it with
     * {@link #aim}; end it with {@link #fire} (a flash, then it collapses) or {@link #snap} (it just collapses).
     */
    public static final class Streak {
        private final ItemDisplay display;
        private float width;

        private Streak(ItemDisplay display, float width) {
            this.display = display;
            this.width = width;
        }

        /** A new streak of {@code model} ({@code air_beam}, {@code air_chain}) from {@code from} to {@code to}, tinted. */
        public static Streak create(@Nonnull BossFight fight, @Nonnull String model, @Nonnull Location from, @Nonnull Location to,
            @Nonnull Color tint, float width) {
            ItemDisplay display = spawn(fight, from, model, tint);
            display.setTeleportDuration(BossService.STEP);
            display.setTransformation(along(to.toVector().subtract(flat(from).toVector()), 0.01F));
            Streak streak = new Streak(display, width);
            later(display, 2, () -> streak.aim(from, to, width, 4));     // it shoots out to its target
            return streak;
        }

        /** Points it from {@code from} to {@code to}, {@code width} across, getting there in {@code ticks}. */
        public void aim(@Nonnull Location from, @Nonnull Location to, float width, int ticks) {
            if (!display.isValid()) {
                return;
            }
            this.width = width;
            Location anchor = flat(from);
            if (anchor.distanceSquared(display.getLocation()) > 1e-4) {
                Tasks.teleport(display, anchor);                          // its source moved (smoothed over a step)
            }
            animate(display, along(to.toVector().subtract(anchor.toVector()), width), ticks);
        }

        /** Its colour (a beam turning white as it's about to fire). */
        public void tint(@Nonnull Color tint) {
            if (display.isValid()) {
                ItemStack stack = display.getItemStack();
                stack.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(tint));
                display.setItemStack(stack);
            }
        }

        /** Fires: flashes white and wide for a moment along its last aim, then collapses and goes. */
        public void fire(@Nonnull Location from, @Nonnull Location to) {
            tint(Color.WHITE);
            aim(from, to, Math.max(width * 2.2F, 0.9F), 2);
            Location f = from.clone();
            Location t = to.clone();
            later(display, 4, () -> aim(f, t, 0.01F, 5));
            later(display, 10, display::remove);
        }

        /** Collapses (to nothing across) and goes - a chain whose guard died, a beam that was cancelled. */
        public void snap() {
            if (!display.isValid()) {
                return;
            }
            Transformation now = display.getTransformation();
            animate(display, new Transformation(now.getTranslation(), now.getLeftRotation(),
                new Vector3f(0.01F, now.getScale().y(), 0.01F), now.getRightRotation()), 4);
            later(display, 6, display::remove);
        }

        public boolean valid() {
            return display.isValid();
        }
    }

    /**
     * A plasma bolt striking {@code ground} from the sky: it drops in a few ticks, flashes, thins and goes. One of three
     * shapes at random, so repeated strikes don't look alike.
     */
    public static void bolt(@Nonnull BossFight fight, @Nonnull Location ground, @Nonnull Color tint) {
        if (!enabled()) {
            return;
        }
        String model = "air_bolt_" + ThreadLocalRandom.current().nextInt(3);
        ItemDisplay display = spawn(fight, FloorDecals.floor(ground), model, tint);
        float w = 1.6F;
        display.setTransformation(vertical(w, 0.01F, BOLT_LENGTH));                // a point high above
        later(display, 2, () -> animate(display, vertical(w, BOLT_LENGTH, BOLT_LENGTH / 2F), 3));   // drops to the ground
        later(display, 6, () -> animate(display, vertical(w * 1.6F, BOLT_LENGTH, BOLT_LENGTH / 2F), 1));   // flash
        later(display, 8, () -> animate(display, vertical(0.01F, BOLT_LENGTH, BOLT_LENGTH / 2F), 6));     // thins away
        later(display, 16, display::remove);
    }

    /** A hit burst's look (Session O5, phase 2; the Witch Coven's bubble pop, brew droplets and glass shards). */
    public enum Burst { SLASH, IMPACT, CRACKLE, SOUL, SPLASH, BUBBLE, DROPLETS, SHARDS }

    private static final int BURST_FRAMES = 5;
    private static final int BURST_FRAME_TICKS = 2;

    /**
     * A hit burst at {@code at}: a sprite facing the viewer, {@code size} blocks across, tinted, that plays once from its
     * first frame - the server steps its frame (the item's custom-model-data number picks the frame model), since an
     * animated texture would start wherever the game's global clock was. Gone after its last frame.
     */
    public static void burst(@Nonnull BossFight fight, @Nonnull Location at, @Nonnull Burst burst, @Nonnull Color tint, float size) {
        if (!enabled()) {
            return;
        }
        ItemStack stack = new ItemStack(Material.PAPER);
        ItemMeta meta = stack.getItemMeta();
        meta.setItemModel(new NamespacedKey("occultech", "air_burst_" + burst.name().toLowerCase(java.util.Locale.ROOT)));
        stack.setItemMeta(meta);
        stack.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(FloorDecals.visible(tint)));
        stack.setData(DataComponentTypes.CUSTOM_MODEL_DATA, io.papermc.paper.datacomponent.item.CustomModelData.customModelData().addFloat(0F).build());
        ItemDisplay display = fight.spawnExtra(ItemDisplay.class, flat(at), d -> {
            d.setItemStack(stack);
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            d.setBillboard(Display.Billboard.CENTER);
            d.setBrightness(new Display.Brightness(15, 15));
            d.setShadowRadius(0F);
            d.setViewRange(2F);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(size, size, size), new Quaternionf()));
        });
        for (int frame = 1; frame < BURST_FRAMES; frame++) {
            float n = frame;
            later(display, (long) frame * BURST_FRAME_TICKS, () -> {
                if (display.isValid()) {
                    ItemStack next = display.getItemStack();
                    next.setData(DataComponentTypes.CUSTOM_MODEL_DATA, io.papermc.paper.datacomponent.item.CustomModelData.customModelData().addFloat(n).build());
                    display.setItemStack(next);
                }
            });
        }
        later(display, (long) BURST_FRAMES * BURST_FRAME_TICKS, display::remove);
    }

    /**
     * A ring that stays with a boss and shows its state (Session O5, phase 3): a flat glowing ring of {@code model}
     * ({@code aura_flame}, {@code aura_soul_halo}, {@code aura_roots}, {@code aura_ward}) round the host at
     * {@code heightFraction} of its height (0 = at its feet, 1 = over its head), {@code across} times its width. Its
     * texture loops seamlessly (it seems to turn forever). It follows its host each boss step, gliding there - not as a
     * passenger, since a boss carrying a passenger can't be teleported and several bosses are. End it with
     * {@link #end()}; it also goes when its host does, or with the fight.
     */
    public static final class Aura {
        private final ItemDisplay display;
        private final org.bukkit.entity.LivingEntity host;
        private final double heightFraction;
        private boolean ended;

        private Aura(ItemDisplay display, org.bukkit.entity.LivingEntity host, double heightFraction) {
            this.display = display;
            this.host = host;
            this.heightFraction = heightFraction;
        }

        /** A new aura on {@code host}, or null without the pack. */
        @javax.annotation.Nullable
        public static Aura create(@Nonnull BossFight fight, @Nonnull org.bukkit.entity.LivingEntity host, @Nonnull String model,
            double heightFraction, double across) {
            if (!enabled()) {
                return null;
            }
            ItemStack stack = new ItemStack(Material.PAPER);
            ItemMeta meta = stack.getItemMeta();
            meta.setItemModel(new NamespacedKey("occultech", model));
            stack.setItemMeta(meta);
            float size = (float) (host.getWidth() * across);
            ItemDisplay display = fight.spawnExtra(ItemDisplay.class, spot(host, heightFraction), d -> {
                d.setItemStack(stack);
                d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setShadowRadius(0F);
                d.setViewRange(2F);
                d.setTeleportDuration(BossService.STEP);
                d.setTransformation(scaledFlat(0.01F));
            });
            Aura aura = new Aura(display, host, heightFraction);
            later(display, 2, () -> animate(display, scaledFlat(size), 6));       // it blooms open round the boss
            fight.trackAura(aura);
            return aura;
        }

        /** Glides to its host (each boss step). False once it's over (ended, its host gone): the fight drops it. */
        boolean follow() {
            if (ended || !display.isValid()) {
                return false;
            }
            if (!host.isValid() || host.isDead()) {
                end();
                return false;
            }
            Tasks.teleport(display, spot(host, heightFraction));
            return true;
        }

        /** It folds away (the state it showed is over: the shield passed, the wards broke). */
        public void end() {
            if (ended) {
                return;
            }
            ended = true;
            animate(display, scaledFlat(0.01F), 5);
            later(display, 7, display::remove);
        }

        public boolean on(org.bukkit.entity.LivingEntity entity) {
            return !ended && host.equals(entity);
        }

        private static Location spot(org.bukkit.entity.LivingEntity host, double heightFraction) {
            return flat(host.getLocation().add(0, host.getHeight() * heightFraction, 0));
        }

        private static Transformation scaledFlat(float size) {
            return new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(size, 1F, size), new Quaternionf());
        }
    }

    private static Transformation vertical(float width, float length, float centre) {
        return new Transformation(new Vector3f(0F, centre, 0F), new Quaternionf(), new Vector3f(width, length, width), new Quaternionf());
    }

    /** The model (its length along y, centred) turned along {@code span}, its base at the display, {@code width} across. */
    private static Transformation along(Vector span, float width) {
        float length = (float) Math.max(0.01, span.length());
        Vector3f dir = span.lengthSquared() < 1e-6 ? new Vector3f(0, 1, 0) : new Vector3f((float) span.getX(), (float) span.getY(), (float) span.getZ()).normalize();
        Quaternionf turn = new Quaternionf().rotationTo(new Vector3f(0, 1, 0), dir);
        Vector3f half = new Vector3f(dir).mul(length / 2F);
        return new Transformation(half, turn, new Vector3f(width, length, width), new Quaternionf());
    }

    private static ItemDisplay spawn(BossFight fight, Location at, String model, Color tint) {
        ItemStack stack = new ItemStack(Material.PAPER);
        ItemMeta meta = stack.getItemMeta();
        meta.setItemModel(new NamespacedKey("occultech", model));
        stack.setItemMeta(meta);
        stack.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(FloorDecals.visible(tint)));
        return fight.spawnExtra(ItemDisplay.class, flat(at), d -> {
            d.setItemStack(stack);
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            d.setBrightness(new Display.Brightness(15, 15));
            d.setShadowRadius(0F);
            d.setViewRange(3F);
        });
    }

    private static Location flat(Location at) {
        Location out = at.clone();
        out.setYaw(0F);
        out.setPitch(0F);
        return out;
    }

    private static void animate(ItemDisplay display, Transformation to, int ticks) {
        if (display.isValid()) {
            display.setInterpolationDelay(0);
            display.setInterpolationDuration(ticks);
            display.setTransformation(to);
        }
    }

    /** Runs on the display's own thread later; dropped if the display is gone by then. */
    private static void later(org.bukkit.entity.Entity display, long ticks, Runnable task) {
        io.github.amitelia.occultech.core.Tasks.on(display, task, ticks);
    }
}
