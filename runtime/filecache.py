"""Bounded parsed-file caches that notice edits and isolate mutable callers."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import tomllib


def signature(path):
    path = Path(path).resolve()
    stat = path.stat()
    return path, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino


@lru_cache(maxsize=256)
def _toml(key):
    return tomllib.loads(key[0].read_text())


def read_toml(path):
    return deepcopy(_toml(signature(path)))
