from flask import Flask, request
from jinja2 import Template

app = Flask(__name__)

notes = []

last_note_template_file = open("templates/last_note.html")
last_note_template = Template(last_note_template_file.read())
last_note_html = ""

@app.route("/api/create_note", methods=["POST"])
def create_note():
    requestJson = request.get_json(force=True)
    content = requestJson['content']
    notes.append(content)

    global last_note_template, last_note_html
    last_note_html = last_note_template.render(content=content)

    with open(f"notes/{len(notes)}.txt", "w") as text_file:
        text_file.write(content)

    return last_note_html

@app.route("/api/last_note")
def get_last_note():
    return last_note_html

app.run(port=8080, host="localhost", debug=True)