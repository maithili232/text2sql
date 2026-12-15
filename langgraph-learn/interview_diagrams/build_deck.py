"""
Builds a lean 4-slide deck (title, both diagrams, one takeaways slide) — a visual
aid to have on hand if asked to sketch the architecture, not a full narrated script.
The detailed decision cards / Q&A / weaknesses stay in the study artifact on purpose.

Run: python build_deck.py
Output: caylex_interview_deck.pptx (same folder)
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent

PAPER = RGBColor(0xF6, 0xF3, 0xEC)
INK = RGBColor(0x21, 0x1D, 0x17)
INK_SOFT = RGBColor(0x6B, 0x64, 0x59)
ACCENT = RGBColor(0x2F, 0x6F, 0x5E)
RULE = RGBColor(0xDD, 0xD6, 0xC6)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


def add_slide():
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = PAPER
    return slide


def add_textbox(slide, left, top, width, height, text, size, color, bold=False,
                 italic=False, align=PP_ALIGN.LEFT, font="Georgia", anchor=None):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    if anchor is not None:
        tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    return box


def add_centered_image(slide, image_path, max_w, max_h, top_pad=Inches(0.5)):
    with Image.open(image_path) as im:
        px_w, px_h = im.size
    ratio = px_w / px_h
    box_ratio = max_w / max_h
    if ratio > box_ratio:
        w = max_w
        h = Emu(int(max_w / ratio))
    else:
        h = max_h
        w = Emu(int(max_h * ratio))
    left = Emu(int((SLIDE_W - w) / 2))
    top = Emu(int(top_pad + (max_h - h) / 2))
    slide.shapes.add_picture(str(image_path), left, top, width=w, height=h)


# ---------------------------------------------------------------------------
# Slide 1 — Title
# ---------------------------------------------------------------------------
s1 = add_slide()
add_textbox(s1, Inches(1), Inches(2.7), Inches(11.33), Inches(1.2),
            "BIRD Text-to-SQL Eval Harness", 40, INK, bold=True, align=PP_ALIGN.CENTER)
add_textbox(s1, Inches(1), Inches(3.7), Inches(11.33), Inches(0.6),
            "Architecture Deep Dive", 22, ACCENT, italic=True, align=PP_ALIGN.CENTER)
add_textbox(s1, Inches(1), Inches(4.3), Inches(11.33), Inches(0.5),
            "Caylex.ai — Founding Engineer Interview", 15, INK_SOFT, align=PP_ALIGN.CENTER)

# a thin rule under the title block
line = s1.shapes.add_connector(1, Inches(5.17), Inches(3.55), Inches(8.17), Inches(3.55))
line.line.color.rgb = ACCENT
line.line.width = Pt(1.5)

# ---------------------------------------------------------------------------
# Slide 2 — Architecture pipeline diagram (title baked into the image itself)
# ---------------------------------------------------------------------------
s2 = add_slide()
add_centered_image(s2, HERE / "architecture_pipeline.png",
                    max_w=Inches(12.33), max_h=Inches(6.5), top_pad=Inches(0.5))

# ---------------------------------------------------------------------------
# Slide 3 — Agent graph shapes diagram (title baked into the image itself)
# ---------------------------------------------------------------------------
s3 = add_slide()
add_centered_image(s3, HERE / "agent_graph_shapes.png",
                    max_w=Inches(12.33), max_h=Inches(7.0), top_pad=Inches(0.3))

# ---------------------------------------------------------------------------
# Slide 4 — Takeaways (lean, not a script)
# ---------------------------------------------------------------------------
s4 = add_slide()
add_textbox(s4, Inches(0.9), Inches(0.6), Inches(11.5), Inches(0.7),
            "Four Things Worth Remembering", 28, INK, bold=True)

takeaways = [
    "Architecture is the only variable under test — every agent targets the same underlying model.",
    "Execution accuracy, not string match — gold and predicted SQL both run; row sets are compared.",
    "Every agent/model comparison runs on an identical, seed-pinned, difficulty-stratified question set.",
    "baseline_anonymized isolates one question: is the model reasoning from structure, or recalling memorized schema names?",
]

top = Inches(1.7)
for t in takeaways:
    box = s4.shapes.add_textbox(Inches(1.1), top, Inches(11.0), Inches(1.0))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run_bullet = p.add_run()
    run_bullet.text = "—  "
    run_bullet.font.size = Pt(18)
    run_bullet.font.color.rgb = ACCENT
    run_bullet.font.bold = True
    run_bullet.font.name = "Georgia"
    run_text = p.add_run()
    run_text.text = t
    run_text.font.size = Pt(18)
    run_text.font.color.rgb = INK
    run_text.font.name = "Georgia"
    top = Emu(int(top + Inches(1.15)))

out_path = HERE / "caylex_interview_deck.pptx"
prs.save(str(out_path))
print(f"Saved {out_path}")
