from pathlib import Path
from typing import Iterator, Iterable

from common.constants import SUPPORTED_EXTENSIONS


def count_media_files(paths: Iterable[Path]) -> int:
    return sum(1 for _ in iter_media_files(paths))

def iter_media_files(
    paths: Iterable[Path],
) -> Iterator[Path]:

    seen = set()

    for path in paths:
        path = Path(path).expanduser().resolve()

        if not path.exists():
            raise FileNotFoundError(path)

        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = path.rglob("*")
        else:
            continue

        for candidate in candidates:
            if not candidate.is_file():
                continue

            if candidate.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            candidate = candidate.resolve()

            if candidate not in seen:
                seen.add(candidate)
                yield candidate