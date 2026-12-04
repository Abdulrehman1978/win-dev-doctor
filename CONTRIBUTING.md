# Contributing to `win-dev-doctor`

Thanks for helping make Windows development smoother!

`win-dev-doctor` is built around a **1 file = 1 check** plugin architecture. Adding a new check takes under 5 minutes and requires **zero central registration**.

## Quickstart (Dev Setup)

```powershell
git clone https://github.com/reillywalter/win-dev-doctor.git
cd win-dev-doctor
uv sync --extra dev
uv run pytest
uv run wdd check
```

## Adding a New Check

1. Create a new file in `src/win_dev_doctor/checks/<your_check>.py`.
2. Subclass `BaseCheck` from `win_dev_doctor.models`:

```python
from win_dev_doctor.models import BaseCheck, CheckResult, Status


class MyToolCheck(BaseCheck):
    id = "my-tool"
    name = "My Tool Check"
    category = "toolchain"
    description = "Verify My Tool is configured properly on Windows."
    order = 80

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="Everything looks good",
        )
```

3. Verify it is auto-discovered:

```powershell
uv run wdd list
uv run wdd check --only my-tool
```

4. Add a unit test under `tests/` and run:

```powershell
uv run ruff check src tests
uv run pytest
```

5. Open a Pull Request!

## Human & AI-Assisted Contributions

Whether you write every line by hand or pair with an AI coding assistant (Claude Code, Cursor, Copilot, Codex, etc.), your PR is welcome here.

Just make sure that before opening a PR:
- You read through the diff and understand what it changes.
- Your code matches the existing repo style (concise, focused, no extra clutter).
- You run `uv run ruff check src tests` and `uv run pytest` locally, and mention in the PR description if you tested on Windows or via mocks on Linux/macOS.

## Ideas for Good First Checks
- `msvc`: Check Visual Studio Build Tools / C++ linker availability for Rust & Python native wheels.
- `docker`: Check Docker Desktop / WSL2 `.wslconfig` memory limits.
- `ssh`: Verify Windows OpenSSH Agent service status.
- `winget`: Check outdated developer packages via `winget upgrade`.
- `defender`: Check if dev workspace folders have Windows Defender exclusions.
- `powershell`: Check PowerShell execution policy and profile load time.
