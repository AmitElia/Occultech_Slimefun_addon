package io.github.amitelia.occultech.platform.sfcore;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Deque;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.logging.Logger;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.Location;
import org.bukkit.OfflinePlayer;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;

import dev.mrtroxy.slimefuncore.api.SlimeFunCoreAPI;
import dev.mrtroxy.slimefuncore.api.SlimefunCoreAddon;
import dev.mrtroxy.slimefuncore.api.addon.AddonItemRegistration;
import dev.mrtroxy.slimefuncore.api.addon.AddonRegistrationContext;
import dev.mrtroxy.slimefuncore.api.events.SlimefunItemRegistryFinalizedEvent;
import dev.mrtroxy.slimefuncore.integrations.protection.Interaction;
import dev.mrtroxy.slimefuncore.items.ItemGroupDefinition;
import dev.mrtroxy.slimefuncore.items.ItemTemplateCustomizer;
import dev.mrtroxy.slimefuncore.items.SlimefunItemDefinition;
import dev.mrtroxy.slimefuncore.items.SlimefunItemStackService;
import dev.mrtroxy.slimefuncore.recipes.RecipeDefinition;
import dev.mrtroxy.slimefuncore.recipes.RecipeTypeDefinition;
import dev.mrtroxy.slimefuncore.research.ResearchDefinition;
import dev.mrtroxy.slimefuncore.energy.ElectricMachineSpec;
import dev.mrtroxy.slimefuncore.machines.MachineOutput;
import dev.mrtroxy.slimefuncore.machines.MachineRecipeTemplate;
import io.github.amitelia.occultech.platform.ItemIds;
import io.github.amitelia.occultech.platform.NativeMachine;
import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.SlimefunBridge;

/**
 * Occultech on SlimeFunCore (the ANO server's Folia rewrite of Slimefun). Registers our groups, items, recipes,
 * recipe types and researches through its addon API ({@link SlimefunCoreAddon}); everything about placed blocks
 * stays Occultech's ({@code platform.BlockRuntime}).
 *
 * <p>SlimeFunCore builds item stacks itself (the guide, its crafting multiblocks, its machines) from the plain
 * definition, which has no room for our looks (item models, worn-armor assets, attributes). Every stack a player
 * holds gets its look from {@code platform.ItemLooks} (Bukkit events only). For the guide's icons we also add our
 * looks to SlimeFunCore's item-template map (built-in modules have an API for it, addons don't), by reflection once
 * registration is final; if that ever stops working, only guide icons go plain.
 */
public final class SfcBridge implements SlimefunBridge, SlimefunCoreAddon, Listener {

    /** Every Occultech item's family (SlimeFunCore requires one). */
    private static final String FAMILY = "occultech";
    /** SlimeFunCore's electric machine menu with 6 inputs and 2 outputs. */
    private static final String MACHINE_MENU = "menu.electric_smeltery";

    private final JavaPlugin plugin;
    private final Logger log;
    private Collection<OcItem> items = List.of();
    private List<ResearchDef> researches = List.of();
    private final Map<String, String> researchOf = new HashMap<>();
    @Nullable private SlimefunItemStackService stacks;
    private int recipeTypes;
    private int machines;
    private final SfcStorage storage;

    public SfcBridge(@Nonnull JavaPlugin plugin) {
        this.plugin = plugin;
        this.log = plugin.getLogger();
        this.storage = new SfcStorage(log);
    }

    private static SlimeFunCoreAPI api() {
        return SlimeFunCoreAPI.getInstance();
    }

    // ---- SlimefunCoreAddon ----

    @Override
    public JavaPlugin getJavaPlugin() {
        return plugin;
    }

    @Override
    public String getBugTrackerURL() {
        return "https://github.com/AmitElia/Occultech/issues";
    }

    // ---- registration ----

    @Override
    public void register(@Nonnull Collection<OcItem> all, @Nonnull List<ResearchDef> researchDefs) {
        this.items = List.copyOf(all);
        this.researches = List.copyOf(researchDefs);
        for (ResearchDef research : researches) {
            for (String id : research.items()) {
                researchOf.put(id, research.key());
            }
        }
        Bukkit.getPluginManager().registerEvents(this, plugin);
        // recipe types go straight into the registry, outside the addon's registration transaction
        Map<String, OcRecipeType> types = new LinkedHashMap<>();
        for (OcItem item : items) {
            if (!item.getRecipeType().builtIn()) {
                types.putIfAbsent(item.getRecipeType().key(), item.getRecipeType());
            }
        }
        for (OcRecipeType type : types.values()) {
            try {
                api().registry().registerRecipeType(new RecipeTypeDefinition(type.key(), type.name(), type.icon(), null, null, false,
                    type.lore(), true));
            } catch (RuntimeException e) {
                log.warning("SlimeFunCore refused recipe type " + type.key() + ": " + e.getMessage());
            }
        }
        recipeTypes = types.size();
        // Occultech's electric machines are Slimefun's own: machine spec (with its energy component) and recipe group
        for (OcItem item : items) {
            if (item instanceof NativeMachine machine) {
                registerMachine(item.getId(), machine);
            }
        }
        api().addonRegistration().registerAddon(this);
        // our menu blocks (shrine and Nexus stores, Arcane Altar, producers) as storage cargo and Networks can reach
        storage.expose(items);
    }

