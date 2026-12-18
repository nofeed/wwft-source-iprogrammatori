"""iProgrammatori.it: the XML feed the site offers to aggregators, a discovery source for Italian IT jobs.

Only the feed is fetched, never the site's pages. Its text is kept on the user's machine for their own
search and never republished (terms §16); each job is traced to the employer's ATS and verified there.
"""

import html
from datetime import datetime, timedelta
from xml.etree import ElementTree

from wwft.sources import (
    Country,
    Job,
    NormaliseContext,
    RawJob,
    SearchQuery,
    SourceAdapter,
    SourceError,
    SourceInfo,
    checked,
)

FEED = "https://www.iprogrammatori.it/rss/offerte-lavoro-crawler.xml"
# The feed's city for a job with no office.
SMART_WORKING = "smart working"


def _text(value: str | None) -> str:
    """Feed text as plain lines: entities decoded (the feed escapes "&" twice), spaces collapsed."""
    lines = (" ".join(html.unescape(line).split()) for line in (value or "").splitlines())
    return "\n".join(line for line in lines if line)


class IProgrammatori(SourceAdapter):
    info = SourceInfo(
        id="iprogrammatori",
        name="iProgrammatori.it",
        homepage="https://www.iprogrammatori.it",
        terms_url="https://www.iprogrammatori.it/info/terminiecondizioni.aspx",
        legality="public_feed",
        legal_basis=(
            "iProgrammatori.it offers this feed to aggregators on condition that the source is cited next to "
            "each ad. Its terms (§16) forbid republishing the text: wwft keeps it on the user's machine for "
            "their own search and never publishes it."
        ),
        attribution='Show "Fonte: iProgrammatori.it" next to every ad, linked to the listing URL.',
        credit="Fonte: iProgrammatori.it",
        # The feed states no update interval: one fetch every 6 hours.
        rate_limit_per_minute=4 / (24 * 60),
        countries={"it": Country("EUR")},
        feed_interval=timedelta(hours=6),
    )

    async def search(self, query: SearchQuery) -> list[RawJob]:
        response = checked(await self.client.get(FEED))
        try:
            root = ElementTree.fromstring(response.content)
        except ElementTree.ParseError as exc:
            raise SourceError(f"{self.info.id}: the feed is not well-formed XML") from exc
        return [{field.tag: field.text or "" for field in job} for job in root.iter("job")]

    def normalise(self, raw: RawJob, ctx: NormaliseContext) -> Job:
        city = _text(raw.get("city"))
        no_office = city.casefold() == SMART_WORKING
        day = raw.get("date", "").strip()
        return Job(
            source=self.info.id,
            source_id=raw["id"].strip(),
            url=raw["url"].strip(),
            title=_text(raw["title"]),
            company=_text(raw.get("company")) or None,
            location=None if no_office else city or None,
            country=(ctx.country or "").upper() or None,
            remote="remote" if no_office else "unknown",
            remote_evidence=[city] if no_office else None,
            employment_type=_text(raw.get("jobtype")) or None,
            posted_at=datetime.strptime(day, "%d/%m/%Y").date() if day else None,
            description="\n".join(filter(None, (_text(raw.get("content")), _text(raw.get("requirements"))))),
            raw=raw,
        )
