"""Kelompokkan file yang saling mirip (connected components di atas threshold)."""


def find_groups(n: int, edges: list[tuple[int, int]]) -> list[list[int]]:
    parent = list(range(n))

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        parent[root(a)] = root(b)

    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(root(i), []).append(i)
    multi = [sorted(g) for g in groups.values() if len(g) > 1]
    return sorted(multi, key=lambda g: (-len(g), g[0]))
