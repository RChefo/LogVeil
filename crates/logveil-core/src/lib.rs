//! Local JSON redaction. Compile once and share a Redactor between threads.
//!
//! ```
//! use logveil_core::Redactor;
//! let clean = Redactor::default().redact_json(br#"{"password":"DEMO","ok":true}"#)?;
//! assert_eq!(clean.changed, 1);
//! # Ok::<(), logveil_core::Error>(())
//! ```
mod json;
mod pipeline;
pub use pipeline::{BatchLimits, Failure, PipelineError, ProcessingStats};
mod policy;
#[doc(hidden)]
pub use policy::named_object;
pub use policy::{Action, Limits, Mode, Policy, Rule};
use policy::{BUILTINS, check_text, normalize, selector};
use serde_json::Value;
use std::{
    collections::{HashMap, HashSet},
    fmt,
    io::Write,
};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidJson,
    Depth,
    Size,
    Output,
    Disabled,
    Limits,
    Selector,
    Replacement,
    Rules,
    Empty,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidJson => "expected a JSON object or array with unique keys",
            Self::Depth => "record exceeds maximum depth",
            Self::Size => "record exceeds byte limit",
            Self::Output => "redacted output exceeds byte limit",
            Self::Disabled => "redaction must be enabled",
            Self::Limits => "depth must be 1..96 and size 1..16777216 bytes",
            Self::Selector => "invalid or duplicate selector",
            Self::Replacement => "replacement must be 1..256 bytes of printable text",
            Self::Rules => "too many rules or invalid mask lengths",
            Self::Empty => "custom mode requires fields or rules",
        })
    }
}
impl std::error::Error for Error {}

/// Deliberately excludes payloads from diagnostic formatting.
pub struct Report<T> {
    pub output: T,
    pub matched: usize,
    pub changed: usize,
    pub removed: usize,
}
impl<T> fmt::Debug for Report<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Report")
            .field("matched", &self.matched)
            .field("changed", &self.changed)
            .field("removed", &self.removed)
            .finish_non_exhaustive()
    }
}

pub struct Redactor {
    fields: HashMap<String, Action>,
    paths: HashMap<String, Vec<(Vec<String>, Action)>>,
    replacement: String,
    limits: Limits,
}
impl Default for Redactor {
    fn default() -> Self {
        Self::new(Policy::default(), Limits::default()).expect("valid built-in policy")
    }
}

#[derive(Default)]
struct Stats {
    matched: usize,
    changed: usize,
    removed: usize,
    added: usize,
}

impl Redactor {
    /// Built-ins, then fields, then explicit field rules. The first matching path takes priority.
    pub fn new(policy: Policy, limits: Limits) -> Result<Self, Error> {
        if !policy.enabled {
            return Err(Error::Disabled);
        }
        if !(1..=96).contains(&limits.max_depth)
            || !(1..=16_777_216).contains(&limits.max_record_size)
        {
            return Err(Error::Limits);
        }
        if policy.fields.len() + policy.rules.len() > 256 {
            return Err(Error::Rules);
        }
        check_text(&policy.replacement)?;
        let mut fields = HashMap::new();
        let mut paths: HashMap<String, Vec<(Vec<String>, Action)>> = HashMap::new();
        if policy.mode != Mode::Custom {
            for &key in BUILTINS {
                let action =
                    if policy.mode == Mode::Standard && matches!(key, "email" | "emailaddress") {
                        Action::Email {}
                    } else {
                        Action::Redact {}
                    };
                fields.insert(key.to_owned(), action);
            }
        }
        for name in policy.fields {
            fields.insert(selector(&name)?, Action::Redact {});
        }
        let mut seen = HashSet::new();
        for rule in policy.rules {
            match &rule.action {
                Action::Replace { value } => check_text(value)?,
                Action::Mask {
                    keep_start,
                    keep_end,
                } if (*keep_start).saturating_add(*keep_end) > 128 => return Err(Error::Rules),
                _ => {}
            }
            match (rule.field, rule.path) {
                (Some(name), None) => {
                    let key = selector(&name)?;
                    if !seen.insert(key.clone()) {
                        return Err(Error::Selector);
                    }
                    fields.insert(key, rule.action);
                }
                (None, Some(path)) => {
                    if path.len() > 1024 {
                        return Err(Error::Selector);
                    }
                    let mut parts = path
                        .split('.')
                        .map(selector)
                        .collect::<Result<Vec<_>, _>>()?;
                    if parts.len() > limits.max_depth {
                        return Err(Error::Selector);
                    }
                    let last = parts.pop().ok_or(Error::Selector)?;
                    if last == "*" {
                        return Err(Error::Selector);
                    }
                    let group = paths.entry(last).or_default();
                    if group.iter().any(|(other, _)| other == &parts) {
                        return Err(Error::Selector);
                    }
                    group.push((parts, rule.action));
                }
                _ => return Err(Error::Selector),
            }
        }
        if fields.is_empty() && paths.is_empty() {
            return Err(Error::Empty);
        }
        Ok(Self {
            fields,
            paths,
            replacement: policy.replacement,
            limits,
        })
    }

