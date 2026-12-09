from flask import Flask
from jinja2 import Template
from datetime import datetime

app = Flask(__name__)

f = open("template.html")
template_html = f.read()

template = Template(template_html)
html = template.render(
    name="Андрей", 
    age="25 годиков", 
    time=datetime.now()
)

@app.route("/")
def get_resume():
    return html

@app.route("/update", methods=["POST"])
def update_resume():
    global html
    html = template.render(
        name="Андрей", 
        age="25 годиков", 
        time=datetime.now()
    )
    return html

app.run(host="localhost", port=8080, debug=True)
