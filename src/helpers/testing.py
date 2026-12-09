import contextlib
import pathlib
from dataclasses import dataclass, field

import click.testing


@dataclass(frozen=True)
class DpsPrepDirectoryConfig:
    current: pathlib.Path
    persistent_tmp: pathlib.Path


@dataclass(frozen=True)
class DpsPrepRunner:
    dir_config: DpsPrepDirectoryConfig
    click_runner: click.testing.CliRunner = field(default_factory=click.testing.CliRunner)

    @property
    def current_dir(self) -> pathlib.Path:
        return self.dir_config.current

    @property
    def persistent_tmp(self) -> pathlib.Path:
        return self.dir_config.persistent_tmp

    def invoke(self, *args: str | pathlib.Path) -> click.testing.Result:
        # ruff: ignore[import-outside-top-level]
        from dpsprep.cli import dpsprep

        with contextlib.chdir(self.dir_config.current):
            return self.click_runner.invoke(
                dpsprep,
                [arg.as_posix() if isinstance(arg, pathlib.Path) else arg for arg in args],
                env={
                    'DPSPREP_TMP_ROOT': self.dir_config.persistent_tmp.as_posix(),
                },
            )
