from flask import Flask
from jinja2 import Template
from datetime import datetime

app = Flask(__name__)

template_html = open("template.html").read()
template = Template(template_html)

html = template.render(
    name = "Andrew",
    age = 25,
    date = datetime.now()
)

@app.route("/")
def get_index():
    return html

@app.route("/update", methods=["POST"])
def update_index():
    global html
    html = template.render(
        name = "Andrew",
        age = 25,
        date = datetime.now()
    )
    return html

app.run(host="localhost", port=8080, debug=True)
