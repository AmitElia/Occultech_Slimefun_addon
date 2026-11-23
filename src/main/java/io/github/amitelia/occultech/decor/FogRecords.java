package io.github.amitelia.occultech.decor;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The fog machines standing in one chunk, as the text kept in the chunk's persistent data:
 * {@code x,y,z,colour,facing,mode} per machine, separated by {@code ;}. Pure Java, plus the machine's timeline. Unknown
 * colours, facings or modes and broken entries are dropped when read, so a chunk never fails to load over a bad record.
 *
 * <p>The art and its numbers: docs/art/decor/fog_machine (session 6: the fog colours; session 7: the cycle).
 */
public final class FogRecords {

    /** The fog colours: tints on the near-white fog puffs (pale, since a tint only darkens); then {@code party}. */
    public static final Map<String, Integer> COLOURS = colours();
    public static final String PARTY = "party";
    public static final List<String> LIGHTS = lights();
    public static final List<String> PARTY_STEPS = List.of("pink", "red", "orange", "yellow", "green", "cyan", "blue", "violet");
    public static final int PARTY_TICKS = 30;

    /** What right-click steps through: the warm-up, burst and pause cycle; fogging without pause; off. */
    public static final List<String> MODES = List.of("cycle", "steady", "off");
    public static final String FIRST = "cycle";
    public static final String OFF = "off";
    public static final List<String> FACINGS = List.of("north", "east", "south", "west");

    /** The cycle, in ticks (tools/art/decor/fog_s7.py: 15 s; warm-up 3, burst 5, pause 7). */
    public static final int CYCLE = 300;
    public static final int WARM = 60;
    public static final int BURST_END = 160;
    /** A new fog puff every this many ticks while fogging. */
    public static final int EVERY = 2;

    /** The heater ring's painted heat, as a tint, and the status light: amber not ready, its painted green ready. */
    public static final int LED_READY = 0xFFFFFF;
    public static final int LED_WAIT = 0xFFB040;
    public static final int OFF_GLOW = 0x303030;

    /** One fog machine: its block, fog colour, the way its nozzle points, and its mode. */
    public record Fogger(int x, int y, int z, String colour, String facing, String mode) {
        public Fogger {
            colour = colour.toLowerCase(Locale.ROOT);
            facing = facing.toLowerCase(Locale.ROOT);
            mode = mode.toLowerCase(Locale.ROOT);
        }

        public Fogger withMode(String next) {
            return new Fogger(x, y, z, colour, facing, next);
        }

        public boolean on() {
            return !OFF.equals(mode);
        }

        public long key() {
            return LampRecords.key(x, y, z);
        }
    }

    private FogRecords() {}

    private static Map<String, Integer> colours() {
        Map<String, Integer> m = new LinkedHashMap<>();
        m.put("white", 0xE2ECFF);
        m.put("pink", 0xFFAADC);
        m.put("red", 0xFF7A78);
        m.put("orange", 0xFFAA64);
        m.put("yellow", 0xFFE682);
        m.put("green", 0x8CFFA0);
        m.put("cyan", 0x82F0FF);
        m.put("blue", 0x8CAAFF);
        m.put("violet", 0xC896FF);
        return java.util.Collections.unmodifiableMap(m);
    }

    private static List<String> lights() {
        List<String> out = new ArrayList<>(colours().keySet());
        out.add(PARTY);
        return List.copyOf(out);
    }

    public static boolean isColour(String name) {
        return name != null && LIGHTS.contains(name.toLowerCase(Locale.ROOT));
    }

    public static boolean isMode(String name) {
        return name != null && MODES.contains(name.toLowerCase(Locale.ROOT));
    }

    public static boolean isFacing(String name) {
        return name != null && FACINGS.contains(name.toLowerCase(Locale.ROOT));
    }

    /** The mode after {@code mode} (after off comes the cycle again). */
    public static String next(String mode) {
        return MODES.get((MODES.indexOf(mode.toLowerCase(Locale.ROOT)) + 1) % MODES.size());
    }

    /** The fan clip a mode plays. */
    public static String clip(String mode) {
        return switch (mode) {
            case "cycle" -> "cycle";
            case "steady" -> "run";
            default -> "still";
        };
    }

