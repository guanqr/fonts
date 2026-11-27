#!/usr/bin/env python3
"""Print canonical content hashes for the WOFF2 chunks in a directory.

cn-font-split stamps ``head.modified`` with the build time, so hashing the
raw chunk bytes renames every chunk on every rebuild even when the font did
not change. Those renamed chunks pile up on the ``build`` branch and push it
past jsDelivr's 50 MB package limit.

This script hashes the compiled tables instead, with the volatile ``head``
fields (``modified`` and ``checkSumAdjustment``) zeroed. Rebuilds of an
unchanged font therefore produce the same digest and keep the same chunk
filenames; a real font change still produces a new digest.

Usage:
    python canonical-chunk-hash.py <chunk-dir>

Output:
    JSON object mapping chunk filename to a 10-character hex digest on stdout.
"""

import hashlib
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont


def canonical_digest(path: Path) -> str:
    font = TTFont(path, recalcTimestamp=False)
    try:
        head = font["head"]
        head.modified = 0
        head.checkSumAdjustment = 0

        digest = hashlib.sha256()
        for tag in sorted(font.keys()):
            if tag == "GlyphOrder":
                continue
            digest.update(tag.encode("ascii"))
            digest.update(font.getTableData(tag))
        return digest.hexdigest()[:10]
    finally:
        font.close()


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: canonical-chunk-hash.py <chunk-dir>", file=sys.stderr)
        return 2

    chunk_dir = Path(sys.argv[1])
    files = sorted(
        path for path in chunk_dir.iterdir() if path.suffix == ".woff2"
    )
    if not files:
        print(f"no woff2 chunks in {chunk_dir}", file=sys.stderr)
        return 1

    result = {path.name: canonical_digest(path) for path in files}
    json.dump(result, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
