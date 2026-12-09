import os
import glob
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

NOTES_DIR = "notes"
os.makedirs(NOTES_DIR, exist_ok=True)

_notes_cache = None
_cache_lock = threading.Lock()


def _load_notes_from_disk():
    """Загружает все заметки с диска и возвращает отсортированный список."""
    notes = []
    pattern = os.path.join(NOTES_DIR, "*.txt")
    for filepath in glob.glob(pattern):
        filename = os.path.basename(filepath)
        try:
            timestamp = int(filename.replace(".txt", ""))
        except ValueError:
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
        dt = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
        notes.append({
            "timestamp": timestamp,
            "datetime": dt,
            "content": content
        })
    notes.sort(key=lambda x: x["timestamp"])
    return notes


def get_all_notes():
    """Возвращает все заметки из кэша (загружает при первом вызове)."""
    global _notes_cache
    if _notes_cache is None:
        with _cache_lock:
            if _notes_cache is None:
                _notes_cache = _load_notes_from_disk()
    return _notes_cache


def get_last_note():
    notes = get_all_notes()
    return notes[-1] if notes else None


def add_note(content):
    """
    Сохраняет новую заметку на диск и добавляет её в кэш.
    Возвращает (success: bool, message: str, timestamp: int).
    Если запись на диск не удалась, кэш не изменяется.
    """
    timestamp = int(datetime.now().timestamp())
    filename = f"{timestamp}.txt"
    filepath = os.path.join(NOTES_DIR, filename)

    # 1. Пытаемся записать файл
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as e:
        return False, f"Ошибка записи файла: {e}", None

    # 2. Успешно – добавляем в кэш
    dt = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
    new_note = {
        "timestamp": timestamp,
        "datetime": dt,
        "content": content
    }
    global _notes_cache
    with _cache_lock:
        if _notes_cache is not None:
            _notes_cache.append(new_note)
        # Если кэш ещё не был инициализирован (например, при первом POST до любого GET),
        # то при следующем вызове get_all_notes() он подтянет файлы с диска,
        # включая только что созданный. Но лучше сразу инициализировать, если None.
        else:
            _notes_cache = [new_note]

    return True, "Заметка создана", timestamp


@app.route("/api/create_note", methods=["POST"])
def create_note():
    data = request.get_json()
    if not data or "content" not in data:
        return jsonify({"error": "Не передан content"}), 400

    content = data["content"].strip()
    if not content:
        return jsonify({"error": "Содержимое заметки не может быть пустым"}), 400

    success, msg, _ = add_note(content)
    if not success:
        return jsonify({"error": msg}), 500
    return jsonify({"status": "success", "message": msg}), 201


@app.route("/api/last_note")
def last_note():
    note = get_last_note()
    return render_template("last_note.html", note=note)


@app.route("/api/all_notes")
def all_notes():
    notes = get_all_notes()
    return render_template("all_notes.html", notes=notes)


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="localhost", port=8080, debug=True)