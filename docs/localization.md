# Language and locale support

[English quickstart](../README.md) · [繁體中文上手](../README.zh-TW.md) · [Guía rápida en español](../README.es.md)

English is the canonical technical reference. GitHub shows the default README with manual language links. It does not choose a different repository README according to the browser's preferred language.

| Area | English | Traditional Chinese | Spanish |
| --- | --- | --- | --- |
| Quickstart and workflow overview | Canonical | Localized | Localized |
| Main CLI help and operator summaries | Yes | Yes | Yes |
| Technical reference, detailed diagnostics and artifact examples | Canonical | Linked, not fully translated | Linked, not fully translated |

## CLI priority

1. Put `--lang LOCALE` before the subcommand.
2. If the flag is absent or `auto`, use `VIBE_RESEARCH_LANG` if set.
3. Next use the first non-empty value from `LC_ALL`, `LC_MESSAGES`, then `LANG`.
4. If the selected setting is unsupported or no setting is present, use English. An unsupported higher-priority setting does not silently take a lower-priority preference.

`en` and `es` accept regional variants, for example `es_MX.UTF-8`. Traditional Chinese accepts `zh-TW`, `zh-Hant` and Traditional Chinese regional variants such as `zh_HK`. Simplified Chinese and other unsupported languages fall back to English without claiming coverage. `auto` skips that setting.

~~~sh
python3 research.py --lang zh-TW check
VIBE_RESEARCH_LANG=es python3 research.py replay fifo-vs-lru
python3 research.py locale --json
~~~

The locale affects presentation only. JSON keys and status values, claim IDs, SHA-256, evidence, raw expected stdout, Lean propositions, generated scaffold headings, and paper source do not change with the CLI language. `locale --json` intentionally reports the selected language as data. A command that emits JSON does not append a translated notice to stdout. Detailed errors and option text not yet translated remain in English.

Agents follow an explicit response language first, then the latest user message, then English when unclear. The common contract lives in [AGENTS.md](../AGENTS.md). Keep quotations, evidence and structured outputs verbatim even when explaining them in another language.
