use std::io::{self, Write};
use std::path::PathBuf;
use std::process::ExitCode;
use std::sync::Arc;

use clap::{Parser, Subcommand};
use deskdive::{
    audio, bench,
    control::{self, ControlHandle},
    desktop::{self, DesktopBackend},
    mcp,
    models::{
        ModelBundle,
        routing::{self, RoutingConfig},
    },
    overlay::{self, Overlay},
};
use tracing_subscriber::{EnvFilter, Layer, layer::SubscriberExt, util::SubscriberInitExt};

mod doctor;
#[cfg(target_os = "linux")]
mod headless;
mod interactive;

type Error = Box<dyn std::error::Error + Send + Sync>;

macro_rules! examples {
    ($($command:literal),+ $(,)?) => {
        concat!("EXAMPLES", $("\n  deskdive ", $command,)+ "\n\nDocumentation  ", env!("CARGO_PKG_HOMEPAGE"))
    };
}

#[derive(Parser)]
#[command(version, about = "Control your desktop with text or voice.",
    after_help = examples!("doctor", "run --text-only", "mcp --print-config"))]
struct Cli {
    /// Load model routes and profiles from a TOML file.
    #[arg(long, global = true, value_name = "TOML")]
    config: Option<PathBuf>,

    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Start an interactive session. Type quit or press Escape twice to stop.
    ///
    /// With no configuration file, voice uses Gemini Live when available.
    /// Typed sessions prefer DeepSeek. Set GEMINI_API_KEY or DEEPSEEK_API_KEY
    /// in your environment or ~/.config/deskdive/env. The selected model
    /// receives your commands and screen captures when a display is connected.
    #[command(after_help = examples!("run", "run --text-only --prompt \"Describe the active window.\""))]
    Run {
        /// Start with this command.
        #[arg(long, value_name = "TEXT")]
        prompt: Option<String>,
        /// Disable microphone input and audio playback.
        #[arg(long)]
        text_only: bool,
        /// Hide the HUD. With no display, only conversation is available.
        #[arg(long)]
        headless: bool,
    },
    /// Check the desktop, audio tools, local workers and model configuration.
    #[command(after_help = examples!("doctor", "doctor --json | jq .", "doctor --config deskdive.example.toml"))]
    Doctor {
        /// Print one JSON report with checks and suggested fixes.
        #[arg(long)]
        json: bool,
    },
    /// Measure capture and selected models. Writes JSONL, JSON and CSV reports.
    #[command(after_help = examples!("bench --output runs/local", "bench --output runs/local --json | jq ."))]
    Bench {
        /// Directory for the benchmark reports.
        #[arg(long, value_name = "DIR")]
        output: PathBuf,
        /// Include OS-GUI-20. This moves the pointer and draws on the desktop.
        #[arg(long)]
        gui: bool,
        /// Also write the summary.json array to stdout.
        #[arg(long)]
        json: bool,
    },
    /// Serve desktop tools over line-delimited JSON-RPC on standard I/O.
    #[command(after_help = examples!("mcp --print-config", "mcp", "mcp --config deskdive.example.toml"))]
    Mcp {
        /// Print an OpenCode stdio server configuration and exit.
        #[arg(long)]
        print_config: bool,
    },
}

impl Cli {
    fn routes(&self) -> Result<RoutingConfig, Error> {
        let text_only = matches!(
            self.command,
            Command::Run {
                text_only: true,
                ..
            }
        );
        let mut config = match &self.config {
            Some(file) => RoutingConfig::from_file(file)?,
            None if matches!(self.command, Command::Run { .. } | Command::Doctor { .. }) => {
                RoutingConfig::interactive(text_only)
            }
            None => RoutingConfig::default(),
        };
        if text_only {
            config.routing.speech = "disabled".into();
        }
        Ok(config)
    }
}

async fn session(
    desktop: Arc<dyn DesktopBackend>,
    models: ModelBundle,
    headless: bool,
    sound: bool,
) -> Result<ControlHandle, Error> {
    let overlay: Arc<dyn Overlay> = if headless {
        Arc::new(overlay::NoopOverlay)
    } else {
        overlay::platform_overlay()?
    };
    let audio =
        if sound && (models.capabilities.speech_input || models.capabilities.brain_audio_output) {
            Some(audio::platform_audio()?)
        } else {
            None
        };
    Ok(control::start_control(Default::default(), desktop, overlay, audio, models).await?)
}

