"""Bounded paging experiment. Request bytes describe numbers, never executable code."""

import json
import time


SCHEMA = 1
MAX_REQUEST_BYTES = 4096
MAX_RESULT_BYTES = 65536
MAX_LENGTH = 9
MAX_CAPACITY = 6
MAX_PATTERNS = 160_000
MAX_WINNERS = 1024
SECONDS = 4.0


def insist(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        insist(key not in result, f"duplicate paging key: {key}")
        result[key] = value
    return result


def read_request(payload):
    insist(len(payload) <= MAX_REQUEST_BYTES, "paging request exceeds the byte limit")
    try:
        config = json.loads(payload.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("paging request must be one bounded UTF-8 JSON object") from exc
    insist(isinstance(config, dict) and set(config) == {"schema_version", "max_capacity", "max_length"},
           "paging request has unexpected fields or is not an object")
    for name, lo, hi in (("schema_version", SCHEMA, SCHEMA), ("max_capacity", 1, MAX_CAPACITY),
                         ("max_length", 0, MAX_LENGTH)):
        value = config[name]
        insist(type(value) is int and lo <= value <= hi, f"paging {name} must be an integer in {lo}–{hi}")
    return config


def patterns(length):
    """Restricted-growth strings: label pages by order of first occurrence."""
    word = [0] * length

    def expand(index, largest):
        if index == length:
            yield tuple(word)
        else:
            for label in range(largest + 2):
                word[index] = label
                yield from expand(index + 1, max(largest, label))

    yield from expand(0, -1)


def queue_misses(word, capacity):
    fifo, lru = [], []
    f = l = 0
    for page in word:
        if page not in fifo:
            f += 1
            if len(fifo) == capacity:
                fifo.pop(0)
            fifo.append(page)
        if page in lru:
            lru.remove(page)
        else:
            l += 1
            if len(lru) == capacity:
                lru.pop(0)
        lru.append(page)
    return f, l


def enumerate_shortest(request, words=patterns, misses=queue_misses, *, clock=time.monotonic):
    deadline = clock() + SECONDS
    rows = []
    total = total_winners = 0
    for capacity in range(1, request["max_capacity"] + 1):
        visited = 0
        for length in range(request["max_length"] + 1):
            winners = []
            for word in words(length):
                total += 1
                visited += 1
                insist(total <= MAX_PATTERNS and clock() <= deadline, "paging computation budget exhausted")
                f, l = misses(word, capacity)
                if f < l:
                    total_winners += 1
                    insist(total_winners <= MAX_WINNERS, "paging result exceeds the witness limit")
                    winners.append({"word": list(word), "fifo": f, "lru": l})
            if winners:
                break
        rows.append({"capacity": capacity, "checked_patterns": visited, "searched_through": length,
                     "shortest_length": length if winners else None, "winners": winners})
    return {"schema_version": SCHEMA, "max_length": request["max_length"],
            "cases": rows, "total_patterns": total}


def encode(result):
    raw = json.dumps(result, sort_keys=True, indent=2, allow_nan=False).encode("ascii") + b"\n"
    insist(len(raw) <= MAX_RESULT_BYTES, "paging result exceeds the byte limit")
    return raw


def run(payload):
    return encode(enumerate_shortest(read_request(payload)))
