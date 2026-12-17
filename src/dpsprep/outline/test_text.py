__lazy_modules__ = ['pathlib']

import pathlib
import string

import djvu.decode
import pytest

from .text import TextExtractVisitor


def remove_whitespace(src: str) -> str:
    return src.translate({ord(c): None for c in string.whitespace})


def test_extract_djvu_page_text_words(fixture_dir: pathlib.Path) -> None:
    document = djvu.decode.Context().new_document(
        djvu.decode.FileURI(fixture_dir / 'lipsum_words.djvu'),
    )
    document.decoding_job.wait()

    djvu_page = document.pages[0]
    djvu_page.get_info()
    djvu_text = TextExtractVisitor().visit(djvu_page.text.sexpr)

    assert djvu_text is not None

    source_pdf_text = fixture_dir.joinpath('lipsum_01.txt').read_text(encoding='utf-8')

    assert remove_whitespace(djvu_text) == remove_whitespace(source_pdf_text)


def test_extract_djvu_page_text_lines(fixture_dir: pathlib.Path) -> None:
    document = djvu.decode.Context().new_document(
        djvu.decode.FileURI(fixture_dir / 'lipsum_lines.djvu'),
    )
    document.decoding_job.wait()

    djvu_page = document.pages[0]
    djvu_page.get_info()
    djvu_text = TextExtractVisitor().visit(djvu_page.text.sexpr)

    assert djvu_text is not None

    source_pdf_text = fixture_dir.joinpath('lipsum_01.txt').read_text(encoding='utf-8')

    assert remove_whitespace(djvu_text) == remove_whitespace(source_pdf_text)


def test_invalid_utf8(fixture_dir: pathlib.Path) -> None:
    document = djvu.decode.Context().new_document(
        djvu.decode.FileURI(fixture_dir / 'lipsum_words_invalid.djvu'),
    )
    document.decoding_job.wait()

    djvu_page = document.pages[0]
    djvu_page.get_info()
    first_word_sexpr = djvu_page.text.sexpr[5][5]

    # djvulibre cannot decode the first word
    with pytest.raises(UnicodeDecodeError):
        # ruff: ignore[useless-expression]
        first_word_sexpr.value

    first_word = TextExtractVisitor().visit(first_word_sexpr)
    assert first_word == ''
