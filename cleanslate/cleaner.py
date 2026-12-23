"""Conservative, snapshot-validated cleanup of selected files only."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from .scanner import Candidate, _is_reparse_or_symlink


@dataclass(frozen=True)
class CleanupResult:
    deleted: int
    reclaimed_bytes: int
    skipped: int
    errors: tuple[str, ...]


def clean_candidates(
    candidates: list[Candidate] | tuple[Candidate, ...],
    approved_roots: dict[str, Path],
    *,
    dry_run: bool = True,
) -> CleanupResult:
    """Never delete folders; reject changed, linked, or out-of-root targets."""
    deleted = reclaimed = skipped = 0
    errors: list[str] = []
    for item in candidates:
        try:
            root_value = approved_roots.get(item.category)
            if root_value is None:
                skipped += 1
                continue
            root = root_value.resolve(strict=True)
            path = item.path
            if _is_reparse_or_symlink(path):
                skipped += 1
                continue
            resolved = path.resolve(strict=True)
            resolved.relative_to(root)
            stat = path.stat(follow_symlinks=False)
            if not path.is_file() or stat.st_size != item.size or stat.st_mtime_ns != item.modified_ns:
                skipped += 1
                continue
            if not dry_run:
                path.unlink()
                deleted += 1
                reclaimed += item.size
        except FileNotFoundError:
            skipped += 1
        except (OSError, RuntimeError, ValueError) as exc:
            skipped += 1
            errors.append(f"{item.display_path}: {exc}")
    return CleanupResult(deleted, reclaimed, skipped, tuple(errors))
