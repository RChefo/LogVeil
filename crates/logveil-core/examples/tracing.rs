use logveil_core::{Limits, Mode, Policy, Redactor};

fn main() -> Result<(), logveil_core::Error> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .init();
    let engine = Redactor::new(
        Policy {
            mode: Mode::Strict,
            ..Policy::default()
        },
        Limits::default(),
    )?;
    let raw = br#"{"event":"user.login","token":"DEMO","status":200}"#;
    match engine.redact_json(raw) {
        Ok(clean) => tracing::info!(event=%clean.output,"request"),
        Err(_) => tracing::warn!("event dropped"),
    }
    Ok(())
}