async fn execute(cli: Cli) -> Result<(), Error> {
    if let Command::Doctor { json } = cli.command {
        return doctor::run(cli.routes(), json).await;
    }
    let config = cli.routes()?;
    let models = routing::build_models(&config)?;
    #[cfg(target_os = "linux")]
    let desktop: Arc<dyn DesktopBackend> = if matches!(
        cli.command,
        Command::Mcp { .. } | Command::Run { headless: true, .. }
    ) && std::env::var_os("DISPLAY")
        .is_none_or(|d| d.is_empty())
    {
        tracing::warn!("DISPLAY is unset. Desktop actions are unavailable.");
        Arc::new(headless::NoDisplay)
    } else {
        desktop::platform_desktop()?
    };
    #[cfg(not(target_os = "linux"))]
    let desktop = desktop::platform_desktop()?;
    match cli.command {
        Command::Run {
            prompt,
            text_only,
            headless,
        } => {
            if config.routing.brain == "disabled" {
                eprintln!(
                    "No brain selected. Set DEEPSEEK_API_KEY or GEMINI_API_KEY, or choose a profile with --config."
                );
            }
            let control = session(desktop, models, headless, !text_only).await?;
            let result = interactive::run(&control, prompt).await;
            control.stop().await?;
            result?;
        }
        Command::Bench { output, gui, json } => {
            let control = if gui {
                Some(session(desktop.clone(), models.clone(), false, false).await?)
            } else {
                None
            };
            let result = bench::run_benchmarks(&output, &*desktop, &models, control.as_ref()).await;
            if let Some(control) = control {
                control.stop().await?;
            }
            result?;
            if json {
                let mut report = std::fs::File::open(output.join(bench::SUMMARY_JSON))?;
                let mut stdout = io::stdout().lock();
                io::copy(&mut report, &mut stdout)?;
                writeln!(stdout)?;
            } else {
                println!("Saved benchmark reports to {}", output.display());
            }
        }
        Command::Mcp { .. } => {
            let headless = !desktop.capabilities().capture;
            let control = session(desktop, models, headless, false).await?;
            tracing::info!("MCP ready on standard I/O");
            let result = mcp::serve_stdio(control.clone()).await;
            control.stop().await?;
            result?;
        }
        Command::Doctor { .. } => unreachable!(),
    }
    Ok(())
}

fn start(cli: Cli) -> Result<(), Error> {
    tokio::runtime::Runtime::new()?.block_on(execute(cli))
}

fn dispatch(cli: Cli) -> Result<(), Error> {
    // Printing a config must not start AppKit, initialize a desktop, or read credentials.
    if matches!(cli.command, Command::Mcp { print_config: true }) {
        let mut command = vec![
            std::env::current_exe()?.canonicalize()?,
            PathBuf::from("mcp"),
        ];
        if let Some(file) = cli.config {
            command.extend([PathBuf::from("--config"), std::path::absolute(file)?]);
        }
        let config = serde_json::json!({"mcp":{"servers":{"deskdive":{
            "type":"local", "command":serde_json::to_value(command)?
        }}}});
        let mut stdout = io::stdout().lock();
        serde_json::to_writer_pretty(&mut stdout, &config)?;
        writeln!(stdout)?;
        return Ok(());
    }
    // Keep both the JSON-RPC channel and third-party protocol payloads out of logs.
    tracing_subscriber::registry()
        .with(EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("warn")))
        .with(
            tracing_subscriber::fmt::layer()
                .with_writer(std::io::stderr)
                .with_ansi(false)
                .without_time()
                .with_filter(tracing_subscriber::filter::filter_fn(|meta| {
                    meta.target().starts_with("deskdive")
                })),
        )
        .init();
    #[cfg(target_os = "macos")]
    {
        deskdive::overlay::run_with_appkit(move || start(cli))?
    }
    #[cfg(not(target_os = "macos"))]
    start(cli)
}

fn main() -> ExitCode {
    match dispatch(Cli::parse()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("DeskDive: {e}");
            ExitCode::FAILURE
        }
    }
}
