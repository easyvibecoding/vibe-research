"""Exact bounded paging counts; this locally authored program takes no inputs."""

import json


def patterns(length, word=(), largest=-1):
    if length == 0:
        yield word
    else:
        for label in range(largest + 2):
            yield from patterns(length - 1, word + (label,), max(largest, label))


def misses(word, capacity, refresh):
    last = {}
    count = 0
    for time, page in enumerate(word):
        if page in last:
            if refresh:
                last[page] = time
        else:
            count += 1
            if len(last) == capacity:
                del last[min(last, key=last.get)]
            last[page] = time
    return count


def search():
    cases = []
    for k in range(1, 6):
        for length in range(10):
            best, checked, witness = -length - 1, 0, None
            for trace in patterns(length):
                fifo, lru = (misses(trace, k, refresh) for refresh in (False, True))
                checked += 1
                if lru - fifo > best:
                    best = lru - fifo
                    witness = {"trace": "".join(chr(65 + page) for page in trace), "fifo": fifo, "lru": lru}
            cases.append({"capacity": k, "length": length, "checked": checked, "maximum_gap": best, "first": witness})
    boundary = tuple(ord(letter) - 65 for letter in "ABACBAC")
    return {"cases": cases, "total": sum(row["checked"] for row in cases),
            "boundary": {"trace": "ABACBAC", "fifo": misses(boundary, 2, False), "lru": misses(boundary, 2, True)}}


if __name__ == "__main__":
    print(json.dumps(search(), sort_keys=True, indent=2, allow_nan=False))
