// Reject invalid UTF-16 before wasm-bindgen can silently replace a lone
// surrogate with U+FFFD. The generated module still owns every policy decision.
import { Engine as NativeEngine } from './binding.js'
export { default, initSync } from './binding.js'

function valid(value) {
  return typeof value === 'string' && !/[\ud800-\udfff]/u.test(value)
}

export class Engine extends NativeEngine {
  constructor(config) {
    if (!valid(config)) throw new Error('Invalid configuration')
    super(config)
  }

  redact(input) {
    // Empty input fails in Rust and resets counters just like other bad records.
    return super.redact(valid(input) ? input : '')
  }
}
