package io.github.rchefo.logveil;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.autoconfigure.EnableAutoConfiguration;
import org.springframework.boot.Banner;
import org.springframework.context.annotation.Configuration;
import static org.junit.jupiter.api.Assertions.*;

class StarterTest {
    @Configuration(proxyBeanMethods=false)
    @EnableAutoConfiguration
    static class Application {}

    @Test void defaultsAndExplicitLimit() throws Exception {
        var app = new SpringApplication(Application.class);
        app.setWebApplicationType(WebApplicationType.NONE);
        app.setBannerMode(Banner.Mode.OFF);
        try (var ctx = app.run("--logveil.binary=" + System.getenv("LOGVEIL_BIN"), "--logveil.max-bytes=32")) {
            var client = ctx.getBean(LogVeil.class);
            assertThrows(LogVeil.Failure.class,
                () -> client.redact("{\"value\":\"" + "x".repeat(32) + "\"}"));
            assertEquals("{\"email\":\"[REDACTED]\"}",
                client.redact("{\"email\":\"a@example.invalid\"}"));
        }
    }

    @Test void bootContext(@TempDir Path dir) throws Exception {
        var config=dir.resolve("policy.json");
        Files.writeString(config,"{\"redaction\":{\"mode\":\"strict\",\"fields\":[\"patient\"]}}");
        var app = new SpringApplication(Application.class);
        app.setWebApplicationType(WebApplicationType.NONE);
        app.setBannerMode(Banner.Mode.OFF);
        LogVeil client;
        try (var ctx=app.run("--logveil.binary="+System.getenv("LOGVEIL_BIN"),
                "--logveil.config="+config,"--logveil.fields=badge","--logveil.timeout=5s")) {
            client=ctx.getBean(LogVeil.class);
            assertEquals("{\"patient\":\"[REDACTED]\",\"badge\":\"[REDACTED]\"}",
                client.redact("{\"patient\":\"DEMO\",\"badge\":42}"));
        }
        assertThrows(LogVeil.Failure.class, () -> client.redact("{}"));
    }
}
