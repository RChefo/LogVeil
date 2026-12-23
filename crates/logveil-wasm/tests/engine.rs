use logveil_wasm::Engine;

#[test]
fn counts_describe_only_the_last_record() {
    let mut engine =
        Engine::new(r#"{"redaction":{"rules":[{"field":"drop","action":{"type":"remove"}}]}}"#)
            .unwrap();
    let data = r#"{"drop":"DEMO","token":42}"#;
    let clean = engine.redact(data).unwrap();
    assert_eq!(clean, r#"{"token":"[REDACTED]"}"#);
    assert_eq!(
        (engine.input_bytes(), engine.output_bytes()),
        (data.len(), clean.len())
    );
    assert_eq!(
        (engine.matched(), engine.changed(), engine.removed()),
        (2, 2, 1)
    );
    assert_eq!(engine.redact("[]").unwrap(), "[]");
    assert_eq!(
        (engine.matched(), engine.changed(), engine.removed()),
        (0, 0, 0)
    );
}
