package io.github.amitelia.occultech.core;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

/**
 * Only {@code platform/sfcore} talks to SlimeFunCore; the old Slimefun API (slimefun4, CS-CoreLib) is gone for good.
 * Everything else goes through {@code platform} (OcItem, OcBlocks, OcMenu, Platform.slimefun()).
 */
class PlatformBoundaryTest {

    private static final Path SOURCES = Path.of("src/main/java");
    private static final String SFCORE = "io/github/amitelia/occultech/platform/sfcore/".replace('/', java.io.File.separatorChar);

    @Test
    void slimefunStaysBehindThePlatform() throws IOException {
        List<String> hits = new ArrayList<>();
        try (Stream<Path> files = Files.walk(SOURCES)) {
            for (Path file : files.filter(p -> p.toString().endsWith(".java")).toList()) {
                boolean bridge = file.toString().contains(SFCORE);
                List<String> lines = Files.readAllLines(file, StandardCharsets.UTF_8);
                for (int i = 0; i < lines.size(); i++) {
                    String line = lines.get(i);
                    boolean legacy = line.contains("io.github.thebusybiscuit") || line.contains("me.mrCookieSlime");
                    boolean core = line.contains("dev.mrtroxy.slimefuncore");
                    if (legacy || (core && !bridge)) {
                        hits.add(SOURCES.relativize(file) + ":" + (i + 1) + "  " + line.strip());
                    }
                }
            }
        }
        assertTrue(hits.isEmpty(), "Slimefun outside platform/sfcore:\n" + String.join("\n", hits));
    }
}
