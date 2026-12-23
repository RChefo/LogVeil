use crate::Error;
use serde::Deserialize;

#[derive(Default, Clone, Copy, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Mode {
    #[default]
    Standard,
    Strict,
    Custom,
}

#[derive(Clone, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Limits {
    pub max_depth: usize,
    pub max_record_size: usize,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            max_depth: 64,
            max_record_size: 1_048_576,
        }
    }
}

#[derive(Clone, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Policy {
    pub enabled: bool,
    pub mode: Mode,
    pub replacement: String,
    pub fields: Vec<String>,
    #[serde(deserialize_with = "rules")]
    pub rules: Vec<Rule>,
}

impl Default for Policy {
    fn default() -> Self {
        Self {
            enabled: true,
            mode: Mode::Standard,
            replacement: "[REDACTED]".into(),
            fields: vec![],
            rules: vec![],
        }
    }
}

// Serde's default struct decoder also accepts positional sequences. Policies
// must use named properties so missing or reordered fields cannot change intent.
pub fn named_object<'de, D, T>(decoder: D) -> Result<T, D::Error>
where
    D: serde::Deserializer<'de>,
    T: Deserialize<'de>,
{
    struct Named<T>(std::marker::PhantomData<T>);
    impl<'de, T: Deserialize<'de>> serde::de::Visitor<'de> for Named<T> {
        type Value = T;
        fn expecting(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
            f.write_str("named properties")
        }
        fn visit_map<A: serde::de::MapAccess<'de>>(self, map: A) -> Result<T, A::Error> {
            T::deserialize(serde::de::value::MapAccessDeserializer::new(map))
        }
    }
    decoder.deserialize_map(Named(std::marker::PhantomData))
}
fn rules<'de, D: serde::Deserializer<'de>>(decoder: D) -> Result<Vec<Rule>, D::Error> {
    #[derive(Deserialize)]
    #[serde(transparent)]
    struct NamedRule(#[serde(deserialize_with = "named_object")] Rule);
    Ok(Vec::<NamedRule>::deserialize(decoder)?
        .into_iter()
        .map(|entry| entry.0)
        .collect())
}

/// Exactly one selector is required. Paths are anchored and end on object keys.
#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Rule {
    pub path: Option<String>,
    pub field: Option<String>,
    pub action: Action,
}

#[derive(Clone, Deserialize)]
#[serde(tag = "type", rename_all = "lowercase", deny_unknown_fields)]
pub enum Action {
    Redact {},
    Remove {},
    Replace { value: String },
    Mask { keep_start: usize, keep_end: usize },
    Email {},
}

pub(crate) fn normalize(key: &str) -> String {
    key.chars()
        .filter(|c| !matches!(c, '_' | '-' | ' '))
        .flat_map(char::to_lowercase)
        .collect()
}

pub(crate) fn selector(key: &str) -> Result<String, Error> {
    let name = normalize(key);
    if name.trim().is_empty() || key.len() > 256 || key.chars().any(char::is_control) {
        return Err(Error::Selector);
    }
    Ok(name)
}

pub(crate) fn check_text(value: &str) -> Result<(), Error> {
    if value.trim().is_empty() || value.len() > 256 || value.chars().any(char::is_control) {
        return Err(Error::Replacement);
    }
    Ok(())
}

pub(crate) const BUILTINS: &[&str] = &[
    "password",
    "passwd",
    "pwd",
    "passphrase",
    "newpassword",
    "oldpassword",
    "confirmpassword",
    "passwordhash",
    "secret",
    "clientsecret",
    "secretkey",
    "apikey",
    "xapikey",
    "apisecret",
    "authorization",
    "proxyauthorization",
    "token",
    "accesstoken",
    "refreshtoken",
    "idtoken",
    "authtoken",
    "bearertoken",
    "jwt",
    "jwttoken",
    "jwtsecret",
    "session",
    "sessionid",
    "sessiontoken",
    "sid",
    "cookie",
    "cookies",
    "setcookie",
    "email",
    "emailaddress",
    "phone",
    "phonenumber",
    "mobile",
    "mobilenumber",
    "telephone",
    "nationalid",
    "nationalidnumber",
    "nationalidentificationnumber",
    "ssn",
    "socialsecuritynumber",
    "passportnumber",
    "taxid",
    "ip",
    "ipaddress",
    "ipv4",
    "ipv6",
    "clientip",
    "remoteip",
    "remoteaddr",
    "xforwardedfor",
    "xrealip",
    "card",
    "paymentcard",
    "creditcard",
    "cardnumber",
    "creditcardnumber",
    "paymentcardnumber",
    "pan",
    "cvv",
    "cvc",
    "pin",
    "databaseurl",
    "dburl",
    "databaseuri",
    "dburi",
    "connectionstring",
    "dbconnectionstring",
    "databaseconnectionstring",
    "dsn",
    "privatekey",
    "privatekeypem",
    "sshprivatekey",
    "awssecretaccesskey",
];
