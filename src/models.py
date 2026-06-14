from dataclasses import dataclass, field
from typing import Optional


@dataclass
class JobSourceResult:
    company_name: str
    career_page_url: str
    open_position_url: str

    def to_dict(self) -> dict:
        return {
            "company_name": self.company_name,
            "career_page_url": self.career_page_url,
            "open_position_url": self.open_position_url,
        }


@dataclass
class CompanyInfo:
    name: str
    website_url: str
    linkedin_url: str
    source: str = "linkedin"


@dataclass
class CareerPageInfo:
    career_page_url: str
    open_positions: list[str] = field(default_factory=list)
    source: str = "web_navigator"
