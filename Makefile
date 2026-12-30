PYTHON ?= python3

.PHONY: test demo
test:
	$(PYTHON) -B -m unittest discover -s tests -v

demo:
	$(PYTHON) -B examples/delivery.py
