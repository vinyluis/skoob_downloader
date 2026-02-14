"""Tests for the Skoob API client."""
import base64
import json

import httpx
import pytest
import respx

from skoob_downloader.client import (
  BASE_URL,
  SkoobClient,
  decode_user_id_from_jwt,
)
from skoob_downloader.models import ReadingStatus
from tests.conftest import (
  SAMPLE_BOOK_DETAIL_API_RESPONSE,
  SAMPLE_BOOKSHELF_API_RESPONSE,
  SAMPLE_USER_PROFILE_API_RESPONSE,
)


def _make_jwt(payload: dict) -> str:
  """Create a fake JWT token with the given payload."""
  header = base64.urlsafe_b64encode(json.dumps({'alg': 'HS256'}).encode()).rstrip(b'=').decode()
  body = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b'=').decode()
  signature = base64.urlsafe_b64encode(b'fake-sig').rstrip(b'=').decode()
  return f'{header}.{body}.{signature}'


FAKE_TOKEN = _make_jwt({'id': 'user123', 'iat': 1234567890, 'exp': 1234567890})


class TestDecodeUserIdFromJWT:
  def test_valid_token(self):
    token = _make_jwt({'id': 'abc123'})
    assert decode_user_id_from_jwt(token) == 'abc123'

  def test_invalid_format(self):
    with pytest.raises(ValueError, match='Invalid JWT'):
      decode_user_id_from_jwt('not-a-jwt')

  def test_missing_id(self):
    token = _make_jwt({'sub': 'no-id'})
    with pytest.raises(ValueError, match='does not contain user id'):
      decode_user_id_from_jwt(token)


class TestSkoobClientUserProfile:
  @respx.mock
  @pytest.mark.asyncio
  async def test_get_user_profile(self):
    respx.get(f'{BASE_URL}/user/profile').mock(
      return_value=httpx.Response(200, json=SAMPLE_USER_PROFILE_API_RESPONSE),
    )
    async with SkoobClient(FAKE_TOKEN, user_id='user123') as client:
      profile = await client.get_user_profile()

    assert profile.name == 'Test User'
    assert profile.id == 'user123'
    assert profile.books == 283


class TestSkoobClientBookshelf:
  @respx.mock
  @pytest.mark.asyncio
  async def test_get_bookshelf_page(self):
    respx.get(f'{BASE_URL}/bookshelf').mock(
      return_value=httpx.Response(200, json=SAMPLE_BOOKSHELF_API_RESPONSE),
    )
    async with SkoobClient(FAKE_TOKEN, user_id='user123') as client:
      items, total_pages, total_items = await client.get_bookshelf_page()

    assert len(items) == 2
    assert total_pages == 2
    assert total_items == 3
    assert items[0].title == 'Foundryside'
    assert items[0].status == ReadingStatus.READ

  @respx.mock
  @pytest.mark.asyncio
  async def test_get_all_bookshelf_paginates(self):
    page1 = {
      **SAMPLE_BOOKSHELF_API_RESPONSE,
      'total_pages': 2,
      'total_items': 3,
    }
    page2 = {
      **SAMPLE_BOOKSHELF_API_RESPONSE,
      'total_pages': 2,
      'total_items': 3,
      'items': [SAMPLE_BOOKSHELF_API_RESPONSE['items'][1]],
    }

    call_count = 0

    def side_effect(request):
      nonlocal call_count
      call_count += 1
      page = int(request.url.params.get('page', '1'))
      if page == 1:
        return httpx.Response(200, json=page1)
      return httpx.Response(200, json=page2)

    respx.get(f'{BASE_URL}/bookshelf').mock(side_effect=side_effect)

    async with SkoobClient(FAKE_TOKEN, user_id='user123') as client:
      items = await client.get_all_bookshelf(delay=0)

    assert len(items) == 3
    assert call_count == 2


class TestSkoobClientBookDetail:
  @respx.mock
  @pytest.mark.asyncio
  async def test_get_book_detail(self):
    slug = 'foundryside-11936531ed11931939.html'
    respx.get(f'{BASE_URL}/book/{slug}').mock(
      return_value=httpx.Response(200, json=SAMPLE_BOOK_DETAIL_API_RESPONSE),
    )
    async with SkoobClient(FAKE_TOKEN, user_id='user123') as client:
      detail = await client.get_book_detail(slug)

    assert detail.isbn == '9786586015232'
    assert len(detail.genres) == 2
    assert detail.language == 'Português Brasileiro'


class TestSkoobClientRetry:
  @respx.mock
  @pytest.mark.asyncio
  async def test_retries_on_server_error(self):
    call_count = 0

    def side_effect(request):
      nonlocal call_count
      call_count += 1
      if call_count < 3:
        return httpx.Response(500)
      return httpx.Response(200, json=SAMPLE_USER_PROFILE_API_RESPONSE)

    respx.get(f'{BASE_URL}/user/profile').mock(side_effect=side_effect)

    async with SkoobClient(FAKE_TOKEN, user_id='user123') as client:
      # Override retry delay for test speed
      import skoob_downloader.client as client_module
      original_delay = client_module.RETRY_BASE_DELAY
      client_module.RETRY_BASE_DELAY = 0.01
      try:
        profile = await client.get_user_profile()
      finally:
        client_module.RETRY_BASE_DELAY = original_delay

    assert profile.name == 'Test User'
    assert call_count == 3
