"""make_slides.py — 16:9 deck: full pipeline (floor plan → empty room → design) per room.

Every room slide shows the three pipeline stages with judge scores. Layout data
is built once and rendered twice: to the .pptx (python-pptx) and to PNG mock
images (PIL) for visual QA, since LibreOffice isn't available here.

Usage:
    python make_slides.py          -> ../stylelock_pipeline_slides.pptx
    python make_slides.py --mock   -> also writes img/runs/_slide_mocks/*.png
"""
import json
import os
import sys

from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

# ---- canvas & palette -------------------------------------------------------
SLIDE_W, SLIDE_H = 13.333, 7.5
TERRACOTTA = "B85042"
ESPRESSO = "32261F"
SAND = "E7E8D1"
SAGE = "A7BEAE"
INK = "2B2B2B"
MUTED = "6E6E6E"

THUMB_DIR = "img/runs/_deck_thumbs"
MOCK_DIR = "img/runs/_slide_mocks"
OUT_PPTX = "../stylelock_pipeline_slides.pptx"

ROOMS = [
    ("Living room",              "labeled plan: sofa, table, TV, bookshelf, fireplace",
     "img/floor_plan_1.png", "img/runs/exp_fp1_default"),
    ("Living room II",           "unlabeled architectural plan — items read from symbols",
     "img/floor_plan_2.png", "img/runs/exp_fp2_default"),
    ("Bedroom",                  "sparse plan, no fireplace",
     "img/floor_plan_3.png", "img/runs/exp_fp3_default"),
    ("Living room III",          "two sofas + two chairs, five windows",
     "img/floor_plan_4.png", "img/runs/exp_fp4_default"),
    ("Living room IV",           "angled corner walls + bay window",
     "img/floor_plan_5.png", "img/runs/exp_fp5_default"),
    ("Bedroom II",               "bed, nightstands, wardrobe, desk",
     "img/floor_plan_6.png", "img/runs/exp_fp6_bedroom"),
    ("Kitchen + dining",         "counter, sink, stove, fridge, dining set",
     "img/floor_plan_7.png", "img/runs/exp_fp7_kitchen"),
    ("Home office",              "desk under window, bookshelf, sofa",
     "img/floor_plan_8.png", "img/runs/exp_fp8_office"),
    ("Meeting room",             "conference table for 8, wall screen, whiteboard",
     "img/floor_plan_9.png", "img/runs/exp_fp9_meeting"),
    ("Kids room",                "kids bed, toy shelf, play rug, desk",
     "img/floor_plan_10.png", "img/runs/exp_fp10_kids"),
    ("Small cafe",               "service counter, pastry display, three tables",
     "img/floor_plan_11.png", "img/runs/exp_fp11_cafe"),
]

STYLES = [
    ("Warm Scandinavian", "img/runs/exp_style_scandinavian"),
    ("Dark industrial",   "img/runs/exp_style_industrial"),
    ("Japandi",           "img/runs/exp_style_japandi"),
]


