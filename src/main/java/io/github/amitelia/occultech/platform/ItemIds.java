package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

/**
 * The Slimefun id an item stack carries: {@code slimefun:slimefun_item} in its persistent data, the key classic
 * Slimefun and SlimeFunCore both use. Works for every Slimefun item, ours ({@code OCCULTECH_*}) and other addons'.
 */
public final class ItemIds {

    public static final NamespacedKey KEY = new NamespacedKey("slimefun", "slimefun_item");

    private ItemIds() {}

    /** The stack's Slimefun id, or null for a vanilla (or empty) stack. */
    @Nullable
    public static String of(@Nullable ItemStack stack) {
        if (stack == null || stack.getType().isAir() || !stack.hasItemMeta()) {
            return null;
        }
        return stack.getPersistentDataContainer().get(KEY, PersistentDataType.STRING);
    }

    public static boolean is(@Nullable ItemStack stack, @Nonnull String id) {
        return id.equals(of(stack));
    }

    public static void set(@Nonnull ItemMeta meta, @Nonnull String id) {
        meta.getPersistentDataContainer().set(KEY, PersistentDataType.STRING, id);
    }
}
