package io.github.amitelia.occultech.platform;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nonnull;

import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockExplodeEvent;
import org.bukkit.event.block.BlockPistonExtendEvent;
import org.bukkit.event.block.BlockPistonRetractEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.event.world.ChunkUnloadEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.Plugin;

import io.github.amitelia.occultech.core.Tasks;
import io.github.amitelia.occultech.platform.handlers.BlockBreakHandler;
import io.github.amitelia.occultech.platform.handlers.BlockPlaceHandler;
import io.github.amitelia.occultech.platform.handlers.BlockTicker;
import io.github.amitelia.occultech.platform.handlers.BlockUseHandler;
import io.github.amitelia.occultech.platform.handlers.ItemUseHandler;
import io.github.amitelia.occultech.platform.handlers.RightClick;

/**
 * Runs placed Occultech blocks: stores them when placed and forgets them when broken, ticks them (one region task
 * per chunk that has ticking blocks), opens their menus, calls item and block right-click handlers, and keeps them
 * out of explosions and pistons. Slimefun (SlimeFunCore) still owns the placement itself, protection checks and the
 * block's drop.
 */
public final class BlockRuntime implements Listener {

    /** Ticks between block ticks (Slimefun's default ticker delay). */
    public static final long TICK_PERIOD = 12L;

    private static BlockRuntime current;

    private final Map<OcBlocks.ChunkKey, Tasks.Handle> ticking = new ConcurrentHashMap<>();
    private final Map<Location, List<ItemStack>> pendingDrops = new ConcurrentHashMap<>();

    public void start(@Nonnull Plugin plugin) {
        current = this;
        Bukkit.getPluginManager().registerEvents(this, plugin);
        Bukkit.getPluginManager().registerEvents(new ItemLooks(), plugin);
        for (World world : Bukkit.getWorlds()) {
            try {
                for (Chunk chunk : world.getLoadedChunks()) {
                    Location center = new Location(world, (chunk.getX() << 4) + 8, 64, (chunk.getZ() << 4) + 8);
                    Tasks.at(center, () -> {
                        if (chunk.isLoaded()) {
                            tickChunk(chunk);
                        }
                    });
                    Tasks.at(center, () -> adopt(chunk), ADOPT_DELAY);
                }
            } catch (RuntimeException e) {
                // Folia: loaded chunks can't be listed from here; they start ticking on their next load
            }
        }
    }

    public void shutdown() {
        current = null;
        ticking.values().forEach(Tasks.Handle::cancel);
        ticking.clear();
        OcBlocks.saveAll();
    }

    /** A block was stored (placed, or set up by the self-test): its chunk ticks if it needs to. */
    static void stored(@Nonnull Block block) {
        if (current != null) {
            current.tickChunk(block.getChunk());
        }
    }

    // ---- ticking ----

    /** Starts the chunk's tick task if it has blocks that tick (idempotent). */
    public void tickChunk(@Nonnull Chunk chunk) {
        OcBlocks.ChunkKey key = OcBlocks.ChunkKey.of(chunk);
        if (ticking.containsKey(key) || !hasTicking(chunk)) {
            return;
        }
        Location center = new Location(chunk.getWorld(), (chunk.getX() << 4) + 8, 64, (chunk.getZ() << 4) + 8);
        ticking.put(key, Tasks.atTimer(center, handle -> {
            if (!chunk.isLoaded() || !tick(chunk)) {
                handle.cancel();
                ticking.remove(key);
            }
        }, TICK_PERIOD, TICK_PERIOD));
    }

    private static boolean hasTicking(Chunk chunk) {
        for (Map.Entry<Location, String> entry : OcBlocks.blocksIn(chunk)) {
            OcItem item = OcItem.getById(entry.getValue());
            if (item != null && item.handler(BlockTicker.class).isPresent()) {
                return true;
            }
        }
        return false;
    }

