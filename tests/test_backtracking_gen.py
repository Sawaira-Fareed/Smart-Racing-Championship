"""
Unit tests for backtracking procedural track generator (Section 5.4).
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms import backtracking_gen as bgen
from src.core.graph import VertexType
from src.core.track_loader import build_graph_from_dict
from src.utils.validators import validate_graph


# ---------------------------------------------------------------------
def test_generated_track_has_10_checkpoints_and_2_shortcuts():
    cfg = bgen.GenConfig(n_vertices=20, n_checkpoints=10, n_shortcuts=2, seed=42)
    data = bgen.generate_track(cfg)

    assert len(data["mandatory_checkpoints"]) == 10
    cp_verts = [v for v in data["vertices"] if v["type"] == VertexType.CHECKPOINT.value]
    assert len(cp_verts) == 10
    sc_edges = [e for e in data["edges"] if e.get("is_shortcut")]
    assert len(sc_edges) >= 2


# ---------------------------------------------------------------------
def test_generated_track_passes_validator():
    cfg = bgen.GenConfig(n_vertices=20, n_checkpoints=10, n_shortcuts=2, seed=7)
    data = bgen.generate_track(cfg)
    g, _ = build_graph_from_dict(data)

    report = validate_graph(g)
    assert report.passed is True, f"Validation failed: {report.errors}"


# ---------------------------------------------------------------------
def test_rejected_candidates_logged_with_reason():
    # High spacing triggers placement pruning rejections logged with reasons
    cfg_prune = bgen.GenConfig(n_vertices=20, n_checkpoints=10, spacing_cp=300.0, seed=1)
    bgen.generate_track(cfg_prune)
    assert len(bgen.LAST_GEN_REPORT.rejected_placements) > 0
    for reason, vid in bgen.LAST_GEN_REPORT.rejected_placements:
        assert isinstance(reason, str) and len(reason) > 0
        assert isinstance(vid, int)

    # Impossible vertex count (< n_checkpoints) forces candidate rejections on each attempt
    cfg_fail = bgen.GenConfig(n_vertices=8, n_checkpoints=10, seed=1)
    with pytest.raises(RuntimeError):
        bgen.generate_track(cfg_fail)

    report = bgen.LAST_GEN_REPORT
    assert report.succeeded is False
    assert len(report.rejected_candidates) > 0
    for attempt_num, reasons in report.rejected_candidates:
        assert attempt_num >= 1
        assert isinstance(reasons, list) and len(reasons) > 0


# ---------------------------------------------------------------------
def test_generator_retry_limit_respected():
    cfg = bgen.GenConfig(n_vertices=8, n_checkpoints=10, seed=99)
    with pytest.raises(RuntimeError):
        bgen.generate_track(cfg)

    report = bgen.LAST_GEN_REPORT
    assert report.attempts == bgen.MAX_ATTEMPTS
    assert len(report.rejected_candidates) == bgen.MAX_ATTEMPTS
