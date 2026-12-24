//! Generate only the browser bindings, without installing a test server or a global CLI.
use std::env;
use std::error::Error;
use wasm_bindgen_cli_support::Bindgen;

fn main() -> Result<(), Box<dyn Error>> {
    let mut args = env::args_os().skip(1);
    let input = args.next().ok_or("Expected a WASM module")?;
    let output = args.next().ok_or("Expected an output directory")?;
    if args.next().is_some() {
        return Err("Unexpected argument".into());
    }
    Bindgen::new()
        .input_path(input)
        .out_name("logveil")
        .web(true)?
        .omit_default_module_path(false)
        .typescript(true)
        .generate(output)?;
    Ok(())
}
