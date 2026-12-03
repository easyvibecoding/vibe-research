# v0.2 實機驗收

這是歷史驗收紀錄。下列收據雜湊與出稿指令只適用於 [v0.2 固定提交](https://github.com/easyvibecoding/vibe-research/tree/750721dc67a52b17d643784de45b6c04bededf26)。目前版本請見 [v0.3 驗收](validation-v03.md)。

環境為 macOS 27.2.1 arm64、Python 3.15.2、Codex CLI 0.169.0、pdfTeX 1.40.29。Lean 用官方 SHA-256 核對後暫放的 [Lean 4.26.0](https://github.com/leanprover/lean4/releases/tag/v4.26.0)，未安裝到系統或修改登入。Python 3.12 也跑過不需要 Lean 的測試。

## 兩張獨立收據，一份可出稿的證據鏈

全新 Codex 會話只接到主張 ID、檔案範圍和審查任務，沒有原對話或解答。它讀 repo-local Skill，用連續 `a` 的段長獨立回算三筆原始資料，對照原程式重跑的輸出，再核對 `140 ≤ 155 < 186` 和適用範圍。兩張收據約 **39.8 秒**同時落地，整輪 **47.1 秒**。這是一次實測，包含啟動與模型時間。收據記錄的是實際方法和來源，不是簽章。

- [固定種子基準收據](../reviews/controlled-search-C001.json)核對三筆重疊匹配數、基準 186 次字元比較、候選 140 次。不是時間或一般效能主張。
- [跨題決策收據](../reviews/search-handoff-C001.json)只確認這三筆 fixture 適用的 155 次預算。它依賴上游的受測範圍。

有收據但未接受來源及範圍時，`gate` 明確拒絕；接受這兩張實際收據後才到 `READY`。在獨立臨時副本只修改上游範圍，`impact` 將基準標為主張變更、將下游標為依賴變更，舊收據兩張都判過期，其他主張的依賴雜湊不變。測試也重驗只替換上游的新收據不足以下游通過。

## 另外驗了什麼

- **Lean 實機**。完整定理 C001 通過且無公理。C002 的局部引理通過編譯，但不能拿來證明完整命題。同名定理若額外加前提或改成較弱命題，即使沒有違規公理也會擋下。`sorryAx` 和未核准的自訂公理各自在實機被拒。
- **Zenodo 只做本機 fixture dry-run**。相同的主 PDF 保持不變但移除 ZIP 時，結果是 `new-version-in-same-family`。完全相同的檔名與雜湊清單才重用原版本。有多份 PDF 時，新增或修改附錄會出現在差異。Software ZIP 走獨立清單和紀錄。未登入發表服務、未上傳、未分配 DOI。
- **其他 Agent**。Claude Code 的登入檢查顯示未登入，Gemini CLI 未找到。只保留兩個共用契約的靜態入口。Linux／WSL、mathlib 外部依賴及真實發表服務未實測。

## 可重跑命令

~~~sh
python3 -B research.py check
python3 -B research.py impact controlled-search:C001
VIBE_TEST_LEAN=/absolute/path/to/lean-4.26.0/bin/lean python3 -B -m unittest discover -s tests -v
python3 -B research.py doi check
~~~

不設 `VIBE_TEST_LEAN` 時，測試會明確跳過需要 Lean 的案例。重跑原始計算見[受控基準](../research/controlled-search/REPLAY.md)。檢查下一題只需要[交接說明](../research/search-handoff/README.md)，不必取得對話。

已審閱該版真實收據的來源及範圍後，可用這兩個收據雜湊。加入 `draft` 時，要從固定提交的乾淨 checkout 執行，將產物寫到新的本機資料夾。

~~~sh
python3 -B research.py gate search-handoff:C001 \
  --receipt reviews/controlled-search-C001.json \
  --accept-review ee9843ae6bf678e52cc98fb423a25d83fe1143be2d5c9ddbf7237d181cb30827 \
  --receipt reviews/search-handoff-C001.json \
  --accept-review 62d84e39b8da35522ded95f8787b20970649ca07b0544d73e0b46fd7290aa1ac

python3 -B research.py draft search-handoff --kind paper --commit "$(git rev-parse HEAD)" \
  --receipt reviews/controlled-search-C001.json \
  --accept-review ee9843ae6bf678e52cc98fb423a25d83fe1143be2d5c9ddbf7237d181cb30827 \
  --receipt reviews/search-handoff-C001.json \
  --accept-review 62d84e39b8da35522ded95f8787b20970649ca07b0544d73e0b46fd7290aa1ac \
  --output /tmp/vibe-paper-draft
~~~

出稿不是發表。這份示範仍需要人類確認作者、貢獻、揭露、權利與固定來源對讀者的存取方式。只有 `zenodo/files/` 裡的 PDF 是候選上傳資產，其他本機檔案保持分開。
