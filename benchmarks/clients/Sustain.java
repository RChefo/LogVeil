import io.github.rchefo.logveil.LogVeil;
import java.nio.file.Path;
import java.util.ArrayList;

// Time one persistent Java client against a synthetic stream.
public final class Sustain {
    public static void main(String[] args) throws Exception {
        long limit = Long.parseLong(args[0]) * 1_000_000_000L;
        try (var client = new LogVeil(Path.of(System.getenv("LOGVEIL_BIN")))) {
            String[] payload = new String[128], expected = new String[128];
            for (int i = 0; i < 128; i++) {
                payload[i] = "{\"id\":" + i + ",\"name\":\"القاهرة\",\"token\":\"DEMO\"}";
                expected[i] = payload[i].replace("DEMO", "[REDACTED]");
            }
            long start = System.nanoTime(), last = start, records = 0;
            var samples = new ArrayList<Long>();
            while (true) {
                long stamp = System.nanoTime();
                for (int i = 0; i < 128; i++) {
                    if (!client.redact(payload[i]).equals(expected[i])) throw new AssertionError("exchange");
                    records++;
                }
                samples.add((System.nanoTime()-stamp)/1000);
                long now = System.nanoTime();
                if (now-last >= 10_000_000_000L || now-start >= limit) {
                    var counts = client.stats();
                    if (counts.records()!=records || counts.failures()!=0) throw new AssertionError("statistics");
                    samples.sort(null);
                    int size=samples.size();
                    System.out.println((now-start)/1_000_000 + "," + records + ",0," +
                        samples.get(size/2) + "," + samples.get(size*95/100) + "," + samples.get(size*99/100));
                    samples.clear();
                    last=now;
                    if (now-start >= limit) break;
                }
            }
        }
    }
}
