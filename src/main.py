import argparse
import logging
import sys

from src.config import AppConfig
from src.linkedin_crawler import create_linkedin_crawler
from src.models import JobSourceResult
from src.web_navigator import WebNavigator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class JobSourceAgent:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or AppConfig()
        self.linkedin_crawler = create_linkedin_crawler(self.config.linkedin)
        self.web_navigator = WebNavigator(self.config.web_navigator)

    def run(self, linkedin_job_url: str) -> JobSourceResult:
        logger.info("Starting job source extraction for: %s", linkedin_job_url)

        company_info = self.linkedin_crawler.extract_company_info(linkedin_job_url)
        logger.info("Extracted company: %s (website: %s)", company_info.name, company_info.website_url)

        if not company_info.website_url:
            raise ValueError(f"No website URL found for company: {company_info.name}")

        career_info = self.web_navigator.find_career_page(company_info.website_url)
        logger.info("Career page: %s", career_info.career_page_url)

        if not career_info.open_positions:
            logger.warning("No open positions found on career page")

        open_position_url = career_info.open_positions[0] if career_info.open_positions else ""

        result = JobSourceResult(
            company_name=company_info.name,
            career_page_url=career_info.career_page_url,
            open_position_url=open_position_url,
        )
        logger.info("Result: %s", result.to_dict())
        return result


def cli() -> None:
    parser = argparse.ArgumentParser(description="AI Job Source Agent")
    parser.add_argument("linkedin_url", help="LinkedIn job listing URL")
    parser.add_argument("--linkedin-provider", default="mock", choices=["mock", "proxycurl", "apify", "scrapin"])
    parser.add_argument("--llm-provider", default="openai", choices=["openai"])
    parser.add_argument("--model", default="gpt-4o-mini", help="LLM model for web navigation")
    parser.add_argument("--headless", action="store_true", default=True)
    parser.add_argument("--no-headless", action="store_false", dest="headless", help="Show browser UI")
    args = parser.parse_args()

    config = AppConfig()
    config.linkedin.provider = args.linkedin_provider
    config.web_navigator.headless = args.headless
    config.web_navigator.model = args.model

    try:
        agent = JobSourceAgent(config)
        result = agent.run(args.linkedin_url)
    except ValueError as e:
        logger.error(e)
        sys.exit(1)
    except Exception as e:
        logger.error("Unexpected error: %s", e)
        sys.exit(1)

    import json
    print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    cli()
