//! Optional Tokio integration. Clones share a policy and a global worker limit.
//! Each record uses one complete revision. A batch uses the same revision throughout.
use logveil_config::{CONFIG_BYTES, Config};
use logveil_core::{ProcessingStats, Redactor};
use std::{
    collections::VecDeque,
    fmt,
    fs::File,
    io::Read,
    path::{Path, PathBuf},
    sync::{
        Arc, RwLock,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};
use tokio::{
    io::{AsyncBufRead, AsyncBufReadExt, AsyncReadExt, AsyncWrite, AsyncWriteExt},
    sync::{oneshot, watch},
};

mod pool;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    Configuration,
    Limits,
    Record,
    Input,
    Output,
    Worker,
    Superseded,
}
impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Configuration => "policy rejected",
            Self::Limits => "processing limit exceeded",
            Self::Record => "record rejected",
            Self::Input => "read failed",
            Self::Output => "write failed",
            Self::Worker => "worker unavailable",
            Self::Superseded => "newer policy is active",
        })
    }
}
impl std::error::Error for Error {}
type Result<T> = std::result::Result<T, Error>;

#[derive(Clone, Copy, Debug)]
pub struct Options {
    /// Shared across all clones, 1 to 64.
    pub workers: usize,
    /// Maximum retained input per stream window, and per batch.
    pub max_bytes: usize,
    /// Maximum items in an explicit batch.
    pub max_records: usize,
}
impl Default for Options {
    fn default() -> Self {
        Self {
            workers: 4,
            max_bytes: 16 * 1024 * 1024,
            max_records: 4096,
        }
    }
}
struct State {
    revision: u64,
    engine: Arc<Redactor>,
}
#[derive(Clone)]
pub struct Processor {
    state: Arc<RwLock<State>>,
    opts: Options,
    pool: Arc<pool::Pool>,
}
#[derive(Default, Clone, Copy, Debug)]
pub struct ReloadStats {
    pub applied: u64,
    pub rejected: u64,
}
#[derive(Default, Clone, Copy, Debug)]
pub struct StreamStats {
    pub totals: ProcessingStats,
    pub last_revision: Option<u64>,
    pub stopped: bool,
}

type Pending = oneshot::Receiver<Result<(String, ProcessingStats, u64)>>;

