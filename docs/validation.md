# v0.1 驗收紀錄

2026-12-03，macOS 27.2.1（arm64）。Python CLI 的七項黑箱測試在 Python 3.12 與 3.15 通過，另以 Codex CLI 0.169.0 在 repo 根目錄做兩個全新會話。都只給一行問題及工作範圍，沒有提供框架的原始對話、解答或過往會話。兩次都實際讀取 repo 內的 Skill，沒有改登入或方案。

| 全新會話 | 首份證據 | 整輪 wall time | 結果 |
| --- | ---: | ---: | --- |
| [最長會議優先](../research/longest-first-meetings/README.md) | 27.7 秒 | 33.3 秒 | `check` 通過。手算確認選 1 場對最佳解 2 場，另用子集枚舉核對。無機器 replay。 |
| [兩格 FIFO 對 LRU](../research/fifo-vs-lru/README.md) | 88.9 秒 | 101.0 秒 | `check` 約 92.0 秒，機器 `replay` 約 95.2 秒通過。用另一種時間戳實作核對 `ABACB` 的兩條命中軌跡。 |

計時從啟動 `codex exec` 開始，包含登入連線和模型等待。「首份證據」是監測程式第一次看到有本機證據的反例主張，且該題的 `check` 通過。監測間隔約 0.25 秒。主張內容的獨立核對在完成後另做，沒有混進這個時間。這是兩次實測，不是延遲保證。

## 可自行重跑

從乾淨 checkout 的 repo 根目錄執行。

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B research.py check
python3 -B research.py replay median-of-medians
python3 -B research.py replay early-exit-search
python3 -B research.py replay fifo-vs-lru
~~~

上面三個 `replay` 只列計畫。各題的 [中位數](../research/median-of-medians/REPLAY.md)、[字串比對](../research/early-exit-search/REPLAY.md) 和 [FIFO 對 LRU](../research/fifo-vs-lru/REPLAY.md) 重跑頁提供審閱路徑與此版的執行指令。[會議題](../research/longest-first-meetings/REPLAY.md) 可按三步手算。

## Agent 相容狀態

- **實機驗證：Codex。** 未明寫 Skill 名稱的兩個新會話都載入 repo-local Skill，產生證據並通過 `check`。第二題另有實際機器重跑。
- **靜態相容，未跑模型：Claude Code、Gemini CLI。** 兩個入口均只匯入 `AGENTS.md`。本機 Claude Code 2.1.225 未登入，Gemini CLI 未在本機可用，因此沒有做模型 smoke test。匯入方式已核對官方文件。[Claude Code](https://code.claude.com/docs/en/memory#share-one-file-with-other-coding-tools)、[Gemini CLI](https://geminicli.com/docs/cli/gemini-md/#modularize-context-with-imports)。
- **未驗證：** Linux／WSL 的實機表現、其他 Agent 的自動載入、外部資料或形式化工具鏈。核心 CLI 不需模型服務，但資料或證明工具自行有其前置條件。