    /** Whether fog leaves on tick {@code tick} of a mode (counted from the clip's start). */
    public static boolean fogging(String mode, long tick) {
        return switch (mode) {
            case "steady" -> true;
            case "cycle" -> {
                long t = Math.floorMod(tick, (long) CYCLE);
                yield t >= WARM && t < BURST_END;
            }
            default -> false;
        };
    }

    private static double smooth(double x) {
        x = Math.max(0, Math.min(1, x));
        return x * x * (3 - 2 * x);
    }

    /** The heater's heat, 0..1 of its painted heat: cools to 45% in the pause, heats back in the warm-up. */
    public static double heat(String mode, long tick) {
        if (OFF.equals(mode)) {
            return 0;
        }
        if (!"cycle".equals(mode)) {
            return 1;
        }
        long t = Math.floorMod(tick, (long) CYCLE);
        if (t < WARM) {
            return 0.45 + 0.55 * smooth(t / (double) WARM);
        }
        if (t < BURST_END) {
            return 1;
        }
        return 1 - 0.55 * smooth((t - BURST_END) / 80.0);
    }

    /** The heater ring's tint for a heat: from dull (dark red) to its painted orange (white tint). */
    public static int heaterTint(double heat) {
        if (heat <= 0) {
            return OFF_GLOW;
        }
        double h = Math.max(0, Math.min(1, heat));
        int r = (int) Math.round(110 + 145 * h);
        int g = (int) Math.round(40 + 215 * h);
        int b = (int) Math.round(30 + 225 * h);
        return (r << 16) | (g << 8) | b;
    }

    public static int ledTint(String mode, long tick) {
        if (OFF.equals(mode)) {
            return OFF_GLOW;
        }
        return fogging(mode, tick) ? LED_READY : LED_WAIT;
    }

    /** The fog's colour on {@code tick}: the machine's colour, or for party the step it's on. */
    public static int fogTint(String colour, long tick) {
        if (PARTY.equals(colour)) {
            return COLOURS.get(PARTY_STEPS.get((int) Math.floorMod(tick / PARTY_TICKS, (long) PARTY_STEPS.size())));
        }
        return COLOURS.getOrDefault(colour, COLOURS.get("white"));
    }

    /** The prop's yaw for a facing (the model's nozzle points along the prop's facing; Bukkit: south 0, west 90). */
    public static float yaw(String facing) {
        return switch (facing) {
            case "west" -> 90F;
            case "north" -> 180F;
            case "east" -> -90F;
            default -> 0F;
        };
    }

    /** The facing nearest a player's yaw (the nozzle points the way they look). */
    public static String facingOf(float yaw) {
        int i = Math.floorMod(Math.round(yaw / 90F), 4);
        return List.of("south", "west", "north", "east").get(i);
    }

    public static List<Fogger> decode(String text) {
        List<Fogger> out = new ArrayList<>();
        if (text == null || text.isBlank()) {
            return out;
        }
        Map<Long, Fogger> byBlock = new LinkedHashMap<>();
        for (String entry : text.split(";")) {
            String[] parts = entry.trim().split(",");
            if (parts.length != 6 || !isColour(parts[3]) || !isFacing(parts[4]) || !isMode(parts[5])) {
                continue;
            }
            try {
                Fogger f = new Fogger(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]), Integer.parseInt(parts[2]),
                    parts[3], parts[4], parts[5]);
                byBlock.put(f.key(), f);
            } catch (NumberFormatException e) {
                // a broken entry is dropped
            }
        }
        out.addAll(byBlock.values());
        return out;
    }

    public static String encode(List<Fogger> foggers) {
        StringBuilder text = new StringBuilder();
        for (Fogger f : foggers) {
            if (!text.isEmpty()) {
                text.append(';');
            }
            text.append(f.x()).append(',').append(f.y()).append(',').append(f.z()).append(',').append(f.colour()).append(',')
                .append(f.facing()).append(',').append(f.mode());
        }
        return text.toString();
    }

    public static final String MODEL = "occultech_fog_machine";

    /** "Fog Machine (Violet)". */
    public static String displayName(String colour) {
        String c = colour.toLowerCase(Locale.ROOT);
        return "Fog Machine (" + Character.toUpperCase(c.charAt(0)) + c.substring(1) + ")";
    }

    public static String modeName(String mode) {
        return switch (mode) {
            case "cycle" -> "Bursts";
            case "steady" -> "Steady";
            default -> "Off";
        };
    }
}
