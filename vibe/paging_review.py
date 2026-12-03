"""Independent paging counter and relabeling enumerator for typed receipts."""

from . import paging


def odometer(length):
    word = [0] * length
    while True:
        yield tuple(word)
        for i in range(length - 1, 0, -1):
            ceiling = max(word[:i]) + 1
            if word[i] < ceiling:
                word[i] += 1
                word[i + 1:] = [0] * (length - i - 1)
                break
        else:
            return


def timestamp_misses(word, capacity):
    counts = []
    for refresh in (False, True):
        ages = {}
        faults = 0
        for t, page in enumerate(word):
            if page in ages:
                if refresh:
                    ages[page] = t
            else:
                faults += 1
                if len(ages) == capacity:
                    del ages[min(ages, key=ages.get)]
                ages[page] = t
        counts.append(faults)
    return tuple(counts)


def check(payload, expected):
    request = paging.read_request(payload)
    result = paging.enumerate_shortest(request, odometer, timestamp_misses)
    paging.insist(paging.encode(result) == expected, "independent paging calculation disagrees with pinned output")
    return {"coverage": "finite-paging-enumeration", "max_capacity": request["max_capacity"],
            "max_length": request["max_length"], "canonical_traces": result["total_patterns"],
            "shortest": [{"capacity": r["capacity"], "length": r["shortest_length"], "count": len(r["winners"])}
                         for r in result["cases"]]}
