import io.github.rchefo.logveil.LogVeil;
import java.nio.file.Path;
import java.time.Duration;
import java.util.List;

public class Lifecycle {
    private static void require(boolean condition) {
        if (!condition) throw new AssertionError("Lifecycle assertion failed");
    }

    public static void main(String[] args) throws Exception {
        if (args.length > 0) {
            try (var client = new LogVeil(Path.of(System.getenv("LOGVEIL_BIN")))) {
                require(client.stats().records()==0);
                if (args[0].equals("probe")) {
                    for (int i = 0; i < 2; i++) {
                        require(client.redact("{\"token\":\"DEMO\"}").equals("{\"token\":\"[REDACTED]\"}"));
                    }
                    require(client.stats().records()==2);
                    return;
                }
                System.out.print("ready\n");
                System.out.flush();
                Thread.sleep(30000);
            }
            return;
        }
        Path binary = Path.of(System.getenv("LOGVEIL_TEST_WORKER"));
        String raw = "{\"token\":\"DEMO\"}";
        for (String mode : List.of("startup","badprobe","gone","exchange","partial","shutdown")) {
            long start = System.nanoTime();
            try (var client = new LogVeil(binary, null, List.of(mode), Duration.ofSeconds(2), 1024)) {
                require(!mode.equals("startup") && !mode.equals("badprobe"));
                require(client.stats().records()==0);
                if (!mode.equals("shutdown")) {
                    try {
                        client.redact(raw);
                        throw new AssertionError("Unexpected response");
                    } catch (LogVeil.Failure e) {
                        require(e.getCause()==null && !e.toString().contains("DEMO"));
                        require(client.stats().failures()==1);
                    }
                    try {
                        client.redact(raw);
                        throw new AssertionError("Closed pipe reused");
                    } catch (LogVeil.Failure e) {
                        require(client.stats().failures()==2);
                    }
                }
            } catch (LogVeil.Failure e) {
                require(mode.equals("startup") || mode.equals("badprobe"));
                require(e.getCause()==null && !e.toString().contains("DEMO"));
            }
            require(System.nanoTime()-start < 9_000_000_000L);
        }
        try (var restored = new LogVeil(Path.of(System.getenv("LOGVEIL_BIN")))) {
            require(restored.redact(raw).equals("{\"token\":\"[REDACTED]\"}"));
            require(restored.stats().records()==1);
        }
    }
}
