//! Pipe NDJSON through one trusted policy file. Ctrl+C drains admitted work.
use logveil_config::Config;
use logveil_runtime::{Options, Processor};
use std::{io::Read, path::PathBuf, time::Duration};
use tokio::{
    io::{BufReader, stdin, stdout},
    sync::watch,
};

fn main() -> Result<(), &'static str> {
    let runtime = tokio::runtime::Builder::new_current_thread()
        // Bound the Tokio pool as well as admitted redaction work. Leave
        // capacity for standard I/O and the file watcher.
        .max_blocking_threads(8)
        .enable_all()
        .build()
        .map_err(|_| "Runtime unavailable")?;
    let result = runtime.block_on(run());
    // A blocking OS read on stdin may still be parked after Ctrl+C.
    // All admitted writes and the watcher have already been joined.
    runtime.shutdown_background();
    result
}

async fn run() -> Result<(), &'static str> {
    let path = PathBuf::from(
        std::env::args_os()
            .nth(1)
            .ok_or("Supply a TOML policy file")?,
    );
    if !path
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("toml"))
    {
        return Err("Expected TOML");
    }
    let mut raw = Vec::new();
    std::fs::File::open(&path)
        .and_then(|f| f.take(65537).read_to_end(&mut raw))
        .map_err(|_| "Policy read failed")?;
    let engine = Config::from_toml(&raw)
        .and_then(Config::compile)
        .map_err(|_| "Invalid initial policy")?;
    let p = Processor::new(engine, Options::default()).map_err(|_| "Invalid runtime options")?;
    let watcher = p.clone();
    let (stop, rx) = watch::channel(false);
    let notify = stop.clone();
    tokio::spawn(async move {
        if tokio::signal::ctrl_c().await.is_ok() {
            let _ = notify.send(true);
        }
    });
    let watch_stop = rx.clone();
    let task = tokio::spawn(async move {
        watcher
            .watch_file(path, Duration::from_millis(500), watch_stop)
            .await
    });
    let result = p.stream(BufReader::new(stdin()), stdout(), rx).await;
    let _ = stop.send(true);
    let reloads = task
        .await
        .map_err(|_| "Watcher failed")?
        .map_err(|_| "Policy reload failed")?;
    let stats = result.map_err(|_| "Stream failed")?;
    eprintln!(
        "records={} changed={} rejected_updates={}",
        stats.totals.records, stats.totals.changed, reloads.rejected
    );
    Ok(())
}
