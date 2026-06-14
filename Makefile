.PHONY: setup test demo clean

setup:
	pip install -e .
	playwright install chromium

test:
	pytest tests/ -v

demo:
	python -m src "https://linkedin.com/jobs/view/stripe-senior-engineer-123"

clean:
	rm -rf *.egg-info __pycache__ .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
