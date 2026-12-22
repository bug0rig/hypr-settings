"""Pending/applied settings state shared by every page."""

from __future__ import annotations

import copy
from typing import Any

from PySide6.QtCore import QObject, Signal

from .schema import FIELDS_BY_KEY, LEAVES, LEAVES_BY_NAME, default_animations, default_values, fields_for


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


class AppState(QObject):
    valueChanged = Signal(str, object)
    animationChanged = Signal(str, str, object)
    dirtyChanged = Signal(bool, int)
    resetRequested = Signal()
    dataChanged = Signal()

    def __init__(self, snapshot: dict[str, Any]) -> None:
        super().__init__()
        self.snapshot: dict[str, Any] = {}
        self.baseline_values: dict[str, Any] = {}
        self.pending_values: dict[str, Any] = {}
        self.baseline_animations: dict[str, dict[str, Any]] = {}
        self.pending_animations: dict[str, dict[str, Any]] = {}
        self.curves: list[str] = ["default"]
        self._dirty = False
        self._dirty_count = 0
        self.load(snapshot)

    # ------------------------------------------------------------------ loading

    def load(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot
        self.baseline_values = copy.deepcopy(snapshot.get("values") or default_values())
        self.pending_values = copy.deepcopy(self.baseline_values)
        self.baseline_animations = copy.deepcopy(snapshot.get("animations") or default_animations())
        self.pending_animations = copy.deepcopy(self.baseline_animations)
        curves = list(snapshot.get("curves") or ["default"])
        for state in self.pending_animations.values():
            bez = state.get("bezier") or "default"
            if bez not in curves:
                curves.append(bez)
        self.curves = curves
        self._refresh_dirty()
        self.resetRequested.emit()
        self.dataChanged.emit()

    def update_data(self, snapshot: dict[str, Any]) -> None:
        """Refresh read-only data (monitors, binds, files, errors) without touching pending edits."""
        self.snapshot.update({k: v for k, v in snapshot.items() if k not in ("values", "animations")})
        if "curves" in snapshot:
            curves = list(snapshot["curves"])
            for state in self.pending_animations.values():
                bez = state.get("bezier") or "default"
                if bez not in curves:
                    curves.append(bez)
            self.curves = curves
        self.dataChanged.emit()

    # ------------------------------------------------------------------- values

    def set_value(self, key: str, value: Any) -> None:
        if key not in self.pending_values:
            return
        if _same(self.pending_values[key], value):
            return
        self.pending_values[key] = value
        self._refresh_dirty()
        self.valueChanged.emit(key, value)

    def set_animation(self, leaf: str, prop: str, value: Any) -> None:
        if leaf not in self.pending_animations:
            return
        if _same(self.pending_animations[leaf].get(prop), value):
            return
        self.pending_animations[leaf][prop] = value
        self._refresh_dirty()
        self.animationChanged.emit(leaf, prop, value)

    def revert(self) -> None:
        self.pending_values = copy.deepcopy(self.baseline_values)
        self.pending_animations = copy.deepcopy(self.baseline_animations)
        self._refresh_dirty()
        self.resetRequested.emit()

    # ------------------------------------------------------------------- resets

    def reset_keys(self, keys: list[str] | tuple[str, ...]) -> None:
        defaults = default_values()
        for key in keys:
            if key in defaults:
                self.pending_values[key] = defaults[key]
        self._refresh_dirty()
        self.resetRequested.emit()

    def reset_section(self, page: str, section: str) -> None:
        keys = [f.key for f in fields_for(page) if f.section == section]
        self.reset_keys(keys)

    def reset_page(self, page: str) -> None:
        keys = [f.key for f in fields_for(page)]
        self.reset_keys(keys)

    def reset_animations(self, include_master: bool = False) -> None:
        defaults = default_animations()
        for leaf in LEAVES:
            self.pending_animations[leaf.name] = copy.deepcopy(defaults[leaf.name])
        if include_master:
            self.pending_values["animations.enabled"] = FIELDS_BY_KEY["animations.enabled"].default
            self.pending_values["animations.workspace_wraparound"] = FIELDS_BY_KEY[
                "animations.workspace_wraparound"
            ].default
        self._refresh_dirty()
        self.resetRequested.emit()

    # -------------------------------------------------------------------- dirty

    def _refresh_dirty(self) -> None:
        count = 0
        for key, value in self.pending_values.items():
            if not _same(value, self.baseline_values.get(key)):
                count += 1
        for leaf in LEAVES:
            pending = self.pending_animations.get(leaf.name, {})
            baseline = self.baseline_animations.get(leaf.name, {})
            for prop in ("enabled", "speed", "style", "bezier"):
                if not _same(pending.get(prop), baseline.get(prop)):
                    count += 1
        changed = count != self._dirty_count or (count > 0) != self._dirty
        self._dirty_count = count
        self._dirty = count > 0
        if changed:
            self.dirtyChanged.emit(self._dirty, self._dirty_count)

    @property
    def dirty(self) -> bool:
        return self._dirty

    @property
    def dirty_count(self) -> int:
        return self._dirty_count

    def export(self) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
        return copy.deepcopy(self.pending_values), copy.deepcopy(self.pending_animations)

    # ------------------------------------------------------------- convenience

    def preview_values(self) -> dict[str, Any]:
        return self.pending_values

    def value(self, key: str) -> Any:
        return self.pending_values.get(key, FIELDS_BY_KEY[key].default if key in FIELDS_BY_KEY else None)

    def animation(self, leaf: str) -> dict[str, Any]:
        return self.pending_animations.get(
            leaf, {"enabled": True, "speed": 5.0, "style": "", "bezier": "default"}
        )
