package io.github.amitelia.occultech.core;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;

import javax.annotation.Nonnull;

import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.Entity;
import org.bukkit.util.BoundingBox;

/**
 * Where the current thread may touch the world (Folia). A region owns a set of loaded chunks; reading a block or an
 * entity anywhere else throws on Folia (and on Paper, reading a block in an unloaded chunk loads it). Work that reaches
 * a few blocks around a point - a shrine's work area, a spirit's patrol - asks here first and skips what it doesn't own.
 * On Paper every loaded chunk is owned by the main thread.
 */
public final class Regions {

    private Regions() {}

    /** True if the chunk at {@code at} is loaded and owned by the current thread. */
    public static boolean ownsLoaded(@Nonnull Location at) {
        World world = at.getWorld();
        return world != null && ownsChunk(world, at.getBlockX() >> 4, at.getBlockZ() >> 4);
    }

    /** True if the block's chunk is loaded and owned by the current thread. */
    public static boolean ownsLoaded(@Nonnull Block block) {
        return ownsChunk(block.getWorld(), block.getX() >> 4, block.getZ() >> 4);
    }

    /** True if the chunk is loaded and owned by the current thread. */
    public static boolean ownsChunk(@Nonnull World world, int chunkX, int chunkZ) {
        // loaded first: Folia may report a not-loaded position inside the current region's sections as owned
        return world.isChunkLoaded(chunkX, chunkZ) && Tasks.owns(new Location(world, (chunkX << 4) + 8, 64, (chunkZ << 4) + 8));
    }

    /** True if every chunk within {@code radius} blocks (a square) of {@code center} is loaded and owned here. */
    public static boolean ownsArea(@Nonnull Location center, double radius) {
        World world = center.getWorld();
        if (world == null) {
            return false;
        }
        int minX = (int) Math.floor(center.getX() - radius) >> 4;
        int maxX = (int) Math.floor(center.getX() + radius) >> 4;
        int minZ = (int) Math.floor(center.getZ() - radius) >> 4;
        int maxZ = (int) Math.floor(center.getZ() + radius) >> 4;
        for (int cx = minX; cx <= maxX; cx++) {
            for (int cz = minZ; cz <= maxZ; cz++) {
                if (!ownsChunk(world, cx, cz)) {
                    return false;
                }
            }
        }
        return true;
    }

    /**
     * The entities in a box around {@code center} ({@code rx/ry/rz} each way), from the chunks this thread owns only: on
     * Folia a box that reaches into another region's (or an unloaded) chunk would throw; those chunks are left out.
     */
    @Nonnull
    public static List<Entity> nearbyEntities(@Nonnull Location center, double rx, double ry, double rz, @Nonnull Predicate<Entity> filter) {
        World world = center.getWorld();
        List<Entity> out = new ArrayList<>();
        if (world == null) {
            return out;
        }
        BoundingBox box = BoundingBox.of(center, rx, ry, rz);
        if (ownsArea(center, Math.max(rx, rz))) {
            out.addAll(world.getNearbyEntities(box, filter::test));
            return out;
        }
        int minX = (int) Math.floor(box.getMinX()) >> 4;
        int maxX = (int) Math.floor(box.getMaxX()) >> 4;
        int minZ = (int) Math.floor(box.getMinZ()) >> 4;
        int maxZ = (int) Math.floor(box.getMaxZ()) >> 4;
        for (int cx = minX; cx <= maxX; cx++) {
            for (int cz = minZ; cz <= maxZ; cz++) {
                if (!ownsChunk(world, cx, cz)) {
                    continue;
                }
                BoundingBox chunkBox = new BoundingBox(cx << 4, box.getMinY(), cz << 4, (cx << 4) + 15.999, box.getMaxY(), (cz << 4) + 15.999);
                BoundingBox part = box.clone().intersection(chunkBox);
                for (Entity entity : world.getNearbyEntities(part, filter::test)) {
                    // an entity straddling two chunks is reported once, by the chunk its position is in
                    if ((entity.getLocation().getBlockX() >> 4) == cx && (entity.getLocation().getBlockZ() >> 4) == cz) {
                        out.add(entity);
                    }
                }
            }
        }
        return out;
    }
}
