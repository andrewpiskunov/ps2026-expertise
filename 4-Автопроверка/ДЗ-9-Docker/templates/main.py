import os

from flask import Flask, jsonify
from dotenv import load_dotenv


load_dotenv()

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify(
        {
            "status": "up",
            "message": "I'm alive!",
        }
    ), 200


@app.route("/")
def hello():
    return "Hello, World! Flask is running."


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
