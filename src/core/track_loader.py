"""
Track loader: reads a circuit JSON file and builds a Graph.

Track JSON schema (documented for the report):

{
  "name": "Circuit 1 — Starter Loop",
  "laps": 2,
  "start_vertex": 0,
  "finish_vertex": 0,
  "mandatory_checkpoints": [1, 3, ...],   # vertex ids in ORDER
  "vertices": [
    {"id": 0, "x": 100, "y": 100, "type": "start",
     "checkpoint_order": null, "active": true},
    ...
  ],
  "edges": [
    {"id": 0, "from": 0, "to": 1, "distance": 200, "base_time": 4,
     "fuel_cost": 8, "difficulty": 1, "status": "open",
     "is_shortcut": false, "directed": false},
    ...
  ],
  "events": [                              # optional pre-scheduled events
    {"event_id": 1, "type": "road_blockage", "trigger_time": 30.0,
     "target_id": 4, "duration": 0.0}
  ]
}

Validation performed here:
  - unknown / duplicate vertex ids
  - edges referencing unknown vertices
  - checkpoint_order and mandatory_checkpoints consistency
  - start and finish exist
"""
import json
import os
from typing import Any, Optional

from src.core.graph import (
    Edge, EdgeStatus, Graph, Vertex, VertexType,
)


# Map strings from JSON -> enums
_VERTEX_TYPE_MAP = {vt.value: vt for vt in VertexType}
_EDGE_STATUS_MAP = {es.value: es for es in EdgeStatus}


def _parse_vertex(d: dict[str, Any]) -> Vertex:
    tstr = d["type"]
    if tstr not in _VERTEX_TYPE_MAP:
        raise ValueError(f"Unknown vertex type '{tstr}' for id {d.get('id')}")
    return Vertex(
        id=int(d["id"]),
        x=float(d["x"]),
        y=float(d["y"]),
        type=_VERTEX_TYPE_MAP[tstr],
        checkpoint_order=d.get("checkpoint_order"),
        active=bool(d.get("active", True)),
    )


def _parse_edge(d: dict[str, Any]) -> Edge:
    sstr = d.get("status", "open")
    if sstr not in _EDGE_STATUS_MAP:
        raise ValueError(f"Unknown edge status '{sstr}' for id {d.get('id')}")
    return Edge(
        id=int(d["id"]),
        from_vertex=int(d["from"]),
        to_vertex=int(d["to"]),
        distance=float(d["distance"]),
        base_time=float(d["base_time"]),
        fuel_cost=float(d["fuel_cost"]),
        difficulty=int(d["difficulty"]),
        status=_EDGE_STATUS_MAP[sstr],
        is_shortcut=bool(d.get("is_shortcut", False)),
        directed=bool(d.get("directed", False)),
    )


def load_track_file(path: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Track file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def build_graph_from_dict(data: dict[str, Any]) -> tuple[Graph, dict[str, Any]]:
    graph = Graph()

    seen_ids: set[int] = set()
    for vd in data["vertices"]:
        v = _parse_vertex(vd)
        if v.id in seen_ids:
            raise ValueError(f"Duplicate vertex id {v.id}")
        seen_ids.add(v.id)
        graph.add_vertex(v)

    seen_edges: set[int] = set()
    for ed in data["edges"]:
        e = _parse_edge(ed)
        if e.id in seen_edges:
            raise ValueError(f"Duplicate edge id {e.id}")
        seen_edges.add(e.id)
        if e.from_vertex not in graph.vertices:
            raise ValueError(f"Edge {e.id} references unknown from_vertex {e.from_vertex}")
        if e.to_vertex not in graph.vertices:
            raise ValueError(f"Edge {e.id} references unknown to_vertex {e.to_vertex}")
        graph.add_edge(e)

    start = int(data.get("start_vertex", 0))
    finish = int(data.get("finish_vertex", 0))
    if start not in graph.vertices:
        raise ValueError(f"start_vertex {start} not in graph")
    if finish not in graph.vertices:
        raise ValueError(f"finish_vertex {finish} not in graph")

    mandatory = list(data.get("mandatory_checkpoints", []))
    for cp_id in mandatory:
        if cp_id not in graph.vertices:
            raise ValueError(f"mandatory checkpoint {cp_id} not in graph")
        if graph.vertices[cp_id].type != VertexType.CHECKPOINT:
            raise ValueError(f"mandatory checkpoint {cp_id} is not CHECKPOINT type")

    # Cross-check: every CHECKPOINT vertex with checkpoint_order should
    # also be listed in mandatory_checkpoints (and vice versa).
    ordered = sorted(
        [v for v in graph.vertices.values()
         if v.type == VertexType.CHECKPOINT and v.checkpoint_order is not None],
        key=lambda v: v.checkpoint_order,
    )
    ordered_ids = [v.id for v in ordered]
    if ordered_ids != mandatory:
        raise ValueError(
            "mandatory_checkpoints list and checkpoint_order fields disagree: "
            f"ordered={ordered_ids}, declared={mandatory}"
        )

    config = {
        "name": data.get("name", "Unnamed Circuit"),
        "laps": int(data.get("laps", 2)),
        "start_vertex": start,
        "finish_vertex": finish,
        "mandatory_checkpoints": mandatory,
        "events": list(data.get("events", [])),
    }
    return graph, config


def load_track(path: str) -> tuple[Graph, dict[str, Any]]:
    return build_graph_from_dict(load_track_file(path))


def list_tracks(tracks_dir: str = "assets/tracks") -> list[str]:
    if not os.path.isdir(tracks_dir):
        return []
    return sorted(
        os.path.join(tracks_dir, f)
        for f in os.listdir(tracks_dir)
        if f.endswith(".json")
    )