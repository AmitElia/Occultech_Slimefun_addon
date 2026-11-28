package io.github.amitelia.occultech.core;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

/**
 * Folia has no main thread and no synchronous entity teleport: all scheduling and teleporting goes through
 * {@link Tasks}. This scans the sources so a stray Bukkit scheduler call can't slip back in.
 */
class FoliaSafetyTest {

    private static final Path SOURCES = Path.of("src/main/java");
    private static final Path TASKS = Path.of("src/main/java/io/github/amitelia/occultech/core/Tasks.java");

    private static final Pattern BANNED = Pattern.compile(
        "Bukkit\\s*\\.\\s*getScheduler\\(\\)"
            + "|getServer\\(\\)\\s*\\.\\s*getScheduler\\(\\)"
            + "|\\bBukkitRunnable\\b|\\bBukkitTask\\b|\\bBukkitScheduler\\b"
            + "|(?<!Tasks)\\.teleport\\(");

    @Test
    void noBukkitSchedulerOrSyncTeleportOutsideTasks() throws IOException {
        List<String> hits = new ArrayList<>();
        try (Stream<Path> files = Files.walk(SOURCES)) {
            for (Path file : files.filter(p -> p.toString().endsWith(".java")).toList()) {
                if (file.normalize().equals(TASKS.normalize())) {
                    continue;
                }
                List<String> lines = Files.readAllLines(file, StandardCharsets.UTF_8);
                for (int i = 0; i < lines.size(); i++) {
                    String line = lines.get(i);
                    String code = line.strip();
                    if (code.startsWith("//") || code.startsWith("*") || code.startsWith("/*")) {
                        continue;
                    }
                    if (BANNED.matcher(line).find()) {
                        hits.add(SOURCES.relativize(file) + ":" + (i + 1) + "  " + code);
                    }
                }
            }
        }
        assertTrue(hits.isEmpty(), "Use core/Tasks instead (Folia):\n" + String.join("\n", hits));
    }
}
