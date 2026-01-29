from flask import Flask, request, jsonify, render_template
from models import collection
from datetime import datetime, timezone

app = Flask(__name__)

def utc_time():
    return datetime.now(timezone.utc).strftime("%d %B %Y - %I:%M %p UTC")

@app.route("/webhook", methods=["POST"])
def webhook():
    event = request.headers.get("X-GitHub-Event")

    if event == "ping":
        return jsonify({"msg": "pong"}), 200

    payload = request.json

    if event == "push":
        data = {
            "request_id": payload["after"],
            "author": payload["pusher"]["name"],
            "action": "PUSH",
            "from_branch": "",
            "to_branch": payload["ref"].split("/")[-1],
            "timestamp": utc_time()
        }

    elif event == "pull_request":
        pr = payload["pull_request"]
        action_type = payload["action"]

        data = {
            "request_id": str(pr["id"]),
            "author": pr["user"]["login"],
            "action": "PULL_REQUEST",
            "from_branch": pr["head"]["ref"],
            "to_branch": pr["base"]["ref"],
            "timestamp": utc_time()
        }

        if action_type == "closed" and pr["merged"]:
            data["action"] = "MERGE"

    else:
        return jsonify({"msg": "ignored"}), 200

    collection.insert_one(data)
    return jsonify({"msg": "stored"}), 200


@app.route("/events")
def events():
    latest = list(
        collection.find().sort("_id", -1).limit(20)
    )
    for e in latest:
        e["_id"] = str(e["_id"])
    return jsonify(latest)

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, port=5001)
