package io.github.amitelia.occultech.decor;

import io.github.amitelia.occultech.core.Tasks;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.BiFunction;
import java.util.function.Function;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.Color;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.event.world.ChunkUnloadEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import io.github.amitelia.occultech.boss.Prop;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.CustomModelData;
import io.papermc.paper.threadedregions.scheduler.ScheduledTask;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;

/**
 * Fog machines (docs/art/decor/fog_machine): stage foggers, decor blocks built like the {@link Strobes}. The item is a
 * barrier; the machine faces the way the placing player looks, so its fog blows away from them. The machine is a
 * BetterModel model drawn at the block (a prop turned to its facing: packets only, nothing saved); the fog is soft
 * fog-puff sprites (item displays showing occultech:fog_puff_*, always facing the viewer, tinted the machine's fog
 * colour) that leave the real nozzle, glide out in a few long interpolated moves, settle at knee height and fade.
 * They're cosmetic: no blindness, nothing to collide with, never saved, and they never go further than about 4 blocks.
 *
 * <ul>
 * <li>right-click: the next mode (bursts: warm up 3 s, fog 5 s, pause 7 s; steady; off);</li>
 * <li>hit it: pick it up (only where you may break blocks: a BlockBreakEvent is asked first);</li>
 * <li>a creative player breaking the barrier also removes it.</li>
 * </ul>
 *
 * Each machine's timer runs on the region that owns its block (Paper's region scheduler, so it's Folia-safe): it starts
 * the fan clip and counts the cycle from the same tick, tints the heater ring and the status light from the timeline,
 * and emits the fog. The machines of a chunk are kept in its persistent data ({@link FogRecords}).
 */
public final class FogMachines implements Listener {

    public static final NamespacedKey ITEM = new NamespacedKey("occultech", "fog_machine");
    static final NamespacedKey CHUNK = new NamespacedKey("occultech", "fog_machines");
    private static final String HEATER = "heater";
    private static final String LED = "led";

    // the nozzle (tools/art/decor/fog_s3.py OUTLET), blocks from the block's floor centre, nozzle facing north
    static final double OUTLET_RIGHT = -2.2 / 16;
    static final double OUTLET_UP = 2.4 / 16;
    static final double OUTLET_FORWARD = 7.3 / 16;
    // the fog sprites (sessions 2 and 7)
    private static final int LIFE = 120;
    private static final int PATH = 90;
    private static final int[] SEGMENTS = {1, 10, 25, 50, 90};
    private static final double REACH = 3.4;
    private static final int MIN_LIGHT = 10;

    private final Plugin plugin;
    private final BiFunction<String, Location, Prop> props;
    private final Function<String, NamespacedKey> itemModels;
    private final Map<UUID, Map<Long, Live>> live = new ConcurrentHashMap<>();

    private static final class Sprite {
        final ItemDisplay display;
        final char shape;
        final double side;
        final double reach;
        final float roll;
        final int rgb;
        int age;
        int stage;

        Sprite(ItemDisplay display, char shape, double side, double reach, float roll, int rgb) {
            this.display = display;
            this.shape = shape;
            this.side = side;
            this.reach = reach;
            this.roll = roll;
            this.rgb = rgb;
        }
    }

    private static final class Live {
        FogRecords.Fogger fogger;
        @Nullable Prop prop;
        @Nullable ScheduledTask task;
        final List<Sprite> sprites = new ArrayList<>();
        long tick;
        int heater = -1;
        int led = -1;

        Live(FogRecords.Fogger fogger) {
            this.fogger = fogger;
        }
    }

    private static final class PickupCheck extends BlockBreakEvent {
        PickupCheck(Block block, Player player) {
            super(block, player);
        }
    }

    /**
     * @param props      draws a model at a location, turned to its yaw (null if BetterModel lacks it)
     * @param itemModels the pack's item model for an item id like FOG_MACHINE_RED or FOG_PUFF_A0, or null
     */
    public FogMachines(Plugin plugin, BiFunction<String, Location, Prop> props, Function<String, NamespacedKey> itemModels) {
        this.plugin = plugin;
        this.props = props;
        this.itemModels = itemModels;
    }

