__lazy_modules__ = ['collections.abc']

import pathlib
import tempfile
from collections.abc import Iterable

import pytest

from helpers.testing import DpsPrepDirectoryConfig, DpsPrepRunner


@pytest.fixture
def fixture_dir() -> pathlib.Path:
    return pathlib.Path(__file__).parent.parent.parent / 'fixtures'


# ruff: ignore[line-contains-todo]
# TODO: Refactor this to use os.walk once we drop Python 3.11 support
def chmod_and_rmdir(path: pathlib.Path) -> None:
    path.chmod(0o755)

    if path.is_dir():
        for sub in path.iterdir():
            chmod_and_rmdir(sub)

        path.rmdir()
    else:
        path.unlink()


@pytest.fixture
# We avoid pytest's tmp_path due to its permission management and recursive removal warnings.
# Native support for limited permissions can be tracked in https://github.com/pytest-dev/pytest/issues/7821
def tmp_dir_config() -> Iterable[DpsPrepDirectoryConfig]:
    tmp_path = pathlib.Path(tempfile.mkdtemp(prefix='dpsprep_test_'))
    dir_config = DpsPrepDirectoryConfig(
        current=tmp_path / 'current',
        persistent_tmp_root=tmp_path / 'persistent_tmp',
    )

    dir_config.current.mkdir()
    dir_config.persistent_tmp_root.mkdir()

    try:
        yield dir_config
    finally:
        if dir_config.current.exists():
            chmod_and_rmdir(dir_config.current)

        if dir_config.persistent_tmp_root.exists():
            chmod_and_rmdir(dir_config.persistent_tmp_root)


@pytest.fixture
def cli_runner(tmp_dir_config: DpsPrepDirectoryConfig) -> DpsPrepRunner:
    return DpsPrepRunner(tmp_dir_config)
