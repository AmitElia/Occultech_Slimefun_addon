package io.github.amitelia.occultech.setup;

import org.bukkit.Material;

import io.github.amitelia.occultech.platform.OcRecipeType;

/**
 * Occultech's own recipe types, shown in the Slimefun guide.
 */
public final class OccultechRecipeTypes {

    public static final OcRecipeType RITUAL = OcRecipeType.own("ritual", "&5Occult Ritual", Material.LODESTONE,
        "", "&7Middle item: place it on the altar", "&7Others: one per Offering Bowl", "&7Then press &fBegin Ritual");

    public static final OcRecipeType BOSS_DROP = OcRecipeType.own("boss_drop", "&4Boss Drop", Material.WITHER_SKELETON_SKULL,
        "", "&7Dropped by the boss shown", "&7in the middle of the recipe");

    private OccultechRecipeTypes() {}
}
