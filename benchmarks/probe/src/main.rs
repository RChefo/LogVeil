//! Deliberately separate instrumented and timing builds.
#[cfg(not(feature = "allocations"))]
use cpu_time::ProcessTime;
use logveil_core::Redactor;
use std::hint::black_box;
#[cfg(not(feature = "allocations"))]
use std::time::Instant;
#[cfg(feature = "allocations")]
#[global_allocator]
static ALLOC: &stats_alloc::StatsAlloc<std::alloc::System> = &stats_alloc::INSTRUMENTED_SYSTEM;

fn run(engine: &Redactor, record: &[u8], count: usize) {
    for _ in 0..count {
        black_box(engine.redact_json(black_box(record)).unwrap());
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let sample = match args[1].as_str() {
        "flat" => include_str!("../../flat.json").trim(),
        "nested" => include_str!("../../nested.json").trim(),
        _ => panic!("unknown fixture"),
    };
    let record = sample.as_bytes();
    let count: usize = args[2].parse().unwrap();
    let warm: usize = args[3].parse().unwrap();
    let workers: usize = args[4].parse().unwrap();
    assert_eq!(count % workers, 0);
    let engine = Redactor::default();
    let clean = engine.redact_json(record).unwrap();
    assert_eq!(clean.changed, if args[1] == "flat" { 2 } else { 6 });
    assert!(!clean.output.contains("DEMO"));
    run(&engine, record, warm);
    #[cfg(feature = "allocations")]
    {
        let region = stats_alloc::Region::new(ALLOC);
        run(&engine, record, count);
        let stats = region.change();
        println!(
            "{},{},{},{}",
            stats.allocations, stats.reallocations, stats.bytes_allocated, stats.bytes_reallocated
        );
    }
    #[cfg(not(feature = "allocations"))]
    {
        let cpu = ProcessTime::now();
        let start = Instant::now();
        if workers == 1 {
            run(&engine, record, count);
        } else {
            std::thread::scope(|scope| {
                for _ in 0..workers {
                    scope.spawn(|| run(&engine, record, count / workers));
                }
            });
        }
        let elapsed = start.elapsed().as_secs_f64();
        let used = cpu.elapsed().as_secs_f64();
        let mut latency: Vec<_> = (0..30000)
            .map(|_| {
                let start = Instant::now();
                run(&engine, record, 1);
                start.elapsed().as_nanos()
            })
            .collect();
        latency.sort_unstable();
        let rate = count as f64 / elapsed;
        println!(
            "{rate:.0},{:.3},{:.1},{:.1},{},{},{}",
            rate * record.len() as f64 / 1e6,
            used / elapsed * 100.,
            1e9 / rate,
            latency[14999],
            latency[28499],
            latency[29699]
        );
    }
}
