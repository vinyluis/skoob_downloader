"""Convert Skoob data to Goodreads CSV and JSON export formats."""
import csv
import json
from datetime import datetime
from pathlib import Path

from skoob_downloader.models import ReadingStatus, SkoobBook

SKOOB_BASE_URL = 'https://skoob.com.br/pt/book'

# Genre name used by Skoob for comics/manga
COMICS_GENRE = 'HQ, comics, mangá'

# Skoob status -> Goodreads exclusive shelf
STATUS_MAP: dict[ReadingStatus, str] = {
  ReadingStatus.READ: 'read',
  ReadingStatus.READING: 'currently-reading',
  ReadingStatus.WANT_TO_READ: 'to-read',
  ReadingStatus.REREADING: 'currently-reading',
  ReadingStatus.ABANDONED: 'to-read',
}

GOODREADS_COLUMNS = [
  'Title',
  'Author',
  'ISBN13',
  'My Rating',
  'Average Rating',
  'Publisher',
  'Number of Pages',
  'Year Published',
  'Date Read',
  'Date Added',
  'Bookshelves',
  'Exclusive Shelf',
  'My Review',
  'Read Count',
  'Owned Copies',
]


def _isbn10_to_isbn13(isbn10: str) -> str:
  """Convert a 10-digit ISBN to 13-digit by prepending 978 and recalculating check digit."""
  base = '978' + isbn10[:9]
  total = sum(
    int(d) * (1 if i % 2 == 0 else 3)
    for i, d in enumerate(base)
  )
  check = (10 - (total % 10)) % 10
  return base + str(check)


def _format_isbn(isbn: str | None) -> str:
  """Format ISBN in Goodreads convention: ="ISBN". Converts ISBN-10 to ISBN-13."""
  if not isbn:
    return ''
  # Filter out non-ISBN codes (EAN barcodes, ISSNs)
  if len(isbn) == 13 and not isbn.startswith(('978', '979')):
    return ''
  if len(isbn) == 10:
    isbn = _isbn10_to_isbn13(isbn)
  return f'="{isbn}"'


def _format_date_goodreads(date_str: str | None) -> str:
  """Convert ISO date or DD/MM/YYYY to Goodreads YYYY/MM/DD format."""
  if not date_str:
    return ''
  # Try ISO format first (from API: 2025-10-26T14:47:35.517Z)
  for fmt in ('%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%d'):
    try:
      dt = datetime.strptime(date_str, fmt)
      return dt.strftime('%Y/%m/%d')
    except ValueError:
      continue
  # Try DD/MM/YYYY format (from reading journey: 16/01/2026)
  try:
    dt = datetime.strptime(date_str, '%d/%m/%Y')
    return dt.strftime('%Y/%m/%d')
  except ValueError:
    return date_str


def _rating_to_int(rating: float | None, status: ReadingStatus | None = None) -> str:
  """Convert Skoob float rating to Goodreads integer (0-5).

  Goodreads doesn't allow rating unread books. If a to-read book has a
  rating, Goodreads will auto-move it to "read". So we zero out ratings
  for non-read statuses.
  """
  if rating is None or rating == 0:
    return '0'
  # Only export ratings for books marked as read or rereading
  if status and status not in (ReadingStatus.READ, ReadingStatus.REREADING):
    return '0'
  return str(round(rating))


def _detect_shelf_type(book: SkoobBook) -> str:
  """Detect if a book is a manga, comic/HQ, or regular book based on genres."""
  has_comics_genre = any(g.name == COMICS_GENRE for g in book.genres)
  if not has_comics_genre:
    return 'books'
  title_lower = book.title.lower()
  # Manga detection: Japanese series typically have # volume numbering
  # and known manga titles/publishers
  manga_keywords = ['manga', 'mangá', 'one piece', 'demon slayer', 'naruto',
                    'dragon ball', 'bleach', 'gantz', 'kekkaishi', '.hack']
  if any(kw in title_lower for kw in manga_keywords):
    return 'manga'
  return 'comics'


def _build_bookshelves(
  book: SkoobBook,
  include_tags: bool = True,
  split_shelves: bool = False,
) -> str:
  """Build Goodreads bookshelves string from genres, labels, and categories.

  Args:
    book: The book to build shelves for.
    include_tags: Include granular tags (genres, labels, status tags).
    split_shelves: Add high-level category (books/manga/comics).
  """
  shelves: list[str] = []

  # Goodreads requires the exclusive shelf in Bookshelves too,
  # otherwise it defaults everything to "read"
  exclusive = STATUS_MAP.get(book.status, 'to-read')
  shelves.append(exclusive)

  if split_shelves:
    shelves.append(_detect_shelf_type(book))

  if include_tags:
    if book.status == ReadingStatus.ABANDONED:
      shelves.append('abandoned')

    if book.status == ReadingStatus.REREADING:
      shelves.append('rereading')

    for genre in book.genres:
      shelf_name = genre.name.lower().replace(' ', '-')
      shelves.append(shelf_name)

    for label in book.labels:
      if label.is_selected:
        shelves.append(label.type)

  return ', '.join(shelves)


def _read_count(book: SkoobBook) -> str:
  """Determine read count based on status."""
  if book.status == ReadingStatus.READ:
    return '1'
  if book.status == ReadingStatus.REREADING:
    return '2'
  return '0'


def _owned_copies(book: SkoobBook) -> str:
  """Check if user owns the book."""
  for label in book.labels:
    if label.type == 'owned' and label.is_selected:
      return '1'
  return '0'


def _review_for_goodreads(book: SkoobBook) -> str:
  """Return review text only for read/rereading books."""
  if book.review and book.status in (ReadingStatus.READ, ReadingStatus.REREADING):
    return book.review
  return ''


def book_to_goodreads_row(
  book: SkoobBook,
  include_tags: bool = True,
  split_shelves: bool = False,
) -> dict[str, str]:
  """Convert a single SkoobBook to a Goodreads CSV row."""
  bookshelves = _build_bookshelves(
    book, include_tags=include_tags, split_shelves=split_shelves,
  )
  return {
    'Title': book.title,
    'Author': book.author,
    'ISBN13': _format_isbn(book.isbn),
    'My Rating': _rating_to_int(book.rating, book.status),
    'Average Rating': '',
    'Publisher': book.publisher,
    'Number of Pages': str(book.pages) if book.pages else '',
    'Year Published': str(book.year) if book.year else '',
    'Date Read': _format_date_goodreads(book.finished_at),
    'Date Added': _format_date_goodreads(book.date_added),
    'Bookshelves': bookshelves,
    'Exclusive Shelf': STATUS_MAP.get(book.status, 'to-read'),
    'My Review': _review_for_goodreads(book),
    'Read Count': _read_count(book),
    'Owned Copies': _owned_copies(book),
  }


def to_goodreads_csv(
  books: list[SkoobBook],
  output_path: str | Path,
  include_tags: bool = True,
  split_shelves: bool = False,
) -> Path:
  """Export books to a Goodreads-compatible CSV file."""
  output_path = Path(output_path)
  with open(output_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=GOODREADS_COLUMNS)
    writer.writeheader()
    for book in books:
      writer.writerow(book_to_goodreads_row(
        book, include_tags=include_tags, split_shelves=split_shelves,
      ))
  return output_path


def to_json(books: list[SkoobBook], output_path: str | Path) -> Path:
  """Export books to a JSON file with full Skoob data."""
  output_path = Path(output_path)
  data = [book.model_dump(mode='json') for book in books]
  with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
  return output_path
