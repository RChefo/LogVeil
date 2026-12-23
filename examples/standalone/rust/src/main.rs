use logveil_core::{BatchLimits, Redactor};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let engine = Redactor::default();
    let events = [r#"{"token":"DEMO"}"#, r#"{"status":200}"#];
    let (clean, stats) = engine.redact_batch(events, BatchLimits::default())?;
    assert_eq!(clean, [r#"{"token":"[REDACTED]"}"#, events[1]]);
    assert_eq!((stats.records, stats.changed), (2, 1));
    Ok(())
}