    /** SlimeFunCore calls this while registration is open. */
    @Override
    public void onRegister(AddonRegistrationContext context) {
        Map<String, OcGroup> groups = new LinkedHashMap<>();
        for (OcItem item : items) {
            groups.putIfAbsent(item.getItemGroup().key(), item.getItemGroup());
        }
        context.registerItemFamily(new dev.mrtroxy.slimefuncore.items.ItemFamilyDefinition(FAMILY, "Occultech"));
        groups.values().forEach(group -> context.registerItemGroup(
            new ItemGroupDefinition(group.key(), group.name(), group.icon(), group.slot())));

        int registered = 0;
        for (OcItem item : items) {
            try {
                context.registerItem(definition(item));
                registered++;
            } catch (RuntimeException e) {
                log.warning("SlimeFunCore refused " + item.getId() + ": " + e.getMessage());
            }
        }
        for (ResearchDef research : researches) {
            context.registerResearch(new ResearchDefinition(research.key(), research.id(), research.name(), research.cost(), research.items()));
        }
        int recipes = 0;
        for (OcItem item : items) {
            RecipeDefinition recipe = recipe(item);
            if (recipe != null) {
                try {
                    context.registerRecipe(recipe);
                    recipes++;
                } catch (RuntimeException e) {
                    log.warning("SlimeFunCore refused the recipe of " + item.getId() + ": " + e.getMessage());
                }
            }
        }
        log.info("Registered with SlimeFunCore: " + groups.size() + " groups, " + registered + " items, " + recipes + " recipes, "
            + recipeTypes + " recipe types, " + machines + " electric machines, " + researches.size() + " researches");
    }

    private void registerMachine(String id, NativeMachine machine) {
        String group = id.toLowerCase(Locale.ROOT);
        List<MachineRecipeTemplate> templates = new ArrayList<>();
        for (NativeMachine.Recipe recipe : machine.nativeRecipes()) {
            List<MachineOutput> outputs = new ArrayList<>();
            recipe.outputs().forEach((out, amount) -> outputs.add(new MachineOutput(out, amount)));
            templates.add(new MachineRecipeTemplate(recipe.seconds(), Map.copyOf(recipe.inputs()), outputs));
        }
        try {
            api().registry().registerMachineRecipeGroup(group, templates);
            api().registry().registerMachine(id, new ElectricMachineSpec(machine.capacity(), machine.energyPerTick(), machine.speed(),
                group, NativeMachine.INPUT_SLOTS, NativeMachine.OUTPUT_SLOTS));
            machines++;
        } catch (RuntimeException e) {
            log.warning("SlimeFunCore refused machine " + id + ": " + e.getMessage());
        }
    }

    private SlimefunItemDefinition definition(OcItem item) {
        ItemStack stack = item.getItem();
        ItemMeta meta = stack.getItemMeta();
        AddonItemRegistration registration = new AddonItemRegistration()
            .id(item.getId())
            .displayName(legacy(meta != null && meta.hasDisplayName() ? meta.getDisplayName() : item.getId()))
            .material(stack.getType())
            .group(item.getItemGroup().key())
            .family(FAMILY)
            .placeable(item.isPlaceable());
        if (meta != null && meta.hasLore()) {
            registration.lore(meta.getLore().stream().map(SfcBridge::legacy).toList());
        }
        if (meta != null && meta.hasEnchantmentGlintOverride() && meta.getEnchantmentGlintOverride()) {
            registration.enchantGlint(true);
        }
        if (item instanceof NativeMachine) {
            registration.behaviors(List.of(MACHINE_MENU, "machine.electric"));
        }
        String research = researchOf.get(item.getId());
        if (research != null) {
            registration.research(research);
            item.setResearch(research);
        }
        return registration.build();
    }

