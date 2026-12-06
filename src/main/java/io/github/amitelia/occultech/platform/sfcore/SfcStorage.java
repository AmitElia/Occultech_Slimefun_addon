package io.github.amitelia.occultech.platform.sfcore;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Deque;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.logging.Logger;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;

import dev.mrtroxy.slimefuncore.api.SlimeFunCoreAPI;
import dev.mrtroxy.slimefuncore.cargo.runtime.CargoMachineLayout;
import dev.mrtroxy.slimefuncore.recipes.CraftingInventory;
import dev.mrtroxy.slimefuncore.storage.InventoryStorageEndpoint;
import dev.mrtroxy.slimefuncore.storage.StorageEndpoint;
import dev.mrtroxy.slimefuncore.storage.StorageEndpointContext;
import dev.mrtroxy.slimefuncore.storage.StorageEndpointId;
import dev.mrtroxy.slimefuncore.storage.StorageEndpointProvider;
import dev.mrtroxy.slimefuncore.storage.StorageEndpointRegistry;
import dev.mrtroxy.slimefuncore.storage.StorageInsertion;
import dev.mrtroxy.slimefuncore.storage.StorageNotCommittedException;
import dev.mrtroxy.slimefuncore.storage.StorageOwner;
import dev.mrtroxy.slimefuncore.storage.StorageWithdrawal;
import dev.mrtroxy.slimefuncore.world.SlimefunBlockLifecycleService;
import dev.mrtroxy.slimefuncore.world.SlimefunBlockPlaceResult;
import io.github.amitelia.occultech.platform.ItemTransportFlow;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcMenu;
import io.github.amitelia.occultech.platform.OcMenuPreset;
import io.github.amitelia.occultech.platform.SlimefunBridge;

/**
 * Occultech's menu blocks as SlimeFunCore storage: what lets its cargo nodes and the Networks addon's importers,
 * exporters and grids reach a block's inventory. SlimeFunCore asks a block's storage endpoint (by Slimefun id) to
 * insert, withdraw and list items; its electric machines have one built in, and so do ours that are its own machines
 * (the Occult Forge, Soul Condenser and Hollow Assembler). The blocks with an Occultech menu (Servitor Shrine and
 * Nexus stores, the Arcane Altar, the Brood Egg and Phantom Roost) get one here, over their menu, limited to the slots
 * their preset opens to automation ({@link OcMenuPreset#getSlotsAccessedByItemTransport}).
 *
 * <p>The endpoint is SlimeFunCore's own {@link InventoryStorageEndpoint} (its insert/withdraw bookkeeping, unchanged),
 * over a view of our menu that only commits a change if the menu still holds what SlimeFunCore last read. SlimeFunCore
 * runs it on the block's region (Folia).
 *
 * <p>Addons have no API for storage providers (only SlimeFunCore's built-in modules do), so they are added to its
 * registry by reflection once at startup. If that ever breaks, Occultech's menus are just not reachable by cargo; the
 * machines still are (they don't need this).
 */
final class SfcStorage {

    private static final String OWNER = "occultech";

    private final Logger log;
    @Nullable private StorageEndpointRegistry registry;
    @Nullable private SlimefunBlockLifecycleService lifecycle;
    private final List<String> exposed = new ArrayList<>();
    /** Placement refusals already logged (one line per item and reason). */
    private final Set<String> refusals = java.util.concurrent.ConcurrentHashMap.newKeySet();

    SfcStorage(@Nonnull Logger log) {
        this.log = log;
    }

    /** Adds a storage endpoint for each of these items whose menu opens slots to automation. */
    void expose(@Nonnull Collection<OcItem> items) {
        try {
            registry = find(StorageEndpointRegistry.class);
            lifecycle = find(SlimefunBlockLifecycleService.class);
            if (lifecycle == null) {
                log.info("SlimeFunCore's block lifecycle not found: Occultech blocks placed before block stacks carried their block id stay unknown to it");
            }
            if (registry == null) {
                log.info("SlimeFunCore's storage registry not found: cargo and Networks can't reach Occultech's menus (machines still work)");
                return;
            }
            Field bindingsField = StorageEndpointRegistry.class.getDeclaredField("bindings");
            bindingsField.setAccessible(true);
            @SuppressWarnings("unchecked")
            Map<String, Object> bindings = (Map<String, Object>) bindingsField.get(registry);
            Class<?> bindingType = Class.forName(StorageEndpointRegistry.class.getName() + "$Binding");
            Constructor<?> binding = bindingType.getDeclaredConstructors()[0];
            binding.setAccessible(true);
            StorageEndpointProvider provider = this::create;
            for (OcItem item : items) {
                OcMenuPreset preset = OcMenuPreset.getPreset(item.getId());
                if (preset == null || (slots(preset, ItemTransportFlow.INSERT).isEmpty() && slots(preset, ItemTransportFlow.WITHDRAW).isEmpty())) {
                    continue;
                }
                String key = item.getId().toUpperCase(Locale.ROOT);
                if (bindings.containsKey(key) || registry.supports(key)) {
                    continue;   // SlimeFunCore already handles it (its own machine)
                }
                // no module scope: SlimeFunCore calls the provider directly (the scope only gates its own modules)
                bindings.put(key, binding.newInstance(OWNER, UUID.randomUUID(), provider, null));
                exposed.add(key);
            }
            log.info("Cargo and Networks reach " + exposed.size() + " Occultech menu blocks " + exposed);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError e) {
            log.warning("Cargo and Networks can't reach Occultech's menus (SlimeFunCore's storage registry changed: " + e + ")");
        }
    }

