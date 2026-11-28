package io.github.amitelia.occultech.debug;

import javax.annotation.Nullable;

import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.Occultech;
import io.github.amitelia.occultech.content.ItemKeys;
import io.github.amitelia.occultech.items.OfferingBowl;
import io.github.amitelia.occultech.items.RitualAltar;
import io.github.amitelia.occultech.ritual.CirclePattern;
import io.github.amitelia.occultech.ritual.Circles;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcMenu;

/**
 * Shared helpers for the self-test and the showcase: placing Slimefun blocks and filling circle menus.
 */
final class DebugWorld {

    interface Recorder {
        void record(Block block);
    }

    private DebugWorld() {}

    /** Places a registered Slimefun block (type + block storage). Returns false if the id isn't registered. */
    static boolean placeSlimefun(Block block, String id, Recorder recorder) {
        OcItem item = OcItem.getById(id);
        if (item == null) {
            return false;
        }
        recorder.record(block);
        block.setType(io.github.amitelia.occultech.items.CustomBlockService.vanillaMaterial(item));
        // coral, conduits, chains, rods... are "waterlogged" by default when set from code
        if (block.getBlockData() instanceof org.bukkit.block.data.Waterlogged wet && wet.isWaterlogged()) {
            wet.setWaterlogged(false);
            block.setBlockData(wet, false);
        }
        // head-shaped Slimefun blocks need the item's texture, or they show up as plain Steve heads
        if (block.getState() instanceof org.bukkit.block.Skull skull && item.getItem().getItemMeta() instanceof org.bukkit.inventory.meta.SkullMeta meta
            && meta.getPlayerProfile() != null) {
            skull.setPlayerProfile(meta.getPlayerProfile());
            skull.update(true, false);
        }
        OcBlocks.store(block, id);
        if (io.github.amitelia.occultech.Occultech.instance().skins() != null) {
            io.github.amitelia.occultech.Occultech.instance().skins().ensure(block);
        }
        return true;
    }

    /** Builds the tier's circle centered on {@code altar} (all on the altar's layer). */
    static void buildCircle(Block altar, int tier, Recorder recorder) {
        CirclePattern pattern = Circles.forTier(tier);
        int r = pattern.radius();
        for (int dz = -r; dz <= r; dz++) {
            for (int dx = -r; dx <= r; dx++) {
                String glyph = pattern.glyphAt(dx, dz);
                if (glyph != null) {
                    placeSlimefun(altar.getRelative(dx, 0, dz), glyph, recorder);
                }
            }
        }
    }

    /** An item from an {@code ItemKeys} key (vanilla {@code mc:X} or a Slimefun id). */
    @Nullable
    static ItemStack item(String key, int amount) {
        ItemStack stack;
        if (ItemKeys.isVanilla(key)) {
            Material material = Material.matchMaterial(key.substring(ItemKeys.VANILLA.length()));
            if (material == null) {
                return null;
            }
            stack = new ItemStack(material);
        } else {
            OcItem item = OcItem.getById(key);
            // another addon's Slimefun item (Slimefun builds it)
            stack = item != null ? item.getItem().clone() : io.github.amitelia.occultech.platform.Platform.slimefun().create(key);
            if (stack == null) {
                return null;
            }
        }
        stack.setAmount(amount);
        return stack;
    }

    static void setAltarCenter(Block altar, @Nullable ItemStack item) {
        OcMenu menu = OcBlocks.getInventory(altar);
        if (menu != null) {
            menu.replaceExistingItem(RitualAltar.CENTER_SLOT, item);
        }
    }

    static void setBowl(Block bowl, @Nullable ItemStack item) {
        OcMenu menu = OcBlocks.getInventory(bowl);
        if (menu != null) {
            menu.replaceExistingItem(OfferingBowl.SLOT, item);
        }
    }

    /** Empties the menu of a circle block before it is removed, so nothing drops. */
    static void emptyMenu(Block block) {
        Occultech.instance().rituals().holograms().clear(block);
        String id = OcBlocks.checkID(block);
        if (Circles.OFFERING_BOWL.equals(id)) {
            setBowl(block, null);
        } else if (Circles.INITIATE_ALTAR.equals(id)) {
            setAltarCenter(block, null);
        }
    }
}
