"""Skoob API client for fetching bookshelf and book details."""
import asyncio
import base64
import json
import logging

import httpx

from skoob_downloader.models import (
  BookDetail,
  BookshelfItem,
  UserProfile,
)

logger = logging.getLogger(__name__)

BASE_URL = 'https://prd-api.skoob.com.br/api/v1'
BOOKSHELF_PAGE_LIMIT = 30
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2.0


def decode_user_id_from_jwt(token: str) -> str:
  """Extract user_id from JWT token payload without verification."""
  parts = token.split('.')
  if len(parts) != 3:
    raise ValueError('Invalid JWT token format')
  # Pad base64 payload
  payload_b64 = parts[1]
  padding = 4 - len(payload_b64) % 4
  if padding != 4:
    payload_b64 += '=' * padding
  payload = json.loads(base64.urlsafe_b64decode(payload_b64))
  user_id = payload.get('id')
  if not user_id:
    raise ValueError('JWT token does not contain user id')
  return user_id


class SkoobClient:
  """Async client for the Skoob API."""

  def __init__(self, token: str, user_id: str | None = None):
    self.token = token
    self.user_id = user_id or decode_user_id_from_jwt(token)
    self._client = httpx.AsyncClient(
      base_url=BASE_URL,
      headers={
        'authorization': token,
        'content-type': 'application/json',
        'origin': 'https://www.skoob.com.br',
        'referer': 'https://www.skoob.com.br/',
        'user-agent': (
          'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
          'AppleWebKit/537.36 (KHTML, like Gecko) '
          'Chrome/144.0.0.0 Safari/537.36'
        ),
      },
      timeout=30.0,
    )

  async def close(self):
    """Close the underlying HTTP client."""
    await self._client.aclose()

  async def __aenter__(self):
    return self

  async def __aexit__(self, *args):
    await self.close()

  async def _request_with_retry(self, method: str, url: str, **kwargs) -> httpx.Response:
    """Make a request with retry logic for transient failures."""
    for attempt in range(MAX_RETRIES):
      try:
        response = await self._client.request(method, url, **kwargs)
        if response.status_code in (429, 500, 502, 503, 504):
          if attempt < MAX_RETRIES - 1:
            delay = RETRY_BASE_DELAY * (2 ** attempt)
            logger.warning(
              'Request to %s returned %d, retrying in %.1fs (attempt %d/%d)',
              url, response.status_code, delay, attempt + 1, MAX_RETRIES,
            )
            await asyncio.sleep(delay)
            continue
        response.raise_for_status()
        return response
      except httpx.TransportError as e:
        if attempt < MAX_RETRIES - 1:
          delay = RETRY_BASE_DELAY * (2 ** attempt)
          logger.warning(
            'Transport error for %s: %s, retrying in %.1fs (attempt %d/%d)',
            url, e, delay, attempt + 1, MAX_RETRIES,
          )
          await asyncio.sleep(delay)
        else:
          raise
    raise httpx.HTTPError(f'Max retries exceeded for {url}')

  async def get_user_profile(self) -> UserProfile:
    """Fetch the user's profile."""
    response = await self._request_with_retry(
      'GET', '/user/profile', params={'user_id': self.user_id},
    )
    data = response.json()['user']
    return UserProfile(
      id=data['id'],
      name=data['name'],
      books=data.get('books', 0),
      pages_read=data.get('pages_read', ''),
      skoober_since=data.get('skoober_since', ''),
    )

  async def get_bookshelf_page(
    self,
    page: int = 1,
    filter_type: str = 'all',
  ) -> tuple[list[BookshelfItem], int, int]:
    """Fetch a single page of the bookshelf.

    Returns:
      Tuple of (items, total_pages, total_items).
    """
    response = await self._request_with_retry(
      'GET',
      '/bookshelf',
      params={
        'page': page,
        'limit': BOOKSHELF_PAGE_LIMIT,
        'bookshelf_type': 'book',
        'user_id': self.user_id,
        'filter': filter_type,
        'search_type': 'title',
      },
    )
    data = response.json()
    items = [BookshelfItem(**item) for item in data.get('items', [])]
    return items, data.get('total_pages', 1), data.get('total_items', 0)

  async def get_all_bookshelf(
    self,
    filter_type: str = 'all',
    delay: float = 0.5,
  ) -> list[BookshelfItem]:
    """Fetch all pages of the bookshelf."""
    first_page, total_pages, total_items = await self.get_bookshelf_page(
      page=1, filter_type=filter_type,
    )
    all_items = list(first_page)
    logger.info('Fetching bookshelf: %d items across %d pages', total_items, total_pages)

    for page in range(2, total_pages + 1):
      await asyncio.sleep(delay)
      items, _, _ = await self.get_bookshelf_page(page=page, filter_type=filter_type)
      all_items.extend(items)
      logger.info('Fetched page %d/%d (%d items so far)', page, total_pages, len(all_items))

    return all_items

  async def get_book_detail(self, slug: str) -> BookDetail:
    """Fetch detailed book information by slug."""
    response = await self._request_with_retry('GET', f'/book/{slug}')
    data = response.json()
    return BookDetail.from_api_response(data)

  async def get_user_review(self, edition_id: int) -> str | None:
    """Fetch the current user's review for a book.

    Searches through paginated reviews to find one matching self.user_id.
    Returns the review text or None if not found.
    """
    page = 1
    max_pages = 50  # Safety limit
    while page <= max_pages:
      response = await self._request_with_retry(
        'GET',
        f'/book/{edition_id}/reviews',
        params={'filter_type': 'recents', 'page': page, 'limit': 30},
      )
      data = response.json()
      for item in data.get('items', []):
        user = item.get('user', {})
        if user.get('id') == self.user_id:
          return item.get('text', '')
      total_pages = data.get('total_pages', 1)
      if page >= total_pages:
        break
      page += 1
    return None