    private static List<Integer> slots(OcMenuPreset preset, ItemTransportFlow flow) {
        List<Integer> out = new ArrayList<>();
        for (int slot : preset.getSlotsAccessedByItemTransport(flow)) {
            out.add(slot);
        }
        return out;
    }

    // ---- the endpoint ----

    private StorageEndpoint create(StorageEndpointContext context) {
        context.requireAccess();
        StorageEndpointId id = context.id();
        Location at = location(id.owner());
        if (at == null || !at.getWorld().isChunkLoaded(at.getBlockX() >> 4, at.getBlockZ() >> 4) || !Bukkit.isOwnedByCurrentRegion(at)) {
            throw new StorageNotCommittedException("Occultech block unavailable");
        }
        String placed = OcBlocks.checkID(at);
        OcMenuPreset preset = placed == null || !placed.equalsIgnoreCase(id.itemId()) ? null : OcMenuPreset.getPreset(placed);
        OcMenu menu = preset == null ? null : OcBlocks.getInventory(at);
        if (menu == null) {
            throw new StorageNotCommittedException("Occultech block changed");
        }
        List<Integer> inputs = slots(preset, ItemTransportFlow.INSERT);
        List<Integer> outputs = slots(preset, ItemTransportFlow.WITHDRAW);
        return new InventoryStorageEndpoint(context, new MenuView(context, at, menu), inputs, outputs,
            (slot, item) -> inputs.contains(slot), (slot, item) -> outputs.contains(slot));
    }

    @Nullable
    private static Location location(@Nullable StorageOwner owner) {
        if (owner == null || owner.worldId() == null || owner.entityId() != null) {
            return null;
        }
        World world = Bukkit.getWorld(owner.worldId());
        return world == null ? null : new Location(world, owner.x(), owner.y(), owner.z());
    }

    /** Our menu as SlimeFunCore sees an inventory: a snapshot, and a change that only lands on what was read. */
    private static final class MenuView implements CraftingInventory {

        private final StorageEndpointContext context;
        private final Location at;
        private final OcMenu menu;

        MenuView(StorageEndpointContext context, Location at, OcMenu menu) {
            this.context = context;
            this.at = at;
            this.menu = menu;
        }

        /** The block still holds this menu (not broken, replaced or unloaded since the endpoint was made). */
        private void requireCurrent() {
            context.requireAccess();
            if (OcBlocks.getInventory(at) != menu) {
                throw new StorageNotCommittedException("Occultech block changed");
            }
        }

        @Override
        public ItemStack[] snapshot() {
            requireCurrent();
            Inventory inventory = menu.getInventory();
            ItemStack[] out = new ItemStack[inventory.getSize()];
            for (int slot = 0; slot < out.length; slot++) {
                ItemStack item = inventory.getItem(slot);
                out[slot] = item == null || item.getType().isAir() ? null : item.clone();
            }
            return out;
        }

        @Override
        public boolean replaceIfUnchanged(Map<Integer, ItemStack> expected, Map<Integer, ItemStack> replacement) {
            requireCurrent();
            Inventory inventory = menu.getInventory();
            for (Map.Entry<Integer, ItemStack> slot : expected.entrySet()) {
                if (!same(inventory.getItem(slot.getKey()), slot.getValue())) {
                    return false;
                }
            }
            for (Map.Entry<Integer, ItemStack> slot : replacement.entrySet()) {
                ItemStack item = slot.getValue();
                menu.replaceExistingItem(slot.getKey(), item == null || item.getType().isAir() || item.getAmount() <= 0 ? null : item.clone());
            }
            return true;
        }

        private static boolean same(@Nullable ItemStack a, @Nullable ItemStack b) {
            boolean emptyA = a == null || a.getType().isAir() || a.getAmount() <= 0;
            boolean emptyB = b == null || b.getType().isAir() || b.getAmount() <= 0;
            if (emptyA || emptyB) {
                return emptyA == emptyB;
            }
            return a.getAmount() == b.getAmount() && a.isSimilar(b);
        }
    }

    // ---- placing from code, and what automation sees (self-test, showcase) ----

