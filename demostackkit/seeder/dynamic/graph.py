"""Dependency graph planning with strongly connected component grouping."""

from __future__ import annotations

from dataclasses import dataclass

from demostackkit.seeder.dynamic.dependency import Dependency


@dataclass(frozen=True)
class DependencyPlan:
    ordered_groups: tuple[tuple[str, ...], ...]
    edges: tuple[Dependency, ...]
    roots: tuple[str, ...]

    @property
    def doctypes(self) -> tuple[str, ...]:
        return tuple(name for group in self.ordered_groups for name in group)

    @property
    def cyclic_groups(self) -> tuple[tuple[str, ...], ...]:
        return tuple(group for group in self.ordered_groups if len(group) > 1)


class DependencyPlanner:
    """Condense cycles and emit dependency groups before their dependants."""

    def build(self, roots: list[str], edges: list[Dependency]) -> DependencyPlan:
        nodes = set(roots)
        for edge in edges:
            nodes.update((edge.source, edge.target))
        adjacency = {node: set() for node in nodes}
        for edge in edges:
            adjacency[edge.target].add(edge.source)
        index = 0
        stack: list[str] = []
        on_stack: set[str] = set()
        indices: dict[str, int] = {}
        low: dict[str, int] = {}
        components: list[tuple[str, ...]] = []

        def visit(node: str) -> None:
            nonlocal index
            indices[node] = low[node] = index
            index += 1
            stack.append(node)
            on_stack.add(node)
            for nxt in sorted(adjacency[node]):
                if nxt not in indices:
                    visit(nxt)
                    low[node] = min(low[node], low[nxt])
                elif nxt in on_stack:
                    low[node] = min(low[node], indices[nxt])
            if low[node] == indices[node]:
                component: list[str] = []
                while True:
                    item = stack.pop()
                    on_stack.remove(item)
                    component.append(item)
                    if item == node:
                        break
                components.append(tuple(sorted(component)))

        for node in sorted(nodes):
            if node not in indices:
                visit(node)
        component_of = {node: i for i, comp in enumerate(components) for node in comp}
        dag = {i: set() for i in range(len(components))}
        indegree = {i: 0 for i in range(len(components))}
        for source, targets in adjacency.items():
            for target in targets:
                a, b = component_of[source], component_of[target]
                if a != b and b not in dag[a]:
                    dag[a].add(b)
                    indegree[b] += 1
        ready = sorted(i for i, degree in indegree.items() if degree == 0)
        ordered: list[tuple[str, ...]] = []
        while ready:
            current = ready.pop(0)
            ordered.append(components[current])
            for nxt in sorted(dag[current], key=lambda i: components[i]):
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    ready.append(nxt)
                    ready.sort(key=lambda i: components[i])
        return DependencyPlan(tuple(ordered), tuple(edges), tuple(dict.fromkeys(roots)))
