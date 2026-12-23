//! Exercise readers sharing one processor while a writer rotates complete policies.
//! This synthetic check deliberately runs with a slow consumer and rejected updates.
use logveil_core::Redactor;
use logveil_runtime::{Error, Options, Processor};
use std::time::{Duration, Instant};
use tokio::{
    io::{AsyncBufReadExt, AsyncWriteExt, BufReader, duplex},
    sync::watch,
    time::{sleep, timeout},
};

const A: &[u8] = br#"{"redaction":{"mode":"strict","replacement":"A"}}"#;
const B: &[u8] = br#"{"redaction":{"mode":"strict","replacement":"B"}}"#;

fn input(i: usize) -> String {
    format!(r#"{{"id":{i},"token":"DEMO","user":[{{"password":"DEMO"}}]}}"#)
}
fn expected(i: usize, marker: &str) -> String {
    format!(r#"{{"id":{i},"token":"{marker}","user":[{{"password":"{marker}"}}]}}"#)
}

async fn stream(p: &Processor, records: usize) {
    let (mut writer, input_pipe) = duplex(128);
    let (output_pipe, mut reader) = duplex(64);
    let (_stop, rx) = watch::channel(false);
    let send = async {
        for i in 0..records {
            send_event(&mut writer, i).await;
        }
        writer.shutdown().await.unwrap();
    };
    let consume = async {
        let mut lines = BufReader::new(&mut reader).lines();
        for i in 0..records {
            if i % 64 == 0 {
                sleep(Duration::from_millis(2)).await;
            }
            let line = lines.next_line().await.unwrap().unwrap();
            assert!(line == expected(i, "A") || line == expected(i, "B"));
        }
        assert!(lines.next_line().await.unwrap().is_none());
    };
    let ((), stats, ()) = tokio::join!(
        send,
        p.stream(BufReader::new(input_pipe), output_pipe, rx),
        consume
    );
    let result = stats.unwrap();
    assert!(!result.stopped);
    assert_eq!(result.totals.records, records as u64);
    assert_eq!(result.totals.changed, 2 * records as u64);
}

async fn send_event(writer: &mut tokio::io::DuplexStream, id: usize) {
    writer.write_all(input(id).as_bytes()).await.unwrap();
    writer.write_all(b"\n").await.unwrap();
}

async fn batches(p: &Processor, rounds: usize) {
    let raw: Vec<_> = (0..128).map(|i| input(i).into_bytes()).collect();
    let a: Vec<_> = (0..128).map(|i| expected(i, "A")).collect();
    let b: Vec<_> = (0..128).map(|i| expected(i, "B")).collect();
    for _ in 0..rounds {
        let (out, stats) = p.batch(raw.clone()).await.unwrap();
        assert!(out == a || out == b);
        assert_eq!(stats.changed, 256);
    }
}

#[tokio::main(flavor = "multi_thread", worker_threads = 2)]
async fn main() {
    let p = Processor::new(Redactor::default(), Options::default()).unwrap();
    let mut revision = p.update(1, A, false).unwrap();
    let rounds = 10_000;
    let records = 100_000;
    let start = Instant::now();
    let replace = async {
        for i in 0..rounds {
            let next = if i % 2 == 0 { B } else { A };
            assert_eq!(
                p.update(revision, br#"{"DEMO":"DEMO"}"#, false),
                Err(Error::Configuration)
            );
            revision = p.update(revision, next, false).unwrap();
            assert_eq!(p.update(revision - 1, A, false), Err(Error::Superseded));
            tokio::task::yield_now().await;
            if i % 4 == 0 {
                sleep(Duration::from_millis(1)).await;
            }
        }
    };
    timeout(Duration::from_secs(180), async {
        tokio::join!(replace, batches(&p, rounds), stream(&p, records));
    })
    .await
    .expect("workload stalled");
    assert_eq!(p.snapshot().unwrap().0, rounds as u64 + 2);
    println!("updates,invalid,stale,batch_records,stream_records,elapsed_ms");
    println!(
        "{rounds},{rounds},{rounds},{},{records},{}",
        rounds * 128,
        start.elapsed().as_millis()
    );
}
