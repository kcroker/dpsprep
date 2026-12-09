# I plan to add more CLI tests while migrating to my own DjVuLibre bindings (which would also bring better fixtures) - ivasilev@2026-12-09.

import pathlib

from helpers.testing import DpsPrepRunner


def test_base_run(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke(fixture_dir / 'lipsum_words.djvu')
    assert result.exit_code == 0
    assert cli_runner.current_dir.joinpath('lipsum_words.pdf').exists()


def test_existing_destination(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    cli_runner.current_dir.joinpath('lipsum_words.pdf').touch()
    result = cli_runner.invoke(fixture_dir / 'lipsum_words.djvu')
    assert result.exit_code == 1
    assert 'Error: File lipsum_words.pdf already exists.' in result.stderr


def test_no_text(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke('--no-text', fixture_dir / 'lipsum_words.djvu')
    assert result.exit_code == 0
    assert cli_runner.current_dir.joinpath('lipsum_words.pdf').exists()
