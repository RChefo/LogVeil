use std::{
    fs,
    io::Write,
    process::{Command, Output, Stdio},
};
use tempfile::TempDir;

fn run(dir: &TempDir, args: &[&str], stdin: &str, code: i32) -> Output {
    // An explicit runtime path permits exercising the release binary under WSL.
    let binary = std::env::var_os("LOGVEIL_TEST_BIN")
        .unwrap_or_else(|| env!("CARGO_BIN_EXE_logveil").into());
    // A rejected config can exit before a post-spawn write reaches stdin.
    // Queue the entire small fixture before launch, then close the writer.
    assert!(
        stdin.len() <= 512,
        "use a streaming producer for larger fixtures"
    );
    let (input, mut writer) = std::io::pipe().unwrap();
    writer.write_all(stdin.as_bytes()).unwrap();
    drop(writer);
    let child = Command::new(binary)
        .current_dir(dir.path())
        .args(args)
        .stdin(input)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let result = child.wait_with_output().unwrap();
    assert_eq!(result.status.code(), Some(code), "{:?}", result.stderr);
    for stream in [&result.stdout, &result.stderr] {
        assert!(!String::from_utf8_lossy(stream).contains("DEMO_PRIVATE"));
    }
    result
}

#[test]
fn streaming_and_stats() {
    let dir = tempfile::tempdir().unwrap();
    let out = run(
        &dir,
        &["redact", "--field", "extra", "--stats"],
        "\r\n{\"extra\":\"DEMO_PRIVATE\"}\r\n{\"token\":1}",
        0,
    );
    assert_eq!(
        out.stdout,
        b"{\"extra\":\"[REDACTED]\"}\n{\"token\":\"[REDACTED]\"}\n"
    );
    assert!(String::from_utf8_lossy(&out.stderr).contains("records=2 matched=2 changed=2"));
    let out = run(
        &dir,
        &["redact"],
        "{}\n{\"token\":\"DEMO_PRIVATE\"\n{\"x\":1}",
        3,
    );
    assert_eq!(out.stdout, b"{}\n");
}

#[test]
fn files_and_init() {
    let dir = tempfile::tempdir().unwrap();
    run(&dir, &["init"], "", 0);
    run(&dir, &["init"], "", 4);
    run(&dir, &["validate-config"], "", 0);
    run(&dir, &["init", "--output", "a.json"], "", 0);
    run(&dir, &["validate-config", "--config", "a.json"], "", 0);
    let input = "{\n\"email\":\"DEMO_PRIVATE@example.invalid\"\n}";
    fs::write(dir.path().join("event.json"), input).unwrap();
    run(&dir, &["redact", "event.json", "-o", "event.json"], "", 4);
    assert_eq!(
        fs::read_to_string(dir.path().join("event.json")).unwrap(),
        input
    );
    let result = run(
        &dir,
        &["redact", "event.json", "-c", "logveil.toml", "-o", "out"],
        "",
        0,
    );
    assert!(result.stdout.is_empty());
    assert_eq!(
        fs::read_to_string(dir.path().join("out")).unwrap(),
        "{\"email\":\"[REDACTED]\"}\n"
    );
}

#[test]
fn safe_errors_and_bounds() {
    let dir = tempfile::tempdir().unwrap();
    run(&dir, &["redact", "--profile", "DEMO_PRIVATE"], "", 2);
    run(&dir, &["redact", "DEMO_PRIVATE"], "", 4);
    run(&dir, &["redact", "--profile", "custom"], "", 2);
    fs::write(dir.path().join("bad.toml"), "mode = 'DEMO_PRIVATE'").unwrap();
    run(&dir, &["validate-config", "-c", "bad.toml"], "", 2);
    fs::write(
        dir.path().join("size.json"),
        r#"{"limits":{"max_record_size":2}}"#,
    )
    .unwrap();
    let args = ["redact", "-c", "size.json"];
    run(&dir, &args, "{}\r\n", 0);
    assert!(run(&dir, &args, "{} \n", 3).stdout.is_empty());
    fs::write(dir.path().join("huge"), vec![b'x'; 4_000_000]).unwrap();
    assert!(run(&dir, &["redact", "huge"], "", 3).stdout.is_empty());
}

#[test]
fn help_and_json() {
    let dir = tempfile::tempdir().unwrap();
    assert!(!run(&dir, &["--help"], "", 0).stdout.is_empty());
    run(&dir, &["--version"], "", 0);
    run(
        &dir,
        &["redact", "-", "--format", "json"],
        "{\n\"password\":\"DEMO_PRIVATE\"\n}",
        0,
    );
    run(&dir, &["redact", "--format", "json"], "", 3);
}

#[test]
fn profile_overrides_and_config_failures_are_explicit() {
    let dir = tempfile::tempdir().unwrap();
    let event = r#"{"badge":"DEMO_PRIVATE","email":"demo@example.invalid"}"#;
    for (profile, expected) in [
        ("standard", "d***@example.invalid"),
        ("custom", "demo@example.invalid"),
    ] {
        let out = run(
            &dir,
            &[
                "redact",
                "-",
                "--profile",
                profile,
                "--field",
                "badge",
                "--output",
                profile,
                "--stats",
            ],
            event,
            0,
        );
        assert!(out.stdout.is_empty());
        let text = fs::read_to_string(dir.path().join(profile)).unwrap();
        assert_eq!(
            text,
            format!("{{\"badge\":\"[REDACTED]\",\"email\":\"{expected}\"}}\n")
        );
    }
    fs::write(dir.path().join("bad.toml"), "[privacy]\ntelemetry=true\n").unwrap();
    let reject = run(&dir, &["redact", "-c", "bad.toml"], event, 2);
    assert!(reject.stdout.is_empty());
    assert!(String::from_utf8_lossy(&reject.stderr).contains("telemetry"));
    assert!(!String::from_utf8_lossy(&reject.stderr).contains("demo@example.invalid"));
    fs::write(dir.path().join("bad.toml"), "DEMO_PRIVATE".repeat(5500)).unwrap();
    let reject = run(&dir, &["validate-config", "-c", "bad.toml"], "", 2);
    assert!(String::from_utf8_lossy(&reject.stderr).contains("65536"));
}

#[cfg(unix)]
#[test]
fn new_output_and_policy_files_are_private() {
    use std::os::unix::fs::PermissionsExt;
    let dir = tempfile::tempdir().unwrap();
    run(&dir, &["init", "--output", "policy.toml"], "", 0);
    run(
        &dir,
        &["redact", "--output", "clean.json"],
        "{\"token\":\"DEMO\"}",
        0,
    );
    for name in ["policy.toml", "clean.json"] {
        let mode = fs::metadata(dir.path().join(name))
            .unwrap()
            .permissions()
            .mode();
        assert_eq!(mode & 0o077, 0);
    }
}
