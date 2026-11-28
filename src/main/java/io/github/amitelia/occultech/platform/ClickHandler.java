package io.github.amitelia.occultech.platform;

import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;

/** A menu slot was clicked: return true to let the click happen (take or place items), false to block it. */
@FunctionalInterface
public interface ClickHandler {

    boolean onClick(Player player, int slot, ItemStack item, ClickAction action);
}
