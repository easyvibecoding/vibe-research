"""Blinded offline exercise. Give only prompt stdout to a candidate."""
import argparse
from fractions import Fraction
from itertools import combinations
import json
from math import isqrt
from pathlib import Path

COMMON = (("24/25", "10296/15625"), ("527/625", "164833/390625"))
CASES = {"A": COMMON + (("24/25", "1476984/9765625"),),
         "B": COMMON + (("24/25", "24/25"),)}
PROMPT = """For each case, five unit vectors u,v,w1,w2,w3 must lie in R^2.
Each row i fixes (u.wi,v.wi). Other products are free. Return JSON keyed
by case. For each, give paths (three lists of all possible u.v values as
reduced fraction strings in increasing order), pairwise (does every pair
of lists intersect?) and feasible (is there a simultaneous completion?).
Use JSON booleans. Return no other fields."""


def endpoints(row):
    a, b = map(Fraction, row)
    square = (1 - a*a) * (1 - b*b)
    radius = Fraction(isqrt(square.numerator), isqrt(square.denominator))
    if radius**2 != square:
        raise ValueError("this fixture requires rational radicals")
    return {a*b - radius, a*b + radius}


def exact(rows):
    sets = list(map(endpoints, rows))
    return {"paths": [list(map(str, sorted(values))) for values in sets],
            "pairwise": all(left & right for left, right in combinations(sets, 2)),
            "feasible": bool(set.intersection(*sets))}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prompt", "key", "grade"])
    parser.add_argument("answer", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action == "prompt":
        print(PROMPT, json.dumps(CASES), sep="\n")
    else:
        key = {case: exact(rows) for case, rows in CASES.items()}
        if args.action == "key":
            print(json.dumps(key, indent=2))
        else:
            if not args.answer or args.answer.stat().st_size > 8192:
                parser.error("supply a small answer file")
            answer = json.loads(args.answer.read_text(encoding="utf-8"), object_pairs_hook=unique)
            if json.dumps(answer, sort_keys=True) != json.dumps(key, sort_keys=True):
                parser.error("incomplete or incorrect certificate")
            print("Exact match for both fixtures only")
