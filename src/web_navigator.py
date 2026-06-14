import json
import logging
import re
from urllib.parse import urljoin, urlparse

from openai import OpenAI
from playwright.sync_api import Page, Playwright, sync_playwright

from src.config import WebNavigatorConfig
from src.models import CareerPageInfo

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a web navigation assistant. Your task is to analyze a webpage and determine the next action to take.

Given the page title, URL, and visible links, decide the single best action to reach the careers/jobs page of a company website.

Return a JSON object with:
{
  "action": "click" | "done" | "fail",
  "target_url": "the full URL to navigate to (for click action)",
  "reason": "brief explanation"
}

- "click": navigate to the target_url because it likely leads to the career/jobs page
- "done": this IS the career page with job listings
- "fail": cannot find a career/jobs page from here

Prefer clicking links that contain: careers, jobs, join us, work with us, team, about (when it leads to careers)."""


class WebNavigator:
    def __init__(self, config: WebNavigatorConfig) -> None:
        self.config = config
        if not config.openai_api_key:
            logger.warning("OPENAI_API_KEY not set — falling back to heuristic navigation (less reliable)")
        self.client = OpenAI(api_key=config.openai_api_key) if config.openai_api_key else None

    def find_career_page(self, company_website: str) -> CareerPageInfo:
        logger.info("Navigating to company website: %s", company_website)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=self.config.headless)
            page = browser.new_page()
            try:
                career_url = self._navigate_to_careers(page, company_website)
                if not career_url:
                    return CareerPageInfo(career_page_url="", open_positions=[])
                positions = self._extract_open_positions(page, career_url)
                return CareerPageInfo(
                    career_page_url=career_url,
                    open_positions=positions,
                )
            finally:
                browser.close()

    def _navigate_to_careers(self, page: Page, start_url: str) -> str | None:
        visited: set[str] = set()
        current_url = start_url
        max_steps = self.config.max_retries + 2

        for step in range(max_steps):
            if current_url in visited:
                logger.warning("Already visited %s, stopping", current_url)
                return None
            visited.add(current_url)

            try:
                page.goto(current_url, timeout=self.config.navigation_timeout_ms)
                page.wait_for_load_state("networkidle")
            except Exception as e:
                logger.error("Failed to load %s: %s", current_url, e)
                return None

            result = self._analyze_page(page)
            logger.debug("Step %d: %s -> %s", step, current_url, result)

            if result["action"] == "done":
                logger.info("Found career page: %s", current_url)
                return current_url
            if result["action"] == "fail":
                logger.warning("Navigation failed at %s: %s", current_url, result.get("reason", ""))
                return None

            current_url = result.get("target_url", "")
            if not current_url:
                return None

            # resolve relative URLs
            parsed = urlparse(current_url)
            if not parsed.netloc:
                current_url = urljoin(page.url, current_url)

        logger.warning("Max steps reached without finding career page")
        return None

    NAV_SKIP_KEYWORDS = {
        "home", "about", "products", "pricing", "blog", "contact",
        "sign in", "sign up", "login", "register", "log in",
        "facebook", "twitter", "linkedin", "instagram", "youtube",
        "privacy", "terms", "cookies", "legal", "sitemap",
    }

    POSITION_HREF_PATTERNS = [
        r"/jobs?/\d+", r"/careers?/\d+", r"/position/", r"/requisition/",
        r"/opening/", r"/job-posting/", r"/opportunity/",
        r"/apply/", r"/job/\d", r"/careers/\d",
    ]

    POSITION_KEYWORDS = [
        "engineer", "developer", "scientist", "manager", "analyst",
        "intern", "associate", "specialist", "coordinator", "architect",
        "designer", "marketing", "product", "data", "finance",
        "sales", "hr", "operations", "support", "consultant",
        "director", "lead", "software", "backend", "frontend",
        "full stack", "fullstack", "devops", "ml", "ai",
        "machine learning", "data science", "data engineer",
        "site reliability", "sre", "security", "cloud",
    ]

    def _extract_open_positions(self, page: Page, career_url: str) -> list[str]:
        positions = []
        seen = set()
        links = page.locator("a[href]").all()
        for link in links:
            href = link.get_attribute("href") or ""
            text = link.inner_text().strip().lower()
            if self._is_position_link(href, text):
                full_url = href if urlparse(href).netloc else urljoin(page.url, href)
                if full_url not in seen:
                    seen.add(full_url)
                    positions.append(full_url)

        logger.info("Found %d open positions on %s", len(positions), career_url)
        return positions

    @classmethod
    def _is_position_link(cls, href: str, text: str) -> bool:
        if len(text) < 4 or len(href) < 4:
            return False

        if any(skip in text for skip in cls.NAV_SKIP_KEYWORDS):
            return False

        if any(re.search(p, href, re.IGNORECASE) for p in cls.POSITION_HREF_PATTERNS):
            return True

        return any(kw in text for kw in cls.POSITION_KEYWORDS)

    def _analyze_page(self, page: Page) -> dict:
        title = page.title()
        url = page.url
        links = page.locator("a").all()
        visible_links = []
        for link in links[:50]:
            href = link.get_attribute("href")
            text = link.inner_text().strip()
            if href and text:
                visible_links.append({"text": text[:80], "href": href})

        if self.client and self.config.llm_provider == "openai":
            return self._analyze_with_llm(title, url, visible_links)
        return self._analyze_heuristic(title, url, visible_links)

    def _analyze_with_llm(self, title: str, url: str, links: list[dict]) -> dict:
        try:
            resp = self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": json.dumps({
                            "page_title": title,
                            "page_url": url,
                            "visible_links": links,
                        }),
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            return json.loads(resp.choices[0].message.content or "{}")
        except Exception as e:
            logger.warning("LLM analysis failed, falling back to heuristic: %s", e)
            return self._analyze_heuristic(title, url, links)

    @classmethod
    def _analyze_heuristic(cls, title: str, url: str, links: list[dict]) -> dict:
        career_keywords = ["career", "jobs", "join us", "work with us", "job opening"]
        done_keywords = ["open position", "job listing", "current opening", "search job"]

        title_lower = title.lower()

        for kw in done_keywords:
            if kw in title_lower or kw in url.lower():
                return {"action": "done", "target_url": "", "reason": f"Matched done keyword: {kw}"}

        position_link_count = 0
        for link in links:
            lt = link["text"].lower()
            href = link["href"]
            if any(kw in lt for kw in career_keywords):
                return {"action": "click", "target_url": link["href"], "reason": f"Career link found: {link['text']}"}
            if cls._is_position_link(href, lt):
                position_link_count += 1

        if position_link_count >= 2:
            return {"action": "done", "target_url": "", "reason": f"Page contains {position_link_count} position links"}

        return {"action": "fail", "target_url": "", "reason": "No career link found"}