    pub fn limits(&self) -> &Limits {
        &self.limits
    }

    /// Processes exactly one document. Errors contain no input or configuration values.
    pub fn redact_json(&self, input: &[u8]) -> Result<Report<String>, Error> {
        let mut output = Vec::new();
        let counts = self.redact_into(input, &mut output)?;
        Ok(Report {
            output: String::from_utf8(output).map_err(|_| Error::Output)?,
            matched: counts.matched as usize,
            changed: counts.changed as usize,
            removed: counts.removed as usize,
        })
    }

    /// Reuse the output allocation. On every error the logical buffer is empty.
    pub fn redact_into(&self, input: &[u8], out: &mut Vec<u8>) -> Result<ProcessingStats, Error> {
        out.clear();
        if input.len() > self.limits.max_record_size {
            return Err(Error::Size);
        }
        out.reserve(input.len().saturating_add(32));
        match json::transcode(self, input, out) {
            Ok(stats) => Ok(ProcessingStats::from_record(input.len(), out.len(), stats)),
            Err(error) => {
                out.clear();
                Err(error)
            }
        }
    }

    fn select(&self, name: &str, path: &[String]) -> Option<&Action> {
        if !self.paths.is_empty()
            && let Some(group) = self.paths.get(name)
        {
            for (parts, action) in group {
                if parts.len() == path.len()
                    && parts
                        .iter()
                        .zip(path)
                        .all(|(want, got)| want == "*" || want == got)
                {
                    return Some(action);
                }
            }
        }
        self.fields.get(name)
    }

