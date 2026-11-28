package io.github.amitelia.occultech.items;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nonnull;

import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.platform.ItemIds;
import io.github.amitelia.occultech.platform.NativeMachine;
import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;

/**
 * Occultech's electric machines (Occult Forge, Soul Condenser, Hollow Assembler). Slimefun runs them as its own
 * electric machines - energy network, menu (6 inputs, 2 outputs), cargo and recipe processing - with Occultech's
 * recipes from recipes.yml (the registrar adds them here).
 */
public class OccultMachine extends OcItem implements NativeMachine {

    /** One machine recipe: {@code seconds} to turn {@code inputs} into {@code outputs}. */
    public record MachineRecipe(int seconds, ItemStack[] inputs, ItemStack[] outputs) {

        public ItemStack[] getInput() {
            return inputs;
        }

        public ItemStack[] getOutput() {
            return outputs;
        }
    }

    private final int capacity;
    private final int energyPerTick;
    private final int speed;
    private final List<MachineRecipe> recipes = new ArrayList<>();

    public OccultMachine(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output,
        int capacity, int energyPerTick, int speed) {
        super(group, item, type, recipe, output);
        this.capacity = capacity;
        this.energyPerTick = energyPerTick;
        this.speed = Math.max(1, speed);
    }

    /** Adds a recipe; false (and not added) if it needs more input slots than the machine has. */
    public boolean registerRecipe(int seconds, ItemStack[] in, ItemStack[] out) {
        if (in.length > INPUT_SLOTS || out.length > OUTPUT_SLOTS) {
            return false;
        }
        recipes.add(new MachineRecipe(seconds, in, out));
        return true;
    }

    @Nonnull
    public List<MachineRecipe> getMachineRecipes() {
        return Collections.unmodifiableList(recipes);
    }

    @Override
    public int capacity() {
        return capacity;
    }

    @Override
    public int energyPerTick() {
        return energyPerTick;
    }

    @Override
    public int speed() {
        return speed;
    }

    @Override
    @Nonnull
    public List<Recipe> nativeRecipes() {
        List<Recipe> out = new ArrayList<>();
        for (MachineRecipe recipe : recipes) {
            out.add(new Recipe(recipe.seconds(), ids(recipe.inputs()), ids(recipe.outputs())));
        }
        return out;
    }

    private static Map<String, Integer> ids(ItemStack[] stacks) {
        Map<String, Integer> ids = new LinkedHashMap<>();
        for (ItemStack stack : stacks) {
            String id = ItemIds.of(stack);
            ids.merge(id != null ? id : stack.getType().name(), stack.getAmount(), Integer::sum);
        }
        return ids;
    }
}
