package io.github.amitelia.occultech.platform.handlers;

import java.util.Optional;

import javax.annotation.Nonnull;

import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.event.Event.Result;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;

/** A right-click with an Occultech item, or on an Occultech block. */
public final class RightClick {

    private final PlayerInteractEvent event;

    public RightClick(@Nonnull PlayerInteractEvent event) {
        this.event = event;
    }

    public Player getPlayer() {
        return event.getPlayer();
    }

    /** The item in the hand that clicked (empty, never null). */
    public ItemStack getItem() {
        ItemStack item = event.getItem();
        return item == null ? ItemStack.empty() : item;
    }

    public EquipmentSlot getHand() {
        return event.getHand();
    }

    public Optional<Block> getClickedBlock() {
        return Optional.ofNullable(event.getClickedBlock());
    }

    public PlayerInteractEvent getInteractEvent() {
        return event;
    }

    /** Stops both the item's vanilla use and the block's. */
    public void cancel() {
        event.setUseItemInHand(Result.DENY);
        event.setUseInteractedBlock(Result.DENY);
    }

    public boolean cancelled() {
        return event.useItemInHand() == Result.DENY && event.useInteractedBlock() == Result.DENY;
    }
}
