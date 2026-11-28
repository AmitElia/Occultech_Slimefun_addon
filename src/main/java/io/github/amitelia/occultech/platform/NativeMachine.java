package io.github.amitelia.occultech.platform;

import java.util.List;
import java.util.Map;

import javax.annotation.Nonnull;

/**
 * An Occultech item that Slimefun itself runs as an electric machine: Slimefun's menu layout, energy network, cargo
 * and recipe processing, with our recipes. The bridge registers it with Slimefun; Occultech doesn't tick it.
 */
public interface NativeMachine {

    /** Slimefun's menu layout (6 inputs, 2 outputs). */
    int INPUT_SLOTS = 6;
    int OUTPUT_SLOTS = 2;

    /** Energy the machine holds (J). */
    int capacity();

    /** Energy used per Slimefun machine tick while working. */
    int energyPerTick();

    /** Recipe speed multiplier (1 = the recipe's own time). */
    int speed();

    /** Its recipes: ingredients and results by id (vanilla material names or Slimefun ids). */
    @Nonnull
    List<Recipe> nativeRecipes();

    record Recipe(int seconds, @Nonnull Map<String, Integer> inputs, @Nonnull Map<String, Integer> outputs) {}
}
