package io.github.amitelia.occultech.core;

import java.util.Objects;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.entity.Entity;
import org.bukkit.event.player.PlayerTeleportEvent.TeleportCause;
import org.bukkit.plugin.Plugin;

import io.papermc.paper.threadedregions.scheduler.ScheduledTask;

/**
 * The only way Occultech schedules work or teleports entities (a unit test bans the Bukkit scheduler and
 * {@code Entity.teleport} everywhere else).
 *
 * <p>Folia has no main thread: work runs on the thread of the region that owns a location ({@link #at}), on the thread
 * that owns an entity wherever it moves ({@link #on}), on the global region for world-free bookkeeping
 * ({@link #global}) or off-thread for IO ({@link #async}). Paper implements the same schedulers on its main thread, so
 * there is one code path for both. Delays and periods are in ticks; Folia's schedulers need at least 1, so smaller
 * values are raised to 1 (Bukkit's {@code runTask} also ran on the next tick).
 */
public final class Tasks {

    private static final boolean FOLIA = classExists("io.papermc.paper.threadedregions.RegionizedServer");
    private static Plugin plugin;

    private Tasks() {}

    public static void init(@Nonnull Plugin owner) {
        plugin = owner;
    }

    /** True on Folia and its forks (Canvas): regions tick on their own threads. */
    public static boolean folia() {
        return FOLIA;
    }

    /** A scheduled task that can be cancelled; also handed to repeating tasks so they can stop themselves. */
    public interface Handle {

        void cancel();

        boolean cancelled();
    }

    /** A handle for a task that never started (its entity was already gone). */
    public static final Handle NONE = new Handle() {
        @Override
        public void cancel() {}

        @Override
        public boolean cancelled() {
            return true;
        }
    };

    // ---- at a location: the region that owns it ----

    public static Handle at(@Nonnull Location at, @Nonnull Runnable work) {
        return wrap(Bukkit.getRegionScheduler().run(plugin(), at, t -> work.run()));
    }

    public static Handle at(@Nonnull Location at, @Nonnull Runnable work, long delay) {
        return wrap(Bukkit.getRegionScheduler().runDelayed(plugin(), at, t -> work.run(), ticks(delay)));
    }

    public static Handle atTimer(@Nonnull Location at, @Nonnull Runnable work, long delay, long period) {
        return atTimer(at, h -> work.run(), delay, period);
    }

    public static Handle atTimer(@Nonnull Location at, @Nonnull Consumer<Handle> work, long delay, long period) {
        Wrapped handle = new Wrapped();
        handle.task = Bukkit.getRegionScheduler().runAtFixedRate(plugin(), at, t -> work.accept(handle),
            ticks(delay), ticks(period));
        return handle;
    }

    // ---- on an entity: whichever region it is in; dropped if the entity is removed first ----

    public static Handle on(@Nonnull Entity entity, @Nonnull Runnable work) {
        return wrap(entity.getScheduler().run(plugin(), t -> work.run(), null));
    }

    public static Handle on(@Nonnull Entity entity, @Nonnull Runnable work, long delay) {
        return wrap(entity.getScheduler().runDelayed(plugin(), t -> work.run(), null, ticks(delay)));
    }

    public static Handle onTimer(@Nonnull Entity entity, @Nonnull Runnable work, long delay, long period) {
        return onTimer(entity, h -> work.run(), delay, period);
    }

    public static Handle onTimer(@Nonnull Entity entity, @Nonnull Consumer<Handle> work, long delay, long period) {
        Wrapped handle = new Wrapped();
        handle.task = entity.getScheduler().runAtFixedRate(plugin(), t -> work.accept(handle), null,
            ticks(delay), ticks(period));
        return handle.task == null ? NONE : handle;
    }

    // ---- global region: no block or entity access on Folia ----

    public static Handle global(@Nonnull Runnable work) {
        return wrap(Bukkit.getGlobalRegionScheduler().run(plugin(), t -> work.run()));
    }

    public static Handle global(@Nonnull Runnable work, long delay) {
        return wrap(Bukkit.getGlobalRegionScheduler().runDelayed(plugin(), t -> work.run(), ticks(delay)));
    }

    public static Handle globalTimer(@Nonnull Runnable work, long delay, long period) {
        return globalTimer(h -> work.run(), delay, period);
    }

