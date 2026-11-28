package io.github.amitelia.occultech.platform;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.Chunk;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataAdapterContext;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;

/**
 * Placed Occultech blocks: which item each is, its data (string key/value) and its menu contents. Kept in the
 * chunk's persistent data ({@code occultech:blocks}), so it saves and loads with the world and needs no database;
 * an in-memory copy per loaded chunk is read lazily and written through on every change.
 *
 * <p>Shaped like Slimefun's old {@code BlockStorage}. On Folia call it only from the thread that owns the block
 * (block handlers, events and region tasks all do).
 */
public final class OcBlocks {

    private static final NamespacedKey ROOT = new NamespacedKey("occultech", "blocks");
    private static final NamespacedKey ID = new NamespacedKey("occultech", "id");
    private static final NamespacedKey DATA = new NamespacedKey("occultech", "data");
    private static final NamespacedKey MENU = new NamespacedKey("occultech", "menu");

    /** chunk -> (block -> record); a chunk is present once read. */
    private static final Map<ChunkKey, Map<BlockKey, Record>> CHUNKS = new ConcurrentHashMap<>();
    private static final Map<BlockKey, OcMenu> MENUS = new ConcurrentHashMap<>();

    private OcBlocks() {}

    record ChunkKey(UUID world, int x, int z) {
        static ChunkKey of(Chunk chunk) {
            return new ChunkKey(chunk.getWorld().getUID(), chunk.getX(), chunk.getZ());
        }

        static ChunkKey of(Location at) {
            return new ChunkKey(at.getWorld().getUID(), at.getBlockX() >> 4, at.getBlockZ() >> 4);
        }
    }

    record BlockKey(UUID world, int x, int y, int z) {
        static BlockKey of(Location at) {
            return new BlockKey(at.getWorld().getUID(), at.getBlockX(), at.getBlockY(), at.getBlockZ());
        }

        ChunkKey chunk() {
            return new ChunkKey(world, x >> 4, z >> 4);
        }

        NamespacedKey pdcKey() {
            return new NamespacedKey("occultech", (x & 15) + "_" + y + "_" + (z & 15));
        }
    }

    /** One stored block. {@code menu} holds the saved menu contents until its menu is first opened. */
    static final class Record {
        final String id;
        final Map<String, String> data = new LinkedHashMap<>();
        ItemStack[] menu;

        Record(String id) {
            this.id = id;
        }
    }

    // ---- the old BlockStorage calls ----

    @Nullable
    public static String checkID(@Nullable Block block) {
        return block == null ? null : checkID(block.getLocation());
    }

    @Nullable
    public static String checkID(@Nonnull Location at) {
        Record record = record(at);
        return record == null ? null : record.id;
    }

    /** The Occultech item placed here, or null. */
    @Nullable
    public static OcItem check(@Nullable Block block) {
        return OcItem.getById(checkID(block));
    }

    public static boolean hasBlockInfo(@Nonnull Block block) {
        return hasBlockInfo(block.getLocation());
    }

    public static boolean hasBlockInfo(@Nonnull Location at) {
        return record(at) != null;
    }

    @Nullable
    public static String getLocationInfo(@Nonnull Location at, @Nonnull String key) {
        Record record = record(at);
        return record == null ? null : record.data.get(key);
    }

    public static void addBlockInfo(@Nonnull Block block, @Nonnull String key, @Nullable String value) {
        addBlockInfo(block.getLocation(), key, value);
    }

    public static void addBlockInfo(@Nonnull Location at, @Nonnull String key, @Nullable String value) {
        Record record = record(at);
        if (record == null) {
            return;
        }
        if (value == null) {
            record.data.remove(key);
        } else {
            record.data.put(key, value);
        }
        save(at, record);
    }

    /** Stores a new block of {@code id} here (replacing whatever was stored), with an empty menu if its item has one. */
    public static void store(@Nonnull Block block, @Nonnull String id) {
        Location at = block.getLocation();
        clearBlockInfo(at);
        Record record = new Record(id);
        chunk(ChunkKey.of(at), at.getChunk()).put(BlockKey.of(at), record);
        save(at, record);
        BlockRuntime.stored(block);
    }

