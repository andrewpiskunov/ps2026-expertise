from flask import Flask, request
from jinja2 import Template
from datetime import datetime
import os

file_names = os.listdir("./notes")
notes = [open(f'notes/{f}', 'r').read() for f in file_names]

app = Flask(__name__)

note = "Empty note" if len(notes) == 0 else notes[-1]

f = open("./templates/template.html")
template = Template(f.read())
html = template.render(note=note)

@app.route("/api/last_note")
def get_get_last_note():
    return html

# {"content": "<текст заметки>"}
@app.route("/api/create_note", methods=["POST"])
def create_note():
    body = request.get_json()
    content = body["content"]
    notes.append(content)

    global html
    html = template.render(note=content)

    with open(f"notes/note#{len(notes)}-{datetime.now()}.txt", "w") as f:
        f.write(content)

    return "Заметка добавлена"

app.run(host="localhost", port=8080, debug=True)