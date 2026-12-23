use logveil_core::{Error, Limits, Policy, Redactor};
use serde_json::json;

#[test]
fn budget_rejects_expansion_instead_of_returning_raw_data() {
    let p = Policy {
        replacement: "x".repeat(256),
        ..Policy::default()
    };
    let engine = Redactor::new(
        p,
        Limits {
            max_record_size: 1024,
            ..Limits::default()
        },
    )
    .unwrap();
    let event = json!(vec![json!({"token":"DEMO_PRIVATE"}); 30]);
    let err = engine
        .redact_json(event.to_string().as_bytes())
        .unwrap_err();
    assert_eq!(err, Error::Output);
    assert_eq!(engine.redact(&event).unwrap_err(), Error::Output);
    assert!(!format!("{err} {err:?}").contains("DEMO_PRIVATE"));
}

#[test]
fn escaped_keys_and_irregular_case() {
    let engine = Redactor::default();
    let input=br#"{"p\u0061ssword":"DEMO","A P_I-kEy":1,"X_FORWARDED_FOR":"192.0.2.1","safe":18446744073709551615}"#;
    let report = engine.redact_json(input).unwrap();
    assert_eq!(report.changed, 3);
    assert_eq!(
        report.output,
        r#"{"password":"[REDACTED]","A P_I-kEy":"[REDACTED]","X_FORWARDED_FOR":"[REDACTED]","safe":18446744073709551615}"#
    );
}

#[test]
fn email_edge_cases_and_unicode_mask() {
    let engine = Redactor::default();
    for invalid in [
        "",
        "a@example.invalid",
        "demo@",
        "demo@@example.invalid",
        "no separator",
        "@invalid",
    ] {
        assert_eq!(
            engine.redact(&json!({"email":invalid})).unwrap().output["email"],
            "[REDACTED]"
        );
    }
    let result = engine
        .redact(&json!({"email":"تجربة@example.invalid"}))
        .unwrap();
    assert_eq!(result.output["email"], "ت***@example.invalid");
    assert_eq!(engine.redact(&result.output).unwrap().changed, 0);
}

#[test]
fn fixed_rule_and_depth_ceiling() {
    let p = Policy {
        fields: vec!["a".into(); 257],
        ..Policy::default()
    };
    assert!(matches!(
        Redactor::new(p, Limits::default()),
        Err(Error::Rules)
    ));
    let engine = Redactor::new(
        Policy::default(),
        Limits {
            max_depth: 96,
            ..Limits::default()
        },
    )
    .unwrap();
    let valid = format!("{}{}", "[".repeat(96), "]".repeat(96));
    assert_eq!(engine.redact_json(valid.as_bytes()).unwrap().output, valid);
}
