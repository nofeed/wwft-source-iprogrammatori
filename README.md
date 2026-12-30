# wwft-source-iprogrammatori

A [wwft](https://github.com/nofeed/wwft) source plugin that finds Italian IT jobs in the feed
[iProgrammatori.it](https://www.iprogrammatori.it) offers to aggregators. It serves the `it` market.

## How it uses iProgrammatori.it

- **Feed only.** It reads one URL, `https://www.iprogrammatori.it/rss/offerte-lavoro-crawler.xml`, at most
  once every 6 hours (the feed states no update interval). It never opens the site's pages, its search or
  its login.
- **Attribution.** Every ad it finds is shown with "Fonte: iProgrammatori.it" and links to the ad on
  iProgrammatori.it.
- **Discovery only.** iProgrammatori.it is where a job was found, not proof that it is open. wwft looks
  for each job on the employer's own ATS and verifies it there, like any other aggregator listing.
- **Never republished.** The [terms](https://www.iprogrammatori.it/info/terminiecondizioni.aspx) (§16)
  forbid copying the ads elsewhere. The feed text stays on your machine, for your own search. It is not in
  this repo: the test feed is made up by hand.
- IT jobs only, and the ads are in Italian.

## Install

From wwft 0.1.1:

```sh
wwft source add https://github.com/nofeed/wwft-source-iprogrammatori
```

With wwft 0.1.0, install the plugin next to wwft by hand:

```sh
uv tool install "wwft @ git+https://github.com/nofeed/wwft@v0.1.0" --with git+https://github.com/nofeed/wwft-source-iprogrammatori
```

Like any third-party source, it stays off until you switch it on:

```sh
wwft set sources.enabled iprogrammatori
```

## Development

wwft is not on PyPI yet, so the plugin installs against wwft main:

```sh
uv venv && uv pip install "wwft @ git+https://github.com/nofeed/wwft@main" -e . --group dev
uv run --no-sync ruff check src tests
uv run --no-sync ruff format --check src tests
uv run --no-sync mypy src
uv run --no-sync pytest
```

The tests run offline against core's adapter conformance checks.

## License

MIT, see [LICENSE](LICENSE).
