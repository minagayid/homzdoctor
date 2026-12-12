"""Set the test database before pytest imports any module that binds the engine."""
import os
import tempfile
from pathlib import Path

# Several contract suites open the same test file directly. Give each pytest
# process its own directory, including when run in a different collection order.
_test_home = tempfile.TemporaryDirectory(prefix="homzdoctor-pytest-")
_previous_tempdir = tempfile.tempdir
tempfile.tempdir = _test_home.name
_db = Path(_test_home.name) / "homzdoctor-contract-tests.db"
os.environ.update(
    DATABASE_URL=f"sqlite+aiosqlite:///{_db.as_posix()}",
    ENVIRONMENT="test",
    DEBUG="false",
    SEED_DEMO_DATA="false",
)


def pytest_unconfigure(config):
    tempfile.tempdir = _previous_tempdir
    _test_home.cleanup()
