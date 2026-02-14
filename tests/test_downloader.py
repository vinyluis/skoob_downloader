"""Tests for the download orchestrator."""
from unittest.mock import AsyncMock, patch

import pytest

from skoob_downloader.downloader import SkoobDownloader
from skoob_downloader.models import BookDetail, BookshelfItem, ReadingStatus


def _make_bookshelf_item(title: str, status: str = 'read') -> BookshelfItem:
  """Create a minimal BookshelfItem for testing."""
  return BookshelfItem(
    title=title,
    author='Author',
    publisher='Publisher',
    year=2021,
    pages=300,
    status=status,
    slug=f'{title.lower().replace(" ", "-")}-123ed456.html',
    edition_id=456,
    book_id=123,
  )


def _make_book_detail(isbn: str = '9781234567890') -> BookDetail:
  """Create a minimal BookDetail for testing."""
  return BookDetail(isbn=isbn, language='English')


class TestSkoobDownloader:
  @pytest.mark.asyncio
  async def test_download_all_with_details(self):
    """Downloads bookshelf and fetches details for each book."""
    items = [_make_bookshelf_item('Book A'), _make_bookshelf_item('Book B')]
    detail = _make_book_detail()

    client = AsyncMock()
    client.get_all_bookshelf = AsyncMock(return_value=items)
    client.get_book_detail = AsyncMock(return_value=detail)

    downloader = SkoobDownloader(client, delay=0)
    books = await downloader.download_all(include_details=True)

    assert len(books) == 2
    assert books[0].isbn == '9781234567890'
    assert books[1].isbn == '9781234567890'
    assert client.get_book_detail.call_count == 2

  @pytest.mark.asyncio
  async def test_download_all_without_details(self):
    """Downloads bookshelf only, no detail fetching."""
    items = [_make_bookshelf_item('Book A')]

    client = AsyncMock()
    client.get_all_bookshelf = AsyncMock(return_value=items)

    downloader = SkoobDownloader(client, delay=0)
    books = await downloader.download_all(include_details=False)

    assert len(books) == 1
    assert books[0].isbn is None
    client.get_book_detail.assert_not_called()

  @pytest.mark.asyncio
  async def test_continues_on_detail_failure(self):
    """Continues downloading even if a book detail fetch fails."""
    items = [_make_bookshelf_item('Good'), _make_bookshelf_item('Bad'), _make_bookshelf_item('Good2')]
    detail = _make_book_detail()

    client = AsyncMock()
    client.get_all_bookshelf = AsyncMock(return_value=items)
    client.get_book_detail = AsyncMock(
      side_effect=[detail, Exception('API error'), detail],
    )

    downloader = SkoobDownloader(client, delay=0)
    books = await downloader.download_all(include_details=True)

    assert len(books) == 3
    assert books[0].isbn == '9781234567890'
    assert books[1].isbn is None  # Failed, no detail
    assert books[2].isbn == '9781234567890'
