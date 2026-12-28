# make MODULES="cveo httpo"
MODULES =

mix:
	python3 mix.py $(MODULES)

clean:
	rm -rf mix

.PHONY: mix clean