    /** The guide recipe: 9 grid slots as ids (vanilla material names, Slimefun ids, AIR). */
    @Nullable
    private static RecipeDefinition recipe(OcItem item) {
        ItemStack[] grid = item.getRecipe();
        if (grid == null || grid.length == 0) {
            return null;
        }
        List<String> ingredients = new ArrayList<>(9);
        for (int i = 0; i < 9; i++) {
            ItemStack in = i < grid.length ? grid[i] : null;
            ingredients.add(in == null || in.getType().isAir() ? "AIR" : idOf(in));
        }
        int amount = Math.max(1, item.getRecipeOutput().getAmount());
        String key = "occultech_" + item.getId().toLowerCase(Locale.ROOT);
        return new RecipeDefinition(key, item.getRecipeType().key(), item.getId(), ingredients, amount, false, null);
    }

    private static String idOf(ItemStack stack) {
        String id = ItemIds.of(stack);
        return id != null ? id : stack.getType().name();
    }

    private static String legacy(String text) {
        return text.replace(ChatColor.COLOR_CHAR, '&');
    }

    // ---- our looks on the stacks SlimeFunCore makes ----

    @EventHandler
    public void onFinalized(SlimefunItemRegistryFinalizedEvent event) {
        installTemplates();
    }

    @SuppressWarnings("unchecked")
    private void installTemplates() {
        try {
            SlimefunItemStackService service = stackService();
            if (service == null) {
                log.info("SlimeFunCore's item builder not found: guide icons show plain materials (held items still get their looks)");
                return;
            }
            Field field = SlimefunItemStackService.class.getDeclaredField("itemTemplates");
            field.setAccessible(true);
            Map<String, ItemTemplateCustomizer> current = (Map<String, ItemTemplateCustomizer>) field.get(service);
            Map<String, ItemTemplateCustomizer> merged = new HashMap<>(current == null ? Map.of() : current);
            for (OcItem item : items) {
                ItemStack look = item.getItem();
                merged.put(item.getId(), new ItemTemplateCustomizer() {
                    @Override
                    public void customize(ItemStack stack, boolean preview) {
                        if (stack.getType() == look.getType()) {
                            stack.copyDataFrom(look, type -> true);
                        }
                    }
                });
            }
            field.set(service, Map.copyOf(merged));
            this.stacks = service;
            log.info("Occultech's looks installed for " + items.size() + " items");
        } catch (ReflectiveOperationException | RuntimeException e) {
            log.info("Guide icons show plain materials (Occultech's looks not added to SlimeFunCore's builder: " + e + ")");
        }
    }

    /** Finds SlimeFunCore's item stack service among the objects its runtime holds (it has no getter). */
    @Nullable
    private static SlimefunItemStackService stackService() throws IllegalAccessException {
        Object root = Bukkit.getPluginManager().getPlugin("SlimeFunCore");
        if (root == null) {
            return null;
        }
        Deque<Object[]> queue = new ArrayDeque<>();
        Set<Object> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        queue.add(new Object[] { root, 0 });
        while (!queue.isEmpty()) {
            Object[] next = queue.poll();
            Object object = next[0];
            int depth = (int) next[1];
            if (object instanceof SlimefunItemStackService service) {
                return service;
            }
            if (depth >= 4 || !seen.add(object)) {
                continue;
            }
            for (Class<?> type = object.getClass(); type != null && type.getName().startsWith("dev.mrtroxy"); type = type.getSuperclass()) {
                Field[] fields;
                try {
                    fields = type.getDeclaredFields();
                } catch (LinkageError e) {
                    continue;   // a class tied to an optional plugin that isn't installed (PlaceholderAPI...)
                }
                for (Field field : fields) {
                    if (Modifier.isStatic(field.getModifiers()) || field.getType().isPrimitive()) {
                        continue;
                    }
                    try {
                        field.setAccessible(true);
                    } catch (RuntimeException e) {
                        continue;
                    }
                    Object value = field.get(object);
                    if (value != null && value.getClass().getName().startsWith("dev.mrtroxy")) {
                        queue.add(new Object[] { value, depth + 1 });
                    }
                }
            }
        }
        return null;
    }

    /** SlimeFunCore's explosive tools leave Occultech blocks and bound circles alone. */
    @EventHandler(ignoreCancelled = true)
    public void onExplosiveTool(dev.mrtroxy.slimefuncore.api.events.ExplosiveToolBreakBlocksEvent event) {
        if (io.github.amitelia.occultech.platform.BlockGuards.guarded(event.getPrimaryBlock())) {
            event.setCancelled(true);
            return;
        }
        try {
            event.getAdditionalBlocks().removeIf(io.github.amitelia.occultech.platform.BlockGuards::guarded);
        } catch (UnsupportedOperationException e) {
            if (event.getAdditionalBlocks().stream().anyMatch(io.github.amitelia.occultech.platform.BlockGuards::guarded)) {
                event.setCancelled(true);
            }
        }
    }

