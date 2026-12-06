"""시범용 가상 문서를 만든다(실제 회사·사건 아님). full 가상환경에서 실행."""
import sys
from pathlib import Path
import pymupdf as fitz
import openpyxl
from docx import Document
from docx.shared import Inches
from pptx import Presentation
from pptx.util import Inches as PI

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
FONT = r"C:\Windows\Fonts\malgun.ttf"

TITLE = "2026년 지식재산팀 상반기 예산 집행 보고(가상)"
ROWS = [("항목", "예산(만 원)", "집행(만 원)", "집행률"),
        ("국내 출원", "4,800", "3,960", "82.5%"),
        ("해외 출원(PCT)", "9,200", "6,440", "70.0%"),
        ("심판·소송 대응", "3,000", "3,125", "104.2%"),
        ("선행기술 조사", "1,200", "870", "72.5%"),
        ("합계", "18,200", "14,395", "79.1%")]
PARA = ("상반기 집행률은 79.1%입니다. 심판·소송 대응 항목은 3월 무효심판 대응으로 예산을 "
        "125만 원 넘었습니다. 하반기에는 해외 출원 일정을 앞당겨 집행률을 맞출 계획입니다.")
BULLETS = ["3월 무효심판 답변서 제출(대리인 비용 포함)", "PCT 국내단계 진입 4건 예정", "선행기술 조사 외주 단가 재협상"]

# 1) 막대그래프 이미지(그림 속 숫자는 글자층이 없다)
pdfimg = fitz.open(); pg = pdfimg.new_page(width=420, height=240)
vals = [82.5, 70.0, 104.2, 72.5]
for i, v in enumerate(vals):
    x = 40 + i * 95; h = v * 1.6
    pg.draw_rect(fitz.Rect(x, 210 - h, x + 60, 210), color=(0.2, 0.3, 0.6), fill=(0.3, 0.45, 0.8))
    pg.insert_text((x + 8, 205 - h), f"{v}%", fontsize=11, fontfile=FONT, fontname="mg")
pg.insert_text((40, 232), "항목별 집행률(그림)", fontsize=11, fontfile=FONT, fontname="mg")
pix = pg.get_pixmap(dpi=150); chart = out / "chart.png"; pix.save(chart)

# 2) DOCX
d = Document(); d.add_heading(TITLE, 0); d.add_heading("1. 요약", 1); d.add_paragraph(PARA)
d.add_heading("2. 항목별 집행", 1)
t = d.add_table(rows=len(ROWS), cols=4); t.style = "Table Grid"
for r, row in enumerate(ROWS):
    for c, v in enumerate(row): t.cell(r, c).text = v
d.add_heading("3. 주요 일정", 1)
for b in BULLETS: d.add_paragraph(b, style="List Bullet")
d.add_heading("4. 그림", 1); d.add_picture(str(chart), width=Inches(4))
d.save(out / "report.docx")

# 3) XLSX
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "집행"
for row in ROWS: ws.append(list(row))
ws2 = wb.create_sheet("일정"); ws2.append(["월", "일정"]); [ws2.append([f"{i+3}월", b]) for i, b in enumerate(BULLETS)]
wb.save(out / "budget.xlsx")

# 4) PPTX
p = Presentation(); s = p.slides.add_slide(p.slide_layouts[0]); s.shapes.title.text = TITLE; s.placeholders[1].text = "지식재산팀 · 2026. 7."
s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = "주요 일정"; s.placeholders[1].text = "\n".join(BULLETS)
s = p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text = "항목별 집행"
tb = s.shapes.add_table(len(ROWS), 4, PI(0.5), PI(1.5), PI(9), PI(3)).table
for r, row in enumerate(ROWS):
    for c, v in enumerate(row): tb.cell(r, c).text = v
s.notes_slide.notes_text_frame.text = "발표자 메모: 심판 비용 초과 사유를 먼저 설명"
p.save(out / "slides.pptx")

# 5) 텍스트 PDF (2쪽: 본문+표, 그림)
doc = fitz.open(); page = doc.new_page()
y = 60
page.insert_text((50, y), TITLE, fontsize=15, fontfile=FONT, fontname="mg"); y += 34
page.insert_text((50, y), "1. 요약", fontsize=12, fontfile=FONT, fontname="mg"); y += 20
page.insert_textbox(fitz.Rect(50, y, 545, y + 60), PARA, fontsize=10, fontfile=FONT, fontname="mg"); y += 70
page.insert_text((50, y), "2. 항목별 집행", fontsize=12, fontfile=FONT, fontname="mg"); y += 14
xs = [50, 200, 310, 420, 545]
for row in ROWS:
    for c, v in enumerate(row):
        page.draw_rect(fitz.Rect(xs[c], y, xs[c + 1], y + 22), color=(0, 0, 0), width=0.6)
        page.insert_text((xs[c] + 6, y + 15), v, fontsize=10, fontfile=FONT, fontname="mg")
    y += 22
y += 24
page.insert_text((50, y), "3. 주요 일정", fontsize=12, fontfile=FONT, fontname="mg"); y += 18
for b in BULLETS:
    page.insert_text((60, y), "• " + b, fontsize=10, fontfile=FONT, fontname="mg"); y += 16
page2 = doc.new_page()
page2.insert_text((50, 60), "4. 그림", fontsize=12, fontfile=FONT, fontname="mg")
page2.insert_image(fitz.Rect(50, 80, 470, 320), filename=str(chart))
doc.subset_fonts()
doc.save(out / "report.pdf", garbage=4, deflate=True)
doc.save(out / "회의 자료 2026.pdf", garbage=4, deflate=True)  # 파일명 띄어쓰기 시험용

# 6) 스캔 PDF: 각 쪽을 그림으로만(글자층 없음)
scan = fitz.open()
for pg_ in fitz.open(out / "report.pdf"):
    pm = pg_.get_pixmap(dpi=150)
    np_ = scan.new_page(width=pg_.rect.width, height=pg_.rect.height)
    np_.insert_image(np_.rect, stream=pm.tobytes("jpeg", jpg_quality=70))
scan.save(out / "scanned.pdf", garbage=4, deflate=True)
print("ok", sorted(x.name for x in out.iterdir()))
