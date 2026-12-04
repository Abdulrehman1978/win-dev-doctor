"""Detect Node.js version managers and the conflicts between them."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

# Each manager ships one executable that its own installer puts on PATH: the
# nvm-windows one, fnm's, volta's. Windows names them .exe (or .cmd for nvm,
# which installs a batch shim), and a Unix install has them bare, which is what
# the tests use.
MANAGERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("nvm-windows", ("nvm.exe", "nvm.cmd", "nvm")),
    ("fnm", ("fnm.exe", "fnm")),
    ("volta", ("volta.exe", "volta")),
)


def detect_managers(path: str) -> list[tuple[str, str]]:
    """Return the version managers whose executable is on `path`, in PATH order.

    A manager is reported once, at the first directory that holds it.
    """
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for entry in path.split(os.pathsep):
        if not entry:
            continue
        folder = Path(entry)
        try:
            names = {child.name.lower(): child for child in folder.iterdir()}
        except OSError:
            # A directory of PATH that is gone or unreadable says nothing about
            # the managers; PATH health is the check that reports it.
            continue
        for manager, executables in MANAGERS:
            if manager in seen:
                continue
            for executable in executables:
                child = names.get(executable.lower())
                if child is not None:
                    found.append((manager, str(child)))
                    seen.add(manager)
                    break
    return found


class NodeManagersCheck(BaseCheck):
    id = "node-managers"
    name = "Node Version Managers"
    category = "toolchain"
    description = "Detect nvm-windows, fnm and volta, and warn when several of them fight over node."
    order = 35

    def run(self) -> CheckResult:
        found = detect_managers(os.environ.get("PATH", ""))

        if len(found) > 1:
            names = ", ".join(manager for manager, _ in found)
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(found)} Node version managers on PATH: {names}",
                details=[f"{manager}: {resolved}" for manager, resolved in found],
                fix_hint=(
                    "Keep one and take the others off PATH: each writes a `node` shim and "
                    "whichever comes first wins, so `nvm use` or `fnm use` changes the other's node."
                ),
            )

        if found:
            manager, resolved = found[0]
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=f"{manager} on PATH",
                details=[f"{manager}: {resolved}"],
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.INFO,
            summary="No Node version manager on PATH",
            fix_hint=(
                "Install one, e.g. `winget install Schniz.fnm` or `winget install CoreyButler.NVMforWindows`."
            ),
        )
