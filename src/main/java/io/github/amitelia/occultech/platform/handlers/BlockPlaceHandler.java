package io.github.amitelia.occultech.platform.handlers;

import org.bukkit.event.block.BlockPlaceEvent;

/** A player placed a block of the item; it is already stored (its data and menu exist). */
public abstract class BlockPlaceHandler implements ItemHandler {

    protected BlockPlaceHandler(boolean allowBlockPlacers) {}

    public abstract void onPlayerPlace(BlockPlaceEvent e);
}
