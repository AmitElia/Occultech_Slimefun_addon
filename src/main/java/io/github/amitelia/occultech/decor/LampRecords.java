package io.github.amitelia.occultech.decor;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The lava lamps standing in one chunk, as the text kept in the chunk's persistent data: {@code x,y,z,colourway,on}
 * per lamp, separated by {@code ;}. Pure Java. Unknown colourways and broken entries are dropped when read, so a
 * chunk never fails to load over a bad record.
 */
public final class LampRecords {

    /** The colourways, in their shipped order (Session 6 of the lava lamp: docs/art/decor/lava_lamp). */
    public static final List<String> COLOURWAYS = List.of("classic", "ember", "midnight", "orchid", "lagoon", "frost", "soul");

    /** One lamp: its block, colourway and whether it's switched on. */
    public record Lamp(int x, int y, int z, String colourway, boolean on) {
        public Lamp {
            colourway = colourway.toLowerCase(Locale.ROOT);
        }

        public Lamp switched(boolean on) {
            return new Lamp(x, y, z, colourway, on);
        }

        public long key() {
            return LampRecords.key(x, y, z);
        }
    }

    private LampRecords() {}

    public static boolean isColourway(String name) {
        return name != null && COLOURWAYS.contains(name.toLowerCase(Locale.ROOT));
    }

    /** A block position packed into one long (26 bits x, 12 bits y, 26 bits z), for map keys. */
    public static long key(int x, int y, int z) {
        return ((long) (x & 0x3FFFFFF) << 38) | ((long) (y & 0xFFF) << 26) | (z & 0x3FFFFFF);
    }

    public static List<Lamp> decode(String text) {
        List<Lamp> out = new ArrayList<>();
        if (text == null || text.isBlank()) {
            return out;
        }
        Map<Long, Lamp> byBlock = new LinkedHashMap<>();
        for (String entry : text.split(";")) {
            String[] parts = entry.trim().split(",");
            if (parts.length != 5 || !isColourway(parts[3])) {
                continue;
            }
            try {
                Lamp lamp = new Lamp(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]), Integer.parseInt(parts[2]),
                    parts[3], Boolean.parseBoolean(parts[4]));
                byBlock.put(lamp.key(), lamp);          // one lamp per block: a later entry wins
            } catch (NumberFormatException e) {
                // a broken entry is dropped
            }
        }
        out.addAll(byBlock.values());
        return out;
    }

    public static String encode(List<Lamp> lamps) {
        StringBuilder text = new StringBuilder();
        for (Lamp lamp : lamps) {
            if (!text.isEmpty()) {
                text.append(';');
            }
            text.append(lamp.x()).append(',').append(lamp.y()).append(',').append(lamp.z()).append(',')
                .append(lamp.colourway()).append(',').append(lamp.on());
        }
        return text.toString();
    }

    /** The model a lamp shows: occultech_lava_lamp_{colourway}, with _off when switched off. */
    public static String model(String colourway, boolean on) {
        return "occultech_lava_lamp_" + colourway.toLowerCase(Locale.ROOT) + (on ? "" : "_off");
    }

    /** "Lava Lamp (Classic)". */
    public static String displayName(String colourway) {
        String c = colourway.toLowerCase(Locale.ROOT);
        return "Lava Lamp (" + Character.toUpperCase(c.charAt(0)) + c.substring(1) + ")";
    }
}
