package io.github.amitelia.occultech.platform;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Predicate;

import javax.annotation.Nonnull;

import org.bukkit.block.Block;

/**
 * Blocks that Slimefun's explosive tools must not break: every placed Occultech block, and whatever a guard adds (a
 * summoning circle in use). The Slimefun bridge checks these on its explosive-tool event.
 */
public final class BlockGuards {

    private static final List<Predicate<Block>> GUARDS = new CopyOnWriteArrayList<>();

    private BlockGuards() {}

    public static void add(@Nonnull Predicate<Block> guard) {
        GUARDS.add(guard);
    }

    public static boolean guarded(@Nonnull Block block) {
        if (OcBlocks.checkID(block) != null) {
            return true;
        }
        for (Predicate<Block> guard : GUARDS) {
            if (guard.test(block)) {
                return true;
            }
        }
        return false;
    }
}
