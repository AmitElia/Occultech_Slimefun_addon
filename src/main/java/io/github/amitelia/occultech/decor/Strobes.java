package io.github.amitelia.occultech.decor;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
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
import org.bukkit.block.BlockFace;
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
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;

/**
 * Strobe lights (docs/art/decor/strobe): moving-head decor blocks, built like the {@link LavaLamps}. The item is a
 * barrier; placed against the underside of a block it hangs from the ceiling, otherwise it stands on the floor. The
 * strobe is a BetterModel model drawn at the block (a prop: packets only, nothing saved); one model pair serves every
 * light colour, its {@code lens} and {@code beam} bones tinted. A light block (level 10) sits on the open side while
 * it's on.
 *
 * <ul>
 * <li>right-click: the next program (sweep, circle, figure eight, scan, ballyhoo, drift, strobe flash, off);</li>
 * <li>hit it: pick it up (only where you may break blocks: a BlockBreakEvent is asked first);</li>
 * <li>a creative player breaking the barrier also removes it.</li>
 * </ul>
 *
 * The motion programs are clips in the model; the flash (under 3 a second) and the party light's colour steps run
 * from a per-strobe timer on the region that owns the block (Paper's region scheduler, so it's Folia-safe). The
 * strobes of a chunk are kept in its persistent data ({@link StrobeRecords}).
 */
public final class Strobes implements Listener {

    public static final NamespacedKey ITEM = new NamespacedKey("occultech", "strobe");
    static final NamespacedKey CHUNK = new NamespacedKey("occultech", "strobes");
    private static final int LIGHT = 10;
    private static final String LENS = "lens";
    private static final String BEAM = "beam";

    private final Plugin plugin;
    private final BiFunction<String, Location, Prop> props;
    private final Function<String, NamespacedKey> itemModels;
    /** Strobes in loaded chunks, by world and block. */
    private final Map<UUID, Map<Long, Live>> live = new ConcurrentHashMap<>();

    private static final class Live {
        StrobeRecords.Strobe strobe;
        @Nullable Prop prop;
        @Nullable ScheduledTask task;
        long tick;
        boolean beamShown = true;
        int tint = -1;

        Live(StrobeRecords.Strobe strobe) {
            this.strobe = strobe;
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
     * @param itemModels the pack's item model for an item id like STROBE_RED, or null
     */
    public Strobes(Plugin plugin, BiFunction<String, Location, Prop> props, Function<String, NamespacedKey> itemModels) {
        this.plugin = plugin;
        this.props = props;
        this.itemModels = itemModels;
    }

    /** Draws the strobes of the chunks already loaded (the plugin starts after the spawn chunks load). */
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
        live.values().forEach(strobes -> strobes.values().forEach(this::hide));
        live.clear();
    }

    // ---- the item --------------------------------------------------------------------------------------------------

    public ItemStack item(String light, int amount) {
        String l = light.toLowerCase(Locale.ROOT);
        ItemStack item = new ItemStack(Material.BARRIER, Math.max(1, amount));
        ItemMeta meta = item.getItemMeta();
        int rgb = StrobeRecords.PARTY.equals(l) ? 0xFFC850 : StrobeRecords.COLOURS.getOrDefault(l, 0xFFFFFF);
        meta.displayName(Component.text(StrobeRecords.displayName(l), TextColor.color(rgb)).decoration(TextDecoration.ITALIC, false));
        meta.lore(List.of(
            Component.text("Place it on a floor, or under a ceiling to hang it.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Right-click: next program (or off).", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
            Component.text("Hit it to pick it up.", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false)));
        NamespacedKey model = itemModels.apply("STROBE_" + l.toUpperCase(Locale.ROOT));
        if (model != null) {
            meta.setItemModel(model);
        }
        meta.getPersistentDataContainer().set(ITEM, PersistentDataType.STRING, l);
        item.setItemMeta(meta);
        return item;
    }

    @Nullable
    public static String lightOf(@Nullable ItemStack item) {
        if (item == null || item.getType() != Material.BARRIER || !item.hasItemMeta()) {
            return null;
        }
        String light = item.getItemMeta().getPersistentDataContainer().get(ITEM, PersistentDataType.STRING);
        return StrobeRecords.isLight(light) ? light : null;
    }

    // ---- placing, programs, picking up -------------------------------------------------------------------------------

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        String light = lightOf(event.getItemInHand());
        Block placed = event.getBlockPlaced();
        if (light != null && placed.getType() == Material.BARRIER) {
            boolean hung = event.getBlockAgainst().equals(placed.getRelative(BlockFace.UP));    // the underside of a block
            place(placed, light, hung);
        }
    }