    public static Handle globalTimer(@Nonnull Consumer<Handle> work, long delay, long period) {
        Wrapped handle = new Wrapped();
        handle.task = Bukkit.getGlobalRegionScheduler().runAtFixedRate(plugin(), t -> work.accept(handle),
            ticks(delay), ticks(period));
        return handle;
    }

    // ---- off-thread (file IO, network) ----

    /** Off-thread now; with no plugin set up (unit tests, no server) it simply runs here. */
    public static Handle async(@Nonnull Runnable work) {
        if (plugin == null) {
            work.run();
            return NONE;
        }
        return wrap(Bukkit.getAsyncScheduler().runNow(plugin(), t -> work.run()));
    }

    public static Handle async(@Nonnull Runnable work, long delayTicks) {
        return wrap(Bukkit.getAsyncScheduler().runDelayed(plugin(), t -> work.run(), ticks(delayTicks) * 50L,
            TimeUnit.MILLISECONDS));
    }

    // ---- ownership ----

    /** True if this thread may touch the block at {@code at} (Folia: its region's thread; Paper: the main thread). */
    public static boolean owns(@Nonnull Location at) {
        return Bukkit.isOwnedByCurrentRegion(at);
    }

    /** True if this thread may touch {@code entity}. */
    public static boolean owns(@Nonnull Entity entity) {
        return Bukkit.isOwnedByCurrentRegion(entity);
    }

    // ---- teleports ----

    /**
     * Moves an entity. Folia forbids {@code Entity.teleport}; there this is {@code teleportAsync} and completes later.
     * On Paper it teleports right away (same tick, like before the port).
     */
    public static CompletableFuture<Boolean> teleport(@Nonnull Entity entity, @Nonnull Location to) {
        return teleport(entity, to, TeleportCause.PLUGIN);
    }

    public static CompletableFuture<Boolean> teleport(@Nonnull Entity entity, @Nonnull Location to,
                                                      @Nonnull TeleportCause cause) {
        if (FOLIA) {
            return entity.teleportAsync(to, cause);
        }
        return CompletableFuture.completedFuture(entity.teleport(to, cause));
    }

    /** With Paper teleport flags (e.g. keep passengers). */
    public static CompletableFuture<Boolean> teleport(@Nonnull Entity entity, @Nonnull Location to,
                                                      @Nonnull io.papermc.paper.entity.TeleportFlag... flags) {
        if (FOLIA) {
            return entity.teleportAsync(to, TeleportCause.PLUGIN, flags);
        }
        return CompletableFuture.completedFuture(entity.teleport(to, flags));
    }

    // ---- a BukkitRunnable-style base for repeating tasks that keep their own fields ----

    /** Subclass and override {@link #run()}; call {@link #cancel()} from inside to stop. */
    public abstract static class Task implements Runnable {

        private Handle handle = NONE;
        private boolean cancelled;

        public final Task timerAt(@Nonnull Location at, long delay, long period) {
            handle = atTimer(at, h -> step(), delay, period);
            return this;
        }

        public final Task timerOn(@Nonnull Entity entity, long delay, long period) {
            handle = onTimer(entity, h -> step(), delay, period);
            return this;
        }

        public final Task timerGlobal(long delay, long period) {
            handle = globalTimer(h -> step(), delay, period);
            return this;
        }

        private void step() {
            if (!cancelled) {
                run();
            }
        }

        public final void cancel() {
            cancelled = true;
            handle.cancel();
        }

        public final boolean isCancelled() {
            return cancelled;
        }
    }

    // ---- internals ----

    private static Plugin plugin() {
        return Objects.requireNonNull(plugin, "Tasks.init was not called");
    }

    private static long ticks(long t) {
        return Math.max(1L, t);
    }

    private static Handle wrap(@Nullable ScheduledTask task) {
        if (task == null) {
            return NONE;
        }
        Wrapped handle = new Wrapped();
        handle.task = task;
        return handle;
    }

    private static final class Wrapped implements Handle {

        private volatile ScheduledTask task;
        private volatile boolean cancelled;

        @Override
        public void cancel() {
            cancelled = true;
            ScheduledTask t = task;
            if (t != null) {
                t.cancel();
            }
        }

        @Override
        public boolean cancelled() {
            ScheduledTask t = task;
            return cancelled || t == null || t.isCancelled();
        }
    }

    private static boolean classExists(String name) {
        try {
            Class.forName(name);
            return true;
        } catch (ClassNotFoundException e) {
            return false;
        }
    }
}
