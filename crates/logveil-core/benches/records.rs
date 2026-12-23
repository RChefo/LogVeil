use logveil_core::Redactor;
use std::{hint::black_box, time::Instant};

fn main() {
    let engine = Redactor::default();
    let flat = include_str!("../../../benchmarks/flat.json").trim();
    let nested = include_str!("../../../benchmarks/nested.json").trim();
    println!("case,bytes,records,records_per_s,MB_per_s,mean_ns,p50_ns,p95_ns,p99_ns");
    for (label, raw) in [("flat", flat), ("nested", nested)] {
        let run = || {
            black_box(engine.redact_json(black_box(raw.as_bytes())).unwrap());
        };
        for _ in 0..5000 {
            run();
        }
        for count in [1000, 10000, 100000, 1000000] {
            let mut times = [0.; 3];
            for t in &mut times {
                let start = Instant::now();
                for _ in 0..count {
                    run();
                }
                *t = start.elapsed().as_secs_f64();
            }
            times.sort_by(f64::total_cmp);
            let rate = count as f64 / times[1];
            let mut latency: Vec<u128> = (0..count.min(100000))
                .map(|_| {
                    let start = Instant::now();
                    run();
                    start.elapsed().as_nanos()
                })
                .collect();
            latency.sort_unstable();
            let p = |n: usize| latency[latency.len() * n / 100 - 1];
            println!(
                "{label},{},{count},{rate:.0},{:.2},{:.0},{},{},{}",
                raw.len(),
                rate * raw.len() as f64 / 1e6,
                1e9 / rate,
                p(50),
                p(95),
                p(99)
            );
        }
    }
}
