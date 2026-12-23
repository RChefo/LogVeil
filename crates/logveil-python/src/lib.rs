//! CPython binding. Only JSON strings cross the boundary. All policies, counts
//! and limits belong to the same engine as the CLI and other SDKs.
use logveil_config::Config;
use logveil_core::{BatchLimits, ProcessingStats, Redactor};
use pyo3::{exceptions::PyValueError, prelude::*};

type Counts = (u64, u64, u64, u64, u64, u64);
fn counts(s: ProcessingStats) -> Counts {
    (
        s.records,
        s.input_bytes,
        s.output_bytes,
        s.matched,
        s.changed,
        s.removed,
    )
}
fn rejected() -> PyErr {
    PyValueError::new_err("Record rejected")
}

#[pyclass(frozen, module = "logveil_sdk._native")]
struct Engine(Redactor);

#[pymethods]
impl Engine {
    #[new]
    fn new(config: &[u8], toml: bool) -> PyResult<Self> {
        let config = if toml {
            Config::from_toml(config)
        } else {
            Config::from_json(config)
        };
        config
            .and_then(Config::compile)
            .map(Self)
            .map_err(|e| PyValueError::new_err(e.to_string()))
    }

    #[getter]
    fn max_record_size(&self) -> usize {
        self.0.limits().max_record_size
    }

    fn redact(&self, py: Python<'_>, raw: &[u8]) -> PyResult<String> {
        py.detach(|| self.0.redact_json(raw))
            .map(|r| r.output)
            .map_err(|_| rejected())
    }
    fn report(&self, py: Python<'_>, raw: &[u8]) -> PyResult<(String, Counts)> {
        let mut buf = Vec::new();
        let stats = py
            .detach(|| self.0.redact_into(raw, &mut buf))
            .map_err(|_| rejected())?;
        Ok((
            String::from_utf8(buf).map_err(|_| rejected())?,
            counts(stats),
        ))
    }
    fn batch(
        &self,
        py: Python<'_>,
        records: Vec<String>,
        max_records: usize,
        max_bytes: usize,
    ) -> PyResult<(Vec<String>, Counts)> {
        let limits = BatchLimits {
            max_records,
            max_bytes,
        };
        py.detach(|| self.0.redact_batch(records, limits))
            .map(|(results, stats)| (results, counts(stats)))
            .map_err(|_| PyValueError::new_err("Batch rejected"))
    }
}
#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Engine>()
}
