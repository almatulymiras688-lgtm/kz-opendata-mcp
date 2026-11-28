"""Async HTTP client for the Kazakhstan open data portal (data.egov.kz).

The portal exposes three things this client relies on, none of which need an API key:

* ``/datasets/search?text=...&page=N``  - HTML search page over the dataset catalogue
* ``/datasets/view?index=...``          - HTML dataset page (used to read the list of versions)
* ``/meta/{index}/{version}``           - JSON metadata: names, description, owner, field labels
* ``/api/detailed/{index}/{version}?source={json}`` - Elasticsearch-style query over the rows

``/api/v4/...`` needs a personal API key from the developer cabinet, so it is used only
when ``api_key`` is given and is not needed for anything in this package.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal

import httpx

from . import __version__

BASE_URL = "https://data.egov.kz"
Lang = Literal["ru", "kk", "en"]

# The portal picks the language of its HTML pages from the "egovLang" cookie.
_LANG_COOKIE = {"ru": "ru", "kk": "kk", "en": "en"}

_ITEM_RE = re.compile(
    r'<div class="search-result-item">(.*?)(?=<div class="search-result-item">|<ul class="pagination"|$)',
    re.S,
)
_TITLE_RE = re.compile(r'<h4>\s*<a href="/datasets/view\?index=([^"&]+)"[^>]*>(.*?)</a>', re.S)
_DESC_RE = re.compile(r"</h4>\s*<p>(.*?)</p>", re.S)
_TAG_RE = re.compile(r'<i class="fa fa-tags"></i>(.*?)</a>', re.S)
_DATE_RE = re.compile(r'<a class="search-link">\s*([^<]*?)\s*</a>', re.S)
_PAGE_RE = re.compile(r"[?&]page=(\d+)")
_VERSION_RE = re.compile(r'<a class="version"[^>]*\btype="([^"]+)"')
_TAGS_STRIP = re.compile(r"<[^>]+>")


class EgovError(Exception):
    """Raised when the portal returns an error or an unexpected response."""


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAGS_STRIP.sub("", text))).strip()


@dataclass
class DatasetHit:
    index: str
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    date: str = ""

    @property
    def url(self) -> str:
        return f"{BASE_URL}/datasets/view?index={self.index}"


def parse_search_page(page_html: str) -> tuple[list[DatasetHit], int]:
    """Parse the search results page. Returns (hits, last_page_number)."""
    hits: list[DatasetHit] = []
    for block in _ITEM_RE.findall(page_html):
        m = _TITLE_RE.search(block)
        if not m:
            continue
        desc = _DESC_RE.search(block)
        date = _DATE_RE.search(block)
        hits.append(
            DatasetHit(
                index=html.unescape(m.group(1)),
                title=_clean(m.group(2)),
                description=_clean(desc.group(1)) if desc else "",
                tags=[t for t in (_clean(x) for x in _TAG_RE.findall(block)) if t],
                date=_clean(date.group(1)) if date else "",
            )
        )
    pages = [int(p) for p in _PAGE_RE.findall(page_html)]
    return hits, max(pages) if pages else (1 if hits else 0)


def _version_key(v: str) -> tuple[int, int, str]:
    m = re.fullmatch(r"v(\d+)", v)
    return (1, int(m.group(1)), v) if m else (0, 0, v)


def parse_versions(page_html: str) -> list[str]:
    """Versions listed on a dataset page, oldest first (v1, v2, ..., v10)."""
    seen: dict[str, None] = {}
    for v in _VERSION_RE.findall(page_html):
        seen.setdefault(v.strip(), None)
    return sorted(seen, key=_version_key)


def _check_name(value: str, what: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.\-]+", value or ""):
        raise EgovError(f"Invalid {what}: {value!r}")
    return value


class EgovClient:
    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout: float = 30.0,
        api_key: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": f"kz-opendata-mcp/{__version__}"},
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> EgovClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def _get(
        self, path: str, params: dict[str, Any] | None = None, lang: Lang = "ru"
    ) -> httpx.Response:
        try:
            # Send the language cookie explicitly and drop whatever the server sets, so a
            # stale session cookie can never override the requested language.
            self._http.cookies.clear()
            resp = await self._http.get(
                path, params=params, headers={"Cookie": f"egovLang={_LANG_COOKIE.get(lang, 'ru')}"}
            )
            self._http.cookies.clear()
        except httpx.HTTPError as e:
            raise EgovError(f"Network error while calling data.egov.kz: {e}") from e
        return resp

    async def search(self, text: str, page: int = 1, lang: Lang = "ru") -> tuple[list[DatasetHit], int]:
        resp = await self._get("/datasets/search", {"text": text, "page": page}, lang)
        if resp.status_code != 200:
            raise EgovError(f"Search failed: HTTP {resp.status_code}")
        return parse_search_page(resp.text)

    async def versions(self, index: str) -> list[str]:
        _check_name(index, "dataset index")
        resp = await self._get("/datasets/view", {"index": index})
        if resp.status_code != 200:
            raise EgovError(f"Dataset page for {index!r} returned HTTP {resp.status_code}")
        return parse_versions(resp.text)

    async def latest_version(self, index: str) -> str:
        versions = await self.versions(index)
        return versions[-1] if versions else "v1"

    async def meta(self, index: str, version: str) -> dict[str, Any]:
        _check_name(index, "dataset index")
        _check_name(version, "version")
        resp = await self._get(f"/meta/{index}/{version}")
        if resp.status_code == 404:
            raise EgovError(f"Dataset {index!r} version {version!r} not found")
        if resp.status_code != 200:
            raise EgovError(f"Metadata request failed: HTTP {resp.status_code}")
        data = resp.json()
        if not isinstance(data, dict):
            raise EgovError(f"Dataset {index!r} version {version!r} not found")
        return data

    async def query(self, index: str, version: str, source: dict[str, Any]) -> dict[str, Any]:
        """Run an Elasticsearch (1.x syntax) query. Returns {"totalCount", "data", ["aggregations"]}."""
        _check_name(index, "dataset index")
        _check_name(version, "version")
        params = {"source": json.dumps(source, ensure_ascii=False)}
        resp = await self._get(f"/api/detailed/{index}/{version}", params)
        try:
            body = resp.json()
        except ValueError as e:
            raise EgovError(f"Non-JSON response from data.egov.kz (HTTP {resp.status_code})") from e
        if resp.status_code != 200 or (isinstance(body, dict) and "error" in body):
            err = str(body.get("error", "")) if isinstance(body, dict) else ""
            if "IndexMissing" in err or resp.status_code == 404:
                raise EgovError(f"Dataset {index!r} not found")
            raise EgovError(f"Query rejected by data.egov.kz (HTTP {resp.status_code}): {err[:300]}")
        return body
