package io.github.amitelia.occultech.decor;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The strobes standing in one chunk, as the text kept in the chunk's persistent data:
 * {@code x,y,z,light,hung,program} per strobe, separated by {@code ;}. Pure Java. Unknown lights or programs and
 * broken entries are dropped when read, so a chunk never fails to load over a bad record.
 *
 * <p>The art and its numbers: docs/art/decor/strobe (session 6: the light colours; session 7: the programs).
 */
public final class StrobeRecords {

    /** The light colours, in their shipped order, with the tint on the lens and the beam; then {@code party}. */
    public static final Map<String, Integer> COLOURS = colours();
    public static final String PARTY = "party";
    /** Every light an item can carry: the colours, then party. */
    public static final List<String> LIGHTS = lights();
    /** The colours party steps through, and how many ticks each one holds. */
    public static final List<String> PARTY_STEPS = List.of("red", "orange", "amber", "green", "cyan", "blue", "violet", "pink");
    public static final int PARTY_TICKS = 30;

    /**
     * What right-click steps through. Each motion program is a clip in the model; {@code strobe} holds the head
     * straight up (clip {@code still}) and flashes; {@code off} parks the head straight up, hides the beam and darkens
     * the lens.
     */
    public static final List<String> PROGRAMS = List.of("sweep", "circle", "figure8", "scan", "ballyhoo", "drift", "strobe", "off");
    public static final String FIRST = "sweep";
    public static final String OFF = "off";
    /** The lens switched off: dark glass. */
    public static final int OFF_LENS = 0x3C3C42;
    /** The flash: lit for {@link #FLASH_LIT} ticks of every {@link #FLASH_PERIOD} (2.9 flashes a second, under 3). */
    public static final int FLASH_PERIOD = 7;
    public static final int FLASH_LIT = 3;

    /** One strobe: its block, light, whether it hangs from a ceiling, and its program. */
    public record Strobe(int x, int y, int z, String light, boolean hung, String program) {
        public Strobe {
            light = light.toLowerCase(Locale.ROOT);
            program = program.toLowerCase(Locale.ROOT);
        }

        public Strobe withProgram(String next) {
            return new Strobe(x, y, z, light, hung, next);
        }

        public boolean on() {
            return !OFF.equals(program);
        }

        public long key() {
            return LampRecords.key(x, y, z);
        }
    }

    private StrobeRecords() {}

    private static Map<String, Integer> colours() {
        Map<String, Integer> m = new LinkedHashMap<>();
        m.put("white", 0xFFFFFF);
        m.put("red", 0xFF5C5C);
        m.put("orange", 0xFF963C);
        m.put("amber", 0xFFC850);
        m.put("green", 0x5AFF78);
        m.put("cyan", 0x46E6FF);
        m.put("blue", 0x6E96FF);
        m.put("violet", 0xBE78FF);
        m.put("pink", 0xFF6EDC);
        return java.util.Collections.unmodifiableMap(m);
    }

    private static List<String> lights() {
        List<String> out = new ArrayList<>(colours().keySet());
        out.add(PARTY);
        return List.copyOf(out);
    }

    public static boolean isLight(String name) {
        return name != null && LIGHTS.contains(name.toLowerCase(Locale.ROOT));
    }

    public static boolean isProgram(String name) {
        return name != null && PROGRAMS.contains(name.toLowerCase(Locale.ROOT));
    }

    /** The program after {@code program} (after off comes the first again). */
    public static String next(String program) {
        int i = PROGRAMS.indexOf(program.toLowerCase(Locale.ROOT));
        return PROGRAMS.get((i + 1) % PROGRAMS.size());
    }

    /** The clip a program plays: the motion programs by name; strobe and off hold the head still, straight up. */
    public static String clip(String program) {
        return "strobe".equals(program) || OFF.equals(program) ? "still" : program;
    }

    /** Whether the beam shows on tick {@code tick} of a program (the strobe program flashes; off never shows). */
    public static boolean beamLit(String program, long tick) {
        if (OFF.equals(program)) {
            return false;
        }
        return !"strobe".equals(program) || Math.floorMod(tick, FLASH_PERIOD) < FLASH_LIT;
    }

    /** The tint on {@code tick}: the light's colour, or for party the step it's on. */
    public static int tint(String light, long tick) {
        if (PARTY.equals(light)) {
            return COLOURS.get(PARTY_STEPS.get((int) Math.floorMod(tick / PARTY_TICKS, (long) PARTY_STEPS.size())));
        }
        return COLOURS.getOrDefault(light, 0xFFFFFF);
    }

    public static List<Strobe> decode(String text) {
        List<Strobe> out = new ArrayList<>();
        if (text == null || text.isBlank()) {
            return out;
        }
        Map<Long, Strobe> byBlock = new LinkedHashMap<>();
        for (String entry : text.split(";")) {
            String[] parts = entry.trim().split(",");
            if (parts.length != 6 || !isLight(parts[3]) || !isProgram(parts[5])) {
                continue;
            }
            try {
                Strobe strobe = new Strobe(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]), Integer.parseInt(parts[2]),
                    parts[3], Boolean.parseBoolean(parts[4]), parts[5]);
                byBlock.put(strobe.key(), strobe);          // one strobe per block: a later entry wins
            } catch (NumberFormatException e) {
                // a broken entry is dropped
            }
        }
        out.addAll(byBlock.values());
        return out;
    }

    public static String encode(List<Strobe> strobes) {
        StringBuilder text = new StringBuilder();
        for (Strobe s : strobes) {
            if (!text.isEmpty()) {
                text.append(';');
            }
            text.append(s.x()).append(',').append(s.y()).append(',').append(s.z()).append(',').append(s.light()).append(',')
                .append(s.hung()).append(',').append(s.program());
        }
        return text.toString();
    }

    /** The model: occultech_strobe, or occultech_strobe_ceiling when hung. */
    public static String model(boolean hung) {
        return hung ? "occultech_strobe_ceiling" : "occultech_strobe";
    }

    /** "Strobe Light (Red)". */
    public static String displayName(String light) {
        String l = light.toLowerCase(Locale.ROOT);
        return "Strobe Light (" + Character.toUpperCase(l.charAt(0)) + l.substring(1) + ")";
    }

    /** "Figure8" -> "Figure eight"; the others capitalised (for the action bar). */
    public static String programName(String program) {
        return switch (program) {
            case "figure8" -> "Figure eight";
            case "strobe" -> "Strobe flash";
            default -> Character.toUpperCase(program.charAt(0)) + program.substring(1);
        };
    }
}
