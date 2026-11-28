package io.github.amitelia.occultech.items;

import io.github.amitelia.occultech.core.Tasks;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;

import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.Levelled;
import org.bukkit.block.data.Waterlogged;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.TextDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import io.github.amitelia.occultech.core.Keys;
import io.github.amitelia.occultech.platform.OcBlocks;

/**
 * Draws every decoration's visual effect. Decorations only animate while a player is within {@value #VIEW_RANGE}
 * blocks, never change blocks, and keep their particle counts small. Orbiting parts are display entities moved a few
 * times a second with client-side interpolation, so the motion looks smooth without a packet every tick.
 * Right-click cycles a decoration's palette (stored in its block data).
 */
public final class DecorationService {

    public static final String PALETTE_KEY = "occultech_palette";
    private static final double VIEW_RANGE = 24;
    private static final int PERIOD = 4;
    private static final int ORBIT_STEP_TICKS = 8;
    private static final long SEEN_TIMEOUT_MS = 5000;

    /** One palette: a display name, colors for particles, and materials/glyphs for display parts. */
    private record Palette(String name, Color[] colors, Material[] parts, String[] glyphs) {
        static Palette colors(String name, Color... colors) {
            return new Palette(name, colors, new Material[0], new String[0]);
        }
    }

    public enum Kind {
        WISP_JAR(
            Palette.colors("&eFireflies"),
            Palette.colors("&bAzure", Color.fromRGB(120, 200, 255)),
            Palette.colors("&dRose", Color.fromRGB(255, 140, 200)),
            Palette.colors("&aVerdant", Color.fromRGB(150, 255, 140))),
        ABYSSAL_LANTERN(
            Palette.colors("&3Teal", Color.fromRGB(80, 220, 200)),
            Palette.colors("&9Deep blue", Color.fromRGB(60, 110, 255)),
            Palette.colors("&5Violet", Color.fromRGB(170, 90, 255)),
            Palette.colors("&6Pale gold", Color.fromRGB(255, 220, 130))),
        RUNE_OBELISK(
            new Palette("&5Futhark", new Color[] { Color.fromRGB(190, 110, 255) }, new Material[0], new String[] { "&5ᚠ", "&5ᚱ", "&5ᛟ" }),
            new Palette("&6Celestial", new Color[] { Color.fromRGB(255, 210, 90) }, new Material[0], new String[] { "&6☽", "&e✦", "&6☉" }),
            new Palette("&3Abyssal", new Color[] { Color.fromRGB(80, 220, 200) }, new Material[0], new String[] { "&3≈", "&b◈", "&3∿" })),
        OCCULT_ORRERY(
            new Palette("&bSea, fire and void", new Color[0], new Material[] { Material.SHROOMLIGHT, Material.PRISMARINE, Material.MAGMA_BLOCK,
                Material.CRYING_OBSIDIAN }, new String[0]),
            new Palette("&aGems", new Color[0], new Material[] { Material.GLOWSTONE, Material.DIAMOND_BLOCK, Material.EMERALD_BLOCK,
                Material.AMETHYST_BLOCK }, new String[0]),
            new Palette("&fMoons", new Color[0], new Material[] { Material.OCHRE_FROGLIGHT, Material.CALCITE, Material.END_STONE,
                Material.BONE_BLOCK }, new String[0])),
        SOULFIRE_BRAZIER(
            Palette.colors("&bSoul flames"),
            Palette.colors("&6Ember flames")),
        BOTTLED_GALE(
            Palette.colors("&fWhite", Color.fromRGB(235, 240, 245)),
            Palette.colors("&bSky", Color.fromRGB(150, 210, 255)),
            Palette.colors("&aMint", Color.fromRGB(160, 255, 210)),
            Palette.colors("&dLilac", Color.fromRGB(210, 170, 255))),
        MOONLIT_LILY(
            Palette.colors("&fSilver stars", Color.fromRGB(235, 240, 255)),
            Palette.colors("&eGolden stars", Color.fromRGB(255, 215, 110)),
            Palette.colors("&bIce stars", Color.fromRGB(150, 220, 255))),
        WITCHCAP(
            Palette.colors("&cRed &7& &agreen", Color.fromRGB(215, 40, 50), Color.fromRGB(70, 210, 70)),
            Palette.colors("&5Violet &7& &6gold", Color.fromRGB(150, 60, 220), Color.fromRGB(255, 200, 60)),
            Palette.colors("&9Blue &7& &fwhite", Color.fromRGB(60, 110, 255), Color.fromRGB(235, 240, 255))),
        /** Palettes swap the block itself between the five corals. */
        EVERLIVING_CORAL(
            new Palette("&bTube coral", new Color[0], new Material[] { Material.TUBE_CORAL }, new String[0]),
            new Palette("&dBrain coral", new Color[0], new Material[] { Material.BRAIN_CORAL }, new String[0]),
            new Palette("&5Bubble coral", new Color[0], new Material[] { Material.BUBBLE_CORAL }, new String[0]),
            new Palette("&cFire coral", new Color[0], new Material[] { Material.FIRE_CORAL }, new String[0]),
            new Palette("&eHorn coral", new Color[0], new Material[] { Material.HORN_CORAL }, new String[0])),
        /** Palettes are hue ranges (start, span) for the fire's color cycle. */
        PRISMATIC_NETHERRACK(
            Palette.colors("&cR&6a&ei&an&bb&9o&dw", Color.WHITE),
            Palette.colors("&aAu&bro&5ra", Color.WHITE),
            Palette.colors("&cDusk &5embers", Color.WHITE)),
        /** A turning sigil drawn on the floor, 5x5 or 3x3 (tier 1). Palettes: color and size. */
        FLOOR_SIGIL(
            Palette.colors("&5Violet &7(5x5)", Color.fromRGB(170, 90, 255)),
            Palette.colors("&5Violet &7(3x3)", Color.fromRGB(170, 90, 255)),
            Palette.colors("&cCrimson &7(5x5)", Color.fromRGB(220, 30, 50)),
            Palette.colors("&cCrimson &7(3x3)", Color.fromRGB(220, 30, 50)),
            Palette.colors("&bAbyssal &7(5x5)", Color.fromRGB(60, 210, 220)),
            Palette.colors("&bAbyssal &7(3x3)", Color.fromRGB(60, 210, 220)),
            Palette.colors("&6Gold &7(5x5)", Color.fromRGB(255, 200, 70)),
            Palette.colors("&6Gold &7(3x3)", Color.fromRGB(255, 200, 70))),
        /** Opens when someone is near and closes when they leave (tier 3). */
        WATCHFUL_EYEBLOSSOM(Palette.colors("&6Watching", Color.fromRGB(255, 150, 40))),
        /** Shows a boss model; its "palette" is the chosen boss (see {@link TrophyBoard}). */
        TROPHY_BOARD(Palette.colors("&6Trophy", Color.WHITE));

