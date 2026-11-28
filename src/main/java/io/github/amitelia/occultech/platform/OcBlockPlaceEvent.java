package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;

import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.bukkit.inventory.ItemStack;

/** An Occultech block was placed and stored (after its place handler). Custom block looks hook in here. */
public final class OcBlockPlaceEvent extends Event {

    private static final HandlerList HANDLERS = new HandlerList();

    private final Player player;
    private final Block block;
    private final OcItem item;
    private final ItemStack itemInHand;

    public OcBlockPlaceEvent(@Nonnull Player player, @Nonnull Block block, @Nonnull OcItem item, @Nonnull ItemStack itemInHand) {
        this.player = player;
        this.block = block;
        this.item = item;
        this.itemInHand = itemInHand;
    }

    public Player getPlayer() {
        return player;
    }

    public Block getBlockPlaced() {
        return block;
    }

    public OcItem getSlimefunItem() {
        return item;
    }

    public ItemStack getItemStack() {
        return itemInHand;
    }

    @Override
    @Nonnull
    public HandlerList getHandlers() {
        return HANDLERS;
    }

    public static HandlerList getHandlerList() {
        return HANDLERS;
    }
}
