package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Location;
import org.bukkit.block.Block;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.core.Tasks;

/**
 * The menu of one placed Occultech block (an Offering Bowl's slot, an altar's center): its preset's layout plus the
 * block's own items, saved into the chunk with the block ({@link OcBlocks}). Shaped like Slimefun's old
 * {@code BlockMenu}.
 */
public final class OcMenu extends Gui {

    private final OcMenuPreset preset;
    private final Location location;
    @Nullable private ItemStack[] saved;
    private boolean saveQueued;

    OcMenu(@Nonnull OcMenuPreset preset, @Nonnull Location location, @Nullable ItemStack[] saved) {
        super(preset.getTitle());
        copyLayout(preset);
        this.preset = preset;
        this.location = location;
        this.saved = saved;
    }

    @Override
    protected void filled(@Nonnull Inventory inventory) {
        if (saved != null) {
            for (int slot = 0; slot < Math.min(saved.length, inventory.getSize()); slot++) {
                if (!isPresetSlot(slot) && saved[slot] != null && !saved[slot].getType().isAir()) {
                    inventory.setItem(slot, saved[slot]);
                }
            }
            saved = null;
        }
    }

    @Nonnull
    public OcMenuPreset getPreset() {
        return preset;
    }

    @Nonnull
    public Location getLocation() {
        return location.clone();
    }

    @Nonnull
    public Block getBlock() {
        return location.getBlock();
    }

    @Nullable
    public ItemStack getItemInSlot(int slot) {
        ItemStack item = getInventory().getItem(slot);
        return item == null || item.getType().isAir() ? null : item;
    }

    public void replaceExistingItem(int slot, @Nullable ItemStack item) {
        getInventory().setItem(slot, item);
        changed();
    }

    public void replaceExistingItem(int slot, @Nullable ItemStack item, boolean event) {
        replaceExistingItem(slot, item);
    }

    /** Takes {@code amount} from the slot. */
    public void consumeItem(int slot, int amount) {
        ItemStack item = getItemInSlot(slot);
        if (item == null) {
            return;
        }
        if (item.getAmount() <= amount) {
            getInventory().setItem(slot, null);
        } else {
            item.setAmount(item.getAmount() - amount);
            getInventory().setItem(slot, item);
        }
        changed();
    }

    public void consumeItem(int slot) {
        consumeItem(slot, 1);
    }

    /** Puts the item into these slots (stacking first); returns what didn't fit, or null. */
    @Nullable
    public ItemStack pushItem(@Nonnull ItemStack item, @Nonnull int... slots) {
        ItemStack rest = item.clone();
        Inventory inventory = getInventory();
        for (int pass = 0; pass < 2 && rest.getAmount() > 0; pass++) {
            for (int slot : slots) {
                if (rest.getAmount() <= 0) {
                    break;
                }
                ItemStack in = inventory.getItem(slot);
                if (pass == 0 && in != null && !in.getType().isAir() && in.isSimilar(rest)) {
                    int move = Math.min(rest.getAmount(), in.getMaxStackSize() - in.getAmount());
                    if (move > 0) {
                        in.setAmount(in.getAmount() + move);
                        inventory.setItem(slot, in);
                        rest.setAmount(rest.getAmount() - move);
                    }
                } else if (pass == 1 && (in == null || in.getType().isAir())) {
                    int move = Math.min(rest.getAmount(), rest.getMaxStackSize());
                    ItemStack placed = rest.clone();
                    placed.setAmount(move);
                    inventory.setItem(slot, placed);
                    rest.setAmount(rest.getAmount() - move);
                }
            }
        }
        changed();
        return rest.getAmount() > 0 ? rest : null;
    }

    /** Drops these slots' items at {@code at} and empties them. */
    public void dropItems(@Nonnull Location at, @Nonnull int... slots) {
        for (int slot : slots) {
            ItemStack item = getItemInSlot(slot);
            if (item != null) {
                at.getWorld().dropItemNaturally(at.clone().add(0.5, 0.5, 0.5), item);
                getInventory().setItem(slot, null);
            }
        }
        changed();
    }

    /** The block's own items (fixed slots left empty), for saving. */
    @Nonnull
    ItemStack[] contents() {
        if (saved != null) {
            return saved.clone();
        }
        ItemStack[] items = getInventory().getContents().clone();
        for (int slot = 0; slot < items.length; slot++) {
            if (isPresetSlot(slot)) {
                items[slot] = null;
            }
        }
        return items;
    }

    /** Saved on the next tick at the block (a click's result is only in the inventory after the event). */
    @Override
    protected void changed() {
        if (saveQueued) {
            return;
        }
        saveQueued = true;
        Tasks.at(location, () -> {
            saveQueued = false;
            OcBlocks.saveMenu(this);
        });
    }
}
