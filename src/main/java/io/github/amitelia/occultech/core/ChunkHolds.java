package io.github.amitelia.occultech.core;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nonnull;

import org.bukkit.Chunk;
import org.bukkit.World;
import org.bukkit.plugin.Plugin;

/**
 * Keeps chunks loaded for Occultech, counted. Paper keeps one plugin chunk ticket per plugin per chunk, so two holders
 * in Occultech (a boss arena and the self-test's test area, say) would release each other's ticket; every hold goes
 * through here instead, and the ticket goes only when the last holder lets go. Tickets are by coordinates: nothing
 * loads synchronously here (Folia forbids loading a chunk another region owns); the server loads what they ask for.
 */
public final class ChunkHolds {

    private static final Map<String, Integer> HELD = new ConcurrentHashMap<>();
    private static Plugin plugin;

    private ChunkHolds() {}

    public static void init(@Nonnull Plugin owner) {
        plugin = owner;
    }

    public static void hold(@Nonnull World world, int x, int z) {
        if (HELD.merge(key(world, x, z), 1, Integer::sum) == 1) {
            world.addPluginChunkTicket(x, z, plugin);
        }
    }

    public static void release(@Nonnull World world, int x, int z) {
        if (HELD.computeIfPresent(key(world, x, z), (k, n) -> n <= 1 ? null : n - 1) == null) {
            world.removePluginChunkTicket(x, z, plugin);
        }
    }

    public static void hold(@Nonnull Chunk chunk) {
        hold(chunk.getWorld(), chunk.getX(), chunk.getZ());
    }

    public static void release(@Nonnull Chunk chunk) {
        release(chunk.getWorld(), chunk.getX(), chunk.getZ());
    }

    private static String key(World world, int x, int z) {
        return world.getUID() + ":" + x + ":" + z;
    }
}
