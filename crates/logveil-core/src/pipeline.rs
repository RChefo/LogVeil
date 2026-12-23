//! Record processing with aggregate-only diagnostics.
use crate::{Error, Redactor, Stats};
use std::{
    fmt,
    io::{BufRead, Read, Write},
};

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, serde::Serialize)]
pub struct ProcessingStats {
    pub records: u64,
    pub input_bytes: u64,
    pub output_bytes: u64,
    pub matched: u64,
    pub changed: u64,
    pub removed: u64,
}
impl ProcessingStats {
    pub(super) fn from_record(input: usize, output: usize, stats: Stats) -> Self {
        Self {
            records: 1,
            input_bytes: input as u64,
            output_bytes: output as u64,
            matched: stats.matched as u64,
            changed: stats.changed as u64,
            removed: stats.removed as u64,
        }
    }
    pub fn merge(&mut self, next: Self) {
        self.records = self.records.saturating_add(next.records);
        self.input_bytes = self.input_bytes.saturating_add(next.input_bytes);
        self.output_bytes = self.output_bytes.saturating_add(next.output_bytes);
        self.matched = self.matched.saturating_add(next.matched);
        self.changed = self.changed.saturating_add(next.changed);
        self.removed = self.removed.saturating_add(next.removed);
    }
}

/// Both accumulated input and compact output are bounded separately.
#[derive(Debug, Clone, Copy)]
pub struct BatchLimits {
    pub max_records: usize,
    pub max_bytes: usize,
}
impl Default for BatchLimits {
    fn default() -> Self {
        Self {
            max_records: 4096,
            max_bytes: 16 * 1024 * 1024,
        }
    }
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Failure {
    Record(Error),
    BatchLimit,
    Io,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PipelineError {
    pub record: u64,
    pub kind: Failure,
}
impl fmt::Display for PipelineError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Record {}: ", self.record)?;
        match self.kind {
            Failure::Record(e) => write!(f, "{e}"),
            Failure::Io => f.write_str("input or output failed"),
            Failure::BatchLimit => f.write_str("batch limit exceeded"),
        }
    }
}
impl std::error::Error for PipelineError {}

impl Redactor {
    /// Validate the whole batch before returning any results.
    pub fn redact_batch<I, B>(
        &self,
        records: I,
        limits: BatchLimits,
    ) -> Result<(Vec<String>, ProcessingStats), PipelineError>
    where
        I: IntoIterator<Item = B>,
        B: AsRef<[u8]>,
    {
        if !(1..=65_536).contains(&limits.max_records)
            || !(1..=268_435_456).contains(&limits.max_bytes)
        {
            return Err(PipelineError {
                record: 1,
                kind: Failure::BatchLimit,
            });
        }
        let mut output = Vec::new();
        let mut stats = ProcessingStats::default();
        for record in records {
            let index = stats.records + 1;
            let raw = record.as_ref();
            let limit = PipelineError {
                record: index,
                kind: Failure::BatchLimit,
            };
            if output.len() >= limits.max_records
                || stats.input_bytes.saturating_add(raw.len() as u64) > limits.max_bytes as u64
            {
                return Err(limit);
            }
            let mut buf = Vec::new();
            let counts = self.redact_into(raw, &mut buf).map_err(|e| PipelineError {
                record: index,
                kind: Failure::Record(e),
            })?;
            stats.merge(counts);
            if stats.output_bytes > limits.max_bytes as u64 {
                return Err(limit);
            }
            output.push(String::from_utf8(buf).map_err(|_| PipelineError {
                record: index,
                kind: Failure::Record(Error::Output),
            })?);
        }
        Ok((output, stats))
    }

    /// Process at most one record at a time. A failed stream retains previous
    /// successful writes. Set live for a flush before reading the next record.
    pub fn redact_ndjson(
        &self,
        mut input: impl BufRead,
        mut output: impl Write,
        live: bool,
    ) -> Result<ProcessingStats, PipelineError> {
        let mut line = 0;
        let mut raw = Vec::with_capacity(4096);
        let mut clean = Vec::with_capacity(4096);
        let mut stats = ProcessingStats::default();
        let limit = self.limits.max_record_size;
        loop {
            line += 1;
            let io = |_| PipelineError {
                record: line,
                kind: Failure::Io,
            };
            raw.clear();
            if input
                .by_ref()
                .take(limit as u64 + 2)
                .read_until(b'\n', &mut raw)
                .map_err(io)?
                == 0
            {
                break;
            }
            if raw.last() == Some(&b'\n') {
                raw.pop();
                if raw.last() == Some(&b'\r') {
                    raw.pop();
                }
            }
            if raw.len() <= limit && raw.iter().all(u8::is_ascii_whitespace) {
                continue;
            }
            let counts = self
                .redact_into(&raw, &mut clean)
                .map_err(|e| PipelineError {
                    record: line,
                    kind: Failure::Record(e),
                })?;
            clean.push(b'\n');
            output.write_all(&clean).map_err(io)?;
            if live {
                output.flush().map_err(io)?
            }
            stats.merge(counts);
        }
        output.flush().map_err(|_| PipelineError {
            record: line.saturating_sub(1).max(1),
            kind: Failure::Io,
        })?;
        Ok(stats)
    }
}
