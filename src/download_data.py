"""Stage 1: Data Collection - Download and verify the Olist Brazilian E-Commerce dataset.

Usage:
    python -m src.download_data
"""

from pathlib import Path
import sys
import urllib.request
import urllib.error

from src.config import DATA_RAW_DIR, RAW_FILES

MIRROR_URLS = [
    "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/",
    "https://raw.githubusercontent.com/Ganesh7699/Brazilian-E-Commerce-OList/main/",
]


def download_file(filename: str, target_dir: Path = DATA_RAW_DIR) -> Path:
    """Download a single CSV file if missing or empty."""
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename
    if target_path.exists() and target_path.stat().st_size > 1000:
        print(f"[SKIP] {filename} already present ({target_path.stat().st_size:,} bytes).")
        return target_path

    last_err = None
    for base_url in MIRROR_URLS:
        url = base_url + filename
        try:
            print(f"[DOWNLOAD] {filename} from {url} ...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(target_path, "wb") as out:
                while chunk := resp.read(1024 * 256):
                    out.write(chunk)
            size = target_path.stat().st_size
            print(f"[OK] Saved {filename} ({size:,} bytes).")
            return target_path
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            print(f"[WARN] Mirror failed ({base_url}): {exc}", file=sys.stderr)

    raise RuntimeError(f"Failed to download {filename} from all mirrors: {last_err}")


def verify_raw_files(target_dir: Path = DATA_RAW_DIR) -> dict[str, int]:
    """Verify all required raw CSV files exist and return their sizes in bytes."""
    sizes: dict[str, int] = {}
    missing: list[str] = []
    for key, filename in RAW_FILES.items():
        path = target_dir / filename
        if not path.exists() or path.stat().st_size == 0:
            missing.append(filename)
        else:
            sizes[filename] = path.stat().st_size

    if missing:
        raise FileNotFoundError(f"Missing raw files in {target_dir}: {missing}")
    return sizes


def main() -> None:
    """Download any missing Olist dataset CSVs and verify integrity."""
    for filename in RAW_FILES.values():
        download_file(filename)
    sizes = verify_raw_files()
    print("\nVerified raw dataset files:")
    for name, size in sizes.items():
        print(f"  - {name}: {size:,} bytes")


if __name__ == "__main__":
    main()
