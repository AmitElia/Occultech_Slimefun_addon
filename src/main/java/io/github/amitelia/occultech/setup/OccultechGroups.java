package io.github.amitelia.occultech.setup;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nonnull;

import org.bukkit.Material;

import io.github.amitelia.occultech.content.ItemCatalog;
import io.github.amitelia.occultech.platform.OcGroup;

/**
 * One Slimefun guide category per tier.
 */
public final class OccultechGroups {

    private static final Material[] ICONS = { Material.LODESTONE, Material.AMETHYST_CLUSTER, Material.PRISMARINE_CRYSTALS, Material.WITHER_ROSE };
    /** Guide main-page slots, after SlimeFunCore's own groups (which end at slot 34). */
    private static final int FIRST_SLOT = 36;
    private static final Map<Integer, OcGroup> GROUPS = new HashMap<>();

    private OccultechGroups() {}

    @Nonnull
    public static OcGroup forTier(@Nonnull ItemCatalog catalog, int tier) {
        return GROUPS.computeIfAbsent(tier, t -> new OcGroup("occultech_tier_" + t,
            "&5Occultech &8- &d" + catalog.tier(t).name(), ICONS[Math.min(t, ICONS.length - 1)], FIRST_SLOT + t));
    }
}
