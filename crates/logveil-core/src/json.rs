//! Validate and transcode one document. No output is committed before the
//! deserializer accepts the entire record, even when a parent is removed.
use super::{Action, Error, Redactor, Stats};
use serde::{
    Deserialize, Deserializer, Serialize,
    de::{DeserializeSeed, Error as _, MapAccess, SeqAccess, Visitor},
};
use smallvec::SmallVec;
use std::{borrow::Cow, collections::HashSet, fmt};

pub(super) fn transcode(
    engine: &Redactor,
    input: &[u8],
    out: &mut Vec<u8>,
) -> Result<Stats, Error> {
    let mut ctx = Context {
        engine,
        out,
        stats: Stats::default(),
        path: Vec::new(),
        scratch: String::new(),
        failure: Error::InvalidJson,
    };
    let mut parser = serde_json::Deserializer::from_slice(input);
    let root = Node {
        ctx: &mut ctx,
        depth: 0,
        mode: Mode::Emit,
    };
    root.deserialize(&mut parser)
        .and_then(|_| parser.end())
        .map_err(|_| ctx.failure)?;
    if ctx.out.len() > engine.output_limit() {
        return Err(Error::Output);
    }
    Ok(ctx.stats)
}

// Borrow unescaped object keys directly from the input. Escaped keys must
// survive serde_json's temporary scratch buffer for duplicate detection.
struct Key<'a>(Cow<'a, str>);
impl<'de> Deserialize<'de> for Key<'de> {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        struct ReadKey;
        impl<'de> Visitor<'de> for ReadKey {
            type Value = Key<'de>;
            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("a property name")
            }
            fn visit_borrowed_str<E>(self, s: &'de str) -> Result<Self::Value, E> {
                Ok(Key(Cow::Borrowed(s)))
            }
            fn visit_str<E>(self, s: &str) -> Result<Self::Value, E> {
                Ok(Key(Cow::Owned(s.to_owned())))
            }
        }
        d.deserialize_str(ReadKey)
    }
}

// Small maps avoid hashing. Switch to randomized hashing on wide records.
#[derive(Default)]
struct Keys<'a> {
    small: SmallVec<[Cow<'a, str>; 8]>,
    wide: Option<HashSet<Cow<'a, str>>>,
}
impl<'a> Keys<'a> {
    fn insert(&mut self, key: Cow<'a, str>) -> bool {
        if let Some(set) = &mut self.wide {
            return set.insert(key);
        }
        if self.small.len() == 8 {
            let mut set: HashSet<_> = self.small.drain(..).collect();
            let unique = set.insert(key);
            self.wide = Some(set);
            return unique;
        }
        if self.small.contains(&key) {
            return false;
        }
        self.small.push(key);
        true
    }
}

struct Context<'a> {
    engine: &'a Redactor,
    out: &'a mut Vec<u8>,
    stats: Stats,
    path: Vec<String>,
    scratch: String,
    failure: Error,
}

#[derive(Clone, Copy)]
enum Mode<'a> {
    Emit,
    Replace(&'a Action),
    // Ignore values under a selected ancestor, but still validate their structure.
    Validate,
}
struct Node<'s, 'a> {
    ctx: &'s mut Context<'a>,
    depth: usize,
    mode: Mode<'a>,
}

impl<'de> DeserializeSeed<'de> for Node<'_, '_> {
    type Value = ();
    fn deserialize<D: Deserializer<'de>>(self, d: D) -> Result<(), D::Error> {
        d.deserialize_any(self)
    }
}

impl Node<'_, '_> {
    fn replace<E: serde::de::Error>(&mut self, text: Option<&str>) -> Result<(), E> {
        if let Mode::Replace(action) = self.mode {
            let ctx = &mut self.ctx;
            let next = ctx
                .engine
                .replacement(action, text, &mut ctx.stats)
                .map_err(|e| {
                    ctx.failure = e;
                    E::custom("replacement limit")
                })?;
            if !matches!(action, Action::Remove {}) {
                write(ctx.out, next.as_ref())?;
                if ctx.out.len() > ctx.engine.output_limit() {
                    ctx.failure = Error::Output;
                    return Err(E::custom("output limit"));
                }
            }
        }
        Ok(())
    }
    fn scalar<E: serde::de::Error, T: Serialize + ?Sized>(
        mut self,
        v: &T,
        text: Option<&str>,
    ) -> Result<(), E> {
        if self.depth == 0 {
            return Err(E::custom("expected container"));
        }
        if matches!(self.mode, Mode::Emit) {
            write(self.ctx.out, v)
        } else {
            self.replace(text)
        }
    }
    fn open<E: serde::de::Error>(&mut self, ch: u8) -> Result<bool, E> {
        if self.depth >= self.ctx.engine.limits.max_depth {
            self.ctx.failure = Error::Depth;
            return Err(E::custom("depth limit"));
        }
        if matches!(self.mode, Mode::Emit) {
            self.ctx.out.push(ch);
            Ok(true)
        } else {
            self.replace(None)?;
            Ok(false)
        }
    }
}
fn write<E: serde::de::Error, T: Serialize + ?Sized>(out: &mut Vec<u8>, v: &T) -> Result<(), E> {
    serde_json::to_writer(out, v).map_err(|_| E::custom("serialization failed"))
}

