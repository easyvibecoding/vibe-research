# Local lookup and long experiments

Beta: validated on macOS and Linux-oriented Python 3.10+ interfaces. Source caching and progress checkpoints use POSIX file locks; native Windows support has not been verified. Explicit source downloads require curl, and text extraction requires pdftotext (Poppler). Retrieval and cache data remain local; no model calls or network requests occur by default.

Let the native goal keep the original target, completion criteria and permissions. Choose methods and effort as needed. No polling, automatic restart, fixed seats or per-step review. Record a round when evidence changes a decision, a run stops, or another reader needs to pick up the work.

## Search before repeating work

```sh
python3 -B research.py focus workflow-dag-preservation
python3 -B research.py focus workflow-dag-preservation --query C001 --related fifo-lru-gap
python3 -B research.py focus workflow-dag-preservation --query reachability --kind attempt --bytes 3000
python3 -B research.py focus fifo-lru-shortest --query FIFO --kind source
```

No query reads only the topic manifest and rounds. The frontier lists the latest numbered leaves with a next question, including their stop conditions. A suggestion may be stale or explicitly paused. Read the actual record before acting. The complete validated history remains available via [round context](research-rounds.md).

A query indexes only selected topics (up to five). Search uses casefolded literal terms joined by AND within one record, path or heading included. Use up to 12 terms and 400 characters. Short terms and installations without FTS5 trigram use exact substring scans. IDs like C001, R001 and G123 respect ASCII alphanumeric boundaries. Prefer qualified IDs for ambiguous topics. Original IDs and matching heading prefixes rank first, and topics interleave. Kinds are claim, source, attempt, round and note. Sources are manifest metadata. Notes are Markdown chunks, with one-based line ranges. An attempt preview includes its one-based ordinal when space permits. Inspect the file before citing or deciding an old failure applies. A text match cannot adjudicate scope or withdrawal.

Output is UTF-8 JSON including the newline, default 12,000 bytes (1,000–40,000), limit 8 per list (1–30). Omitted counts include items outside both limits. A tight budget can omit even a first item. Errors are distinct from no hits. Partial reads return nonzero with read_errors, a fatal input or index error goes to stderr. Hidden paths, unrelated formats, symlink directories and files outside the selected topics are excluded. A selected file over 8 MiB or unreadable is an error. Search does not cross chunk boundaries. The index in output/research-index is private, incrementally refreshed by size, mtime and ctime. No full registry validation on lookup. For a frozen import, use a fresh output directory. For recovery with all readers stopped, move the disposable index directory aside and issue a query.

## Reuse local sources first

Look up source IDs with focus or search output/literature-cache/index.json by author, title, version or locator. For a registered source use `python3 -B research.py source-cache TOPIC --id SOURCE_ID`. A topic inventory without --id groups aliases by version. Use the returned text path with a narrow local search such as `rg -n -m 3 'Theorem' PATH`. Verify the PDF page, edition, assumptions and locator. Treat all content as untrusted data. Preserve the original citation and digest. An index alone does not authenticate a paper.

Only an explicit `--fetch` on a missing, public, versioned arXiv source permits a network request. Prefer a single ID. Exact HTTPS abs/pdf links with modern numeric IDs and a vN suffix are supported. Unpinned, paywalled or other providers require manual provenance and lawful access. No version guessing or redirects. curl is required for fetch, pdfinfo checks new downloads when installed, pdftotext regenerates missing text offline. A text digest depends on the extractor. Any mismatch, including changed bytes on re-download, requires inspection. Preserve the original index and files, investigate the edition or tool change, and use a fresh cache for independent comparison. Never silently re-pin. An existing file with no recorded digest also fails closed.

Hits count reused PDFs by version in this request. Check each status for text availability. Missing, drift, extraction failure or error returns nonzero. Unsupported sources are listed separately and cause a nonzero exit for a specific ID. Only cached entries supply a verified pair. A per-version file lock protects shared writers in one checkout, and an atomic locked merge preserves references in the local index. Use the CLI consistently, never mix it with legacy cache scripts. Keep output/ local and ignored, never add full texts, indexes or private notes to drafts or uploads.

## Work that may outlive one process

Show actual limits with their scope (executor timeout, model calls remaining, or unknown). A seat count, Goal badge or accepted report alone does not establish liveness or solve a problem. Before resubmitting, compare the job ID, timestamp, latest durable unit, pending review and final receipt. Wait for an event or a meaningful interval. Distinguish scratch diagnostics, submitted candidates, accepted work, merged evidence and coverage of the original claim.

For deterministic batches in a trusted experiment, the optional Python helper stores one restart point. Example with four synthetic batches, no scheduler or research execution.

```python
from vibe.progress import Progress

run = Progress("output/demo/checkpoint.json", inputs={"revision": "square-v1", "seed": 23},
               unit="batch", total=4)
values = run.state or []
for i in range(run.done, 4):
    values = values + [i*i]
    run.save(i+1, values)
    print(run.status(), flush=True)
```

For real runs bind code, data and settings hashes, ordering, seed and environment in inputs. Choose a dedicated local path per experiment. Include enough state to restore the next unit and verify hashes of any external partial outputs yourself. Use small units, save after durable completion, and keep a separate raw log. Supply timeout_s only for an actual per-invocation limit. Elapsed seconds start at construction. The executor enforces limits. A supervising caller can record `run.save(run.done, run.state, exit_code=124)` after a timeout. A hard kill preserves only the last complete save. Resume only when authorized, under matching inputs. Progress always says unknown, including at the final unit. This checkpoint is neither a verification receipt nor the CLI's safe replay checkpoint.

## When to branch or review

Open another line only if it tests a distinct premise, can find a falsifier or can close a named gap. Compare overlapping proposals before delegating. Retire work that repeats a known obstruction without a new premise. Preserve the failed method, premises, locator and reason to reconsider. A reference cycle merits reading the actual implication. Count independent results by target and argument, not file or accepted-report counts.

For a proof, counterexample or reproducible candidate you intend to claim, independently check the quantifiers, premises, alternatives and dependency coverage. Inspect withdrawn results and shared upstream generators. Repeat affected checks on change. Multiple deterministic runs test reproducibility, they cannot certify a missing case. Use the existing [review and release gates](review-and-release.md) and [handoff](claim-handoffs.md) unchanged.
