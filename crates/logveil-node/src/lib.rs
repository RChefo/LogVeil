use logveil_config::Config;
use logveil_core::{BatchLimits, ProcessingStats, Redactor};
use napi::{Error, Result};
use napi_derive::napi;

#[napi]
pub struct NativeRedactor(Redactor);

#[napi(object)]
pub struct Counts {
    pub records: u32,
    pub input_bytes: u32,
    pub output_bytes: u32,
    pub matched: u32,
    pub changed: u32,
    pub removed: u32,
}

impl From<ProcessingStats> for Counts {
    fn from(s: ProcessingStats) -> Self {
        // The binding caps each batch below 2^32 bytes in both directions.
        Self {
            records: s.records as u32,
            input_bytes: s.input_bytes as u32,
            output_bytes: s.output_bytes as u32,
            matched: s.matched as u32,
            changed: s.changed as u32,
            removed: s.removed as u32,
        }
    }
}
#[napi(object)]
pub struct Batch {
    pub output: Vec<String>,
    pub stats: Counts,
}
#[napi(object)]
pub struct Record {
    pub output: String,
    pub stats: Counts,
}

#[napi]
impl NativeRedactor {
    #[napi(constructor)]
    pub fn new(config: String) -> Result<Self> {
        Config::from_json(config.as_bytes())
            .and_then(Config::compile)
            .map(Self)
            .map_err(|e| Error::from_reason(e.to_string()))
    }
    #[napi]
    pub fn redact(&self, input: String) -> Result<String> {
        self.0
            .redact_json(input.as_bytes())
            .map(|r| r.output)
            .map_err(|e| Error::from_reason(e.to_string()))
    }
    #[napi]
    pub fn report(&self, input: String) -> Result<Record> {
        let mut buffer = Vec::new();
        let counts = self
            .0
            .redact_into(input.as_bytes(), &mut buffer)
            .map_err(|e| Error::from_reason(e.to_string()))?;
        Ok(Record {
            output: String::from_utf8(buffer).map_err(|_| Error::from_reason("Invalid output"))?,
            stats: counts.into(),
        })
    }
    #[napi]
    pub fn batch(&self, input: Vec<String>, max_records: u32, max_bytes: u32) -> Result<Batch> {
        let limits = BatchLimits {
            max_records: max_records as usize,
            max_bytes: max_bytes as usize,
        };
        let (output, stats) = self
            .0
            .redact_batch(input, limits)
            .map_err(|e| Error::from_reason(e.to_string()))?;
        Ok(Batch {
            output,
            stats: stats.into(),
        })
    }
}
