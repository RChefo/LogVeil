package io.github.rchefo.logveil;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.io.TempDir;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class LogVeilTest {
    private final Path binary = Path.of(System.getenv("LOGVEIL_BIN"));
    @Test void concurrentRequests() throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(6);
        try (var client = new LogVeil(binary, null, List.of("badge"), Duration.ofSeconds(5), 1048576)) {
            var tasks = new ArrayList<Future<String>>();
            for(int index=0; index<200; index++) {
                int i = index;
                tasks.add(pool.submit(() -> client.redact("{\"id\":"+i+",\"badge\":\"DEMO\",\"name\":\"مصر\"}")));
            }
            for(int i=0; i<tasks.size(); i++)
                assertEquals("{\"id\":"+i+",\"badge\":\"[REDACTED]\",\"name\":\"مصر\"}", tasks.get(i).get());
            assertEquals(200, client.stats().records());
        } finally { pool.shutdownNow(); }
    }

    @Test void rejectLossyPolicyArgument() {
        var failure = assertThrows(LogVeil.Failure.class,
            () -> new LogVeil(binary, null, List.of("badge\ud800"), Duration.ofSeconds(5), 1024));
        assertNull(failure.getCause());
        assertFalse(failure.toString().contains("badge"));
    }

    @Test void rejectionAndFraming() throws Exception {
        assertThrows(LogVeil.Failure.class, () -> new LogVeil(Path.of("relative")));
        try(var client = new LogVeil(binary)) {
            for (String bad: List.of(" ", "{}\n{}", "{}\r{}", "\ud800"))
                assertThrows(LogVeil.Failure.class, () -> client.redact(bad));
            String longLine = "{\"body\":\"" + "a".repeat(100000) + "\"}";
            assertEquals(longLine,client.redact(longLine));
            var ex=assertThrows(LogVeil.Failure.class, () -> client.redact("{\"token\":\"DEMO\""));
            assertNull(ex.getCause());
            assertFalse(ex.toString().contains("DEMO"));
            assertThrows(LogVeil.Failure.class, () -> client.redact("{}"));
        }
    }

    @Test void byteLimitLeavesPipeUsable() throws Exception {
        try (var client = new LogVeil(binary, null, List.of(), Duration.ofSeconds(10), 12)) {
            // Twelve UTF-16 units, over twelve UTF-8 bytes.
            assertThrows(LogVeil.Failure.class, () -> client.redact("{\"v\":\"عربي\"}"));
            assertEquals("{}", client.redact("{}"));
            assertEquals(new LogVeil.Stats(1, 2, 2, 1), client.stats());
        }
    }

    @Test void invalidSetupAndRejectedPolicyStayPrivate(@TempDir Path dir) throws Exception {
        var missing = dir.resolve("DEMO");
        var failure = assertThrows(LogVeil.Failure.class, () -> new LogVeil(missing));
        assertFalse(failure.toString().contains("DEMO"));
        assertNull(failure.getCause());
        assertThrows(LogVeil.Failure.class,
            () -> new LogVeil(binary, null, List.of(" "), Duration.ofSeconds(1), 1024));
        assertThrows(LogVeil.Failure.class,
            () -> new LogVeil(binary, null, List.of(), Duration.ZERO, 1024));
        var config = dir.resolve("invalid.json");
        Files.writeString(config, "{\"redaction\":{\"mode\":\"DEMO\"}}");
        var error = assertThrows(LogVeil.Failure.class,
            () -> new LogVeil(binary, config, List.of(), Duration.ofSeconds(10), 1024));
        assertFalse(error.toString().contains("DEMO"));
        assertNull(error.getCause());
    }

    @Test void warmThroughput() throws Exception {
        try(var client = new LogVeil(binary)) {
            for(int i=0; i<100; i++) client.redact("{}");
            long start = System.nanoTime();
            for(int i=0; i<10000; i++)
                assertEquals("{\"token\":\"[REDACTED]\"}",client.redact("{\"token\":\"DEMO\"}"));
            System.out.println("10000 records elapsed_ns=" + (System.nanoTime()-start));
        }
    }
}
