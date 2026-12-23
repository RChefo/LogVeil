use logveil_config::Config;
use serde_json::{Value, json};

#[test]
fn every_preset_extends_strict_and_handles_nested_events() {
    let mut count = 0;
    for raw in [
        include_bytes!("../../../presets/authentication.json").as_slice(),
        include_bytes!("../../../presets/cloud-native.json").as_slice(),
        include_bytes!("../../../presets/development.json").as_slice(),
        include_bytes!("../../../presets/discord.json").as_slice(),
        include_bytes!("../../../presets/ecommerce.json").as_slice(),
        include_bytes!("../../../presets/finance.json").as_slice(),
        include_bytes!("../../../presets/healthcare.json").as_slice(),
        include_bytes!("../../../presets/rest-api.json").as_slice(),
        include_bytes!("../../../presets/strict-privacy.json").as_slice(),
        include_bytes!("../../../presets/web.json").as_slice(),
    ] {
        let doc: Value = serde_json::from_slice(raw).unwrap();
        assert_eq!(doc["redaction"]["mode"], "strict");
        let policy = Config::from_json(raw).unwrap().compile().unwrap();
        let mut event = json!({"status":200,"email":"demo@example.invalid"});
        let fields = doc["redaction"]["fields"].as_array().unwrap();
        assert!(!fields.is_empty());
        for k in fields {
            event[k.as_str().unwrap().to_uppercase()] = json!({"value":"DEMO"});
        }
        let result = policy
            .redact_json(json!([event]).to_string().as_bytes())
            .unwrap();
        assert_eq!(result.changed, fields.len() + 1);
        assert!(!result.output.contains("DEMO") && !result.output.contains("example.invalid"));
        assert!(result.output.contains(r#""status":200"#));
        assert_eq!(
            policy
                .redact_json(result.output.as_bytes())
                .unwrap()
                .changed,
            0
        );
        count += 1
    }
    assert_eq!(count, 10)
}
