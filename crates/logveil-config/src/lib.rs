//! File settings and binding-safe JSON. Keep parser detail private.
use logveil_core::{Limits, Policy, Redactor};
use serde::Deserialize;
use std::fmt;

pub const CONFIG_BYTES: usize = 65_536;
pub const TEMPLATE: &str = r#"[redaction]
enabled = true
mode = "strict"
replacement = "[REDACTED]"
fields = []

# Add a rule for an explicitly sensitive environment variable.
# [[redaction.rules]]
# path = "env.DEMO_SECRET"
# action = { type = "remove" }

[limits]
max_depth = 64
max_record_size = 1048576

[privacy]
telemetry = false
"#;

#[derive(Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Config {
    #[serde(deserialize_with = "logveil_core::named_object")]
    pub redaction: Policy,
    #[serde(deserialize_with = "logveil_core::named_object")]
    pub limits: Limits,
    #[serde(deserialize_with = "logveil_core::named_object")]
    pub privacy: Privacy,
}

#[derive(Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Privacy {
    pub telemetry: bool,
}

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Syntax,
    Size,
    Telemetry,
    Policy(logveil_core::Error),
}
impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Size => f.write_str("configuration exceeds 65536 bytes"),
            Self::Syntax => f.write_str("invalid configuration syntax, type or unknown option"),
            Self::Telemetry => f.write_str("telemetry is unsupported"),
            Self::Policy(e) => e.fmt(f),
        }
    }
}
impl std::error::Error for Error {}

impl Config {
    /// Parse first, then call compile to validate policy and privacy settings.
    pub fn from_json(bytes: &[u8]) -> Result<Self, Error> {
        if bytes.len() > CONFIG_BYTES {
            return Err(Error::Size);
        }
        if bytes.iter().find(|c| !c.is_ascii_whitespace()) != Some(&b'{') {
            return Err(Error::Syntax);
        }
        serde_json::from_slice(bytes).map_err(|_| Error::Syntax)
    }

    #[cfg(feature = "toml")]
    pub fn from_toml(bytes: &[u8]) -> Result<Self, Error> {
        if bytes.len() > CONFIG_BYTES {
            return Err(Error::Size);
        }
        toml::from_str(std::str::from_utf8(bytes).map_err(|_| Error::Syntax)?)
            .map_err(|_| Error::Syntax)
    }

    pub fn compile(self) -> Result<Redactor, Error> {
        if self.privacy.telemetry {
            return Err(Error::Telemetry);
        }
        Redactor::new(self.redaction, self.limits).map_err(Error::Policy)
    }
}

#[cfg(all(test, feature = "toml"))]
mod tests {
    use super::*;
    #[test]
    fn positional_sections_are_rejected() {
        for raw in [
            r#"{"redaction":[]}"#,
            r#"{"privacy":[true]}"#,
            r#"{"limits":[1,50]}"#,
            r#"{"redaction":{"rules":[[null,"id",{"type":"remove"}]]}}"#,
        ] {
            assert_eq!(Config::from_json(raw.as_bytes()).err(), Some(Error::Syntax));
        }
        for raw in ["redaction=[]", "limits=[1,50]", "privacy=[]"] {
            assert_eq!(Config::from_toml(raw.as_bytes()).err(), Some(Error::Syntax));
        }
    }

    #[test]
    fn template_and_json_agree() {
        let toml = Config::from_toml(TEMPLATE.as_bytes())
            .unwrap()
            .compile()
            .unwrap();
        let json = Config::from_json(br#"{"redaction":{"mode":"strict"}}"#)
            .unwrap()
            .compile()
            .unwrap();
        let raw = br#"{"email":"demo@example.invalid"}"#;
        assert_eq!(
            toml.redact_json(raw).unwrap().output,
            json.redact_json(raw).unwrap().output
        );
    }
    #[test]
    fn policy_failures() {
        for raw in [
            r#"{"privacy":{"telemetry":true}}"#,
            r#"{"redaction":{"enabled":false}}"#,
            r#"{"limits":{"max_record_size":0}}"#,
            r#"{"limits":{"max_depth":97}}"#,
            r#"{"redaction":{"mode":"custom"}}"#,
            r#"{"redaction":{"replacement":""}}"#,
            r#"{"redaction":{"rules":[{"field":"x","path":"y","action":{"type":"remove"}}]}}"#,
            r#"{"redaction":{"rules":[{"path":"a..b","action":{"type":"remove"}}]}}"#,
            r#"{"redaction":{"rules":[{"field":"x","action":{"type":"mask","keep_start":128,"keep_end":3}}]}}"#,
            r#"{"redaction":{"rules":[{"field":"x","action":{"type":"remove"}},{"field":"X","action":{"type":"redact"}}]}}"#,
        ] {
            assert!(
                Config::from_json(raw.as_bytes())
                    .unwrap()
                    .compile()
                    .is_err()
            );
        }
    }
    #[test]
    fn syntax_is_sanitized() {
        for bad in [
            "DEMO=1",
            "[DEMO",
            r#"{"DEMO":0}"#,
            "null",
            "[]",
            r#"{"redaction":{"mode":"DEMO"}}"#,
        ] {
            let err = Config::from_json(bad.as_bytes()).err().unwrap();
            assert!(!format!("{err} {err:?}").contains("DEMO"));
        }
        assert_eq!(
            Config::from_toml(b"[redaction]\nmode='DEMO'").err(),
            Some(Error::Syntax)
        );
        assert_eq!(
            Config::from_json(&[0; CONFIG_BYTES + 1]).err(),
            Some(Error::Size)
        );
    }
    #[test]
    fn toml_path() {
        let engine = Config::from_toml(
            b"[[redaction.rules]]\npath='data.*.pinCode'\naction={type='remove'}",
        )
        .unwrap()
        .compile()
        .unwrap();
        assert_eq!(
            engine
                .redact_json(br#"{"data":[{"pinCode":"DEMO"}]}"#)
                .unwrap()
                .output,
            r#"{"data":[{}]}"#
        );
    }
}
