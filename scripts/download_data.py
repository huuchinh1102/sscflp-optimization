"""Download starter OR-Library Capacitated Warehouse Location (CFLP) datasets.

Source: https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
"""

from __future__ import annotations

import argparse
from pathlib import Path
import urllib.error
import urllib.request

BASE_URL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/"

STARTER_FILES = [
    # 16x50 SSCFLP-feasible (Problem set VI, cap=15000)
    "cap61.txt",
    "cap62.txt",
    "cap63.txt",
    "cap64.txt",
    # 25x50 SSCFLP-feasible (Problem set IX, cap=15000)
    "cap91.txt",
    "cap92.txt",
    "cap93.txt",
    "cap94.txt",
    # 50x50 SSCFLP-feasible (Problem set XII, cap=15000)
    "cap121.txt",
    "cap122.txt",
    "cap123.txt",
    "cap124.txt",
    # 100x1000 large-scale SSCFLP-feasible (uses capacity override, e.g. 8000)
    "capa.txt",
    # 16x50 known SSCFLP-infeasible (for testing infeasibility detection)
    "cap41.txt",
    # Reference optimal values (multi-source CFLP lower bounds)
    "capopt.txt",
]


def _all_orlib_files() -> list[str]:
    """Build the complete list of OR-Library CFLP benchmark files."""
    files: list[str] = []
    for set_idx in range(4, 14):
        for variant in range(1, 5):
            files.append(f"cap{set_idx}{variant}.txt")
    files.extend(["capa.txt", "capb.txt", "capc.txt", "capopt.txt"])
    return files


def download_files(
    filenames: list[str],
    output_dir: Path,
    force: bool = False,
) -> tuple[int, int, list[str]]:
    """Download each file in `filenames` into `output_dir`.

    Returns (downloaded_count, skipped_count, failed_files).
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    skipped = 0
    failed: list[str] = []

    for name in filenames:
        dest = output_dir / name
        if dest.exists() and not force:
            print(f"[SKIP] {name} (already exists)")
            skipped += 1
            continue

        url = BASE_URL + name
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            dest.write_bytes(data)
            print(f"[OK]   {name} ({len(data)} bytes)")
            downloaded += 1
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[FAIL] {name}: {exc}")
            failed.append(name)

    return downloaded, skipped, failed


def main() -> int:
    default_data_dir = Path(__file__).resolve().parent.parent / "data"
    parser = argparse.ArgumentParser(
        description="Download OR-Library CFLP benchmark files."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=default_data_dir,
        help=f"Target directory (default: {default_data_dir})",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download all OR-Library CFLP files (cap41..cap134, capa..capc, capopt).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite files that already exist locally.",
    )
    args = parser.parse_args()

    files = _all_orlib_files() if args.all else STARTER_FILES
    downloaded, skipped, failed = download_files(files, args.output_dir, force=args.force)
    print(f"\nSummary: downloaded={downloaded}, skipped={skipped}, failed={len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
