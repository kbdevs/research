#!/usr/bin/env python3
"""Download the shared drug review archive to ignored local storage."""

from __future__ import annotations

import argparse
import html
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


DEFAULT_FILE_ID = "1y0cu0DEsx9-OazIVfU14MSzlipf4ptuC"
DEFAULT_OUTPUT = Path("data/raw/drug-data.zip")
MAX_ARCHIVE_BYTES = 1_000_000_000
CHUNK_SIZE = 1024 * 1024


def download_url(file_id: str) -> str:
    query = urllib.parse.urlencode({"id": file_id, "export": "download"})
    return f"https://drive.usercontent.google.com/uc?{query}"


def confirmation_url(page: bytes) -> str | None:
    """Return the confirmed Drive URL from a large-file warning page."""
    text = html.unescape(page.decode("utf-8", "replace"))
    form = re.search(r'<form[^>]+action="([^"]+)"[^>]*>(.*?)</form>', text, re.I | re.S)
    if not form:
        return None
    action = html.unescape(form.group(1))
    fields = dict(re.findall(r'<input[^>]+name="([^"]+)"[^>]+value="([^"]*)"', form.group(2), re.I))
    fields.setdefault("confirm", "t")
    return f"{action}?{urllib.parse.urlencode(fields)}"


def open_drive(file_id: str):
    request = urllib.request.Request(download_url(file_id), headers={"User-Agent": "research-papers/1"})
    response = urllib.request.urlopen(request, timeout=60)
    content_type = response.headers.get_content_type()
    if content_type != "text/html":
        return response
    page = response.read(128 * 1024)
    confirmed = confirmation_url(page)
    response.close()
    if not confirmed:
        raise RuntimeError("Drive did not return a download or a large-file confirmation form")
    return urllib.request.urlopen(
        urllib.request.Request(confirmed, headers={"User-Agent": "research-papers/1"}),
        timeout=60,
    )


def download(file_id: str, output: Path) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    response = open_drive(file_id)
    try:
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > MAX_ARCHIVE_BYTES:
            raise RuntimeError("refusing an archive larger than 1 GB")
        with tempfile.NamedTemporaryFile("wb", dir=output.parent, prefix=f".{output.name}.", delete=False) as tmp:
            temporary = Path(tmp.name)
            total = 0
            while chunk := response.read(CHUNK_SIZE):
                total += len(chunk)
                if total > MAX_ARCHIVE_BYTES:
                    raise RuntimeError("refusing an archive larger than 1 GB")
                tmp.write(chunk)
        temporary.replace(output)
        return total
    except Exception:
        if "temporary" in locals():
            temporary.unlink(missing_ok=True)
        raise
    finally:
        response.close()


def list_entries(archive: Path) -> None:
    with zipfile.ZipFile(archive) as source:
        for item in source.infolist():
            print(f"{item.file_size:>12}  {item.filename}")


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--file-id", default=DEFAULT_FILE_ID)
    result.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    result.add_argument("--list", action="store_true", help="list archive entries after download")
    result.add_argument("--self-test", action="store_true", help="run local checks without network access")
    return result


def self_test() -> None:
    page = b'<form action="https://drive.usercontent.google.com/download"><input name="id" value="abc"><input name="uuid" value="xyz"></form>'
    result = confirmation_url(page)
    assert result == "https://drive.usercontent.google.com/download?id=abc&uuid=xyz&confirm=t"
    assert download_url(DEFAULT_FILE_ID).startswith("https://drive.usercontent.google.com/uc?")
    print("drug data downloader self-test passed")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        size = download(args.file_id, args.output)
        print(f"saved {size:,} bytes to {args.output}")
        if args.list:
            list_entries(args.output)
    except (OSError, RuntimeError, urllib.error.URLError, zipfile.BadZipFile) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
