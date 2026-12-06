"""Check JAVA_HOME validity and whether `java` on PATH matches it."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_INSTALL_HINT = "Install a JDK (e.g. https://adoptium.net/) if you develop with Java, Kotlin, or Android."


def _java_version(executable: str) -> str | None:
    """Return the first line of `java -version` (printed on stderr by most JDKs)."""
    try:
        proc = subprocess.run(
            [executable, "-version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stderr or proc.stdout).strip()
    return output.splitlines()[0] if output else None


def java_home_binary(java_home: Path) -> Path | None:
    """Return the `java` executable inside JAVA_HOME/bin, or None if it is missing."""
    for name in ("java.exe", "java"):
        candidate = java_home / "bin" / name
        if candidate.is_file():
            return candidate
    return None


def _same_file(a: str | Path, b: str | Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


class JavaEnvCheck(BaseCheck):
    id = "java"
    name = "Java (JAVA_HOME)"
    category = "toolchain"
    description = "Check JAVA_HOME validity and whether `java` on PATH matches it."
    order = 37

    def _result(
        self,
        status: Status,
        summary: str,
        details: list[str] | None = None,
        fix_hint: str | None = None,
    ) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=status,
            summary=summary,
            details=details or [],
            fix_hint=fix_hint,
        )

    def run(self) -> CheckResult:
        raw_home = os.environ.get("JAVA_HOME", "").strip().strip('"')
        path_java = shutil.which("java")

        if not raw_home and not path_java:
            return self._result(
                Status.INFO,
                "Java is not installed or not on PATH (skipped)",
                fix_hint=_INSTALL_HINT,
            )

        if not raw_home:
            version = _java_version(path_java) if path_java else None
            if version is None:
                # e.g. the macOS /usr/bin/java stub with no JDK installed behind it.
                return self._result(
                    Status.INFO,
                    "Java is not installed (`java -version` failed and JAVA_HOME is unset) (skipped)",
                    details=[f"java on PATH: {path_java}"],
                    fix_hint=_INSTALL_HINT,
                )
            return self._result(
                Status.WARN,
                "`java` is on PATH but JAVA_HOME is not set",
                details=[f"java on PATH: {path_java}", version],
                fix_hint=(
                    "Set JAVA_HOME to your JDK folder (the one containing `bin\\java.exe`); "
                    "Maven, Gradle, Tomcat, and Android tooling rely on it."
                ),
            )

        java_home = Path(raw_home).expanduser()
        details = [f"JAVA_HOME={java_home}"]
        if not java_home.is_dir():
            return self._result(
                Status.WARN,
                "JAVA_HOME points to a folder that does not exist",
                details=details,
                fix_hint="Point JAVA_HOME at an installed JDK folder (it may be stale after a JDK upgrade).",
            )

        home_java = java_home_binary(java_home)
        if home_java is None:
            return self._result(
                Status.WARN,
                "JAVA_HOME does not contain bin/java; it should point to the JDK root, not its bin folder",
                details=details,
                fix_hint="Set JAVA_HOME to the JDK root folder (the parent of `bin`).",
            )

        home_version = _java_version(str(home_java))
        if home_version is None:
            return self._result(
                Status.WARN,
                f"{home_java} exists but `java -version` failed",
                details=details,
                fix_hint="Reinstall the JDK or point JAVA_HOME at a working installation.",
            )
        details.append(home_version)

        if not path_java:
            return self._result(
                Status.WARN,
                "JAVA_HOME is valid but `java` is not on PATH",
                details=details,
                fix_hint=f"Add {home_java.parent} (or %JAVA_HOME%\\bin) to your user PATH.",
            )

        details.append(f"java on PATH: {path_java}")
        if not _same_file(path_java, home_java):
            path_version = _java_version(path_java)
            if path_version != home_version:
                return self._result(
                    Status.WARN,
                    "`java` on PATH is a different version than JAVA_HOME",
                    details=details + [f"PATH java version: {path_version or 'unknown'}"],
                    fix_hint=(
                        f"Move {home_java.parent} (or %JAVA_HOME%\\bin) before other Java entries in PATH, "
                        "e.g. `C:\\Program Files\\Common Files\\Oracle\\Java\\javapath`."
                    ),
                )

        return self._result(Status.OK, f"{home_version}; JAVA_HOME matches `java` on PATH", details=details)
