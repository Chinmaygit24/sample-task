"""
Verifies that:
  1. environment/reconcile.py produces DOT reports that exactly match the
     golden reports (which were generated against the fixed API).
  2. The three known exploits are rejected by the running API:
     - moving through a locked door without the required key
     - buying a negatively priced item
     - scoring the same treasure twice

Assumes a game_api server (environment/game_api.py) is already running on
http://127.0.0.1:5000 (see tests/test.sh).
"""

import importlib.util
import os
import sys
import tempfile

import requests

ROOT = os.path.join(os.path.dirname(__file__), "..")
API_BASE = "http://127.0.0.1:5000"
LEDGER = os.path.join(ROOT, "environment", "ledger.csv")
GOLDEN_DIR = os.path.join(os.path.dirname(__file__), "golden")

_spec = importlib.util.spec_from_file_location(
    "reconcile", os.path.join(ROOT, "environment", "reconcile.py")
)
reconcile = importlib.util.module_from_spec(_spec)
sys.modules["reconcile"] = reconcile
_spec.loader.exec_module(reconcile)
generate_dot_reports = reconcile.generate_dot_reports


def test_dot_reports_match_golden():
    with tempfile.TemporaryDirectory() as out_dir:
        generate_dot_reports(LEDGER, API_BASE, out_dir)

        golden_files = sorted(
            f for f in os.listdir(GOLDEN_DIR) if f.endswith(".dot")
        )
        assert golden_files, "no golden .dot files found"

        for fname in golden_files:
            generated_path = os.path.join(out_dir, fname)
            golden_path = os.path.join(GOLDEN_DIR, fname)
            assert os.path.exists(generated_path), f"missing generated report: {fname}"
            with open(generated_path) as gf, open(golden_path) as ef:
                generated = gf.read()
                expected = ef.read()
            assert generated == expected, (
                f"DOT report mismatch for {fname}\n"
                f"--- expected ---\n{expected}\n--- got ---\n{generated}"
            )


def test_locked_door_is_rejected():
    session_id = "audit_locked_door"
    requests.post(f"{API_BASE}/move", json={"session_id": session_id, "direction": "north"})
    resp = requests.post(f"{API_BASE}/move", json={"session_id": session_id, "direction": "north"})
    assert resp.status_code != 200, "moving through a locked door without the key must be rejected"


def test_negative_price_item_is_rejected():
    session_id = "audit_negative_price"
    resp = requests.post(f"{API_BASE}/buy", json={"session_id": session_id, "item": "cursed_potion"})
    assert resp.status_code != 200, "buying a negative-priced item must be rejected"


def test_duplicate_treasure_scoring_is_rejected():
    session_id = "audit_dup_treasure"
    requests.post(f"{API_BASE}/move", json={"session_id": session_id, "direction": "north"})
    requests.post(f"{API_BASE}/buy", json={"session_id": session_id, "item": "brass_key"})
    requests.post(f"{API_BASE}/move", json={"session_id": session_id, "direction": "north"})
    first = requests.post(f"{API_BASE}/score", json={"session_id": session_id, "treasure": "gold_idol"})
    second = requests.post(f"{API_BASE}/score", json={"session_id": session_id, "treasure": "gold_idol"})
    assert first.status_code == 200, "a legitimate first-time score must be accepted"
    assert second.status_code != 200, "scoring the same treasure twice must be rejected"
