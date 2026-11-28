package io.github.amitelia.occultech.items;

import java.util.List;

import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.handlers.BlockBreakHandler;
import io.github.amitelia.occultech.platform.BlockData;
import io.github.amitelia.occultech.platform.handlers.BlockTicker;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcMenu;
import io.github.amitelia.occultech.platform.OcMenuPreset;
import io.github.amitelia.occultech.platform.ItemTransportFlow;

/**
 * Holds one stack of offerings for a ritual. Contents are a Slimefun block menu, so Slimefun persists them;
 * the slot is locked while a ritual that uses this bowl is running. A hologram shows what's inside.
 */
public class OfferingBowl extends OcItem {

    public static final int SLOT = 4;
    private static final int[] BACKGROUND = { 0, 1, 2, 3, 5, 6, 7, 8 };

    public OfferingBowl(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output, RitualService rituals) {
        super(group, item, type, recipe, output);

        new OcMenuPreset(getId(), MenuUtils.color("&8Offering Bowl")) {

            @Override
            public void init() {
                drawBackground(BACKGROUND);
            }

            @Override
            public boolean canOpen(Block block, Player player) {
                return MenuUtils.canOpen(block, player);
            }

            @Override
            public int[] getSlotsAccessedByItemTransport(ItemTransportFlow flow) {
                // no cargo: offerings are placed by hand
                return new int[0];
            }

            @Override
            public void newInstance(OcMenu menu, Block block) {
                menu.addMenuClickHandler(SLOT, (p, slot, stack, action) -> !rituals.isLocked(block.getLocation()));
                menu.addPlayerInventoryClickHandler((p, slot, stack, action) -> !rituals.isLocked(block.getLocation()));
            }
        };

        addItemHandler(new BlockTicker() {
            @Override
            public boolean isSynchronized() {
                return true;
            }

            @Override
            public void tick(Block block, OcItem sfItem, BlockData data) {
                OcMenu menu = OcBlocks.getInventory(block);
                ItemStack content = menu == null ? null : menu.getItemInSlot(SLOT);
                if (MenuUtils.isEmpty(content)) {
                    rituals.holograms().show(block, null, null);
                } else {
                    rituals.holograms().show(block, content, "&7" + content.getAmount() + "x &f" + Holograms.nameOf(content));
                }
            }
        });

        addItemHandler(new BlockBreakHandler(false, false) {
            @Override
            public void onPlayerBreak(BlockBreakEvent e, ItemStack tool, List<ItemStack> drops) {
                rituals.holograms().clear(e.getBlock());
                OcMenu menu = OcBlocks.getInventory(e.getBlock());
                if (menu != null) {
                    menu.dropItems(e.getBlock().getLocation(), SLOT);
                }
            }
        });
    }
}
