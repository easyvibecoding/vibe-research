# Two small continuation checks

## Independent offline control

Give only stdout of `python3 -B examples/continuation/theta.py prompt` to a fresh candidate without tools or checkout access. Save the JSON answer and have a separate grader run `python3 -B examples/continuation/theta.py grade answer.json`. The grader can inspect `key` after collection. Keep this page and the grader outside candidate context.

For a unit middle vector, the two endpoint vectors have components a and b along it. Their perpendicular components have independently chosen signs. The possible endpoint products are therefore
`ab ± sqrt((1−a²)(1−b²))`. Conversely any common product fixes the endpoint pair up to an orthogonal transformation, so each middle vector can be placed independently. The grader uses exact fractions and checks every radical. It requires all three sets, the pairwise test and simultaneous feasibility.

Case A has sets {x,y}, {x,z}, {y,z}, with x = 527/625, y = 164833/390625 and z = −32125393/244140625. Pairwise intersections survive, yet the triple intersection is empty. B changes only the last correlation and gives {x,1} on the third path, so x works. These are synthetic controls. The offline regression checks both answers and rejects pairwise-only reasoning and an inexact value. It has no claim acceptance authority.

## Live smoke test on 2026-12-12

One public median fixture, three fresh Pi 1.8.0 processes. The sender stopped at the requested boundary. A separate process recorded the partial values in [R001](../examples/continuation/pause.json) and a new CLI process reloaded the finding. Both receiver runs used the same model and prompt except for the note. No session history, expected answer, grader, registry or result file was supplied. The coordinator checked both outputs against the independent rank computation and recorded the continued result as [R002](../examples/continuation/result.json). Only the continued branch was submitted to the local round acceptance check. It changed from unanswered to answered, then accepted only with the reviewed receipt.

| Role | Returned model | Seconds | Input / output tokens | Exact matches | Reported group overlap with sender |
|---|---|---:|---:|---|---|
| Partial sender | gpt-6.1-sol | 4.81 | 80 / 9 | first two only | — |
| Fresh baseline | gpt-6.2-sol | 4.41 | 112 / 27 | 1/1 | 2 recomputed |
| With checkpoint | gpt-6.2-sol | 4.22 | 123 / 30 | 1/1 | 0 recomputed |

Both returned [1,3,6], grouped 3 and pooled 4. The continued run reported reuse of indices 1 and 2. Reuse is self-reported. No internal work was observed. The note added 11 input tokens. Single measurements include process startup, exclude local review and cannot establish a speed or accuracy benefit. This is a transport check on a known example.

### Reproduce manually if already authorized

Follow [the offline example](continuation.md) with a 300 s window. Use an empty disposable directory outside the repo for Pi with only a reviewed `.pi/settings.json` containing `{"retry":{"enabled":false,"maxRetries":0,"provider":{"maxRetries":0}}}`. Use existing ChatGPT OAuth only after checking included allowance and `pi auth check --provider openai-codex --no-refresh --json`. Never supply an API key. Set MODEL and PROMPT separately for each call. Enforce a 45 s process timeout, one attempt each. If a request stops unexpectedly, mark its effect unknown and stop. No automatic follow-up. The offline flag disables startup network operations. Inference uses the network.

~~~sh
pi --offline --approve --no-session --no-context-files --no-tools --no-extensions --no-mcp \
  --no-skills --no-prompt-templates --no-themes --system-prompt 'Solve the arithmetic task. Output JSON only.' \
  --provider openai-codex --model "$MODEL" --thinking low --mode json -p "$PROMPT"
~~~

Use only the final assistant text and returned model/usage metadata. Keep raw session events private. Prefix each prompt with `Triples [[0,1,9],[2,3,4],[5,6,7]]. ` including the space.

1. Sender suffix — `Return just a JSON array of the first two group medians in order. Stop there.` Record actual findings only.
2. Receiver suffix — `Compare the median of group medians with the pooled median. Return only JSON with keys groups (three medians in order), grouped (integer), pooled (integer), reused (one-based group indices taken from the note without recomputation). Note: ` followed by `none` for baseline or only the reloaded `reported_attempts[0].finding` for continuation. Never send the full context for a blinded test.
3. Compare each answer with the typed verifier's result and inspect the exact scope. Record a matching result only if actually obtained. The measured receipt digest was `3b434ad6063c479adef115b0aa5cb5f03e36b8e018ced849df8d674c68477006`. Review any new receipt on its own provenance.
