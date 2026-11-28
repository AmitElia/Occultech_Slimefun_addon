package io.github.amitelia.occultech.items;

import java.util.Arrays;

import javax.annotation.Nullable;

import org.bukkit.ChatColor;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

import io.github.amitelia.occultech.platform.OcItem;

import io.github.amitelia.occultech.content.ItemKeys;

/**
 * Small helpers for block menus and item identity.
 */
final class MenuUtils {

    private MenuUtils() {}

    static boolean canOpen(Block block, Player player) {
        return player.hasPermission("slimefun.inventory.bypass")
            || io.github.amitelia.occultech.platform.Platform.slimefun().hasPermission(player, block.getLocation(), io.github.amitelia.occultech.platform.SlimefunBridge.Action.INTERACT_BLOCK);
    }

    static ItemStack icon(Material material, String name, String... lore) {
        ItemStack item = new ItemStack(material);
        ItemMeta meta = item.getItemMeta();
        meta.setDisplayName(color(name));
        meta.setLore(Arrays.stream(lore).map(MenuUtils::color).toList());
        item.setItemMeta(meta);
        return item;
    }

    static boolean isEmpty(@Nullable ItemStack item) {
        return item == null || item.getType().isAir() || item.getAmount() <= 0;
    }

    /** The {@link ItemKeys} identity of a stack: its Slimefun id, or {@code mc:MATERIAL} for vanilla items. */
    @Nullable
    static String keyOf(@Nullable ItemStack item) {
        if (isEmpty(item)) {
            return null;
        }
        String id = io.github.amitelia.occultech.platform.ItemIds.of(item);   // any Slimefun item (ours or another addon's)
        return id != null ? id : ItemKeys.vanilla(item.getType().name());
    }

    /** "TUBE_CORAL_BLOCK" -> "Tube Coral Block". */
    static String pretty(org.bukkit.Material material) {
        StringBuilder out = new StringBuilder();
        for (String word : material.name().split("_")) {
            out.append(out.isEmpty() ? "" : " ").append(word.charAt(0)).append(word.substring(1).toLowerCase());
        }
        return out.toString();
    }

    static String color(String text) {
        return ChatColor.translateAlternateColorCodes('&', text);
    }
}
