"""Locale selection and short CLI messages. No locale changes to research records."""

from dataclasses import dataclass
import os
import platform

from . import VERSION

LANGUAGES = ("en", "zh-TW", "es")

# English is the canonical template. Keep technical identifiers and JSON outside this catalog.
MESSAGES = {
    "app": ("Scaffold, check, and replay independently inspectable research.",
            "建立研究題目，檢查證據，重跑可獨立核對的成果。",
            "Crea, comprueba y reproduce investigaciones que otras personas puedan verificar."),
    "lang": ("interface language (en, zh-TW, es, or auto)",
             "介面語言（en、zh-TW、es 或 auto）",
             "idioma de la interfaz (en, zh-TW, es o auto)"),
    "locale": ("show the selected interface language", "顯示目前選用的介面語言", "muestra el idioma de la interfaz"),
    "language": ("Interface language: {language}", "介面語言：{language}", "Idioma de la interfaz: {language}"),
    "environment": ("emit a minimal, shareable environment record as JSON",
                    "以 JSON 輸出可分享的最小環境紀錄", "emite en JSON un registro mínimo del entorno"),
    "scaffold_help": ("create a new topic from a one-line question", "用一行問題建立新題目", "crea un tema a partir de una pregunta breve"),
    "scaffold": ("Scaffolded research/{slug} (draft)", "已建立 research/{slug}（草稿）", "Creado research/{slug} (borrador)"),
    "check_help": ("check contract, hashes, and direct dependencies", "檢查格式、雜湊與直接依賴",
                   "comprueba el contrato, las huellas y las dependencias directas"),
    "check": ("Check PASS: {topics} topic(s), {claims} claim(s) with {cited} citing evidence, "
              "{reachable} reachable claim ID(s) checked (structure and integrity only)",
              "結構檢查通過：{topics} 題、{claims} 條主張，{cited} 條引用證據，"
              "共檢查 {reachable} 條可達主張；不代表結論已核實",
              "Comprobación correcta. Temas: {topics} · Afirmaciones: {claims} · Con evidencia: {cited} · "
              "Identificadores alcanzables: {reachable}. Solo se comprueba la estructura y la integridad."),
    "replay_help": ("show a replay plan, check restricted data, or explicitly run trusted code",
                    "顯示重跑計畫、核對受限資料，或明確執行信任的程式",
                    "muestra el plan, comprueba datos restringidos o ejecuta código de confianza explícitamente"),
    "run_reviewed": ("execute the exact plan you reviewed", "只執行你已審閱的確切計畫", "ejecuta exactamente el plan que revisaste"),
    "safe_mode": ("Restricted data replay requires --safe by itself.",
                  "受限資料重跑只需單獨使用 --safe。",
                  "La reproducción de datos restringidos requiere únicamente --safe."),
    "host_mode": ("Trusted program replay requires --trusted-host and --run-reviewed SHA-256; it is not isolated.",
                  "信任程式重跑需要 --trusted-host 和 --run-reviewed SHA-256，不提供隔離。",
                  "La reproducción de código de confianza requiere --trusted-host y --run-reviewed SHA-256; no hay aislamiento."),
    "replay_plan": ("Replay plan for {slug} (nothing executed)", "{slug} 的重跑計畫（未執行）",
                    "Plan de reproducción para {slug} (no se ejecutó nada)"),
    "input": ("input", "輸入", "entrada"),
    "expected": ("exact stdout", "預期標準輸出", "salida estándar exacta"),
    "review_hash": ("review SHA-256", "審閱 SHA-256", "SHA-256 para revisión"),
    "replay_pass": ("Replay PASS {slug}: {size} stdout bytes match {path}",
                    "{slug} 重跑通過：{size} 位元組的標準輸出與 {path} 一致",
                    "Reproducción correcta para {slug}: los {size} bytes de la salida coinciden con {path}"),
    "registry_help": ("lookup all claims or one exact claim ID", "查詢所有主張或指定 ID",
                      "consulta todas las afirmaciones o un identificador exacto"),
    "impact_help": ("find downstream claims and compare an optional snapshot", "找出下游主張，可與先前快照比較",
                    "identifica afirmaciones dependientes y permite comparar una instantánea anterior"),
    "verify_help": ("inspect or execute a typed independent verification", "查看或執行指定類型的獨立複核",
                    "inspecciona o ejecuta una verificación independiente según el tipo de evidencia"),
    "lean_ci_help": ("plan and run pinned Lean builds", "規劃並執行固定版本的 Lean 編譯驗證",
                     "planifica y ejecuta compilaciones con una versión fija de Lean"),
    "lean_ci_plan": ("list active builds or inspect one claim's Lean plan", "列出持續驗證項目或查看單條 Lean 主張的計畫",
                     "enumera las compilaciones activas o muestra el plan Lean de una afirmación"),
    "lean_ci_run": ("compile Lean and audit registered propositions", "編譯 Lean 並核對已登記的命題",
                    "compila Lean y comprueba las proposiciones registradas"),
    "resume_help": ("record or inspect a context-bound safe replay checkpoint", "記錄或檢查綁定執行條件的安全重跑存檔",
                    "registra o inspecciona un punto de reanudación vinculado al contexto"),
    "round_help": ("record a research round and read context for the next one", "記錄研究輪次並讀取下一輪的背景",
                   "registra una ronda de investigación y consulta el contexto para la siguiente"),
    "round_record_help": ("save a completed round from a JSON record", "從 JSON 保存一輪研究",
                          "guarda una ronda concluida desde un registro JSON"),
    "round_context_help": ("show outcomes, checked scope, evidence, and next questions", "列出結果、已查範圍、證據與下一步",
                           "muestra resultados, alcance comprobado, evidencia y próximas preguntas"),
    "continuation_help": ("bind or reload an event using the original lock", "用原始鎖定檔記錄或讀取交接點",
                          "registra o recupera un evento con el archivo de bloqueo original"),
    "pin_help": ("pin a claim and verifier with --budget-seconds and --out",
                 "搭配 --budget-seconds 和 --out 鎖定主張與驗證器",
                 "fija la afirmación y el verificador con --budget-seconds y --out"),
    "stopped_help": ("record an interruption without authorizing a retry", "記錄中斷，不授權重送",
                     "registra una interrupción sin autorizar un reintento"),
    "round_assemble_help": ("inspect a locked stage plan or assemble its Markdown manuscript",
                            "檢查鎖定的階段計畫或組合 Markdown 研究稿", "inspecciona el plan o reúne el manuscrito Markdown"),
    "round_accept_help": ("check an independent review of the same stage and manuscript versions",
                          "核對同版本階段與稿件的獨立審查", "comprueba la revisión independiente de las mismas versiones"),
    "round_plan-only": ("Plan only for {topic}. Manuscript SHA-256 {manuscript_sha256}",
                        "{topic} 僅檢查計畫。稿件 SHA-256 {manuscript_sha256}",
                        "Solo plan para {topic}. SHA-256 del manuscrito {manuscript_sha256}"),
    "round_assembled": ("Manuscript assembled for {topic}. SHA-256 {manuscript_sha256}",
                        "已為 {topic} 合稿。SHA-256 {manuscript_sha256}",
                        "Manuscrito reunido para {topic}. SHA-256 {manuscript_sha256}"),
    "round_accepted-scoped-integration": ("Same-version scoped integration review accepted for {topic}. Paper gate not run.",
                                          "{topic} 的同版本範圍審查通過。未執行論文關卡。",
                                          "Revisión de integración aceptada para {topic}. No se evaluó el artículo."),
    "round_recorded": ("Recorded {id} in {path}", "已將 {id} 記錄到 {path}", "Se registró {id} en {path}"),
    "round_already-recorded": ("{id} is already recorded in {path}", "{id} 已記錄於 {path}", "{id} ya figura en {path}"),
    "round_topic": ("{topic} — {question}", "{topic}　{question}", "{topic} — {question}"),
    "round_empty": ("No rounds recorded yet.", "目前沒有輪次紀錄。", "Todavía no hay rondas registradas."),
    "round_outcome": ("Recorded outcome for {id} ({status}) — {summary}", "{id} 的紀錄結果（{status}）　{summary}",
                      "Resultado registrado de {id} ({status}) — {summary}"),
    "round_proved": ("proved", "證成", "demostrado"),
    "round_refuted": ("refuted", "證偽", "refutado"),
    "round_unresolved": ("unresolved", "未解", "sin resolver"),
    "round_attempt": ("  {method} · Scope {scope} · Finding {finding} · Stopped because {stop_reason}",
                      "  方法 {method} · 範圍 {scope} · 發現 {finding} · 停止原因 {stop_reason}",
                      "  Método {method} · Alcance {scope} · Hallazgo {finding} · Motivo de fin {stop_reason}"),
    "round_claim": ("{id} [{kind}] {statement} · Scope {scope}", "{id} [{kind}] {statement} · 範圍 {scope}",
                    "{id} [{kind}] {statement} · Alcance {scope}"),
    "round_next": ("Next after {from_round} — {question} · Scope {scope} · Stop when {stop_condition}",
                   "{from_round} 的下一步　{question} · 範圍 {scope} · 停止條件 {stop_condition}",
                   "Siguiente ronda tras {from_round} — {question} · Alcance {scope} · Fin {stop_condition}"),
    "handoff_help": ("inspect the evidence and review of a link between two exact claims",
                     "檢視兩條確切主張之間的推回證據與複核",
                     "consulta la evidencia y la revisión de un vínculo entre dos afirmaciones concretas"),
    "via_help": ("include an explicit handoff to the one selected claim",
                 "為唯一選定的主張納入明確的推回紀錄",
                 "incluye un vínculo explícito hacia la única afirmación seleccionada"),
    "handoff_status": ("Handoff {source} → {target} ({relation}): {status}",
                       "推回 {source} → {target}（{relation}）：{status}",
                       "Vínculo {source} → {target} ({relation}): {status}"),
    "handoff_does-not-close-target": ("not evidence that the target holds", "不證成目標主張", "no demuestra la afirmación de destino"),
    "handoff_argument-not-independently-verified": ("link argument not independently verified", "推回論證尚未獨立核實",
                                                   "argumento del vínculo sin verificación independiente"),
    "handoff_reviewed-conditional-only": ("link checked, but the source is not paper-ready", "已複核條件式推回，來源尚未通過出稿關卡",
                                         "vínculo verificado, pero la fuente no está lista para un borrador de artículo"),
    "handoff_reviewed-support": ("verified support for the exact target", "已核實對確切目標的支持",
                                 "respaldo verificado para la afirmación de destino concreta"),
    "gate_help": ("report readiness without launching an external tool", "列出就緒狀態，不啟動外部工具",
                  "indica si el resultado está listo sin ejecutar herramientas externas"),
    "gate_ready": ("Paper gate READY", "出稿關卡通過", "El borrador de artículo puede prepararse"),
    "gate_blocked": ("Paper gate BLOCKED", "出稿關卡未通過", "El borrador de artículo está bloqueado"),
    "ready": ("ready", "已就緒", "listo"),
    "blocked": ("blocked", "未就緒", "bloqueado"),
    "draft_help": ("prepare a local short note or gated paper", "建立本機短記或通過關卡的論文草稿",
                   "prepara una nota local o un borrador de artículo sujeto a verificación"),
    "paper_stage": ("paper only: outline before abstract (default), candidate for PDF review, or local package",
                    "僅論文：定摘要前的初稿（預設）、供 PDF 審查的候選稿，或本機封裝",
                    "solo artículos: esquema previo al resumen (por defecto), PDF para revisión o paquete local"),
    "draft_review_request": ("Review request: {file}. No package was prepared.",
                             "審查表：{file}。未建立發布包。",
                             "Solicitud de revisión: {file}. No se preparó ningún paquete."),
    "draft_note": ("Local note draft: {output}", "本機短記草稿：{output}", "Borrador local de la nota: {output}"),
    "draft_paper": ("Local paper draft: {output}", "本機論文草稿：{output}", "Borrador local del artículo: {output}"),
    "draft_package": ("Zenodo candidate staged locally. No DOI assigned and nothing uploaded.",
                      "已在本機準備 Zenodo 候選包。未分配 DOI，也沒有上傳檔案。",
                      "Paquete para Zenodo preparado en local. No se asignó un DOI ni se subieron archivos."),
    "draft_no_package": ("{detail}. No upload package was produced.", "{detail}。未產生上傳封裝。",
                         "{detail}. No se preparó ningún paquete de depósito."),
    "doi_help": ("manage an offline index of verified published versions", "離線管理已核實的公開版本索引",
                 "gestiona sin conexión el índice de versiones publicadas y verificadas"),
    "doi_pass": ("DOI index PASS: {count} published version record(s)", "DOI 索引檢查通過：{count} 筆已公開版本",
                 "Índice DOI correcto. Versiones publicadas registradas: {count}."),
    "doi_added": ("Recorded verified version locally", "已在本機記錄核實版本", "Versión verificada registrada en local"),
    "doi_duplicate": ("Already recorded; no duplicate added", "已記錄此版本，未新增重複項目",
                      "La versión ya estaba registrada; no se añadió un duplicado"),
    "error": ("error: {detail}", "錯誤：{detail}", "error: {detail}"),
}


@dataclass(frozen=True)
class Interface:
    language: str
    source: str

    def text(self, key, **values):
        return MESSAGES[key][LANGUAGES.index(self.language)].format(**values)


def normalize(value):
    words = value.strip().lower().split(".")[0].split("@")[0].replace("_", "-").split("-")
    if words[0] in {"en", "es"}:
        return words[0]
    if words[0] == "zh" and "hans" not in words[1:] and any(x in words[1:] for x in ("hant", "tw", "hk", "mo")):
        return "zh-TW"
    return None


def choose(explicit=None, environ=None):
    env = os.environ if environ is None else environ
    for source, value in [("option", explicit), ("project-environment", env.get("VIBE_RESEARCH_LANG")),
                          *((name, env.get(name)) for name in ("LC_ALL", "LC_MESSAGES", "LANG"))]:
        if value and value.strip().casefold() != "auto":
            resolved = normalize(value)
            return Interface(resolved or "en", source if resolved else "fallback")
    return Interface("en", "default")


def environment_record():
    return {"schema_version": 1, "vibe_research": VERSION, "os": platform.system(),
            "architecture": platform.machine(), "python": platform.python_version(),
            "implementation": platform.python_implementation()}
