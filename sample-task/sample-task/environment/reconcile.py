"""
reconcile.py

Library used to audit the cavern-challenge leaderboard. It replays a CSV
ledger of player actions against the *live* (running) Flask API and emits
one deterministic Graphviz DOT report per session, so a human reviewer can
visually spot illegal runs (locked-door traversals, negative-cost item
purchases, duplicate treasure scoring).

You must implement `generate_dot_reports`. See instruction.md for the
exact ledger format, API contract, and required DOT output format.
"""

import csv
import os


def generate_dot_reports(ledger_path: str, api_base_url: str, output_dir: str) -> None:
    """
    Read the ledger CSV at `ledger_path`, replay every row against the
    running API at `api_base_url`, and write one `<session_id>.dot` file
    per session into `output_dir`.

    See instruction.md for the required DOT format and semantics.
    """
    raise NotImplementedError("implement ledger reconciliation + DOT report generation")
