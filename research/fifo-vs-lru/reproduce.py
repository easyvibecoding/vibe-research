from pathlib import Path

requests = Path("evidence/witness.txt").read_text().strip()
assert 0 < len(requests) <= 6 and set(requests) <= set("ABC")

def trace(lru):
    cache = []
    outcomes = []
    for item in requests:
        if item in cache:
            outcomes.append("H")
            if lru:
                cache.remove(item)
                cache.append(item)
        else:
            outcomes.append("M")
            if len(cache) == 2:
                cache.pop(0)
            cache.append(item)
    return "".join(outcomes)

fifo, lru = trace(False), trace(True)
assert fifo.count("M") < lru.count("M")
print(f"Requests: {requests}")
for policy, outcomes in (("FIFO", fifo), ("LRU", lru)):
    print(f"{policy}: {outcomes} ({outcomes.count('M')} misses)")
