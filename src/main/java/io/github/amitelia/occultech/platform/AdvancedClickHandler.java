package io.github.amitelia.occultech.platform;

import org.bukkit.entity.Player;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.inventory.ItemStack;

/** A click handler that also sees the click event (and the cursor). Its event method is the one menus call. */
public interface AdvancedClickHandler extends ClickHandler {

    boolean onClick(InventoryClickEvent event, Player player, int slot, ItemStack cursor, ClickAction action);
}
