package io.github.amitelia.occultech.items;

import java.util.Map;

import javax.annotation.Nullable;

import org.bukkit.ChatColor;
import org.bukkit.block.Block;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.boss.FightHooks;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcMenu;

/**
 * Slimefun side of the boss engine: loot items, catalyst refunds and the crash marker on the altar.
 * <p>
 * While a fight runs, the altar's block data holds {@value #ACTIVE_KEY} = the catalyst's id (or "none"). If the server
 * crashes mid-fight, the marker survives and the catalyst is returned the next time the altar loads.
 */
public final class OccultechFightHooks implements FightHooks {

    static final String ACTIVE_KEY = "occultech_active_fight";
    static final String NO_REFUND = "none";
    /** The fight's {@link io.github.amitelia.occultech.boss.FightState}, saved every few seconds and on shutdown. */
    static final String STATE_KEY = "occultech_fight_state";

    @Override
    public void giveLoot(Player player, String itemId, int amount) {
        OcItem item = OcItem.getById(itemId);
        if (item == null) {
            return;
        }
        ItemStack loot = item.getItem().clone();
        loot.setAmount(amount);
        Map<Integer, ItemStack> leftover = player.getInventory().addItem(loot);
        for (ItemStack rest : leftover.values()) {
            Item dropped = player.getWorld().dropItem(player.getLocation(), rest);
            dropped.setOwner(player.getUniqueId());
        }
        player.sendMessage(ChatColor.LIGHT_PURPLE + "You earned " + amount + "x " + item.getItemName() + ChatColor.LIGHT_PURPLE + ".");
    }

    @Override
    public void refund(Block altar, ItemStack item) {
        OcMenu menu = OcBlocks.getInventory(altar);
        if (menu != null && MenuUtils.isEmpty(menu.getItemInSlot(RitualAltar.CENTER_SLOT))) {
            menu.replaceExistingItem(RitualAltar.CENTER_SLOT, item);
        } else {
            altar.getWorld().dropItemNaturally(altar.getLocation().add(0.5, 1.2, 0.5), item);
        }
    }

    @Override
    public void markActive(Block altar, @Nullable ItemStack refund) {
        OcItem catalyst = refund == null ? null : OcItem.getByItem(refund);
        OcBlocks.addBlockInfo(altar, ACTIVE_KEY, catalyst == null ? NO_REFUND : catalyst.getId());
    }

    @Override
    public void clearActive(Block altar) {
        if (OcBlocks.hasBlockInfo(altar)) {
            OcBlocks.addBlockInfo(altar, ACTIVE_KEY, null);
            OcBlocks.addBlockInfo(altar, STATE_KEY, null);
        }
    }

    @Override
    public void saveState(Block altar, String state) {
        if (OcBlocks.hasBlockInfo(altar)) {
            OcBlocks.addBlockInfo(altar, STATE_KEY, state);
        }
    }

    /** The saved state of a fight that was running here, or null. */
    @Nullable
    String stateOf(Block altar) {
        return OcBlocks.getLocationInfo(altar.getLocation(), STATE_KEY);
    }

    /** The catalyst of a fight that was running here (null for none, or no marker). */
    @Nullable
    ItemStack catalystOf(Block altar) {
        String marker = OcBlocks.getLocationInfo(altar.getLocation(), ACTIVE_KEY);
        OcItem catalyst = marker == null || NO_REFUND.equals(marker) ? null : OcItem.getById(marker);
        return catalyst == null ? null : catalyst.getItem().clone();
    }

    /** After a crash: return the catalyst of a fight that no longer exists. */
    void recover(Block altar) {
        String marker = OcBlocks.getLocationInfo(altar.getLocation(), ACTIVE_KEY);
        if (marker == null) {
            return;
        }
        clearActive(altar);
        OcItem catalyst = NO_REFUND.equals(marker) ? null : OcItem.getById(marker);
        if (catalyst != null) {
            refund(altar, catalyst.getItem().clone());
        }
    }
}
