import io.github.rchefo.logveil.LogVeil;
import java.nio.file.Path;

class Example {
    public static void main(String[] args) throws Exception {
        try (var client = new LogVeil(Path.of(System.getenv("LOGVEIL_BIN")))) {
            System.out.println(client.redact("{\"token\":\"DEMO\",\"id\":1}"));
        }
    }
}
