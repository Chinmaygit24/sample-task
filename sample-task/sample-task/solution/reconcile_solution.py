"""
reconcile.py (solution)

Replays a CSV ledger of player actions against the live Flask API and
emits one deterministic Graphviz DOT report per session.
"""

import csv
import os

import requests


def generate_dot_reports(ledger_path: str, api_base_url: str, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)

    rooms_resp = requests.get(f"{api_base_url}/rooms")
    rooms_resp.raise_for_status()
    room_map = rooms_resp.json()

    sessions = {}
    order = []
    with open(ledger_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row["session_id"]
            if sid not in sessions:
                sessions[sid] = []
                order.append(sid)
            sessions[sid].append(row)

    for sid in order:
        rows = sorted(sessions[sid], key=lambda r: int(r["turn"]))

        room_nodes = ["entrance"]
        note_nodes = []
        edges = []

        for row in rows:
            turn = row["turn"]
            action = row["action"]

            before_state = requests.get(f"{api_base_url}/state", params={"session_id": sid}).json()
            before_room = before_state["room"]

            if action == "move":
                direction = row["direction"]
                resp = requests.post(
                    f"{api_base_url}/move",
                    json={"session_id": sid, "direction": direction},
                )
                accepted = resp.status_code == 200
                target = room_map.get(before_room, {}).get("exits", {}).get(direction, before_room)
                if target not in room_nodes:
                    room_nodes.append(target)
                edges.append(
                    (before_room, target, direction, "green" if accepted else "red",
                     "solid" if accepted else "dashed")
                )

            elif action == "buy":
                item = row["item"]
                resp = requests.post(
                    f"{api_base_url}/buy",
                    json={"session_id": sid, "item": item},
                )
                accepted = resp.status_code == 200
                node_id = f"t{turn}_buy"
                note_nodes.append((node_id, f"buy: {item}"))
                edges.append(
                    (before_room, node_id, "buy", "green" if accepted else "red",
                     "solid" if accepted else "dashed")
                )

            elif action == "score":
                treasure = row["treasure"]
                resp = requests.post(
                    f"{api_base_url}/score",
                    json={"session_id": sid, "treasure": treasure},
                )
                accepted = resp.status_code == 200
                node_id = f"t{turn}_score"
                note_nodes.append((node_id, f"score: {treasure}"))
                edges.append(
                    (before_room, node_id, "score", "green" if accepted else "red",
                     "solid" if accepted else "dashed")
                )

            else:
                raise ValueError(f"unknown action in ledger: {action!r}")

        lines = [f"digraph {sid} {{", "  rankdir=LR;"]
        for r in room_nodes:
            lines.append(f'  "{r}" [shape=ellipse];')
        for node_id, label in note_nodes:
            lines.append(f'  "{node_id}" [shape=box, label="{label}"];')
        for src, dst, label, color, style in edges:
            lines.append(f'  "{src}" -> "{dst}" [label="{label}", color={color}, style={style}];')
        lines.append("}")

        out_path = os.path.join(output_dir, f"{sid}.dot")
        with open(out_path, "w") as f:
            f.write("\n".join(lines) + "\n")