        private final Palette[] palettes;

        Kind(Palette... palettes) {
            this.palettes = palettes;
        }

        public int paletteCount() {
            return palettes.length;
        }

        /** Palettes that are block types: right-click swaps the block itself. */
        boolean swapsBlock() {
            return this == EVERLIVING_CORAL;
        }
    }

    private static final class Decoration {
        final Kind kind;
        long lastSeen;
        int palette = -1;
        final List<Entity> parts = new ArrayList<>();
        /** What a trophy board currently shows, so a new pick rebuilds its model. */
        String shown;

        Decoration(Kind kind) {
            this.kind = kind;
        }
    }

    private final Map<Location, Decoration> decorations = new java.util.concurrent.ConcurrentHashMap<>();
    /** Animation clock, advanced by the global timer; each render gets its value as {@code frame}. */
    private volatile long ticks;
    /** Self-test only: render even with no player nearby (the test server runs with nobody online). */
    private boolean alwaysVisible;

    public void setAlwaysVisible(boolean alwaysVisible) {
        this.alwaysVisible = alwaysVisible;
    }

    public DecorationService(Plugin plugin) {
        io.github.amitelia.occultech.core.Tasks.globalTimer(this::render, PERIOD, PERIOD);
        org.bukkit.Bukkit.getPluginManager().registerEvents(new org.bukkit.event.Listener() {
            @org.bukkit.event.EventHandler
            public void onUnload(org.bukkit.event.world.ChunkUnloadEvent event) {
                // the chunk's region: its decorations' parts go with it (they're not saved), so forget them here
                decorations.entrySet().removeIf(entry -> {
                    Location at = entry.getKey();
                    boolean inChunk = at.getWorld() == event.getWorld() && at.getBlockX() >> 4 == event.getChunk().getX()
                        && at.getBlockZ() >> 4 == event.getChunk().getZ();
                    if (inChunk) {
                        clearParts(entry.getValue());
                    }
                    return inChunk;
                });
            }
        }, plugin);
    }

    /** Called by the decoration's ticker to keep it registered. */
    void register(Block block, Kind kind) {
        Decoration decoration = decorations.computeIfAbsent(block.getLocation(), l -> new Decoration(kind));
        decoration.lastSeen = System.currentTimeMillis();
    }

    /** Right-click: next palette. Returns its name. */
    public String cyclePalette(Block block, Kind kind) {
        int next = (paletteOf(block) + 1) % kind.palettes.length;
        OcBlocks.addBlockInfo(block, PALETTE_KEY, String.valueOf(next));
        if (kind.swapsBlock()) {
            // no physics: coral out of water must not be updated into dead coral
            org.bukkit.block.data.BlockData data = kind.palettes[next].parts()[0].createBlockData();
            if (data instanceof org.bukkit.block.data.Waterlogged wet) {
                wet.setWaterlogged(false); // a coral's default state holds a water source
            }
            block.setBlockData(data, false);
        }
        Decoration decoration = decorations.get(block.getLocation());
        if (decoration != null) {
            clearParts(decoration);
        }
        return kind.palettes[next].name();
    }

