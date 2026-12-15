test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara725 demo

grafico:
	./bin/ara725 grafico

serve:
	./bin/ara725 serve

assets:
	python3 tools/make_assets.py

check: test demo grafico

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
