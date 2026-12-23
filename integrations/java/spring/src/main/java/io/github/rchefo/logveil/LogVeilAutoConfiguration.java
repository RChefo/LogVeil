package io.github.rchefo.logveil;

import java.nio.file.Path;
import java.time.Duration;
import java.util.List;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;

@AutoConfiguration
@ConditionalOnProperty(prefix="logveil", name="binary")
@EnableConfigurationProperties(LogVeilAutoConfiguration.Settings.class)
public class LogVeilAutoConfiguration {
    @ConfigurationProperties(prefix="logveil")
    public record Settings(Path binary, Path config, List<String> fields, Duration timeout, Integer maxBytes) {}

    @Bean(destroyMethod="close")
    @ConditionalOnMissingBean
    public LogVeil logVeil(Settings s) throws LogVeil.Failure {
        return new LogVeil(s.binary(), s.config(), s.fields()==null ? List.of() : s.fields(),
                s.timeout()==null ? Duration.ofSeconds(10) : s.timeout(), s.maxBytes()==null ? 1048576 : s.maxBytes());
    }
}
