use logveil_core::*;
use proptest::prelude::*;
use serde_json::{Value, json};

#[test]
fn shared_cases() {
    let cases: Vec<Value> =
        serde_json::from_str(include_str!("../../../tests/cases.json")).unwrap();
    for case in cases {
        let policy: Policy = serde_json::from_value(case["options"].clone()).unwrap();
        let engine = Redactor::new(policy, Limits::default()).unwrap();
        let report = engine
            .redact_json(case["input"].to_string().as_bytes())
            .unwrap();
        assert_eq!(
            serde_json::from_str::<Value>(&report.output).unwrap(),
            case["output"]
        );
        assert_eq!(engine.redact(&case["output"]).unwrap().changed, 0);
    }
}

proptest! {
    #[test]
    fn arbitrary_text_is_stable(secret in ".{0,128}", stable in ".{0,100}", start in 0..16usize, end in 0..16usize){
        let rule=Rule{field:Some("id".into()),path:None,action:Action::Mask{keep_start:start,keep_end:end}};
        let engine=Redactor::new(Policy{rules:vec![rule],..Default::default()},Limits::default()).unwrap();
        let event=json!({"items":[{"id":secret,"TOKEN":secret,"email":secret}],"message":stable});
        let result=engine.redact(&event).unwrap().output;
        prop_assert_eq!(&result["message"],&stable);
        prop_assert_eq!(&result["items"][0]["TOKEN"],"[REDACTED]");
        prop_assert_eq!(engine.redact(&result).unwrap().changed,0);
        prop_assert_eq!(&event["items"][0]["id"],&secret);
    }

    #[test]
    fn arbitrary_bytes_never_return_a_partial_document(raw in prop::collection::vec(any::<u8>(),0..2048)){
        if let Ok(report)=Redactor::default().redact_json(&raw){
            let value:Value=serde_json::from_str(&report.output).unwrap();
            prop_assert!(value.is_object()||value.is_array());
        }
    }
}
