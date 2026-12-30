.PHONY: api-format api-lint api-type api-test flutter-format flutter-lint flutter-test flutter-build-web format lint typecheck test

api-format:
	cd services/api && python -m black .

api-lint:
	cd services/api && python -m ruff check .

api-type:
	cd services/api && python -m mypy app

api-test:
	cd services/api && python -m pytest

flutter-format:
	cd apps/mobile_flutter && dart format .

flutter-lint:
	cd apps/mobile_flutter && flutter analyze

flutter-test:
	cd apps/mobile_flutter && flutter test

flutter-build-web:
	cd apps/mobile_flutter && flutter build web

format: api-format flutter-format
lint: api-lint flutter-lint
typecheck: api-type
test: api-test flutter-test
