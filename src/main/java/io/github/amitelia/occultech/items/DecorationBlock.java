package io.github.amitelia.occultech.items;

import java.util.List;

import org.bukkit.block.Block;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.handlers.BlockBreakHandler;
import io.github.amitelia.occultech.platform.handlers.BlockUseHandler;
import io.github.amitelia.occultech.platform.BlockData;
import io.github.amitelia.occultech.platform.handlers.BlockTicker;

/**
 * A decoration block. Its visuals are drawn by {@link DecorationService}; sneak + right-click cycles its palette.
 */
public class DecorationBlock extends OcItem {

    public DecorationBlock(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output,
        DecorationService decorations, DecorationService.Kind kind) {
        super(group, item, type, recipe, output);

        addItemHandler(new BlockTicker() {
            @Override
            public boolean isSynchronized() {
                return true;
            }

            @Override
            public void tick(Block block, OcItem sfItem, BlockData data) {
                decorations.register(block, kind);
                io.github.amitelia.occultech.Occultech.instance().skins().ensureIfMissing(block, sfItem);
            }
        });

        addItemHandler((BlockUseHandler) e -> {
            org.bukkit.Material held = e.getItem() == null ? org.bukkit.Material.AIR : e.getItem().getType();
            if (held == org.bukkit.Material.FLINT_AND_STEEL || held == org.bukkit.Material.FIRE_CHARGE) {
                return; // lighting it (Prismatic Netherrack), not changing its look
            }
            if (!e.getPlayer().isSneaking()) {
                return; // a plain right-click places blocks against it; sneak + right-click changes its look
            }
            e.cancel();
            e.getClickedBlock().ifPresent(block -> {
                String palette = decorations.cyclePalette(block, kind);
                e.getPlayer().sendActionBar(MenuUtils.color("&d" + getItemName() + "&7: " + palette));
            });
        });

        addItemHandler(new BlockBreakHandler(false, false) {
            @Override
            public void onPlayerBreak(BlockBreakEvent e, ItemStack tool, List<ItemStack> drops) {
                if (kind == DecorationService.Kind.PRISMATIC_NETHERRACK) {
                    decorations.extinguishPrismatic(e.getBlock());
                }
                decorations.remove(e.getBlock());
            }
        });
    }
}
