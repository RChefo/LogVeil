use logveil_core::Redactor;

fn main() -> Result<(), logveil_core::Error> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .init();
    let engine = Redactor::default();
    let clean = engine.redact_json(br#"{"token":"DEMO","id":1}"#)?;
    assert_eq!(clean.output, r#"{"token":"[REDACTED]","id":1}"#);
    tracing::info!(event = %clean.output, "request");
    Ok(())
}