impl Processor {
    pub fn new(engine: Redactor, opts: Options) -> Result<Self> {
        if !(1..=64).contains(&opts.workers)
            || !(1..=65536).contains(&opts.max_records)
            || !(1..=268435456).contains(&opts.max_bytes)
            || engine.limits().max_record_size > opts.max_bytes / opts.workers
        {
            return Err(Error::Limits);
        }
        Ok(Self {
            state: Arc::new(RwLock::new(State {
                revision: 1,
                engine: Arc::new(engine),
            })),
            opts,
            pool: Arc::new(pool::Pool::new(opts.workers)?),
        })
    }
    pub fn snapshot(&self) -> Result<(u64, Arc<Redactor>)> {
        let s = self.state.read().map_err(|_| Error::Worker)?;
        Ok((s.revision, Arc::clone(&s.engine)))
    }
    /// Validate before acquiring the write lock. Concurrent stale writers cannot revert a revision.
    pub fn replace(&self, expected_revision: u64, config: Config) -> Result<u64> {
        let next = config.compile().map_err(|_| Error::Configuration)?;
        if next.limits().max_record_size > self.opts.max_bytes / self.opts.workers {
            return Err(Error::Limits);
        }
        let mut s = self.state.write().map_err(|_| Error::Worker)?;
        if s.revision != expected_revision {
            return Err(Error::Superseded);
        }
        s.revision = s.revision.checked_add(1).ok_or(Error::Limits)?;
        s.engine = Arc::new(next);
        Ok(s.revision)
    }
    pub fn update(&self, revision: u64, data: &[u8], toml: bool) -> Result<u64> {
        if data.len() > CONFIG_BYTES {
            return Err(Error::Configuration);
        }
        // Truncation during an in-place edit must never reset the active policy.
        if toml
            && data.split(|c| *c == b'\n').all(|line| {
                matches!(
                    line.iter().find(|b| !b.is_ascii_whitespace()),
                    None | Some(b'#')
                )
            })
        {
            return Err(Error::Configuration);
        }
        let cfg = if toml {
            Config::from_toml(data)
        } else {
            Config::from_json(data)
        }
        .map_err(|_| Error::Configuration)?;
        self.replace(revision, cfg)
    }
    /// Poll a regular file. A malformed or missing file leaves the active policy intact.
    /// Publish complete configurations by atomic file replacement. Closing stop also terminates the loop.
    pub async fn watch_file(
        &self,
        path: PathBuf,
        period: Duration,
        mut stop: watch::Receiver<bool>,
    ) -> Result<ReloadStats> {
        if period < Duration::from_millis(20) {
            return Err(Error::Limits);
        }
        let toml = path
            .extension()
            .is_some_and(|e| e.eq_ignore_ascii_case("toml"));
        let mut last = None;
        let mut stats = ReloadStats::default();
        while !*stop.borrow() {
            let revision = self.snapshot()?.0;
            let file = path.clone();
            let read = self
                .pool
                .submit(move || read_policy(&file))
                .await?
                .await
                .map_err(|_| Error::Worker)?;
            match read {
                Ok(bytes) if last.as_ref() != Some(&bytes) => {
                    match self.update(revision, &bytes, toml) {
                        Ok(_) => {
                            stats.applied += 1;
                            last = Some(bytes);
                        }
                        Err(Error::Superseded) => {
                            last = Some(bytes);
                        }
                        Err(_) => stats.rejected += 1,
                    }
                }
                Err(_) => stats.rejected += 1,
                _ => {}
            }
            tokio::select! {
             _=tokio::time::sleep(period)=>{},
             status=stop.changed()=>if status.is_err(){break}
            }
        }
        Ok(stats)
    }
    async fn schedule(&self, raw: Vec<u8>, snapshot: (u64, Arc<Redactor>)) -> Result<Pending> {
        self.pool
            .submit(move || {
                let (rev, engine) = snapshot;
                let mut buf = Vec::new();
                let stats = engine
                    .redact_into(&raw, &mut buf)
                    .map_err(|_| Error::Record)?;
                Ok((
                    String::from_utf8(buf).map_err(|_| Error::Record)?,
                    stats,
                    rev,
                ))
            })
            .await
    }
    /// All or error. Split into at most workers chunks, and join in source order.
    pub async fn batch(&self, records: Vec<Vec<u8>>) -> Result<(Vec<String>, ProcessingStats)> {
        let (_, engine) = self.snapshot()?;
        let opts = self.opts;
        let total = records
            .iter()
            .try_fold(0usize, |a, b| a.checked_add(b.len()))
            .ok_or(Error::Limits)?;
        if total > opts.max_bytes || records.len() > opts.max_records {
            return Err(Error::Limits);
        }
        let n = records.len();
        let width = n.div_ceil(opts.workers).max(1);
        let mut iter = records.into_iter();
        let mut jobs = Vec::new();
        // Count retained output across the entire batch. Only in-progress
        // records may temporarily use space beyond this payload budget.
        let budget = Arc::new(AtomicUsize::new(opts.max_bytes));
        while iter.len() > 0 {
            let rows: Vec<_> = iter.by_ref().take(width).collect();
            let engine = Arc::clone(&engine);
            let budget = Arc::clone(&budget);
            jobs.push(
                self.pool
                    .submit(move || {
                        let mut counts = ProcessingStats::default();
                        let mut output = Vec::with_capacity(rows.len());
                        for record in rows {
                            let mut clean = Vec::new();
                            counts.merge(
                                engine
                                    .redact_into(&record, &mut clean)
                                    .map_err(|_| Error::Record)?,
                            );
                            reserve_output(&budget, clean.len())?;
                            output.push(String::from_utf8(clean).map_err(|_| Error::Record)?);
                        }
                        Ok((output, counts))
                    })
                    .await?,
            );
        }
        let mut output = Vec::with_capacity(n);
        let mut stats = ProcessingStats::default();
        for task in jobs {
            let (rows, counts) = task.await.map_err(|_| Error::Worker)??;
            stats.merge(counts);
            output.extend(rows);
        }
        Ok((output, stats))
    }
    /// Stop accepting records on true or channel close. Finish admitted records and flush.
    /// A partial, unterminated line is discarded on shutdown and accepted on normal EOF.
    pub async fn stream<R: AsyncBufRead + Unpin, W: AsyncWrite + Unpin>(
        &self,
        mut input: R,
        mut output: W,
        mut stop: watch::Receiver<bool>,
    ) -> Result<StreamStats> {
        let mut stats = StreamStats::default();
        let mut queue: VecDeque<Pending> = VecDeque::new();
        let mut raw = Vec::new();
        let mut reading = true;

        while reading || !queue.is_empty() {
            if reading && (*stop.borrow() || stop.has_changed().is_err()) {
                reading = false;
                stats.stopped = true;
                continue;
            }
            let remaining = self.opts.max_bytes / self.opts.workers + 2 - raw.len();
            tokio::select! {
              biased;
              changed=stop.changed(), if reading=>{
                if changed.is_err()||*stop.borrow(){reading=false;stats.stopped=true;}
              }
              result=async {queue.front_mut().expect("nonempty queue").await},if !queue.is_empty()=>{
                queue.pop_front();
                let (text,counts,revision)=result.map_err(|_|Error::Worker)??;
                output.write_all(text.as_bytes()).await.map_err(|_|Error::Output)?;
                output.write_all(b"\n").await.map_err(|_|Error::Output)?;
                output.flush().await.map_err(|_|Error::Output)?;
                stats.totals.merge(counts);
                stats.last_revision=Some(revision);
              }
              read=async{(&mut input).take(remaining as u64).read_until(b'\n',&mut raw).await},if reading && queue.len()<self.opts.workers=>{
                let bytes=read.map_err(|_|Error::Input)?;
                if bytes==0 && raw.is_empty(){reading=false;continue}
                let snapshot=self.snapshot()?;
                if raw.last()==Some(&b'\n'){raw.pop();if raw.last()==Some(&b'\r'){raw.pop();}}
                else{reading=false;}
                if raw.len()>snapshot.1.limits().max_record_size{return Err(Error::Limits)}
                if raw.iter().all(u8::is_ascii_whitespace){raw.clear();continue}
                queue.push_back(self.schedule(std::mem::take(&mut raw),snapshot).await?);
              }
            }
        }
        output.flush().await.map_err(|_| Error::Output)?;
        Ok(stats)
    }
}
// Each chunk shares this monotonically decreasing counter. Only the numeric
// limit is synchronized here. Result delivery goes through the reply channel.
fn reserve_output(budget: &AtomicUsize, bytes: usize) -> Result<()> {
    let mut remaining = budget.load(Ordering::Relaxed);
    loop {
        let next = remaining.checked_sub(bytes).ok_or(Error::Limits)?;
        match budget.compare_exchange_weak(remaining, next, Ordering::Relaxed, Ordering::Relaxed) {
            Ok(_) => return Ok(()),
            Err(current) => remaining = current,
        }
    }
}

fn read_policy(path: &Path) -> Result<Vec<u8>> {
    if !path.is_file() {
        return Err(Error::Configuration);
    }
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|f| f.take(CONFIG_BYTES as u64 + 1).read_to_end(&mut bytes))
        .map_err(|_| Error::Configuration)?;
    if bytes.len() > CONFIG_BYTES {
        return Err(Error::Configuration);
    }
    Ok(bytes)
}
