"""Shared test fixtures with sample API responses."""
import pytest

from skoob_downloader.models import (
  BookDetail,
  BookshelfItem,
  Genre,
  Label,
  ReadingJourneyStep,
  ReadingStatus,
  SkoobBook,
)


SAMPLE_BOOKSHELF_API_RESPONSE = {
  'total_pages': 2,
  'total_items': 3,
  'user': {
    'is_my_profile': True,
    'id': 'user123',
    'name': 'Test User',
    'pagemeter': 5000,
    'photo_filename': 'https://example.com/photo.jpg',
    'slug': '123-test',
  },
  'items': [
    {
      'rating': 4,
      'progress': 100,
      'edition_id': 11931939,
      'year': 2021,
      'pages': 640,
      'title': 'Foundryside',
      'author': 'Robert Jackson Bennett',
      'publisher': 'Morro Branco',
      'status': 'read',
      'finished_at': '2026-01-17T01:21:27.505Z',
      'cover_filename': 'https://example.com/cover.jpg',
      'slug': 'foundryside-11936531ed11931939.html',
      'book_id': 11936531,
    },
    {
      'progress': 0,
      'edition_id': 412608,
      'year': 2009,
      'pages': 416,
      'title': '1984',
      'author': 'George Orwell',
      'publisher': 'Companhia das Letras',
      'status': 'want_to_read',
      'cover_filename': 'https://example.com/1984.jpg',
      'slug': '1984-941ed412608.html',
      'book_id': 941,
    },
  ],
}

SAMPLE_BOOK_DETAIL_API_RESPONSE = {
  'edition_id': 11931939,
  'book_id': 11936531,
  'pages': 640,
  'status': 'read',
  'title': 'Foundryside',
  'subtitle': 'Às margens da Fundição',
  'author': 'Robert Jackson Bennett',
  'language': 'Português Brasileiro',
  'publisher': 'Morro Branco',
  'slug': 'foundryside-11936531ed11931939.html',
  'about': {
    'title': 'Sinopse',
    'description': 'Uma história de magia e revolução.',
    'items': [
      {'type': 'publisher', 'label': 'Morro Branco'},
      {'type': 'year', 'label': '2021'},
      {'type': 'pages', 'label': '640 páginas'},
      {'type': 'isbn', 'label': 'ISBN-13: 9786586015232'},
      {'type': 'language', 'label': 'Português Brasileiro'},
    ],
  },
  'labels': [
    {'type': 'favorited', 'title': 'Favorito', 'is_selected': True},
    {'type': 'owned', 'title': 'Tenho', 'is_selected': True},
    {'type': 'lent', 'title': 'Emprestei', 'is_selected': False},
    {'type': 'desired', 'title': 'Desejado', 'is_selected': False},
  ],
  'genres': {
    'title': 'Gêneros',
    'items': [
      {'id': 15, 'name': 'Fantasia'},
      {'id': 34, 'name': 'Ficção'},
    ],
  },
  'reading_journey': {
    'title': 'Jornada de leitura',
    'steps': [
      {'type': 'review', 'label': 'Resenhou o livro', 'value': None},
      {'type': 'rating', 'label': 'Avaliou o livro', 'value': '4 (Muito Bom)'},
      {'type': 'reading_date', 'label': 'Preencheu a data de leitura', 'value': '16/01/2026'},
      {'type': 'finish_reading', 'label': 'Concluiu a leitura', 'value': 'Sim'},
      {'type': 'add_bookshelf', 'label': 'Adicionou à estante', 'value': '28/08/2023'},
      {'type': 'start', 'label': 'Início', 'value': None},
    ],
  },
}

SAMPLE_USER_PROFILE_API_RESPONSE = {
  'user': {
    'id': 'user123',
    'name': 'Test User',
    'books': 283,
    'pages_read': '67.963 páginas lidas',
    'skoober_since': 'Skoober desde Maio de 2012',
  },
}


@pytest.fixture
def sample_bookshelf_item() -> BookshelfItem:
  """A sample bookshelf item (read book with rating)."""
  return BookshelfItem(**SAMPLE_BOOKSHELF_API_RESPONSE['items'][0])


@pytest.fixture
def sample_bookshelf_item_want_to_read() -> BookshelfItem:
  """A sample bookshelf item (want to read, no rating)."""
  return BookshelfItem(**SAMPLE_BOOKSHELF_API_RESPONSE['items'][1])


@pytest.fixture
def sample_book_detail() -> BookDetail:
  """A sample parsed book detail."""
  return BookDetail.from_api_response(SAMPLE_BOOK_DETAIL_API_RESPONSE)


@pytest.fixture
def sample_skoob_book(sample_bookshelf_item, sample_book_detail) -> SkoobBook:
  """A fully-merged SkoobBook with detail data."""
  return SkoobBook.from_bookshelf_and_detail(sample_bookshelf_item, sample_book_detail)


@pytest.fixture
def sample_skoob_book_minimal(sample_bookshelf_item_want_to_read) -> SkoobBook:
  """A SkoobBook without detail data."""
  return SkoobBook.from_bookshelf_and_detail(sample_bookshelf_item_want_to_read)


@pytest.fixture
def sample_abandoned_book() -> SkoobBook:
  """A SkoobBook with abandoned status."""
  item = BookshelfItem(
    title='Abandoned Book',
    author='Some Author',
    publisher='Publisher',
    year=2020,
    pages=300,
    status=ReadingStatus.ABANDONED,
    slug='abandoned-book-123ed456.html',
    edition_id=456,
    book_id=123,
  )
  return SkoobBook.from_bookshelf_and_detail(item)


@pytest.fixture
def sample_manga_book() -> SkoobBook:
  """A SkoobBook that is a manga (One Piece)."""
  return SkoobBook(
    title='One Piece #106',
    author='Eiichiro Oda',
    publisher='Panini',
    year=2024,
    pages=200,
    status=ReadingStatus.READ,
    slug='one-piece-106-123ed456.html',
    edition_id=789,
    book_id=456,
    genres=[Genre(id=99, name='HQ, comics, mangá'), Genre(id=1, name='Aventura')],
  )


@pytest.fixture
def sample_comics_book() -> SkoobBook:
  """A SkoobBook that is a comic/HQ (not manga)."""
  return SkoobBook(
    title='Homem-Formiga',
    author='Marvel',
    publisher='Panini',
    year=2023,
    pages=120,
    status=ReadingStatus.READ,
    slug='homem-formiga-111ed222.html',
    edition_id=222,
    book_id=111,
    genres=[Genre(id=99, name='HQ, comics, mangá')],
  )