    public static void clearBlockInfo(@Nonnull Block block) {
        clearBlockInfo(block.getLocation());
    }

    public static void clearBlockInfo(@Nonnull Location at) {
        BlockKey key = BlockKey.of(at);
        OcMenu menu = MENUS.remove(key);
        if (menu != null) {
            menu.closeForAll();
        }
        Map<BlockKey, Record> chunk = CHUNKS.get(key.chunk());
        if (chunk != null && chunk.remove(key) != null) {
            write(at.getChunk(), key, null);
        } else if (chunk == null) {
            write(at.getChunk(), key, null);
        }
    }

    /** The block's menu (created from its item's preset on first use), or null if it has none. */
    @Nullable
    public static OcMenu getInventory(@Nullable Block block) {
        return block == null ? null : getInventory(block.getLocation());
    }

    @Nullable
    public static OcMenu getInventory(@Nonnull Location at) {
        BlockKey key = BlockKey.of(at);
        OcMenu open = MENUS.get(key);
        if (open != null) {
            return open;
        }
        Record record = record(at);
        if (record == null) {
            return null;
        }
        OcMenuPreset preset = OcMenuPreset.getPreset(record.id);
        if (preset == null) {
            return null;
        }
        OcMenu menu = new OcMenu(preset, at.toBlockLocation(), record.menu);
        record.menu = null;
        MENUS.put(key, menu);
        preset.newInstance(menu, at.getBlock());
        return menu;
    }

    // ---- runtime ----

    /** Every stored block in a loaded chunk (its location and item id). */
    @Nonnull
    public static List<Map.Entry<Location, String>> blocksIn(@Nonnull Chunk chunk) {
        List<Map.Entry<Location, String>> out = new ArrayList<>();
        World world = chunk.getWorld();
        chunk(ChunkKey.of(chunk), chunk).forEach((key, record) ->
            out.add(Map.entry(new Location(world, key.x(), key.y(), key.z()), record.id)));
        return out;
    }

    /** A menu changed: its contents go to the chunk data. */
    static void saveMenu(@Nonnull OcMenu menu) {
        Location at = menu.getLocation();
        Record record = record(at);
        if (record != null) {
            save(at, record);
        }
    }

    /** A chunk unloads: menus are saved and closed, its copy dropped (the chunk data already has everything). */
    static void unload(@Nonnull Chunk chunk) {
        ChunkKey key = ChunkKey.of(chunk);
        Map<BlockKey, Record> records = CHUNKS.remove(key);
        if (records == null) {
            return;
        }
        for (BlockKey block : records.keySet()) {
            OcMenu menu = MENUS.remove(block);
            if (menu != null) {
                write(chunk, block, withMenu(records.get(block), menu));
                menu.closeForAll();
            }
        }
    }

    /** Plugin disable: every open menu is saved. */
    static void saveAll() {
        for (OcMenu menu : new ArrayList<>(MENUS.values())) {
            try {
                saveMenu(menu);
            } catch (RuntimeException ignored) {
                // a chunk owned by another region (Folia): it saved on its last change
            }
            menu.closeForAll();
        }
    }

    static Collection<OcMenu> openMenus() {
        return MENUS.values();
    }

    // ---- storage ----

    @Nullable
    private static Record record(@Nonnull Location at) {
        if (at.getWorld() == null) {
            return null;
        }
        ChunkKey chunkKey = ChunkKey.of(at);
        Map<BlockKey, Record> chunk = CHUNKS.get(chunkKey);
        if (chunk == null) {
            if (!at.getWorld().isChunkLoaded(chunkKey.x(), chunkKey.z())) {
                return null;
            }
            chunk = chunk(chunkKey, at.getChunk());
        }
        return chunk.get(BlockKey.of(at));
    }