    /** Sets a strobe at {@code block} (made a barrier), on its first program. */
    public void place(Block block, String light, boolean hung) {
        if (block.getType() != Material.BARRIER) {
            block.setType(Material.BARRIER, false);
        }
        StrobeRecords.Strobe strobe = new StrobeRecords.Strobe(block.getX(), block.getY(), block.getZ(), light, hung,
            StrobeRecords.FIRST);
        save(block.getChunk(), strobe, false);
        show(block.getWorld(), strobe);
        light(block, hung, true);
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_METAL_PLACE, SoundCategory.BLOCKS, 0.8F, 1.1F);
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onInteract(PlayerInteractEvent event) {
        Block block = event.getClickedBlock();
        if (block == null || block.getType() != Material.BARRIER || event.getHand() != EquipmentSlot.HAND) {
            return;
        }
        Live strobe = at(block);
        if (strobe == null) {
            return;
        }
        Player player = event.getPlayer();
        if (event.getAction() == Action.RIGHT_CLICK_BLOCK && !player.isSneaking()) {
            event.setCancelled(true);
            String next = StrobeRecords.next(strobe.strobe.program());
            setProgram(block, next);
            player.sendActionBar(Component.text("Strobe: " + StrobeRecords.programName(next), NamedTextColor.GOLD));
        } else if (event.getAction() == Action.LEFT_CLICK_BLOCK) {
            event.setCancelled(true);
            if (!new PickupCheck(block, player).callEvent()) {
                return;   // a protection plugin said no
            }
            StrobeRecords.Strobe picked = remove(block);
            if (picked != null && player.getGameMode() != GameMode.CREATIVE) {
                give(player, item(picked.light(), 1));
            }
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        if (event instanceof PickupCheck || event.getBlock().getType() != Material.BARRIER || at(event.getBlock()) == null) {
            return;
        }
        StrobeRecords.Strobe picked = remove(event.getBlock());
        if (picked != null && event.getPlayer().getGameMode() != GameMode.CREATIVE) {
            give(event.getPlayer(), item(picked.light(), 1));
        }
    }

    /** Puts the strobe at {@code block} on {@code program}; false if there is none (or no such program). */
    public boolean setProgram(Block block, String program) {
        Live strobe = at(block);
        if (strobe == null || !StrobeRecords.isProgram(program)) {
            return false;
        }
        boolean wasOn = strobe.strobe.on();
        strobe.strobe = strobe.strobe.withProgram(program);
        save(block.getChunk(), strobe.strobe, false);
        look(strobe, true);
        if (wasOn != strobe.strobe.on()) {
            light(block, strobe.strobe.hung(), strobe.strobe.on());
        }
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_LEVER_CLICK, SoundCategory.BLOCKS,
            0.6F, strobe.strobe.on() ? 1.4F : 1.0F);
        return true;
    }

    /** The strobe at {@code block}, or null. */
    @Nullable
    public StrobeRecords.Strobe strobeAt(Block block) {
        Live strobe = at(block);
        return strobe == null ? null : strobe.strobe;
    }

    /** Takes the strobe at {@code block} away (barrier, light, model and record); returns it, or null if there was none. */
    @Nullable
    public StrobeRecords.Strobe remove(Block block) {
        long key = LampRecords.key(block.getX(), block.getY(), block.getZ());
        Live strobe = live(block.getWorld()).remove(key);
        StrobeRecords.Strobe record = strobe != null ? strobe.strobe
            : records(block.getChunk()).stream().filter(s -> s.key() == key).findFirst().orElse(null);
        if (strobe != null) {
            hide(strobe);
        }
        if (record == null) {
            return null;
        }
        save(block.getChunk(), record, true);
        light(block, record.hung(), false);
        if (block.getType() == Material.BARRIER) {
            block.setType(Material.AIR);
        }
        block.getWorld().playSound(block.getLocation().add(0.5, 0.5, 0.5), Sound.BLOCK_METAL_BREAK, SoundCategory.BLOCKS, 0.6F, 1.2F);
        return record;
    }

    private static void give(Player player, ItemStack item) {
        player.getInventory().addItem(item).values()
            .forEach(left -> player.getWorld().dropItemNaturally(player.getLocation(), left));
    }

    /** The light on the strobe's open side (above on a floor, below when hung): a light block in the air there. */
    static Block lightBlock(Block strobe, boolean hung) {
        return strobe.getRelative(0, hung ? -1 : 1, 0);
    }

    private static void light(Block strobe, boolean hung, boolean on) {
        Block spot = lightBlock(strobe, hung);
        if (on && spot.getType() == Material.AIR) {
            spot.setType(Material.LIGHT, false);
            Levelled data = (Levelled) spot.getBlockData();
            data.setLevel(LIGHT);
            spot.setBlockData(data, false);
        } else if (!on && spot.getType() == Material.LIGHT) {
            spot.setType(Material.AIR, false);
        }
    }

    // ---- the model ---------------------------------------------------------------------------------------------------