# ---- helpers ----------------------------------------------------------------
def load_json(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def fmt(x):
    try:
        f = float(x)
        return str(int(f)) if f == int(f) else f"{f:.1f}"
    except (TypeError, ValueError):
        return "?"


def thumb(path, max_px=900):
    os.makedirs(THUMB_DIR, exist_ok=True)
    out = os.path.join(THUMB_DIR, path.replace("/", "_") + f"_{max_px}.jpg")
    if not os.path.exists(out):
        im = PILImage.open(path).convert("RGB")
        im.thumbnail((max_px, max_px))
        im.save(out, "JPEG", quality=88)
    return out


def fit(path, box_w, box_h):
    """Return (w, h) in inches fitting the image into the box, keeping aspect."""
    w, h = PILImage.open(path).size
    scale = min(box_w / w, box_h / h)
    return w * scale, h * scale


# ---- layout description (shared by pptx + mock renderers) -------------------
# element kinds: bg, text, image, oval, arrow
def room_slide_layout(title, subtitle, plan, empty_path, design_path,
                      e_scores, d_scores, style_note=None):
    els = [
        {"kind": "text", "x": 0.55, "y": 0.28, "w": 12.2, "h": 0.62, "text": title,
         "size": 30, "bold": True, "color": INK},
        {"kind": "text", "x": 0.55, "y": 0.88, "w": 12.2, "h": 0.4, "text": subtitle,
         "size": 13, "color": MUTED},
    ]
    cols = [
        ("1", "FLOOR PLAN", plan, None),
        ("2", "EMPTY ROOM", empty_path,
         f"structure {fmt(e_scores[0])} / 10   ·   emptiness {fmt(e_scores[1])} / 10"),
        ("3", "FINAL DESIGN" + (f" — {style_note}" if style_note else ""), design_path,
         f"placement {fmt(d_scores[0])} / 10   ·   preservation {fmt(d_scores[1])} / 10"),
    ]
    col_x = [0.55, 4.95, 9.35]
    img_w, img_top, img_h = 3.45, 2.05, 4.35
    for (num, label, img, caption), x in zip(cols, col_x):
        els.append({"kind": "oval", "x": x, "y": 1.42, "w": 0.34, "h": 0.34,
                    "fill": TERRACOTTA, "text": num})
        els.append({"kind": "text", "x": x + 0.44, "y": 1.44, "w": img_w - 0.44, "h": 0.34,
                    "text": label, "size": 13, "bold": True, "color": TERRACOTTA})
        w, h = fit(img, img_w, img_h)
        els.append({"kind": "image", "path": img,
                    "x": x + (img_w - w) / 2, "y": img_top + (img_h - h) / 2,
                    "w": w, "h": h})
        if caption:
            els.append({"kind": "text", "x": x, "y": 6.55, "w": img_w, "h": 0.35,
                        "text": caption, "size": 11.5, "color": MUTED, "align": "center"})
    for ax in (4.17, 8.57):
        els.append({"kind": "arrow", "x": ax, "y": 4.02, "w": 0.62, "h": 0.42,
                    "fill": SAGE})
    return els


def build_layouts():
    """Returns [(slide_name, background_hex, [elements])]."""
    slides = []

    # ---- cover ----
    fp1_design = "img/runs/exp_fp1_default/final_design.png"
    fp1_empty = "img/runs/exp_fp1_default/final_empty_room.png"
    els = [
        {"kind": "text", "x": 0.9, "y": 0.85, "w": 11.5, "h": 1.0, "text": "StyleLock",
         "size": 54, "bold": True, "color": "FFFFFF"},
        {"kind": "text", "x": 0.9, "y": 1.95, "w": 11.5, "h": 0.6,
         "text": "Floor plan  →  empty room  →  furnished design",
         "size": 24, "color": SAND},
        {"kind": "text", "x": 0.9, "y": 2.62, "w": 11.5, "h": 0.5,
         "text": "an image-generation pipeline with vision-judge quality control at every step",
         "size": 14, "color": SAGE},
    ]
    strip = [("img/floor_plan_1.png", "floor plan"), (fp1_empty, "empty room"),
             (fp1_design, "final design")]
    xs = [0.9, 5.17, 9.44]
    for (img, cap), x in zip(strip, xs):
        w, h = fit(img, 3.0, 3.0)
        els.append({"kind": "image", "path": img, "x": x + (3.0 - w) / 2,
                    "y": 3.55 + (3.0 - h) / 2, "w": w, "h": h})
        els.append({"kind": "text", "x": x, "y": 6.7, "w": 3.0, "h": 0.35, "text": cap,
                    "size": 12, "color": SAND, "align": "center"})
    for ax in (4.05, 8.32):
        els.append({"kind": "arrow", "x": ax, "y": 4.85, "w": 0.55, "h": 0.4,
                    "fill": TERRACOTTA})
    slides.append(("cover", ESPRESSO, els))

    # ---- method ----
    els = [
        {"kind": "text", "x": 0.55, "y": 0.35, "w": 12.2, "h": 0.7,
         "text": "How each result is made", "size": 32, "bold": True, "color": INK},
    ]
    steps = [
        ("1", "Read the plan",
         "A vision model reads the floor plan wall by wall and writes the "
         "generation prompt: room shape, window count, fixed features."),
        ("2", "Generate & judge empty rooms",
         "Several one-shot candidates (different seeds). Each is scored 0-10 on "
         "structure vs. the plan and on emptiness; the best total wins."),
        ("3", "Furnish & judge designs",
         "Edit instructions place each plan item wall by wall. Candidates are "
         "scored on placement (item-by-item vs. the plan) and preservation "
         "(architecture unchanged). Weak results get targeted fix edits that "
         "can never make the kept version worse."),
    ]
    y = 1.5
    for num, head, body in steps:
        els.append({"kind": "oval", "x": 0.75, "y": y, "w": 0.5, "h": 0.5,
                    "fill": TERRACOTTA, "text": num})
        els.append({"kind": "text", "x": 1.5, "y": y - 0.02, "w": 10.8, "h": 0.4,
                    "text": head, "size": 18, "bold": True, "color": INK})
        els.append({"kind": "text", "x": 1.5, "y": y + 0.42, "w": 10.8, "h": 1.1,
                    "text": body, "size": 13.5, "color": MUTED})
        y += 1.85
    els.append({"kind": "text", "x": 0.55, "y": 7.0, "w": 12.2, "h": 0.35,
                "text": "Scores in this deck are the judge's 0-10 grades for the kept result.",
                "size": 11, "color": MUTED})
    slides.append(("method", "FFFFFF", els))

    # ---- one slide per room ----
    for title, subtitle, plan, run_dir in ROOMS:
        er = load_json(os.path.join(run_dir, "empty_stage_report.json"))
        dr = load_json(os.path.join(run_dir, "design_stage_report.json"))
        if not (er and dr):
            print(f"skip {title}: no reports in {run_dir}")
            continue
        e, d = er["best"], dr["best"]
        els = room_slide_layout(
            title, subtitle, plan,
            os.path.join(run_dir, "final_empty_room.png"),
            os.path.join(run_dir, "final_design.png"),
            (e["structure"], e["emptiness"]), (d["placement"], d["preservation"]))
        slides.append((f"room_{os.path.basename(run_dir)}", "FFFFFF", els))

    # ---- styles comparison ----
    have = [(n, d, load_json(os.path.join(d, "design_stage_report.json")))
            for n, d in STYLES]
    have = [(n, d, r) for n, d, r in have if r]
    if have:
        els = [
            {"kind": "text", "x": 0.55, "y": 0.35, "w": 12.2, "h": 0.65,
             "text": "Same plan, three styles", "size": 30, "bold": True, "color": INK},
            {"kind": "text", "x": 0.55, "y": 1.0, "w": 12.2, "h": 0.4,
             "text": "The style parameter changes materials and mood — the layout is "
                     "still judged against the same floor plan (living room, plan 1).",
             "size": 13, "color": MUTED},
        ]
        xs = [0.55, 4.95, 9.35]
        for (name, run_dir, r), x in zip(have, xs):
            b = r["best"]
            w, h = fit(b["path"], 3.45, 4.6)
            els.append({"kind": "image", "path": b["path"], "x": x + (3.45 - w) / 2,
                        "y": 1.75 + (4.6 - h) / 2, "w": w, "h": h})
            els.append({"kind": "text", "x": x, "y": 6.5, "w": 3.45, "h": 0.4,
                        "text": name, "size": 15, "bold": True, "color": INK,
                        "align": "center"})
            els.append({"kind": "text", "x": x, "y": 6.9, "w": 3.45, "h": 0.35,
                        "text": f"placement {fmt(b['placement'])} · preservation "
                                f"{fmt(b['preservation'])}",
                        "size": 11.5, "color": MUTED, "align": "center"})
        slides.append(("styles", "FFFFFF", els))

    # ---- closing ----
    n_rooms = sum(1 for _, _, _, rd in ROOMS
                  if load_json(os.path.join(rd, "design_stage_report.json")))
    els = [
        {"kind": "text", "x": 0.9, "y": 1.1, "w": 11.5, "h": 0.8,
         "text": "Every room, one pipeline", "size": 40, "bold": True, "color": "FFFFFF"},
        {"kind": "text", "x": 0.9, "y": 2.2, "w": 11.5, "h": 0.5,
         "text": "living rooms · bedrooms · kitchen · home office · meeting room · "
                 "kids room · cafe", "size": 16, "color": SAND},
    ]
    stats = [(f"{n_rooms}", "rooms, from labeled and\nunlabeled floor plans"),
             ("2 + 2", "judge scores per stage:\nstructure/emptiness, placement/preservation"),
             ("3-6 min", "per room, end to end\n(generation + judging)")]
    xs = [0.9, 5.17, 9.44]
    for (big, small), x in zip(stats, xs):
        els.append({"kind": "text", "x": x, "y": 3.4, "w": 3.0, "h": 1.0, "text": big,
                    "size": 48, "bold": True, "color": TERRACOTTA})
        els.append({"kind": "text", "x": x, "y": 4.5, "w": 3.2, "h": 1.0, "text": small,
                    "size": 13, "color": SAND})
    els.append({"kind": "text", "x": 0.9, "y": 6.6, "w": 11.5, "h": 0.4,
                "text": "full process pages and poster-size images: stylelock_test_report.pdf "
                        "· sources: stylelock/img/runs/",
                "size": 12, "color": SAGE})
    slides.append(("closing", ESPRESSO, els))
    return slides


# ---- pptx renderer -----------------------------------------------------------
def render_pptx(slides, out_pptx=OUT_PPTX, slide_w=SLIDE_W, slide_h=SLIDE_H,
                thumb_px=900):
    prs = Presentation()
    prs.slide_width = Emu(int(slide_w * 914400))
    prs.slide_height = Emu(int(slide_h * 914400))
    blank = prs.slide_layouts[6]

    for name, bg, els in slides:
        s = prs.slides.add_slide(blank)
        r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                               prs.slide_width, prs.slide_height)
        r.fill.solid(); r.fill.fore_color.rgb = RGBColor.from_string(bg)
        r.line.fill.background()
        r.shadow.inherit = False
        for e in els:
            x, y = Inches(e["x"]), Inches(e["y"])
            w, h = Inches(e["w"]), Inches(e["h"])
            if e["kind"] == "image":
                s.shapes.add_picture(thumb(e["path"], thumb_px), x, y, w, h)
            elif e["kind"] == "text":
                tb = s.shapes.add_textbox(x, y, w, h)
                tf = tb.text_frame
                tf.word_wrap = True
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                p = tf.paragraphs[0]
                p.alignment = {"center": PP_ALIGN.CENTER,
                               "right": PP_ALIGN.RIGHT}.get(e.get("align"), PP_ALIGN.LEFT)
                run = p.add_run(); run.text = e["text"]
                f = run.font
                f.size = Pt(e["size"]); f.bold = e.get("bold", False)
                f.color.rgb = RGBColor.from_string(e.get("color", INK))
                f.name = "Calibri"
            elif e["kind"] == "oval":
                o = s.shapes.add_shape(MSO_SHAPE.OVAL, x, y, w, h)
                o.fill.solid(); o.fill.fore_color.rgb = RGBColor.from_string(e["fill"])
                o.line.fill.background()
                o.shadow.inherit = False
                tf = o.text_frame
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
                run = p.add_run(); run.text = e["text"]
                run.font.size = Pt(e.get("text_size", 14)); run.font.bold = True
                run.font.color.rgb = RGBColor.from_string("FFFFFF")
                run.font.name = "Calibri"
            elif e["kind"] == "arrow":
                shape_by_dir = {"right": MSO_SHAPE.RIGHT_ARROW,
                                "down": MSO_SHAPE.DOWN_ARROW,
                                "left": MSO_SHAPE.LEFT_ARROW,
                                "up": MSO_SHAPE.UP_ARROW}
                a = s.shapes.add_shape(shape_by_dir[e.get("dir", "right")], x, y, w, h)
                a.fill.solid(); a.fill.fore_color.rgb = RGBColor.from_string(e["fill"])
                a.line.fill.background()
                a.shadow.inherit = False
            elif e["kind"] == "rect":
                r2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
                r2.fill.solid(); r2.fill.fore_color.rgb = RGBColor.from_string(e["fill"])
                r2.line.fill.background()
                r2.shadow.inherit = False
            elif e["kind"] == "frame":
                fr = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
                fr.fill.background()
                fr.line.color.rgb = RGBColor.from_string(e["color"])
                fr.line.width = Pt(e.get("width_pt", 3))
                fr.shadow.inherit = False
            elif e["kind"] == "chip":
                c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
                try:
                    c.adjustments[0] = 0.5
                except (IndexError, ValueError):
                    pass
                c.fill.solid(); c.fill.fore_color.rgb = RGBColor.from_string(e["fill"])
                c.line.fill.background()
                c.shadow.inherit = False
                tf = c.text_frame
                tf.word_wrap = False
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
                run = p.add_run(); run.text = e["text"]
                run.font.size = Pt(e.get("text_size", 18)); run.font.bold = True
                run.font.color.rgb = RGBColor.from_string(e.get("text_color", "FFFFFF"))
                run.font.name = "Calibri"
            elif e["kind"] == "block":
                b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
                try:
                    b.adjustments[0] = 0.14
                except (IndexError, ValueError):
                    pass
                if e.get("outline"):
                    b.fill.solid(); b.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
                    b.line.color.rgb = RGBColor.from_string(e["outline"])
                    b.line.width = Pt(2.5)
                else:
                    b.fill.solid(); b.fill.fore_color.rgb = RGBColor.from_string(e["fill"])
                    b.line.fill.background()
                b.shadow.inherit = False
                tf = b.text_frame
                tf.word_wrap = True
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf.margin_left = tf.margin_right = Inches(0.06)
                tf.margin_top = tf.margin_bottom = Inches(0.03)
                p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
                run = p.add_run(); run.text = e["title"]
                run.font.size = Pt(e.get("title_size", 18)); run.font.bold = True
                run.font.color.rgb = RGBColor.from_string(e.get("text_color", INK))
                run.font.name = "Calibri"
                if e.get("sub"):
                    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
                    r2_ = p2.add_run(); r2_.text = e["sub"]
                    r2_.font.size = Pt(e.get("sub_size", 14))
                    r2_.font.color.rgb = RGBColor.from_string(e.get("text_color", INK))
                    r2_.font.name = "Calibri"
            elif e["kind"] == "line":
                ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x, y,
                                            Inches(e["x2"]), Inches(e["y2"]))
                ln.line.color.rgb = RGBColor.from_string(e["color"])
                ln.line.width = Pt(e.get("width_pt", 2.5))
                ln.shadow.inherit = False
    prs.save(out_pptx)
    print(f"wrote {out_pptx} ({os.path.getsize(out_pptx)/1e6:.1f} MB, {len(slides)} slides)")


