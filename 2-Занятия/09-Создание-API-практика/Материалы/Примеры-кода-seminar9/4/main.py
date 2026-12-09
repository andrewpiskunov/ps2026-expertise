from flask import Flask, request
from jinja2 import Template

app = Flask(__name__)

notes = []
template = Template(open("./template.html", "r").read())
html = template.render(content=notes)

@app.route("/api/last_note")
def get_last_note():
    return html

# {"content": "<текст заметки>"}
@app.route("/api/create_note", methods=["POST"])
def create_note():
    body = request.get_json()

    content = body["content"]
    notes.append(content)

    global html
    html = template.render(content=notes)
    return html

app.run(host="localhost", port=8080, debug=True)
