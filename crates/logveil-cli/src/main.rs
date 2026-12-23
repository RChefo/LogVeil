//! Keep machine output isolated from parser and file diagnostics.
use clap::{Parser, Subcommand, ValueEnum, error::ErrorKind};
use logveil_config::{CONFIG_BYTES, Config, TEMPLATE};
use logveil_core::{Mode, Redactor};
use std::{
    fs::File,
    io::{self, BufRead, BufReader, BufWriter, Read, Write},
    path::{Path, PathBuf},
    process::ExitCode,
};

#[derive(Parser)]
#[command(
    name = "logveil",
    version,
    about = "Redact JSON events locally. Never overwrites files."
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Create a strict starter policy.
    Init {
        #[arg(short, long, default_value = "logveil.toml")]
        output: PathBuf,
    },
    /// Check policy syntax, limits and rules without processing logs.
    ValidateConfig {
        #[arg(short, long, default_value = "logveil.toml")]
        config: PathBuf,
    },
    /// Read a file or stdin. Defaults to NDJSON except for .json files.
    Redact {
        input: Option<PathBuf>,
        #[arg(short, long)]
        output: Option<PathBuf>,
        #[arg(short, long)]
        config: Option<PathBuf>,
        #[arg(long)]
        format: Option<Format>,
        #[arg(long)]
        profile: Option<Profile>,
        /// Add a field to fully redact. Repeat for more fields.
        #[arg(long = "field")]
        fields: Vec<String>,
        /// Print aggregate counters to stderr on success.
        #[arg(long)]
        stats: bool,
    },
}

#[derive(Clone, Copy, ValueEnum)]
enum Format {
    Json,
    Ndjson,
}
#[derive(Clone, Copy, ValueEnum)]
enum Profile {
    Standard,
    Strict,
    Custom,
}

enum Failure {
    Config(logveil_config::Error),
    Record(u64, logveil_core::Error),
    Io,
    Create,
}
impl From<io::Error> for Failure {
    fn from(_: io::Error) -> Self {
        Self::Io
    }
}
impl From<logveil_config::Error> for Failure {
    fn from(e: logveil_config::Error) -> Self {
        Self::Config(e)
    }
}

fn json_file(path: &Path) -> bool {
    path.extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("json"))
}
fn load(path: &Path) -> Result<Config, Failure> {
    let mut bytes = vec![];
    File::open(path)?
        .take(CONFIG_BYTES as u64 + 1)
        .read_to_end(&mut bytes)?;
    Ok(if json_file(path) {
        Config::from_json(&bytes)?
    } else {
        Config::from_toml(&bytes)?
    })
}

fn create(path: &Path) -> Result<File, Failure> {
    let mut options = File::options();
    options.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    options.open(path).map_err(|_| Failure::Create)
}

fn process(
    mut reader: impl BufRead,
    mut writer: impl Write,
    format: Format,
    engine: &Redactor,
    live: bool,
) -> Result<logveil_core::ProcessingStats, Failure> {
    if matches!(format, Format::Ndjson) {
        return engine
            .redact_ndjson(reader, writer, live)
            .map_err(|error| match error.kind {
                logveil_core::Failure::Record(e) => Failure::Record(error.record, e),
                _ => Failure::Io,
            });
    }
    let mut buf = Vec::new();
    reader
        .by_ref()
        .take(engine.limits().max_record_size as u64 + 1)
        .read_to_end(&mut buf)?;
    let mut clean = Vec::new();
    let counts = engine
        .redact_into(&buf, &mut clean)
        .map_err(|e| Failure::Record(1, e))?;
    clean.push(b'\n');
    writer.write_all(&clean)?;
    writer.flush()?;
    Ok(counts)
}

fn execute(command: Command) -> Result<(), Failure> {
    match command {
        Command::Init { output } => {
            let mut file = create(&output)?;
            if json_file(&output) {
                file.write_all(b"{\"redaction\":{\"mode\":\"strict\"}}\n")?;
            } else {
                file.write_all(TEMPLATE.as_bytes())?;
            }
            eprintln!("Configuration created.");
        }
        Command::ValidateConfig { config } => {
            load(&config)?.compile()?;
            eprintln!("Configuration valid.");
        }
        Command::Redact {
            input,
            output,
            config,
            format,
            profile,
            fields,
            stats,
        } => {
            let mut settings = match config {
                Some(path) => load(&path)?,
                None => Config::default(),
            };
            if let Some(profile) = profile {
                settings.redaction.mode = match profile {
                    Profile::Strict => Mode::Strict,
                    Profile::Standard => Mode::Standard,
                    Profile::Custom => Mode::Custom,
                };
            }
            settings.redaction.fields.extend(fields);
            let engine = settings.compile()?;
            let format = format.unwrap_or_else(|| {
                if input.as_deref().is_some_and(json_file) {
                    Format::Json
                } else {
                    Format::Ndjson
                }
            });
            let reader: Box<dyn BufRead> = match input {
                Some(path) if path != Path::new("-") => Box::new(BufReader::new(File::open(path)?)),
                _ => Box::new(io::stdin().lock()),
            };
            let counts = match output {
                Some(path) => process(
                    reader,
                    BufWriter::with_capacity(65536, create(&path)?),
                    format,
                    &engine,
                    false,
                )?,
                None => process(reader, io::stdout().lock(), format, &engine, true)?,
            };
            if stats {
                eprintln!(
                    "records={} matched={} changed={} removed={}",
                    counts.records, counts.matched, counts.changed, counts.removed
                );
            }
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    let args = match Cli::try_parse() {
        Ok(cli) => cli,
        Err(error)
            if matches!(
                error.kind(),
                ErrorKind::DisplayHelp | ErrorKind::DisplayVersion
            ) =>
        {
            return if error.print().is_ok() {
                ExitCode::SUCCESS
            } else {
                ExitCode::from(4)
            };
        }
        Err(_) => {
            eprintln!("Invalid arguments. Run logveil --help.");
            return ExitCode::from(2);
        }
    };
    match execute(args.command) {
        Ok(()) => ExitCode::SUCCESS,
        Err(Failure::Config(error)) => {
            eprintln!("Configuration error: {error}");
            ExitCode::from(2)
        }
        Err(Failure::Record(n, error)) => {
            eprintln!("Record {n}: {error}");
            ExitCode::from(3)
        }
        Err(Failure::Io) => {
            eprintln!("Input or output failed.");
            ExitCode::from(4)
        }
        Err(Failure::Create) => {
            eprintln!("Cannot create file. Use a new writable path.");
            ExitCode::from(4)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stops_reading_on_write_error() {
        let mut data = &b"{}\n{}\n"[..];
        let mut no_space = &mut [][..];
        assert!(matches!(
            process(
                &mut data,
                &mut no_space,
                Format::Ndjson,
                &Redactor::default(),
                true
            ),
            Err(Failure::Io)
        ));
        assert_eq!(data, b"{}\n");
    }
}
