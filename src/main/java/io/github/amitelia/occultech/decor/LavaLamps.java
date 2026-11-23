package io.github.amitelia.occultech.decor;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.BiFunction;
import java.util.function.Function;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.Levelled;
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

import io.github.amitelia.occultech.boss.Prop;
import io.papermc.paper.threadedregions.scheduler.ScheduledTask;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;

/**
 * Lava lamps (docs/art/decor/lava_lamp): decor blocks. The item is a barrier; placing it is ordinary block placement
 * (so protection plugins see a normal BlockPlaceEvent), and the barrier gives the lamp its collision. The lamp itself
 * is a BetterModel model drawn at the block (a prop: packets only, nothing saved), playing its wax loop; a light block
 * (level 12) sits above it while it's on.
 *
 * <ul>
 * <li>right-click: switch on or off (sneak to place a block against it instead);</li>
 * <li>hit it: pick it up (only where you may break blocks: a BlockBreakEvent is asked first);</li>
 * <li>a creative player breaking the barrier also removes it.</li>
 * </ul>
 *
 * The lamps of a chunk are kept in the chunk's persistent data ({@link LampRecords}); their models are drawn when the
 * chunk loads and dropped when it unloads. Everything runs on the region that owns the block (Paper's region
 * scheduler, so the same code is Folia-safe).
 */
public final class LavaLamps implements Listener {

    public static final NamespacedKey ITEM = new NamespacedKey("occultech", "lava_lamp");
    static final NamespacedKey CHUNK = new NamespacedKey("occultech", "lava_lamps");
    private static final int LIGHT = 12;

    private final Plugin plugin;
    private final BiFunction<String, Location, Prop> props;
    private final Function<String, NamespacedKey> itemModels;
    /** Lamps in loaded chunks, by world and block. */
    private final Map<UUID, Map<Long, Live>> live = new ConcurrentHashMap<>();

    private static final class Live {
        LampRecords.Lamp lamp;
        @Nullable Prop prop;
        @Nullable ScheduledTask task;

        Live(LampRecords.Lamp lamp) {
            this.lamp = lamp;
        }
    }

    /** A break check we ask protection plugins; our own break handler ignores it. */
    private static final class PickupCheck extends BlockBreakEvent {
        PickupCheck(Block block, Player player) {
            super(block, player);
        }
    }

    /**
     * @param props      draws a model at a location (null if BetterModel lacks it)
     * @param itemModels the pack's item model for an item id like LAVA_LAMP_CLASSIC, or null
     */
    public LavaLamps(Plugin plugin, BiFunction<String, Location, Prop> props, Function<String, NamespacedKey> itemModels) {
        this.plugin = plugin;
        this.props = props;
        this.itemModels = itemModels;
    }

