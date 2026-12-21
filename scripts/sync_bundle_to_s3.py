#!/usr/bin/env python3
"""Upload an ACG portable bundle directory to your S3 bucket (user-owned; no ACG cloud)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-dir", type=Path, required=True)
    parser.add_argument("--s3-uri", required=True, help="e.g. s3://my-bucket/acg/demo/v1/")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.bundle_dir.is_dir():
        print("bundle-dir must exist", file=sys.stderr)
        return 2
    manifest = args.bundle_dir / "manifest.json"
    if not manifest.exists():
        print("bundle-dir must contain manifest.json", file=sys.stderr)
        return 2
    cmd = ["aws", "s3", "sync", str(args.bundle_dir), args.s3_uri.rstrip("/") + "/"]
    if args.dry_run:
        cmd.append("--dryrun")
    subprocess.run(cmd, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())