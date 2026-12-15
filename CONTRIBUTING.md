# Contributing to DeskDive

## Pull requests

Keep each PR focused on one concern. Open an issue before adding a backend,
introducing a config format, or changing a protocol. Link every PR in a series
to the same issue.

## Architecture

- Implement desktop, HUD, and audio changes behind [`DesktopBackend`](src/desktop/mod.rs),
  [`Overlay`](src/overlay/mod.rs), and [`AudioBackend`](src/audio/mod.rs).
  Keep model adapters behind [`Brain`, `Motor`, and `Verify`](src/models/mod.rs).
- Keep platform code in target-specific modules. Gate Wayland and compositor
  support behind `--features wayland`. Report unsupported capabilities in
  `Capabilities` and `deskdive doctor`.
- Keep the default release build near 16 MB as a single binary. Record the
  release-size impact of new dependencies in the PR.

## Safety and protocols

- Physical mouse or keyboard input must let the user take over immediately.
  HUD `Stop` and double-Escape must release held inputs. Leave `input_injection`
  unavailable on backends that cannot demonstrate both guarantees.
- Destructive actions require a physical click on `Confirm` in the local HUD.
  MCP requests, model output, and synthetic input must never bypass this gate.
- Exclude the HUD from screenshots and restore it after capture, including on
  error or cancellation.
- `deskdive mcp` owns stdin and stdout. Write only newline-delimited JSON-RPC
  to stdout, send diagnostics to stderr, and never prompt on a TTY.
- External command backends are opt-in through validated local TOML. Pass
  arguments as argv arrays and forbid `sh -c` interpolation. Bound execution
  time, reap child processes, and use environment variable names for credentials.

## Verification

Use Rust 1.89 or newer. Run these checks for your platform before submitting.

```sh
cargo fmt --all --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
sh -n scripts/install.sh
```

On Linux, use Xvfb for the tests and check the Wayland feature build as well.

```sh
cargo clippy --locked --all-targets --features wayland -- -D warnings
xvfb-run -a cargo test --locked
xvfb-run -a cargo test --locked --features wayland
```

Report the OS, hardware or compositor, and observed results for real desktop
testing. Include commands and results for automated tests, mocks, builds, and
lints, and say what remains unverified. AI-assisted PRs are welcome. Briefly
disclose the assistance and have a human review the full diff line by line
before submitting. Never commit API keys, model weights, virtual environments,
or screen recordings.

## Licensing

Contributions are licensed under `MIT OR Apache-2.0`. Keep direct and transitive
dependencies compatible with both licenses and exclude GPL and AGPL dependencies.
The core binary must run without Python or Node.js.
