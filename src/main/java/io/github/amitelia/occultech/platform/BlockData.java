package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Location;

/** The stored data of one placed Occultech block (what Slimefun called its Config), read and written by key. */
public final class BlockData {

    private final Location at;

    BlockData(@Nonnull Location at) {
        this.at = at;
    }

    @Nullable
    public String getString(@Nonnull String key) {
        return OcBlocks.getLocationInfo(at, key);
    }

    public void setValue(@Nonnull String key, @Nullable Object value) {
        OcBlocks.addBlockInfo(at, key, value == null ? null : String.valueOf(value));
    }
}
