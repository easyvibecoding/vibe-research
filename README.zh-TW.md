# Vibe Research

[English](README.md) · **繁體中文** · [Español](README.es.md)

![Vibe Research，把研究問題變成可核對的成果。圖中的紀錄連起主張、證據與複核。](docs/assets/cover.svg)

Vibe Research 是給研究者與 coding agent 共用的開源 Python 工具。把一句問題整理成有範圍的主張、可追溯的證據，以及不需要讀過原對話也能照做的核對方式。第一份成果可以是精確反例、小型實驗或研究短記，不必先寫成論文。

## 本機優先研究（beta）

使用 `research.py focus TOPIC` 取得有容量上限的研究摘要，以 `--query` 查找失敗路徑。利用 `research.py source-cache TOPIC` 重用本機釘版來源，預設離線；需要補齊支援的版本才顯式使用 `--fetch`。不改變獨立複核、續跑合約與 gate。[操作與範圍](docs/local-lookup.md)。

## 先跑一個反例

從空快取開始，兩格 FIFO 會不會比兩格 LRU 少未命中？請求序列 **ABACB** 讓 FIFO 未命中 3 次，LRU 4 次。這只反駁指定條件下的普遍主張，不代表 FIFO 通常較好。[反例與重跑指引](research/fifo-vs-lru/README.md)

~~~sh
git clone https://github.com/easyvibecoding/vibe-research.git
cd vibe-research
python3 research.py --lang zh-TW check fifo-vs-lru
python3 research.py --lang zh-TW replay fifo-vs-lru
~~~

核心只需 Python 3.10 以上。`check` 只檢查格式、雜湊與依賴，不等於驗證結論。`replay` 預設只列出計畫。要執行既有的 Python 反例，須信任來源並使用[反例重跑頁](research/fifo-vs-lru/REPLAY.md)的明確主機執行指令。想試不執行題目程式的路徑，跑 `python3 research.py --lang zh-TW replay fifo-lru-shortest --safe`。[受限資料與主機執行的差異](docs/runners.md)

開始自己的題目，可用 `python3 research.py --lang zh-TW scaffold my-topic "什麼證據會讓我改變看法？"`。不需套件、模型帳號或 API key。Agent 或人都使用[同一份工作契約](AGENTS.md)。

## 從證據到草稿

![四個步驟：界定主張、固定證據、獨立複核，通過關卡後才準備本機草稿。](docs/assets/workflow.svg)

先界定主張，再保存可重跑的輸入與結果。`registry` 查指定主張，`impact` 查哪些下游結果受到影響。只有論文在原有證據關卡之外增加[定摘要前的早審與成品 PDF 複審](docs/paper-review.md)。短筆記不加這兩道關卡。Lean 只核對實際指定的命題，不替未驗證的部分背書。沒有自動發表或投稿。

工作中斷時，可用 [`resume`](docs/resume.md) 核對已綁定的安全重跑。沒有可靠原回執時，外部操作仍是未知。

這是繁體中文上手頁。核心 CLI 的主要訊息有繁中，完整技術契約及案例內容仍以英文為準，程式輸出中的 JSON 欄位、主張 ID、雜湊與原始證據不翻譯。[語言優先順序與覆蓋範圍](docs/localization.md)

[案例與證據對照](docs/evidence-map.md) · [複核與出稿手冊](docs/review-and-release.md) · [實機驗收](docs/validation-v03.md) · [貢獻方式](CONTRIBUTING.md) · [安全回報](SECURITY.md) · [MIT](LICENSE)
