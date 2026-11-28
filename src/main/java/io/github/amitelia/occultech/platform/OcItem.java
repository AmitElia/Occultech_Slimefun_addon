package io.github.amitelia.occultech.platform;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.Plugin;

import io.github.amitelia.occultech.platform.handlers.ItemHandler;

/**
 * One Occultech item: its stack, guide group and recipe, and its behaviour ({@link ItemHandler}s). Occultech's own
 * registry; Slimefun only learns the item's id, look and recipe ({@link SlimefunBridge#register}). Shaped like the
 * old {@code SlimefunItem} so item classes read the same.
 */
public class OcItem {

    private static final Map<String, OcItem> BY_ID = Collections.synchronizedMap(new LinkedHashMap<>());

    private final OcGroup group;
    private final ItemStack item;
    private final String id;
    private final OcRecipeType recipeType;
    private final ItemStack[] recipe;
    private final ItemStack output;
    private final List<ItemHandler> handlers = new ArrayList<>();
    @Nullable private String research;

    public OcItem(@Nonnull OcGroup group, @Nonnull ItemStack item, @Nonnull OcRecipeType recipeType, @Nonnull ItemStack[] recipe,
                  @Nullable ItemStack output) {
        String carried = ItemIds.of(item);
        if (carried == null) {
            throw new IllegalArgumentException("item stack has no Slimefun id");
        }
        this.group = group;
        this.item = item;
        this.id = carried;
        this.recipeType = recipeType;
        this.recipe = recipe;
        this.output = output;
    }

    // ---- registry ----

    @Nullable
    public static OcItem getById(@Nullable String id) {
        return id == null ? null : BY_ID.get(id);
    }

    /** The Occultech item a stack is, or null (vanilla, or another addon's item). */
    @Nullable
    public static OcItem getByItem(@Nullable ItemStack stack) {
        return getById(ItemIds.of(stack));
    }

    @Nonnull
    public static Collection<OcItem> all() {
        synchronized (BY_ID) {
            return List.copyOf(BY_ID.values());
        }
    }

    public void register(@Nonnull Plugin plugin) {
        BY_ID.put(id, this);
    }

    // ---- item ----

    @Nonnull
    public String getId() {
        return id;
    }

    /** The item's template stack (the registered look); clone before handing it out. */
    @Nonnull
    public ItemStack getItem() {
        return item;
    }

    @Nonnull
    public String getItemName() {
        return item.getItemMeta() != null && item.getItemMeta().hasDisplayName() ? item.getItemMeta().getDisplayName() : id;
    }

    @Nonnull
    public OcGroup getItemGroup() {
        return group;
    }

    @Nonnull
    public OcRecipeType getRecipeType() {
        return recipeType;
    }

    @Nonnull
    public ItemStack[] getRecipe() {
        return recipe;
    }

    @Nonnull
    public ItemStack getRecipeOutput() {
        return output == null ? item.clone() : output;
    }

    /** Places as a block (Slimefun refuses to place a non-placeable item). */
    public boolean isPlaceable() {
        return !(this instanceof NotPlaceable) && item.getType().isBlock();
    }

    @Nullable
    public String getResearch() {
        return research;
    }

    public void setResearch(@Nullable String key) {
        this.research = key;
    }

    /** Research unlocked (Slimefun's message if not and {@code message}). */
    public boolean canUse(@Nonnull Player player, boolean message) {
        return !Platform.ready() || Platform.slimefun().canUse(player, this, message);
    }

    // ---- behaviour ----

    public void addItemHandler(@Nonnull ItemHandler... added) {
        Collections.addAll(handlers, added);
    }

    @Nonnull
    public <T extends ItemHandler> Optional<T> handler(@Nonnull Class<T> type) {
        for (ItemHandler handler : handlers) {
            if (type.isInstance(handler)) {
                return Optional.of(type.cast(handler));
            }
        }
        return Optional.empty();
    }
}
