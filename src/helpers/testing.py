import contextlib
import pathlib
from dataclasses import dataclass, field

import click.testing

from dpsprep.workflow.workdir import get_file_hash


@dataclass
class DpsPrepDirectoryConfig:
    current: pathlib.Path
    persistent_tmp_root: pathlib.Path


@dataclass
class DpsPrepRunner:
    dir_config: DpsPrepDirectoryConfig
    click_runner: click.testing.CliRunner = field(default_factory=click.testing.CliRunner)

    @property
    def current_dir(self) -> pathlib.Path:
        return self.dir_config.current

    @property
    def persistent_tmp_root(self) -> pathlib.Path:
        return self.dir_config.persistent_tmp_root

    def get_persistent_tmp_subdir(self, src: pathlib.Path) -> pathlib.Path:
        return self.persistent_tmp_root / 'dpsprep' / get_file_hash(src)

    def invoke(self, *args: str | pathlib.Path) -> click.testing.Result:
        # ruff: ignore[import-outside-top-level]
        from dpsprep.cli import dpsprep

        with contextlib.chdir(self.dir_config.current):
            return self.click_runner.invoke(
                dpsprep,
                [arg.as_posix() if isinstance(arg, pathlib.Path) else arg for arg in args],
                env={
                    'DPSPREP_TMP_ROOT': self.dir_config.persistent_tmp_root.as_posix(),
                },
            )


def is_ocrmypdf_available() -> bool:
    try:
        # ruff: ignore[import-outside-top-level, unused-import]
        import ocrmypdf
    except ImportError:
        return False
    else:
        return True
