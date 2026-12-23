//! Continuous synthetic stream and batch verification. No input data in diagnostics.
use logveil_core::Redactor;
use logveil_runtime::{Error, Options, Processor};
use std::time::{Duration, Instant};
use tokio::sync::watch;

fn main() {
    tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .max_blocking_threads(8)
        .enable_all()
        .build()
        .unwrap()
        .block_on(exercise());
}

async fn exercise() {
    let seconds = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let limit = Duration::from_secs(seconds);
    let processor = Processor::new(Redactor::default(), Options::default()).unwrap();
    let mut revision = 1u64;
    let events: Vec<_> = (0..128)
        .map(|i| format!(r#"{{"id":{i},"name":"القاهرة","token":"DEMO"}}"#))
        .collect();
    let rows: Vec<_> = events.iter().map(|s| s.as_bytes().to_vec()).collect();
    let frame = events.join("\n");
    let (_stop, rx) = watch::channel(false);
    let start = Instant::now();
    let mut batches = 0u64;
    let mut samples = Vec::new();
    let mut last = Instant::now();
    let mut expected = Vec::new();
    let mut expected_frame = String::new();
    loop {
        if batches.is_multiple_of(64) {
            let replacement = if revision.is_multiple_of(2) { "A" } else { "B" };
            let policy =
                format!(r#"{{"redaction":{{"mode":"strict","replacement":"{replacement}"}}}}"#);
            assert_eq!(
                processor.update(revision, b"{", false),
                Err(Error::Configuration)
            );
            revision = processor
                .update(revision, policy.as_bytes(), false)
                .unwrap();
            expected = events
                .iter()
                .map(|s| s.replace("DEMO", replacement))
                .collect();
            expected_frame = expected.join("\n") + "\n";
        }
        let mut out = Vec::new();
        let now = Instant::now();
        let (batch, stream) = tokio::join!(
            processor.batch(rows.clone()),
            processor.stream(frame.as_bytes(), &mut out, rx.clone())
        );
        let (safe, stats) = batch.unwrap();
        let totals = stream.unwrap();
        assert!(safe == expected && out == expected_frame.as_bytes());
        assert_eq!(totals.totals, stats);
        assert_eq!(stats.records, 128);
        assert_eq!(stats.changed, 128);
        assert_eq!(totals.last_revision, Some(revision));
        batches += 1;
        samples.push(now.elapsed().as_micros());
        if last.elapsed() >= Duration::from_secs(10) || start.elapsed() >= limit {
            samples.sort_unstable();
            println!(
                "{},{},{},{},{},{}",
                start.elapsed().as_millis(),
                batches * 256,
                revision - 1,
                samples[samples.len() / 2],
                samples[samples.len() * 95 / 100],
                samples[samples.len() * 99 / 100]
            );
            samples.clear();
            last = Instant::now();
            if start.elapsed() >= limit {
                break;
            }
        }
    }
}
