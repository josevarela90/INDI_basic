.PHONY: analyze validate test check

analyze:
	python3 scripts/export_data.py

validate:
	python3 scripts/validate_repository.py

test:
	pytest -q

check: validate test
	python3 -m compileall -q software scripts tests
