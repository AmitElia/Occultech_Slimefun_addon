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
    /**
     * The id of the block a stack places, {@code slimefun:slimefun_block}. SlimeFunCore only stores a placed block (and
     * so only runs it as a machine and lets cargo and Networks reach it) if the stack carries this.
     */
    public static final NamespacedKey BLOCK_KEY = new NamespacedKey("slimefun", "slimefun_block");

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

    /** Marks the stack as placing block {@code id} (see {@link #BLOCK_KEY}). */
    public static void setBlock(@Nonnull ItemMeta meta, @Nonnull String id) {
        meta.getPersistentDataContainer().set(BLOCK_KEY, PersistentDataType.STRING, id);
    }

    /** The block id the stack places, or null. */
    @Nullable
    public static String blockOf(@Nullable ItemStack stack) {
        if (stack == null || stack.getType().isAir() || !stack.hasItemMeta()) {
            return null;
        }
        return stack.getPersistentDataContainer().get(BLOCK_KEY, PersistentDataType.STRING);
    }
}
