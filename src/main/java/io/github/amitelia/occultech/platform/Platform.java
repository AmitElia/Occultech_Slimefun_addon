package io.github.amitelia.occultech.platform;

import java.util.Objects;

import javax.annotation.Nonnull;

/** The Slimefun the server runs, set once at startup. */
public final class Platform {

    private static SlimefunBridge bridge;

    private Platform() {}

    public static void set(@Nonnull SlimefunBridge slimefun) {
        bridge = slimefun;
    }

    @Nonnull
    public static SlimefunBridge slimefun() {
        return Objects.requireNonNull(bridge, "no Slimefun bridge set");
    }

    public static boolean ready() {
        return bridge != null;
    }
}
