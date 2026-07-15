"""make_poster.py — one-slide research poster, 16:9 (32 x 18 in).

Left: short project idea + the pipeline as abstract color-coded blocks
(LLM call / image model / vision judge) with a repair loop.
Right: three example groups — floor-plan based, empty-room based, and a row
of general final designs. Big images, one-line captions, text as large as the
layout allows.

Usage:
    python make_poster.py          -> ../stylelock_poster.pptx
    python make_poster.py --mock   -> also img/runs/_poster_mock/poster.png
"""
import os
import sys

from make_slides import (ESPRESSO, INK, MUTED, SAGE, SAND, TERRACOTTA,
                         fit, fmt, load_json, render_mocks, render_pptx)

POSTER_W, POSTER_H = 32.0, 18.0
OUT = "../stylelock_poster.pptx"

# accurate end-to-end run for the floor-plan example (10/10 at every stage)
FP_EXAMPLE = ("Living room", "img/floor_plan_1.png", "img/runs/exp_fp1_default")
PAIR_EXAMPLE = ("Kitchen + dining", "img/runs/exp_fp7_kitchen")
FINAL_EXAMPLES = [
    ("Meeting room", "img/runs/exp_fp9_meeting"),
    ("Small cafe",   "img/runs/exp_fp11_cafe"),
    ("Kids room",    "img/runs/exp_fp10_kids"),
]

IDEA = ("Image models can furnish a room, but a single shot often ignores the "
        "floor plan. StyleLock generates several candidates at every step, has a "
        "vision judge score each one 0-10, and keeps only the best — so the final "
        "design matches the plan, and no edit can make the result worse.")


def T(x, y, w, h, text, size, **kw):
    return {"kind": "text", "x": x, "y": y, "w": w, "h": h,
            "text": text, "size": size, **kw}


def IMG(path, x, y, box_w, box_h):
    w, h = fit(path, box_w, box_h)
    return {"kind": "image", "path": path,
            "x": x + (box_w - w) / 2, "y": y + (box_h - h) / 2, "w": w, "h": h}


def BLOCK(x, y, w, h, title, sub=None, fill=None, outline=None,
          title_size=22, sub_size=17, text_color=INK):
    return {"kind": "block", "x": x, "y": y, "w": w, "h": h, "title": title,
            "sub": sub, "fill": fill, "outline": outline,
            "title_size": title_size, "sub_size": sub_size,
            "text_color": text_color}


def LINE(x, y, x2, y2, color=SAGE, width_pt=3):
    return {"kind": "line", "x": x, "y": y, "w": 0, "h": 0, "x2": x2, "y2": y2,
            "color": color, "width_pt": width_pt}


def block_row(els, x, y, h, blocks, gap=0.32, arrow_h=0.42):
    """blocks = [(w, kwargs)] laid left→right with arrows.

    Returns ([center_x per block], x_end_of_last_block)."""
    centers = []
    for i, (w, kw) in enumerate(blocks):
        els.append(BLOCK(x, y, w, h, **kw))
        centers.append(x + w / 2)
        x += w
        if i < len(blocks) - 1:
            els.append({"kind": "arrow", "x": x + 0.04, "y": y + h / 2 - arrow_h / 2,
                        "w": gap - 0.08, "h": arrow_h, "fill": SAGE})
            x += gap
    return centers, x


