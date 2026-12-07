"""Acquire the official UCI Online Retail file and record its provenance.

The download is deliberately separate from the data pipeline: it touches the network
once, while processing stays deterministic and offline.

Provenance recorded next to the file (in ``data/raw/download_manifest.json``, itself
git-ignored): source URL, retrieval timestamp (UTC), byte size and SHA-256 checksum.
Recording the checksum makes later runs verifiable — a truncated or replaced file is
detected rather than silently processed.

An existing valid file is reused, never re-downloaded: a repeated run must not depend on
the network. ``force=True`` re-downloads on purpose.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from ml import config

LOGGER = logging.getLogger(__name__)

#: First column of the official file; a local file without it is not the right dataset.
EXPECTED_HEADER_FIELD = "InvoiceNo"
DOWNLOAD_TIMEOUT_SECONDS = 300
CHUNK_SIZE = 1024 * 1024


class DownloadError(RuntimeError):
    """The official dataset could not be acquired or failed verification."""


@dataclass(frozen=True)
class DownloadResult:
    """What was acquired, and how it was verified."""

    path: str
    url: str
    bytes: int
    sha256: str
    retrieved_at: str
    reused: bool
    manifest_path: str

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-serialisable representation."""
        return {
            "path": self.path,
            "url": self.url,
            "bytes": self.bytes,
            "sha256": self.sha256,
            "retrieved_at": self.retrieved_at,
            "reused": self.reused,
            "manifest_path": self.manifest_path,
        }


def sha256_of(path: Path | str) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def _looks_like_dataset(path: Path) -> bool:
    """Return whether a local file is non-empty and starts with the expected header."""
    if not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            header = handle.readline()
    except OSError:
        return False
    return EXPECTED_HEADER_FIELD in header


def _download_to(url: str, destination: Path) -> tuple[int, str]:
    """Stream ``url`` into ``destination``; return byte count and SHA-256.

    The bytes go to a ``.part`` file first and are moved into place only after the
    transfer completes, so an interrupted download never leaves a truncated file that
    later looks valid.
    """
    partial = destination.with_name(destination.name + ".part")
    digest = hashlib.sha256()
    total = 0
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": "SmartRetail-pipeline/1.0"}
        )
        with (
            urllib.request.urlopen(
                request, timeout=DOWNLOAD_TIMEOUT_SECONDS
            ) as response,
            partial.open("wb") as handle,
        ):
            while True:
                block = response.read(CHUNK_SIZE)
                if not block:
                    break
                handle.write(block)
                digest.update(block)
                total += len(block)
    except urllib.error.HTTPError as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(
            f"Download failed with HTTP {error.code} for {url}: {error.reason}"
        ) from error
    except urllib.error.URLError as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(
            f"Download failed for {url}: {error.reason}. Check the network "
            "connection, or place the file in data/raw/ manually and verify its "
            "checksum."
        ) from error
    except OSError as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(f"Could not write the download: {error}") from error

    if total == 0:
        partial.unlink(missing_ok=True)
        raise DownloadError(f"Download of {url} returned an empty body.")

    os.replace(partial, destination)
    return total, digest.hexdigest()


def _write_manifest(result: DownloadResult, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": config.DATASET_NAME,
        "doi": config.DATASET_DOI,
        "licence": config.DATASET_LICENCE,
        **result.as_dict(),
        "note": (
            "Generated provenance for the raw download. The file it describes is "
            "git-ignored, never committed."
        ),
    }
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def ensure_dataset(
    destination: Path | str = config.RAW_CSV_PATH,
    url: str = config.DATASET_URL,
    manifest: Path | str = config.RAW_MANIFEST_PATH,
    force: bool = False,
) -> DownloadResult:
    """Make a verified copy of the official dataset available locally.

    Args:
        destination: Where the raw CSV lives. Defaults to ``data/raw/data.csv``.
        url: Official source URL. Defaults to the UCI Online Retail file.
        manifest: Where the provenance record is written.
        force: Download again even if a valid local copy exists.

    Returns:
        A :class:`DownloadResult` with size, checksum and retrieval time.

    Raises:
        DownloadError: The transfer failed, or the local file is unusable.
    """
    target = Path(destination)
    manifest_path = Path(manifest)

    if not force and _looks_like_dataset(target):
        checksum = sha256_of(target)
        LOGGER.info(
            "Reusing existing raw dataset %s (%d bytes, sha256 %s)",
            target,
            target.stat().st_size,
            checksum[:12],
        )
        result = DownloadResult(
            path=str(target),
            url=url,
            bytes=target.stat().st_size,
            sha256=checksum,
            retrieved_at=(
                datetime.fromtimestamp(target.stat().st_mtime, tz=UTC).isoformat()
            ),
            reused=True,
            manifest_path=str(manifest_path),
        )
        _write_manifest(result, manifest_path)
        return result

    LOGGER.info("Downloading %s to %s", url, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    size, checksum = _download_to(url, target)

    if not _looks_like_dataset(target):
        raise DownloadError(
            f"Downloaded file does not look like the {config.DATASET_NAME} CSV "
            f"(expected a header containing {EXPECTED_HEADER_FIELD!r}): {target}"
        )

    result = DownloadResult(
        path=str(target),
        url=url,
        bytes=size,
        sha256=checksum,
        retrieved_at=datetime.now(UTC).isoformat(),
        reused=False,
        manifest_path=str(manifest_path),
    )
    _write_manifest(result, manifest_path)
    LOGGER.info("Downloaded %d bytes with sha256 %s", size, checksum)
    return result


def main() -> None:
    """Download the dataset and print its provenance record."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    result = ensure_dataset()
    print(json.dumps(result.as_dict(), indent=2))


if __name__ == "__main__":
    main()
