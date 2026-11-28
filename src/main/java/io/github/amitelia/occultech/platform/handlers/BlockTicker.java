package io.github.amitelia.occultech.platform.handlers;

import org.bukkit.block.Block;

import io.github.amitelia.occultech.platform.BlockData;
import io.github.amitelia.occultech.platform.OcItem;

/**
 * Runs for every placed block of the item while its chunk is loaded, every {@code BlockRuntime.TICK_PERIOD} ticks,
 * on the thread of the region that owns the block (Folia).
 */
public abstract class BlockTicker implements ItemHandler {

    /** Kept for the old Slimefun shape: every tick is on the block's own region thread. */
    public boolean isSynchronized() {
        return true;
    }

    public abstract void tick(Block block, OcItem item, BlockData data);
}
