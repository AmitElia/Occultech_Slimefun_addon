package io.github.amitelia.occultech.platform;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.entity.HumanEntity;
import org.bukkit.entity.Player;
import org.bukkit.event.inventory.InventoryAction;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;

/**
 * A chest-style menu with per-slot click handlers (the click rules of Slimefun's old ChestMenu): a slot with a
 * handler does what the handler says; a slot holding a fixed item (background, button) can't be clicked; any other
 * slot is free while {@code emptySlotsClickable}. Clicks in the player's own inventory follow the player-inventory
 * handler, else {@code playerInventoryClickable}. {@link GuiListener} routes the events here.
 */
public abstract class Gui implements InventoryHolder {

    private final String title;
    private final Map<Integer, ClickHandler> handlers = new HashMap<>();
    private final Map<Integer, ItemStack> fixed = new HashMap<>();
    private final Set<Integer> presetSlots = new HashSet<>();
    @Nullable private ClickHandler playerHandler;
    private boolean emptySlotsClickable = true;
    private boolean playerInventoryClickable = true;
    private int size = -1;
    @Nullable private Inventory inventory;

    protected Gui(@Nonnull String title) {
        this.title = ChatColor.translateAlternateColorCodes('&', title);
    }

    // ---- building ----

    public Gui addItem(int slot, @Nullable ItemStack item) {
        fixed.put(slot, item);
        presetSlots.add(slot);
        if (inventory != null && slot < inventory.getSize()) {
            inventory.setItem(slot, item);
        }
        return this;
    }

    public Gui addItem(int slot, @Nullable ItemStack item, @Nonnull ClickHandler handler) {
        addItem(slot, item);
        handlers.put(slot, handler);
        return this;
    }

    public Gui addMenuClickHandler(int slot, @Nonnull ClickHandler handler) {
        handlers.put(slot, handler);
        return this;
    }

    public Gui addPlayerInventoryClickHandler(@Nonnull ClickHandler handler) {
        this.playerHandler = handler;
        return this;
    }

    public Gui setEmptySlotsClickable(boolean clickable) {
        this.emptySlotsClickable = clickable;
        return this;
    }

    public Gui setPlayerInventoryClickable(boolean clickable) {
        this.playerInventoryClickable = clickable;
        return this;
    }

    public Gui setSize(int size) {
        this.size = size;
        return this;
    }

    public String getTitle() {
        return title;
    }

    public int getSize() {
        int highest = 0;
        for (int slot : fixed.keySet()) {
            highest = Math.max(highest, slot + 1);
        }
        for (int slot : handlers.keySet()) {
            highest = Math.max(highest, slot + 1);
        }
        int wanted = Math.max(size, highest);
        return Math.min(54, Math.max(9, (wanted + 8) / 9 * 9));
    }

    /** Takes another menu's layout: fixed items, handlers, flags and size (a block menu from its preset). */
    protected void copyLayout(@Nonnull Gui from) {
        handlers.putAll(from.handlers);
        fixed.putAll(from.fixed);
        presetSlots.addAll(from.presetSlots);
        playerHandler = from.playerHandler;
        emptySlotsClickable = from.emptySlotsClickable;
        playerInventoryClickable = from.playerInventoryClickable;
        size = from.size;
    }

    // ---- inventory ----

    @Override
    @Nonnull
    public Inventory getInventory() {
        if (inventory == null) {
            inventory = Bukkit.createInventory(this, getSize(), title);
            fixed.forEach((slot, item) -> {
                if (slot < inventory.getSize()) {
                    inventory.setItem(slot, item);
                }
            });
            filled(inventory);
        }
        return inventory;
    }

    /** Called once when the inventory is made (a block menu puts its saved contents in). */
    protected void filled(@Nonnull Inventory inventory) {}

    public Inventory toInventory() {
        return getInventory();
    }

    public void open(@Nonnull Player... players) {
        for (Player player : players) {
            player.openInventory(getInventory());
        }
    }

    public boolean hasViewer() {
        return inventory != null && !inventory.getViewers().isEmpty();
    }