    fn replacement<'a>(
        &'a self,
        action: &'a Action,
        original: Option<&str>,
        stats: &mut Stats,
    ) -> Result<std::borrow::Cow<'a, str>, Error> {
        use std::borrow::Cow;
        stats.matched += 1;
        let text = original.unwrap_or_default();
        let next = match action {
            Action::Replace { value } => Cow::Borrowed(value.as_str()),
            Action::Mask {
                keep_start,
                keep_end,
            } => Cow::Owned(mask(text, *keep_start, *keep_end)),
            Action::Email {} => Cow::Owned(email(text, &self.replacement)),
            Action::Remove {} => {
                stats.removed += 1;
                stats.changed += 1;
                return Ok(Cow::Borrowed(""));
            }
            Action::Redact {} => Cow::Borrowed(self.replacement.as_str()),
        };
        if original != Some(next.as_ref()) {
            stats.changed += 1;
            stats.added += next.len();
            if stats.added > self.output_limit() {
                return Err(Error::Output);
            }
        }
        Ok(next)
    }

    /// Leaves the caller's structured event untouched. Counts compact JSON bytes.
    pub fn redact(&self, value: &Value) -> Result<Report<Value>, Error> {
        check_depth(value, self.limits.max_depth)?;
        serde_json::to_writer(Budget(self.limits.max_record_size), value)
            .map_err(|_| Error::Size)?;
        let mut output = value.clone();
        let stats = self.transform(&mut output)?;
        serde_json::to_writer(Budget(self.output_limit()), &output).map_err(|_| Error::Output)?;
        Ok(Report {
            output,
            matched: stats.matched,
            changed: stats.changed,
            removed: stats.removed,
        })
    }
    fn output_limit(&self) -> usize {
        self.limits.max_record_size.saturating_mul(4).max(4096)
    }

    fn transform(&self, value: &mut Value) -> Result<Stats, Error> {
        if !value.is_object() && !value.is_array() {
            return Err(Error::InvalidJson);
        }
        check_depth(value, self.limits.max_depth)?;
        let mut stats = Stats::default();
        self.walk(value, &mut Vec::new(), &mut stats)?;
        Ok(stats)
    }

    fn walk(
        &self,
        value: &mut Value,
        path: &mut Vec<String>,
        stats: &mut Stats,
    ) -> Result<(), Error> {
        match value {
            Value::Array(values) => {
                for (i, item) in values.iter_mut().enumerate() {
                    if !self.paths.is_empty() {
                        path.push(i.to_string());
                    }
                    self.walk(item, path, stats)?;
                    path.pop();
                }
            }
            Value::Object(map) => {
                let mut result = Ok(());
                map.retain(|key, item| {
                    if result.is_err() {
                        return true;
                    }
                    // Most log keys are already canonical. Borrow them during lookup.
                    let owned;
                    let name = if key.bytes().all(|b| {
                        b.is_ascii() && !b.is_ascii_uppercase() && !matches!(b, b'_' | b'-' | b' ')
                    }) {
                        key.as_str()
                    } else {
                        owned = normalize(key);
                        &owned
                    };
                    if let Some(action) = self.select(name, path) {
                        let next = match self.replacement(action, item.as_str(), stats) {
                            Ok(next) => next,
                            Err(e) => {
                                result = Err(e);
                                return true;
                            }
                        };
                        if matches!(action, Action::Remove {}) {
                            return false;
                        }
                        if item.as_str() != Some(next.as_ref()) {
                            *item = Value::String(next.into_owned());
                        }
                    } else {
                        if !self.paths.is_empty() {
                            path.push(name.to_owned());
                        }
                        result = self.walk(item, path, stats);
                        path.pop();
                    }
                    true
                });
                result?;
            }
            _ => {}
        }
        Ok(())
    }
}

fn check_depth(value: &Value, left: usize) -> Result<(), Error> {
    if left == 0 && (value.is_object() || value.is_array()) {
        return Err(Error::Depth);
    }
    match value {
        Value::Object(map) => map.values().try_for_each(|v| check_depth(v, left - 1)),
        Value::Array(seq) => seq.iter().try_for_each(|v| check_depth(v, left - 1)),
        _ => Ok(()),
    }
}

struct Budget(usize);
impl Write for Budget {
    fn write(&mut self, b: &[u8]) -> std::io::Result<usize> {
        self.0 = self
            .0
            .checked_sub(b.len())
            .ok_or_else(|| std::io::Error::other("size limit"))?;
        Ok(b.len())
    }
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

fn mask(text: &str, start: usize, end: usize) -> String {
    let len = text.chars().count();
    if len <= start + end || text == "***" {
        return "***".into();
    }
    let mut out: String = text.chars().take(start).collect();
    out.push_str("***");
    out.extend(text.chars().skip(len - end));
    out
}

fn email(text: &str, fallback: &str) -> String {
    if text != fallback
        && let Some((local, domain)) = text.split_once('@')
        && !domain.is_empty()
        && !domain.contains('@')
        && !text.chars().any(char::is_whitespace)
        && let Some(first) = local.chars().next()
        && local.chars().count() > 1
    {
        let mut out = String::with_capacity(domain.len() + 8);
        out.push(first);
        out.push_str("***@");
        out.push_str(domain);
        return out;
    }
    fallback.into()
}
