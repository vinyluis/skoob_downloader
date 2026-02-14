"""Tests for Pydantic models."""
from skoob_downloader.models import (
  BookDetail,
  BookshelfItem,
  ReadingStatus,
  SkoobBook,
  UserProfile,
)
from tests.conftest import (
  SAMPLE_BOOK_DETAIL_API_RESPONSE,
  SAMPLE_BOOKSHELF_API_RESPONSE,
  SAMPLE_USER_PROFILE_API_RESPONSE,
)


class TestBookshelfItem:
  def test_parse_read_book(self):
    """Parse a read book with rating from API response."""
    raw = SAMPLE_BOOKSHELF_API_RESPONSE['items'][0]
    item = BookshelfItem(**raw)
    assert item.title == 'Foundryside'
    assert item.author == 'Robert Jackson Bennett'
    assert item.status == ReadingStatus.READ
    assert item.rating == 4
    assert item.pages == 640
    assert item.finished_at == '2026-01-17T01:21:27.505Z'

  def test_parse_want_to_read_book(self):
    """Parse a want-to-read book without rating."""
    raw = SAMPLE_BOOKSHELF_API_RESPONSE['items'][1]
    item = BookshelfItem(**raw)
    assert item.title == '1984'
    assert item.status == ReadingStatus.WANT_TO_READ
    assert item.rating is None
    assert item.finished_at is None

  def test_missing_optional_fields(self):
    """Handle missing optional fields gracefully."""
    item = BookshelfItem(
      title='Test',
      author='Author',
      status='read',
      slug='test-slug.html',
      edition_id=1,
      book_id=1,
    )
    assert item.pages is None
    assert item.year is None
    assert item.rating is None
    assert item.publisher == ''


class TestBookDetail:
  def test_parse_isbn(self):
    """Extract ISBN from about items."""
    detail = BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)
    assert detail.isbn == '9786586015232'

  def test_parse_genres(self):
    """Extract genres from response."""
    detail = BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)
    assert len(detail.genres) == 2
    assert detail.genres[0].name == 'Fantasia'
    assert detail.genres[1].name == 'Ficção'

  def test_parse_labels(self):
    """Extract labels (owned, favorited, etc.)."""
    detail = BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)
    assert len(detail.labels) == 4
    favorited = next(l for l in detail.labels if l.type == 'favorited')
    assert favorited.is_selected is True
    owned = next(l for l in detail.labels if l.type == 'owned')
    assert owned.is_selected is True

  def test_parse_reading_journey(self):
    """Extract reading journey and date_added."""
    detail = BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)
    assert detail.date_added == '28/08/2023'
    assert len(detail.reading_journey) == 6

  def test_parse_synopsis(self):
    """Extract synopsis from about section."""
    detail = BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)
    assert detail.synopsis == 'Uma história de magia e revolução.'

  def test_missing_isbn(self):
    """Handle response without ISBN."""
    data = {**SAMPLE_BOOK_DETAIL_API_RESPONSE, 'about': {'items': []}}
    detail = BookDetail.from_api_response(data)
    assert detail.isbn is None

  def test_empty_response(self):
    """Handle empty/minimal API response."""
    detail = BookDetail.from_api_response({})
    assert detail.isbn is None
    assert detail.genres == []
    assert detail.labels == []


class TestSkoobBook:
  def test_merge_with_detail(self, sample_bookshelf_item, sample_book_detail):
    """Merge bookshelf item with book detail."""
    book = SkoobBook.from_bookshelf_and_detail(sample_bookshelf_item, sample_book_detail)
    # From bookshelf
    assert book.title == 'Foundryside'
    assert book.status == ReadingStatus.READ
    # From detail
    assert book.isbn == '9786586015232'
    assert len(book.genres) == 2
    assert book.date_added == '28/08/2023'

  def test_merge_without_detail(self, sample_bookshelf_item_want_to_read):
    """Merge bookshelf item without detail data."""
    book = SkoobBook.from_bookshelf_and_detail(sample_bookshelf_item_want_to_read)
    assert book.title == '1984'
    assert book.isbn is None
    assert book.genres == []


class TestUserProfile:
  def test_parse_profile(self):
    """Parse user profile from API response."""
    data = SAMPLE_USER_PROFILE_API_RESPONSE['user']
    profile = UserProfile(**data)
    assert profile.id == 'user123'
    assert profile.name == 'Test User'
    assert profile.books == 283
