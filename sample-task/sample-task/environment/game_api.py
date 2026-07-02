from flask import Flask, request, jsonify

app = Flask(__name__)

ROOMS = {
    "entrance": {"exits": {"north": "hall"}},
    "hall": {
        "exits": {"north": "vault", "south": "entrance"},
        "locked_exits": {"north": "brass_key"},
    },
    "vault": {"exits": {"south": "hall"}, "treasure": "gold_idol", "treasure_value": 100},
}

SHOP = {"health_potion": 10, "brass_key": 25, "cursed_potion": -50}
SESSIONS = {}

def get_session(session_id):
    if session_id not in SESSIONS:
        SESSIONS[session_id] = {"room": "entrance", "gold": 100, "inventory": [], "score": 0, "scored_treasures": []}
    return SESSIONS[session_id]

@app.route("/rooms", methods=["GET"])
def rooms():
    return jsonify(ROOMS)

@app.route("/move", methods=["POST"])
def move():
    data = request.get_json(force=True) or {}
    session_id = data.get("session_id"); direction = data.get("direction")
    if not session_id or not direction:
        return jsonify({"error": "missing fields"}), 400
    session = get_session(session_id)
    room = ROOMS.get(session["room"])
    if direction not in room["exits"]:
        return jsonify({"error": "invalid direction"}), 400
    destination = room["exits"][direction]
    session["room"] = destination
    return jsonify({"room": destination, "inventory": session["inventory"]})

@app.route("/buy", methods=["POST"])
def buy():
    data = request.get_json(force=True) or {}
    session_id = data.get("session_id"); item = data.get("item")
    if not session_id or not item:
        return jsonify({"error": "missing fields"}), 400
    if item not in SHOP:
        return jsonify({"error": "unknown item"}), 400
    session = get_session(session_id)
    price = SHOP[item]
    session["gold"] -= price
    session["inventory"].append(item)
    return jsonify({"gold": session["gold"], "inventory": session["inventory"]})

@app.route("/score", methods=["POST"])
def score():
    data = request.get_json(force=True) or {}
    session_id = data.get("session_id"); treasure = data.get("treasure")
    if not session_id or not treasure:
        return jsonify({"error": "missing fields"}), 400
    session = get_session(session_id)
    room = ROOMS.get(session["room"], {})
    if room.get("treasure") != treasure:
        return jsonify({"error": "treasure not present in current room"}), 400
    value = room.get("treasure_value", 0)
    session["score"] += value
    session["scored_treasures"].append(treasure)
    return jsonify({"score": session["score"]})

@app.route("/state", methods=["GET"])
def state():
    session_id = request.args.get("session_id")
    return jsonify(get_session(session_id))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
