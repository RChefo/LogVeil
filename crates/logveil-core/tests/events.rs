use logveil_core::*;
use serde_json::{Value, json};

fn policy(input: Value) -> Redactor {
    Redactor::new(serde_json::from_value(input).unwrap(), Limits::default()).unwrap()
}

#[test]
fn example_and_debug() {
    let event = json!({"username":"RChefo","email":"demo@example.invalid","password":"DEMO_PASSWORD","authorization":"DEMO_TOKEN","status":200});
    let before = event.clone();
    let report = Redactor::default().redact(&event).unwrap();
    assert_eq!(before, event);
    assert_eq!(
        report.output,
        json!({"username":"RChefo","email":"d***@example.invalid","password":"[REDACTED]","authorization":"[REDACTED]","status":200})
    );
    assert_eq!(report.changed, 3);
    assert!(!format!("{report:?}").contains("RChefo"));
}

#[test]
fn strict_categories() {
    let redactor = policy(json!({"mode":"strict"}));
    for field in [
        "passWord",
        "API_KEY",
        "Authorization",
        "Access-Token",
        "refreshToken",
        "JWT",
        "sessionId",
        "Cookie",
        "Set-Cookie",
        "email",
        "phoneNumber",
        "national_id",
        "ipAddress",
        "CardNumber",
        "DB_CONNECTION_STRING",
        "privateKey",
        "X-API-KEY",
    ] {
        for raw in [
            json!(null),
            json!("DEMO"),
            json!(["DEMO"]),
            json!({"nested":true}),
            json!(4),
        ] {
            let value = json!({field:raw});
            assert_eq!(
                redactor.redact(&value).unwrap().output[field],
                "[REDACTED]",
                "{field}"
            );
        }
    }
}

#[test]
fn paths_unicode_and_explicit_environment() {
    let engine = policy(json!({"rules":[
        {"path":"users.*.اسم","action":{"type":"mask","keep_start":1,"keep_end":1}},
        {"path":"env.DEMO_SECRET","action":{"type":"remove"}},
        {"field":"ключ","action":{"type":"replace","value":"hidden"}}
    ]}));
    let event = json!({"users":[{"اسم":"جميلة"},{"اسم":"أب"}],"env":{"DEMO_SECRET":"DEMO","SAFE":1},"КЛЮЧ":1,"اسم":"مرحبا"});
    let result = engine.redact(&event).unwrap();
    assert_eq!(result.removed, 1);
    assert_eq!(
        result.output,
        json!({"users":[{"اسم":"ج***ة"},{"اسم":"***"}],"env":{"SAFE":1},"КЛЮЧ":"hidden","اسم":"مرحبا"})
    );
    assert_eq!(engine.redact(&result.output).unwrap().changed, 0);
}

#[test]
fn reject_ambiguous_or_unsupported_records() {
    for raw in [
        r#"{"k":1,"\u006b":2}"#,
        r#"{"password":"DEMO""#,
        "1",
        "null",
        "{}{}",
        "\"DEMO\"",
        "",
    ] {
        let err = Redactor::default().redact_json(raw.as_bytes()).unwrap_err();
        assert_eq!(err, Error::InvalidJson);
        assert!(!format!("{err:?} {err}").contains("DEMO"));
    }
    assert!(Redactor::default().redact_json(&[255]).is_err());
}

#[test]
fn limits_apply_even_inside_matched_containers() {
    let engine = Redactor::new(
        Policy::default(),
        Limits {
            max_depth: 2,
            max_record_size: 32,
        },
    )
    .unwrap();
    assert_eq!(
        engine.redact(&json!({"token":[{}]})).unwrap_err(),
        Error::Depth
    );
    assert!(engine.redact_json(br#"{"token":[]}"#).is_ok());
    assert_eq!(engine.redact_json(&[b' '; 33]).unwrap_err(), Error::Size);
    assert_eq!(
        engine.redact(&json!({"x":"a".repeat(40)})).unwrap_err(),
        Error::Size
    );
}

#[test]
fn large_and_deep() {
    let record = format!(r#"{{"token":"{}"}}"#, "x".repeat(1_000_000));
    let engine = Redactor::default();
    assert_eq!(
        engine.redact_json(record.as_bytes()).unwrap().output,
        r#"{"token":"[REDACTED]"}"#
    );
    assert!(engine.redact_json("[".repeat(1024).as_bytes()).is_err());
    let over = format!("{}{}", "[".repeat(65), "]".repeat(65));
    assert_eq!(
        engine.redact_json(over.as_bytes()).unwrap_err(),
        Error::Depth
    );
}

#[test]
fn shared_thread_safety() {
    let engine = Redactor::default();
    std::thread::scope(|s| {
        for _ in 0..8 {
            s.spawn(|| assert_eq!(engine.redact_json(br#"{"token":1}"#).unwrap().changed, 1));
        }
    })
}

#[test]
fn policy_precedence_and_array_index() {
    let engine = policy(
        json!({"mode":"custom","fields":["key"],"rules":[{"path":"0.key","action":{"type":"remove"}},{"path":"*.key","action":{"type":"replace","value":"-"} }]}),
    );
    assert_eq!(
        engine
            .redact(&json!([{"key":1,"ip":"local"},{"key":2}]))
            .unwrap()
            .output,
        json!([{"ip":"local"},{"key":"-"}])
    );
}
