#!/usr/bin/env python3
"""Split the shared drug review CSV into small, checked gzip parts."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path


DEFAULT_SOURCE = Path("data/raw/drug-data.zip")
DEFAULT_OUTPUT = Path("data/drug")
DEFAULT_MEMBER = "drug-data/dataset/reviews.csv"
DEFAULT_ROWS_PER_PART = 100_000
EXPECTED_COLUMNS = [
    "review_id",
    "drug",
    "condition",
    "date",
    "rating_out_of_10",
    "source",
    "text",
    "map_x",
    "map_y",
]


def csv_stream(source: Path, member: str) -> tuple[io.TextIOBase, object]:
    """Open a source CSV and return its text stream plus its closeable owner."""
    if source.suffix.lower() == ".zip":
        archive = zipfile.ZipFile(source)
        binary = archive.open(member, "r")
        return io.TextIOWrapper(binary, encoding="utf-8", newline=""), archive
    binary = source.open("rb")
    return io.TextIOWrapper(binary, encoding="utf-8", newline=""), binary


def write_part(rows: list[list[str]], header: list[str], output: Path) -> dict[str, object]:
    """Write one canonical gzip CSV part and return its file metadata."""
    digest = hashlib.sha256()
    with output.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as text:
                writer = csv.writer(text, lineterminator="\n")
                writer.writerow(header)
                writer.writerows(rows)
                text.flush()
        raw.flush()
    with output.open("rb") as raw:
        for chunk in iter(lambda: raw.read(1024 * 1024), b""):
            digest.update(chunk)
    return {
        "file": output.name,
        "rows": len(rows),
        "bytes": output.stat().st_size,
        "sha256": digest.hexdigest(),
        "first_review_id": int(rows[0][0]),
        "last_review_id": int(rows[-1][0]),
    }


def split(source: Path, output_dir: Path, member: str, rows_per_part: int) -> dict[str, object]:
    """Split the source table and write a manifest."""
    if rows_per_part < 1:
        raise ValueError("rows-per-part must be positive")
    output_dir.mkdir(parents=True, exist_ok=True)
    stream, owner = csv_stream(source, member)
    entries: list[dict[str, object]] = []
    total_rows = 0
    try:
        reader = csv.reader(stream)
        header = next(reader, None)
        if header != EXPECTED_COLUMNS:
            raise ValueError(f"unexpected columns: {header!r}")
        rows: list[list[str]] = []
        part_number = 1
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"row {total_rows + 1} has {len(row)} fields")
            rows.append(row)
            total_rows += 1
            if len(rows) == rows_per_part:
                output = output_dir / f"reviews-{part_number:04d}.csv.gz"
                entries.append(write_part(rows, header, output))
                rows = []
                part_number += 1
        if rows:
            output = output_dir / f"reviews-{part_number:04d}.csv.gz"
            entries.append(write_part(rows, header, output))
    finally:
        stream.close()
        owner.close()
    manifest = {
        "source": {
            "archive_member": member,
            "columns": header,
            "rows": total_rows,
        },
        "parts": entries,
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    result.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    result.add_argument("--member", default=DEFAULT_MEMBER)
    result.add_argument("--rows-per-part", type=int, default=DEFAULT_ROWS_PER_PART)
    result.add_argument("--self-test", action="store_true")
    return result


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "reviews.csv"
        source.write_text(
            "review_id,drug,condition,date,rating_out_of_10,source,text,map_x,map_y\n"
            '0,test,Example,2024-01-01,8.0,Example,"quoted, text",0.1,0.2\n'
            '1,test,Example,2024-01-02,7.0,Example,"line one\nline two",0.3,0.4\n',
            encoding="utf-8",
        )
        manifest = split(source, root / "parts", DEFAULT_MEMBER, 1)
        assert manifest["source"]["rows"] == 2
        assert len(manifest["parts"]) == 2
        for part in manifest["parts"]:
            with gzip.open(root / "parts" / str(part["file"]), "rt", encoding="utf-8", newline="") as handle:
                assert list(csv.reader(handle))[0] == EXPECTED_COLUMNS
    print("drug data splitter self-test passed")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        manifest = split(args.source, args.output_dir, args.member, args.rows_per_part)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"wrote {manifest['source']['rows']:,} rows to {len(manifest['parts'])} parts in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
