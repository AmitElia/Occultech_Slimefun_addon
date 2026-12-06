package io.github.amitelia.occultech.platform;

import java.util.Collection;
import java.util.List;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Location;
import org.bukkit.OfflinePlayer;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;

/**
 * What Occultech needs from the Slimefun plugin it runs on. One implementation per Slimefun (today SlimeFunCore,
 * {@code platform/sfcore}); nothing outside {@code platform/} sees which.
 */
public interface SlimefunBridge {

    enum Action { BREAK_BLOCK, PLACE_BLOCK, INTERACT_BLOCK, ATTACK_PLAYER, ATTACK_ENTITY, INTERACT_ENTITY }

    /** Registers groups, items, recipes, recipe types and researches with Slimefun (once, at startup). */
    void register(@Nonnull Collection<OcItem> items, @Nonnull List<ResearchDef> researches);

    /** Has the player unlocked the item's research (true without one)? Sends Slimefun's message if not and asked to. */
    boolean canUse(@Nonnull Player player, @Nonnull OcItem item, boolean message);

    /** Protection plugins (WorldGuard, claims) through Slimefun's protection manager. */
    boolean hasPermission(@Nonnull OfflinePlayer player, @Nonnull Location at, @Nonnull Action action);

    default boolean hasPermission(@Nonnull OfflinePlayer player, @Nonnull org.bukkit.block.Block block, @Nonnull Action action) {
        return hasPermission(player, block.getLocation(), action);
    }

    /** A recipe ingredient: a vanilla material name or a Slimefun id; null if neither. */
    @Nullable
    default ItemStack ingredient(@Nonnull String idOrMaterial) {
        org.bukkit.Material material = org.bukkit.Material.matchMaterial(idOrMaterial);
        return material != null && material.isItem() ? new ItemStack(material) : create(idOrMaterial);
    }

    /** A stack of any Slimefun item by id (another addon's too), or null if Slimefun has no such item. */
    @Nullable
    ItemStack create(@Nonnull String id);

    /** The display name of any Slimefun item by id, or null. */
    @Nullable
    String name(@Nonnull String id);

    /** Every Slimefun item id Slimefun knows (all addons). */
    @Nonnull
    Collection<String> allIds();

    /** Ancient Altar recipes of every Slimefun item: ingredients (8 pedestal ids, then the centre) and output id. */
    @Nonnull
    List<AltarRecipe> ancientAltarRecipes();

    record AltarRecipe(@Nonnull List<String> ingredients, @Nonnull String output, int amount) {}

    /**
     * Places an Occultech block from code (the block already shows its look) the way Slimefun stores a player's
     * placement, so its energy network, cargo and Networks know it. False if Slimefun refused or can't be reached.
     */
    default boolean placeAsSlimefun(@Nonnull org.bukkit.block.Block block, @Nonnull ItemStack item) {
        return false;
    }

    /**
     * Whether Slimefun stores the block at {@code block} as one of its own (machines, cargo and Networks only see those).
     * True too while Slimefun hasn't loaded that chunk's blocks yet.
     */
    default boolean isSlimefunBlock(@Nonnull org.bukkit.block.Block block) {
        return false;
    }

    /** Forgets a block placed with {@link #placeAsSlimefun} (Slimefun drops what its own menu held). */
    default void removeAsSlimefun(@Nonnull org.bukkit.block.Block block) {}

    /** What Slimefun's networks see of a placed block (self-test). */
    @Nonnull
    default Automation automationAt(@Nonnull org.bukkit.block.Block block, @Nonnull String id) {
        return new Automation(false, false, false, false);
    }

    /**
     * {@code stored}: Slimefun keeps the block (it was placed through Slimefun); {@code energy}: it has an energy
     * component (takes power from an energy network); {@code cargo}: cargo nodes can move items in and out;
     * {@code networks}: the Networks addon's importers, exporters and grids can.
     */
    record Automation(boolean stored, boolean energy, boolean cargo, boolean networks) {}

    /** Puts items into a block through the storage path cargo and Networks use; how many went in, -1 if it couldn't. */
    default int automationInsert(@Nonnull org.bukkit.block.Block block, @Nonnull String id, @Nonnull ItemStack item) {
        return -1;
    }

    /** Takes up to {@code amount} items of {@code type} out of a block through that path; what came out, or null. */
    @Nullable
    default ItemStack automationWithdraw(@Nonnull org.bukkit.block.Block block, @Nonnull String id, @Nonnull org.bukkit.Material type, int amount) {
        return null;
    }

    /** A research of ours: key, legacy numeric id, name, level cost and the item ids it unlocks. */
    record ResearchDef(@Nonnull String key, int id, @Nonnull String name, int cost, @Nonnull List<String> items) {}
}
