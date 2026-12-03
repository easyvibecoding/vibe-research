from itertools import product
import json
from pathlib import Path


def full_window(text, pattern):
    matches = comparisons = 0
    for start in range(len(text) - len(pattern) + 1):
        equal = True
        for offset, char in enumerate(pattern):
            comparisons += 1
            if text[start + offset] != char:
                equal = False
        matches += int(equal)
    return matches, comparisons


def prefix_break(text, pattern):
    matches = comparisons = 0
    for start in range(len(text) - len(pattern) + 1):
        for offset, char in enumerate(pattern):
            comparisons += 1
            if text[start + offset] != char:
                break
        else:
            matches += 1
    return matches, comparisons


data = json.loads(Path("evidence/domain.json").read_text(encoding="utf-8"))
alphabet, limit, pattern = data["alphabet"], data["max_length"], data["pattern"]
strings = windows = occurrences = baseline = early = 0
for size in range(limit + 1):
    for chars in product(alphabet, repeat=size):
        text = "".join(chars)
        spans = range(len(text) - len(pattern) + 1)
        hits, full_count = full_window(text, pattern)
        quicker_hits, prefix_count = prefix_break(text, pattern)
        if hits != quicker_hits or hits != sum(text.startswith(pattern, i) for i in spans):
            raise ValueError(f"match count disagreement on {text!r}")
        strings += 1
        windows += len(spans)
        occurrences += hits
        baseline += full_count
        early += prefix_count

no_savings = alphabet[0] * limit
_, full_count = full_window(no_savings, pattern)
_, prefix_count = prefix_break(no_savings, pattern)
print(f"strings={strings} windows={windows} occurrences={occurrences}")
print(f"baseline_comparisons={baseline} early_exit_comparisons={early}")
print(f"no_savings_input={no_savings} baseline={full_count} early_exit={prefix_count}")
