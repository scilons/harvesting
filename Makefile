install:
	@echo "--- 🚀 Installing project dependencies ---"
	pip install requirements.txt

install-for-tests:
	@echo "--- 🚀 Installing project dependencies for test ---"
	pip install requirements.dev.txt

lint:
	@echo "--- 🧹 Running linters ---"
	# stop the build if there are Python syntax errors or undefined names
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	# exit-zero treats all errors as warnings. The GitHub editor is 127 chars wide
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

test:
	@echo "--- 🧪 Running tests ---"
	pytest ./scilons_lm_datasets/tests/

pr:
	@echo "--- 🚀 Running requirements for a PR ---"
	make lint
	make test
