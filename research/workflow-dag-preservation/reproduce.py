"""Offline, deterministic replay of one finite experiment and one weighted witness."""
from itertools import combinations
import json
from pathlib import Path


def has_path(edges, source, target):
    todo, visited = [source], {source}
    while todo:
        vertex = todo.pop()
        for tail, head in edges:
            if tail == vertex and head not in visited:
                if head == target:
                    return True
                visited.add(head)
                todo.append(head)
    return False


def reduction(edges):
    # Keep exactly the edges with no alternate path in the original DAG.
    return tuple(e for e in edges if not has_path(tuple(x for x in edges if x != e), *e))


def closure_mask(edges, n):
    # Independent Floyd–Warshall over Boolean reachability, using bitsets for rows.
    reach = [0] * n
    for tail, head in edges:
        reach[tail] |= 1 << head
    for middle in range(n):
        for source in range(n):
            if reach[source] & (1 << middle):
                reach[source] |= reach[middle]
    return tuple(reach)


def finite_check(n):
    universe = tuple(combinations(range(n), 2))
    count = 1 << len(universe)
    edge_sets = [tuple(e for i, e in enumerate(universe) if mask >> i & 1) for mask in range(count)]
    closures = [closure_mask(edges, n) for edges in edge_sets]
    pairs = 0
    for mask, edges in enumerate(edge_sets):
        sub = mask
        chosen = reduction(edges)
        best, winners = n * n, 0
        while True:
            pairs += 1
            if closures[mask] == closures[sub]:
                size = len(edge_sets[sub])
                if size < best:
                    best, winners = size, 1
                elif size == best:
                    winners += 1
            if not sub:
                break
            sub = (sub - 1) & mask
        assert set(chosen) <= set(edges)
        assert closure_mask(chosen, n) == closures[mask]
        assert len(chosen) == best and winners == 1
    return {"dags": count, "graph_subset_pairs": pairs, "vertices": n, "all_unique_minima_match": True}


def longest_from(source, nodes, edges):
    distance = {source: 0}
    for v in nodes:  # nodes are already in topological order
        if v not in distance:
            continue
        for tail, head, wait in edges:
            if tail == v:
                d = distance[v] + wait
                distance[head] = max(distance.get(head, d), d)
    return distance


def witness(data):
    nodes = data["nodes"]
    weighted = [tuple(edge) for edge in data["edges"]]
    assert nodes == ["A", "B", "C"] and {(u, v) for u, v, _ in weighted} == set(combinations(nodes, 2))
    assert len(weighted) == 3 and all(type(w) is int and w > 0 for _, _, w in weighted)
    unweighted = [(u, v) for u, v, _ in weighted]
    thin = set(reduction(tuple(unweighted)))
    retained = [e for e in weighted if e[:2] in thin]
    idx = {v: i for i, v in enumerate(nodes)}
    same = closure_mask([(idx[u], idx[v]) for u, v in unweighted], len(nodes)) == closure_mask(
        [(idx[u], idx[v]) for u, v in thin], len(nodes))
    before = longest_from("A", nodes, weighted)["C"]
    after = longest_from("A", nodes, retained)["C"]
    assert same and before == 5 and after == 2
    return {"same_reachability": same, "removed": [e for e in weighted if e[:2] not in thin],
            "longest_a_to_c_before": before, "longest_a_to_c_after": after}


if __name__ == "__main__":
    data = json.loads(Path("evidence/input.json").read_text())
    assert data["finite_n"] == 5
    print(json.dumps({"finite": finite_check(data["finite_n"]), "weighted": witness(data)}, indent=2, sort_keys=True))