    public void start() {
        for (World world : Bukkit.getWorlds()) {
            Chunk[] chunks;
            try {
                chunks = world.getLoadedChunks();
            } catch (UnsupportedOperationException e) {
                continue;
            }
            for (Chunk chunk : chunks) {
                int cx = chunk.getX();
                int cz = chunk.getZ();
                Bukkit.getRegionScheduler().execute(plugin, world, cx, cz, () -> {
                    if (world.isChunkLoaded(cx, cz)) {
                        load(world.getChunkAt(cx, cz));
                    }
                });
            }
        }
    }

    public void shutdown() {
        live.values().forEach(foggers -> foggers.values().forEach(this::hide));
        live.clear();
    }

    // ---- the item --------------------------------------------------------------------------------------------------

    public ItemStack item(String colour, int amount) {
        String c = colour.toLowerCase(Locale.ROOT);
        ItemStack item = new ItemStack(Material.BARRIER, Math.max(1, amount));
        ItemMeta meta = item.getItemMeta();
        int rgb = FogRecords.PARTY.equals(c) ? 0xFFE682 : FogRecords.COLOURS.getOrDefault(c, 0xE2ECFF);
        meta.displayName(Component.text(FogRecords.displayName(c), TextColor.color(rgb)).decoration(TextDecoration.ITALIC, false));
        meta.lore(List.of(
            Component.text("Place it: the fog blows the way you face.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Right-click: bursts, steady or off.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Hit it to pick it up.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false)));
        NamespacedKey model = itemModels.apply("FOG_MACHINE_" + c.toUpperCase(Locale.ROOT));
        if (model != null) {
            meta.setItemModel(model);
        }
        meta.getPersistentDataContainer().set(ITEM, PersistentDataType.STRING, c);
        item.setItemMeta(meta);
        return item;
    }

    @Nullable
    public static String colourOf(@Nullable ItemStack item) {
        if (item == null || item.getType() != Material.BARRIER || !item.hasItemMeta()) {
            return null;
        }
        String c = item.getItemMeta().getPersistentDataContainer().get(ITEM, PersistentDataType.STRING);
        return FogRecords.isColour(c) ? c : null;
    }

    // ---- placing, modes, picking up ----------------------------------------------------------------------------------

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        String colour = colourOf(event.getItemInHand());
        if (colour != null && event.getBlockPlaced().getType() == Material.BARRIER) {
            place(event.getBlockPlaced(), colour, FogRecords.facingOf(event.getPlayer().getLocation().getYaw()));
        }
    }

    /** Sets a fog machine at {@code block} (made a barrier), its nozzle towards {@code facing}, on its first mode. */
    public void place(Block block, String colour, String facing) {
        if (block.getType() != Material.BARRIER) {
            block.setType(Material.BARRIER, false);
        }
        FogRecords.Fogger fogger = new FogRecords.Fogger(block.getX(), block.getY(), block.getZ(), colour, facing,
            FogRecords.FIRST);
        save(block.getChunk(), fogger, false);
        show(block.getWorld(), fogger);
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_METAL_PLACE, SoundCategory.BLOCKS, 0.8F, 0.9F);
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onInteract(PlayerInteractEvent event) {
        Block block = event.getClickedBlock();
        if (block == null || block.getType() != Material.BARRIER || event.getHand() != EquipmentSlot.HAND) {
            return;
        }
        Live fogger = at(block);
        if (fogger == null) {
            return;
        }
        Player player = event.getPlayer();
        if (event.getAction() == Action.RIGHT_CLICK_BLOCK && !player.isSneaking()) {
            event.setCancelled(true);
            String next = FogRecords.next(fogger.fogger.mode());
            setMode(block, next);
            player.sendActionBar(Component.text("Fog machine: " + FogRecords.modeName(next), NamedTextColor.GOLD));
        } else if (event.getAction() == Action.LEFT_CLICK_BLOCK) {
            event.setCancelled(true);
            if (!new PickupCheck(block, player).callEvent()) {
                return;
            }
            FogRecords.Fogger picked = remove(block);
            if (picked != null && player.getGameMode() != GameMode.CREATIVE) {
                give(player, item(picked.colour(), 1));
            }
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        if (event instanceof PickupCheck || event.getBlock().getType() != Material.BARRIER || at(event.getBlock()) == null) {
            return;
        }
        FogRecords.Fogger picked = remove(event.getBlock());
        if (picked != null && event.getPlayer().getGameMode() != GameMode.CREATIVE) {
            give(event.getPlayer(), item(picked.colour(), 1));
        }
    }

    /** Puts the machine at {@code block} on {@code mode}; false if there is none (or no such mode). */
    public boolean setMode(Block block, String mode) {
        Live fogger = at(block);
        if (fogger == null || !FogRecords.isMode(mode)) {
            return false;
        }
        fogger.fogger = fogger.fogger.withMode(mode);
        save(block.getChunk(), fogger.fogger, false);
        restart(fogger);
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_LEVER_CLICK, SoundCategory.BLOCKS,
            0.6F, fogger.fogger.on() ? 1.3F : 0.9F);
        return true;
    }

    @Nullable
    public FogRecords.Fogger foggerAt(Block block) {
        Live fogger = at(block);
        return fogger == null ? null : fogger.fogger;
    }

    /** The fog sprites alive at {@code block}'s machine now (for the self-test). */
    public int sprites(Block block) {
        Live fogger = at(block);
        return fogger == null ? 0 : fogger.sprites.size();
    }

    @Nullable
    public FogRecords.Fogger remove(Block block) {
        long key = LampRecords.key(block.getX(), block.getY(), block.getZ());
        Live fogger = live(block.getWorld()).remove(key);
        FogRecords.Fogger record = fogger != null ? fogger.fogger
            : records(block.getChunk()).stream().filter(f -> f.key() == key).findFirst().orElse(null);
        if (fogger != null) {
            hide(fogger);
        }
        if (record == null) {
            return null;
        }
        save(block.getChunk(), record, true);
        if (block.getType() == Material.BARRIER) {
            block.setType(Material.AIR);
        }
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_METAL_BREAK, SoundCategory.BLOCKS, 0.6F, 1.0F);
        return record;
    }

    private static void give(Player player, ItemStack item) {
        player.getInventory().addItem(item).values()
            .forEach(left -> player.getWorld().dropItemNaturally(player.getLocation(), left));
    }

    // ---- the model and the timeline -------------------------------------------------------------------------------

    static Vector facing(String facing) {
        return switch (facing) {
            case "north" -> new Vector(0, 0, -1);
            case "east" -> new Vector(1, 0, 0);
            case "west" -> new Vector(-1, 0, 0);
            default -> new Vector(0, 0, 1);
        };
    }

    /** Where a machine in {@code block} facing {@code facing} lets its fog out. */
    static Location outlet(World world, FogRecords.Fogger f) {
        Vector dir = facing(f.facing());
        Vector right = new Vector(-dir.getZ(), 0, dir.getX());
        return new Location(world, f.x() + 0.5, f.y(), f.z() + 0.5).add(right.multiply(OUTLET_RIGHT)).add(0, OUTLET_UP, 0)
            .add(dir.multiply(OUTLET_FORWARD));
    }

    private void show(World world, FogRecords.Fogger record) {
        Live fogger = new Live(record);
        live(world).put(record.key(), fogger);
        Location at = new Location(world, record.x() + 0.5, record.y(), record.z() + 0.5, FogRecords.yaw(record.facing()), 0F);
        fogger.prop = props.apply(FogRecords.MODEL, at);
        restart(fogger);
        fogger.task = Bukkit.getRegionScheduler().runAtFixedRate(plugin, at, task -> tick(world, fogger), 1L, 1L);
    }

    /** Starts the mode's fan clip and the cycle count together, and puts the heater and light on the timeline. */
    private static void restart(Live fogger) {
        fogger.tick = 0;
        fogger.heater = -1;
        fogger.led = -1;
        if (fogger.prop != null) {
            fogger.prop.animate(FogRecords.clip(fogger.fogger.mode()));
        }
        glow(fogger);
    }

    private static void glow(Live fogger) {
        if (fogger.prop == null) {
            return;
        }
        String mode = fogger.fogger.mode();
        int heater = FogRecords.heaterTint(Math.round(FogRecords.heat(mode, fogger.tick) * 20) / 20.0);
        if (heater != fogger.heater) {
            fogger.prop.tint(heater, HEATER);
            fogger.heater = heater;
        }
        int led = FogRecords.ledTint(mode, fogger.tick);
        if (led != fogger.led) {
            fogger.prop.tint(led, LED);
            fogger.led = led;
        }
    }

    private void tick(World world, Live fogger) {
        long now = fogger.tick++;
        FogRecords.Fogger f = fogger.fogger;
        if (now % 20 == 0) {
            Block block = world.getBlockAt(f.x(), f.y(), f.z());
            if (block.getType() != Material.BARRIER) {
                remove(block);
                return;
            }
            if (fogger.prop != null) {
                fogger.prop.refresh();
            }
        }
        if (now % 5 == 0) {
            glow(fogger);
        }
        if (now % FogRecords.EVERY == 0 && FogRecords.fogging(f.mode(), now) && itemModels.apply("FOG_PUFF_A0") != null) {
            emit(world, fogger, now);
        }
        move(world, fogger);
    }

    private void emit(World world, Live fogger, long now) {
        ThreadLocalRandom r = ThreadLocalRandom.current();
        Location nozzle = outlet(world, fogger.fogger);
        char shape = r.nextBoolean() ? 'a' : 'b';
        double side = r.nextGaussian() * 0.9;
        double reach = REACH * (0.75 + r.nextDouble() * 0.5);
        float roll = (float) (r.nextDouble() * Math.PI * 2);
        int rgb = FogRecords.fogTint(fogger.fogger.colour(), now);
        int block = Math.max(MIN_LIGHT, nozzle.getBlock().getLightFromBlocks());
        int sky = nozzle.getBlock().getLightFromSky();
        ItemDisplay display = world.spawn(nozzle, ItemDisplay.class, e -> {
            e.setPersistent(false);
            e.setItemStack(puff(shape, 0, rgb));
            e.setBillboard(Display.Billboard.CENTER);
            e.setShadowRadius(0);
            e.setViewRange(1.0F);
            e.setTeleportDuration(SEGMENTS[1] - SEGMENTS[0]);
            e.setInterpolationDuration(SEGMENTS[1] - SEGMENTS[0]);
            e.setTransformation(transform(scale(0), roll));
            e.setBrightness(new Display.Brightness(block, sky));
        });
        fogger.sprites.add(new Sprite(display, shape, side, reach, roll, rgb));
    }

    /** A few long moves along the path (the client smooths them), then the puff hangs and fades. */
    private void move(World world, Live fogger) {
        Location nozzle = null;
        Vector dir = null;
        for (var it = fogger.sprites.iterator(); it.hasNext(); ) {
            Sprite s = it.next();
            s.age++;
            if (!s.display.isValid() || s.age >= LIFE) {
                s.display.remove();
                it.remove();
                continue;
            }
            for (int k = 0; k < SEGMENTS.length - 1; k++) {
                if (s.age == SEGMENTS[k]) {
                    if (nozzle == null) {
                        nozzle = outlet(world, fogger.fogger);
                        dir = facing(fogger.fogger.facing());
                    }
                    int span = SEGMENTS[k + 1] - SEGMENTS[k];
                    double u = SEGMENTS[k + 1] / (double) PATH;
                    s.display.setTeleportDuration(span);
                    Tasks.teleport(s.display, place(nozzle, dir, u, s.side, s.reach));
                    s.display.setInterpolationDelay(0);
                    s.display.setInterpolationDuration(span);
                    s.display.setTransformation(transform(scale(u), s.roll + (float) (u * 0.6)));
                }
            }
            double f = s.age / (double) LIFE;
            int stage = f < 0.5 ? 0 : f < 0.67 ? 1 : f < 0.82 ? 2 : 3;
            if (stage != s.stage) {
                s.stage = stage;
                s.display.setItemStack(puff(s.shape, stage, s.rgb));
            }
        }
    }

    /** Fast out and slowing, a small rise, then sinking to lie at about knee height, spreading out sideways. */
    private static Location place(Location nozzle, Vector dir, double u, double side, double reach) {
        double out = reach * (1 - Math.pow(1 - u, 2.2));
        double rise = 0.38 * Math.sin(Math.PI * Math.min(u * 1.6, 1.0)) + 0.11 * (u * u * (3 - 2 * u));
        Vector across = new Vector(-dir.getZ(), 0, dir.getX());
        return nozzle.clone().add(dir.clone().multiply(out)).add(across.multiply(side * Math.pow(u, 1.3) * 1.6))
            .add(0, rise, 0);
    }

    private static float scale(double u) {
        return (float) (0.3 + 2.4 * Math.pow(u, 0.7));
    }

    private static Transformation transform(float s, float roll) {
        return new Transformation(new Vector3f(), new AxisAngle4f(roll, 0, 0, 1), new Vector3f(s, s, s), new AxisAngle4f());
    }

    private ItemStack puff(char shape, int stage, int rgb) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta meta = item.getItemMeta();
        NamespacedKey model = itemModels.apply("FOG_PUFF_" + Character.toUpperCase(shape) + stage);
        if (model != null) {
            meta.setItemModel(model);
        }
        item.setItemMeta(meta);
        item.setData(DataComponentTypes.CUSTOM_MODEL_DATA, CustomModelData.customModelData().addColor(Color.fromRGB(rgb)).build());
        return item;
    }

