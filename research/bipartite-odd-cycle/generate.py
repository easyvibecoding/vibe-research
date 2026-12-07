"""Author-side breadth-first certificate construction; only for inspected local inputs."""

from collections import deque
import json
from pathlib import Path


def construct(n, edges):
    neighbors = [[] for _ in range(n)]
    for u, v in edges:
        neighbors[u].append(v)
        neighbors[v].append(u)
    for row in neighbors:
        row.sort()
    color, parent = [None] * n, [None] * n
    for root in range(n):
        if color[root] is not None:
            continue
        color[root] = 0
        queue = deque([root])
        while queue:
            u = queue.popleft()
            for v in neighbors[u]:
                if color[v] is None:
                    color[v] = 1 - color[u]
                    parent[v] = u
                    queue.append(v)
                elif color[u] == color[v]:
                    left, index = [], {}
                    while u is not None:
                        index[u] = len(left)
                        left.append(u)
                        u = parent[u]
                    right = []
                    while v not in index:
                        right.append(v)
                        v = parent[v]
                    return {"kind": "odd-cycle", "data": left[:index[v] + 1] + right[::-1]}
    return {"kind": "coloring", "data": color}


if __name__ == "__main__":
    data = json.loads((Path(__file__).parent / "evidence/fixtures.json").read_text())
    result = {name: construct(g["vertices"], g["edges"]) for name, g in data["graphs"].items()}
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