fn canonical<'s>(s: &'s str, scratch: &'s mut String) -> &'s str {
    if s.bytes()
        .all(|b| b.is_ascii() && !b.is_ascii_uppercase() && !matches!(b, b'_' | b'-' | b' '))
    {
        return s;
    }
    scratch.clear();
    scratch.reserve(s.len());
    if s.is_ascii() {
        for b in s.bytes().filter(|b| !matches!(b, b'_' | b'-' | b' ')) {
            scratch.push(b.to_ascii_lowercase() as char);
        }
    } else {
        scratch.extend(
            s.chars()
                .filter(|c| !matches!(c, '_' | '-' | ' '))
                .flat_map(char::to_lowercase),
        );
    }
    scratch
}

impl<'de> Visitor<'de> for Node<'_, '_> {
    type Value = ();
    fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("a JSON event")
    }
    fn visit_unit<E: serde::de::Error>(self) -> Result<(), E> {
        self.scalar(&(), None)
    }
    fn visit_bool<E: serde::de::Error>(self, v: bool) -> Result<(), E> {
        self.scalar(&v, None)
    }
    fn visit_i64<E: serde::de::Error>(self, v: i64) -> Result<(), E> {
        self.scalar(&v, None)
    }
    fn visit_u64<E: serde::de::Error>(self, v: u64) -> Result<(), E> {
        self.scalar(&v, None)
    }
    fn visit_f64<E: serde::de::Error>(self, v: f64) -> Result<(), E> {
        self.scalar(&v, None)
    }
    fn visit_str<E: serde::de::Error>(self, v: &str) -> Result<(), E> {
        self.scalar(v, Some(v))
    }
    fn visit_seq<A: SeqAccess<'de>>(mut self, mut a: A) -> Result<(), A::Error> {
        let emit = self.open(b'[')?;
        let indexed = emit && !self.ctx.engine.paths.is_empty();
        let mut i = 0usize;
        loop {
            if indexed {
                self.ctx.path.push(i.to_string())
            }
            let comma = emit && i > 0;
            if comma {
                self.ctx.out.push(b',')
            }
            let mode = if emit { Mode::Emit } else { Mode::Validate };
            let item = a.next_element_seed(Node {
                ctx: self.ctx,
                depth: self.depth + 1,
                mode,
            })?;
            if indexed {
                self.ctx.path.pop();
            }
            if item.is_none() {
                if comma {
                    self.ctx.out.pop();
                }
                break;
            }
            i += 1;
        }
        if emit {
            self.ctx.out.push(b']')
        }
        Ok(())
    }
    fn visit_map<A: MapAccess<'de>>(mut self, mut a: A) -> Result<(), A::Error> {
        let emit = self.open(b'{')?;
        let mut first = true;
        let mut keys = Keys::default();
        let engine = self.ctx.engine;
        while let Some(Key(key)) = a.next_key()? {
            let mut mode = Mode::Validate;
            let mut pushed = false;
            if emit {
                let name = canonical(&key, &mut self.ctx.scratch);
                let action = engine.select(name, &self.ctx.path);
                mode = action.map_or(Mode::Emit, Mode::Replace);
                if !matches!(action, Some(Action::Remove {})) {
                    if !first {
                        self.ctx.out.push(b',')
                    }
                    first = false;
                    write(self.ctx.out, key.as_ref())?;
                    self.ctx.out.push(b':');
                }
                if action.is_none() && !engine.paths.is_empty() {
                    self.ctx.path.push(name.to_owned());
                    pushed = true;
                }
            }
            if !keys.insert(key) {
                return Err(A::Error::custom("duplicate key"));
            }
            a.next_value_seed(Node {
                ctx: self.ctx,
                depth: self.depth + 1,
                mode,
            })?;
            if pushed {
                self.ctx.path.pop();
            }
        }
        if emit {
            self.ctx.out.push(b'}')
        }
        Ok(())
    }
}
