package io.github.amitelia.occultech.items;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import io.github.amitelia.occultech.core.Keys;
import io.github.amitelia.occultech.platform.OcBlocks;

/**
 * Floating item above a block (offering bowls, altars). Blocks carry no floating text: the user removed every label
 * (the {@code text} argument of {@link #show} is ignored; a block's status lives in its menu or its click message).
 * <p>
 * The displays are not saved with the world: they are recreated by the block's ticker, and a sweep removes any whose
 * block is gone. So a restart or chunk unload never leaves stray holograms behind.
 */
public final class Holograms {

    private static final float ITEM_SCALE = 0.55F;
    private static final float SPIN_STEP = 0.4F;
    private static final int SPIN_TICKS = 12;

    private record Hologram(ItemDisplay item) {

        boolean isValid() {
            return item.isValid();
        }

        void remove() {
            item.remove();
        }
    }

    /** Shown by block tickers on their own regions (Folia): a concurrent map, each entry touched only on its region. */
    private final Map<Location, Hologram> holograms = new java.util.concurrent.ConcurrentHashMap<>();
    private volatile float angle;

    public Holograms(Plugin plugin) {
        io.github.amitelia.occultech.core.Tasks.globalTimer(this::sweep, 100L, 100L);
        io.github.amitelia.occultech.core.Tasks.globalTimer(() -> angle += SPIN_STEP, SPIN_TICKS, SPIN_TICKS);
        org.bukkit.Bukkit.getPluginManager().registerEvents(new org.bukkit.event.Listener() {
            @org.bukkit.event.EventHandler
            public void onUnload(org.bukkit.event.world.ChunkUnloadEvent event) {
                // holograms aren't saved: an unloading chunk's go with it
                holograms.entrySet().removeIf(entry -> {
                    Location at = entry.getKey();
                    boolean inChunk = at.getWorld() == event.getWorld() && at.getBlockX() >> 4 == event.getChunk().getX()
                        && at.getBlockZ() >> 4 == event.getChunk().getZ();
                    if (inChunk) {
                        entry.getValue().remove();
                    }
                    return inChunk;
                });
            }
        }, plugin);
    }

    /**
     * Shows (or updates) the hologram above a block.
     *
     * @param item shown spinning above the block, or null for none
     * @param text ignored: blocks show no floating text any more
     */
    public void show(Block block, @Nullable ItemStack item, @Nullable String text) {
        Location key = block.getLocation();
        Hologram hologram = holograms.get(key);
        if (hologram == null || !hologram.isValid()) {
            if (hologram != null) {
                hologram.remove();
            }
            hologram = create(block);
            holograms.put(key, hologram);
        }

        ItemStack shown = item == null || item.getType().isAir() ? new ItemStack(Material.AIR) : single(item);
        if (!shown.equals(hologram.item().getItemStack())) {
            hologram.item().setItemStack(shown);
        }
        hologram.item().setInterpolationDelay(0);
        hologram.item().setInterpolationDuration(SPIN_TICKS);
        hologram.item().setTransformation(new Transformation(new Vector3f(), new AxisAngle4f(angle, 0, 1, 0),
            new Vector3f(ITEM_SCALE, ITEM_SCALE, ITEM_SCALE), new AxisAngle4f()));
    }

    public void clear(Block block) {
        Hologram hologram = holograms.remove(block.getLocation());
        if (hologram != null) {
            hologram.remove();
        }
    }

    public void clearAll() {
        for (Hologram hologram : holograms.values()) {
            try {
                hologram.remove();
            } catch (RuntimeException e) {
                // Folia, shutting down: another region's display; it isn't saved, so it goes anyway
            }
        }
        holograms.clear();
    }

    /** A readable name for an item: its display name, or the material name. */
    public static String nameOf(ItemStack item) {
        ItemMeta meta = item.getItemMeta();
        if (meta != null && meta.hasDisplayName()) {
            return meta.getDisplayName();
        }
        String name = item.getType().name().toLowerCase().replace('_', ' ');
        return Character.toUpperCase(name.charAt(0)) + name.substring(1);
    }

    private Hologram create(Block block) {
        // float just above what is there: a full block (an altar) or a low bowl (a carpet under its skin)
        // (as a custom block the Offering Bowl is raised on a short foot - Session N)
        boolean bowl = io.github.amitelia.occultech.content.ItemKeys.slimefunId("OFFERING_BOWL").equals(OcBlocks.checkID(block));
        double top = org.bukkit.Tag.WOOL_CARPETS.isTagged(block.getType()) ? 0.35 : bowl ? 0.5 : 1.0;
        Location base = block.getLocation().add(0.5, top - 1.0, 0.5);
        ItemDisplay item = block.getWorld().spawn(base.clone().add(0, 1.35, 0), ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.setBillboard(Display.Billboard.FIXED);
            d.getPersistentDataContainer().set(Keys.HOLOGRAM, PersistentDataType.BYTE, (byte) 1);
        });
        return new Hologram(item);
    }

    /** Drops holograms whose block is gone; each checked on its own region. */
    private void sweep() {
        for (Map.Entry<Location, Hologram> entry : holograms.entrySet()) {
            Location at = entry.getKey();
            Hologram hologram = entry.getValue();
            io.github.amitelia.occultech.core.Tasks.at(at, () -> {
                if (OcBlocks.checkID(at) == null || !hologram.isValid()) {
                    hologram.remove();
                    holograms.remove(at, hologram);
                }
            });
        }
    }

    private static ItemStack single(ItemStack item) {
        ItemStack copy = item.clone();
        copy.setAmount(1);
        return copy;
    }
}
