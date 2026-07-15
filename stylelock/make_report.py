"""make_report.py — compile all floor-plan pipeline test results into one PDF.

For every pipeline run it shows the full process: the floor plan, the generation
prompt, every empty-room candidate with its structure/emptiness scores, the
winning empty room, the furnish instruction, every design candidate with its
placement/preservation scores, any fix rounds, and the final design. Plus the
repair stress-test and the candidate-spread test.

Usage:  python make_report.py            -> ../stylelock_test_report.pdf
"""
import json
import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

OUT_PDF = "../stylelock_test_report.pdf"
THUMB_DIR = "img/runs/_report_thumbs"
PAGE_W = letter[0] - 1.4 * inch          # usable width with our margins

ACCENT = colors.HexColor("#1a4f8b")
GRAY = colors.HexColor("#555555")
LIGHT = colors.HexColor("#f2f4f7")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("h1x", parent=styles["Heading1"], textColor=ACCENT, spaceBefore=6)
H2 = ParagraphStyle("h2x", parent=styles["Heading2"], textColor=ACCENT, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("bodyx", parent=styles["Normal"], fontSize=9.5, leading=13)
CAP = ParagraphStyle("capx", parent=styles["Normal"], fontSize=8, leading=10,
                     textColor=GRAY, alignment=TA_CENTER)
MONO = ParagraphStyle("monox", parent=styles["Normal"], fontName="Courier",
                      fontSize=7.5, leading=9.5, textColor=colors.HexColor("#222222"))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def thumb(path, max_px=640, quality=82):
    """Downscaled JPEG copy so the PDF stays small."""
    os.makedirs(THUMB_DIR, exist_ok=True)
    key = path.replace("/", "_").replace("\\", "_") + f"_{max_px}_{quality}.jpg"
    out = os.path.join(THUMB_DIR, key)
    if not os.path.exists(out):
        im = PILImage.open(path)
        im = im.convert("RGB")
        im.thumbnail((max_px, max_px))
        im.save(out, "JPEG", quality=quality)
    return out


def img_flowable(path, width_in, max_px=640, quality=82):
    t = thumb(path, max_px, quality)
    w, h = PILImage.open(t).size
    width = width_in * inch
    return Image(t, width=width, height=width * h / w)


def image_row(entries, img_w=2.05):
    """entries = [(path, caption_html)]; renders images with captions underneath."""
    per_row = max(1, int(PAGE_W / (img_w * inch + 6)))
    flows = []
    for i in range(0, len(entries), per_row):
        chunk = entries[i:i + per_row]
        imgs = [img_flowable(p, img_w) for p, _ in chunk]
        caps = [Paragraph(c, CAP) for _, c in chunk]
        t = Table([imgs, caps], colWidths=[img_w * inch + 6] * len(chunk))
        t.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
            ("TOPPADDING", (0, 1), (-1, 1), 2),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
        ]))
        flows.append(t)
    return flows


