.PHONY: all acl ieee nature check audit refs verify artifact clean

# Default output: the anonymous ACL/ARR submission PDF at paper/main.pdf.
all: acl

# IEEEtran journal build of main.tex -> ieee_main.pdf. -jobname keeps the
# auxiliary files and the output PDF separate from the ACL build (main.pdf).
ieee:
	pdflatex -interaction=nonstopmode -halt-on-error -jobname=ieee_main main.tex
	pdflatex -interaction=nonstopmode -halt-on-error -jobname=ieee_main main.tex

# acl.sty loads lineno with [switch,mathlines]: the side of each line number
# (column 1 -> left margin, column 2 -> right margin) is looked up in the
# lineno table written to acl_main.aux on the previous pass. In two-column
# mode that table needs one more pass than the cross-references do: after a
# fixed 3-pass build, lineno warns "Line number reference failed, re-run to
# get it right" and 490 line numbers are still drawn on the wrong side,
# inside the text column. Repeat pdflatex until acl_main.aux stops changing.
# The compiled PDF is moved to main.pdf (the primary output of the repo).
ACL_MAXPASS ?= 8
acl:
	python3 make_acl_source.py
	pdflatex -interaction=nonstopmode -halt-on-error acl_main.tex
	bibtex acl_main
	@pass=0; prev=""; now=""; \
	while [ $$pass -lt $(ACL_MAXPASS) ]; do \
	  pass=$$((pass+1)); \
	  prev=$$(cksum acl_main.aux 2>/dev/null); \
	  pdflatex -interaction=nonstopmode -halt-on-error acl_main.tex > /dev/null 2>&1 || { echo "acl: pdflatex failed; see acl_main.log"; exit 1; }; \
	  now=$$(cksum acl_main.aux 2>/dev/null); \
	  if [ "$$prev" = "$$now" ]; then break; fi; \
	done; \
	if [ "$$prev" != "$$now" ]; then echo "acl: acl_main.aux still changing after $(ACL_MAXPASS) passes"; exit 1; fi; \
	mv -f acl_main.pdf main.pdf; \
	echo "acl: acl_main.aux stable after $$pass pass(es) after bibtex; wrote main.pdf"

nature:
	cd nature && python3 make_nature_assets.py && python3 make_nature_refs.py
	cd nature && pdflatex -interaction=nonstopmode -halt-on-error nature_main.tex
	cd nature && pdflatex -interaction=nonstopmode -halt-on-error nature_main.tex
	@! grep -E 'Float too large|Overfull|undefined' nature/nature_main.log
	python3 tools/ink_audit.py nature/nature_main.pdf --line-numbers | tail -1

check:
	python3 make_acl_source.py --check
	@! grep -E 'Geunsik|leemgs@gmail|Independent researcher|IEEEtran|IEEEkeywords|markboth' acl_main.tex
	@! grep -E 'Float too large|Overfull|undefined|Citation .* undefined|lineno Warning' acl_main.log
	python3 tools/check_submission.py main.pdf

audit: check
	python3 tools/ink_audit.py main.pdf

refs:
	python3 tools/check_refs.py

verify:
	python3 tools/verify_claims.py --out results/claim_audit_20270102.json

artifact: acl
	python3 ../tools/make_anonymous_artifact.py --self-test

clean:
	rm -f *.aux *.log *.out *.toc *.bbl *.blg *.synctex.gz