# ---- PIL mock renderer (visual QA without LibreOffice) -----------------------
def _mock_font(size_pt, bold=False, S=100):
    px = max(8, int(size_pt * S / 72))
    path = ("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
            else "/System/Library/Fonts/Supplemental/Arial.ttf")
    try:
        return ImageFont.truetype(path, px)
    except OSError:
        return ImageFont.load_default()


def render_mocks(slides, mock_dir=MOCK_DIR, slide_w=SLIDE_W, slide_h=SLIDE_H, S=100):
    os.makedirs(mock_dir, exist_ok=True)
    for i, (name, bg, els) in enumerate(slides):
        im = PILImage.new("RGB", (int(slide_w * S), int(slide_h * S)), f"#{bg}")
        d = ImageDraw.Draw(im)
        for e in els:
            x, y, w, h = (int(e[k] * S) for k in ("x", "y", "w", "h"))
            if e["kind"] == "image":
                pic = PILImage.open(thumb(e["path"])).resize((w, h))
                im.paste(pic, (x, y))
            elif e["kind"] == "text":
                f = _mock_font(e["size"], e.get("bold", False), S)
                tw = d.textbbox((0, 0), e["text"], font=f)[2]
                # crude word wrap
                text = e["text"]
                if tw > w:
                    words, lines, cur = text.split(), [], ""
                    for word in words:
                        t = (cur + " " + word).strip()
                        if d.textbbox((0, 0), t, font=f)[2] <= w:
                            cur = t
                        else:
                            lines.append(cur); cur = word
                    lines.append(cur)
                    text = "\n".join(lines)
                if e.get("align") == "center":
                    bb = d.multiline_textbbox((0, 0), text, font=f)
                    d.multiline_text((x + (w - bb[2]) / 2, y), text,
                                     fill=f"#{e.get('color', INK)}", font=f, align="center")
                elif e.get("align") == "right":
                    bb = d.multiline_textbbox((0, 0), text, font=f)
                    d.multiline_text((x + w - bb[2], y), text,
                                     fill=f"#{e.get('color', INK)}", font=f, align="right")
                else:
                    d.multiline_text((x, y), text, fill=f"#{e.get('color', INK)}", font=f)
            elif e["kind"] == "oval":
                d.ellipse((x, y, x + w, y + h), fill=f"#{e['fill']}")
                f = _mock_font(e.get("text_size", 14), True, S)
                bb = d.textbbox((0, 0), e["text"], font=f)
                d.text((x + (w - bb[2]) / 2, y + (h - bb[3]) / 2 - 2), e["text"],
                       fill="white", font=f)
            elif e["kind"] == "arrow":
                direction = e.get("dir", "right")
                if direction == "right":
                    pts = [(x, y + h * 0.28), (x + w * 0.6, y + h * 0.28),
                           (x + w * 0.6, y), (x + w, y + h / 2),
                           (x + w * 0.6, y + h), (x + w * 0.6, y + h * 0.72),
                           (x, y + h * 0.72)]
                elif direction == "left":
                    pts = [(x + w, y + h * 0.28), (x + w * 0.4, y + h * 0.28),
                           (x + w * 0.4, y), (x, y + h / 2),
                           (x + w * 0.4, y + h), (x + w * 0.4, y + h * 0.72),
                           (x + w, y + h * 0.72)]
                elif direction == "down":
                    pts = [(x + w * 0.28, y), (x + w * 0.28, y + h * 0.6),
                           (x, y + h * 0.6), (x + w / 2, y + h),
                           (x + w, y + h * 0.6), (x + w * 0.72, y + h * 0.6),
                           (x + w * 0.72, y)]
                else:  # up
                    pts = [(x + w * 0.28, y + h), (x + w * 0.28, y + h * 0.4),
                           (x, y + h * 0.4), (x + w / 2, y),
                           (x + w, y + h * 0.4), (x + w * 0.72, y + h * 0.4),
                           (x + w * 0.72, y + h)]
                d.polygon(pts, fill=f"#{e['fill']}")
            elif e["kind"] == "rect":
                d.rectangle((x, y, x + w, y + h), fill=f"#{e['fill']}")
            elif e["kind"] == "frame":
                lw = max(2, int(e.get("width_pt", 3) * S / 72))
                d.rectangle((x, y, x + w, y + h), outline=f"#{e['color']}", width=lw)
            elif e["kind"] == "chip":
                rad = int(h / 2)
                d.rounded_rectangle((x, y, x + w, y + h), radius=rad, fill=f"#{e['fill']}")
                f = _mock_font(e.get("text_size", 18), True, S)
                bb = d.textbbox((0, 0), e["text"], font=f)
                d.text((x + (w - bb[2]) / 2, y + (h - bb[3]) / 2 - bb[1]), e["text"],
                       fill=f"#{e.get('text_color', 'FFFFFF')}", font=f)
            elif e["kind"] == "block":
                rad = max(6, int(h * 0.14))
                if e.get("outline"):
                    d.rounded_rectangle((x, y, x + w, y + h), radius=rad,
                                        fill="white", outline=f"#{e['outline']}",
                                        width=max(2, int(2.5 * S / 72)))
                else:
                    d.rounded_rectangle((x, y, x + w, y + h), radius=rad,
                                        fill=f"#{e['fill']}")
                color = f"#{e.get('text_color', INK)}"
                ft = _mock_font(e.get("title_size", 18), True, S)
                bt = d.textbbox((0, 0), e["title"], font=ft)
                lines = [(e["title"], ft, bt)]
                if e.get("sub"):
                    fs2 = _mock_font(e.get("sub_size", 14), False, S)
                    bs = d.textbbox((0, 0), e["sub"], font=fs2)
                    lines.append((e["sub"], fs2, bs))
                total_h = sum(b[3] for _, _, b in lines) + (len(lines) - 1) * int(0.06 * S)
                ty = y + (h - total_h) / 2
                for txt, fnt, bb2 in lines:
                    d.text((x + (w - bb2[2]) / 2, ty), txt, fill=color, font=fnt)
                    ty += bb2[3] + int(0.06 * S)
            elif e["kind"] == "line":
                d.line((x, y, int(e["x2"] * S), int(e["y2"] * S)),
                       fill=f"#{e['color']}", width=max(2, int(e.get("width_pt", 2.5) * S / 72)))
        im.save(os.path.join(mock_dir, f"slide{i+1:02d}_{name}.png"))
    print(f"mocks -> {mock_dir}")


if __name__ == "__main__":
    slides = build_layouts()
    render_pptx(slides)
    if "--mock" in sys.argv:
        render_mocks(slides)