def prompt_block(label, text, limit=800):
    text = text or ""
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + " [...]"
    inner = Paragraph(f"<b>{esc(label)}</b><br/>{esc(text)}", MONO)
    t = Table([[inner]], colWidths=[PAGE_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d5dbe3")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def load_json(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def fmt(x, nd=1):
    try:
        f = float(x)
        return str(int(f)) if f == int(f) else f"{f:.{nd}f}"
    except (TypeError, ValueError):
        return "?"


def pipeline_section(story, title, run_dir, floorplan, note=None):
    er = load_json(os.path.join(run_dir, "empty_stage_report.json"))
    dr = load_json(os.path.join(run_dir, "design_stage_report.json"))
    pr = load_json(os.path.join(run_dir, "pipeline_report.json"))
    if not (er and dr):
        return

    story.append(Paragraph(title, H1))
    meta = f"run folder: {esc(run_dir)}"
    if pr:
        meta += f" &nbsp;|&nbsp; total time: {pr['elapsed_seconds']} s"
    story.append(Paragraph(meta, BODY))
    if note:
        story.append(Paragraph(note, BODY))
    story.append(Spacer(1, 6))

    # 1. floor plan
    story.append(Paragraph("1 · Input floor plan", H2))
    story.append(img_flowable(floorplan, 2.9, max_px=800))
    story.append(Spacer(1, 4))

    # 2. empty-room stage
    story.append(Paragraph("2 · Floor plan → empty room (best-of-N, one-shot generations)", H2))
    if er.get("prompts"):
        story.append(prompt_block("generation prompt (variant 0):", er["prompts"][0]))
        story.append(Spacer(1, 6))
    best_e = er["best"]
    entries = []
    for c in er["candidates"]:
        star = " ← <b>best</b>" if c["path"] == best_e["path"] else ""
        entries.append((c["path"],
                        f"#{c['index']} · seed {c['seed']} · structure {fmt(c['structure'])} · "
                        f"emptiness {fmt(c['emptiness'])}{star}"))
    for f in image_row(entries):
        story.append(f)
    extra = " (early-stopped once a candidate cleared the bar)" if len(er["candidates"]) < er["settings"]["n_candidates"] else ""
    story.append(Paragraph(
        f"Each candidate is scored 0-10 on <b>structure</b> (matches the plan's walls/windows/"
        f"fireplace, believable geometry) and <b>emptiness</b> (no furniture or decor). "
        f"Winner: structure {fmt(best_e['structure'])}, emptiness {fmt(best_e['emptiness'])}{extra}.", BODY))
    story.append(Spacer(1, 4))

    # 3. design stage
    story.append(Paragraph("3 · Empty room → furnished design (scored candidates + safe fixes)", H2))
    fc = dr["furnish_candidates"]
    if fc and fc[0].get("instruction"):
        story.append(prompt_block("furnish instruction (written by a vision model that sees plan + room):",
                                  fc[0]["instruction"]))
        story.append(Spacer(1, 6))
    best_d = dr["best"]
    entries = []
    for c in fc:
        star = " ← <b>best</b>" if c["path"] == best_d["path"] else ""
        entries.append((c["path"],
                        f"candidate {c.get('candidate', '?')} · seed {c.get('seed', '?')} · "
                        f"placement {fmt(c['placement'])} · preservation {fmt(c['preservation'])}{star}"))
    for f in image_row(entries, img_w=2.4):
        story.append(f)
    if dr.get("fix_history"):
        story.append(Paragraph("Targeted fix rounds (edit from best version, kept only if the score improves):", BODY))
        entries = []
        for h in dr["fix_history"]:
            star = " ← <b>best</b>" if h["path"] == best_d["path"] else ""
            entries.append((h["path"],
                            f"fix round {h['round']} · placement {fmt(h['placement'])} · "
                            f"preservation {fmt(h['preservation'])}{star}"))
        for f in image_row(entries, img_w=2.4):
            story.append(f)
    if dr.get("note"):
        story.append(Paragraph(f"<i>note: {esc(dr['note'])}</i>", BODY))
    story.append(Spacer(1, 4))

    # 4. final
    t = Table([[img_flowable(os.path.join(run_dir, "final_empty_room.png"), 2.55),
                img_flowable(os.path.join(run_dir, "final_design.png"), 2.55)],
               [Paragraph("final empty room", CAP), Paragraph("final design", CAP)]],
              colWidths=[PAGE_W / 2] * 2)
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(KeepTogether([
        Paragraph("4 · Final result", H2),
        t,
        Paragraph(
            f"Final scores — empty room: structure {fmt(best_e['structure'])} / emptiness "
            f"{fmt(best_e['emptiness'])}; design: placement {fmt(best_d['placement'])} / "
            f"preservation {fmt(best_d['preservation'])} (weighted total {fmt(best_d['total'], 2)}).",
            BODY),
    ]))
    story.append(PageBreak())


def repair_section(story):
    rr = load_json("img/runs/exp_repair/repair_report.json")
    if not rr:
        return
    story.append(Paragraph("Stress test — repairing a flawed design by image editing", H1))
    story.append(Paragraph(
        "Input: the OLD pipeline's furnished output for floor plan 1 (missing TV and fireplace, "
        "sofa wrapping two walls, two armchairs the plan never asked for). The new fix loop edits "
        "only the reported problems, always starts from the best version so far, writes every edit "
        "to a new file, and keeps an edit only if the judge's score improves — so the result can "
        "never end up worse than the input.", BODY))
    story.append(Spacer(1, 6))

    entries = [(rr["start"]["path"],
                f"start · placement {fmt(rr['start']['rescored']['placement'])} · "
                f"preservation {fmt(rr['start']['rescored']['preservation'])} · "
                f"total {fmt(rr['start']['rescored']['total'], 2)}")]
    for h in rr["history"]:
        star = " ← <b>best</b>" if h["path"] == rr.get("best_rescored") else ""
        entries.append((h["path"],
                        f"fix round {h['round']} · placement {fmt(h['rescored']['placement'])} · "
                        f"preservation {fmt(h['rescored']['preservation'])} · "
                        f"total {fmt(h['rescored']['total'], 2)}{star}"))
    for f in image_row(entries, img_w=2.4):
        story.append(f)

    if rr["history"] and rr["history"][0].get("instruction"):
        story.append(prompt_block("example fix instruction (round 1):", rr["history"][0]["instruction"]))
        story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The trajectory shows both mechanisms: real progress is detected (round 1: every plan item "
        "restored — fireplace, TV, straightened sofa) and a worse edit (round 2, extra furniture) "
        "is simply discarded instead of overwriting the good version. The floor plan requires a "
        "fireplace, so its appearance is intentional and not counted as an architecture change.", BODY))
    story.append(PageBreak())


def spread_section(story):
    er = load_json("img/runs/exp_spread/empty_stage_report.json")
    if not er:
        return
    story.append(Paragraph("Stability test — 4 empty-room candidates, no early stop", H1))
    story.append(Paragraph(
        "All four one-shot generations for floor plan 1 (different seeds, two prompt phrasings) "
        "were scored with no early stopping, to measure how stable the new generation prompt is "
        "and whether the judge separates candidates. All four scored a perfect structure/emptiness "
        "— the instability of the old pipeline (decorated rooms, broken walls) did not reproduce; "
        "a close top-2 is settled by a direct A/B comparison.", BODY))
    story.append(Spacer(1, 6))
    best = er["best"]
    entries = []
    for c in er["candidates"]:
        star = " ← <b>best</b> (A/B tiebreak)" if c["path"] == best["path"] else ""
        entries.append((c["path"],
                        f"#{c['index']} · seed {c['seed']} · structure {fmt(c['structure'])} · "
                        f"emptiness {fmt(c['emptiness'])}{star}"))
    for f in image_row(entries):
        story.append(f)
    story.append(PageBreak())


STYLE_RUNS = [
    ("Warm Scandinavian", "img/runs/exp_style_scandinavian"),
    ("Dark industrial loft", "img/runs/exp_style_industrial"),
    ("Japandi", "img/runs/exp_style_japandi"),
]


def styles_section(story):
    reports = [(name, d, load_json(os.path.join(d, "design_stage_report.json")))
               for name, d in STYLE_RUNS]
    reports = [(n, d, r) for n, d, r in reports if r]
    if not reports:
        return
    story.append(Paragraph("Style variations — same room, same layout, three styles", H1))
    story.append(Paragraph(
        "The design stage takes an optional interior-style description. It changes materials, "
        "colors and mood only — the placement judge still checks every furniture item against "
        "the same floor plan (floor plan 1), so the layout cannot drift while restyling. "
        "Base room: the winning empty room from exp_fp1_default.", BODY))
    story.append(Spacer(1, 6))
    entries = []
    for name, d, r in reports:
        b = r["best"]
        entries.append((b["path"],
                        f"<b>{esc(name)}</b> · placement {fmt(b['placement'])} · "
                        f"preservation {fmt(b['preservation'])}"))
    for f in image_row(entries, img_w=2.4):
        story.append(f)
    ex = reports[1] if len(reports) > 1 else reports[0]
    instr = ex[2]["furnish_candidates"][0].get("instruction", "")
    story.append(prompt_block(f"example furnish instruction ({ex[0]}):", instr))
    story.append(PageBreak())


def gallery_section(story, runs):
    story.append(Paragraph("Gallery — final designs (full width, poster-ready)", H1))
    story.append(Paragraph(
        "Every final design at large size, one per page, followed by the empty-room gallery. "
        "Source PNGs (1024×1024) live in the run folders listed in each caption.", BODY))

    items = []
    for title, run_dir, floorplan, _ in runs:
        dr = load_json(os.path.join(run_dir, "design_stage_report.json"))
        p = os.path.join(run_dir, "final_design.png")
        if dr and os.path.exists(p):
            b = dr["best"]
            room = title.split("—")[1].strip() if "—" in title else title
            items.append((p, f"{esc(os.path.basename(floorplan))} · {esc(room)} · "
                             f"placement {fmt(b['placement'])} / preservation {fmt(b['preservation'])} "
                             f"· {esc(p)}"))
    for name, d in STYLE_RUNS:
        r = load_json(os.path.join(d, "design_stage_report.json"))
        if r:
            b = r["best"]
            items.append((b["path"], f"floor_plan_1.png · living room, {esc(name)} · "
                                     f"placement {fmt(b['placement'])} / preservation "
                                     f"{fmt(b['preservation'])} · {esc(b['path'])}"))
    for p, cap in items:
        story.append(KeepTogether([
            img_flowable(p, 6.4, max_px=1100, quality=88),
            Spacer(1, 4),
            Paragraph(cap, CAP),
        ]))
        story.append(Spacer(1, 14))

    story.append(PageBreak())
    story.append(Paragraph("Gallery — empty rooms (stage-1 winners)", H1))
    entries = []
    for title, run_dir, floorplan, _ in runs:
        er = load_json(os.path.join(run_dir, "empty_stage_report.json"))
        p = os.path.join(run_dir, "final_empty_room.png")
        if er and os.path.exists(p):
            b = er["best"]
            entries.append((p, f"{esc(os.path.basename(floorplan))} · structure "
                               f"{fmt(b['structure'])} / emptiness {fmt(b['emptiness'])}"))
    for f in image_row(entries, img_w=3.05):
        story.append(f)


def summary_table(story, runs):
    story.append(Paragraph("Summary of all runs", H2))
    rows = [["run", "floor plan", "time", "empty room\nstructure / emptiness",
             "design\nplacement / preservation"]]
    for title, run_dir, floorplan, _ in runs:
        er = load_json(os.path.join(run_dir, "empty_stage_report.json"))
        dr = load_json(os.path.join(run_dir, "design_stage_report.json"))
        pr = load_json(os.path.join(run_dir, "pipeline_report.json"))
        if not (er and dr):
            continue
        rows.append([os.path.basename(run_dir),
                     os.path.basename(floorplan),
                     f"{pr['elapsed_seconds']:.0f} s" if pr else "—",
                     f"{fmt(er['best']['structure'])} / {fmt(er['best']['emptiness'])}",
                     f"{fmt(dr['best']['placement'])} / {fmt(dr['best']['preservation'])}"])
    rr = load_json("img/runs/exp_repair/repair_report.json")
    if rr:
        rows.append(["exp_repair", "floor_plan_1.png", "—",
                     "(legacy flawed input)",
                     f"total {fmt(rr['start']['rescored']['total'], 2)} → "
                     f"{fmt(max(h['rescored']['total'] for h in rr['history']), 2)}"])
    t = Table(rows, colWidths=[1.35 * inch, 1.25 * inch, 0.65 * inch, 1.7 * inch, 1.85 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d2dd")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)


def build():
    runs = [
        ("Floor plan 1 — labeled living room (sofa / table / TV / bookshelf / fireplace)",
         "img/runs/exp_fp1_default", "img/floor_plan_1.png", None),
        ("Floor plan 2 — unlabeled architectural plan (items inferred from symbols)",
         "img/runs/exp_fp2_default", "img/floor_plan_2.png", None),
        ("Floor plan 3 — bedroom (bed, nightstands, two chairs)",
         "img/runs/exp_fp3_default", "img/floor_plan_3.png", None),
        ("Floor plan 4 — two sofas + two chairs, fireplace opposite the doors",
         "img/runs/exp_fp4_default", "img/floor_plan_4.png",
         "The plan asks for five windows across three walls — hard to satisfy in one shot. This "
         "run shows best-of-N doing real work: the four candidates scored 4 / 4 / 7 / 7 on "
         "structure (each with concrete window-count issues), no candidate cleared the early-stop "
         "bar, and the winner was settled by a direct A/B comparison of the top two."),
        ("Floor plan 5 — angled corner walls + bay window (hard geometry)",
         "img/runs/exp_fp5_default", "img/floor_plan_5.png",
         "On this run the judge caught a furnish candidate whose fireplace vanished during the "
         "edit (preservation capped at 4) and selection returned the intact candidate instead — "
         "this is the failure mode the two-score judge exists for."),
        ("Floor plan 6 — bedroom (bed, nightstands, wardrobe, desk; no fireplace)",
         "img/runs/exp_fp6_bedroom", "img/floor_plan_6.png",
         "Floor plans 6-8 are drawn programmatically (draw_floorplans.py) to test room variety: "
         "different purposes, no fireplaces."),
        ("Floor plan 7 — kitchen + dining room (counter, sink, stove, fridge, dining set)",
         "img/runs/exp_fp7_kitchen", "img/floor_plan_7.png", None),
        ("Floor plan 8 — home office (desk, office chair, bookshelf, sofa)",
         "img/runs/exp_fp8_office", "img/floor_plan_8.png", None),
    ]

    doc = SimpleDocTemplate(OUT_PDF, pagesize=letter,
                            leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.6 * inch,
                            title="StyleLock floor-plan pipeline — test report")
    story = []

    story.append(Paragraph("StyleLock floor-plan pipeline — test report", styles["Title"]))
    story.append(Paragraph(
        "Pipeline: floor plan → empty room → furnished design, with vision-judge quality control "
        "at every step.", BODY))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Stage 1</b> generates N one-shot empty-room candidates (varied seeds and prompt "
        "phrasings, furniture in the negative prompt) and scores each 0-10 on <b>structure</b> "
        "(does the room match the plan's architecture?) and <b>emptiness</b> (is it truly bare?); "
        "the best weighted total (0.6/0.4) wins. There is no edit loop in this stage — editing an "
        "almost-right room kept breaking it. <b>Stage 2</b> furnishes the winner with an "
        "instruction written by a vision model that reads the plan wall-by-wall, generates "
        "several candidates, and scores each on <b>placement</b> (every plan item present on its "
        "wall, no extras — computed item-by-item) and <b>preservation</b> (architecture unchanged "
        "vs. the empty reference, with a hard cap if a built-in appears or disappears). If scores "
        "fall short, targeted fix edits repair only the reported issues, always branching from "
        "the best version so far — a worse edit is discarded, so results never regress.", BODY))
    story.append(Spacer(1, 10))
    summary_table(story, runs)
    story.append(PageBreak())

    for title, run_dir, floorplan, note in runs:
        pipeline_section(story, title, run_dir, floorplan, note)

    styles_section(story)
    repair_section(story)
    spread_section(story)
    gallery_section(story, runs)

    doc.build(story)
    size_mb = os.path.getsize(OUT_PDF) / 1e6
    print(f"wrote {OUT_PDF} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    build()
