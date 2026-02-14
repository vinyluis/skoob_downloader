"""Tests for format converters."""
import csv
import json
from pathlib import Path

import pytest

from skoob_downloader.converters import (
  GOODREADS_COLUMNS,
  _build_bookshelves,
  _detect_shelf_type,
  _format_date_goodreads,
  _format_isbn,
  _isbn10_to_isbn13,
  _owned_copies,
  _rating_to_int,
  _read_count,
  book_to_goodreads_row,
  to_goodreads_csv,
  to_json,
)
from skoob_downloader.models import Genre, ReadingStatus, SkoobBook


class TestISBN10ToISBN13:
  def test_brazilian_isbn(self):
    """6555129093 -> 9786555129090 (Demon Slayer #12)."""
    assert _isbn10_to_isbn13('6555129093') == '9786555129090'

  def test_english_isbn(self):
    """0449214923 -> 9780449214923 (Think and Grow Rich)."""
    assert _isbn10_to_isbn13('0449214923') == '9780449214923'

  def test_check_digit_zero(self):
    """ISBN where new check digit is 0."""
    assert _isbn10_to_isbn13('0262048973') == '9780262048972'


class TestFormatISBN:
  def test_valid_isbn13(self):
    assert _format_isbn('9786586015232') == '="9786586015232"'

  def test_isbn10_converted_to_isbn13(self):
    """10-digit ISBNs should be auto-converted to 13-digit."""
    result = _format_isbn('6555129093')
    assert result == '="9786555129090"'

  def test_none_isbn(self):
    assert _format_isbn(None) == ''

  def test_empty_isbn(self):
    assert _format_isbn('') == ''


class TestFormatDate:
  def test_iso_format_with_millis(self):
    assert _format_date_goodreads('2026-01-17T01:21:27.505Z') == '2026/01/17'

  def test_iso_format_date_only(self):
    assert _format_date_goodreads('2025-10-26') == '2025/10/26'

  def test_dd_mm_yyyy_format(self):
    """Dates from reading journey are in DD/MM/YYYY."""
    assert _format_date_goodreads('28/08/2023') == '2023/08/28'

  def test_none_date(self):
    assert _format_date_goodreads(None) == ''

  def test_empty_date(self):
    assert _format_date_goodreads('') == ''


class TestRatingToInt:
  def test_integer_rating(self):
    assert _rating_to_int(4.0) == '4'

  def test_half_rating_rounds(self):
    assert _rating_to_int(4.5) == '4'

  def test_none_rating(self):
    assert _rating_to_int(None) == '0'

  def test_zero_rating(self):
    assert _rating_to_int(0) == '0'

  def test_high_half_rating(self):
    assert _rating_to_int(3.7) == '4'

  def test_rating_zeroed_for_want_to_read(self):
    """Goodreads auto-moves rated books to 'read', so zero out for non-read."""
    assert _rating_to_int(5.0, ReadingStatus.WANT_TO_READ) == '0'

  def test_rating_zeroed_for_reading(self):
    assert _rating_to_int(4.0, ReadingStatus.READING) == '0'

  def test_rating_kept_for_read(self):
    assert _rating_to_int(4.0, ReadingStatus.READ) == '4'

  def test_rating_kept_for_rereading(self):
    assert _rating_to_int(3.0, ReadingStatus.REREADING) == '3'


class TestBuildBookshelves:
  def test_with_genres_and_labels(self, sample_skoob_book):
    shelves = _build_bookshelves(sample_skoob_book)
    assert 'fantasia' in shelves
    assert 'ficção' in shelves
    assert 'favorited' in shelves
    assert 'owned' in shelves
    assert 'lent' not in shelves

  def test_abandoned_adds_shelf(self, sample_abandoned_book):
    shelves = _build_bookshelves(sample_abandoned_book)
    assert 'abandoned' in shelves

  def test_minimal_book(self, sample_skoob_book_minimal):
    shelves = _build_bookshelves(sample_skoob_book_minimal)
    assert shelves == 'to-read'

  def test_split_shelves_regular_book(self, sample_skoob_book):
    shelves = _build_bookshelves(sample_skoob_book, split_shelves=True)
    assert 'books' in shelves

  def test_split_shelves_manga(self, sample_manga_book):
    shelves = _build_bookshelves(sample_manga_book, split_shelves=True)
    assert 'manga' in shelves

  def test_split_shelves_comics(self, sample_comics_book):
    shelves = _build_bookshelves(sample_comics_book, split_shelves=True)
    assert 'comics' in shelves

  def test_no_split_shelves_by_default(self, sample_manga_book):
    shelves = _build_bookshelves(sample_manga_book)
    assert 'manga' not in shelves.split(', ')


class TestDetectShelfType:
  def test_regular_book(self, sample_skoob_book):
    assert _detect_shelf_type(sample_skoob_book) == 'books'

  def test_manga_by_title(self, sample_manga_book):
    assert _detect_shelf_type(sample_manga_book) == 'manga'

  def test_comics(self, sample_comics_book):
    assert _detect_shelf_type(sample_comics_book) == 'comics'

  def test_no_genres(self, sample_skoob_book_minimal):
    assert _detect_shelf_type(sample_skoob_book_minimal) == 'books'


