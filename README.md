# CLEANSLATE

**A local-first Windows cleanup utility — MVP v0.1**

CLEANSLATE scans a conservative set of known temporary/cache locations, estimates recoverable space, and lets you review individual files before deleting them. It does not modify the registry, Windows services, drivers, startup entries, restore points, or protected Windows components.

## Features
- Read-only scan of the current user's TEMP directory.
- Limited inspection of Chrome, Edge and Firefox cache locations only.
- File count and estimated size by category.
- Individual file selection and path review before cleanup.
- Revalidation before deletion: changed, missing, inaccessible and out-of-root files are skipped.
- SQLite cleanup history.
- Dry-run enabled by default.
- No administrator privileges required.

## Requirements
- Windows 10/11
- Python 3.10+

## Run
```powershell
git clone https://github.com/LostCause1502/cleanslate-windows.git
cd cleanslate-windows
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Or double-click `run.bat`.

## Safety
Scanning is read-only. Cleanup is opt-in and selected-file based. The app never runs elevated, invokes arbitrary shell commands, or deletes directories. Symlinks/reparse points are skipped, each file is checked against its approved root, and its size and modification timestamp must still match the scan snapshot. Close browsers before cleaning caches; in-use files will be skipped. Review the full paths in the confirmation dialog.

## Tests
```powershell
python -m unittest discover -s tests -v
```

## Layout
```
cleanslate-windows/
├── cleanslate/
│   ├── __init__.py
│   ├── scanner.py
│   ├── cleaner.py
│   └── history.py
├── tests/
├── main.py
├── requirements.txt
├── run.bat
└── README.md
```

## Roadmap
Future phases may add application-specific cleanup plugins, disk usage explorer, Windows-native maintenance checks, scheduling, a signed installer, and a separated privileged helper where necessary.

## License
MIT. See [LICENSE](LICENSE).