    public void closeForAll() {
        if (inventory != null) {
            for (HumanEntity viewer : new java.util.ArrayList<>(inventory.getViewers())) {
                viewer.closeInventory();
            }
        }
    }

    /** Slots with a fixed item (background, buttons). */
    public Set<Integer> getPresetSlots() {
        return java.util.Collections.unmodifiableSet(presetSlots);
    }

    protected boolean isPresetSlot(int slot) {
        return presetSlots.contains(slot) && fixed.get(slot) != null;
    }

    // ---- events (from GuiListener) ----

    void click(@Nonnull InventoryClickEvent event) {
        if (!(event.getWhoClicked() instanceof Player player)) {
            event.setCancelled(true);
            return;
        }
        ClickAction action = new ClickAction(event.isRightClick(), event.isShiftClick());
        int raw = event.getRawSlot();
        boolean top = raw >= 0 && raw < event.getView().getTopInventory().getSize();
        boolean allowed;
        if (top) {
            ClickHandler handler = handlers.get(raw);
            if (handler instanceof AdvancedClickHandler advanced) {
                allowed = advanced.onClick(event, player, raw, event.getCursor(), action);
            } else if (handler != null) {
                allowed = handler.onClick(player, raw, event.getCurrentItem(), action);
            } else {
                allowed = !isPresetSlot(raw) && emptySlotsClickable;
            }
        } else if (raw < 0) {
            allowed = true;   // outside the window
        } else if (playerHandler != null) {
            allowed = playerHandler.onClick(player, event.getSlot(), event.getCurrentItem(), action);
        } else {
            allowed = playerInventoryClickable;
        }
        if (allowed && !top && event.getAction() == InventoryAction.MOVE_TO_OTHER_INVENTORY) {
            event.setCancelled(true);   // moved by hand: only into free slots, never into buttons or locked slots
            shiftIntoMenu(event);
            return;
        }
        if (allowed && event.getAction() == InventoryAction.COLLECT_TO_CURSOR) {
            allowed = false;   // double-click would pull items out of fixed slots
        }
        if (!allowed) {
            event.setCancelled(true);
        } else {
            changed();
        }
    }

    void drag(@Nonnull InventoryDragEvent event) {
        int topSize = event.getView().getTopInventory().getSize();
        for (int raw : event.getRawSlots()) {
            if (raw < topSize && (handlers.containsKey(raw) || isPresetSlot(raw) || !emptySlotsClickable)) {
                event.setCancelled(true);
                return;
            }
        }
        changed();
    }

    /** Shift-click from the player's inventory: the stack goes into free slots only (no handler, no fixed item). */
    private void shiftIntoMenu(InventoryClickEvent event) {
        ItemStack moving = event.getCurrentItem();
        if (moving == null || moving.getType().isAir() || !emptySlotsClickable) {
            return;
        }
        Inventory top = event.getView().getTopInventory();
        int left = moving.getAmount();
        for (int pass = 0; pass < 2 && left > 0; pass++) {
            for (int slot = 0; slot < top.getSize() && left > 0; slot++) {
                if (handlers.containsKey(slot) || isPresetSlot(slot)) {
                    continue;
                }
                ItemStack in = top.getItem(slot);
                if (pass == 0 && in != null && in.isSimilar(moving)) {
                    int move = Math.min(left, in.getMaxStackSize() - in.getAmount());
                    in.setAmount(in.getAmount() + move);
                    left -= move;
                } else if (pass == 1 && (in == null || in.getType().isAir())) {
                    ItemStack placed = moving.clone();
                    placed.setAmount(Math.min(left, moving.getMaxStackSize()));
                    top.setItem(slot, placed);
                    left -= placed.getAmount();
                }
            }
        }
        if (left != moving.getAmount()) {
            moving.setAmount(left);
            event.setCurrentItem(left > 0 ? moving : null);
            changed();
        }
    }

    void closed() {
        changed();
    }

    /** The contents may have changed (a block menu saves). */
    protected void changed() {}
}
