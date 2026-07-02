# Audit and Fix a Flask Text Adventure with Graphviz Reporting

## Background

`environment/game_api.py` is a small Flask API for a text-adventure game
called the **Cavern Challenge**. Players move between rooms, buy items
from a shop, and score treasures. A leaderboard built on top of this API
is now full of "perfect" runs that are obviously impossible — players are
walking through locked doors and gaining gold from items that should cost
them gold.

Separately, `environment/ledger.csv` is a turn-by-turn log of two real
player sessions (`s1`, a legitimate run, and `s2`, a suspicious run). You
need to build a reconciliation tool that replays this ledger against the
live API and produces a Graphviz DOT report per session, so a reviewer
can visually audit any run.

## Part 1 — Fix the API (`environment/game_api.py`)

There are exactly three validation bugs. You must fix all three without
changing any other behavior or endpoint shape:

1. **Locked doors are never checked.** `hall` has a `locked_exits` map
   (`{"north": "brass_key"}`). `POST /move` currently lets a player move
   through a locked exit even if `"brass_key"` is not in their inventory.
   Fix it so that attempting to move through a locked exit without the
   required item returns a `4xx` response (do not update `session["room"]`).

2. **Negative-priced items are never rejected.** The shop catalog contains
   `"cursed_potion": -50`. Buying it currently *increases* the player's
   gold because the code blindly does `gold -= price`. `POST /buy` must
   reject any item whose catalog price is negative with a `4xx` response,
   and must not add it to the player's inventory or change their gold.

3. **Treasures can be scored more than once.** `POST /score` currently has
   no check against `session["scored_treasures"]`, so submitting the same
   treasure repeatedly keeps adding to the score. Fix it so scoring an
   already-scored treasure returns a `4xx` response and does not change
   the score.

Do not change: the room map, the shop catalog, the `/rooms` and `/state`
endpoints, the JSON response shapes on success, or the in-memory session
model (`SESSIONS` keyed by `session_id`).

## Part 2 — Implement the reconciler (`environment/reconcile.py`)

Implement:

```python
def generate_dot_reports(ledger_path: str, api_base_url: str, output_dir: str) -> None:
    ...
```

Behavior required:

- Read the CSV at `ledger_path`. Columns: `session_id, turn, action,
  direction, item, treasure`. `action` is one of `move`, `buy`, `score`;
  only the columns relevant to that action are populated for a given row.
- Group rows by `session_id`, preserving/sorting by `turn` (ascending,
  integer order) within each session.
- For each session, **replay every row in turn order against the live API**
  at `api_base_url` (a fresh call to the real endpoint — do not simulate
  the API yourself):
  - `move` → `POST /move` with `{"session_id", "direction"}`
  - `buy` → `POST /buy` with `{"session_id", "item"}`
  - `score` → `POST /score` with `{"session_id", "treasure"}`
  - Before each row, fetch the session's current room via
    `GET /state?session_id=...` — this is the edge's source room.
  - A row is "accepted" if the API responds with HTTP 200, otherwise it is
    "rejected".
- Write one file per session to `<output_dir>/<session_id>.dot` containing
  a Graphviz `digraph` with this **exact** structure and ordering:
  - `digraph <session_id> {` then `  rankdir=LR;`
  - One line per **room** node, in the order first encountered starting
    with `"entrance"`:
    `  "<room>" [shape=ellipse];`
  - One line per **buy/score** note node, in turn order, using node id
    `t<turn>_buy` or `t<turn>_score` and label `"buy: <item>"` or
    `"score: <treasure>"`:
    `  "<node_id>" [shape=box, label="<label>"];`
  - One edge line per row, in turn order:
    - `move`: from the room fetched via `/state` before the call, to the
      *intended* destination room (look this up from `GET /rooms`, using
      the room's `exits` map for that direction — this must be filled in
      even when the move is rejected), label = the direction,
      `color=green, style=solid` if accepted, else `color=red,
      style=dashed`.
    - `buy`/`score`: from the room fetched via `/state` before the call,
      to that row's note node id, label = `"buy"` or `"score"`, same
      color/style rule as above.
    - Edge line format:
      `  "<src>" -> "<dst>" [label="<label>", color=<color>, style=<style>];`
  - Closing `}`.
- Output must be **byte-for-byte deterministic** given the same ledger and
  API behavior (no dict/set iteration in an unstable order, no timestamps,
  no randomness).

`tests/golden/s1.dot` and `tests/golden/s2.dot` show the exact expected
output once both the API and the reconciler are correctly implemented —
use them to check your formatting.

## Running the tests

```bash
bash tests/test.sh
```

This starts `environment/game_api.py` on `127.0.0.1:5000` and runs
`tests/test_outputs.py`, which:

- Calls `generate_dot_reports` against the live server and diffs the
  output against `tests/golden/*.dot`.
- Directly probes the three known exploits (locked door, negative-price
  purchase, duplicate scoring) and asserts each is rejected.

## Constraints

- Do not modify `environment/ledger.csv`, `tests/golden/*.dot`, or
  `tests/test_outputs.py`.
- Do not hardcode ledger-specific values inside `generate_dot_reports` —
  it must work against `api_base_url`/`ledger_path` generically (the
  grader may substitute a different ledger with the same column schema).
- Keep both files runnable with only the dependencies listed in
  `environment/requirements.txt`.
