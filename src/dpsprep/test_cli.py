"""End-to-end tests for the CLI.

Note: Error code 2 comes from click and is not configurable (unless we overwrite UsageError.error_code)
"""

__lazy_modules__ = ['collections.abc', 'pathlib', 'pytest_mock']

import pathlib
import re
import shutil
from collections.abc import Iterable
from typing import Any
from unittest.mock import Mock

import pytest
from pytest_mock import MockerFixture

from helpers.testing import DpsPrepRunner, is_ocrmypdf_available


def test_base_run(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 0
    assert cli_runner.current_dir.joinpath('lipsum.pdf').exists()


def test_missing_source(cli_runner: DpsPrepRunner) -> None:
    result = cli_runner.invoke('missing.djvu')
    assert result.exit_code == 2
    assert re.search(r"File '.*missing.djvu' does not exist\.", result.stderr)


def test_source_directory(cli_runner: DpsPrepRunner) -> None:
    cli_runner.current_dir.joinpath('dir').mkdir()
    result = cli_runner.invoke('dir')
    assert result.exit_code == 2
    assert re.search(r"File '.*dir' is a directory\.", result.stderr)


def test_unreadable_source(cli_runner: DpsPrepRunner) -> None:
    unreadable = cli_runner.current_dir.joinpath('unreadable.djvu')
    unreadable.touch()
    unreadable.chmod(0o000)
    result = cli_runner.invoke(unreadable)
    assert result.exit_code == 2
    assert re.search(r"File '.*unreadable.djvu' is not readable\.", result.stderr)


def test_existing_destination(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    dest = cli_runner.current_dir.joinpath('lipsum.pdf')
    dest.touch()
    timestamp = dest.stat().st_mtime
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 2
    assert 'File lipsum.pdf already exists.' in result.stderr
    assert dest.stat().st_mtime == timestamp


def test_existing_destination_overwrite(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    dest = cli_runner.current_dir.joinpath('lipsum.pdf')
    dest.touch()
    timestamp = dest.stat().st_mtime
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--overwrite')
    assert result.exit_code == 0
    assert dest.stat().st_mtime > timestamp


def test_existing_destination_overwrite_bad_permissions(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    # We simply let the Python errors proliferate in such cases because wrapping them seems pointless.
    # This test verifies that an error is raised and the file is preserved as-is. There is not much else we can do.
    dest = cli_runner.current_dir.joinpath('lipsum.pdf')
    dest.touch()
    timestamp = dest.stat().st_mtime
    dest.chmod(0o000)
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--overwrite')
    assert result.exit_code == 1
    assert isinstance(result.exception, PermissionError)
    assert dest.stat().st_mtime == timestamp


def test_destination_directory(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    cli_runner.current_dir.joinpath('dir').mkdir()
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', 'dir')
    assert result.exit_code == 2
    assert re.search(r"File '.*dir' is a directory\.", result.stderr)


def test_unreadable_destination(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', 'dir')
    unreadable = cli_runner.current_dir.joinpath('unreadable.pdf')
    unreadable.touch()
    unreadable.chmod(0o000)
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', unreadable)
    assert result.exit_code == 2
    assert re.search(r"File '.*unreadable.pdf' is not readable\.", result.stderr)


def test_persistent_tmp_missing(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    persistent_root = cli_runner.persistent_tmp_root
    persistent_root.rmdir()
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 2
    assert re.search(fr"Directory '.*{persistent_root.name}' does not exist\.", result.stderr)


def test_persistent_tmp_file(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    persistent_root = cli_runner.dir_config.persistent_tmp_root = cli_runner.current_dir / 'persistent_file'
    persistent_root.touch()
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 2
    assert re.search(fr"Directory '.*{persistent_root.name}' is a file\.", result.stderr)


def test_persistent_tmp_bad_permissions(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    persistent_root = cli_runner.persistent_tmp_root
    persistent_root.chmod(0o600)
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 2
    assert re.search(fr"Directory '.*{persistent_root.name}' is not executable\.", result.stderr)


def test_persistent_tmp_nested_bad_permissions(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    # As in the other bad permission tests, there is not much we can do except to error out.
    combined = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu') / 'combined.pdf'
    combined.parent.mkdir(parents=True)
    combined.touch()
    timestamp = combined.stat().st_mtime
    combined.chmod(0o000)
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 1
    assert isinstance(result.exception, PermissionError)
    assert combined.stat().st_mtime == timestamp


def test_workdir_discovery(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu')
    persistent_subdir.mkdir(parents=True)

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 0
    assert not persistent_subdir.exists()
    assert 'Reusing working directory' in caplog.text


def test_preserve_workdir(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu')
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--preserve-working')
    assert result.exit_code == 0
    assert persistent_subdir.exists()
    assert re.search(r'Working directory .+ will be preserved\.', caplog.text)


def test_autopreserve_workdir_on_failure(cli_runner: DpsPrepRunner) -> None:
    mock_src = cli_runner.current_dir / 'lipsum.djvu'
    mock_src.touch()
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(mock_src)
    result = cli_runner.invoke(mock_src)
    assert result.exit_code == 1
    assert persistent_subdir.exists()


def test_delete_workdir(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu')
    persistent_subdir.mkdir(parents=True)
    test_file = persistent_subdir.joinpath('test')
    test_file.touch()
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--delete-working')
    assert result.exit_code == 0
    assert 'Removed existing working directory' in caplog.text
    assert not test_file.exists()


def test_regeneration_of_text_layer(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu')
    persistent_subdir.mkdir(parents=True)
    text_file = persistent_subdir.joinpath('text_layer.pdf')
    text_file.touch()

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--verbose')
    assert result.exit_code == 0
    assert 'Invalid text data generated.' in caplog.text


def test_regeneration_of_image(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
    persistent_subdir = cli_runner.get_persistent_tmp_subdir(fixture_dir / 'lipsum.djvu')
    persistent_subdir.mkdir(parents=True)
    image_file = persistent_subdir.joinpath('page_bg_1.pdf')
    image_file.touch()

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--verbose')
    assert result.exit_code == 0
    assert 'Invalid page generated for page 1, regenerating.' in caplog.text


def test_invalid_ocr_option(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--ocr', "'malformed_json'")
    assert result.exit_code == 2
    assert 'The OCR option string "\'malformed_json\'" must be a JSON object' in result.stderr


def test_both_ocr_and_socr(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--ocr', '{"language": ["eng"]}', '--socr', 'eng')
    assert result.exit_code == 2
    assert 'Cannot specify both --ocr and --socr simultaneously.' in result.stderr


@pytest.mark.skipif(not is_ocrmypdf_available(), reason='ocrmypdf not available')
def test_socr(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, mocker: MockerFixture, caplog: pytest.LogCaptureFixture) -> None:
    # ruff: ignore[import-outside-top-level]
    import ocrmypdf.exceptions

    # This is an imitation of the OCRmyPDF API only useful for this particular test
    def mock_ocr_impl(
    # ruff: disable[unused-function-parameter]
        input_file_or_options: pathlib.Path,
        output_file: pathlib.Path,
        languages: Iterable[str] | None = None,
        **options: Any,  # ruff: ignore[any-type]
    # ruff: enable[unused-function-parameter]
    ) -> ocrmypdf.exceptions.ExitCode:
        shutil.copy(
            input_file_or_options,
            output_file,
        )

        return ocrmypdf.exceptions.ExitCode.ok

    mock_ocr = Mock(wraps=mock_ocr_impl)
    mocker.patch('ocrmypdf.api.ocr', mock_ocr)

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--socr', 'eng', '--verbose')
    assert result.exit_code == 0
    assert mock_ocr.call_count == 1
    assert mock_ocr.call_args.kwargs.get('languages') == ['eng']
    assert 'OCRmyPDF finished.' in caplog.text


@pytest.mark.skipif(not is_ocrmypdf_available(), reason='ocrmypdf not available')
def test_socr_failure(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, mocker: MockerFixture, caplog: pytest.LogCaptureFixture) -> None:
    # ruff: ignore[import-outside-top-level]
    import ocrmypdf.exceptions

    # This is an imitation of the OCRmyPDF API only useful for this particular test
    def mock_ocr_impl(
    # ruff: disable[unused-function-parameter]
        input_file_or_options: pathlib.Path,
        output_file: pathlib.Path,
        languages: Iterable[str] | None = None,
        **options: Any,  # ruff: ignore[any-type]
    # ruff: enable[unused-function-parameter]
    ) -> ocrmypdf.exceptions.ExitCode:
        raise ValueError('57 is not prime')

    mock_ocr = Mock(wraps=mock_ocr_impl)
    mocker.patch('ocrmypdf.api.ocr', mock_ocr)

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '--socr', 'eng')
    assert result.exit_code == 0
    assert 'OCRmyPDF failed.' in caplog.text


@pytest.mark.skipif(not is_ocrmypdf_available(), reason='ocrmypdf not available')
def test_optimizer(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path, mocker: MockerFixture, caplog: pytest.LogCaptureFixture) -> None:
    # ruff: ignore[import-outside-top-level]
    import ocrmypdf.optimize

    # This is an imitation of the OCRmyPDF API only useful for this particular test
    def mock_optimize_impl(
    # ruff: disable[unused-function-parameter]
        input_file: pathlib.Path,
        output_file: pathlib.Path,
        context: ocrmypdf.optimize.PdfContext,
        save_settings: dict[str, Any],
        executor: ocrmypdf.optimize.Executor = ocrmypdf.optimize.DEFAULT_EXECUTOR,
    # ruff: enable[unused-function-parameter]
    ) -> pathlib.Path:
        shutil.copy(
            input_file,
            output_file,
        )
        return output_file

    mock_optimize = Mock(wraps=mock_optimize_impl)
    mocker.patch('ocrmypdf.optimize.optimize', mock_optimize)

    result = cli_runner.invoke(fixture_dir / 'lipsum.djvu', '-O3')
    assert result.exit_code == 0
    assert mock_optimize.call_count == 1
    assert mock_optimize.call_args.args[2].options.optimize == 3

    assert 'Performing level 3 optimization.' in caplog.text
    assert re.search(r'The optimized file has size \d+.\d{2} KiB, which is 100\.0\% of the raw combined file', caplog.text)


def test_no_text(cli_runner: DpsPrepRunner, fixture_dir: pathlib.Path) -> None:
    result = cli_runner.invoke('--no-text', fixture_dir / 'lipsum.djvu')
    assert result.exit_code == 0
    assert cli_runner.current_dir.joinpath('lipsum.pdf').exists()
