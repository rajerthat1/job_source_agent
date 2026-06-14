import re
from abc import ABC, abstractmethod
from urllib.parse import urlparse

import httpx

from src.config import LinkedInCrawlerConfig
from src.models import CompanyInfo


class LinkedInCrawlerBase(ABC):
    @abstractmethod
    def extract_company_info(self, linkedin_job_url: str) -> CompanyInfo:
        ...


class MockLinkedInCrawler(LinkedInCrawlerBase):
    def extract_company_info(self, linkedin_job_url: str) -> CompanyInfo:
        mock_data: dict[str, dict[str, str]] = {
            "stripe": {
                "name": "Stripe",
                "website": "https://stripe.com",
            },
            "anthropic": {
                "name": "Anthropic",
                "website": "https://anthropic.com",
            },
            "openai": {
                "name": "OpenAI",
                "website": "https://openai.com",
            },
            "google": {
                "name": "Google",
                "website": "https://about.google",
            },
            "meta": {
                "name": "Meta",
                "website": "https://meta.com",
            },
            "apple": {
                "name": "Apple",
                "website": "https://apple.com",
            },
            "microsoft": {
                "name": "Microsoft",
                "website": "https://microsoft.com",
            },
            "notion": {
                "name": "Notion",
                "website": "https://notion.so",
            },
            "figma": {
                "name": "Figma",
                "website": "https://figma.com",
            },
            "vercel": {
                "name": "Vercel",
                "website": "https://vercel.com",
            },
            "linear": {
                "name": "Linear",
                "website": "https://linear.app",
            },
            "datadog": {
                "name": "Datadog",
                "website": "https://datadoghq.com",
            },
            "cloudflare": {
                "name": "Cloudflare",
                "website": "https://cloudflare.com",
            },
            "github": {
                "name": "GitHub",
                "website": "https://github.com",
            },
        }

        for key, info in mock_data.items():
            if key.lower() in linkedin_job_url.lower():
                return CompanyInfo(
                    name=info["name"],
                    website_url=info["website"],
                    linkedin_url=linkedin_job_url,
                    source="mock",
                )

        return CompanyInfo(
            name="Unknown Company",
            website_url="https://example.com",
            linkedin_url=linkedin_job_url,
            source="mock",
        )


class ProxyCurlLinkedInCrawler(LinkedInCrawlerBase):
    def __init__(self, config: LinkedInCrawlerConfig) -> None:
        self.api_key = config.proxycurl_api_key

    def extract_company_info(self, linkedin_job_url: str) -> CompanyInfo:
        company_slug = self._extract_company_slug(linkedin_job_url)
        if not company_slug:
            raise ValueError(f"Could not extract company slug from URL: {linkedin_job_url}")

        api_url = f"https://api.proxycurl.com/v2/linkedin/company/profile?url=https://linkedin.com/company/{company_slug}"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        resp = httpx.get(api_url, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        return CompanyInfo(
            name=data.get("name", company_slug),
            website_url=data.get("website", ""),
            linkedin_url=linkedin_job_url,
            source="proxycurl",
        )

    @staticmethod
    def _extract_company_slug(url: str) -> str | None:
        pattern = r"linkedin\.com/company/([^/?]+)"
        m = re.search(pattern, url)
        return m.group(1) if m else None


class ApifyLinkedInCrawler(LinkedInCrawlerBase):
    def __init__(self, config: LinkedInCrawlerConfig) -> None:
        self.api_key = config.apify_api_key

    def extract_company_info(self, linkedin_job_url: str) -> CompanyInfo:
        actor_run_url = "https://api.apify.com/v2/acts/curious_coder~linkedin-job-scraper/runs"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"startUrls": [{"url": linkedin_job_url}]}

        resp = httpx.post(actor_run_url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        run_data = resp.json()

        company_name = (
            run_data.get("output", {})
            .get("companyName", "Unknown")
        )
        company_website = (
            run_data.get("output", {})
            .get("companyWebsite", "")
        )

        if not company_website and run_data.get("output"):
            company_website = run_data["output"].get("companyUrl", "")

        return CompanyInfo(
            name=company_name,
            website_url=company_website,
            linkedin_url=linkedin_job_url,
            source="apify",
        )


class ScrapinLinkedInCrawler(LinkedInCrawlerBase):
    def __init__(self, config: LinkedInCrawlerConfig) -> None:
        self.api_key = config.scrapin_api_key

    def extract_company_info(self, linkedin_job_url: str) -> CompanyInfo:
        company_slug = self._extract_company_slug(linkedin_job_url)
        if not company_slug:
            raise ValueError(f"Could not extract company slug from URL: {linkedin_job_url}")

        api_url = "https://api.scrapin.io/enrichment/company"
        params = {"linkedinUrl": f"https://linkedin.com/company/{company_slug}", "apiKey": self.api_key}
        resp = httpx.get(api_url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        company_data = data.get("data", {}).get("company", {})

        return CompanyInfo(
            name=company_data.get("name", company_slug),
            website_url=company_data.get("website", ""),
            linkedin_url=linkedin_job_url,
            source="scrapin",
        )

    @staticmethod
    def _extract_company_slug(url: str) -> str | None:
        pattern = r"linkedin\.com/company/([^/?]+)"
        m = re.search(pattern, url)
        return m.group(1) if m else None


def create_linkedin_crawler(config: LinkedInCrawlerConfig) -> LinkedInCrawlerBase:
    providers: dict[str, type[LinkedInCrawlerBase]] = {
        "mock": MockLinkedInCrawler,
        "proxycurl": ProxyCurlLinkedInCrawler,
        "apify": ApifyLinkedInCrawler,
        "scrapin": ScrapinLinkedInCrawler,
    }

    cls = providers.get(config.provider)
    if cls is None:
        raise ValueError(f"Unknown LinkedIn provider: {config.provider}. Use: {list(providers.keys())}")

    if config.provider == "mock":
        return cls()
    return cls(config)
