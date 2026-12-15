"""Сборка PDF из трёх оригиналов Leonardo и промптов в README."""
import json
import sys
from pathlib import Path

from PIL import Image
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

root = Path(__file__).resolve().parent
result = root / "result"
result.mkdir(exist_ok=True)
for font in ("arial", "arialbd"):
    pdfmetrics.registerFont(TTFont(font, f"C:/Windows/Fonts/{font}.ttf"))

sections = (root / "README.md").read_text(encoding="utf8").split("### ")[1:]
titles = [s.splitlines()[0] for s in sections]
prompts = [" ".join(line[2:] for line in s.splitlines() if line.startswith("> "))
           for s in sections]
if titles != ["Калитка", "Лодка", "Стремянка"] or not all(prompts):
    raise ValueError("Проверьте разделы с промптами в README")

photos = []
for key in ("the_closed", "a_secluded", "an_elaborat"):
    photo, = (root / "assets").glob(f"*{key}*.jpg")
    photos.append(photo)

W, H = 1440, 810
ink, red = "#1D3429", "#943A2C"
pages = []


def page():
    pages.append([])


def text(value, x, y, width, size, bold=False, color=ink, name="Body"):
    font = "arialbd" if bold else "arial"
    lines = simpleSplit(value, font, size, width - 4)
    leading = round(size * 1.24, 2)
    height = len(lines) * leading
    if y + height > H or x + width > W:
        raise ValueError(f"Текст выходит за границы слайда {len(pages)}")
    pages[-1].append(dict(name=name, lines=lines, x=x, y=y, w=width, h=height,
                         size=size, bold=bold, color=color, leading=leading))
    return y + height


def image(i, x, y, width):
    with Image.open(photos[i]) as im:
        height = width * im.height / im.width
    pages[-1].append(dict(file=str(photos[i]), name=titles[i],
                         x=x, y=y, w=width, h=height))


page()
text("МАИ     Цифровое искусство и дизайн", 78, 70, 1200, 23)
text("Лабораторная работа № 2", 78, 290, 1100, 26, color=red)
text("Дендрарий до открытия", 74, 342, 1320, 85, True, name="Title")
text("Бойцов Иван", 78, 634, 600, 32, True)
text("М8О-415Б-23", 78, 686, 600, 25)

page()
text("Замысел серии", 76, 62, 1200, 52, True, name="Title")
for y, label, title, detail in [
    (186, "Тема", "Дендрарий", "Ворота ещё закрыты. Шляпа в лодке и инструменты на траве подсказывают, что садовник уже здесь."),
    (380, "Контраст по Иттену", "Контраст дополнительных цветов", "На фоне зелени взгляд сразу находит красный предмет в центре кадра. Сначала это ворота, затем лодка и стремянка."),
    (574, "Композиция", "Геометрическая композиция с осевой симметрией", "Вдоль центральной оси взгляд уходит к павильону. Его обрамляют створки ворот, арка моста и перекладины стремянки."),
]:
    text(label, 78, y + 6, 290, 23, color=red)
    bottom = text(title, 370, y, 1010, 33, True, name="Panel heading")
    text(detail, 370, bottom + 12, 936, 25)

page()
text("Дендрарий до открытия", 38, 90, 1300, 49, True, name="Title")
for i in range(3):
    x = 40 + i * 460
    image(i, x, 223, 440)
    text(titles[i], x, 570, 440, 27, True)
text("В каждой работе красный предмет отмечает ось симметрии.", 40, 691, 1350, 23)

for i, prompt in enumerate(prompts):
    page()
    image(i, 0, 0, 888)
    text(titles[i], 32, 686, 820, 39, True, name="Title")
    text(["Линии аллеи сходятся у ворот.",
          "Арка и её отражение образуют окружность.",
          "Стойки стремянки очерчивают трапецию."][i], 34, 747, 820, 21)
    text("Промпт для Leonardo AI", 918, 24, 500, 20, True, red)
    text(prompt, 918, 65, 496, 15)

pdf = Canvas(str(result / "arboretum.pdf"), pagesize=(W, H))
pdf.setTitle("Дендрарий до открытия")
pdf.setAuthor("Бойцов Иван")
for slide in pages:
    for obj in slide:
        x, y = obj["x"], H - obj["y"]
        if "file" in obj:
            pdf.drawImage(obj["file"], x, y - obj["h"], obj["w"], obj["h"])
        else:
            pdf.setFillColor(obj["color"])
            pdf.setFont("arialbd" if obj["bold"] else "arial", obj["size"])
            for index, line in enumerate(obj["lines"]):
                pdf.drawString(x, y - obj["size"] - index * obj["leading"], line)
    pdf.showPage()
pdf.save()
if "--layout" in sys.argv:
    print(json.dumps(pages))
