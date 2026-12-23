use logveil_core::{Limits, Policy, Redactor};
use logveil_runtime::{Error, Options, Processor};
use std::{sync::Arc, time::Duration};
use tokio::{
    io::{AsyncBufReadExt, AsyncWriteExt, BufReader, duplex},
    sync::watch,
    time::{sleep, timeout},
};
fn processor() -> Processor {
    Processor::new(Redactor::default(), Options::default()).unwrap()
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn order_and_byte_accounting() {
    let p = processor();
    let rows: Vec<_> = (0..10000)
        .map(|i| format!(r#"{{"id":{i},"token":"DEMO"}}"#).into_bytes())
        .collect();
    let engine = Redactor::default();
    for batch in rows.chunks(256) {
        let expected = engine.redact_batch(batch, Default::default()).unwrap();
        assert_eq!(p.batch(batch.to_vec()).await.unwrap(), expected)
    }
    let input = rows
        .iter()
        .map(|v| std::str::from_utf8(v).unwrap())
        .collect::<Vec<_>>()
        .join("\r\n");
    let mut expected = Vec::new();
    let stats = engine
        .redact_ndjson(input.as_bytes(), &mut expected, false)
        .unwrap();
    let (_tx, rx) = watch::channel(false);
    let mut out = Vec::new();
    let result = p.stream(input.as_bytes(), &mut out, rx).await.unwrap();
    assert_eq!(result.totals, stats);
    assert_eq!(out, expected);
    assert!(!result.stopped);
    assert_eq!(result.last_revision, Some(1));
    assert!(p.batch(vec![]).await.unwrap().0.is_empty());
}

#[tokio::test]
async fn flushes_without_waiting_for_eof_and_preserves_last_valid_revision() {
    let p = processor();
    let run = p.clone();
    let (mut source, reader) = duplex(128);
    let (writer, out) = duplex(128);
    let (tx, rx) = watch::channel(false);
    let handle = tokio::spawn(async move { run.stream(BufReader::new(reader), writer, rx).await });
    let mut output = BufReader::new(out).lines();
    let data = b"{\"email\":\"demo@example.invalid\"}\n";
    for expected in ["d***@example.invalid", "[REDACTED]", "[REDACTED]"] {
        source.write_all(data).await.unwrap();
        let result = timeout(Duration::from_secs(5), output.next_line())
            .await
            .unwrap()
            .unwrap()
            .unwrap();
        assert!(result.contains(expected));
        if p.snapshot().unwrap().0 == 1 {
            assert_eq!(p.update(1, b"[redaction]\nmode=\"strict\"", true), Ok(2));
        } else {
            assert_eq!(
                p.update(2, b"\n  # editing\n", true),
                Err(Error::Configuration)
            );
            assert_eq!(
                p.update(2, br#"{"redaction":{"mode":"DEMO"}}"#, false),
                Err(Error::Configuration)
            );
            assert_eq!(
                p.update(2, br#"{"privacy":{"telemetry":true}}"#, false),
                Err(Error::Configuration)
            );
            assert_eq!(p.update(1, b"{}", false), Err(Error::Superseded));
            assert_eq!(p.snapshot().unwrap().0, 2);
        }
    }
    source.write_all(b"{\"token\":\"DEMO").await.unwrap();
    tx.send(true).unwrap();
    let result = timeout(Duration::from_secs(5), handle)
        .await
        .unwrap()
        .unwrap()
        .unwrap();
    assert!(result.stopped);
    assert_eq!(result.totals.records, 3);
    assert_eq!(output.next_line().await.unwrap(), None);
}

#[tokio::test]
async fn bounded_read_ahead_and_io_failures() {
    let p = processor();
    let (mut source, r) = duplex(32);
    let (w, mut dest) = duplex(1);
    let (_tx, rx) = watch::channel(false);
    let task = tokio::spawn(async move { p.stream(BufReader::with_capacity(16, r), w, rx).await });
    let message = b"{\"token\":\"DEMO\"}\n".repeat(1000);
    assert!(
        timeout(Duration::from_millis(80), source.write_all(&message))
            .await
            .is_err()
    );
    dest.shutdown().await.unwrap();
    drop(dest);
    assert_eq!(
        timeout(Duration::from_secs(3), task)
            .await
            .unwrap()
            .unwrap()
            .unwrap_err(),
        Error::Output
    );
}

#[tokio::test]
async fn split_frames_observe_one_revision_and_shutdown_discards_only_the_tail() {
    let client = processor();
    let reader = client.clone();
    let (mut source, pipe) = duplex(2);
    let (sink, out) = duplex(8);
    let (stop, rx) = watch::channel(false);
    let worker = tokio::spawn(async move {
        reader
            .stream(BufReader::with_capacity(2, pipe), sink, rx)
            .await
    });
    let mut output = BufReader::new(out).lines();
    timeout(Duration::from_secs(6), async {
        source
            .write_all(b"{\"id\":\"\\u0645\",\"email\":")
            .await
            .unwrap();
        client
            .update(1, br#"{"redaction":{"mode":"strict"}}"#, false)
            .unwrap();
        source
            .write_all(b"\"demo@example.invalid\"}\r\n")
            .await
            .unwrap();
        let line = output.next_line().await.unwrap().unwrap();
        assert!(line.contains("[REDACTED]"));
        assert!(!line.contains("example.invalid"));
        source.write_all(b"{\"token\":\"DEMO").await.unwrap();
        drop(stop);
        let report = worker.await.unwrap().unwrap();
        assert!(report.stopped);
        assert_eq!(report.last_revision, Some(2));
        assert_eq!(report.totals.records, 1);
        assert_eq!(output.next_line().await.unwrap(), None);
    })
    .await
    .unwrap()
}

#[test]
fn stale_writers_cannot_undo_concurrent_updates() {
    let p = Arc::new(processor());
    let old = p.snapshot().unwrap().1;
    let writers: Vec<_> = (0..12)
        .map(|_| {
            let p = p.clone();
            std::thread::spawn(move || p.update(1, br#"{"redaction":{"mode":"strict"}}"#, false))
        })
        .collect();
    let changes = writers
        .into_iter()
        .map(|t| t.join().unwrap())
        .filter(Result::is_ok)
        .count();
    assert_eq!(changes, 1);
    let data = br#"{"email":"demo@example.invalid"}"#;
    assert_ne!(
        old.redact_json(data).unwrap().output,
        p.snapshot().unwrap().1.redact_json(data).unwrap().output
    );
}

#[tokio::test]
async fn size_and_error_paths_are_private() {
    let engine = Redactor::new(
        Policy::default(),
        Limits {
            max_record_size: 16,
            ..Default::default()
        },
    )
    .unwrap();
    let p = Processor::new(
        engine,
        Options {
            workers: 2,
            max_records: 4,
            max_bytes: 32,
        },
    )
    .unwrap();
    assert_eq!(
        p.update(1, &vec![b' '; 65537], true),
        Err(Error::Configuration)
    );
    assert_eq!(p.update(1, b"{}", false), Err(Error::Limits));
    assert_eq!(p.snapshot().unwrap().0, 1);
    assert_eq!(
        p.batch(vec![b"{}".to_vec(); 5]).await.unwrap_err(),
        Error::Limits
    );
    assert_eq!(
        p.batch(vec![br#"{"token":1}"#.to_vec(); 2])
            .await
            .unwrap_err(),
        Error::Limits
    );
    assert_eq!(
        p.batch(vec![b"{}".to_vec(), b"DEMO".to_vec()])
            .await
            .unwrap_err(),
        Error::Record
    );
    for raw in [b"DEMO".as_slice(), b"{\"token\":\"DEMO_PRIVATE\"}\n"] {
        let (_tx, rx) = watch::channel(false);
        let mut out = Vec::new();
        let error = p.stream(raw, &mut out, rx).await.unwrap_err();
        assert!(out.is_empty());
        assert!(!format!("{error} {error:?}").contains("DEMO"));
    }
    assert!(
        Processor::new(
            Redactor::default(),
            Options {
                workers: 0,
                ..Default::default()
            }
        )
        .is_err()
    );
}

#[tokio::test]
async fn file_poll_accepts_only_complete_valid_updates() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("config.json");
    std::fs::write(&path, b"{\"DEMO\":").unwrap();
    let p = processor();
    let run = p.clone();
    let file = path.clone();
    let (tx, rx) = watch::channel(false);
    let task =
        tokio::spawn(async move { run.watch_file(file, Duration::from_millis(20), rx).await });
    sleep(Duration::from_millis(140)).await;
    assert_eq!(p.snapshot().unwrap().0, 1);
    std::fs::write(path, br#"{"redaction":{"mode":"strict"}}"#).unwrap();
    timeout(Duration::from_secs(4), async {
        while p.snapshot().unwrap().0 == 1 {
            sleep(Duration::from_millis(20)).await;
        }
    })
    .await
    .unwrap();
    tx.send(true).unwrap();
    let stats = task.await.unwrap().unwrap();
    assert_eq!(stats.applied, 1);
    assert!(stats.rejected > 0);
}
