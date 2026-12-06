package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.NamespacedKey;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityPickupItemEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.Damageable;
import org.bukkit.persistence.PersistentDataType;

import io.github.amitelia.occultech.core.Tasks;

/**
 * Occultech items carry more than Slimefun's item definition holds: item models, worn-armor assets, attributes,
 * durability, custom block states. Stacks Occultech makes have it all (and a {@link #MARK}); stacks Slimefun makes
 * itself (its crafting multiblocks, its machines, the guide's cheat menu) start plain. This brings any plain
 * Occultech stack up to its registered look as soon as a player touches it: on pickup, on a click, when a container
 * opens or closes, and on join. Only Bukkit events; nothing of Slimefun's internals.
 */
public final class ItemLooks implements Listener {

    /** Set on every stack Occultech builds: the stack already has its full look. */
    public static final NamespacedKey MARK = new NamespacedKey("occultech", "look");

    /** Brings a plain Occultech stack up to its look (in place); false if it was fine or isn't ours. */
    public static boolean upgrade(@Nullable ItemStack stack) {
        if (stack == null || stack.getType().isAir() || !stack.hasItemMeta()) {
            return false;
        }
        OcItem item = OcItem.getByItem(stack);
        if (stack.getPersistentDataContainer().has(MARK, PersistentDataType.BYTE)) {
            // made before block stacks carried their block id: add it, or SlimeFunCore won't store the placed block
            String block = item == null ? null : ItemIds.blockOf(item.getItem());
            if (block == null || block.equals(ItemIds.blockOf(stack)) || item.getItem().getType() != stack.getType()) {
                return false;
            }
            stack.editMeta(meta -> ItemIds.setBlock(meta, block));
            return true;
        }
        if (item == null || item.getItem().getType() != stack.getType()) {
            return false;
        }
        Integer damage = stack.getItemMeta() instanceof Damageable d && d.hasDamage() ? d.getDamage() : null;
        stack.copyDataFrom(item.getItem(), type -> true);
        if (damage != null && stack.getItemMeta() instanceof Damageable d) {
            d.setDamage(damage);
            stack.setItemMeta(d);
        }
        return true;
    }

    /** Every slot of the inventory. */
    public static void upgrade(@Nonnull Inventory inventory) {
        ItemStack[] contents = inventory.getContents();
        for (int slot = 0; slot < contents.length; slot++) {
            if (upgrade(contents[slot])) {
                inventory.setItem(slot, contents[slot]);
            }
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPickup(EntityPickupItemEvent event) {
        ItemStack stack = event.getItem().getItemStack();
        if (upgrade(stack)) {
            event.getItem().setItemStack(stack);
        }
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onOpen(InventoryOpenEvent event) {
        upgrade(event.getInventory());
    }

    /** After the click has happened: the player's inventory and cursor (a craft, a machine's output, the guide). */
    @EventHandler(priority = EventPriority.MONITOR)
    public void onClick(InventoryClickEvent event) {
        if (event.getWhoClicked() instanceof Player player) {
            later(player);
        }
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onClose(InventoryCloseEvent event) {
        if (event.getPlayer() instanceof Player player) {
            later(player);
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        later(event.getPlayer());
    }

    private static void later(Player player) {
        Tasks.on(player, () -> {
            upgrade(player.getInventory());
            ItemStack cursor = player.getItemOnCursor();
            if (upgrade(cursor)) {
                player.setItemOnCursor(cursor);
            }
        });
    }
}
