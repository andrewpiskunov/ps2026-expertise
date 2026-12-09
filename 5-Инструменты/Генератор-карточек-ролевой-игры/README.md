# How to run

```bash
python3 -m venv venv
source ./venv/bin/activate
pip install -r requirements.txt

source ./venv/bin/activate
python main.py "./role game.xlsx" "./cards_print.pdf" --auto-bold --cut-marks
```

## Fonts (macOS/Linux)

Скрипту нужны TTF-шрифты с кириллицей (например DejaVu или Noto).

Если авто-поиск не нашёл шрифты, укажи их явно:

```bash
python main.py "./role game.xlsx" "./cards_print.pdf" --auto-bold --cut-marks \
  --font-regular "/path/to/DejaVuSans.ttf" \
  --font-bold "/path/to/DejaVuSans-Bold.ttf"
```

Для `.ttc` (TrueType Collection) можно указать индекс лица:

```bash
python main.py "./role game.xlsx" "./cards_print.pdf" --auto-bold --cut-marks \
  --font-regular "/System/Library/Fonts/Times.ttc" --font-regular-index 0 \
  --font-bold "/System/Library/Fonts/Times.ttc" --font-bold-index 1
```
