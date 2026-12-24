//! Fixed workers owned by a Processor and its clones. A permit bounds queued
//! plus running jobs. It does not depend on Tokio retiring an idle thread.
use crate::{Error, Result};
use std::{
    panic::{AssertUnwindSafe, catch_unwind},
    sync::{Arc, Mutex, mpsc},
    thread,
};
use tokio::sync::{Semaphore, oneshot};

type Job = Box<dyn FnOnce() + Send>;

pub(super) struct Pool {
    tx: mpsc::SyncSender<Job>,
    permits: Arc<Semaphore>,
}

impl Pool {
    pub(super) fn new(size: usize) -> Result<Self> {
        let (tx, rx) = mpsc::sync_channel::<Job>(size);
        let rx = Arc::new(Mutex::new(rx));
        for id in 0..size {
            let rx = Arc::clone(&rx);
            // Closing the last sender wakes receivers, including on partial
            // construction failure. Workers never hold an owning Pool handle.
            thread::Builder::new()
                .name(format!("logveil-{id}"))
                .spawn(move || {
                    loop {
                        let next = match rx.lock() {
                            Ok(queue) => queue.recv(),
                            Err(_) => break,
                        };
                        let Ok(job) = next else { break };
                        // Unwinding closes the result channel and releases capacity.
                        let _ = catch_unwind(AssertUnwindSafe(job));
                    }
                })
                .map_err(|_| Error::Worker)?;
        }
        Ok(Self {
            tx,
            permits: Arc::new(Semaphore::new(size)),
        })
    }

    pub(super) async fn submit<T: Send + 'static>(
        &self,
        task: impl FnOnce() -> T + Send + 'static,
    ) -> Result<oneshot::Receiver<T>> {
        let permit = Arc::clone(&self.permits)
            .acquire_owned()
            .await
            .map_err(|_| Error::Worker)?;
        let (tx, rx) = oneshot::channel();
        self.tx
            .try_send(Box::new(move || {
                let _permit = permit;
                if !tx.is_closed() {
                    let _ = tx.send(task());
                }
            }))
            .map_err(|_| Error::Worker)?;
        Ok(rx)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Duration;

    #[tokio::test]
    async fn cancelled_running_job_retains_capacity_until_completion() {
        let pool = Pool::new(1).unwrap();
        let (started, ready) = oneshot::channel();
        let (release, wait) = mpsc::channel();
        let reply = pool
            .submit(move || {
                started.send(thread::current().id()).unwrap();
                wait.recv_timeout(Duration::from_secs(5)).unwrap();
            })
            .await
            .unwrap();
        let id = ready.await.unwrap();
        drop(reply);
        assert!(
            tokio::time::timeout(Duration::from_millis(20), pool.submit(|| ()))
                .await
                .is_err()
        );
        release.send(()).unwrap();
        let next = pool.submit(|| thread::current().id()).await.unwrap();
        assert_eq!(next.await.unwrap(), id);
    }

    #[tokio::test]
    async fn workers_survive_unwind_and_drain_on_close() {
        let pool = Pool::new(1).unwrap();
        let failed = pool
            .submit(|| panic!("synthetic task failure"))
            .await
            .unwrap();
        assert!(failed.await.is_err());
        let reply = pool.submit(|| 42).await.unwrap();
        drop(pool);
        assert_eq!(reply.await.unwrap(), 42);
    }
}
