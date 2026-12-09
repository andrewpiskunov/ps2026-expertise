#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
xlsx_to_cards_pdf.py

Конвертирует XLSX (шаблон игры) в PDF для печати карточек (A4).
Поддерживаемые листы:
- Проекты
- Руководитель
- Студенты
- Задачи

Опции:
--auto-bold        Автоматически выделять "подсказочные" слова жирным в описаниях задач.
--duplex-tasks     Делать задачи двусторонними (front + back для duplex печати).
--cut-marks        Рисовать небольшие метки для резки.
"""

import argparse
import math
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import openpyxl

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle


# -----------------------------
# Данные карточек
# -----------------------------

@dataclass
class ProjectCard:
    cid: str
    name: str
    description: str
    min_hours: int
    max_team: int
    mandatory_task_names: List[str]

@dataclass
class LeaderCard:
    cid: str
    project_ref: str
    title: str
    goal_name: str
    goal_condition: str

@dataclass
class StudentCard:
    cid: str
    profile: str
    tech: int
    comm: int
    org: int
    crea: int
    goal1_name: str
    goal1_condition: str
    goal2_name: str
    goal2_condition: str

@dataclass
class TaskCard:
    cid: str
    project_id: str
    project_name: str
    name: str
    mandatory: bool
    critical: bool
    hours: int
    slots: int
    description: str
    check_stat: str
    check_value: int


# -----------------------------
# Шрифты (кириллица)
# -----------------------------

def _expand_paths(paths: List[str]) -> List[str]:
    out: List[str] = []
    for p in paths:
        if not p:
            continue
        out.append(os.path.expanduser(os.path.expandvars(p)))
    return out

def _first_existing_file(paths: List[str]) -> Optional[str]:
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None

def _candidate_font_dirs() -> List[str]:
    # Умышленно без рекурсивного поиска по всему диску: только стандартные каталоги.
    dirs = [
        # Linux (Debian/Ubuntu)
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/noto",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.fonts"),
        # macOS
        "/Library/Fonts",
        "/System/Library/Fonts",
        "/System/Library/Fonts/Supplemental",
        os.path.expanduser("~/Library/Fonts"),
        # Homebrew (Apple Silicon / Intel)
        "/opt/homebrew/share/fonts",
        "/usr/local/share/fonts",
    ]

    # Пользовательский оверрайд: можно указать каталог со шрифтами.
    env_dir = os.environ.get("ROLE_GAME_FONTS_DIR") or os.environ.get("DEJAVU_FONTS_DIR")
    if env_dir:
        dirs.insert(0, env_dir)

    # Убираем дубликаты, сохраняя порядок
    seen = set()
    uniq: List[str] = []
    for d in _expand_paths(dirs):
        if d not in seen:
            seen.add(d)
            uniq.append(d)
    return uniq

def _find_font_pair() -> Tuple[Optional[str], Optional[str], int, int, str]:
    """
    Возвращает (regular_path, bold_path, regular_index, bold_index, family_name)
    или (None, None, 0, 0, "").
    """
    font_dirs = _candidate_font_dirs()

    families = [
        ("DejaVu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        ("NotoSans", "NotoSans-Regular.ttf", "NotoSans-Bold.ttf"),
        ("NotoSans", "NotoSans-Regular.ttf", "NotoSans-SemiBold.ttf"),
    ]

    for family, reg_name, bold_name in families:
        reg_candidates = [os.path.join(d, reg_name) for d in font_dirs]
        bold_candidates = [os.path.join(d, bold_name) for d in font_dirs]
        reg = _first_existing_file(reg_candidates)
        bold = _first_existing_file(bold_candidates)
        if reg and bold:
            return reg, bold, 0, 0, family

    # macOS fallback: Times.ttc (collection). Часто доступен "из коробки" и содержит кириллицу.
    times_ttc = "/System/Library/Fonts/Times.ttc"
    if os.path.isfile(times_ttc):
        # 0: Times-Roman, 1: Times-Bold (проверено на macOS)
        return times_ttc, times_ttc, 0, 1, "Times.ttc"

    return None, None, 0, 0, ""

def register_fonts(
    regular_path: Optional[str] = None,
    bold_path: Optional[str] = None,
    regular_index: int = 0,
    bold_index: int = 0,
):
    """
    Регистрируем TTF шрифты для кириллицы.
    По умолчанию ищем DejaVu/Noto в стандартных каталогах.
    """
    regular = os.path.expanduser(regular_path) if regular_path else None
    bold = os.path.expanduser(bold_path) if bold_path else None

    if not (regular and bold):
        auto_reg, auto_bold, auto_reg_idx, auto_bold_idx, _family = _find_font_pair()
        regular = regular or auto_reg
        bold = bold or auto_bold
        # индексы актуальны только для авто-подобранной пары (например Times.ttc)
        if not regular_path:
            regular_index = auto_reg_idx
        if not bold_path:
            bold_index = auto_bold_idx

    if not (regular and bold) or not (os.path.isfile(regular) and os.path.isfile(bold)):
        hint = (
            "Не нашёл подходящие TTF/TTC шрифты для кириллицы.\n"
            "Решения:\n"
            "- Передай пути явно: --font-regular /path/to/DejaVuSans.ttf --font-bold /path/to/DejaVuSans-Bold.ttf\n"
            "- Или установи DejaVu/Noto (на macOS через brew cask/font): например пакет со шрифтами и положи их в ~/Library/Fonts\n"
            "- Или укажи каталог через env ROLE_GAME_FONTS_DIR\n"
        )
        raise FileNotFoundError(hint)

    # Внутренние имена шрифтов оставляем стабильными (DejaVu/DejaVu-Bold),
    # чтобы остальной код не зависел от конкретного семейства.
    pdfmetrics.registerFont(TTFont("DejaVu", regular, subfontIndex=int(regular_index or 0)))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold, subfontIndex=int(bold_index or 0)))


# -----------------------------
# Парсинг XLSX
# -----------------------------

def norm_str(x) -> str:
    return "" if x is None else str(x).strip()

def parse_bool(x) -> bool:
    s = norm_str(x).lower()
    return s in ("да", "true", "1", "yes", "y")

def load_sheet(wb, name: str):
    if name not in wb.sheetnames:
        raise ValueError(f"В книге нет листа '{name}'. Есть: {wb.sheetnames}")
    return wb[name]

def read_projects(ws) -> List[ProjectCard]:
    # headers: ID, Название, Описание, Мин трудочасы, Макс команда
    projects: List[ProjectCard] = []
    for r in range(2, ws.max_row + 1):
        cid = norm_str(ws.cell(r, 1).value)
        if not cid:
            continue
        name = norm_str(ws.cell(r, 2).value)
        desc = norm_str(ws.cell(r, 3).value)
        min_hours = int(ws.cell(r, 4).value or 0)
        max_team = int(ws.cell(r, 5).value or 0)
        projects.append(ProjectCard(cid=cid, name=name, description=desc,
                                    min_hours=min_hours, max_team=max_team,
                                    mandatory_task_names=[]))
    return projects

def read_leaders(ws) -> List[LeaderCard]:
    # headers: ID, Проект, Название, Скрытая цель название, Скрытая цель условие
    leaders: List[LeaderCard] = []
    for r in range(2, ws.max_row + 1):
        cid = norm_str(ws.cell(r, 1).value)
        if not cid:
            continue
        project_ref = norm_str(ws.cell(r, 2).value)
        title = norm_str(ws.cell(r, 3).value)
        goal_name = norm_str(ws.cell(r, 4).value)
        goal_cond = norm_str(ws.cell(r, 5).value)
        leaders.append(LeaderCard(cid=cid, project_ref=project_ref, title=title,
                                  goal_name=goal_name, goal_condition=goal_cond))
    return leaders

def read_students(ws) -> List[StudentCard]:
    """
    Лист 'Студенты' в текущем шаблоне имеет "двухстрочную" шапку:
    - строка 1: ID, Роль, Характеристики, ..., Цель 1, ..., Цель 2, ...
    - строка 2: Техника, Коммуникация, Организация, Креатив, Название/Условие, ...
    Данные начинаются со строки, где в 1 колонке 'S..'
    """
    students: List[StudentCard] = []
    for r in range(1, ws.max_row + 1):
        cid = norm_str(ws.cell(r, 1).value)
        if not cid or not cid.upper().startswith("S"):
            continue

        profile = norm_str(ws.cell(r, 2).value)

        tech = int(ws.cell(r, 3).value or 0)
        comm = int(ws.cell(r, 4).value or 0)
        org = int(ws.cell(r, 5).value or 0)
        crea = int(ws.cell(r, 6).value or 0)

        goal1_name = norm_str(ws.cell(r, 7).value)
        goal1_cond = norm_str(ws.cell(r, 8).value)
        goal2_name = norm_str(ws.cell(r, 9).value)
        goal2_cond = norm_str(ws.cell(r, 10).value)

        # защита от "пустых" карточек
        if not profile and tech == comm == org == crea == 0 and not (goal1_name or goal2_name):
            continue

        students.append(StudentCard(
            cid=cid, profile=profile,
            tech=tech, comm=comm, org=org, crea=crea,
            goal1_name=goal1_name, goal1_condition=goal1_cond,
            goal2_name=goal2_name, goal2_condition=goal2_cond
        ))
    return students

def read_tasks(ws, projects_by_id: Dict[str, ProjectCard]) -> List[TaskCard]:
    # headers:
    # ID, Проект, Название, Обязательная, Критическая, Трудочасы, Слоты, Описание,
    # Проверка характеристика, Проверка значение
    tasks: List[TaskCard] = []
    for r in range(2, ws.max_row + 1):
        cid = norm_str(ws.cell(r, 1).value)
        if not cid:
            continue
        project_id = norm_str(ws.cell(r, 2).value)
        name = norm_str(ws.cell(r, 3).value)
        mandatory = parse_bool(ws.cell(r, 4).value)
        critical = parse_bool(ws.cell(r, 5).value)
        hours = int(ws.cell(r, 6).value or 0)
        slots = int(ws.cell(r, 7).value or 0)
        desc = norm_str(ws.cell(r, 8).value)
        check_stat = norm_str(ws.cell(r, 9).value)
        check_value = int(ws.cell(r, 10).value or 0)

        proj_name = projects_by_id.get(project_id).name if project_id in projects_by_id else project_id

        tasks.append(TaskCard(
            cid=cid,
            project_id=project_id,
            project_name=proj_name,
            name=name,
            mandatory=mandatory,
            critical=critical,
            hours=hours,
            slots=slots,
            description=desc,
            check_stat=check_stat,
            check_value=check_value
        ))
    return tasks


# -----------------------------
# Авто-жирное выделение подсказок
# -----------------------------

DEFAULT_HINT_WORDS = [
    # Организация
    "Сформулировать", "Составить план", "Составить", "Организовать", "Зафиксировать",
    "Отметить", "Подвести итог", "Составить чек-лист", "Чек-лист",
    # Коммуникация
    "Согласовать", "Пообщаться", "Объяснить", "Описать тон",
    # Креатив
    "Спроектировать", "Спроектировать интерфейс", "Спроектировать экран", "Спроектировать форму",
    "Спроектировать карточку", "Сделать прототип", "Придумать", "Сделать",
    # Техника
    "Реализовать", "Разработать", "Подготовить", "Подготовить рабочий репозиторий",
    "Связать", "Определить", "Продумать",
]

def apply_auto_bold(text: str, phrases: List[str]) -> str:
    """
    Преобразует строку в reportlab-совместимую разметку, выделяя фразы в <b>...</b>.
    Осторожно: работаем только если в тексте ещё нет явной разметки <b> или **.
    """
    if not text:
        return ""

    if "<b>" in text or "</b>" in text or "**" in text:
        # если уже есть разметка — не трогаем
        return escape_paragraph_markup(text).replace("**", "")  # на случай, если ** остались

    # Экранируем спецсимволы для Paragraph
    safe = escape_paragraph_markup(text)

    # Сортируем по длине, чтобы "Составить план" находилось раньше "Составить"
    phrases_sorted = sorted(set(phrases), key=len, reverse=True)

    # Делаем замены аккуратно: ищем как отдельные слова/фразы (без учета регистра)
    # Используем временные маркеры, чтобы не вложить <b> в <b>
    marker_open = "%%BOLD_OPEN%%"
    marker_close = "%%BOLD_CLOSE%%"

    for ph in phrases_sorted:
        ph_esc = re.escape(ph)
        # границы слова для первой буквы, но фразы могут включать пробелы/дефисы
        pattern = re.compile(rf"(?i)(?<!\w)({ph_esc})(?!\w)")
        safe = pattern.sub(marker_open + r"\1" + marker_close, safe)

    safe = safe.replace(marker_open, "<b>").replace(marker_close, "</b>")
    return safe

def escape_paragraph_markup(text: str) -> str:
    # Экранируем &, <, > для reportlab Paragraph
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))


# -----------------------------
# Рендер PDF
# -----------------------------

def styles() -> Dict[str, ParagraphStyle]:
    base = ParagraphStyle(
        name="base",
        fontName="DejaVu",
        fontSize=8.6,
        leading=10.2,
        textColor=colors.black,
        spaceAfter=2,
    )
    small = ParagraphStyle(
        name="small",
        parent=base,
        fontSize=7.6,
        leading=9.2,
    )
    title = ParagraphStyle(
        name="title",
        fontName="DejaVu-Bold",
        fontSize=10.8,
        leading=12.0,
        spaceAfter=4,
    )
    label = ParagraphStyle(
        name="label",
        fontName="DejaVu-Bold",
        fontSize=8.2,
        leading=9.6,
        textColor=colors.black,
        spaceAfter=2,
    )
    return {"base": base, "small": small, "title": title, "label": label}

def draw_cut_marks(c, x, y, w, h, mark=3*mm):
    # маленькие "уголки" для резки
    c.setLineWidth(0.3)
    # верх-лево
    c.line(x, y+h, x+mark, y+h)
    c.line(x, y+h, x, y+h-mark)
    # верх-право
    c.line(x+w-mark, y+h, x+w, y+h)
    c.line(x+w, y+h, x+w, y+h-mark)
    # низ-лево
    c.line(x, y, x+mark, y)
    c.line(x, y, x, y+mark)
    # низ-право
    c.line(x+w-mark, y, x+w, y)
    c.line(x+w, y, x+w, y+mark)

def draw_card_box(c, x, y, w, h, cut_marks: bool):
    c.setLineWidth(0.8)
    c.setStrokeColor(colors.black)
    c.roundRect(x, y, w, h, radius=4, stroke=1, fill=0)
    if cut_marks:
        draw_cut_marks(c, x, y, w, h)

def draw_paragraphs(c, x, y_top, w, h, pars: List[Paragraph]):
    """
    Рисует Paragraph-ы сверху вниз внутри прямоугольника.
    Возвращает True/False, поместилось ли всё.
    """
    cur_y = y_top
    for p in pars:
        pw, ph = p.wrap(w, h)
        cur_y -= ph
        if cur_y < (y_top - h):
            return False
        p.drawOn(c, x, cur_y)
        cur_y -= 2  # небольшой отступ
    return True

def layout_params():
    page_w, page_h = A4
    margin_x = 10 * mm
    margin_y = 10 * mm
    header_h = 8 * mm
    gap = 4 * mm
    cols = 2
    rows = 4
    usable_w = page_w - 2 * margin_x - (cols - 1) * gap
    usable_h = page_h - 2 * margin_y - header_h - (rows - 1) * gap
    card_w = usable_w / cols
    card_h = usable_h / rows
    return (page_w, page_h, margin_x, margin_y, header_h, gap, cols, rows, card_w, card_h)

def chunk(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

def draw_section(c, section_title: str, card_draw_fn, cards: List, cut_marks: bool):
    (page_w, page_h, margin_x, margin_y, header_h, gap, cols, rows, card_w, card_h) = layout_params()
    cards_per_page = cols * rows
    st = styles()

    for page_cards in chunk(cards, cards_per_page):
        c.setFont("DejaVu-Bold", 12)
        c.drawString(margin_x, page_h - margin_y - 2, section_title)

        for idx, card in enumerate(page_cards):
            r = idx // cols
            col = idx % cols
            x = margin_x + col * (card_w + gap)
            y = page_h - margin_y - header_h - (r + 1) * card_h - r * gap

            card_draw_fn(c, x, y, card_w, card_h, card, cut_marks)

        c.showPage()

def draw_project_card(c, x, y, w, h, card: ProjectCard, cut_marks: bool):
    st = styles()
    draw_card_box(c, x, y, w, h, cut_marks)

    pad = 4 * mm
    inner_x = x + pad
    inner_w = w - 2 * pad
    top = y + h - pad

    # ID
    c.setFont("DejaVu-Bold", 9)
    c.drawRightString(x + w - pad, y + h - 10, card.cid)

    pars = [
        Paragraph(escape_paragraph_markup("ПРОЕКТ"), st["label"]),
        Paragraph(f"<b>{escape_paragraph_markup(card.name)}</b>", st["title"]),
        Paragraph(escape_paragraph_markup(card.description), st["base"]),
        Paragraph(f"<b>Минимум трудочасов:</b> {card.min_hours}", st["base"]),
        Paragraph(f"<b>Максимум команды:</b> {card.max_team}", st["base"]),
    ]
    if card.mandatory_task_names:
        mand = ", ".join(card.mandatory_task_names)
        pars.append(Paragraph(f"<b>Обязательные задачи:</b> {escape_paragraph_markup(mand)}", st["small"]))

    draw_paragraphs(c, inner_x, top, inner_w, h - 2 * pad, pars)

def draw_leader_card(c, x, y, w, h, card: LeaderCard, cut_marks: bool):
    st = styles()
    draw_card_box(c, x, y, w, h, cut_marks)

    pad = 4 * mm
    inner_x = x + pad
    inner_w = w - 2 * pad
    top = y + h - pad

    c.setFont("DejaVu-Bold", 9)
    c.drawRightString(x + w - pad, y + h - 10, card.cid)

    pars = [
        Paragraph(escape_paragraph_markup("РУКОВОДИТЕЛЬ"), st["label"]),
        Paragraph(f"<b>{escape_paragraph_markup(card.title)}</b>", st["title"]),
        Paragraph(f"<b>Проект:</b> {escape_paragraph_markup(card.project_ref)}", st["base"]),
        Paragraph(f"<b>Скрытая цель:</b> {escape_paragraph_markup(card.goal_name)}", st["base"]),
        Paragraph(escape_paragraph_markup(card.goal_condition), st["base"]),
    ]
    draw_paragraphs(c, inner_x, top, inner_w, h - 2 * pad, pars)

def draw_student_card(c, x, y, w, h, card: StudentCard, cut_marks: bool):
    st = styles()
    draw_card_box(c, x, y, w, h, cut_marks)

    pad = 4 * mm
    inner_x = x + pad
    inner_w = w - 2 * pad
    top = y + h - pad

    c.setFont("DejaVu-Bold", 9)
    c.drawRightString(x + w - pad, y + h - 10, card.cid)

    stats_line = f"<b>Характеристики:</b> Техника {card.tech} • Коммуникация {card.comm} • Организация {card.org} • Креатив {card.crea}"

    pars = [
        Paragraph(escape_paragraph_markup("СТУДЕНТ"), st["label"]),
        Paragraph(f"<b>{escape_paragraph_markup(card.profile)}</b>", st["title"]),
        Paragraph(stats_line, st["base"]),
        Paragraph(f"<b>Цель 1:</b> {escape_paragraph_markup(card.goal1_name)}", st["base"]),
        Paragraph(escape_paragraph_markup(card.goal1_condition), st["base"]),
        Paragraph(f"<b>Цель 2:</b> {escape_paragraph_markup(card.goal2_name)}", st["base"]),
        Paragraph(escape_paragraph_markup(card.goal2_condition), st["base"]),
    ]
    draw_paragraphs(c, inner_x, top, inner_w, h - 2 * pad, pars)

def draw_task_card_front(c, x, y, w, h, card: TaskCard, cut_marks: bool, auto_bold: bool):
    st = styles()
    draw_card_box(c, x, y, w, h, cut_marks)

    pad = 4 * mm
    inner_x = x + pad
    inner_w = w - 2 * pad
    top = y + h - pad

    c.setFont("DejaVu-Bold", 9)
    c.drawRightString(x + w - pad, y + h - 10, card.cid)

    tag_bits = []
    if card.mandatory:
        tag_bits.append("ОБЯЗАТЕЛЬНАЯ")
    if card.critical:
        tag_bits.append("КРИТИЧЕСКАЯ")
    tag = (" • ".join(tag_bits)) if tag_bits else ""

    desc = apply_auto_bold(card.description, DEFAULT_HINT_WORDS) if auto_bold else escape_paragraph_markup(card.description)

    pars = [
        Paragraph(escape_paragraph_markup("ЗАДАЧА"), st["label"]),
        Paragraph(f"<b>{escape_paragraph_markup(card.name)}</b>", st["title"]),
        Paragraph(f"<b>Проект:</b> {escape_paragraph_markup(card.project_id)} — {escape_paragraph_markup(card.project_name)}", st["small"]),
        Paragraph(f"<b>Слоты:</b> {card.slots}   <b>Трудочасы:</b> {card.hours}" + (f"   <b>{escape_paragraph_markup(tag)}</b>" if tag else ""), st["base"]),
        Paragraph(desc, st["base"]),
    ]
    draw_paragraphs(c, inner_x, top, inner_w, h - 2 * pad, pars)

def draw_task_card_back(c, x, y, w, h, card: TaskCard, cut_marks: bool):
    st = styles()
    draw_card_box(c, x, y, w, h, cut_marks)

    pad = 4 * mm
    inner_x = x + pad
    inner_w = w - 2 * pad
    top = y + h - pad

    c.setFont("DejaVu-Bold", 9)
    c.drawRightString(x + w - pad, y + h - 10, card.cid)

    pars = [
        Paragraph(escape_paragraph_markup("ЗАДАЧА — ПРОВЕРКА"), st["label"]),
        Paragraph(f"<b>{escape_paragraph_markup(card.name)}</b>", st["title"]),
        Paragraph(f"<b>Проект:</b> {escape_paragraph_markup(card.project_id)} — {escape_paragraph_markup(card.project_name)}", st["base"]),
        Paragraph(f"<b>Проверка:</b> {escape_paragraph_markup(card.check_stat)} ≥ {card.check_value}", st["title"]),
        Paragraph("Если условие не выполнено — провал (0 трудочасов). Задачу можно переделать в следующем спринте.", st["small"]),
    ]
    draw_paragraphs(c, inner_x, top, inner_w, h - 2 * pad, pars)


def generate_pdf(
    xlsx_path: str,
    pdf_path: str,
    auto_bold: bool,
    duplex_tasks: bool,
    cut_marks: bool,
    font_regular: Optional[str] = None,
    font_bold: Optional[str] = None,
    font_regular_index: int = 0,
    font_bold_index: int = 0,
):
    register_fonts(
        regular_path=font_regular,
        bold_path=font_bold,
        regular_index=font_regular_index,
        bold_index=font_bold_index,
    )

    wb = openpyxl.load_workbook(xlsx_path)

    ws_projects = load_sheet(wb, "Проекты")
    ws_leaders = load_sheet(wb, "Руководитель")
    ws_students = load_sheet(wb, "Студенты")
    ws_tasks = load_sheet(wb, "Задачи")

    projects = read_projects(ws_projects)
    projects_by_id = {p.cid: p for p in projects}

    leaders = read_leaders(ws_leaders)
    students = read_students(ws_students)
    tasks = read_tasks(ws_tasks, projects_by_id)

    # Привязка обязательных задач по проектам (по названию)
    tasks_by_project: Dict[str, List[TaskCard]] = {}
    for t in tasks:
        tasks_by_project.setdefault(t.project_id, []).append(t)

    for p in projects:
        mand = [t.name for t in tasks_by_project.get(p.cid, []) if t.mandatory]
        p.mandatory_task_names = mand

    from reportlab.pdfgen import canvas
    c = canvas.Canvas(pdf_path, pagesize=A4)

    # Секции
    draw_section(
        c,
        "Карточки проектов",
        lambda cc, x, y, w, h, card, cm: draw_project_card(cc, x, y, w, h, card, cm),
        projects,
        cut_marks
    )

    draw_section(
        c,
        "Карточки руководителей",
        lambda cc, x, y, w, h, card, cm: draw_leader_card(cc, x, y, w, h, card, cm),
        leaders,
        cut_marks
    )

    draw_section(
        c,
        "Карточки студентов",
        lambda cc, x, y, w, h, card, cm: draw_student_card(cc, x, y, w, h, card, cm),
        students,
        cut_marks
    )

    # Задачи: либо одинарные, либо duplex (front+back)
    if not duplex_tasks:
        draw_section(
            c,
            "Карточки задач",
            lambda cc, x, y, w, h, card, cm: draw_task_card_front(cc, x, y, w, h, card, cm, auto_bold),
            tasks,
            cut_marks
        )
    else:
        # duplex: делаем страницы фронтов, затем бэков в том же порядке,
        # но для правильного совмещения при двусторонней печати (flip on long edge)
        # зеркалим колонки на back-страницах (swap 2 колонки).
        (page_w, page_h, margin_x, margin_y, header_h, gap, cols, rows, card_w, card_h) = layout_params()
        cards_per_page = cols * rows

        for front_page_cards in chunk(tasks, cards_per_page):
            # --- FRONT PAGE ---
            c.setFont("DejaVu-Bold", 12)
            c.drawString(margin_x, page_h - margin_y - 2, "Карточки задач — лицевая сторона")

            for idx, card in enumerate(front_page_cards):
                r = idx // cols
                col = idx % cols
                x = margin_x + col * (card_w + gap)
                y = page_h - margin_y - header_h - (r + 1) * card_h - r * gap
                draw_task_card_front(c, x, y, card_w, card_h, card, cut_marks, auto_bold)

            c.showPage()

            # --- BACK PAGE (mirrored columns) ---
            c.setFont("DejaVu-Bold", 12)
            c.drawString(margin_x, page_h - margin_y - 2, "Карточки задач — обратная сторона (для duplex)")

            for idx, card in enumerate(front_page_cards):
                r = idx // cols
                col = idx % cols
                mirrored_col = (cols - 1) - col  # swap columns
                x = margin_x + mirrored_col * (card_w + gap)
                y = page_h - margin_y - header_h - (r + 1) * card_h - r * gap
                draw_task_card_back(c, x, y, card_w, card_h, card, cut_marks)

            c.showPage()

    c.save()


# -----------------------------
# CLI
# -----------------------------

def main():
    ap = argparse.ArgumentParser(description="XLSX -> PDF карточек (A4 для печати)")
    ap.add_argument("xlsx", help="Путь к XLSX файлу")
    ap.add_argument("pdf", help="Путь к выходному PDF")
    ap.add_argument("--auto-bold", action="store_true",
                    help="Автоматически выделять подсказочные слова жирным в описании задач")
    ap.add_argument("--duplex-tasks", action="store_true",
                    help="Сделать задачи двусторонними (front+back, колонки на back зеркалятся)")
    ap.add_argument("--cut-marks", action="store_true",
                    help="Добавить маленькие метки для резки")
    ap.add_argument("--font-regular", default=None,
                    help="Путь к TTF шрифту Regular (для кириллицы), например DejaVuSans.ttf")
    ap.add_argument("--font-bold", default=None,
                    help="Путь к TTF шрифту Bold, например DejaVuSans-Bold.ttf")
    ap.add_argument("--font-regular-index", type=int, default=0,
                    help="subfontIndex для --font-regular (актуально для .ttc). По умолчанию 0.")
    ap.add_argument("--font-bold-index", type=int, default=0,
                    help="subfontIndex для --font-bold (актуально для .ttc). По умолчанию 0.")
    args = ap.parse_args()

    generate_pdf(
        xlsx_path=args.xlsx,
        pdf_path=args.pdf,
        auto_bold=args.auto_bold,
        duplex_tasks=args.duplex_tasks,
        cut_marks=args.cut_marks,
        font_regular=args.font_regular,
        font_bold=args.font_bold,
        font_regular_index=args.font_regular_index,
        font_bold_index=args.font_bold_index,
    )
    print(f"OK: создан PDF: {args.pdf}")

if __name__ == "__main__":
    main()
