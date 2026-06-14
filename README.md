# Jobnova — Job Source Agent

AI agent that extracts job source information from LinkedIn listings. Given a LinkedIn job URL, it returns the company name, careers page URL, and one open position URL.

## Quick start

```bash
make setup          # install + download browser
make test           # run all tests
make demo           # run with mock data (no API keys)
```

Or step by step:

```bash
pip install -e .
playwright install chromium
python demo.py
```

**Sample output:**
```json
{
  "company_name": "Stripe",
  "career_page_url": "https://stripe.com/careers",
  "open_position_url": "https://stripe.com/careers/jobs/123"
}
```

## Usage

```bash
job-source-agent "https://linkedin.com/jobs/view/..." \
  --linkedin-provider scrapin \
  --model gpt-4o \
  --no-headless

# Or without installing:
python -m src "https://linkedin.com/jobs/view/stripe-123"
```

## Providers

| Provider | API key env var | Requires payment |
|----------|----------------|------------------|
| `mock` (default) | — | No |
| `proxycurl` | `PROXYCURL_API_KEY` | Yes |
| `apify` | `APIFY_API_KEY` | Yes |
| `scrapin` | `SCRAPIN_API_KEY` | Yes |

When `OPENAI_API_KEY` is set, the web navigator uses an LLM (`gpt-4o-mini` by default) to decide which links to follow. Without it, a heuristic fallback is used (less reliable).

## Project structure

```
├── Makefile              — setup / test / demo / clean
├── pyproject.toml        — package config + entry point
├── .env.example          — API key template
├── demo.py               — zero-arg demo with 5 mock companies
├── README.md
├── agents.md             — AI agent instructions
├── src/
│   ├── __main__.py       — python -m src support
│   ├── main.py           — CLI + JobSourceAgent orchestrator
│   ├── config.py         — dataclass configs
│   ├── models.py         — result data models
│   ├── linkedin_crawler.py  — ABC + 4 providers (mock, proxycurl, apify, scrapin)
│   └── web_navigator.py  — Playwright browser + LLM/heuristic navigation
└── tests/
    ├── test_mock_crawler.py  — 5 tests
    └── test_web_navigator.py — 13 tests
```
