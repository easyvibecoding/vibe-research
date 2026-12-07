"""Independent offline verifier. No import of the certificate generator."""

from itertools import combinations, permutations
import json
from pathlib import Path


def graph(value):
    if not isinstance(value, dict) or set(value) != {"vertices", "edges"}:
        raise ValueError("expected a vertex count and an edge list")
    n, edges = value["vertices"], value["edges"]
    if type(n) is not int or not 0 <= n <= 32 or not isinstance(edges, list):
        raise ValueError("expected 0 to 32 vertices and an edge list")
    actual = set()
    for edge in edges:
        if (not isinstance(edge, list) or len(edge) != 2
                or not all(type(u) is int and 0 <= u < n for u in edge)):
            raise ValueError("invalid edge endpoints")
        pair = tuple(sorted(edge))
        if pair[0] == pair[1] or pair in actual:
            raise ValueError("not a finite simple graph: loop or repeated edge")
        actual.add(pair)
    return n, actual


def valid(n, edges, cert):
    if not isinstance(cert, dict) or set(cert) != {"kind", "data"}:
        return False
    kind, values = cert["kind"], cert["data"]
    if not isinstance(values, list) or not all(type(n) is int for n in values):
        return False
    if kind == "coloring":
        return len(values) == n and all(c in (0, 1) for c in values) and all(values[u] != values[v] for u, v in edges)
    if kind == "odd-cycle":
        return (len(values) >= 3 and len(values) % 2 == 1 and len(set(values)) == len(values)
                and all(0 <= v < n for v in values)
                and all(tuple(sorted((u, v))) in edges for u, v in zip(values, values[1:] + values[:1])))
    return False


def census(n):
    links = {pair: 1 << index for index, pair in enumerate(combinations(range(n), 2))}
    cuts = [sum(bit for (u, v), bit in links.items() if (color >> u ^ color >> v) & 1)
            for color in range(1 << n)]
    odds = []
    for k in range(3, n + 1, 2):
        for first, *rest in combinations(range(n), k):
            for tail in permutations(rest):
                if tail[0] < tail[-1]:
                    cycle = (first, *tail, first)
                    odds.append(sum(links[tuple(sorted(edge))] for edge in zip(cycle, cycle[1:])))
    total = 1 << len(links)
    bip = 0
    for edge_mask in range(total):
        proper_cut = any(edge_mask & ~cut == 0 for cut in cuts)
        odd_cycle = any(edge_mask & cycle == cycle for cycle in odds)
        if proper_cut == odd_cycle:
            raise ValueError(f"finite disagreement at n={n}, edge_mask={edge_mask}")
        bip += proper_cut
    return {"n": n, "graphs": total, "bipartite": bip, "with_odd_cycle": total - bip}


def audit(fixtures, certs):
    cases = {name: graph(value) for name, value in fixtures["graphs"].items()}
    if not isinstance(certs, dict) or set(cases) != set(certs):
        raise ValueError("certificate cases do not match the graph cases")
    for name, cert in certs.items():
        if not valid(*cases[name], cert):
            raise ValueError(f"invalid certificate for {name}")
    bad = fixtures["invalid"]
    for row in bad:
        if valid(*cases[row["case"]], row["certificate"]):
            raise ValueError(f"invalid fixture was accepted: {row['name']}")
    return {"checked": {name: cert["kind"] for name, cert in certs.items()},
            "invalid_rejected": sorted(row["name"] for row in bad),
            "finite_census": [census(n) for n in range(6)]}


if __name__ == "__main__":
    evidence = Path(__file__).parent / "evidence"
    result = audit(json.loads((evidence / "fixtures.json").read_text()),
                   json.loads((evidence / "certificates.json").read_text()))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
