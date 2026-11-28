package io.github.amitelia.occultech.platform.handlers;

import java.util.List;

import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.inventory.ItemStack;

/**
 * A player breaks a placed block of the item. Cancelling the event keeps the block. Occultech blocks never break in
 * explosions and pistons never move them. Slimefun drops the block's own item; {@code drops} are extra drops.
 */
public abstract class BlockBreakHandler implements ItemHandler {

    /** The old Slimefun flags; Occultech blocks are always explosion- and android-proof. */
    protected BlockBreakHandler(boolean allowExplosions, boolean allowAndroids) {}

    public abstract void onPlayerBreak(BlockBreakEvent e, ItemStack tool, List<ItemStack> drops);
}
