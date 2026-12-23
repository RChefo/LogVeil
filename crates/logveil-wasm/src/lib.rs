//! Stateful policy with counters for the last successful record.
use logveil_config::Config;
use logveil_core::Redactor;
use wasm_bindgen::prelude::*;

#[wasm_bindgen]
pub struct Engine {
    redactor: Redactor,
    matched: usize,
    changed: usize,
    removed: usize,
    input_bytes: usize,
    output_bytes: usize,
}

#[wasm_bindgen]
impl Engine {
    #[wasm_bindgen(constructor)]
    pub fn new(config: &str) -> Result<Engine, JsValue> {
        let redactor = Config::from_json(config.as_bytes())
            .and_then(Config::compile)
            .map_err(|e| JsValue::from_str(&e.to_string()))?;
        Ok(Self {
            redactor,
            matched: 0,
            changed: 0,
            removed: 0,
            input_bytes: 0,
            output_bytes: 0,
        })
    }
    pub fn redact(&mut self, input: &str) -> Result<String, JsValue> {
        self.matched = 0;
        self.changed = 0;
        self.removed = 0;
        self.input_bytes = 0;
        self.output_bytes = 0;
        let report = self
            .redactor
            .redact_json(input.as_bytes())
            .map_err(|e| JsValue::from_str(&e.to_string()))?;
        self.matched = report.matched;
        self.changed = report.changed;
        self.removed = report.removed;
        self.input_bytes = input.len();
        self.output_bytes = report.output.len();
        Ok(report.output)
    }
    #[wasm_bindgen(getter)]
    pub fn input_bytes(&self) -> usize {
        self.input_bytes
    }
    #[wasm_bindgen(getter)]
    pub fn output_bytes(&self) -> usize {
        self.output_bytes
    }
    #[wasm_bindgen(getter)]
    pub fn changed(&self) -> usize {
        self.changed
    }
    #[wasm_bindgen(getter)]
    pub fn matched(&self) -> usize {
        self.matched
    }
    #[wasm_bindgen(getter)]
    pub fn removed(&self) -> usize {
        self.removed
    }
}
