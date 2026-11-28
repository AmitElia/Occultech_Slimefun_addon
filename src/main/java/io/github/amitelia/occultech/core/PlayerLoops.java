package io.github.amitelia.occultech.core;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.logging.Level;

import javax.annotation.Nonnull;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.Plugin;

/**
 * Work done for every online player every few ticks (gear effects, held weapons, talismans). On Folia a player can
 * only be touched from the thread of the region they're in, so each player gets their own task for each loop, on
 * their entity scheduler: it follows them across regions and ends by itself when they leave.
 *
 * <p>Each task counts its own ticks ({@code ticks}, advancing by the period), so per-player timing such as
 * "every 20 ticks" never skips or doubles a step.
 */
public final class PlayerLoops implements Listener {

    /** One loop body: the player and their own tick count (a multiple of the period, from the first run). */
    @FunctionalInterface
    public interface Body {

        void run(@Nonnull Player player, long ticks);
    }

    private record Loop(String name, long period, Body body) {}

    private static final List<Loop> LOOPS = new CopyOnWriteArrayList<>();
    private static Plugin plugin;

    private PlayerLoops() {}

    /** Runs {@code body} for every online player (and everyone who joins later) every {@code period} ticks. */
    public static void every(@Nonnull Plugin owner, @Nonnull String name, long period, @Nonnull Body body) {
        if (plugin == null) {
            plugin = owner;
            Bukkit.getPluginManager().registerEvents(new PlayerLoops(), owner);
        }
        Loop loop = new Loop(name, Math.max(1, period), body);
        LOOPS.add(loop);
        for (Player player : Bukkit.getOnlinePlayers()) {
            start(player, loop);
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        for (Loop loop : LOOPS) {
            start(event.getPlayer(), loop);
        }
    }

    private static void start(Player player, Loop loop) {
        long[] ticks = { 0 };
        Tasks.onTimer(player, handle -> {
            if (!player.isOnline()) {
                handle.cancel();
                return;
            }
            ticks[0] += loop.period();
            try {
                loop.body().run(player, ticks[0]);
            } catch (RuntimeException e) {
                plugin.getLogger().log(Level.WARNING, loop.name() + " failed for " + player.getName(), e);
            }
        }, loop.period(), loop.period());
    }
}
