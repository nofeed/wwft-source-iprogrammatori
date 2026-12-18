from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


class Client:
    """The wwft client contract over plain httpx, with no budget."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def get(self, url: str, params: Mapping[str, Any] | None = None) -> httpx.Response:
        return await self._http.get(url, params=params)

    async def post(self, url: str, json: Mapping[str, Any]) -> httpx.Response:
        return await self._http.post(url, json=json)

    def budget_left(self) -> int:
        return 1


@pytest.fixture
async def client() -> AsyncIterator[Client]:
    async with httpx.AsyncClient() as http:
        yield Client(http)


@pytest.fixture
def feed() -> bytes:
    return (FIXTURES / "feed.xml").read_bytes()
