"""draw_floorplans.py — programmatically drawn, labeled floor plans.

Adds room variety beyond the downloaded living-room plans (and none of these
have a fireplace): a bedroom, a kitchen + dining room, and a home office.
Clean black-on-white symbols with text labels — labels are what the prompt
writer and the judges read most reliably.

Usage: python draw_floorplans.py   -> img/floor_plan_6.png (bedroom)
                                      img/floor_plan_7.png (kitchen + dining)
                                      img/floor_plan_8.png (home office)
"""
import math

from PIL import Image, ImageDraw, ImageFont

W, H = 1500, 1250
WALL = 16          # wall thickness px
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial.ttf"


def font(size, bold=False):
    path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else FONT_PATH
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


class Plan:
    def __init__(self, title, x0, y0, x1, y1):
        self.im = Image.new("RGB", (W, H), "white")
        self.d = ImageDraw.Draw(self.im)
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.d.text((x0, y0 - 90), title, fill="#444444", font=font(46, bold=True))
        # outer walls
        for rect in [(x0, y0, x1, y0 + WALL), (x0, y1 - WALL, x1, y1),
                     (x0, y0, x0 + WALL, y1), (x1 - WALL, y0, x1, y1)]:
            self.d.rectangle(rect, fill="#222222")

    def _wall_gap(self, wall, a, b):
        """Cut a white gap into a wall. wall in top/bottom/left/right; a,b = span."""
        if wall == "top":
            self.d.rectangle((a, self.y0 - 2, b, self.y0 + WALL + 2), fill="white")
        elif wall == "bottom":
            self.d.rectangle((a, self.y1 - WALL - 2, b, self.y1 + 2), fill="white")
        elif wall == "left":
            self.d.rectangle((self.x0 - 2, a, self.x0 + WALL + 2, b), fill="white")
        else:
            self.d.rectangle((self.x1 - WALL - 2, a, self.x1 + 2, b), fill="white")

    def window(self, wall, center, length=170, label=True):
        a, b = center - length // 2, center + length // 2
        self._wall_gap(wall, a, b)
        if wall in ("top", "bottom"):
            y = self.y0 if wall == "top" else self.y1 - WALL
            self.d.rectangle((a, y, b, y + WALL), outline="#222222", width=4)
            self.d.line((a, y + WALL // 2, b, y + WALL // 2), fill="#222222", width=3)
            if label:
                ly = y - 46 if wall == "top" else y + WALL + 14
                self.d.text((center - 62, ly), "WINDOW", fill="#666666", font=font(28))
        else:
            x = self.x0 if wall == "left" else self.x1 - WALL
            self.d.rectangle((x, a, x + WALL, b), outline="#222222", width=4)
            self.d.line((x + WALL // 2, a, x + WALL // 2, b), fill="#222222", width=3)
            if label:
                lx = x - 150 if wall == "left" else x + WALL + 12
                self.d.text((lx, center - 16), "WINDOW", fill="#666666", font=font(28))

    def door(self, wall, center, width_px=180):
        a, b = center - width_px // 2, center + width_px // 2
        self._wall_gap(wall, a, b)
        # swing arc + label (bottom wall assumed for camera convention)
        if wall == "bottom":
            y = self.y1 - WALL
            self.d.arc((a - width_px, y - width_px, a + width_px, y + width_px),
                       270, 360, fill="#222222", width=5)
            self.d.line((a, y - width_px + 90, a, y), fill="#222222", width=5)
            self.d.text((center - 45, y + 16), "DOOR", fill="#666666", font=font(28))

    def furn(self, x0, y0, x1, y1, label, fs=30, fill="white"):
        self.d.rounded_rectangle((x0, y0, x1, y1), radius=10,
                                 fill=fill, outline="#333333", width=5)
        f = font(fs)
        lines = label.split("\n")
        th = sum(f.getbbox(l)[3] for l in lines) + (len(lines) - 1) * 4
        ty = (y0 + y1) / 2 - th / 2
        for l in lines:
            tw = f.getbbox(l)[2]
            self.d.text(((x0 + x1) / 2 - tw / 2, ty), l, fill="#333333", font=f)
            ty += f.getbbox(l)[3] + 4

    def save(self, path):
        self.im.save(path)
        print("wrote", path)


def bedroom():
    p = Plan("BEDROOM  12' x 11'", 250, 160, 1250, 1090)
    p.window("top", 560); p.window("top", 940)
    p.window("left", 520)
    p.door("bottom", 470)
    # bed centered on the back wall, headboard against it
    p.furn(590, 190, 910, 620, "BED", 40)
    p.d.rectangle((610, 200, 740, 280), outline="#333333", width=4)   # pillows
    p.d.rectangle((760, 200, 890, 280), outline="#333333", width=4)
    p.furn(470, 190, 570, 320, "NIGHT\nSTAND", 22)
    p.furn(930, 190, 1030, 320, "NIGHT\nSTAND", 22)
    p.furn(1090, 380, 1225, 950, "WARD\nROBE", 26)
    p.furn(280, 620, 400, 950, "DESK", 32)
    p.furn(420, 730, 510, 840, "CHAIR", 22)
    p.save("img/floor_plan_6.png")


def kitchen_dining():
    p = Plan("KITCHEN + DINING ROOM  14' x 12'", 220, 160, 1300, 1090)
    p.window("top", 500); p.window("top", 860)
    p.window("right", 560)
    p.door("bottom", 460)
    # kitchen counter along the back wall; label on its empty left segment
    p.furn(245, 190, 1060, 330, "", 34)
    p.furn(430, 195, 570, 325, "SINK", 28)
    p.furn(720, 195, 900, 325, "STOVE", 28)
    f = font(26)
    for i, line in enumerate(["KITCHEN", "COUNTER"]):
        tw = f.getbbox(line)[2]
        p.d.text((337 - tw / 2, 225 + i * 36), line, fill="#333333", font=f)
    p.furn(245, 350, 400, 650, "FRIDGE", 30)
    # dining set center-right
    p.furn(760, 560, 1120, 860, "DINING TABLE", 32)
    for (cx0, cy0, cx1, cy1) in [(810, 470, 930, 545), (960, 470, 1080, 545),
                                 (810, 875, 930, 950), (960, 875, 1080, 950)]:
        p.furn(cx0, cy0, cx1, cy1, "CHAIR", 20)
    p.save("img/floor_plan_7.png")


def home_office():
    p = Plan("HOME OFFICE  11' x 10'", 300, 160, 1200, 1060)
    p.window("top", 750)
    p.window("left", 480)
    p.door("bottom", 520)
    # desk under the back window, chair facing it
    p.furn(560, 190, 950, 340, "DESK", 34)
    p.furn(690, 370, 820, 490, "OFFICE\nCHAIR", 22)
    p.furn(330, 300, 450, 900, "BOOKSHELF", 28)
    p.furn(1040, 420, 1175, 900, "SOFA", 32)
    p.furn(560, 700, 880, 890, "RUG", 30)
    p.save("img/floor_plan_8.png")


def meeting_room():
    p = Plan("MEETING ROOM  16' x 12'", 220, 160, 1300, 1090)
    p.window("left", 420); p.window("left", 750)
    p.door("bottom", 420)
    # wall-mounted TV screen on the back wall
    p.d.rectangle((620, 176, 900, 210), fill="#333333")
    p.d.text((640, 220), "TV SCREEN (wall-mounted)", fill="#666666", font=font(26))
    # whiteboard on the right wall
    p.d.rectangle((1262, 420, 1284, 760), fill="#999999")
    p.d.text((1130, 452), "WHITEBOARD", fill="#666666", font=font(24))
    # long conference table with 8 chairs
    p.furn(520, 470, 1010, 750, "CONFERENCE TABLE", 32)
    for cx in (560, 720, 880):
        p.furn(cx, 385, cx + 100, 455, "CHAIR", 18)
        p.furn(cx, 765, cx + 100, 835, "CHAIR", 18)
    p.furn(415, 560, 505, 660, "CHAIR", 18)
    p.furn(1025, 560, 1115, 660, "CHAIR", 18)
    p.save("img/floor_plan_9.png")


def kids_room():
    p = Plan("KIDS ROOM  11' x 10'", 300, 160, 1200, 1060)
    p.window("top", 700)
    p.window("right", 450)
    p.door("bottom", 480)
    p.furn(330, 190, 560, 620, "KIDS BED", 28)
    p.d.rectangle((350, 200, 540, 270), outline="#333333", width=4)   # pillow
    p.furn(620, 190, 900, 330, "TOY SHELF", 28)
    p.furn(980, 560, 1170, 1020, "WARDROBE", 26)
    p.furn(560, 550, 900, 850, "PLAY RUG", 30)
    p.furn(330, 750, 450, 1000, "DESK", 26)
    p.furn(470, 830, 560, 930, "CHAIR", 20)
    p.save("img/floor_plan_10.png")


def cafe_corner():
    p = Plan("SMALL CAFE  16' x 13'", 220, 160, 1300, 1150)
    p.window("top", 500); p.window("top", 900)
    p.door("bottom", 760)
    # service counter along the left wall
    p.furn(245, 250, 420, 900, "CAFE\nCOUNTER", 30)
    p.furn(250, 280, 415, 420, "ESPRESSO\nMACHINE", 20)
    p.furn(250, 700, 415, 880, "PASTRY\nDISPLAY", 20)
    # three cafe tables, two chairs each
    for tx, ty in [(640, 360), (1010, 360), (830, 720)]:
        p.furn(tx, ty, tx + 150, ty + 150, "TABLE", 24)
        p.furn(tx - 105, ty + 25, tx - 15, ty + 125, "CHAIR", 18)
        p.furn(tx + 165, ty + 25, tx + 255, ty + 125, "CHAIR", 18)
    p.save("img/floor_plan_11.png")


if __name__ == "__main__":
    bedroom()
    kitchen_dining()
    home_office()
    meeting_room()
    kids_room()
    cafe_corner()
