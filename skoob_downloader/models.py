"""Pydantic models for Skoob API responses."""
from enum import Enum

from pydantic import BaseModel, Field


class ReadingStatus(str, Enum):
  """Skoob reading status values."""
  READ = 'read'
  READING = 'reading'
  WANT_TO_READ = 'want_to_read'
  REREADING = 'rereading'
  ABANDONED = 'abandoned'


class BookshelfItem(BaseModel):
  """A book entry from the Skoob bookshelf API."""
  title: str
  author: str
  publisher: str = ''
  year: int | None = None
  pages: int | None = None
  status: ReadingStatus
  rating: float | None = None
  progress: int | None = None
  finished_at: str | None = None
  cover_filename: str = ''
  slug: str
  edition_id: int
  book_id: int


class Label(BaseModel):
  """A book label (owned, favorited, etc.)."""
  type: str
  title: str
  is_selected: bool


class ReadingJourneyStep(BaseModel):
  """A step in the reading journey timeline."""
  type: str
  label: str
  value: str | None = None


class AboutItem(BaseModel):
  """An item from the book's about section (publisher, year, ISBN, etc.)."""
  type: str
  label: str


class Genre(BaseModel):
  """A book genre."""
  id: int
  name: str


class BookDetail(BaseModel):
  """Extended book details from the book detail API."""
  isbn: str | None = None
  genres: list[Genre] = Field(default_factory=list)
  language: str = ''
  subtitle: str | None = ''
  synopsis: str | None = ''
  labels: list[Label] = Field(default_factory=list)
  reading_journey: list[ReadingJourneyStep] = Field(default_factory=list)
  date_added: str | None = None
  has_review: bool = False
  review: str | None = None

  @classmethod
  def from_api_response(cls, data: dict) -> 'BookDetail':
    """Parse book detail from the raw API response."""
    about = data.get('about', {})
    about_items = about.get('items', [])

    isbn = None
    for item in about_items:
      if item.get('type') == 'isbn':
        isbn_label = item.get('label', '')
        # Formats: "ISBN-13: 9786586015232", "ISBN-1: 0", "ISBN: 1234567890"
        # Extract only the numeric part after the colon
        if ':' in isbn_label:
          isbn_value = isbn_label.split(':', 1)[1].strip()
        else:
          isbn_value = isbn_label.strip()
        # Only keep valid ISBNs (10 or 13 digits)
        # 13-digit ISBNs must start with 978 or 979 (excludes EAN barcodes and ISSNs)
        digits = ''.join(c for c in isbn_value if c.isdigit())
        if len(digits) == 13 and not digits.startswith(('978', '979')):
          pass  # Not a real ISBN (EAN barcode or ISSN)
        elif len(digits) in (10, 13):
          isbn = digits
        break

    genres_raw = data.get('genres', {}).get('items', [])
    genres = [Genre(**g) for g in genres_raw]

    labels_raw = data.get('labels', [])
    labels = [Label(**l) for l in labels_raw]

    journey_raw = data.get('reading_journey', {}).get('steps', [])
    reading_journey = [ReadingJourneyStep(**s) for s in journey_raw]

    date_added = None
    for step in reading_journey:
      if step.type == 'add_bookshelf' and step.value:
        date_added = step.value
        break

    return cls(
      isbn=isbn,
      genres=genres,
      language=data.get('language', ''),
      subtitle=data.get('subtitle', ''),
      synopsis=about.get('description', ''),
      labels=labels,
      reading_journey=reading_journey,
      date_added=date_added,
      has_review=data.get('has_review', False),
    )


class SkoobBook(BaseModel):
  """Combined book data from bookshelf + optional detail."""
  # From bookshelf
  title: str
  author: str
  publisher: str = ''
  year: int | None = None
  pages: int | None = None
  status: ReadingStatus
  rating: float | None = None
  progress: int | None = None
  finished_at: str | None = None
  cover_filename: str = ''
  slug: str
  edition_id: int
  book_id: int
  # From detail (optional)
  isbn: str | None = None
  genres: list[Genre] = Field(default_factory=list)
  language: str = ''
  subtitle: str | None = ''
  synopsis: str | None = ''
  labels: list[Label] = Field(default_factory=list)
  reading_journey: list[ReadingJourneyStep] = Field(default_factory=list)
  date_added: str | None = None
  has_review: bool = False
  review: str | None = None

  @classmethod
  def from_bookshelf_and_detail(
    cls,
    item: BookshelfItem,
    detail: BookDetail | None = None,
  ) -> 'SkoobBook':
    """Merge bookshelf item with optional book detail."""
    data = item.model_dump()
    if detail:
      data.update(detail.model_dump())
    return cls(**data)


class UserProfile(BaseModel):
  """User profile from the Skoob API."""
  id: str
  name: str
  books: int = 0
  pages_read: str = ''
  skoober_since: str = ''
