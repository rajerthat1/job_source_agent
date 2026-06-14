# Job Source Agent — AI Coding Instructions

## Project
Jobnova job-source-agent: given a LinkedIn job URL, extract company name, careers page, and one open position URL.

## Quick commands

```bash
make setup                                       # setup (install + browsers)
make test                                        # run tests
make demo                                        # run demo (mock, no API keys)
python -m src "https://linkedin.com/jobs/..."    # CLI without installing
python demo.py                                   # zero-arg demo script
```

## Directory layout

```
├── Makefile              # setup / test / demo / clean targets
├── pyproject.toml        # package config, entry point, deps
├── README.md             # user-facing docs
├── demo.py               # zero-arg demo with 5 mock companies
├── .env.example          # API key template
├── requirements.txt      # legacy dep pinning (duplicates pyproject.toml)
├── agents.md             # this file — for AI agent instructions
├── src/
│   ├── __main__.py       # enables `python -m src`
│   ├── config.py         # dataclass configs (AppConfig, LinkedInCrawlerConfig, WebNavigatorConfig)
│   ├── models.py         # result dataclasses (JobSourceResult, CompanyInfo, CareerPageInfo)
│   ├── linkedin_crawler.py  # ABC + 4 implementations (mock, proxycurl, apify, scrapin)
│   ├── web_navigator.py  # Playwright browser navigator with LLM + heuristic
│   └── main.py           # CLI entry point, JobSourceAgent orchestrator
└── tests/
    ├── test_mock_crawler.py
    └── test_web_navigator.py
```

## Conventions

- **Python 3.11+** — requires `str | None` syntax, `list[str]`, `type[T]`.
- **Type hints everywhere** — no `Any` unless unavoidable. Import from `typing` when needed.
- **ABC + factory pattern** for LinkedIn crawlers. New provider = subclass + register in `create_linkedin_crawler()` factory.
- **Config dataclasses** in `config.py` with env-var defaults via `os.getenv`. Never hardcode keys.
- **Imports**: stdlib → third-party → local. Absolute imports within `src.*` package.
- **Logging**: use module-level `logger`, level `INFO` by default, debug logging for step-by-step.
- **Static methods** become `@classmethod` if they reference class-level constants (like `_is_position_link`, `_analyze_heuristic`).
- **Playwright**: always `try/finally: browser.close()` inside `with sync_playwright()`. Single browser + page per session.
- **API calls**: `httpx` with `timeout=30` and `raise_for_status()`. Catch broadly in LLM path to fall back to heuristic.

## Architecture notes

1. `JobSourceAgent.run()` chains three steps:
   - `linkedin_crawler.extract_company_info(url)` → `CompanyInfo`
   - `web_navigator.find_career_page(website)` → `CareerPageInfo`
   - extract first `open_positions[0]` → output `JobSourceResult`
2. The navigator **always** uses heuristic fallback when LLM is unavailable or fails.
3. `_is_position_link()` checks text keywords AND URL regex patterns, filters nav/social links, rejects short strings.
4. `_analyze_heuristic()` also recognizes a page as "done" when >=2 position links are found, not just title/URL keywords.

## Gotchas

- `pip install -e .` requires `setuptools>=68.0` (build backend is `setuptools.build_meta`).
- Playwright browsers are NOT bundled — must run `playwright install` separately.
- The `scrapin` provider was recently added; its API response shape (`data.company.website`) may differ from production.
- Mock crawler matches company slug case-insensitively anywhere in the URL.
- `OPENAI_API_KEY` missing → silently degrades to heuristic (logs a warning).

## Dependency roles

| Package | Purpose |
|---------|---------|
| `playwright` | Headless Chromium for career page navigation |
| `openai` | LLM-based page analysis (gpt-4o-mini) |
| `httpx` | HTTP client for LinkedIn API providers |
