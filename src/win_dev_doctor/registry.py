"""Automatic plugin discovery for checks in `win_dev_doctor.checks`."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Iterable

import win_dev_doctor.checks as checks_pkg
from win_dev_doctor.models import BaseCheck


def discover_checks(selected_ids: Iterable[str] | None = None) -> list[BaseCheck]:
    """Import all modules in `win_dev_doctor.checks` and instantiate BaseCheck subclasses."""
    discovered: dict[str, BaseCheck] = {}

    for module_info in pkgutil.iter_modules(checks_pkg.__path__):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{checks_pkg.__name__}.{module_info.name}")
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseCheck)
                and obj is not BaseCheck
                and not inspect.isabstract(obj)
                and obj.id
            ):
                discovered[obj.id] = obj()

    checks = sorted(discovered.values(), key=lambda c: (c.order, c.id))

    if selected_ids is not None:
        wanted = {cid.strip().lower() for cid in selected_ids if cid.strip()}
        checks = [c for c in checks if c.id.lower() in wanted]

    return checks
