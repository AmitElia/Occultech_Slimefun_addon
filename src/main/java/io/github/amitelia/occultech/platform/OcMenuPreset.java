package io.github.amitelia.occultech.platform;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

/**
 * The layout of an Occultech block's menu (one per item id): fixed slots, buttons and their handlers, built once in
 * {@link #init()}. Every placed block of the item gets its own {@link OcMenu} from it. Shaped like Slimefun's old
 * {@code BlockMenuPreset}.
 */
public abstract class OcMenuPreset extends Gui {

    private static final Map<String, OcMenuPreset> PRESETS = new ConcurrentHashMap<>();

    private final String id;

    protected OcMenuPreset(@Nonnull String id, @Nonnull String title) {
        super(title);
        this.id = id;
        init();
        PRESETS.put(id, this);
    }

    @Nullable
    public static OcMenuPreset getPreset(@Nullable String id) {
        return id == null ? null : PRESETS.get(id);
    }

    @Nonnull
    public String getID() {
        return id;
    }

    /** Lays out the fixed slots. */
    public abstract void init();

    /** May this player open the block's menu (protection)? */
    public boolean canOpen(@Nonnull Block block, @Nonnull Player player) {
        return true;
    }

    /** A block's menu was made: per-block handlers go here. */
    public void newInstance(@Nonnull OcMenu menu, @Nonnull Block block) {}

    /** Cargo slots (unused on SlimeFunCore; kept so presets state their intent). */
    public int[] getSlotsAccessedByItemTransport(ItemTransportFlow flow) {
        return new int[0];
    }

    protected void drawBackground(@Nonnull int[] slots) {
        drawBackground(background(), slots);
    }

    protected void drawBackground(@Nonnull ItemStack item, @Nonnull int[] slots) {
        for (int slot : slots) {
            addItem(slot, item, (p, s, i, a) -> false);
        }
    }

    private static ItemStack background() {
        ItemStack pane = new ItemStack(Material.GRAY_STAINED_GLASS_PANE);
        ItemMeta meta = pane.getItemMeta();
        meta.setDisplayName(" ");
        meta.setHideTooltip(true);
        pane.setItemMeta(meta);
        return pane;
    }
}
