package io.github.rchefo.logveil;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.*;

/** A synchronous, ordered client for one local LogVeil NDJSON process. */
public final class LogVeil implements AutoCloseable {
    public static final class Failure extends Exception {
        public Failure() { super("LogVeil processing failed", null, false, false); }
    }

    public record Stats(long records, long inputBytes, long outputBytes, long failures) {}

    private final Process process;
    private final BufferedInputStream results;
    private final OutputStream requests;
    private final int maxBytes;
    private final long timeoutMillis;
    private final ExecutorService pipe = Executors.newSingleThreadExecutor(r -> {
        Thread t = new Thread(r, "logveil-pipe");
        t.setDaemon(true);
        return t;
    });
    private boolean closed;
    private long records, inputBytes, outputBytes, failures;

    public LogVeil(Path binary) throws Failure {
        this(binary, null, List.of(), Duration.ofSeconds(10), 1 << 20);
    }

    /** An explicit configuration determines the profile. Otherwise use strict. */
    public LogVeil(Path binary, Path config, List<String> fields, Duration timeout, int maxBytes) throws Failure {
        Process child = null;
        try {
            this.timeoutMillis = timeout.toMillis();
            this.maxBytes = maxBytes;
            if (!binary.isAbsolute() || timeoutMillis < 1 || maxBytes < 1 || maxBytes > (16 << 20)
                || fields.size() > 256 || (config != null && !config.isAbsolute())) throw new Failure();
            var args = new ArrayList<>(List.of(binary.toString(), "redact", "--format", "ndjson"));
            if (config == null) args.addAll(List.of("--profile", "strict"));
            else args.addAll(List.of("--config", config.toString()));
            for (String key : fields) {
                if (key.isBlank() || !StandardCharsets.UTF_8.newEncoder().canEncode(key)) throw new Failure();
                args.addAll(List.of("--field", key));
            }
            long budget = timeout.toNanos();
            long start = System.nanoTime();
            child = launch(args, budget);
            process = child;
            requests = process.getOutputStream();
            results = new BufferedInputStream(process.getInputStream());
            // Confirm policy acceptance before exposing the client to application data.
            var probe = pipe.submit(() -> exchange(new byte[]{'{','}'}));
            long remaining = budget - (System.nanoTime() - start);
            if (remaining <= 0 || !java.util.Arrays.equals(
                    probe.get(remaining, TimeUnit.NANOSECONDS), new byte[]{'{','}'})) {
                throw new Failure();
            }
        } catch (Exception e) {
            if (child != null) child.destroyForcibly();
            pipe.shutdownNow();
            if (e instanceof InterruptedException) Thread.currentThread().interrupt();
            throw new Failure();
        }
    }

    // A blocked OS launch cannot be interrupted portably. If the deadline wins
    // the handoff, the launcher is responsible for terminating any late child.
    private Process launch(List<String> args, long budget)
            throws Failure, TimeoutException, InterruptedException, ExecutionException {
        var handoff = new CompletableFuture<Process>();
        pipe.execute(() -> {
            try {
                var child = new ProcessBuilder(args).redirectError(ProcessBuilder.Redirect.DISCARD).start();
                if (!handoff.complete(child)) child.destroyForcibly();
            } catch (IOException | RuntimeException e) {
                handoff.complete(null);
            }
        });
        try {
            Process child = handoff.get(budget, TimeUnit.NANOSECONDS);
            if (child == null) throw new Failure();
            return child;
        } catch (TimeoutException | InterruptedException e) {
            if (!handoff.complete(null)) {
                Process child = handoff.getNow(null);
                if (child != null) child.destroyForcibly();
            }
            throw e;
        }
    }

    /** Pass one compact JSON object or array. A failed exchange permanently closes the pipe. */
    public synchronized String redact(String json) throws Failure {
        if (closed || json == null || json.isBlank() || json.length() > maxBytes
            || json.indexOf('\r') >= 0 || json.indexOf('\n') >= 0
            || !StandardCharsets.UTF_8.newEncoder().canEncode(json)) {
            failures++;
            throw new Failure();
        }
        byte[] raw = json.getBytes(StandardCharsets.UTF_8);
        if (raw.length > maxBytes) {
            failures++;
            throw new Failure();
        }
        var response = pipe.submit(() -> exchange(raw));
        try {
            byte[] clean = response.get(timeoutMillis, TimeUnit.MILLISECONDS);
            records++;
            inputBytes += raw.length;
            outputBytes += clean.length;
            return new String(clean, StandardCharsets.UTF_8);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (ExecutionException | TimeoutException e) {
            // Neither native errors nor source data may escape the binding.
        }
        failures++;
        process.destroyForcibly();
        close();
        throw new Failure();
    }

    private byte[] exchange(byte[] raw) throws IOException, Failure {
        requests.write(raw);
        requests.write('\n');
        requests.flush();
        var out = new ByteArrayOutputStream();
        int limit = Math.max(4096, maxBytes * 4);
        for (int b; (b = results.read()) != '\n';) {
            if (b < 0 || out.size() == limit) throw new Failure();
            out.write(b);
        }
        byte[] clean = out.toByteArray();
        if (clean.length < 2 || (clean[0] != '{' && clean[0] != '[')) throw new Failure();
        return clean;
    }

    public synchronized Stats stats() { return new Stats(records, inputBytes, outputBytes, failures); }

    @Override public synchronized void close() {
        if (closed) return;
        closed = true;
        pipe.shutdownNow();
        try {
            requests.close();
            if (!process.waitFor(timeoutMillis, TimeUnit.MILLISECONDS)) process.destroyForcibly();
        } catch (InterruptedException e) {
            process.destroyForcibly();
            Thread.currentThread().interrupt();
        } catch (IOException e) {
            process.destroyForcibly();
        } finally {
            try { results.close(); } catch (IOException ignored) { /* Worker is closed. */ }
        }
    }
}
