//! Run a synthetic, ordered batch sweep with checked output.
use logveil_core::Redactor;
use logveil_runtime::{Options, Processor};
use std::time::Instant;

fn main() {
    tokio::runtime::Builder::new_current_thread()
        .max_blocking_threads(8)
        .enable_all()
        .build()
        .unwrap()
        .block_on(measure());
}

async fn measure() {
    let raw = include_str!("../../../benchmarks/flat.json")
        .trim()
        .as_bytes();
    let expected = Redactor::default().redact_json(raw).unwrap().output;
    assert!(!expected.contains("DEMO"));
    println!("workers,batch,run,records,elapsed_ns");
    for workers in [1, 2, 4, 8] {
        let runtime = Processor::new(
            Redactor::default(),
            Options {
                workers,
                ..Default::default()
            },
        )
        .unwrap();
        for size in [128, 2048] {
            let rows = vec![raw.to_vec(); size];
            for run in 0..=5 {
                let n = if run == 0 { 16 } else { 65536 / size };
                let start = Instant::now();
                for _ in 0..n {
                    let (out, stats) = runtime.batch(rows.clone()).await.unwrap();
                    assert_eq!(stats.records, size as u64);
                    assert!(out.iter().all(|s| s == &expected));
                }
                if run > 0 {
                    println!(
                        "{workers},{size},{run},{},{}",
                        size * n,
                        start.elapsed().as_nanos()
                    );
                }
            }
        }
    }
}
