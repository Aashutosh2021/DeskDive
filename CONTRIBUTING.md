# Contributing to DeskDive

Thanks for wanting to help improve DeskDive.

## Before writing code

Open an issue first to align on bug reports, Windows or macOS hardware verification, model adapters, or protocol changes before opening a pull request. Unsolicited, mass-generated pull requests without reproduction steps or local verification will be closed.

Especially welcome right now:
- Live hardware verification reports and fixes on **Windows** and **macOS** (both cross-compile cleanly in Rust; primary live X11 tests run on Linux today).
- Linux **Wayland** feature-gated desktop and overlay work.
- Grounding coordinate calibration fixes and new local/cloud model profiles tested against `deskdive bench --output runs/`.

## Development requirements

Run the full local suite before submitting a pull request:

```sh
cargo test --locked
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
```

If you touch shell installers or Python CUDA workers:

```sh
sh -n scripts/install.sh
```

Please include exact hardware/OS details and the command outputs you observed. Never commit API keys, model weights, virtual environments, or screen recordings.

## Licensing

DeskDive is dual-licensed under `MIT OR Apache-2.0`. Contributions are accepted under those same terms, and all third-party dependencies must remain license-compatible (no GPL code in the main crate).