    /** Draws the lamps of the chunks already loaded (the plugin starts after the spawn chunks load). */
    public void start() {
        for (World world : Bukkit.getWorlds()) {
            Chunk[] chunks;
            try {
                chunks = world.getLoadedChunks();
            } catch (UnsupportedOperationException e) {
                continue;   // Folia: chunks loading from now on still arrive as ChunkLoadEvents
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
        live.values().forEach(lamps -> lamps.values().forEach(this::hide));
        live.clear();
    }

    // ---- the item --------------------------------------------------------------------------------------------------

    public ItemStack item(String colourway, int amount) {
        String cw = colourway.toLowerCase(java.util.Locale.ROOT);
        ItemStack item = new ItemStack(Material.BARRIER, Math.max(1, amount));
        ItemMeta meta = item.getItemMeta();
        meta.displayName(Component.text(LampRecords.displayName(cw), NamedTextColor.GOLD).decoration(TextDecoration.ITALIC, false));
        meta.lore(List.of(
            Component.text("Place it like a block.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Right-click: switch on or off.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Hit it to pick it up.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false)));
        NamespacedKey model = itemModels.apply("LAVA_LAMP_" + cw.toUpperCase(java.util.Locale.ROOT));
        if (model != null) {
            meta.setItemModel(model);
        }
        meta.getPersistentDataContainer().set(ITEM, PersistentDataType.STRING, cw);
        item.setItemMeta(meta);
        return item;
    }

    @Nullable
    public static String colourwayOf(@Nullable ItemStack item) {
        if (item == null || item.getType() != Material.BARRIER || !item.hasItemMeta()) {
            return null;
        }
        String cw = item.getItemMeta().getPersistentDataContainer().get(ITEM, PersistentDataType.STRING);
        return LampRecords.isColourway(cw) ? cw : null;
    }

    // ---- placing, switching, picking up ----------------------------------------------------------------------------

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        String cw = colourwayOf(event.getItemInHand());
        if (cw != null && event.getBlockPlaced().getType() == Material.BARRIER) {
            place(event.getBlockPlaced(), cw);
        }
    }

    /** Sets a lamp at {@code block} (made a barrier), switched on. */
    public void place(Block block, String colourway) {
        if (block.getType() != Material.BARRIER) {
            block.setType(Material.BARRIER, false);
        }
        LampRecords.Lamp lamp = new LampRecords.Lamp(block.getX(), block.getY(), block.getZ(), colourway, true);
        save(block.getChunk(), lamp, false);
        show(block.getWorld(), lamp);
        light(block, true);
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_GLASS_PLACE, SoundCategory.BLOCKS, 0.8F, 1.2F);
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onInteract(PlayerInteractEvent event) {
        Block block = event.getClickedBlock();
        if (block == null || block.getType() != Material.BARRIER || event.getHand() != EquipmentSlot.HAND) {
            return;
        }
        Live lamp = at(block);
        if (lamp == null) {
            return;
        }
        Player player = event.getPlayer();
        if (event.getAction() == Action.RIGHT_CLICK_BLOCK && !player.isSneaking()) {
            event.setCancelled(true);
            switchLamp(block, !lamp.lamp.on());
        } else if (event.getAction() == Action.LEFT_CLICK_BLOCK) {
            event.setCancelled(true);
            if (!new PickupCheck(block, player).callEvent()) {
                return;   // a protection plugin said no
            }
            LampRecords.Lamp picked = remove(block);
            if (picked != null && player.getGameMode() != GameMode.CREATIVE) {
                give(player, item(picked.colourway(), 1));
            }
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        if (event instanceof PickupCheck || event.getBlock().getType() != Material.BARRIER || at(event.getBlock()) == null) {
            return;
        }
        LampRecords.Lamp picked = remove(event.getBlock());
        if (picked != null && event.getPlayer().getGameMode() != GameMode.CREATIVE) {
            give(event.getPlayer(), item(picked.colourway(), 1));
        }
    }

    /** Switches the lamp at {@code block}; false if there is none. */
    public boolean switchLamp(Block block, boolean on) {
        Live lamp = at(block);
        if (lamp == null || lamp.lamp.on() == on) {
            return lamp != null;
        }
        LampRecords.Lamp next = lamp.lamp.switched(on);
        save(block.getChunk(), next, false);
        hide(lamp);
        live(block.getWorld()).remove(next.key());
        show(block.getWorld(), next);
        light(block, on);
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_LEVER_CLICK, SoundCategory.BLOCKS,
            0.6F, on ? 1.4F : 1.0F);
        return true;
    }

    /** Takes the lamp at {@code block} away (barrier, light, model and record); returns it, or null if there was none. */
    @Nullable
    public LampRecords.Lamp remove(Block block) {
        Live lamp = live(block.getWorld()).remove(LampRecords.key(block.getX(), block.getY(), block.getZ()));
        LampRecords.Lamp record = lamp != null ? lamp.lamp
            : records(block.getChunk()).stream().filter(l -> l.key() == LampRecords.key(block.getX(), block.getY(), block.getZ()))
                .findFirst().orElse(null);
        if (lamp != null) {
            hide(lamp);
        }
        if (record == null) {
            return null;
        }
        save(block.getChunk(), record, true);
        light(block, false);
        if (block.getType() == Material.BARRIER) {
            block.setType(Material.AIR);
        }
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_GLASS_BREAK, SoundCategory.BLOCKS, 0.6F, 1.3F);
        return record;
    }

    private static void give(Player player, ItemStack item) {
        player.getInventory().addItem(item).values()
            .forEach(left -> player.getWorld().dropItemNaturally(player.getLocation(), left));
    }

    /** The light above the lamp: a level-12 light block in the air there while it's on. */
    private static void light(Block lamp, boolean on) {
        Block above = lamp.getRelative(0, 1, 0);
        if (on && above.getType() == Material.AIR) {
            above.setType(Material.LIGHT, false);
            Levelled data = (Levelled) above.getBlockData();
            data.setLevel(LIGHT);
            above.setBlockData(data, false);
        } else if (!on && above.getType() == Material.LIGHT) {
            above.setType(Material.AIR, false);
        }
    }

    // ---- the model ---------------------------------------------------------------------------------------------------

    private void show(World world, LampRecords.Lamp record) {
        Live lamp = new Live(record);
        live(world).put(record.key(), lamp);
        Location at = new Location(world, record.x() + 0.5, record.y(), record.z() + 0.5);
        lamp.prop = props.apply(LampRecords.model(record.colourway(), record.on()), at);
        if (lamp.prop != null && record.on()) {
            lamp.prop.animate("idle");
            lamp.prop.brightness(15, 15, "glass");
        }
        // shows the model to players who come near, and notices a lamp whose barrier was taken by other means
        lamp.task = Bukkit.getRegionScheduler().runAtFixedRate(plugin, at, task -> tick(world, lamp), 20L, 20L);
    }

    private void tick(World world, Live lamp) {
        LampRecords.Lamp record = lamp.lamp;
        Block block = world.getBlockAt(record.x(), record.y(), record.z());
        if (block.getType() != Material.BARRIER) {
            remove(block);
            return;
        }
        if (lamp.prop != null) {
            lamp.prop.refresh();
        }
    }

    private void hide(Live lamp) {
        if (lamp.task != null) {
            lamp.task.cancel();
            lamp.task = null;
        }
        if (lamp.prop != null) {
            lamp.prop.remove();
            lamp.prop = null;
        }
    }

    @Nullable
    private Live at(Block block) {
        return live(block.getWorld()).get(LampRecords.key(block.getX(), block.getY(), block.getZ()));
    }

    private Map<Long, Live> live(World world) {
        return live.computeIfAbsent(world.getUID(), id -> new ConcurrentHashMap<>());
    }

    /** The number of lamps drawn now, per colourway and state (for /occultech lamp list). */
    public List<String> summary() {
        Map<String, Integer> counts = new java.util.TreeMap<>();
        live.values().forEach(lamps -> lamps.values().forEach(l -> counts.merge(l.lamp.colourway() + (l.lamp.on() ? "" : " (off)"), 1, Integer::sum)));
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
        Map<Long, Live> lamps = live(event.getWorld());
        for (LampRecords.Lamp record : records(event.getChunk())) {
            Live lamp = lamps.remove(record.key());
            if (lamp != null) {
                hide(lamp);
            }
        }
    }

    private void load(Chunk chunk) {
        List<LampRecords.Lamp> records = records(chunk);
        if (records.isEmpty()) {
            return;
        }
        World world = chunk.getWorld();
        List<LampRecords.Lamp> kept = new ArrayList<>();
        for (LampRecords.Lamp record : records) {
            if (world.getBlockAt(record.x(), record.y(), record.z()).getType() != Material.BARRIER) {
                continue;   // the barrier went while the chunk was away: so did the lamp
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

    private static List<LampRecords.Lamp> records(Chunk chunk) {
        return LampRecords.decode(chunk.getPersistentDataContainer().get(CHUNK, PersistentDataType.STRING));
    }

    /** Adds (or replaces) {@code lamp} in its chunk's records, or with {@code delete} takes it out. */
    private static void save(Chunk chunk, LampRecords.Lamp lamp, boolean delete) {
        List<LampRecords.Lamp> records = new ArrayList<>(records(chunk));
        records.removeIf(l -> l.key() == lamp.key());
        if (!delete) {
            records.add(lamp);
        }
        write(chunk, records);
    }

    private static void write(Chunk chunk, List<LampRecords.Lamp> records) {
        if (records.isEmpty()) {
            chunk.getPersistentDataContainer().remove(CHUNK);
        } else {
            chunk.getPersistentDataContainer().set(CHUNK, PersistentDataType.STRING, LampRecords.encode(records));
        }
    }
}
