PYTHON ?= python3

.PHONY: test demo push
test:
	$(PYTHON) -B -m unittest discover -s tests -v

demo:
	$(PYTHON) -B examples/delivery.py

push: test
	git push --set-upstream origin main
