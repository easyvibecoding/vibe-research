import json
from pathlib import Path


def median(values):
    return sorted(values)[len(values) // 2]


groups = json.loads(Path("evidence/witness.json").read_text(encoding="utf-8"))
if len(groups) != 3 or any(len(group) != 3 for group in groups):
    raise ValueError("expected three triples")
pooled = [value for group in groups for value in group]
if any(type(value) is not int for value in pooled) or len(set(pooled)) != 9:
    raise ValueError("expected nine distinct integers")
medians = [median(group) for group in groups]
if median(medians) == median(pooled):
    raise ValueError("witness does not refute equality")
print("group_medians=" + ",".join(map(str, medians)))
print(f"median_of_group_medians={median(medians)}")
print(f"pooled_median={median(pooled)}")
