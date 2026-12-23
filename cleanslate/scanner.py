"""Read-only discovery of conservative Windows temporary/cache candidates."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Candidate:
    path: Path
    category: str
    size: int
    modified_ns: int

    @property
    def display_path(self) -> str:
        return str(self.path)


@dataclass(frozen=True)
class ScanResult:
    candidates: tuple[Candidate, ...]
    inaccessible: int
    scanned_roots: tuple[tuple[str, str], ...]

    @property
    def total_bytes(self) -> int:
        return sum(item.size for item in self.candidates)

    @property
    def total_files(self) -> int:
        return len(self.candidates)

    def by_category(self) -> dict[str, tuple[int, int]]:
        result: dict[str, tuple[int, int]] = {}
        for item in self.candidates:
            count, size = result.get(item.category, (0, 0))
            result[item.category] = (count + 1, size + item.size)
        return result


def _default_roots(env: dict[str, str] | None = None) -> list[tuple[str, Path]]:
    env = env or os.environ
    roots: list[tuple[str, Path]] = []
    temp = env.get("TEMP") or env.get("TMP")
    if temp:
        roots.append(("User temporary files", Path(temp)))
    local = env.get("LOCALAPPDATA")
    if local:
        base = Path(local)
        roots.extend([
            ("Chrome cache", base / "Google" / "Chrome" / "User Data" / "Default" / "Cache" / "Cache_Data"),
            ("Edge cache", base / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache" / "Cache_Data"),
            ("Firefox cache", base / "Mozilla" / "Firefox" / "Profiles"),
        ])
    return roots


def _is_reparse_or_symlink(path: Path) -> bool:
    try:
        return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)
    except OSError:
        return True


def scan_locations(
    roots: Iterable[tuple[str, Path]] | None = None,
    *,
    max_files: int = 100_000,
) -> ScanResult:
    """Enumerate files without following links. Firefox is limited to cache2/entries."""
    selected_roots = list(roots if roots is not None else _default_roots())
    found: list[Candidate] = []
    inaccessible = 0
    report: list[tuple[str, str]] = []

    for category, original_root in selected_roots:
        try:
            if _is_reparse_or_symlink(original_root):
                continue
            root = original_root.expanduser().resolve(strict=True)
            if not root.is_dir():
                continue
            report.append((category, str(root)))
        except (OSError, RuntimeError):
            inaccessible += 1
            continue

        if category == "Firefox cache":
            targets: list[Path] = []
            try:
                for profile in root.iterdir():
                    if profile.is_dir() and not _is_reparse_or_symlink(profile):
                        target = profile / "cache2" / "entries"
                        if target.exists():
                            targets.append(target)
            except OSError:
                inaccessible += 1
                continue
        else:
            targets = [root]

        for target in targets:
            try:
                resolved_target = target.resolve(strict=True)
                resolved_target.relative_to(root)
            except (OSError, RuntimeError, ValueError):
                inaccessible += 1
                continue

            for current, dirs, filenames in os.walk(resolved_target, topdown=True, followlinks=False):
                current_path = Path(current)
                dirs[:] = [d for d in dirs if not _is_reparse_or_symlink(current_path / d)]
                for filename in filenames:
                    path = current_path / filename
                    if _is_reparse_or_symlink(path):
                        continue
                    try:
                        resolved = path.resolve(strict=True)
                        resolved.relative_to(resolved_target)
                        st = path.stat(follow_symlinks=False)
                        if path.is_file():
                            found.append(Candidate(resolved, category, st.st_size, st.st_mtime_ns))
                            if len(found) >= max_files:
                                return ScanResult(tuple(found), inaccessible, tuple(report))
                    except (OSError, RuntimeError, ValueError):
                        inaccessible += 1
    return ScanResult(tuple(found), inaccessible, tuple(report))


def format_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} TB"
