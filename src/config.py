import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LinkedInCrawlerConfig:
    provider: str = "mock"
    apify_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("APIFY_API_KEY")
    )
    proxycurl_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("PROXYCURL_API_KEY")
    )
    scrapin_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("SCRAPIN_API_KEY")
    )


@dataclass
class WebNavigatorConfig:
    llm_provider: str = "openai"
    openai_api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )
    model: str = "gpt-4o-mini"
    headless: bool = True
    navigation_timeout_ms: int = 30000
    max_retries: int = 3


@dataclass
class AppConfig:
    linkedin: LinkedInCrawlerConfig = field(default_factory=LinkedInCrawlerConfig)
    web_navigator: WebNavigatorConfig = field(default_factory=WebNavigatorConfig)
