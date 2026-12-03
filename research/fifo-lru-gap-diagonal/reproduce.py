"""Bounded exact search for the paging gap d=k. No external inputs."""

import json


def update(order, page, k, refresh):
    if page in order:
        if refresh:
            order = tuple(p for p in order if p != page) + (page,)
        return order, 0
    return (order + (page,))[-k:], 1


def normalized(fifo, lru):
    index = {page: n for n, page in enumerate(dict.fromkeys(fifo + lru))}
    return tuple(index[p] for p in fifo), tuple(index[p] for p in lru)


def exact_depths(k):
    # For each resident state retain its largest gap at the current exact depth.
    frontier = {((), ()): 0}
    depths = []
    for n in range(2 * k + 4):
        depths.append({"length": n, "max_gap": max(frontier.values()), "states": len(frontier)})
        if n == 2 * k + 3:
            break
        following = {}
        for (fifo, lru), gap in frontier.items():
            # Contiguous live labels plus one representative for all absent pages.
            for page in range(len(set(fifo + lru)) + 1):
                f, fm = update(fifo, page, k, False)
                l, lm = update(lru, page, k, True)
                state = normalized(f, l)
                new_gap = gap + lm - fm
                if state not in following or new_gap > following[state]:
                    following[state] = new_gap
        frontier = following
    return {"capacity": k, "depths": depths,
            "first_length": next((row["length"] for row in depths if row["max_gap"] >= k), None)}


def counts(trace, k):
    totals = []
    for refresh in (False, True):
        order = ()
        total = 0
        for page in trace:
            order, miss = update(order, page, k, refresh)
            total += miss
        totals.append(total)
    return tuple(totals)


def witness(k):
    # 0,...,k-1 are a1,...,ak. k and k+1 are the fresh x and y.
    trace = (*range(k), 0, k, *range(1, k), k + 1, k)
    f, l = counts(trace, k)
    return {"capacity": k, "length": len(trace), "fifo": f, "lru": l, "trace": trace}


if __name__ == "__main__":
    print(json.dumps({"exact_search": [exact_depths(k) for k in range(2, 7)],
                      "witnesses": [witness(k) for k in range(2, 21)]},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
