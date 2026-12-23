use logveil_core::{
    Action, BatchLimits, Error, Failure, Limits, Mode, Policy, ProcessingStats, Redactor, Rule,
};
use proptest::prelude::*;
use serde_json::{Value, json};
use std::io::{self, BufReader, Read, Write};

#[test]
fn reusable_buffer_discards_partially_written_output_and_hidden_invalid_subtrees() {
    let engine = Redactor::default();
    let mut buf = Vec::new();
    let counts = engine
        .redact_into(br#"{"token":42,"safe":1}"#, &mut buf)
        .unwrap();
    assert_eq!(counts.input_bytes, 21);
    assert_eq!(counts.output_bytes, buf.len() as u64);
    assert_eq!(counts.changed, 1);
    let capacity = buf.capacity();
    for broken in [
        r#"{"password":{"x":1,"\u0078":2}}"#,
        r#"{"id":2} {"token":"DEMO"}"#,
        r#"{"safe":"DEMO","token": [1,]}"#,
        "42",
        "",
    ] {
        assert_eq!(
            engine.redact_into(broken.as_bytes(), &mut buf),
            Err(Error::InvalidJson)
        );
        assert!(buf.is_empty());
    }
    assert_eq!(
        engine.redact_into(&vec![b'x'; 1048577], &mut buf),
        Err(Error::Size)
    );
    assert!(buf.is_empty());
    engine.redact_into(b"{}", &mut buf).unwrap();
    assert_eq!(buf, b"{}");
    assert!(buf.capacity() >= capacity);
}

#[test]
fn wide_maps_promote_duplicate_tracking_and_preserve_order() {
    let fields = (0..1024)
        .map(|i| format!(r#""key{i}":{i}"#))
        .collect::<Vec<_>>()
        .join(",");
    let unique = format!("{{{fields}}}");
    assert_eq!(
        Redactor::default()
            .redact_json(unique.as_bytes())
            .unwrap()
            .output,
        unique
    );
    for n in [0, 8, 992] {
        let bad = format!(r#"{{{fields},"\u006bey{n}":2}}"#);
        assert_eq!(
            Redactor::default().redact_json(bad.as_bytes()).unwrap_err(),
            Error::InvalidJson
        );
    }
}

#[test]
fn batch_limits_and_counts() {
    let engine = Redactor::default();
    let rows = [r#"{"token":"DEMO"}"#, r#"{"safe":1}"#];
    let (clean, counts) = engine.redact_batch(rows, BatchLimits::default()).unwrap();
    assert_eq!(counts.records, 2);
    assert_eq!(counts.matched, 1);
    assert_eq!(
        counts.output_bytes,
        clean.iter().map(|s| s.len() as u64).sum::<u64>()
    );
    assert!(!format!("{counts:?}").contains("DEMO"));
    for limits in [
        BatchLimits {
            max_records: 1,
            max_bytes: 1000,
        },
        BatchLimits {
            max_records: 10,
            max_bytes: 30,
        },
    ] {
        let err = engine.redact_batch(rows, limits).unwrap_err();
        assert_eq!(err.kind, Failure::BatchLimit);
        assert_eq!(err.record, 2);
    }
    let err = engine
        .redact_batch([rows[0], "DEMO"], BatchLimits::default())
        .unwrap_err();
    assert_eq!(err.kind, Failure::Record(Error::InvalidJson));
    assert!(!format!("{err} {err:?}").contains("DEMO"));
    for limits in [
        BatchLimits {
            max_records: 0,
            max_bytes: 4,
        },
        BatchLimits {
            max_records: 65537,
            max_bytes: 4,
        },
        BatchLimits {
            max_records: 10,
            max_bytes: 268435457,
        },
    ] {
        let invalid = std::iter::from_fn(|| -> Option<&str> { panic!("unexpected read") });
        let error = engine.redact_batch(invalid, limits).unwrap_err();
        assert_eq!(error.to_string(), "Record 1: batch limit exceeded");
    }
    let mut large = ProcessingStats {
        records: u64::MAX,
        ..Default::default()
    };
    large.merge(counts);
    assert_eq!(large.records, u64::MAX);
}

#[test]
fn partial_io_and_flush_failures_are_sanitized() {
    struct Fail(bool);
    impl Read for Fail {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            Err(io::Error::other("DEMO"))
        }
    }
    impl Write for Fail {
        fn write(&mut self, b: &[u8]) -> io::Result<usize> {
            Ok(if self.0 { 0 } else { b.len().min(2) })
        }
        fn flush(&mut self) -> io::Result<()> {
            Err(io::Error::other("DEMO"))
        }
    }
    let engine = Redactor::default();
    let data = &b"{}\r\n\n{\"token\":\"DEMO\"}"[..];
    for error in [
        engine.redact_ndjson(BufReader::new(Fail(true)), io::sink(), false),
        engine.redact_ndjson(data, Fail(true), true),
        engine.redact_ndjson(data, Fail(false), true),
        engine.redact_ndjson(data, Fail(false), false),
    ] {
        let e = error.unwrap_err();
        assert_eq!(e.kind, Failure::Io);
        assert!(!format!("{e:?} {e}").contains("DEMO"));
    }
    let mut destination = Vec::new();
    let error = engine
        .redact_ndjson(
            &b"{}\n\n{\"token\":\"DEMO\"}\nBAD\n{}"[..],
            &mut destination,
            true,
        )
        .unwrap_err();
    assert_eq!(error.record, 4);
    assert_eq!(destination, b"{}\n{\"token\":\"[REDACTED]\"}\n");
}

#[test]
fn deep_maps_and_many_rules() {
    let mut rules: Vec<Rule> = (0..255)
        .map(|i| Rule {
            field: None,
            path: Some(format!("items.*.field{i}")),
            action: Action::Redact {},
        })
        .collect();
    rules.push(Rule {
        path: Some("items.0.secret".into()),
        field: None,
        action: Action::Remove {},
    });
    let engine = Redactor::new(
        Policy {
            rules,
            mode: Mode::Custom,
            ..Default::default()
        },
        Limits {
            max_depth: 96,
            ..Default::default()
        },
    )
    .unwrap();
    let raw = br#"{"items":[{"field254":4,"secret":{"inner":1}},{"secret":true}]}"#;
    assert_eq!(
        engine.redact_json(raw).unwrap().output,
        r#"{"items":[{"field254":"[REDACTED]"},{"secret":true}]}"#
    );
    let deep = format!("{}0{}", r#"{"key":"#.repeat(96), "}".repeat(96));
    assert_eq!(engine.redact_json(deep.as_bytes()).unwrap().output, deep);
    let too_deep = format!("[{deep}]");
    assert_eq!(
        engine.redact_json(too_deep.as_bytes()).unwrap_err(),
        Error::Depth
    );
}

#[test]
fn concurrent_streams_have_independent_counts() {
    let engine = Redactor::default();
    std::thread::scope(|s| {
        for worker in 1..=8 {
            let engine = &engine;
            s.spawn(move || {
                let n = worker * 1024;
                let input = "{\"password\":\"DEMO\"}\n".repeat(n);
                let mut sink = Vec::new();
                let stats = engine
                    .redact_ndjson(input.as_bytes(), &mut sink, false)
                    .unwrap();
                assert_eq!(stats.changed, n as u64);
                assert_eq!(sink, b"{\"password\":\"[REDACTED]\"}\n".repeat(n));
            });
        }
    })
}

fn values() -> impl Strategy<Value = Value> {
    let leaf = prop_oneof![
        Just(Value::Null),
        any::<i64>().prop_map(Value::from),
        any::<u64>().prop_map(Value::from),
        (-1.0e20..1.0e20f64).prop_map(Value::from),
        any::<bool>().prop_map(Value::from),
        ".{0,20}".prop_map(Value::from)
    ];
    leaf.prop_recursive(5, 80, 8, |inner| {
        prop_oneof![
            prop::collection::vec(inner.clone(), 0..7).prop_map(Value::Array),
            prop::collection::btree_map(
                prop_oneof!["[a-z]{1,8}", "API_KEY", "email", "رقم", "secret", "name"],
                inner,
                0..6
            )
            .prop_map(|map| Value::Object(map.into_iter().collect()))
        ]
    })
}

proptest! {
    #[test]
    fn visitor_matches_value_engine(v in values(),s in ".{1,35}"){
        let p=serde_json::from_value(json!({"rules":[
            {"field":"رقم","action":{"type":"mask","keep_start":2,"keep_end":1}},
            {"path":"data.*.secret","action":{"type":"remove"}},
            {"field":"name","action":{"type":"replace","value":"fixed"}}
        ]})).unwrap();
        let engine=Redactor::new(p,Limits::default()).unwrap();
        let value=json!({"data":[v,{"secret":s,"name":s,"password":s,"رقم":s}],"email":s});
        let owned=engine.redact(&value).unwrap();
        let report=engine.redact_json(value.to_string().as_bytes()).unwrap();
        prop_assert_eq!(owned.output.to_string(),report.output.as_str());
        prop_assert_eq!((owned.matched,owned.changed,owned.removed),(report.matched,report.changed,report.removed));
        prop_assert_eq!(engine.redact_json(report.output.as_bytes()).unwrap().changed,0);
    }
}

#[test]
fn invalid_paths_and_accumulated_expansion_never_return_a_partial_event() {
    for paths in [
        vec!["a.*".to_owned()],
        vec!["a.b.c".to_owned()],
        vec!["a.b".into(), "A.B".into()],
        vec!["a".repeat(1025)],
    ] {
        let rules = paths
            .into_iter()
            .map(|path| Rule {
                path: Some(path),
                field: None,
                action: Action::Redact {},
            })
            .collect();
        let policy = Policy {
            rules,
            ..Default::default()
        };
        assert!(matches!(
            Redactor::new(
                policy,
                Limits {
                    max_depth: 2,
                    ..Default::default()
                }
            ),
            Err(Error::Selector)
        ));
    }
    let engine = Redactor::new(
        Policy {
            replacement: "\\".repeat(256),
            ..Default::default()
        },
        Limits {
            max_record_size: 512,
            ..Default::default()
        },
    )
    .unwrap();
    let data = json!(vec![json!({"token":"DEMO"}); 9]);
    let mut out = Vec::new();
    assert_eq!(
        engine.redact_into(data.to_string().as_bytes(), &mut out),
        Err(Error::Output)
    );
    assert!(out.is_empty());
    assert_eq!(engine.redact(&data).unwrap_err(), Error::Output);
}
