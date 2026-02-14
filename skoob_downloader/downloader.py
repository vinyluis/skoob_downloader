"""Orchestrates downloading all Skoob data and exporting it."""
import asyncio
import logging
from pathlib import Path

from skoob_downloader.client import SkoobClient
from skoob_downloader.converters import to_goodreads_csv, to_json
from skoob_downloader.models import BookDetail, SkoobBook

logger = logging.getLogger(__name__)


class SkoobDownloader:
  """Downloads all Skoob bookshelf data and exports to various formats."""

  def __init__(self, client: SkoobClient, delay: float = 0.5):
    self.client = client
    self.delay = delay

  async def download_all(self, include_details: bool = True) -> list[SkoobBook]:
    """Download all books from the user's bookshelf.

    Args:
      include_details: If True, fetch full book details (ISBN, genres, etc.)
        for each book. This makes N additional API calls.

    Returns:
      List of SkoobBook with all available data.
    """
    print('Buscando estante...')
    items = await self.client.get_all_bookshelf(delay=self.delay)
    total = len(items)
    print(f'Encontrados {total} livros.')

    books: list[SkoobBook] = []
    for i, item in enumerate(items, start=1):
      detail = None
      review = None
      if include_details:
        print(f'[{i}/{total}] Buscando detalhes: {item.title}')
        try:
          detail = await self.client.get_book_detail(item.slug)
        except Exception as e:
          logger.warning('Falha ao buscar detalhes de "%s": %s', item.title, e)
          print(f'  Aviso: falha ao buscar detalhes de "{item.title}"')
        # Fetch user's review if they wrote one
        if detail and detail.has_review:
          try:
            await asyncio.sleep(self.delay)
            review = await self.client.get_user_review(item.edition_id)
            if review:
              detail.review = review
              print(f'  Resenha encontrada.')
          except Exception as e:
            logger.warning('Falha ao buscar resenha de "%s": %s', item.title, e)
        if i < total:
          await asyncio.sleep(self.delay)

      books.append(SkoobBook.from_bookshelf_and_detail(item, detail))

    print(f'Download completo: {len(books)} livros.')
    return books


async def run_download(
  token: str,
  user_id: str | None = None,
  output: str = 'skoob',
  fmt: str = 'all',
  include_details: bool = True,
  include_tags: bool = True,
  split_shelves: bool = False,
  delay: float = 0.5,
) -> None:
  """Run the full download and export pipeline.

  Args:
    token: JWT authentication token.
    user_id: Skoob user ID (auto-detected from token if not provided).
    output: Output file base name (CSV: {output}_export.csv, JSON: {output}_backup.json).
    fmt: Export format ('goodreads', 'json', or 'all').
    include_details: Whether to fetch individual book details.
    include_tags: Whether to include genre/label tags in Bookshelves column.
    split_shelves: Whether to add book type shelf (books/manga/comics).
    delay: Delay between API requests in seconds.
  """
  async with SkoobClient(token, user_id) as client:
    profile = await client.get_user_profile()
    print(f'Usuário: {profile.name} ({profile.books} livros)')

    downloader = SkoobDownloader(client, delay=delay)
    books = await downloader.download_all(include_details=include_details)

    if fmt in ('goodreads', 'all'):
      csv_path = to_goodreads_csv(
        books, f'{output}_export.csv',
        include_tags=include_tags,
        split_shelves=split_shelves,
      )
      print(f'Exportado para Goodreads/StoryGraph: {csv_path}')

    if fmt in ('json', 'all'):
      json_path = to_json(books, f'{output}_backup.json')
      print(f'Exportado para JSON: {json_path}')
