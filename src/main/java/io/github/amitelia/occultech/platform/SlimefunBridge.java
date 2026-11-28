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

    /** A research of ours: key, legacy numeric id, name, level cost and the item ids it unlocks. */
    record ResearchDef(@Nonnull String key, int id, @Nonnull String name, int cost, @Nonnull List<String> items) {}
}
