"""Small local StateGraph implementation compatible with this project."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Hashable


END = "__END__"


@dataclass
class _ConditionalEdge:
    router: Callable[[Dict[str, Any]], Hashable]
    mapping: Dict[Hashable, str]


class _CompiledGraph:
    def __init__(
        self,
        nodes: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any] | None]],
        entry_point: str,
        edges: Dict[str, str],
        conditional_edges: Dict[str, _ConditionalEdge],
    ) -> None:
        self._nodes = nodes
        self._entry_point = entry_point
        self._edges = edges
        self._conditional_edges = conditional_edges

    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        current_state = dict(state)
        current_node = self._entry_point

        while current_node != END:
            node = self._nodes[current_node]
            update = node(current_state) or {}
            current_state.update(update)

            if current_node in self._conditional_edges:
                conditional = self._conditional_edges[current_node]
                route_key = conditional.router(current_state)
                current_node = conditional.mapping[route_key]
            elif current_node in self._edges:
                current_node = self._edges[current_node]
            else:
                current_node = END

        return current_state


class StateGraph:
    def __init__(self, _state_type: Any) -> None:
        self._nodes: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any] | None]] = {}
        self._entry_point: str | None = None
        self._edges: Dict[str, str] = {}
        self._conditional_edges: Dict[str, _ConditionalEdge] = {}

    def add_node(self, name: str, fn: Callable[[Dict[str, Any]], Dict[str, Any] | None]) -> None:
        self._nodes[name] = fn

    def set_entry_point(self, name: str) -> None:
        self._entry_point = name

    def add_edge(self, start: str, end: str) -> None:
        self._edges[start] = end

    def add_conditional_edges(
        self,
        start: str,
        router: Callable[[Dict[str, Any]], Hashable],
        mapping: Dict[Hashable, str],
    ) -> None:
        self._conditional_edges[start] = _ConditionalEdge(router=router, mapping=mapping)

    def compile(self) -> _CompiledGraph:
        if self._entry_point is None:
            raise ValueError("Entry point must be set before compiling the graph.")
        return _CompiledGraph(
            nodes=self._nodes,
            entry_point=self._entry_point,
            edges=self._edges,
            conditional_edges=self._conditional_edges,
        )
