"""
Demo script — run with: python demo.py

Shows the pipeline end-to-end using mock data (no API keys needed).
Playwright browsers must be installed: playwright install chromium
"""

from src.config import AppConfig
from src.main import JobSourceAgent

DEMO_URLS = [
    "https://linkedin.com/jobs/view/stripe-senior-engineer-123",
    "https://linkedin.com/jobs/view/anthropic-research-scientist-456",
    "https://linkedin.com/jobs/view/openai-ai-researcher-789",
    "https://linkedin.com/jobs/view/vercel-frontend-dev-111",
    "https://linkedin.com/jobs/view/linear-product-designer-222",
]


def main() -> None:
    print("=" * 60)
    print("Jobnova — Job Source Agent Demo")
    print("=" * 60)

    config = AppConfig()
    agent = JobSourceAgent(config)

    for url in DEMO_URLS:
        print(f"\n{'─' * 60}")
        print(f"Input:  {url}")

        try:
            result = agent.run(url)
            print(f"Output: {result.to_dict()}")
        except Exception as e:
            print(f"Error:  {e}")

    print(f"\n{'=' * 60}")
    print("Demo complete — submitted to Jobnova!")
    print("=" * 60)


if __name__ == "__main__":
    main()
