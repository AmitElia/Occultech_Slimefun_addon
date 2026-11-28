package io.github.amitelia.occultech.items;

import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.NotPlaceable;

/**
 * A plain Occultech item (materials, drops, catalysts). Never placeable, even when its look is a block.
 */
public class OccultItem extends OcItem implements NotPlaceable {

    public OccultItem(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output) {
        super(group, item, type, recipe, output);
    }
}
