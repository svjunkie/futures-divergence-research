"""Local cache + Cloudflare R2 storage helpers (ADR-0002, configs/data.yaml).

Provider-specific values come from environment variables only; nothing here
is R2-specific beyond the S3-compatible endpoint override, so swapping
providers later means changing env vars, not this module.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from urllib.parse import urlparse

import boto3

RAW_PREFIX = "raw/databento"
CURATED_PREFIX = "curated"


def cache_dir() -> Path:
    """Local SSD cache root (`TRADING_CACHE_DIR`), created if missing."""
    raw = os.environ.get("TRADING_CACHE_DIR")
    if not raw:
        raise RuntimeError("TRADING_CACHE_DIR is not set (see .env.example)")
    path = Path(raw).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path


def raw_symbol_dir(schema: str, symbol: str) -> Path:
    """Local cache dir for one symbol's raw downloads of one schema."""
    path = cache_dir() / RAW_PREFIX / f"schema={schema}" / f"symbol={symbol}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def raw_schema_root(schema: str) -> Path:
    """Local cache root for one schema's raw downloads, across all symbols."""
    path = cache_dir() / RAW_PREFIX / f"schema={schema}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def place_raw_file(path: Path, schema: str, symbol: str) -> Path:
    """Move a downloaded data file into its per-symbol raw cache location."""
    dest = raw_symbol_dir(schema, symbol) / path.name
    shutil.move(str(path), dest)
    return dest


def symbol_from_raw_path(path: Path) -> str:
    """Recover the symbol from a `.../symbol=<sym>/...` cache path."""
    for part in path.parts:
        if part.startswith("symbol="):
            return part.removeprefix("symbol=")
    raise ValueError(f"{path} is not under a symbol=<...> directory")


def curated_symbol_dir(schema: str, symbol: str) -> Path:
    """Local cache dir for one symbol's curated Parquet of one schema."""
    path = cache_dir() / CURATED_PREFIX / f"schema={schema}" / f"symbol={symbol}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _bucket_and_prefix() -> tuple[str, str]:
    uri = os.environ.get("TRADING_DATA_URI")
    if not uri:
        raise RuntimeError("TRADING_DATA_URI is not set (see .env.example)")
    parsed = urlparse(uri)
    if parsed.scheme != "s3":
        raise ValueError(f"TRADING_DATA_URI must be an s3:// URI, got: {uri!r}")
    return parsed.netloc, parsed.path.lstrip("/")


def r2_client():
    """boto3 S3 client pointed at the R2 endpoint from the environment."""
    endpoint_url = os.environ.get("R2_ENDPOINT_URL")
    access_key = os.environ.get("R2_ACCESS_KEY_ID")
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY")
    if not (endpoint_url and access_key and secret_key):
        raise RuntimeError(
            "R2_ENDPOINT_URL / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY must all "
            "be set (see .env.example)"
        )
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
    )


def upload_file(local_path: Path, remote_relative_key: str) -> str:
    """Upload one local file to R2 under the configured data URI's prefix.

    `remote_relative_key` is relative to the bucket root's data prefix, e.g.
    `raw/databento/schema=ohlcv-1s/symbol=GC.v.0/year=2024/....dbn.zst`.
    Returns the full `s3://bucket/key` URI written to.
    """
    bucket, prefix = _bucket_and_prefix()
    key = "/".join(p for p in (prefix, remote_relative_key) if p)
    r2_client().upload_file(str(local_path), bucket, key)
    return f"s3://{bucket}/{key}"


def upload_tree(local_root: Path, remote_prefix: str) -> list[str]:
    """Upload every file under `local_root`, preserving relative paths."""
    uploaded = []
    for path in sorted(local_root.rglob("*")):
        if path.is_file():
            relative = path.relative_to(local_root)
            uploaded.append(upload_file(path, f"{remote_prefix}/{relative.as_posix()}"))
    return uploaded
