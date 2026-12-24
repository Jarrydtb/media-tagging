import os
from pathlib import Path
import pytest

BASE_TEST_DIR = Path(os.path.dirname(os.path.abspath(__file__)))

@pytest.fixture
def database_path() -> Path:
    return BASE_TEST_DIR / "database.db"

@pytest.fixture
def test_images_dir() -> Path:
    return BASE_TEST_DIR / "testdata"

@pytest.fixture
def test_config() -> dict[str, dict[str, Path]]:
    cfg = {}
    main_dir = BASE_TEST_DIR / "testdata" / "people"
    if not main_dir.exists():
        return cfg
    for person in main_dir.iterdir():
        if person.is_dir():
            if (person / "train").exists() and (person / "recognise").exists():
                cfg[person.name] = {
                    "train": person / "train",
                    "recognise": person / "recognise",
                }
    return cfg