    private void hide(Live fogger) {
        if (fogger.task != null) {
            fogger.task.cancel();
            fogger.task = null;
        }
        fogger.sprites.forEach(s -> s.display.remove());
        fogger.sprites.clear();
        if (fogger.prop != null) {
            fogger.prop.remove();
            fogger.prop = null;
        }
    }

    @Nullable
    private Live at(Block block) {
        return live(block.getWorld()).get(LampRecords.key(block.getX(), block.getY(), block.getZ()));
    }

    private Map<Long, Live> live(World world) {
        return live.computeIfAbsent(world.getUID(), id -> new ConcurrentHashMap<>());
    }

    public List<String> summary() {
        Map<String, Integer> counts = new java.util.TreeMap<>();
        live.values().forEach(foggers -> foggers.values().forEach(f -> counts.merge(
            f.fogger.colour() + " " + f.fogger.facing() + " (" + f.fogger.mode() + ")", 1, Integer::sum)));
        List<String> out = new ArrayList<>();
        counts.forEach((k, v) -> out.add(k + ": " + v));
        return out;
    }

    // ---- chunks --------------------------------------------------------------------------------------------------

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        load(event.getChunk());
    }

    @EventHandler
    public void onChunkUnload(ChunkUnloadEvent event) {
        Map<Long, Live> foggers = live(event.getWorld());
        for (FogRecords.Fogger record : records(event.getChunk())) {
            Live fogger = foggers.remove(record.key());
            if (fogger != null) {
                hide(fogger);
            }
        }
    }

    private void load(Chunk chunk) {
        List<FogRecords.Fogger> records = records(chunk);
        if (records.isEmpty()) {
            return;
        }
        World world = chunk.getWorld();
        List<FogRecords.Fogger> kept = new ArrayList<>();
        for (FogRecords.Fogger record : records) {
            if (world.getBlockAt(record.x(), record.y(), record.z()).getType() != Material.BARRIER) {
                continue;
            }
            kept.add(record);
            if (!live(world).containsKey(record.key())) {
                show(world, record);
            }
        }
        if (kept.size() != records.size()) {
            write(chunk, kept);
        }
    }

    private static List<FogRecords.Fogger> records(Chunk chunk) {
        return FogRecords.decode(chunk.getPersistentDataContainer().get(CHUNK, PersistentDataType.STRING));
    }

    private static void save(Chunk chunk, FogRecords.Fogger fogger, boolean delete) {
        List<FogRecords.Fogger> records = new ArrayList<>(records(chunk));
        records.removeIf(f -> f.key() == fogger.key());
        if (!delete) {
            records.add(fogger);
        }
        write(chunk, records);
    }

    private static void write(Chunk chunk, List<FogRecords.Fogger> records) {
        if (records.isEmpty()) {
            chunk.getPersistentDataContainer().remove(CHUNK);
        } else {
            chunk.getPersistentDataContainer().set(CHUNK, PersistentDataType.STRING, FogRecords.encode(records));
        }
    }
}
