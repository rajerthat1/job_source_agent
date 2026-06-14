from src.web_navigator import WebNavigator


class TestIsPositionLink:
    def test_position_keyword_match(self) -> None:
        assert WebNavigator._is_position_link("/careers/123", "senior software engineer")

    def test_href_pattern_match(self) -> None:
        assert WebNavigator._is_position_link("/jobs/12345", "apply now")

    def test_multiple_href_patterns(self) -> None:
        for href in ["/position/123", "/requisition/R123", "/opening/99",
                      "/job-posting/xyz", "/opportunity/abc", "/apply/now",
                      "/job/42", "/careers/7"]:
            assert WebNavigator._is_position_link(href, "some link"), f"Failed for {href}"

    def test_short_text_rejected(self) -> None:
        assert not WebNavigator._is_position_link("/jobs/123", "ab")
        assert not WebNavigator._is_position_link("", "senior engineer")

    def test_nav_keyword_rejected(self) -> None:
        assert not WebNavigator._is_position_link("/about", "about")
        assert not WebNavigator._is_position_link("/privacy", "privacy policy")

    def test_empty_or_short_href_rejected(self) -> None:
        assert not WebNavigator._is_position_link("", "engineer")
        assert not WebNavigator._is_position_link("x", "engineer")

    def test_no_match_returns_false(self) -> None:
        assert not WebNavigator._is_position_link("/blog/post-1", "read our blog")


class TestAnalyzeHeuristic:
    def test_done_on_title_keyword(self) -> None:
        result = WebNavigator._analyze_heuristic(
            "Open Positions at Stripe",
            "https://stripe.com/careers",
            [{"text": "Engineer", "href": "/jobs/1"},
             {"text": "Designer", "href": "/jobs/2"}],
        )
        assert result["action"] == "done"

    def test_done_on_url_keyword(self) -> None:
        result = WebNavigator._analyze_heuristic(
            "Current Openings at Stripe",
            "https://stripe.com/careers",
            [],
        )
        assert result["action"] == "done"

    def test_click_career_link(self) -> None:
        result = WebNavigator._analyze_heuristic(
            "Stripe — Online Payment Processing",
            "https://stripe.com",
            [{"text": "Careers", "href": "https://stripe.com/careers"},
             {"text": "Products", "href": "/products"}],
        )
        assert result["action"] == "click"
        assert result["target_url"] == "https://stripe.com/careers"

    def test_done_when_multiple_position_links(self) -> None:
        result = WebNavigator._analyze_heuristic(
            "Stripe — Payment Platform",
            "https://stripe.com",
            [{"text": "Senior Engineer", "href": "/jobs/1"},
             {"text": "Product Designer", "href": "/jobs/2"}],
        )
        assert result["action"] == "done"

    def test_fail_when_no_career_signal(self) -> None:
        result = WebNavigator._analyze_heuristic(
            "Stripe — Payment Platform",
            "https://stripe.com",
            [{"text": "Products", "href": "/products"},
             {"text": "Pricing", "href": "/pricing"}],
        )
        assert result["action"] == "fail"


class TestResultModel:
    def test_to_dict(self) -> None:
        from src.models import JobSourceResult
        r = JobSourceResult(
            company_name="Stripe",
            career_page_url="https://stripe.com/careers",
            open_position_url="https://stripe.com/careers/jobs/123",
        )
        d = r.to_dict()
        assert d == {
            "company_name": "Stripe",
            "career_page_url": "https://stripe.com/careers",
            "open_position_url": "https://stripe.com/careers/jobs/123",
        }
