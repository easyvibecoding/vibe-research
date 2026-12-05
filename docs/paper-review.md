# Review a paper at two stages

Short notes and exploration do not use this workflow. A paper still needs the ordinary [independent claim gate](review-and-release.md) and a clean checkout at a fixed commit. The first selected `--claim` is the main proposition. If a paper contains more than one claim, name them in order and keep the same selection throughout.

1. **Outline, before the abstract.** Existing `draft --kind paper` calls now default to `--paper-stage outline`. They write the body and `review-request.json`, optionally compile a preview, and never prepare a packet. Give the body and its evidence to a separate person or a fresh review session. In a copy of the request, preserve the subject and record a verdict, identity, provenance, and substantive notes on the exact main claim, the most fragile step, and a boundary example that exercises an assumption. The subject pins the main statement and scope, selected claim closures, fixed commit, and generated TeX. Changing the body requires a fresh early review.
2. **Candidate, for PDF-only review.** Once the early review is independently accepted, `--paper-stage candidate` compiles a paper with an abstract. By default it summarizes the selected scoped claims. Use `--abstract-file` for your own plain text. The folder contains the candidate, copies of any designated supplements, and the next review request. It is not a packet. Give a separate reviewer **the PDFs**, not the source manuscript or the author's conclusions. In a copy of the request, preserve the subject and record 1-based pages, exact claim IDs, a decision, and what each area covers. The main paper needs notes on its abstract, main result, evidence and scope. Each formal supplement needs its own note. Block an unsupported conclusion, even if its file hash is correct.
3. **Package locally.** `--paper-stage package` takes that exact `--candidate-pdf` and the same tracked supplements. It checks the existing claim gate, early review, exact candidate and supplement manifest, final verdict and page/coverage record before creating any output. It copies the reviewed bytes without rebuilding them, and keeps both accepted manuscript reviews next to the packet, not among the PDF assets. Compiling again, adding or removing a supplement, or changing the manuscript inputs requires a matching review. This is the pre-existing local PDF packet, with no submission, upload, or DOI action.

The tool checks structure, identity against the declared evidence author(s), exact subjects and digests, and explicit acceptance. It cannot authenticate a reviewer, infer content from a hash, or check semantic correctness or page numbers against a PDF parser. A reviewer checks the actual PDF and pages and must be independent of the manuscript authors as well. The packet gate enforces their recorded decision. `--tex-only` is useful before obtaining a PDF, but cannot prepare a packet.

## FIFO/LRU example

From a trusted checkout, with TeX installed for the PDF stages:

~~~sh
work=$(mktemp -d)
receipt=reviews/v04/fifo-lru-shortest-C001.json
accepted=76db648437b9ab5ce5969e5e319b4a01a4c2927b8c9a5159e343ab43ed92c168
rev=$(git rev-parse HEAD)
review_hash() {
  python3 -B -c 'import sys; from pathlib import Path; from vibe.registry import digest, read_json; print(digest(read_json(Path(sys.argv[1]))))' "$1"
}
paper() {
  python3 -B research.py draft fifo-lru-shortest --kind paper --claim fifo-lru-shortest:C001 \
    --commit "$rev" --receipt "$receipt" --accept-review "$accepted" "$@"
}
paper --output "$work/outline"

# The independent early reviewer returns $work/early.json.
# Inspect the review and provenance yourself before accepting its digest.
early=$(review_hash "$work/early.json")
paper --paper-stage candidate --early-review "$work/early.json" \
  --accept-review "$early" --output "$work/candidate"

# The independent PDF-only reviewer returns $work/final.json.
final=$(review_hash "$work/final.json")
paper --paper-stage package --early-review "$work/early.json" --accept-review "$early" \
  --candidate-pdf "$work/candidate/paper.pdf" --final-review "$work/final.json" \
  --accept-review "$final" --output "$work/packet"
~~~

Supply the same `--supplement-pdf TRACKED_FILE.pdf` options at candidate and package, and repeat any custom `--abstract-file`. Keep generated output and review records outside the fixed checkout so they do not change its source commit. Do not assume a local source commit is publicly accessible.

The separation of early body review and PDF-only review is adapted from the [Math drafting workflow](https://github.com/easyvibecoding/math/commit/5f5728f67f37109f1644e333e15ec067da57d000). Its publication machinery is not used here.