    private void show(World world, StrobeRecords.Strobe record) {
        Live strobe = new Live(record);
        live(world).put(record.key(), strobe);
        Location at = new Location(world, record.x() + 0.5, record.y(), record.z() + 0.5);
        strobe.prop = props.apply(StrobeRecords.model(record.hung()), at);
        look(strobe, true);
        // the flash and party colours (every tick), showing the model to players who come near and noticing a strobe
        // whose barrier was taken by other means (every second)
        strobe.task = Bukkit.getRegionScheduler().runAtFixedRate(plugin, at, task -> tick(world, strobe), 1L, 1L);
    }

    /** Puts the program's clip, beam and tint on the model; {@code clip} also restarts the program's clip. */
    private static void look(Live strobe, boolean clip) {
        Prop prop = strobe.prop;
        if (prop == null) {
            return;
        }
        StrobeRecords.Strobe s = strobe.strobe;
        if (clip) {
            prop.animate(StrobeRecords.clip(s.program()));
        }
        boolean lit = StrobeRecords.beamLit(s.program(), strobe.tick);
        if (lit) {
            prop.showPart(BEAM);
        } else {
            prop.hidePart(BEAM);
        }
        strobe.beamShown = lit;
        int tint = lit ? StrobeRecords.tint(s.light(), strobe.tick) : StrobeRecords.OFF_LENS;
        prop.tint(tint, LENS, BEAM);
        strobe.tint = tint;
    }

    private void tick(World world, Live strobe) {
        strobe.tick++;
        StrobeRecords.Strobe s = strobe.strobe;
        if (strobe.tick % 20 == 0) {
            Block block = world.getBlockAt(s.x(), s.y(), s.z());
            if (block.getType() != Material.BARRIER) {
                remove(block);
                return;
            }
            if (strobe.prop != null) {
                strobe.prop.refresh();
            }
        }
        boolean lit = StrobeRecords.beamLit(s.program(), strobe.tick);
        int tint = lit ? StrobeRecords.tint(s.light(), strobe.tick) : StrobeRecords.OFF_LENS;
        if (lit != strobe.beamShown || tint != strobe.tint) {
            look(strobe, false);
        }
    }

    private void hide(Live strobe) {
        if (strobe.task != null) {
            strobe.task.cancel();
            strobe.task = null;
        }
        if (strobe.prop != null) {
            strobe.prop.remove();
            strobe.prop = null;
        }
    }

    @Nullable
    private Live at(Block block) {
        return live(block.getWorld()).get(LampRecords.key(block.getX(), block.getY(), block.getZ()));
    }

    private Map<Long, Live> live(World world) {
        return live.computeIfAbsent(world.getUID(), id -> new ConcurrentHashMap<>());
    }

    /** The number of strobes drawn now, per light and program (for /occultech strobe list). */
    public List<String> summary() {
        Map<String, Integer> counts = new java.util.TreeMap<>();
        live.values().forEach(strobes -> strobes.values().forEach(s -> counts.merge(
            s.strobe.light() + (s.strobe.hung() ? " hung" : "") + " (" + s.strobe.program() + ")", 1, Integer::sum)));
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
        Map<Long, Live> strobes = live(event.getWorld());
        for (StrobeRecords.Strobe record : records(event.getChunk())) {
            Live strobe = strobes.remove(record.key());
            if (strobe != null) {
                hide(strobe);
            }
        }
    }

    private void load(Chunk chunk) {
        List<StrobeRecords.Strobe> records = records(chunk);
        if (records.isEmpty()) {
            return;
        }
        World world = chunk.getWorld();
        List<StrobeRecords.Strobe> kept = new ArrayList<>();
        for (StrobeRecords.Strobe record : records) {
            if (world.getBlockAt(record.x(), record.y(), record.z()).getType() != Material.BARRIER) {
                continue;   // the barrier went while the chunk was away: so did the strobe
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

    private static List<StrobeRecords.Strobe> records(Chunk chunk) {
        return StrobeRecords.decode(chunk.getPersistentDataContainer().get(CHUNK, PersistentDataType.STRING));
    }

    /** Adds (or replaces) {@code strobe} in its chunk's records, or with {@code delete} takes it out. */
    private static void save(Chunk chunk, StrobeRecords.Strobe strobe, boolean delete) {
        List<StrobeRecords.Strobe> records = new ArrayList<>(records(chunk));
        records.removeIf(s -> s.key() == strobe.key());
        if (!delete) {
            records.add(strobe);
        }
        write(chunk, records);
    }

    private static void write(Chunk chunk, List<StrobeRecords.Strobe> records) {
        if (records.isEmpty()) {
            chunk.getPersistentDataContainer().remove(CHUNK);
        } else {
            chunk.getPersistentDataContainer().set(CHUNK, PersistentDataType.STRING, StrobeRecords.encode(records));
        }
    }
}
