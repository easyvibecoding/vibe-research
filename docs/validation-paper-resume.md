# Local validation of paper reviews and resume

The public baseline is `74ffeed`. These results are for local development. No remote workflow, publication service, or live receiver took part.

## Real manuscript path

In a controlled copy of `fifo-lru-shortest:C001`, the ordinary claim receipt remained valid. The default paper command produced a real TeX PDF titled as an early review, with no abstract and no packet. An independent Codex session checked the finite scope, the completeness of first-occurrence canonicalization, and a boundary case: a preloaded cache can separate on a shorter suffix that ties when started empty. Only then did the candidate stage set an abstract.

A distinct fresh Codex session read only the actual PDF pages and the formal supplemental PDF for each candidate. It checked their SHA-256 values and page counts independently from the author. The bounded abstract passed. The positive packet copied the reviewed paper and supplement byte for byte. In the other candidate the abstract extrapolated to every trace and capacity. The reviewer blocked page 1 even though the reviewed bytes and all hashes matched. The CLI enforced that verdict and created no packet. It also refused missing final review, changed main PDF bytes, and a missing supplement. A short note covering the unformalized C002 still built without either manuscript review.

| File used in the local check | SHA-256 |
| --- | --- |
| Accepted main PDF | `6e24877c224b31f213239755d89cbd7fad9d66367381ed53fd14cda60876f652` |
| Blocked overclaim fixture | `e64ec0715538c756eda80a67d94e0d378c7bff48e32e4a0adcc4babc6727fe9b` |
| Formal supplement supplied with both | `af6e163273b9fcea4d15ba7fb52003335478ddc530afa339fba9bb695c67ca42` |

Those hashes describe the observed local fixture bytes, not a claim that two TeX environments produce identical PDFs. The [normal CLI workflow](paper-review.md) reproduces the stages. It always reviews the PDFs actually produced.

## Real continuation and local mock controls

The [resume commands](resume.md) used the existing FIFO/LRU finite receipt and reproduced its 4,099 output bytes. With the accepted checkpoint and unchanged inputs, the CLI returned `reusable`. Switching the recording interpreter from Python 3.15 to inspection under Python 3.12 returned `needs-replay` with `tools` changed. A legacy PASS was readable but unbound. The base and updated `check --json` and original `replay --safe --json` outputs compared byte for byte.

The automated CLI tests use one local PDF compiler stub for deterministic gate fixtures and mock receipt files only. They check that changing one selected dependency and updating its lock invalidates that checkpoint, not another claim's locked checkpoint. An unrelated note still permits reuse, but a changed evaluator snapshot stales the original review. Inspection is tested with execution disabled. A missing, mismatched, unaccepted or nonpositive mock acknowledgment leaves the effect `unknown`. The accepted original positive acknowledgment can confirm that old effect even when the local checkpoint is stale. No branch of the command reruns, sends, or queries an external operation.

~~~sh
python3 -B -m unittest discover -s tests -p test_paper_resume_cli.py -v
python3 -B -m unittest discover -s tests -v
~~~

What these checks do not establish: no parser validates review page numbers, no code infers manuscript meaning from bytes, no old PASS is a certificate for new execution inputs, and no live receiver or Lean/host continuation is supported by this new command.

The local default suite ran 44 cases, with 41 passing and three existing optional Lean cases skipped because the pinned executable was unavailable.
