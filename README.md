# win-dev-doctor (`wdd`)

> Fast, modular CLI doctor for Windows developers — diagnose `PATH`, kill stuck ports, check Windows dev config, and reclaim gigabytes of cache space in seconds.

[![CI](https://github.com/reillywalter/win-dev-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/reillywalter/win-dev-doctor/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Why?

Developing on Windows comes with recurring friction:
- *"Port 3000 is already in use"* -> hunting PIDs with `netstat -ano | findstr` + Task Manager.
- Broken, duplicated, or shadowed `python.exe` / `node.exe` entries in `PATH`.
- `MAX_PATH` (260-char) crashes in `git`, `cargo`, `pip`, or `node_modules`.
- Symlink errors because Developer Mode is off.
- Gigabytes silently buried in `pip`, `uv`, `npm`, `pnpm`, `cargo`, and `gradle` caches.

**`wdd`** catches and fixes all of them from one tiny, fast CLI.

## Install

```powershell
# With uv (recommended)
uv tool install win-dev-doctor

# Or with pip
pip install win-dev-doctor
```

## Usage

### Run all health checks
```powershell
wdd check
wdd check --verbose
wdd check --only path,long-paths,git
wdd check --json
```

### Inspect & kill stuck ports
```powershell
wdd ports              # Common dev ports (3000, 5173, 8000, 8080, ...)
wdd ports --all        # Every listening TCP port
wdd kill 3000          # Gracefully terminate whatever owns port 3000
wdd kill 3000 -f -y    # Force-kill without prompt
```

### Audit your Windows `PATH`
```powershell
wdd path               # Missing dirs, duplicates, shadowed binaries
wdd path --all         # Full resolution order
```

### Reclaim developer cache space
```powershell
wdd clean --dry-run    # Preview pip, uv, npm, pnpm, yarn, cargo, ruff, gradle caches
wdd clean              # Interactive cleanup
wdd clean -t pip,uv -y # Clean specific caches immediately
```

### List available modular checks
```powershell
wdd list
```

## Built-in Checks

| ID | Category | What it checks |
|---|---|---|
| `path` | environment | Missing folders, duplicate entries, shadowed dev binaries in `PATH` |
| `env` | environment | `TEMP`/`TMP` validity, global `PYTHONHOME`/`PYTHONPATH` leaks, active proxies |
| `long-paths` | windows | `LongPathsEnabled` registry flag (`>260` char paths) |
| `symlinks` | windows | Developer Mode & non-admin symlink creation |
| `tools` | toolchain | Installed versions of `git`, `python`, `uv`, `node`, `rustc`, `go`, `docker`, `winget`, `pwsh` |
| `git` | toolchain | Global identity, `core.longpaths`, `core.autocrlf` |
| `wsl` | windows | WSL availability and installed Linux distros |
| `ports` | runtime | Active processes occupying common local dev ports |
| `caches` | disk | Reclaimable disk space across package manager caches |
| `defender` | performance | Windows Defender exclusions for common dev folders |

## Contributing (1 File = 1 Check)

Want to add a check for Docker, MSVC Build Tools, SSH Agent, Windows Defender exclusions, or Scoop?

Drop a single file in `src/win_dev_doctor/checks/` subclassing `BaseCheck` — the registry discovers it automatically. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
