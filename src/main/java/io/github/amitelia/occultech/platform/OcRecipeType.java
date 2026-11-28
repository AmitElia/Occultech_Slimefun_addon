package io.github.amitelia.occultech.platform;

import java.util.List;

import javax.annotation.Nonnull;

import org.bukkit.Material;

/**
 * How an item is made, as the guide shows it. {@code builtIn} types are Slimefun's own crafting multiblocks (their
 * keys are SlimeFunCore's, and SlimeFunCore crafts them); the others are Occultech's (rituals, boss drops, our
 * machines), shown in the guide only - Occultech does the crafting.
 */
public record OcRecipeType(@Nonnull String key, @Nonnull String name, @Nonnull Material icon, @Nonnull List<String> lore,
                           boolean builtIn) {

    public static final OcRecipeType ENHANCED_CRAFTING_TABLE = builtIn("enhanced_crafting_table");
    public static final OcRecipeType MAGIC_WORKBENCH = builtIn("magic_workbench");
    public static final OcRecipeType ARMOR_FORGE = builtIn("armor_forge");
    public static final OcRecipeType ANCIENT_ALTAR = builtIn("ancient_altar");
    public static final OcRecipeType SMELTERY = builtIn("smeltery");

    private static OcRecipeType builtIn(String key) {
        return new OcRecipeType(key, key, Material.CRAFTING_TABLE, List.of(), true);
    }

    /** An Occultech recipe type ({@code occultech_<id>}), shown in the guide. */
    public static OcRecipeType own(@Nonnull String id, @Nonnull String name, @Nonnull Material icon, @Nonnull String... lore) {
        return new OcRecipeType("occultech_" + id, name, icon, List.of(lore), false);
    }
}