    public int paletteOf(Block block) {
        try {
            String value = OcBlocks.getLocationInfo(block.getLocation(), PALETTE_KEY);
            return value == null ? 0 : Integer.parseInt(value);
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    /** Number of display parts currently shown for a decoration (self-test). */
    public int partCount(Block block) {
        Decoration decoration = decorations.get(block.getLocation());
        return decoration == null ? 0 : (int) decoration.parts.stream().filter(Entity::isValid).count();
    }

    public void remove(Block block) {
        Decoration decoration = decorations.remove(block.getLocation());
        if (decoration != null) {
            clearParts(decoration);
        }
    }

    public void shutdown() {
        for (Decoration decoration : decorations.values()) {
            try {
                clearParts(decoration);
            } catch (RuntimeException e) {
                // Folia, shutting down: another region's parts; they aren't saved, so they go anyway
            }
        }
        decorations.clear();
    }

    // ------------------------------------------------------------------ rendering

    /** Global clock: each decoration renders on the region that owns it (Folia), all with the same frame. */
    private void render() {
        long frame = ticks += PERIOD;
        for (Map.Entry<Location, Decoration> entry : decorations.entrySet()) {
            Location at = entry.getKey();
            Decoration decoration = entry.getValue();
            io.github.amitelia.occultech.core.Tasks.at(at, () -> {
                if (renderOne(at, decoration, frame)) {
                    decorations.remove(at, decoration);
                }
            });
        }
    }

    /** One decoration's frame; true once it's gone for good (its block went, or its ticker stopped). */
    private boolean renderOne(Location at, Decoration decoration, long frame) {
        long now = System.currentTimeMillis();
        {
            if (now - decoration.lastSeen > SEEN_TIMEOUT_MS || !at.isChunkLoaded() || OcBlocks.checkID(at) == null) {
                clearParts(decoration);
                if (decoration.kind == Kind.PRISMATIC_NETHERRACK && at.isChunkLoaded() && OcBlocks.checkID(at) == null) {
                    extinguishPrismatic(at.getBlock());   // the block is gone (blown up, moved): its fire's light too
                }
                return true;
            }
            Location center = at.clone().add(0.5, 0.5, 0.5);
            if (!alwaysVisible && center.getWorld().getNearbyPlayers(center, VIEW_RANGE).isEmpty()) {
                clearParts(decoration);
                return false;
            }
            int index = Math.floorMod(paletteOf(at.getBlock()), decoration.kind.palettes.length);
            if (index != decoration.palette) {
                clearParts(decoration);
                decoration.palette = index;
            }
            Palette palette = decoration.kind.palettes[index];
            switch (decoration.kind) {
                case WISP_JAR -> wisps(center, palette, index == 0);
                case ABYSSAL_LANTERN -> lantern(center, palette, frame);
                case RUNE_OBELISK -> obelisk(center, decoration, palette, frame);
                case OCCULT_ORRERY -> orrery(center, decoration, palette, frame);
                case SOULFIRE_BRAZIER -> brazier(center, index == 0);
                case BOTTLED_GALE -> gale(center, palette, frame);
                case MOONLIT_LILY -> lily(center, decoration, palette, frame);
                case WITCHCAP -> witchcap(center, palette);
                case EVERLIVING_CORAL -> coral(center);
                case PRISMATIC_NETHERRACK -> prismaticFire(at.getBlock(), decoration, index, frame);
                case TROPHY_BOARD -> trophy(center, decoration, at.getBlock());
                case WATCHFUL_EYEBLOSSOM -> eyeblossom(center, at.getBlock(), palette);
                case FLOOR_SIGIL -> floorSigil(center, decoration, palette, index % 2 == 0 ? 2.4 : 1.4, frame);
            }
            return false;
        }
    }

    /** Firefly-bush style: a few wisps pop up anywhere within 10 blocks, more at night. */
    private static void wisps(Location center, Palette palette, boolean fireflies) {
        ThreadLocalRandom random = ThreadLocalRandom.current();
        World world = center.getWorld();
        long time = world.getTime();
        boolean night = time > 12500 && time < 23500;
        if (random.nextDouble() > (night ? 0.9 : 0.35)) {
            return;
        }
        double angle = random.nextDouble(Math.PI * 2);
        double distance = 1 + random.nextDouble(9);
        Location at = center.clone().add(Math.cos(angle) * distance, random.nextDouble(0.3, 3), Math.sin(angle) * distance);
        if (fireflies) {
            world.spawnParticle(Particle.FIREFLY, at, 1, 0.1, 0.1, 0.1, 0);
        } else {
            world.spawnParticle(Particle.DUST_COLOR_TRANSITION, at, 1, 0.05, 0.05, 0.05, 0,
                new Particle.DustTransition(palette.colors()[0], Color.fromRGB(30, 30, 40), 0.8F));
        }
        center.getWorld().spawnParticle(Particle.END_ROD, center.clone().add(0, 0.2, 0), 0, 0, 0.02, 0, 1);
    }

    /** Rising bubbles and a slowly turning ring of light. */
    private void lantern(Location center, Palette palette, long frame) {
        World world = center.getWorld();
        ThreadLocalRandom random = ThreadLocalRandom.current();
        world.spawnParticle(Particle.BUBBLE_POP, center.clone().add(random.nextDouble(-0.2, 0.2), 0.6 + random.nextDouble(1.5),
            random.nextDouble(-0.2, 0.2)), 1, 0, 0, 0, 0.02);
        Particle.DustOptions dust = new Particle.DustOptions(palette.colors()[0], 0.7F);
        double base = frame * 0.05;
        for (int i = 0; i < 6; i++) {
            double angle = base + Math.PI * 2 * i / 6;
            world.spawnParticle(Particle.DUST, center.clone().add(Math.cos(angle) * 0.9, 0.1, Math.sin(angle) * 0.9), 1, 0, 0, 0, 0, dust);
        }
    }

    /** Three rune glyphs orbiting the stone, with a spark now and then. */
    private void obelisk(Location center, Decoration decoration, Palette palette, long frame) {
        if (decoration.parts.isEmpty()) {
            for (String glyph : palette.glyphs()) {
                decoration.parts.add(center.getWorld().spawn(center, TextDisplay.class, d -> {
                    prepare(d);
                    d.setText(MenuUtils.color(glyph));
                    d.setBillboard(Display.Billboard.CENTER);
                    d.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
                    d.setBrightness(new Display.Brightness(15, 15));
                    d.setTransformation(new Transformation(new Vector3f(), new AxisAngle4f(), new Vector3f(1.4F, 1.4F, 1.4F), new AxisAngle4f()));
                }));
            }
        }
        if (frame % ORBIT_STEP_TICKS == 0) {
            double base = frame / (double) ORBIT_STEP_TICKS * (Math.PI / 8);
            for (int i = 0; i < decoration.parts.size(); i++) {
                double angle = base + Math.PI * 2 * i / decoration.parts.size();
                double bob = Math.sin(base + i) * 0.15;
                Tasks.teleport(decoration.parts.get(i), center.clone().add(Math.cos(angle) * 0.9, 0.4 + bob, Math.sin(angle) * 0.9));
            }
        }
        if (ThreadLocalRandom.current().nextInt(10) == 0) {
            center.getWorld().spawnParticle(Particle.ENCHANT, center.clone().add(0, 0.8, 0), 6, 0.3, 0.3, 0.3, 0.4);
        }
    }

    /** A glowing sun with three worlds circling at their own radius and speed. */
    private void orrery(Location center, Decoration decoration, Palette palette, long frame) {
        Material[] parts = palette.parts();
        Location sun = center.clone().add(0, 1.2, 0);
        if (decoration.parts.isEmpty()) {
            for (int i = 0; i < parts.length; i++) {
                float scale = i == 0 ? 0.3F : 0.14F;
                Material part = parts[i];
                decoration.parts.add(center.getWorld().spawn(sun, ItemDisplay.class, d -> {
                    prepare(d);
                    d.setItemStack(new ItemStack(part));
                    d.setBrightness(new Display.Brightness(15, 15));
                    d.setTransformation(new Transformation(new Vector3f(), new AxisAngle4f(), new Vector3f(scale, scale, scale), new AxisAngle4f()));
                }));
            }
        }
        if (frame % ORBIT_STEP_TICKS == 0) {
            double step = frame / (double) ORBIT_STEP_TICKS;
            for (int i = 1; i < decoration.parts.size(); i++) {
                double radius = 0.35 + 0.22 * i;
                double angle = step * (Math.PI / (6 + 3 * i)) + i * 2.1;
                Tasks.teleport(decoration.parts.get(i), sun.clone().add(Math.cos(angle) * radius, Math.sin(angle * 0.5) * 0.08 * i, Math.sin(angle) * radius));
            }
        }
    }

    /** A crackling bowl of flame particles with drifting embers. Particles only: nothing is ever set on fire. */
    private static void brazier(Location center, boolean soul) {
        World world = center.getWorld();
        ThreadLocalRandom random = ThreadLocalRandom.current();
        Location bowl = center.clone().add(0, 0.2, 0);
        world.spawnParticle(soul ? Particle.SOUL_FIRE_FLAME : Particle.FLAME, bowl, 2, 0.12, 0.05, 0.12, 0.01);
        if (random.nextInt(3) == 0) {
            world.spawnParticle(Particle.SMALL_FLAME, bowl.clone().add(0, 0.4, 0), 1, 0.15, 0.2, 0.15, 0.02);
        }
        if (random.nextInt(6) == 0) {
            world.spawnParticle(Particle.DUST, bowl.clone().add(random.nextDouble(-0.4, 0.4), 0.8 + random.nextDouble(0.8), random.nextDouble(-0.4, 0.4)),
                1, 0, 0, 0, 0, new Particle.DustOptions(soul ? Color.fromRGB(90, 210, 255) : Color.fromRGB(255, 140, 40), 0.6F));
        }
        if (random.nextInt(8) == 0) {
            world.spawnParticle(Particle.SMOKE, bowl.clone().add(0, 0.9, 0), 1, 0.1, 0.1, 0.1, 0.01);
        }
    }

    /** A tiny tornado spinning above the jar. */
    private void gale(Location center, Palette palette, long frame) {
        World world = center.getWorld();
        Particle.DustOptions dust = new Particle.DustOptions(palette.colors()[0], 0.5F);
        double spin = frame * 0.6;
        for (int i = 0; i < 7; i++) {
            double height = i * 0.12;
            double radius = 0.05 + height * 0.35;
            double angle = spin + i * 1.1;
            world.spawnParticle(Particle.DUST, center.clone().add(Math.cos(angle) * radius, 0.55 + height, Math.sin(angle) * radius), 1, 0, 0, 0, 0, dust);
        }
    }

    /** Five star motes circling the flower and a little moon on a wider orbit; extra twinkles at night. */
    private void lily(Location center, Decoration decoration, Palette palette, long frame) {
        World world = center.getWorld();
        Particle.DustOptions star = new Particle.DustOptions(palette.colors()[0], 0.45F);
        double spin = frame * 0.07;
        for (int i = 0; i < 5; i++) {
            double angle = spin + Math.PI * 2 * i / 5;
            double height = 0.15 + Math.sin(spin * 2 + i) * 0.12;
            world.spawnParticle(Particle.DUST, center.clone().add(Math.cos(angle) * 0.55, height, Math.sin(angle) * 0.55), 1, 0, 0, 0, 0, star);
        }
        long time = world.getTime();
        if (time > 12500 && time < 23500 && ThreadLocalRandom.current().nextInt(4) == 0) {
            world.spawnParticle(Particle.END_ROD, center.clone().add(0, 0.5, 0), 1, 0.4, 0.3, 0.4, 0.002);
        }
        if (decoration.parts.isEmpty()) {
            decoration.parts.add(world.spawn(center, TextDisplay.class, d -> {
                prepare(d);
                d.setText(MenuUtils.color("&e☽"));
                d.setBillboard(Display.Billboard.CENTER);
                d.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
                d.setBrightness(new Display.Brightness(15, 15));
                d.setTransformation(new Transformation(new Vector3f(), new AxisAngle4f(), new Vector3f(0.9F, 0.9F, 0.9F), new AxisAngle4f()));
            }));
        }
        if (frame % ORBIT_STEP_TICKS == 0) {
            double angle = -frame / (double) ORBIT_STEP_TICKS * (Math.PI / 10);
            Tasks.teleport(decoration.parts.get(0), center.clone().add(Math.cos(angle) * 0.85, 0.55, Math.sin(angle) * 0.85));
        }
    }

    /** A bubbling brew: two-colored bubbles rise and pop, with a quiet bubble now and then. */
    private static void witchcap(Location center, Palette palette) {
        World world = center.getWorld();
        ThreadLocalRandom random = ThreadLocalRandom.current();
        Color[] colors = palette.colors();
        Location top = center.clone().add(0, 0.1, 0);
        for (int i = 0; i < 2; i++) {
            Color color = colors[random.nextInt(colors.length)];
            world.spawnParticle(Particle.ENTITY_EFFECT, top.clone().add(random.nextDouble(-0.2, 0.2), random.nextDouble(0.1), random.nextDouble(-0.2, 0.2)),
                1, 0, 0, 0, 1, color);
        }
        if (random.nextInt(3) == 0) {
            Color from = colors[0];
            Color to = colors[colors.length - 1];
            world.spawnParticle(Particle.DUST_COLOR_TRANSITION, top.clone().add(random.nextDouble(-0.25, 0.25), 0.3 + random.nextDouble(0.4),
                random.nextDouble(-0.25, 0.25)), 1, 0, 0, 0, 0, new Particle.DustTransition(from, to, 0.6F));
        }
        if (random.nextInt(5) == 0) {
            world.spawnParticle(Particle.BUBBLE_POP, top.clone().add(0, 0.5, 0), 1, 0.15, 0.1, 0.15, 0.01);
        }
        if (random.nextInt(60) == 0) {
            world.playSound(center, org.bukkit.Sound.BLOCK_BUBBLE_COLUMN_BUBBLE_POP, 0.4F, 0.8F + random.nextFloat() * 0.4F);
        }
    }

    /** A thin stream of bubbles and a faint glow. */
    private static void coral(Location center) {
        World world = center.getWorld();
        ThreadLocalRandom random = ThreadLocalRandom.current();
        world.spawnParticle(Particle.BUBBLE_POP, center.clone().add(random.nextDouble(-0.1, 0.1), 0.3 + random.nextDouble(1.2), random.nextDouble(-0.1, 0.1)),
            1, 0, 0.05, 0, 0.01);
        if (random.nextInt(6) == 0) {
            world.spawnParticle(Particle.GLOW, center, 1, 0.3, 0.3, 0.3, 0);
        }
    }

    // ------------------------------------------------------------------ Prismatic Netherrack's fire

    /**
     * Whether Prismatic Netherrack burns with its own coloured fire: the resource pack has its flames. Without the pack
     * it keeps vanilla fire, with coloured sparks drawn over it.
     */
    public boolean coloredFire() {
        var skins = io.github.amitelia.occultech.Occultech.instance().skins();
        return skins != null && skins.isSkinned(io.github.amitelia.occultech.content.ItemKeys.slimefunId("PRISMATIC_NETHERRACK"));
    }

    /**
     * Lights a Prismatic Netherrack with its coloured fire: an invisible light block (level 15) takes the fire's place
     * on top - it never spreads or burns anything - and the flames are a display drawn while players are near. False if
     * something else is on top.
     */
    public boolean lightPrismatic(Block block) {
        Block above = block.getRelative(BlockFace.UP);
        Material type = above.getType();
        if (!type.isAir() && type != Material.FIRE && type != Material.SOUL_FIRE) {
            return false;
        }
        Levelled light = (Levelled) Material.LIGHT.createBlockData();
        light.setLevel(15);
        above.setBlockData(light, false);
        return true;
    }

    public static boolean prismaticLit(Block block) {
        return block.getRelative(BlockFace.UP).getType() == Material.LIGHT;
    }

    /** Puts the coloured fire out (left-click on top, water, or the block going away). */
    public void extinguishPrismatic(Block block) {
        Block above = block.getRelative(BlockFace.UP);
        if (above.getType() == Material.LIGHT) {
            above.setType(Material.AIR, false);
        }
        Decoration decoration = decorations.get(block.getLocation());
        if (decoration != null) {
            clearParts(decoration);
        }
    }

    /**
     * The fire on top. With the pack: the coloured flames (a display of the palette's fire model, full bright), fire
     * that arrives any other way (spread, lava, older saves) is turned into ours, and water puts it out. A few sparks
     * of the palette's hues either way; without the pack they are drawn over vanilla fire. Neighbouring blocks are
     * offset in hue so a pit of them ripples like rainbow glass.
     */
    private void prismaticFire(Block block, Decoration decoration, int palette, long frame) {
        Block above = block.getRelative(0, 1, 0);
        boolean colored = coloredFire();
        if (colored && (above.getType() == Material.FIRE || above.getType() == Material.SOUL_FIRE)) {
            lightPrismatic(block);
        }
        if (above.getType() == Material.LIGHT && above.getBlockData() instanceof Waterlogged wet && wet.isWaterlogged()) {
            extinguishPrismatic(block);
            return;
        }
        boolean lit = colored ? above.getType() == Material.LIGHT : above.getType() == Material.FIRE || above.getType() == Material.SOUL_FIRE;
        if (!lit) {
            clearParts(decoration);
            return;
        }
        if (colored && decoration.parts.isEmpty()) {
            ItemStack flames = new ItemStack(Material.PAPER);
            var meta = flames.getItemMeta();
            meta.setItemModel(new org.bukkit.NamespacedKey("occultech", "prismatic_fire" + (palette == 0 ? "" : "_v" + palette)));
            flames.setItemMeta(meta);
            decoration.parts.add(block.getWorld().spawn(above.getLocation().add(0.5, 0.5, 0.5), ItemDisplay.class, d -> {
                prepare(d);
                d.setItemStack(flames);
                d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setShadowRadius(0F);
            }));
        }
        if (ThreadLocalRandom.current().nextInt(colored ? 3 : 1) != 0) {
            return;   // with the coloured flames, sparks only now and then
        }
        // hue range per palette: rainbow (full circle), aurora (green-violet), dusk embers (red-violet)
        float start = palette == 1 ? 0.3F : palette == 2 ? 0.75F : 0F;
        float span = palette == 0 ? 1F : 0.4F;
        float phase = (float) ((frame * 0.01 + (block.getX() + block.getZ()) * 0.06) % 1.0);
        ThreadLocalRandom random = ThreadLocalRandom.current();
        Location base = above.getLocation().add(0.5, 0.1, 0.5);
        for (int i = 0; i < 4; i++) {
            float hue = (start + span * ((phase + i * 0.05F) % 1F)) % 1F;
            java.awt.Color rgb = java.awt.Color.getHSBColor(hue, 0.85F, 1F);
            Color color = Color.fromRGB(rgb.getRed(), rgb.getGreen(), rgb.getBlue());
            Location point = base.clone().add(random.nextDouble(-0.35, 0.35), random.nextDouble(0.7), random.nextDouble(-0.35, 0.35));
            if (i % 2 == 0) {
                block.getWorld().spawnParticle(Particle.DUST, point, 1, 0, 0, 0, 0, new Particle.DustOptions(color, 1.1F));
            } else {
                block.getWorld().spawnParticle(Particle.ENTITY_EFFECT, point, 1, 0, 0, 0, 1, color);
            }
        }
    }

    /**
     * A sigil on the floor: an outer circle, a turning five-pointed star, a counter-turning inner circle and five runes
     * on the points (flat text displays that glide round smoothly).
     */
    private void floorSigil(Location center, Decoration decoration, Palette palette, double radius, long frame) {
        World world = center.getWorld();
        Location floor = center.clone().add(0, 0.52, 0);
        Color color = palette.colors()[0];
        Particle.DustOptions ring = new Particle.DustOptions(color, 0.7F);
        Particle.DustOptions star = new Particle.DustOptions(color.mixColors(Color.WHITE), 0.6F);
        double spin = frame * 0.02;
        int points = (int) (radius * 12);
        for (int i = 0; i < points; i++) {
            double a = spin * 0.5 + Math.PI * 2 * i / points;
            world.spawnParticle(Particle.DUST, floor.clone().add(Math.cos(a) * radius, 0, Math.sin(a) * radius), 1, 0, 0, 0, 0, ring);
        }
        for (int i = 0; i < 10; i++) {
            double a = -spin + Math.PI * 2 * i / 10;
            world.spawnParticle(Particle.DUST, floor.clone().add(Math.cos(a) * radius * 0.35, 0, Math.sin(a) * radius * 0.35), 1, 0, 0, 0, 0, ring);
        }
        for (int i = 0; i < 5; i++) {
            double a1 = spin + Math.PI * 2 * i / 5;
            double a2 = spin + Math.PI * 2 * ((i + 2) % 5) / 5;
            for (double t = 0; t <= 1; t += radius > 2 ? 0.125 : 0.2) {
                double x = Math.cos(a1) * (1 - t) + Math.cos(a2) * t;
                double z = Math.sin(a1) * (1 - t) + Math.sin(a2) * t;
                world.spawnParticle(Particle.DUST, floor.clone().add(x * radius * 0.92, 0, z * radius * 0.92), 1, 0, 0, 0, 0, star);
            }
        }
        if (decoration.parts.isEmpty()) {
            String runes = "ᚠᚱᛟᚨᛉ";
            org.joml.Quaternionf flat = new org.joml.Quaternionf().rotateX((float) (-Math.PI / 2));
            for (int i = 0; i < 5; i++) {
                String rune = runes.substring(i, i + 1);
                decoration.parts.add(world.spawn(floor, TextDisplay.class, d -> {
                    prepare(d);
                    d.setText(MenuUtils.color("&f") + rune);
                    d.setBillboard(Display.Billboard.FIXED);
                    d.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
                    d.setBrightness(new Display.Brightness(15, 15));
                    d.setGlowing(false);
                    float s = (float) (radius > 2 ? 1.4 : 1.0);
                    d.setTransformation(new Transformation(new Vector3f(), flat, new Vector3f(s, s, s), new org.joml.Quaternionf()));
                }));
            }
        }
        if (frame % ORBIT_STEP_TICKS == 0) {
            for (int i = 0; i < decoration.parts.size(); i++) {
                double a = spin + Math.PI * 2 * i / decoration.parts.size();
                Tasks.teleport(decoration.parts.get(i), floor.clone().add(Math.cos(a) * radius * 1.08, 0.01, Math.sin(a) * radius * 1.08));
            }
        }
    }

    /** Opens for anyone within 6 blocks (and closes again), sending glowing motes drifting toward them. */
    private static void eyeblossom(Location center, Block block, Palette palette) {
        Player near = null;
        double best = 36;
        for (Player player : center.getWorld().getNearbyPlayers(center, 6)) {
            double d = player.getLocation().distanceSquared(center);
            if (d < best) {
                near = player;
                best = d;
            }
        }
        Material want = near != null ? Material.OPEN_EYEBLOSSOM : Material.CLOSED_EYEBLOSSOM;
        if (block.getType() != want) {
            // no physics: it's our own block, and the flower must not pop off
            block.setType(want, false);
            center.getWorld().playSound(center, near != null ? org.bukkit.Sound.BLOCK_EYEBLOSSOM_OPEN : org.bukkit.Sound.BLOCK_EYEBLOSSOM_CLOSE, 0.6F, 1F);
        }
        if (near != null && ThreadLocalRandom.current().nextInt(3) == 0) {
            Location from = center.clone().add(ThreadLocalRandom.current().nextDouble(-0.2, 0.2), 0.3, ThreadLocalRandom.current().nextDouble(-0.2, 0.2));
            center.getWorld().spawnParticle(Particle.TRAIL, from, 1, 0, 0, 0, 0,
                new Particle.Trail(near.getEyeLocation().subtract(0, 0.4, 0), palette.colors()[0], 40));
        }
    }

    /** A tiny, frozen model of the chosen boss turning above the board, with its name and win count. */
    private void trophy(Location center, Decoration decoration, Block block) {
        String choice = OcBlocks.getLocationInfo(block.getLocation(), TrophyBoard.TROPHY_KEY);
        if (!java.util.Objects.equals(choice, decoration.shown)) {
            clearParts(decoration);
            decoration.shown = choice;
        }
        Location top = center.clone().add(0, TROPHY_TOP, 0);   // on the pedestal's velvet cushion
        if (decoration.parts.isEmpty()) {
            String[] parts = choice == null ? null : choice.split(";", 3);
            String text = parts == null ? "&6Trophy Board\n&7Right-click to show a boss you've defeated"
                : "&c" + io.github.amitelia.occultech.setup.ContentRegistrar.title(parts[0]) + "\n&7Defeated &f" + parts[1] + "&7x by &f" + parts[2];
            decoration.parts.add(center.getWorld().spawn(top.clone().add(0, 1.25, 0), TextDisplay.class, d -> {
                prepare(d);
                d.setText(MenuUtils.color(text));
                d.setBillboard(Display.Billboard.CENTER);
                d.setShadowed(true);
                d.setBackgroundColor(Color.fromARGB(90, 10, 5, 20));
                d.setTransformation(new Transformation(new Vector3f(), new AxisAngle4f(), new Vector3f(0.6F, 0.6F, 0.6F), new AxisAngle4f()));
            }));
            EntityType type = parts == null ? null : modelType(parts[0]);
            if (type != null && type.getEntityClass() != null) {
                decoration.parts.add(center.getWorld().spawn(top, type.getEntityClass(), entity -> {
                    entity.setPersistent(false);
                    entity.setSilent(true);
                    entity.setInvulnerable(true);
                    entity.setGravity(false);
                    entity.getPersistentDataContainer().set(Keys.HOLOGRAM, PersistentDataType.BYTE, (byte) 1);
                    if (entity instanceof org.bukkit.entity.Mob mob) {
                        mob.setAI(false);
                        mob.setRemoveWhenFarAway(false);
                        mob.setCanPickupItems(false);
                    }
                    if (entity instanceof org.bukkit.entity.Slime slime) {
                        slime.setSize(2);
                    }
                    if (entity instanceof org.bukkit.entity.Phantom phantom) {
                        phantom.setShouldBurnInDay(false);
                    }
                    if (entity instanceof org.bukkit.entity.Ageable ageable) {
                        ageable.setAdult();
                    }
                    if (entity instanceof LivingEntity living && living.getAttribute(org.bukkit.attribute.Attribute.SCALE) != null) {
                        living.getAttribute(org.bukkit.attribute.Attribute.SCALE).setBaseValue(statueScale(entity));
                        living.setCollidable(false);
                    }
                }));
            }
        }
        // turn the model slowly (it has no AI, so it only moves when told)
        for (Entity part : decoration.parts) {
            if (part instanceof LivingEntity model && model.isValid()) {
                float yaw = model.getLocation().getYaw() + 6;
                model.setRotation(yaw, 0);
                model.setBodyYaw(yaw);
            }
        }
    }

    /** Statues stand on the Trophy Board's cushion, 15 px up the block. */
    static final double TROPHY_TOP = 15 / 16.0 - 0.5;
    /** Every boss statue's size: its largest dimension (or how far its look spreads) this many blocks. */
    static final double STATUE_SIZE = 0.75;

    /**
     * The scale that makes every boss the same size on the pedestal: by its larger dimension (height or width - a
     * spider or a guardian is wide, not tall), and for those whose look spreads past their hitbox, by how far it spreads
     * (a phantom's wings, a guardian's spikes, a slime's size).
     */
    static double statueScale(Entity entity) {
        double size = Math.max(entity.getHeight(), entity.getWidth());
        size *= switch (entity.getType()) {
            case PHANTOM -> 1.9;              // its wings span far beyond its flat hitbox
            case GUARDIAN, ELDER_GUARDIAN -> 1.3;   // the spikes
            case BREEZE, BLAZE -> 1.15;       // the swirl / the rods
            default -> 1.0;
        };
        return Math.max(0.0625, Math.min(1.0, STATUE_SIZE / Math.max(0.2, size)));
    }

    /** The entity a boss is built on, from recipes.yml's `base` (e.g. "3x WITCH", "DROWNED on ZOMBIE_NAUTILUS"). */
    private static EntityType modelType(String bossId) {
        var boss = io.github.amitelia.occultech.Occultech.instance().catalog().boss(bossId);
        if (boss.isEmpty()) {
            return null;
        }
        for (String word : boss.get().base().split(" ")) {
            try {
                EntityType type = EntityType.valueOf(word.toUpperCase(java.util.Locale.ROOT));
                if (type.isAlive() && type.isSpawnable()) {
                    return type;
                }
            } catch (IllegalArgumentException ignored) {
                // "3x", "on", ...
            }
        }
        return null;
    }

    // ------------------------------------------------------------------ helpers

    private static void prepare(Display display) {
        display.setPersistent(false);
        display.setTeleportDuration(ORBIT_STEP_TICKS);
        display.getPersistentDataContainer().set(Keys.HOLOGRAM, PersistentDataType.BYTE, (byte) 1);
    }

    private static void clearParts(Decoration decoration) {
        decoration.parts.forEach(Entity::remove);
        decoration.parts.clear();
    }
}
