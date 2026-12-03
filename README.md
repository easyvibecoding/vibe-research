# Vibe Research

把一句研究提問變成一份可以交給別人核對的成果。第一份成果可以是反例、可重跑的小實驗、推導、文獻核對，或附上搜尋範圍的負結果。不必等到寫成論文。

v0.2 把跨題依賴、獨立複核和出稿連起來。`registry`／`impact` 找出改動的影響，`verify` 產生與證據版本綁定的收據，`gate` 列出可出稿和仍阻擋的條件。Lean 只在有形式化工具鏈的題目選用。紙本與 Zenodo 草稿都留本機，不自動發表。[複核與出稿手冊](docs/review-and-release.md) · [已公開版本 DOI 索引](docs/doi-index.md)。

## 快速開始

需要 Python 3.10 以上，核心不用安裝套件、不呼叫模型或外部服務。從 repo 根目錄開始。

~~~sh
python3 research.py scaffold my-topic 'Does the proposed shortcut agree with the baseline on small inputs?'
~~~

在新資料夾裡，把問題改寫成可判別的命題，先做最便宜的一次核對，再把結果、原始證據與限制填入 `README.md`、`claims.json` 和 `REPLAY.md`。欄位與流程以[研究契約（英文）](docs/contract.md)為準。空白 scaffold 不算做完。

~~~sh
python3 research.py check my-topic
python3 research.py replay my-topic
~~~

`check` 只驗結構、證據雜湊及主張依賴，不驗結論真偽。`replay` 預設只列出計畫，什麼都不執行。審閱計畫所列的本機程式、資料及預期結果後，才加上 `--run-reviewed` 與該計畫的 SHA-256。人工核對、外部工具或無法自動化的步驟記在各題的 `REPLAY.md`。

## 給 Agent 的一行入口

從 repo 根目錄開新對話，直接貼研究問題。例如「如果兩組的平均值都上升，合併後的平均值可能下降嗎？」想指定工作流時，Codex 可用 `$vibe-research`。Claude Code 和 Gemini CLI 的入口都只匯入 `AGENTS.md`。其他 Agent 若不會自動載入，請它先讀 `AGENTS.md` 和 `docs/contract.md` 就能走同一套流程。

如果你希望連第一個反例都能用程式重跑，在提問末尾加一句「請跑一次機器 replay」。只想先拿到可信答案時，簡短的手算見證也可以保留。

## 研究索引

| 題目 | 第一份可核對的成果 |
| --- | --- |
| [分組中位數](research/median-of-medians/README.md) | 等大分組也不能用「中位數的中位數」代替合併後中位數。整數精確反例。 |
| [字串比對提前停止](research/early-exit-search/README.md) | 與逐位置完整比對基準比較，在固定合成窮舉語料上少做 25% 的字元比較，匹配數不變。也保留無法節省的輸入。 |
| [最長會議優先](research/longest-first-meetings/README.md) | Codex 新會話產生三個區間的精確反例，手算得到貪婪法選 1 場、最佳解選 2 場。 |
| [兩格快取 FIFO 對 LRU](research/fifo-vs-lru/README.md) | Codex 新會話用 `ABACB` 找到 FIFO 未命中 3 次、LRU 4 次的精確反例，並完成機器重跑。 |
| [固定種子的字串比對](research/controlled-search/README.md) | 三筆可重跑原始結果，基準 186 次比較，候選 140 次。這不是 wall-time 跑分。 |
| [從 repo 接手比較預算](research/search-handoff/README.md) | 跨題接續，只依賴上游基準與本題的 155 次預算。上游改動會讓下游收據失效。 |
| [Lean 主定理與局部引理](research/lean-add-zero/README.md) | 固定 Lean 4.26.0，區分完整定理與只驗了其中一半。 |

實機計時、獨立核對和其他 Agent 的驗證狀態見 [v0.2 驗收紀錄](docs/validation-v02.md)及 [v0.1 基線](docs/validation.md)。

本框架借用 `math` 的分題索引、穩定主張 ID、直接依賴、驗證範圍與重跑入口，沒有移植它的研究或發表流程。[固定版本的工作約定](https://github.com/easyvibecoding/math/blob/2aae797f844c8e862bb5ace7b43789b89df73e2f/AGENTS.md)、[主張索引](https://github.com/easyvibecoding/math/blob/2aae797f844c8e862bb5ace7b43789b89df73e2f/research/claim-index.md)、[重跑範例](https://github.com/easyvibecoding/math/blob/2aae797f844c8e862bb5ace7b43789b89df73e2f/research/benchmark-replay/README.md)。
