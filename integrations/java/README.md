# Java and Spring Boot

Use a JDK 17+ and Maven. Set `LOGVEIL_BIN` to the absolute path of the matching local release CLI. From the repository root run `cargo build --release --locked -p logveil-cli` first. Use `$env:LOGVEIL_BIN=(Resolve-Path target/release/logveil.exe).Path` in PowerShell or `export LOGVEIL_BIN="$PWD/target/release/logveil"` on Linux.

Run the following from the directory containing the parent POM. The client only requires the JDK at runtime. The Spring module targets Boot 4.1.4. Maven resolves build, test and Spring dependencies. Use the bundled JARs or build from source. No Maven Central entry is required.

```sh
mvn -B -ntp verify
java -cp client/target/logveil-client-0.1.0-rc.4.jar Example.java
```

Run `mvn install` here to install the reactor into a local Maven repository. Use group `io.github.rchefo` and version `0.1.0-rc.4`. Choose `logveil-client` or `logveil-spring-boot`. The local release archive also includes both prebuilt JARs under `lib/`. Run `java -cp lib/logveil-client-0.1.0-rc.4.jar Example.java` there. Spring dependencies must be resolved separately.

## Java

[Example.java](Example.java) demonstrates try-with-resources. One synchronized `LogVeil` client owns a persistent Rust process. Its default constructor takes an absolute binary path, uses strict mode and admits compact UTF-8 JSON objects or arrays up to 1 MiB. The full constructor also accepts a policy path, fields, a positive timeout and a maximum input size up to 16 MiB. A supplied policy controls the profile. Field names passed as arguments may be visible to other local processes.

Call `redact(String)` before emitting the event and `stats()` for counters. The ten-second default exchange timeout starts after admission. A transport failure, timeout or invalid record may close the client. Drop the event on `LogVeil.Failure`. Do not forward the original exception or source. Close the client when replacing its policy. A trusted executable and trusted configuration are essential. Field matching leaves unknown keys and free text visible.

## Spring Boot

The starter registers a managed client when `logveil.binary` is present and a custom client bean is absent. Set absolute paths in application.properties and inject `io.github.rchefo.logveil.LogVeil` into the service that prepares a structured event. The application must call `redact` before passing the result to its logger. Other appenders are unaffected.

```properties
logveil.binary=/opt/logveil/logveil
logveil.config=/opt/logveil/presets/web.json
logveil.fields=badge,internal_id
logveil.timeout=5s
logveil.max-bytes=1048576
```

[The context test](spring/src/test/java/io/github/rchefo/logveil/StarterTest.java) runs a minimal application, loads a real policy, redacts an event and verifies cleanup at shutdown. The constructor waits for an empty-object readiness exchange under the configured deadline. Invalid policy, unexpected response or timeout fails construction. The probe is excluded from statistics. Run `logveil validate-config --config FILE` before deployment.