    // ---- questions ----

    @Override
    public boolean canUse(@Nonnull Player player, @Nonnull OcItem item, boolean message) {
        String research = item.getResearch();
        if (research == null) {
            return true;
        }
        boolean unlocked = api().profiles().cachedProfile(player.getUniqueId()).map(p -> p.hasResearch(research)).orElse(false);
        if (!unlocked && message) {
            player.sendMessage(ChatColor.RED + "You have not unlocked this item yet (Slimefun guide: research "
                + api().registry().research(research).map(ResearchDefinition::displayName).orElse(research) + ").");
        }
        return unlocked;
    }

    @Override
    public boolean hasPermission(@Nonnull OfflinePlayer player, @Nonnull Location at, @Nonnull Action action) {
        Interaction interaction = switch (action) {
            case BREAK_BLOCK -> Interaction.BREAK_BLOCK;
            case PLACE_BLOCK -> Interaction.PLACE_BLOCK;
            case INTERACT_BLOCK -> Interaction.INTERACT_BLOCK;
            case ATTACK_PLAYER -> Interaction.ATTACK_PLAYER;
            case ATTACK_ENTITY -> Interaction.ATTACK_ENTITY;
            case INTERACT_ENTITY -> Interaction.INTERACT_ENTITY;
        };
        return api().protection().hasPermission(player, at, interaction);
    }

    @Override
    public boolean placeAsSlimefun(@Nonnull org.bukkit.block.Block block, @Nonnull ItemStack item) {
        return storage.place(block, item);
    }

    @Override
    public boolean isSlimefunBlock(@Nonnull org.bukkit.block.Block block) {
        return storage.stored(block);
    }

    @Override
    public void removeAsSlimefun(@Nonnull org.bukkit.block.Block block) {
        storage.remove(block);
    }

    @Override
    @Nonnull
    public Automation automationAt(@Nonnull org.bukkit.block.Block block, @Nonnull String id) {
        return storage.automation(block, id);
    }

    @Override
    public int automationInsert(@Nonnull org.bukkit.block.Block block, @Nonnull String id, @Nonnull ItemStack item) {
        return storage.insert(block, id, item);
    }

    @Override
    @Nullable
    public ItemStack automationWithdraw(@Nonnull org.bukkit.block.Block block, @Nonnull String id, @Nonnull org.bukkit.Material type, int amount) {
        return storage.withdraw(block, id, type, amount);
    }

    @Override
    @Nullable
    public ItemStack create(@Nonnull String id) {
        OcItem ours = OcItem.getById(id);
        if (ours != null) {
            return ours.getItem().clone();
        }
        if (stacks != null) {
            try {
                return stacks.createItem(id);
            } catch (RuntimeException e) {
                return null;
            }
        }
        return api().registry().item(id).map(SfcBridge::plain).orElse(null);
    }

    /** A basic stack of another addon's item (name, lore, id) when SlimeFunCore's own builder isn't reachable. */
    private static ItemStack plain(SlimefunItemDefinition def) {
        ItemStack stack = new ItemStack(def.material());
        ItemMeta meta = stack.getItemMeta();
        meta.setDisplayName(ChatColor.translateAlternateColorCodes('&', def.displayName()));
        meta.setLore(def.lore().stream().map(line -> ChatColor.translateAlternateColorCodes('&', line)).toList());
        ItemIds.set(meta, def.id());
        stack.setItemMeta(meta);
        return stack;
    }

    @Override
    @Nullable
    public String name(@Nonnull String id) {
        return api().registry().item(id).map(def -> ChatColor.translateAlternateColorCodes('&', def.displayName())).orElse(null);
    }

    @Override
    @Nonnull
    public Collection<String> allIds() {
        if (api() == null) {
            return List.of();
        }
        return api().registry().items().stream().map(SlimefunItemDefinition::id).toList();
    }

    @Override
    @Nonnull
    public List<AltarRecipe> ancientAltarRecipes() {
        List<AltarRecipe> out = new ArrayList<>();
        if (api() == null) {
            return out;   // SlimeFunCore failed to start
        }
        for (RecipeDefinition recipe : api().registry().recipesByType("ancient_altar")) {
            if (recipe.outputItemId() == null || recipe.outputItemId().startsWith("OCCULTECH_")) {
                continue;
            }
            out.add(new AltarRecipe(List.copyOf(recipe.ingredients()), recipe.outputItemId(), Math.max(1, recipe.outputAmount())));
        }
        return out;
    }

}
