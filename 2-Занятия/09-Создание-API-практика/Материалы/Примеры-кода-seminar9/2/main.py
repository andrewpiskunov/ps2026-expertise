from flask import Flask, request, jsonify
from jinja2 import Template

app = Flask(__name__)

notes = ["First new"]

template = Template(open("./last_note.html").read())
html = template.render(note=notes[-1])

@app.route("/api/create_note", methods=["POST"])
def create_note():
    data = request.json
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    if 'content' not in data:
        return jsonify({"error": "No field 'content' in data"}), 400
    
    content = data["content"]
    notes.append(content)

    global html
    html = template.render(note=content)

    return html

@app.route("/api/last_note")
def get_last_note():
    return html

app.run(host="localhost", port=8080, debug=True)