    /** One tick of every ticking block in the chunk; false once none is left. */
    private static boolean tick(Chunk chunk) {
        boolean any = false;
        for (Map.Entry<Location, String> entry : OcBlocks.blocksIn(chunk)) {
            OcItem item = OcItem.getById(entry.getValue());
            BlockTicker ticker = item == null ? null : item.handler(BlockTicker.class).orElse(null);
            if (ticker == null) {
                continue;
            }
            any = true;
            Location at = entry.getKey();
            try {
                ticker.tick(at.getBlock(), item, new BlockData(at));
            } catch (RuntimeException e) {
                Bukkit.getLogger().warning("[Occultech] " + item.getId() + " at " + at.getBlockX() + " " + at.getBlockY() + " "
                    + at.getBlockZ() + " failed to tick: " + e);
            }
        }
        return any;
    }

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        tickChunk(event.getChunk());
        Chunk chunk = event.getChunk();
        if (!OcBlocks.blocksIn(chunk).isEmpty()) {
            // after SlimeFunCore has loaded the chunk's own blocks (it does so off the region thread)
            Tasks.at(new Location(chunk.getWorld(), (chunk.getX() << 4) + 8, 64, (chunk.getZ() << 4) + 8), () -> adopt(chunk), ADOPT_DELAY);
        }
    }

    /** Ticks after a chunk loads before its blocks are handed to Slimefun (it loads its own block records first). */
    private static final long ADOPT_DELAY = 100L;

    /**
     * Hands Slimefun any placeable Occultech block in the chunk it doesn't store yet: blocks placed before block stacks
     * carried their block id ({@link ItemIds#BLOCK_KEY}), which Slimefun never stored, so the machines never ran and
     * cargo and Networks couldn't reach them. Slimefun skips a block it already has, or whose chunk it hasn't loaded.
     */
    static void adopt(@Nonnull Chunk chunk) {
        if (!chunk.isLoaded()) {
            return;
        }
        for (Map.Entry<Location, String> entry : OcBlocks.blocksIn(chunk)) {
            OcItem item = OcItem.getById(entry.getValue());
            if (item == null || !item.isPlaceable() || ItemIds.blockOf(item.getItem()) == null) {
                continue;
            }
            Block block = entry.getKey().getBlock();
            if (!Platform.slimefun().isSlimefunBlock(block)) {
                Platform.slimefun().placeAsSlimefun(block, item.getItem().clone());
            }
        }
    }

    @EventHandler
    public void onChunkUnload(ChunkUnloadEvent event) {
        Tasks.Handle task = ticking.remove(OcBlocks.ChunkKey.of(event.getChunk()));
        if (task != null) {
            task.cancel();
        }
        OcBlocks.unload(event.getChunk());
    }

    // ---- placing and breaking ----

    /** Slimefun placed (or a placement left standing) an Occultech block: store it, then its place handler. */
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        OcItem item = OcItem.getByItem(event.getItemInHand());
        if (item == null || !item.isPlaceable()) {
            return;
        }
        Block block = event.getBlockPlaced();
        OcBlocks.store(block, item.getId());
        item.handler(BlockPlaceHandler.class).ifPresent(handler -> handler.onPlayerPlace(event));
        Bukkit.getPluginManager().callEvent(new OcBlockPlaceEvent(event.getPlayer(), block, item, event.getItemInHand()));
        tickChunk(block.getChunk());
    }

    /** Before Slimefun's own break handling (HIGHEST): our handler may still keep the block (a locked altar). */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        OcItem item = OcBlocks.check(event.getBlock());
        if (item == null) {
            return;
        }
        List<ItemStack> drops = new ArrayList<>();
        item.handler(BlockBreakHandler.class).ifPresent(handler ->
            handler.onPlayerBreak(event, event.getPlayer().getInventory().getItemInMainHand(), drops));
        if (!drops.isEmpty() && !event.isCancelled()) {
            pendingDrops.put(event.getBlock().getLocation(), drops);
        }
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onBroken(BlockBreakEvent event) {
        Location at = event.getBlock().getLocation();
        List<ItemStack> drops = pendingDrops.remove(at);
        if (event.isCancelled() || OcBlocks.checkID(at) == null) {
            return;
        }
        OcBlocks.clearBlockInfo(at);
        if (drops != null) {
            drops.forEach(drop -> at.getWorld().dropItemNaturally(at.clone().add(0.5, 0.5, 0.5), drop));
        }
    }

    /** Occultech blocks never break in explosions. */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onEntityExplode(EntityExplodeEvent event) {
        event.blockList().removeIf(block -> OcBlocks.checkID(block) != null);
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onBlockExplode(BlockExplodeEvent event) {
        event.blockList().removeIf(block -> OcBlocks.checkID(block) != null);
    }

    /** Pistons never move them (their data stays where they were placed). */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPistonExtend(BlockPistonExtendEvent event) {
        if (event.getBlocks().stream().anyMatch(block -> OcBlocks.checkID(block) != null)) {
            event.setCancelled(true);
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPistonRetract(BlockPistonRetractEvent event) {
        if (event.getBlocks().stream().anyMatch(block -> OcBlocks.checkID(block) != null)) {
            event.setCancelled(true);
        }
    }

    /**
     * Hoppers and droppers never reach the vanilla block under an Occultech block. With display skins (the mode on a
     * server with Nexo) the Occult Forge is a real blast furnace and the Hollow Assembler a real crafter: a hopper would
     * fill their hidden vanilla inventory (and the blast furnace would smelt on its own) instead of the machine's menu.
     * Items reach our blocks through Slimefun's cargo and Networks.
     */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onHopper(org.bukkit.event.inventory.InventoryMoveItemEvent event) {
        if (isOurs(event.getDestination()) || isOurs(event.getSource())) {
            event.setCancelled(true);
        }
    }

    private static boolean isOurs(org.bukkit.inventory.Inventory inventory) {
        if (inventory.getHolder(false) instanceof Gui) {
            return false;   // one of our own menus (never a hopper's neighbour)
        }
        Location at = inventory.getLocation();
        return at != null && io.github.amitelia.occultech.core.Regions.ownsLoaded(at) && OcBlocks.checkID(at) != null;
    }

    // ---- right-clicks and menus ----

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent event) {
        if (event.getAction() != Action.RIGHT_CLICK_AIR && event.getAction() != Action.RIGHT_CLICK_BLOCK) {
            return;
        }
        Player player = event.getPlayer();
        RightClick click = new RightClick(event);

        // the held item first
        OcItem held = OcItem.getByItem(event.getItem());
        ItemUseHandler use = held == null ? null : held.handler(ItemUseHandler.class).orElse(null);
        if (use != null) {
            if (!held.canUse(player, true)) {
                click.cancel();
                return;
            }
            use.onRightClick(click);
            if (click.cancelled()) {
                return;
            }
        }

        // then the clicked block (main hand only: one action per click)
        Block block = event.getClickedBlock();
        if (block == null || event.getHand() != EquipmentSlot.HAND) {
            return;
        }
        OcItem placed = OcBlocks.check(block);
        if (placed == null) {
            return;
        }
        boolean placing = player.isSneaking() && event.getItem() != null && !event.getItem().getType().isAir();
        if (placing) {
            return;
        }
        if (!Platform.slimefun().hasPermission(player, block.getLocation(), SlimefunBridge.Action.INTERACT_BLOCK)) {
            return;
        }
        BlockUseHandler blockUse = placed.handler(BlockUseHandler.class).orElse(null);
        if (blockUse != null) {
            blockUse.onRightClick(click);
            if (click.cancelled()) {
                return;
            }
        }
        OcMenuPreset preset = OcMenuPreset.getPreset(placed.getId());
        if (preset != null) {
            click.cancel();
            OcMenu menu = OcBlocks.getInventory(block);
            if (menu != null && preset.canOpen(block, player)) {
                menu.open(player);
            }
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onClick(InventoryClickEvent event) {
        if (event.getView().getTopInventory().getHolder(false) instanceof Gui gui) {
            gui.click(event);
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDrag(InventoryDragEvent event) {
        if (event.getView().getTopInventory().getHolder(false) instanceof Gui gui) {
            gui.drag(event);
        }
    }

    @EventHandler
    public void onClose(InventoryCloseEvent event) {
        if (event.getView().getTopInventory().getHolder(false) instanceof Gui gui) {
            gui.closed();
        }
    }
}