def build_poster():
    els = []

    # ================= header band =================
    els.append({"kind": "rect", "x": 0, "y": 0, "w": POSTER_W, "h": 2.55,
                "fill": ESPRESSO})
    els.append(T(1.1, 0.18, 13.0, 1.4, "StyleLock", 88, bold=True, color="FFFFFF"))
    els.append(T(1.13, 1.68, 20.0, 0.8, "room designs that follow the floor plan",
                 34, color=SAND))
    els.append(T(17.0, 0.55, 13.9, 0.7, "generate  →  judge  →  keep the best",
                 30, bold=True, color=SAND, align="right"))
    els.append(T(17.0, 1.5, 13.9, 0.6,
                 "every step is scored 0-10 by a vision judge", 23, color=SAGE,
                 align="right"))

    # ================= left: idea + abstract pipeline =================
    zx, zw = 1.1, 14.2
    els.append(T(zx, 2.9, zw, 0.62, "THE IDEA", 30, bold=True, color=TERRACOTTA))
    els.append(T(zx, 3.62, zw, 1.6, IDEA, 22, color=INK))

    els.append(T(zx, 5.42, zw, 0.62, "PIPELINE", 30, bold=True, color=TERRACOTTA))

    bh = 1.6     # block height
    # -- stage 1
    els.append(T(zx, 6.2, zw, 0.5, "STAGE 1 — floor plan → empty room",
                 20, bold=True, color=INK))
    row1 = [
        (1.9, dict(title="Floor plan", outline=ESPRESSO)),
        (2.9, dict(title="LLM call", sub="read plan → prompt", fill=SAND)),
        (2.7, dict(title="Generate ×N", sub="image model", fill=TERRACOTTA,
                   text_color="FFFFFF")),
        (3.05, dict(title="Judge 0-10", sub="structure · emptiness", fill=SAGE)),
    ]
    c1, _ = block_row(els, zx, 6.75, bh, row1)
    # elbow: judge -> empty room (best kept)
    e_cx = zx + 1.9 / 2                       # row-2 first block center
    els.append(LINE(c1[3], 8.35, c1[3], 8.82))
    els.append(LINE(c1[3], 8.82, e_cx, 8.82))
    els.append({"kind": "arrow", "dir": "down", "x": e_cx - 0.22, "y": 8.82,
                "w": 0.44, "h": 0.5, "fill": SAGE})
    els.append(T(e_cx + 0.5, 8.86, 6.0, 0.5, "best candidate kept", 20,
                 color=MUTED))

    # -- stage 2
    els.append(T(zx, 9.5, zw, 0.5, "STAGE 2 — empty room → design",
                 20, bold=True, color=INK))
    row2 = [
        (1.9, dict(title="Empty room", outline=ESPRESSO, title_size=19)),
        (2.9, dict(title="LLM call", sub="furnish instruction", fill=SAND)),
        (2.7, dict(title="Edit ×N", sub="image model", fill=TERRACOTTA,
                   text_color="FFFFFF")),
        (3.05, dict(title="Judge 0-10", sub="placement · preservation",
                    sub_size=16, fill=SAGE)),
    ]
    c2, row2_end = block_row(els, zx, 10.05, bh, row2)
    # repair loop: judge -> edit (below the row)
    loop_y = 12.05
    els.append(LINE(c2[3], 11.65, c2[3], loop_y))
    els.append(LINE(c2[3], loop_y, c2[2], loop_y))
    els.append({"kind": "arrow", "dir": "up", "x": c2[2] - 0.22, "y": 11.69,
                "w": 0.44, "h": 0.34, "fill": SAGE})
    els.append(T(c2[2] + 0.35, loop_y - 0.29, 3.6, 0.5,
                 "repair loop: fix issues, retry", 19, color=MUTED))
    # final design, right after the judge block
    els.append({"kind": "arrow", "x": row2_end + 0.05, "y": 10.05 + bh / 2 - 0.21,
                "w": 0.32, "h": 0.42, "fill": SAGE})
    fin_x = row2_end + 0.45
    els.append(BLOCK(fin_x, 10.05, (zx + zw) - fin_x, bh, title="Final design",
                     sub="best version kept", title_size=21, sub_size=16,
                     outline=TERRACOTTA))

    # legend
    ly = 12.75
    els.append(T(zx, ly + 0.1, 1.7, 0.45, "legend", 18, color=MUTED))
    for dx_, label, fill, tc in [(1.6, "LLM call", SAND, INK),
                                 (4.75, "image model", TERRACOTTA, "FFFFFF"),
                                 (8.05, "vision judge", SAGE, INK)]:
        els.append({"kind": "chip", "x": zx + dx_, "y": ly, "w": 3.0, "h": 0.62,
                    "fill": fill, "text": label, "text_size": 18, "text_color": tc})

    # what the scores mean
    els.append(T(zx, 13.85, zw, 1.4,
                 "structure & emptiness: the bare room matches the plan's walls, "
                 "windows, fireplace — and holds no furniture.  placement & "
                 "preservation: every plan item on its wall, architecture untouched.",
                 19, color=MUTED))

    # ================= right: examples =================
    rx0, rw = 16.4, 14.5
    img = 3.45
    els.append(T(rx0, 2.9, rw, 0.62, "EXAMPLES", 30, bold=True, color=TERRACOTTA))

    # 1) floor-plan based (accurate 10/10 run)
    name, plan, run_dir = FP_EXAMPLE
    er = load_json(os.path.join(run_dir, "empty_stage_report.json"))["best"]
    dr = load_json(os.path.join(run_dir, "design_stage_report.json"))["best"]
    els.append(T(rx0, 3.6, rw, 0.5, f"FROM A FLOOR PLAN — {name.lower()}",
                 22, bold=True, color=INK))
    strip = [(plan, "floor plan"),
             (os.path.join(run_dir, "final_empty_room.png"),
              f"empty · structure {fmt(er['structure'])}/10"),
             (os.path.join(run_dir, "final_design.png"),
              f"design · placement {fmt(dr['placement'])}/10")]
    x = rx0
    for i, (p, cap) in enumerate(strip):
        els.append(IMG(p, x, 4.2, img, img))
        els.append(T(x - 0.15, 4.2 + img + 0.07, img + 0.3, 0.45, cap, 19,
                     color=MUTED, align="center"))
        if i < 2:
            els.append({"kind": "arrow", "x": x + img + 0.08, "y": 4.2 + img / 2 - 0.21,
                        "w": 0.44, "h": 0.42, "fill": SAGE})
        x += img + 0.6

    # 2) empty-room based
    pname, pdir = PAIR_EXAMPLE
    pd = load_json(os.path.join(pdir, "design_stage_report.json"))["best"]
    els.append(T(rx0, 8.4, rw, 0.5, f"FROM AN EMPTY ROOM — {pname.lower()}",
                 22, bold=True, color=INK))
    els.append(IMG(os.path.join(pdir, "final_empty_room.png"), rx0, 8.98, img, img))
    els.append({"kind": "arrow", "x": rx0 + img + 0.08, "y": 8.98 + img / 2 - 0.21,
                "w": 0.44, "h": 0.42, "fill": SAGE})
    els.append(IMG(os.path.join(pdir, "final_design.png"), rx0 + img + 0.6, 8.98,
                   img, img))
    els.append(T(rx0 - 0.15, 8.98 + img + 0.07, img + 0.3, 0.45, "input photo", 19,
                 color=MUTED, align="center"))
    els.append(T(rx0 + img + 0.45, 8.98 + img + 0.07, img + 0.3, 0.45,
                 f"design · placement {fmt(pd['placement'])}/10", 19, color=MUTED,
                 align="center"))
    # a general final fills the third column of this row
    g0_name, g0_dir = FINAL_EXAMPLES[0]
    els.append(IMG(os.path.join(g0_dir, "final_design.png"), rx0 + 2 * (img + 0.6),
                   8.98, img, img))
    els.append(T(rx0 + 2 * (img + 0.6) - 0.15, 8.98 + img + 0.07, img + 0.3, 0.45,
                 g0_name.lower(), 19, color=MUTED, align="center"))

    # 3) more final designs
    els.append(T(rx0, 13.15, rw, 0.5, "MORE FINAL DESIGNS", 22, bold=True,
                 color=INK))
    x = rx0
    for name2, run_dir2 in FINAL_EXAMPLES[1:] + [("Bedroom", "img/runs/exp_fp6_bedroom"),
                                                 ("Home office", "img/runs/exp_fp8_office")]:
        els.append(IMG(os.path.join(run_dir2, "final_design.png"), x, 13.72, img, img))
        els.append(T(x - 0.15, 13.72 + img + 0.07, img + 0.3, 0.45, name2.lower(),
                     19, color=MUTED, align="center"))
        x += img + 0.24
        if x + img > rx0 + rw + 0.3:
            break

    # ================= footer =================
    els.append(T(1.1, 17.42, 14.5, 0.45,
                 "SRP 2026 · StyleLock — HiDream-O1-Image · GPT-4.1 judges · "
                 "full report: stylelock_test_report.pdf",
                 16, color=MUTED))
    return [("poster", "FFFFFF", els)]


if __name__ == "__main__":
    slides = build_poster()
    render_pptx(slides, out_pptx=OUT, slide_w=POSTER_W, slide_h=POSTER_H, thumb_px=1200)
    if "--mock" in sys.argv:
        render_mocks(slides, mock_dir="img/runs/_poster_mock",
                     slide_w=POSTER_W, slide_h=POSTER_H, S=67)
