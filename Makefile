PYTHON := .venv/bin/python
VERSION := $(strip $(shell $(PYTHON) python/versioning.py))

.PHONY: all scroller train export d64 qc audit test release video play play-1541 clean

all: d64

scroller:
	$(PYTHON) python/make_demo_scroller.py

train:
	$(PYTHON) -u python/train_d64.py

export:
	$(PYTHON) python/export_d64.py

d64:
	64tass -C -a -D APP_VERSION='"$(VERSION)"' -l build/c64prg_d64.lbl -o build/c64prg_d64.prg c64/main_prg_d64.asm
	$(PYTHON) python/export_d64.py --disks-only
	@ls -lh build/c64prg_llm_a.d64 build/c64prg_llm_b.d64 build/c64prg_llm.vfl

qc:
	$(PYTHON) python/qc_eval.py

audit:
	$(PYTHON) python/audit_fuzzer.py

test: d64
	$(PYTHON) python/test_d64_vice.py

release: d64
	$(PYTHON) python/make_release.py

video: d64
	$(PYTHON) python/record_demo_video.py

# Play Double-Sided 1541 Edition (640 Topics!) with Side A in #8 & Side B in #9 (zero disk swapping, instant load!)
play:
	x64sc -silent -autostart-delay-random +drive8truedrive -trapdevice8 -drive9type 1542 +drive9truedrive -trapdevice9 -9 build/c64prg_llm_b.d64 -autostart build/c64prg_llm_a.d64

# Play with authentic cycle-exact 1541-II True Drive Emulation (Side A in #8, Side B in #9)
play-1541:
	x64sc -silent -autostart-delay-random -drive8truedrive -drive9type 1542 -drive9truedrive -9 build/c64prg_llm_b.d64 -autostart build/c64prg_llm_a.d64

clean:
	rm -rf build/c64prg_d64.* build/c64prg_llm* build/d64_*.png build/demo_scroller_preview.png
