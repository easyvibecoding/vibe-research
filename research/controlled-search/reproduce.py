import json
from pathlib import Path
import random


fixture = json.loads(Path("evidence/fixture.json").read_text(encoding="utf-8"))


def match(text, pattern, break_early):
    found, comparisons = 0, 0
    for start in range(len(text) - len(pattern) + 1):
        equal = True
        for offset, char in enumerate(pattern):
            comparisons += 1
            if text[start + offset] != char:
                equal = False
                if break_early:
                    break
        found += int(equal)
    return found, comparisons


rows = []
for case in fixture["cases"]:
    seed = case["seed"]
    rng = random.Random(seed)
    text = "".join("a" if rng.random() < 0.5 else "b" for _ in range(fixture["length"]))
    if text != case["text"]:
        raise ValueError(f"fixture mismatch for seed {seed}")
    matches, baseline = match(text, fixture["pattern"], False)
    candidate_matches, candidate = match(text, fixture["pattern"], True)
    if matches != candidate_matches:
        raise ValueError(f"candidate disagrees with baseline for seed {seed}")
    rows.append({"seed": seed, "matches": matches, "baseline": baseline, "candidate": candidate})
print(json.dumps(rows, indent=2))