    private static Map<BlockKey, Record> chunk(ChunkKey key, Chunk chunk) {
        return CHUNKS.computeIfAbsent(key, k -> read(chunk));
    }

    private static void save(Location at, Record record) {
        BlockKey key = BlockKey.of(at);
        write(at.getChunk(), key, withMenu(record, MENUS.get(key)));
    }

    private static Record withMenu(Record record, @Nullable OcMenu menu) {
        if (menu != null) {
            record.menu = null;
            Record copy = new Record(record.id);
            copy.data.putAll(record.data);
            copy.menu = menu.contents();
            return copy;
        }
        return record;
    }

    private static Map<BlockKey, Record> read(Chunk chunk) {
        Map<BlockKey, Record> records = new ConcurrentHashMap<>();
        PersistentDataContainer root = chunk.getPersistentDataContainer().get(ROOT, PersistentDataType.TAG_CONTAINER);
        if (root == null) {
            return records;
        }
        UUID world = chunk.getWorld().getUID();
        for (NamespacedKey key : root.getKeys()) {
            String[] parts = key.getKey().split("_");
            PersistentDataContainer entry = root.get(key, PersistentDataType.TAG_CONTAINER);
            if (parts.length != 3 || entry == null) {
                continue;
            }
            try {
                int x = (chunk.getX() << 4) + Integer.parseInt(parts[0]);
                int y = Integer.parseInt(parts[1]);
                int z = (chunk.getZ() << 4) + Integer.parseInt(parts[2]);
                String id = entry.get(ID, PersistentDataType.STRING);
                if (id == null) {
                    continue;
                }
                Record record = new Record(id);
                List<String> data = entry.get(DATA, PersistentDataType.LIST.strings());
                if (data != null) {
                    for (String pair : data) {
                        int split = pair.indexOf('\u0000');
                        if (split > 0) {
                            record.data.put(pair.substring(0, split), pair.substring(split + 1));
                        }
                    }
                }
                byte[] menu = entry.get(MENU, PersistentDataType.BYTE_ARRAY);
                if (menu != null && menu.length > 0) {
                    record.menu = ItemStack.deserializeItemsFromBytes(menu);
                }
                records.put(new BlockKey(world, x, y, z), record);
            } catch (RuntimeException ignored) {
                // a damaged entry: skipped, the rest of the chunk still loads
            }
        }
        return records;
    }

    private static void write(Chunk chunk, BlockKey key, @Nullable Record record) {
        PersistentDataContainer pdc = chunk.getPersistentDataContainer();
        PersistentDataAdapterContext context = pdc.getAdapterContext();
        PersistentDataContainer root = pdc.get(ROOT, PersistentDataType.TAG_CONTAINER);
        if (root == null) {
            if (record == null) {
                return;
            }
            root = context.newPersistentDataContainer();
        }
        if (record == null) {
            root.remove(key.pdcKey());
        } else {
            PersistentDataContainer entry = context.newPersistentDataContainer();
            entry.set(ID, PersistentDataType.STRING, record.id);
            if (!record.data.isEmpty()) {
                List<String> pairs = new ArrayList<>();
                record.data.forEach((k, v) -> pairs.add(k + '\u0000' + v));
                entry.set(DATA, PersistentDataType.LIST.strings(), pairs);
            }
            if (record.menu != null) {
                ItemStack[] items = new ItemStack[record.menu.length];
                for (int i = 0; i < items.length; i++) {
                    items[i] = record.menu[i] == null ? ItemStack.empty() : record.menu[i];
                }
                entry.set(MENU, PersistentDataType.BYTE_ARRAY, ItemStack.serializeItemsAsBytes(items));
            }
            root.set(key.pdcKey(), PersistentDataType.TAG_CONTAINER, entry);
        }
        if (root.isEmpty()) {
            pdc.remove(ROOT);
        } else {
            pdc.set(ROOT, PersistentDataType.TAG_CONTAINER, root);
        }
    }
}
