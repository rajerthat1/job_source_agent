from src.linkedin_crawler import MockLinkedInCrawler


class TestMockLinkedInCrawler:
    def setup_method(self) -> None:
        self.crawler = MockLinkedInCrawler()

    def test_known_company_by_name_in_url(self) -> None:
        result = self.crawler.extract_company_info("https://linkedin.com/jobs/view/stripe-senior-engineer-123")
        assert result.name == "Stripe"
        assert result.website_url == "https://stripe.com"

    def test_known_company_case_insensitive(self) -> None:
        result = self.crawler.extract_company_info("https://linkedin.com/jobs/view/STRIPE-engineer-123")
        assert result.name == "Stripe"

    def test_all_mock_companies_return_data(self) -> None:
        slugs = ["stripe", "anthropic", "openai", "google", "meta", "apple",
                 "microsoft", "notion", "figma", "vercel", "linear",
                 "datadog", "cloudflare", "github"]
        for slug in slugs:
            url = f"https://linkedin.com/jobs/view/{slug}-engineer-123"
            result = self.crawler.extract_company_info(url)
            assert result.name != "Unknown Company"
            assert result.website_url != "https://example.com"

    def test_unknown_company_returns_fallback(self) -> None:
        result = self.crawler.extract_company_info("https://linkedin.com/jobs/view/nonexistent-startup-123")
        assert result.name == "Unknown Company"
        assert result.website_url == "https://example.com"

    def test_source_is_mock(self) -> None:
        result = self.crawler.extract_company_info("https://linkedin.com/jobs/view/stripe-123")
        assert result.source == "mock"