    /**
     * Stores {@code item}'s block at {@code block} (already set to its look) as SlimeFunCore does for a player, unless
     * SlimeFunCore already has a block there (or hasn't loaded the chunk's blocks yet: then it is left alone).
     */
    boolean place(@Nonnull Block block, @Nonnull ItemStack item) {
        if (lifecycle == null) {
            return false;
        }
        if (lifecycle.hasManagedBlock(block)) {
            return true;
        }
        try {
            SlimefunBlockPlaceResult result = lifecycle.place(block, item, permission -> true, permission -> true);
            if (result.rejected() || result.item() == null) {
                String why = result.status() + (result.rejection() == null ? "" : " " + result.rejection());
                if (refusals.add(String.valueOf(io.github.amitelia.occultech.platform.ItemIds.of(item)) + " " + why)) {
                    log.info("SlimeFunCore won't store " + String.valueOf(io.github.amitelia.occultech.platform.ItemIds.of(item)) + " blocks (" + why + "), first at "
                        + block.getX() + " " + block.getY() + " " + block.getZ());
                }
                return false;
            }
            return true;
        } catch (RuntimeException e) {
            log.warning("SlimeFunCore could not store the block at " + block.getX() + " " + block.getY() + " " + block.getZ() + ": " + e);
            return false;
        }
    }

    boolean stored(@Nonnull Block block) {
        return lifecycle != null && lifecycle.hasManagedBlock(block);
    }

    void remove(@Nonnull Block block) {
        if (lifecycle != null && lifecycle.hasManagedBlock(block)) {
            try {
                lifecycle.breakBlock(block);
            } catch (RuntimeException e) {
                log.warning("SlimeFunCore could not forget the block at " + block.getX() + " " + block.getY() + " " + block.getZ() + ": " + e);
            }
        }
    }

    @Nonnull
    SlimefunBridge.Automation automation(@Nonnull Block block, @Nonnull String id) {
        SlimeFunCoreAPI api = SlimeFunCoreAPI.getInstance();
        String key = id.toUpperCase(Locale.ROOT);
        boolean stored = lifecycle != null && lifecycle.hasManagedBlock(block);
        boolean energy = api.registry().energyComponent(key).isPresent();
        boolean cargo = CargoMachineLayout.resolve(api.registry(), key).isPresent() || (registry != null && registry.contains(key));
        boolean networks = registry != null && registry.supports(key);
        return new SlimefunBridge.Automation(stored, energy, cargo, networks);
    }

    /** Moves items in through the storage path cargo and Networks use; how many went in, or -1 if it couldn't run. */
    int insert(@Nonnull Block block, @Nonnull String id, @Nonnull ItemStack item) {
        if (registry == null) {
            return -1;
        }
        StorageEndpointId endpoint = new StorageEndpointId(StorageOwner.block(block.getWorld().getUID(), block.getX(), block.getY(), block.getZ()),
            id.toUpperCase(Locale.ROOT));
        Optional<StorageInsertion> done = registry.withEndpoint(endpoint, () -> true, storage -> storage.insert(item.clone(), item.getAmount(), false));
        return done.map(StorageInsertion::stored).orElse(-1);
    }

    /** Takes up to {@code amount} items of {@code type} out through the same path; what came out, or null. */
    @Nullable
    ItemStack withdraw(@Nonnull Block block, @Nonnull String id, @Nonnull org.bukkit.Material type, int amount) {
        if (registry == null) {
            return null;
        }
        StorageEndpointId endpoint = new StorageEndpointId(StorageOwner.block(block.getWorld().getUID(), block.getX(), block.getY(), block.getZ()),
            id.toUpperCase(Locale.ROOT));
        Optional<StorageWithdrawal> done = registry.withEndpoint(endpoint, () -> true, storage -> storage.withdraw(stack -> stack.getType() == type, amount).orElse(null));
        return done.map(w -> {
            ItemStack out = w.item().clone();
            out.setAmount(w.amount());
            return out;
        }).orElse(null);
    }

    // ---- reflection ----

    /** Finds one of SlimeFunCore's services among the objects its runtime holds (addons get no getter for them). */
    @Nullable
    static <T> T find(Class<T> type) throws IllegalAccessException {
        org.bukkit.plugin.Plugin root = Bukkit.getPluginManager().getPlugin("SlimeFunCore");
        if (root == null) {
            return null;
        }
        Deque<Object[]> queue = new ArrayDeque<>();
        Set<Object> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        queue.add(new Object[] { root, 0 });
        // some services are only held by SlimeFunCore's event listeners (its block place/break listener)
        for (org.bukkit.plugin.RegisteredListener listener : org.bukkit.event.HandlerList.getRegisteredListeners(root)) {
            queue.add(new Object[] { listener.getListener(), 1 });
        }
        while (!queue.isEmpty()) {
            Object[] next = queue.poll();
            Object object = next[0];
            int depth = (int) next[1];
            if (type.isInstance(object)) {
                return type.cast(object);
            }
            if (depth >= 5 || !seen.add(object)) {
                continue;
            }
            for (Class<?> c = object.getClass(); c != null && c.getName().startsWith("dev.mrtroxy"); c = c.getSuperclass()) {
                Field[] fields;
                try {
                    fields = c.getDeclaredFields();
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
}
