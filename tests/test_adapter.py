from datetime import date, timedelta

import httpx
import pytest
import respx
from wwft.sources import RateLimited, SearchQuery, SourceError, load_sources, normalise_context
from wwft.sources.conformance import check_adapter

from wwft_source_iprogrammatori import FEED, IProgrammatori

ITALY = SearchQuery(country="it")


def _mock(body: bytes, status: int = 200) -> respx.Route:
    return respx.get(FEED).mock(return_value=httpx.Response(status, content=body))


@respx.mock
async def test_conforms_and_maps_the_feed(client, feed):
    route = _mock(feed)
    first, second = await check_adapter(IProgrammatori({}, client), ITALY)
    assert route.call_count == 1
    assert (first.source_id, first.title, first.company, first.location, first.country) == (
        "900001", "Sviluppatore Python & Django", "Esempio Srl", "Milano", "IT",
    )  # fmt: skip
    assert str(first.url) == (
        "https://www.iprogrammatori.it/lavoro/dettaglio-annuncio_sviluppatore-python-django_900001.aspx"
    )
    assert (first.remote, first.posted_at, first.employment_type) == (
        "unknown",
        date(2026, 12, 3),
        "Full time",
    )
    assert first.description == (
        "Azienda di esempio cerca uno sviluppatore Python.\n"
        "Il ruolo: sviluppo di servizi web & API.\n"
        "Sede di lavoro a Milano.\n"
        "Python, Django, PostgreSQL"
    )
    assert (second.location, second.remote, second.remote_evidence) == (None, "remote", ["Smart Working"])
    assert second.description == "Ricerchiamo un sistemista per un progetto di prova."


def test_info_declares_a_public_feed_for_italy():
    info = IProgrammatori.info
    assert (info.legality, info.ats, info.scopes) == ("public_feed", None, ["it"])
    assert info.feed_interval == timedelta(hours=6) and "query" not in info.declared_filters
    assert "Fonte: iProgrammatori.it" in info.attribution
    assert info.terms_url == "https://www.iprogrammatori.it/info/terminiecondizioni.aspx"


def test_registers_as_a_third_party_source():
    found, rejected = load_sources()
    assert found["iprogrammatori"].adapter is IProgrammatori
    assert found["iprogrammatori"].origin == "third-party"
    assert not rejected


def test_a_record_without_date_or_company_leaves_them_empty():
    raw = {"id": "900003", "title": "Tester", "url": "https://www.iprogrammatori.it/lavoro/x_900003.aspx"}
    job = IProgrammatori({}, None).normalise(raw, normalise_context(IProgrammatori.info, ITALY))
    assert (job.posted_at, job.company, job.location, job.description) == (None, None, None, "")


@respx.mock
async def test_a_429_is_rate_limited(client):
    _mock(b"", 429)
    with pytest.raises(RateLimited):
        await IProgrammatori({}, client).search(ITALY)


@pytest.mark.parametrize(
    "body",
    [
        b"<iprogrammatori><job>",
        # Entity expansion (billion laughs): expat refuses it past its amplification limit.
        b'<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "'
        + b"x" * 1000
        + b'">'
        + b"".join(
            b'<!ENTITY %c "%s">' % (ord("b") + i, b"".join(b"&%c;" % (ord("a") + i) for _ in range(10)))
            for i in range(8)
        )
        + b"]><iprogrammatori><job><id>&i;</id></job></iprogrammatori>",
        # An external entity is never fetched or read.
        b'<?xml version="1.0"?><!DOCTYPE l [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b"<iprogrammatori><job><id>&x;</id></job></iprogrammatori>",
    ],
    ids=["truncated", "entity-expansion", "external-entity"],
)
@respx.mock
async def test_hostile_or_broken_xml_is_a_source_error(client, body):
    _mock(body)
    with pytest.raises(SourceError, match="not well-formed"):
        await IProgrammatori({}, client).search(ITALY)
