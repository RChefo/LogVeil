//! A controlled substitute used only by the persistent client lifecycle tests.
use std::{
    env,
    fs::OpenOptions,
    io::{self, BufRead, Write},
    process,
    thread::sleep,
    time::Duration,
};

fn main() {
    let args: Vec<_> = env::args().collect();
    let mode = args.windows(2).find(|p| p[0] == "--field").unwrap()[1].as_str();
    let dir = env::var_os("LOGVEIL_TEST_DIRECTORY").unwrap();
    let path = std::path::Path::new(&dir).join(format!("{}.pid", process::id()));
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)
        .unwrap();
    writeln!(file, "{} {}", mode, process::id()).unwrap();
    file.flush().unwrap();
    drop(file);
    let mut lines = io::stdin().lock().lines();
    if mode == "startup" {
        sleep(Duration::from_secs(40));
        return;
    }
    assert!(lines.next().unwrap().unwrap() == "{}");
    if mode == "badprobe" {
        println!("DEMO");
        return;
    }
    println!("{{}}");
    io::stdout().flush().unwrap();
    eprintln!("DEMO");
    if mode == "gone" {
        process::exit(7);
    }
    if lines.next().is_none() {
        if mode == "shutdown" {
            sleep(Duration::from_secs(40));
        }
        return;
    }
    match mode {
        "exchange" => sleep(Duration::from_secs(40)),
        "partial" => print!("{{\"token\":\"DEMO\""),
        _ => process::exit(9),
    }
}
