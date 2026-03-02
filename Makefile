.PHONY: test test-fast lint typecheck coverage docs docs-serve clean verify-corpus parse

test:
	pytest

test-fast:
	pytest -m "not lean"

lint:
	ruff check .
	ruff format --check .

typecheck:
	mypy v0c/

coverage:
	pytest --cov --cov-report=term-missing

docs:
	sphinx-build docs docs/_build/html

docs-serve: docs
	@echo "Serving at http://localhost:8000"
	python -m http.server 8000 --directory docs/_build/html

verify-corpus:
	python -m v0c.batch tests/corpus/snippets/verify_*.v0 --verify

parse:
	@python -m v0c parse $(FILE)

clean:
	rm -rf docs/_build