class TestReadCount:
  def test_read_book(self, sample_skoob_book):
    assert _read_count(sample_skoob_book) == '1'

  def test_want_to_read(self, sample_skoob_book_minimal):
    assert _read_count(sample_skoob_book_minimal) == '0'

  def test_abandoned(self, sample_abandoned_book):
    assert _read_count(sample_abandoned_book) == '0'


class TestOwnedCopies:
  def test_owned_book(self, sample_skoob_book):
    assert _owned_copies(sample_skoob_book) == '1'

  def test_not_owned(self, sample_skoob_book_minimal):
    assert _owned_copies(sample_skoob_book_minimal) == '0'


class TestBookToGoodreadsRow:
  def test_full_book(self, sample_skoob_book):
    row = book_to_goodreads_row(sample_skoob_book)
    assert row['Title'] == 'Foundryside'
    assert row['Author'] == 'Robert Jackson Bennett'
    assert row['ISBN13'] == '="9786586015232"'
    assert row['My Rating'] == '4'
    assert row['Publisher'] == 'Morro Branco'
    assert row['Number of Pages'] == '640'
    assert row['Year Published'] == '2021'
    assert row['Date Read'] == '2026/01/17'
    assert row['Date Added'] == '2023/08/28'
    assert row['Exclusive Shelf'] == 'read'
    assert row['Read Count'] == '1'
    assert row['Owned Copies'] == '1'

  def test_minimal_book(self, sample_skoob_book_minimal):
    row = book_to_goodreads_row(sample_skoob_book_minimal)
    assert row['Title'] == '1984'
    assert row['ISBN13'] == ''
    assert row['My Rating'] == '0'
    assert row['Date Read'] == ''
    assert row['Exclusive Shelf'] == 'to-read'

  def test_abandoned_book(self, sample_abandoned_book):
    row = book_to_goodreads_row(sample_abandoned_book)
    assert row['Exclusive Shelf'] == 'to-read'
    assert 'abandoned' in row['Bookshelves']

  def test_no_tags(self, sample_skoob_book):
    row = book_to_goodreads_row(sample_skoob_book, include_tags=False)
    assert row['Bookshelves'] == 'read'

  def test_no_tags_with_split_shelves(self, sample_manga_book):
    """No tags but split shelves should still show the category."""
    row = book_to_goodreads_row(
      sample_manga_book, include_tags=False, split_shelves=True,
    )
    assert row['Bookshelves'] == 'read, manga'

  def test_split_shelves(self, sample_manga_book):
    row = book_to_goodreads_row(sample_manga_book, split_shelves=True)
    assert 'manga' in row['Bookshelves']
    assert 'aventura' in row['Bookshelves']

  def test_want_to_read_rating_zeroed(self, sample_skoob_book_minimal):
    """Books marked want_to_read should not have ratings in Goodreads export."""
    book = SkoobBook(
      title='Rated Want To Read',
      author='Author',
      status=ReadingStatus.WANT_TO_READ,
      rating=5.0,
      slug='test-123ed456.html',
      edition_id=123,
      book_id=456,
    )
    row = book_to_goodreads_row(book)
    assert row['My Rating'] == '0'

  def test_all_columns_present(self, sample_skoob_book):
    row = book_to_goodreads_row(sample_skoob_book)
    for col in GOODREADS_COLUMNS:
      assert col in row


class TestToGoodreadsCSV:
  def test_writes_csv_with_headers(self, tmp_path, sample_skoob_book, sample_skoob_book_minimal):
    output = tmp_path / 'test_export.csv'
    to_goodreads_csv([sample_skoob_book, sample_skoob_book_minimal], output)

    with open(output, newline='', encoding='utf-8') as f:
      reader = csv.DictReader(f)
      rows = list(reader)

    assert len(rows) == 2
    assert rows[0]['Title'] == 'Foundryside'
    assert rows[1]['Title'] == '1984'
    assert set(reader.fieldnames) == set(GOODREADS_COLUMNS)

  def test_empty_list(self, tmp_path):
    output = tmp_path / 'empty.csv'
    to_goodreads_csv([], output)

    with open(output, newline='', encoding='utf-8') as f:
      reader = csv.DictReader(f)
      rows = list(reader)

    assert len(rows) == 0
    assert set(reader.fieldnames) == set(GOODREADS_COLUMNS)


class TestToJSON:
  def test_writes_json(self, tmp_path, sample_skoob_book, sample_skoob_book_minimal):
    output = tmp_path / 'test_export.json'
    to_json([sample_skoob_book, sample_skoob_book_minimal], output)

    with open(output, encoding='utf-8') as f:
      data = json.load(f)

    assert len(data) == 2
    assert data[0]['title'] == 'Foundryside'
    assert data[0]['isbn'] == '9786586015232'
    assert data[1]['title'] == '1984'
    assert data[1]['isbn'] is None

  def test_preserves_unicode(self, tmp_path, sample_skoob_book):
    output = tmp_path / 'unicode.json'
    to_json([sample_skoob_book], output)

    with open(output, encoding='utf-8') as f:
      content = f.read()

    # ensure_ascii=False should preserve Portuguese characters
    assert 'Fundição' in content or 'Fantasia' in content
