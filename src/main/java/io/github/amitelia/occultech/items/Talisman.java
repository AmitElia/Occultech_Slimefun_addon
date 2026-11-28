package io.github.amitelia.occultech.items;

import org.bukkit.Sound;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.handlers.ItemUseHandler;

/** A final talisman (see {@link TalismanService}): right-click opens its menu (Halo, Wishbone) or cycles its style (Aura). */
public class Talisman extends OccultItem {

    public Talisman(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output, TalismanService.Kind kind) {
        super(group, item, type, recipe, output);

        addItemHandler((ItemUseHandler) e -> {
            e.cancel();
            var hand = e.getHand();
            ItemStack held = e.getPlayer().getInventory().getItem(hand);
            if (kind == TalismanService.Kind.HALO) {
                TalismanService.openHaloMenu(e.getPlayer(), held);
                return;
            }
            if (kind == TalismanService.Kind.WISHBONE) {
                if (e.getPlayer().isSneaking()) {
                    e.getPlayer().sendActionBar(MenuUtils.color("&d" + getItemName() + "&7: " + TalismanService.toggleWishbone(e.getPlayer())));
                } else {
                    TalismanService.openWishboneMenu(e.getPlayer());
                }
                return;
            }
            String style = TalismanService.cycle(held, kind);
            e.getPlayer().getInventory().setItem(hand, held);
            e.getPlayer().sendActionBar(MenuUtils.color("&d" + getItemName() + "&7: " + style));
            e.getPlayer().playSound(e.getPlayer().getLocation(), Sound.BLOCK_AMETHYST_BLOCK_CHIME, 0.8F, 1.4F);
        });
    }
}
