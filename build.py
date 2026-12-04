#!/usr/bin/env python3
"""Render a one-day world broadsheet for Thursday 3 December 2026.

Deterministic Pillow drawing: 13 illustrated scene cards (3 heroes +
10 cards) and 24 readable briefs = 37 dated stories on a 1024x1024 page.
Every story carries a number, region/beat, a concrete figure, a short
why-it-matters line, a named source and an honesty status.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
PAPER = (247, 243, 234)
INK = (24, 28, 36)
NAVY = (16, 36, 62)
RED = (180, 35, 24)
TEAL = (0, 105, 110)
AMBER = (176, 106, 0)
GREY = (92, 96, 104)
LINE = (196, 188, 172)
CARD = (255, 253, 248)
SKY = (214, 230, 240)

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, f):
    return draw.textlength(s, font=f)


def wrap(draw, s, f, max_w, max_lines=3):
    words, lines, cur = s.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while text_w(draw, lines[-1] + "…", f) > max_w and " " in lines[-1]:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines


def draw_lines(draw, x, y, lines, f, fill, leading):
    for line in lines:
        draw.text((x, y), line, font=f, fill=fill)
        y += leading
    return y


STATUS_FILL = {
    "CONFIRMED": (0, 105, 110),
    "OFFICIAL": (16, 36, 62),
    "REPORTED": (176, 106, 0),
    "CLAIM": (150, 40, 90),
}

# number, region/beat, headline, deck, why, source, status, stat chip, scene key
HEROES = [
    (1, "UKRAINE · WAR · KYIV", "Russian strike hits Kyiv mall",
     "Daytime drone hit Obolon’s Oasis mall after an all-clear; at least 4 dead, 31+ hurt, metro shut.",
     "WHY: Third straight day of daylight strikes.",
     "3 Dec · AP · Kyiv Post", "REPORTED", "4+ KILLED", "kyiv"),
    (2, "GLOBAL · CLIMATE", "November first month past 2°C of warming",
     "Preliminary Copernicus data: November 2.05°C above pre-industrial, a monthly record.",
     "WHY: One month is not the Paris average.",
     "3 Dec · AP · Copernicus", "OFFICIAL", "+2.05°C", "climate"),
    (3, "INDIA · PARLIAMENT · NEW DELHI", "India votes to grow lower house to 850 seats",
     "Upper house passed it 177–65; Lok Sabha may rise 543 to 850, a third for women.",
     "WHY: States must still ratify the new map.",
     "3 Dec · BBC · The Hindu", "CONFIRMED", "177–65", "india"),
]

CARDS = [
    (4, "SAUDI · WAR · RIYADH", "Houthi missile debris hits Riyadh tower",
     "Debris from an intercepted missile fell at 01:59, hurting four.",
     "WHY: War reaches Riyadh.",
     "3 Dec · AFP", "OFFICIAL", "4 HURT", "riyadh"),
    (5, "CHINA · NORTH KOREA", "Kim Jong Un wraps three-day China visit",
     "Tours Tianjin port and a factory, then boards his armoured train.",
     "WHY: Ties on display.",
     "3 Dec · AP · Yonhap", "CONFIRMED", "VISIT ENDS", "train"),
    (6, "NEPAL · DISASTER", "Nepal declares 3,915 flood missing dead",
     "3,292 Nepalis, 623 foreigners; families can claim aid.",
     "WHY: Aid unlocked at last.",
     "3 Dec · AP · CNN", "OFFICIAL", "3,915 DEAD", "nepal"),
    (7, "GAZA · HUMANITARIAN", "Winter storm floods 67 Gaza tent camps",
     "Rain hit 4,902 displaced families; a boy of five drowned.",
     "WHY: Shelter now emergency.",
     "3 Dec · Anadolu", "REPORTED", "4,902 FAMILIES", "gaza"),
    (8, "ETHIOPIA · POLITICS · ADDIS ABABA", "Ethiopia votes to turn presidential",
     "Both houses back it; Abiy set for April 2027.",
     "WHY: Power to one office.",
     "3 Dec · Reuters · AP", "CONFIRMED", "NEW SYSTEM", "ethiopia"),
    (9, "US · ECONOMY · WASHINGTON", "US jobless claims fall to lowest since 1969",
     "Weekly filings fell to 181,000 in a tight labour market.",
     "WHY: Layoffs colder still.",
     "3 Dec · US Labor Dept", "OFFICIAL", "181,000", "jobs"),
    (10, "EUROPE · DIPLOMACY · BRUSSELS", "EU ministers agree to curb Russian visas",
     "Eight steps cut non-essential travel to a minimum.",
     "WHY: Mobility as lever.",
     "3 Dec · EU Council", "OFFICIAL", "8 STEPS", "visa"),
    (11, "US · TECH · WASHINGTON", "US Senate questions Nvidia chief on chips",
     "Huang vows China-diversion probe; warns bans aid rivals.",
     "WHY: Controls meet supplier.",
     "3 Dec · US Senate · AP", "OFFICIAL", "AI CHIP PROBE", "chip"),
    (12, "EUROPE · DEFENCE · PARIS", "Denmark joins France’s nuclear pact",
     "Signed with Macron; no warheads hosted in Denmark.",
     "WHY: Deterrent map shifts.",
     "3 Dec · Reuters", "CONFIRMED", "NUCLEAR PACT", "atom"),
    (13, "SPACE · SCIENCE", "Europa Clipper completes Earth flyby",
     "3,200 km off Africa, 20:14 UTC, toward Jupiter.",
     "WHY: Gravity beats fuel.",
     "3 Dec · NASA", "OFFICIAL", "20:14 UTC", "clipper"),
]

# number, beat, headline (with figure), why, source, status
BRIEFS = [
    (14, "CLIMATE", "El Niño strongest since 1950",
     "WMO warns of weather extremes", "WMO", "OFFICIAL"),
    (15, "MARKETS", "Bitcoin plunges 14% to near $50,800",
     "Rout tests leveraged bets", "Bloomberg", "REPORTED"),
    (16, "AUSTRALIA", "M5.3 quake shakes Mackay, 02:21",
     "No tsunami threat issued", "Geosci. Aust.", "OFFICIAL"),
    (17, "DR CONGO", "1,725 flee rebels to Burundi",
     "New eastern displacement wave", "IRC", "REPORTED"),
    (18, "PAKISTAN", "Roadside bomb kills four",
     "Militant violence flares again", "Reports", "REPORTED"),
    (19, "SUDAN", "Khartoum hails UAE exit from the Quad",
     "Mediation bloc loses backer", "AllAfrica", "REPORTED"),
    (20, "UKRAINE", "Claims 918 Ukrainian drones downed",
     "Unverified tally in drone war", "Kyiv Indep.", "CLAIM"),
    (21, "EU · TECH", "Meta faulted over AI scam ads",
     "Platform liability test", "EU Comm.", "OFFICIAL"),
    (22, "JAPAN · FX", "Yen breaches 161 per dollar",
     "Intervention risk rises sharply", "Reuters", "REPORTED"),
    (23, "ENERGY", "Brent falls 2.5% to $92.94",
     "Cheaper crude eases inflation", "Reuters", "REPORTED"),
    (24, "SERBIA", "Two Russians held, $294m crypto",
     "Sanctions probe widens", "Reuters", "REPORTED"),
    (25, "SOUTH KOREA", "Kim Keon Hee 5-year term final",
     "Ex-first lady case closes", "AP", "CONFIRMED"),
    (26, "BRAZIL", "Sweeping security law enacted",
     "Crime powers expand", "Wash. Post", "REPORTED"),
    (27, "VENEZUELA", "González flies home from exile",
     "Opposition return tests regime", "Reports", "REPORTED"),
    (28, "PAPUA", "Mob violence kills at least 17 people",
     "Local unrest turns deadly", "Reports", "REPORTED"),
    (29, "GAZA", "500 troops may deploy in 60 days",
     "Stabilisation plan forms", "Guardian", "REPORTED"),
    (30, "LEBANON", "Hezbollah supporters clash in Beirut",
     "Street tension after war losses", "AP", "REPORTED"),
    (31, "IRAN", "Hormuz mine alleged; US doubts",
     "Shipping lane scare, unproven", "CBS", "CLAIM"),
    (32, "HAITI", "Forces retake Carrefour power plant",
     "Gangs lose strategic asset", "Wash. Post", "REPORTED"),
    (33, "CHESS", "Game 8 drawn; Sindarov leads 5–3",
     "Title match tilts to challenger", "FIDE", "CONFIRMED"),
    (34, "ARGENTINA", "$8.7bn copper mine approved",
     "Copper supply race accelerates", "BHP", "OFFICIAL"),
    (35, "YEMEN", "Drone kills four children in Lahij tent",
     "Civilian toll keeps mounting", "Al Jazeera", "REPORTED"),
    (36, "HEAT", "Sydney heat passes 41°C record",
     "Heatwave strains power grid", "AFP", "REPORTED"),
    (37, "PERU", "7,000-year Chancay burial found",
     "Lima dig rewrites early history", "AFP", "REPORTED"),
]


def scene(draw, key, x, y, w, h):
    """Small specific drawn scene inside box (x,y,w,h)."""
    x, y, w, h = int(x), int(y), int(w), int(h)
    draw.rectangle([x, y, x + w, y + h], fill=SKY)
    cx, cy = x + w // 2, y + h // 2
    if key == "kyiv":
        draw.rectangle([x, y + h - 8, x + w, y + h], fill=(120, 118, 112))
        bx, bw = x + 18, w - 90
        draw.rectangle([bx, y + 8, bx + bw, y + h - 6], fill=(226, 214, 196), outline=INK)
        draw.rectangle([bx, y + 8, bx + bw, y + 17], fill=NAVY)
        for r in range(2):
            for c in range(7):
                wx, wy = bx + 8 + c * (bw - 16) // 7, y + 23 + r * 9
                broken = (r == 0 and c in (4, 5)) or (r == 1 and c == 5)
                draw.rectangle([wx, wy, wx + 12, wy + 7],
                               fill=(40, 36, 34) if broken else (140, 175, 200), outline=INK)
        for i, (sx, sy, sr) in enumerate([(bx + bw - 26, y + 12, 9), (bx + bw - 12, y + 7, 12),
                                          (bx + bw + 4, y + 12, 8)]):
            draw.ellipse([sx - sr, sy - sr // 2, sx + sr, sy + sr // 2], fill=(90, 90, 96))
        dx, dy = x + w - 34, y + 14
        draw.line([dx - 12, dy, dx + 12, dy], fill=INK, width=2)
        draw.ellipse([dx - 4, dy - 3, dx + 4, dy + 3], fill=RED)
        for px in (-14, 14):
            draw.ellipse([dx + px - 4, dy - 4, dx + px + 4, dy + 4], outline=INK)
        draw.line([dx - 6, dy + 6, bx + bw - 18, y + 22], fill=RED, width=2)
    elif key == "climate":
        base = y + h - 8
        heights = [9, 13, 11, 17, 15, 21, 25, 33]
        bw = (w - 70) // len(heights)
        for i, bh in enumerate(heights):
            bx = x + 14 + i * bw
            col = RED if i == len(heights) - 1 else (232, 140, 60) if i > 4 else (240, 200, 90)
            draw.rectangle([bx, base - bh, bx + bw - 4, base], fill=col, outline=INK)
        draw.line([x + 10, base - 29, x + w - 56, base - 29], fill=RED, width=2)
        tx = x + w - 34
        draw.rounded_rectangle([tx - 6, y + 6, tx + 6, base - 8], 6, fill=CARD, outline=INK)
        draw.rectangle([tx - 3, y + 12, tx + 3, base - 8], fill=RED)
        draw.ellipse([tx - 9, base - 16, tx + 9, base + 2], fill=RED, outline=INK)
    elif key == "india":
        base = y + h - 8
        draw.rectangle([x + 30, base - 18, x + w - 30, base], fill=(232, 220, 200), outline=INK)
        for i in range(9):
            px = x + 42 + i * (w - 84) // 8
            draw.line([px, base - 18, px, base], fill=GREY, width=2)
        draw.pieslice([cx - 28, y + 2, cx + 28, base - 4], 180, 360, fill=(198, 120, 70), outline=INK)
        draw.line([cx, y + 4, cx, y - 0], fill=INK, width=2)
        draw.polygon([(cx, y + 1), (cx + 16, y + 5), (cx, y + 9)], fill=(240, 140, 40), outline=INK)
        for i in range(12):
            px = x + 16 + i * 9
            draw.ellipse([px, base - 5, px + 5, base], fill=TEAL)
        for i in range(12):
            px = x + w - 16 - i * 9
            draw.ellipse([px - 5, base - 5, px, base], fill=RED)
    elif key == "riyadh":
        base = y + h - 6
        draw.rectangle([cx - 16, y + 6, cx + 16, base], fill=(210, 196, 170), outline=INK)
        draw.polygon([(cx - 16, y + 6), (cx, y + 16), (cx + 16, y + 6)], fill=SKY, outline=INK)
        for r in range(4):
            for c in range(3):
                wx, wy = cx - 12 + c * 9, y + 18 + r * 5
                draw.rectangle([wx, wy, wx + 6, wy + 4], fill=(120, 160, 190))
        for i in range(5):
            sx, sy = x + 14 + i * 16, y + 6 + (i % 2) * 8
            draw.line([sx, sy, sx + 16, sy + 16], fill=RED, width=2)
            draw.ellipse([sx + 14, sy + 14, sx + 19, sy + 19], fill=(60, 60, 66))
        draw.ellipse([x + w - 34, y + 6, x + w - 18, y + 22], fill=(250, 220, 120), outline=AMBER)
    elif key == "train":
        base = y + h - 8
        draw.rectangle([x, base, x + w, y + h], fill=(110, 108, 104))
        for i in range(10):
            px = x + 6 + i * (w - 12) // 9
            draw.line([px, base + 2, px, y + h - 2], fill=INK, width=2)
        draw.rounded_rectangle([x + 16, base - 24, x + w - 40, base - 4], 5,
                               fill=(52, 84, 52), outline=INK)
        for i in range(6):
            wx = x + 26 + i * (w - 90) // 5
            draw.rectangle([wx, base - 20, wx + 14, base - 12], fill=(240, 220, 150), outline=INK)
        draw.rectangle([x + w - 40, base - 20, x + w - 18, base - 4], fill=(40, 66, 44), outline=INK)
        for wx in (x + 30, x + w - 60, x + w - 30):
            draw.ellipse([wx - 6, base - 8, wx + 6, base + 4], fill=INK)
        draw.line([x + w - 24, y + 4, x + w - 24, base - 24], fill=GREY, width=3)
        draw.line([x + w - 52, y + 6, x + w - 10, y + 6], fill=GREY, width=3)
    elif key == "nepal":
        base = y + h - 12
        draw.polygon([(x + 6, base), (x + 52, y + 8), (x + 98, base)], fill=(120, 140, 160), outline=INK)
        draw.polygon([(x + 38, y + 22), (x + 52, y + 8), (x + 66, y + 22)], fill=(255, 255, 255))
        draw.polygon([(x + 70, base), (x + 118, y + 16), (x + w - 8, base)], fill=(100, 124, 148), outline=INK)
        draw.polygon([(x + 106, y + 28), (x + 118, y + 16), (x + 130, y + 28)], fill=(255, 255, 255))
        for row in range(2):
            wy = base + 3 + row * 6
            pts = [(x + 4 + i * 14, wy + (3 if i % 2 else 0)) for i in range((w - 8) // 14 + 1)]
            draw.line(pts, fill=(30, 110, 180), width=3)
        draw.rectangle([cx - 8, base - 12, cx + 10, base], fill=(240, 230, 210), outline=INK)
        draw.polygon([(cx - 11, base - 12), (cx + 1, base - 20), (cx + 13, base - 12)],
                     fill=RED, outline=INK)
    elif key == "gaza":
        base = y + h - 10
        for i, tx in enumerate([x + 14, cx - 22, x + w - 58]):
            draw.polygon([(tx, base), (tx + 22, base - 24), (tx + 44, base)],
                         fill=(238, 232, 218) if i != 1 else (220, 228, 236), outline=INK)
            draw.polygon([(tx + 16, base), (tx + 22, base - 12), (tx + 28, base)], fill=INK)
        for i in range(14):
            rx = x + 8 + i * (w - 16) // 13
            draw.line([rx, y + 4, rx - 5, y + 16], fill=(30, 110, 180), width=2)
        for row in range(2):
            wy = base + 3 + row * 5
            pts = [(x + 4 + i * 14, wy + (3 if i % 2 else 0)) for i in range((w - 8) // 14 + 1)]
            draw.line(pts, fill=(30, 110, 180), width=3)
    elif key == "ethiopia":
        base = y + h - 8
        draw.rectangle([x + 22, base - 26, x + w - 22, base], fill=(236, 226, 204), outline=INK)
        draw.polygon([(x + 16, base - 26), (cx, y + 6), (x + w - 16, base - 26)],
                     fill=(170, 90, 60), outline=INK)
        for i in range(7):
            px = x + 34 + i * (w - 68) // 6
            draw.rectangle([px - 3, base - 24, px + 3, base - 4], fill=CARD, outline=GREY)
        for i, col in enumerate([(0, 140, 80), (240, 200, 40), (200, 40, 40)]):
            draw.rectangle([cx - 18, y + 12 + i * 5, cx + 18, y + 17 + i * 5], fill=col)
        draw.ellipse([cx - 7, y + 11, cx + 7, y + 25], fill=(30, 90, 180), outline=CARD)
    elif key == "jobs":
        base = y + h - 10
        draw.line([x + 16, y + 8, x + 16, base], fill=INK, width=2)
        draw.line([x + 16, base, x + w - 14, base], fill=INK, width=2)
        pts = [(x + 22, y + 12), (x + 62, y + 20), (x + 102, y + 18),
               (x + w - 52, base - 14), (x + w - 24, base - 6)]
        draw.line(pts, fill=TEAL, width=4)
        for px, py in pts:
            draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=CARD, outline=TEAL, width=2)
        draw.polygon([(x + w - 24, base - 6), (x + w - 36, base - 8), (x + w - 28, base - 16)],
                     fill=TEAL)
        for i in range(4):
            bx = x + 30 + i * 34
            draw.rectangle([bx, base - 8 - i * 2, bx + 18, base], fill=(190, 205, 220))
    elif key == "visa":
        draw.rounded_rectangle([x + 14, y + 4, x + 58, y + h - 4], 4, fill=NAVY, outline=INK)
        draw.ellipse([x + 26, y + 8, x + 46, y + 28], outline=(240, 210, 120), width=2)
        draw.line([x + 66, cy, x + 92, cy], fill=RED, width=3)
        draw.polygon([(x + 92, cy), (x + 82, cy - 5), (x + 82, cy + 5)], fill=RED)
        for i in range(8):
            sx = x + 100 + i * 11
            draw.ellipse([sx, y + h - 13, sx + 8, y + h - 5], fill=CARD, outline=RED, width=2)
        draw.rectangle([x + 104, y + 6, x + 110, y + h - 16], fill=GREY)
        draw.rectangle([x + 104, y + 6, x + w - 70, y + 11], fill=(200, 60, 50), outline=INK)
    elif key == "chip":
        draw.rectangle([cx - 28, cy - 14, cx + 28, cy + 14], fill=(28, 32, 40), outline=INK)
        draw.rectangle([cx - 15, cy - 10, cx + 15, cy + 10], fill=(0, 140, 150), outline=CARD)
        f = font(SANS_B, 15)
        draw.text((cx - text_w(draw, "AI", f) / 2, cy - 9), "AI", font=f, fill=(255, 255, 255))
        for i in range(6):
            px = cx - 25 + i * 10
            draw.line([px, cy - 14, px, cy - 17], fill=AMBER, width=3)
            draw.line([px, cy + 14, px, cy + 17], fill=AMBER, width=3)
        for i in range(4):
            py = cy - 15 + i * 10
            draw.line([cx - 34, py, cx - 28, py], fill=AMBER, width=3)
            draw.line([cx + 28, py, cx + 34, py], fill=AMBER, width=3)
        for px in (x + 24, x + w - 24):
            draw.rectangle([px - 5, y + 10, px + 5, y + h - 10], fill=(236, 226, 204), outline=GREY)
    elif key == "atom":
        for ang in (0, 60, 120):
            pts = []
            for t in range(0, 361, 10):
                ex, ey = 34 * math.cos(math.radians(t)), 12 * math.sin(math.radians(t))
                a = math.radians(ang)
                pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                            cy + ex * math.sin(a) + ey * math.cos(a)))
            draw.line(pts, fill=NAVY, width=2)
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=RED, outline=INK)
        draw.rectangle([x + 12, y + 8, x + 40, y + 26], fill=(200, 30, 40), outline=INK)
        draw.rectangle([x + 23, y + 8, x + 29, y + 26], fill=CARD)
        draw.rectangle([x + 12, y + 15, x + 40, y + 19], fill=CARD)
        draw.rectangle([x + w - 40, y + 8, x + w - 12, y + 26], fill=(30, 60, 160), outline=INK)
        draw.rectangle([x + w - 31, y + 8, x + w - 22, y + 26], fill=CARD)
        draw.rectangle([x + w - 40, y + 15, x + w - 12, y + 19], fill=(200, 30, 40))
    elif key == "clipper":
        draw.rectangle([x, y, x + w, y + h], fill=(18, 24, 48))
        for i in range(22):
            sx = x + 8 + (i * 37) % (w - 16)
            sy = y + 5 + (i * 23) % (h - 12)
            draw.ellipse([sx, sy, sx + 2, sy + 2], fill=(255, 255, 255))
        draw.ellipse([x + 16, cy - 15, x + 46, cy + 15], fill=(70, 140, 210), outline=CARD)
        draw.pieslice([x + 16, cy - 15, x + 46, cy + 15], 300, 80, fill=(90, 180, 110))
        draw.ellipse([x + w - 48, cy - 16, x + w - 12, cy + 16], fill=(222, 178, 128), outline=CARD)
        for i, col in enumerate([(200, 140, 90), (240, 210, 170), (190, 110, 80)]):
            draw.arc([x + w - 48, cy - 13 + i * 9, x + w - 12, cy - 1 + i * 9], 0, 180,
                     fill=col, width=4)
        sx, sy = cx, cy - 4
        draw.rectangle([sx - 8, sy - 6, sx + 8, sy + 6], fill=(240, 220, 170), outline=INK)
        draw.rectangle([sx - 34, sy - 4, sx - 10, sy + 4], fill=(60, 110, 190), outline=CARD)
        draw.rectangle([sx + 10, sy - 4, sx + 34, sy + 4], fill=(60, 110, 190), outline=CARD)
        draw.arc([x + 30, y + 6, x + w - 30, y + h + 26], 200, 340, fill=(240, 210, 120), width=2)


def pill(draw, x_right, y, label):
    f = font(SANS_B, 10)
    tw = text_w(draw, label, f)
    draw.rounded_rectangle([x_right - tw - 14, y, x_right, y + 16], 4,
                           fill=STATUS_FILL[label])
    draw.text((x_right - tw - 7, y + 3), label, font=f, fill=(255, 255, 255))


def card(draw, story, x, y, w, h, hero=False):
    num, region, headline, deck, why, source, status, chip, key = story
    draw.rectangle([x, y, x + w, y + h], fill=CARD, outline=LINE, width=1)
    scene_h = 46 if hero else 38
    # draw the scene on its own layer so nothing spills into the text
    layer = Image.new("RGB", (int(w - 2), scene_h), SKY)
    scene(ImageDraw.Draw(layer), key, 0, 0, int(w - 2), scene_h)
    draw._image.paste(layer, (int(x + 1), int(y + 1)))
    # number badge + stat chip over the scene
    draw.ellipse([x + 6, y + 6, x + 28, y + 28], fill=RED, outline=CARD, width=2)
    nf = font(SANS_B, 13)
    draw.text((x + 17 - text_w(draw, str(num), nf) / 2, y + 10), str(num),
              font=nf, fill=(255, 255, 255))
    cf = font(SANS_B, 10)
    cw = text_w(draw, chip, cf)
    draw.rectangle([x + w - cw - 16, y + 6, x + w - 6, y + 22], fill=NAVY)
    draw.text((x + w - cw - 11, y + 9), chip, font=cf, fill=(255, 255, 255))
    tx, tw = x + 9, w - 18
    ty = y + scene_h + 5
    draw.text((tx, ty), region, font=font(SANS_B, 10 if hero else 9), fill=RED)
    ty += 14 if hero else 13
    hf = font(SERIF, 20 if hero else 15)
    ty = draw_lines(draw, tx, ty, wrap(draw, headline, hf, tw, 2), hf, INK,
                    21 if hero else 18)
    df = font(SANS, 11 if hero else 10)
    ty = draw_lines(draw, tx, ty + 1, wrap(draw, deck, df, tw, 2),
                    df, (52, 56, 64), 13 if hero else 13)
    wf = font(SANS_B, 11 if hero else 10)
    ty = draw_lines(draw, tx, ty, wrap(draw, why, wf, tw, 1), wf, TEAL,
                    13 if hero else 13)
    fy = y + h - 21
    draw.line([tx, fy - 4, x + w - 9, fy - 4], fill=LINE, width=1)
    draw.text((tx, fy), source, font=font(SANS, 10), fill=GREY)
    pill(draw, x + w - 9, fy - 1, status)
    if ty > fy - 6:
        print(f"WARN card {num} text reaches {ty}, footer at {fy}")


# rough continent blobs for the locator map, in a 100x52 space
CONTINENTS = [
    [(4, 14), (16, 6), (28, 8), (30, 16), (24, 24), (18, 22), (14, 30), (8, 24)],   # N America
    [(20, 30), (28, 30), (30, 40), (25, 50), (21, 42)],                            # S America
    [(44, 12), (54, 8), (58, 14), (52, 18), (45, 17)],                             # Europe
    [(45, 20), (56, 19), (60, 28), (55, 42), (48, 40), (44, 30)],                  # Africa
    [(58, 10), (78, 6), (90, 12), (86, 22), (74, 24), (66, 30), (60, 20)],         # Asia
    [(80, 34), (92, 33), (94, 42), (84, 44)],                                      # Australia
]
# pin positions (100x52 space) for stories 1..13
PINS = [(58, 11), (50, 35), (67, 24), (62, 25), (84, 14), (71, 18), (57, 21),
        (55, 31), (19, 15), (45, 14), (26, 18), (47, 9), (96, 7)]


def locator_map(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=(232, 238, 232), outline=LINE)
    draw.text((x + 8, y + 5), "WHERE IT HAPPENED", font=font(SANS_B, 9), fill=NAVY)
    draw.text((x + w - 52, y + 5), "PINS 1–13", font=font(SANS_B, 9), fill=GREY)
    mx, my, mw, mh = x + 6, y + 18, w - 12, h - 24
    for blob in CONTINENTS:
        pts = [(mx + px * mw / 100, my + py * mh / 52) for px, py in blob]
        draw.polygon(pts, fill=(168, 188, 158), outline=(120, 145, 115))
    pf = font(SANS_B, 8)
    for i, (px, py) in enumerate(PINS, start=1):
        cxp, cyp = mx + px * mw / 100, my + py * mh / 52
        draw.ellipse([cxp - 7, cyp - 7, cxp + 7, cyp + 7], fill=RED, outline=CARD, width=1)
        draw.text((cxp - text_w(draw, str(i), pf) / 2, cyp - 5), str(i),
                  font=pf, fill=(255, 255, 255))


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    margin = 18
    right = W - margin

    # top bar
    d.rectangle([0, 0, W, 26], fill=NAVY)
    d.text((margin, 6), "THE WORLD IN ONE DAY", font=font(SANS_B, 13), fill=(255, 255, 255))
    tag = "37 DATED STORIES · 13 DRAWN SCENES · MAP · SOURCED · TIMES UTC"
    tf = font(SANS_B, 12)
    d.text((right - text_w(d, tag, tf), 7), tag, font=tf, fill=(255, 220, 150))

    # masthead + map
    d.text((margin, 34), "Thursday 3 December 2026", font=font(SERIF, 47), fill=INK)
    locator_map(d, 712, 34, right - 712, 84)
    d.text((margin, 92), "Kyiv mall strike · November past 2°C · India backs 850-seat house",
           font=font(SERIF_R, 19), fill=RED)
    d.text((margin, 116), "Every story below happened or broke on Thursday 3 December 2026.",
           font=font(SANS, 12), fill=GREY)

    # numbers strip: six figures
    ny, nh = 136, 44
    d.rectangle([margin, ny, right, ny + nh], fill=CARD, outline=LINE)
    d.text((margin + 8, ny + 7), "THURSDAY", font=font(SANS_B, 11), fill=RED)
    d.text((margin + 8, ny + 23), "IN NUMBERS", font=font(SANS_B, 11), fill=RED)
    numbers = [
        ("4+", "killed in Kyiv strike Thu"),
        ("+2.05°C", "November above pre-industrial"),
        ("543→850", "India seat cap backed 177–65"),
        ("181,000", "US jobless filings, 1969 low"),
        ("4,902", "Gaza families hit by flooding"),
        ("3,915", "Nepal missing declared dead"),
    ]
    col_w = (right - margin - 92) / 6
    for i, (big, small) in enumerate(numbers):
        cx0 = margin + 92 + i * col_w
        if i:
            d.line([cx0 - 6, ny + 7, cx0 - 6, ny + nh - 7], fill=LINE, width=1)
        d.text((cx0, ny + 4), big, font=font(SERIF, 24), fill=NAVY)
        d.text((cx0, ny + 32), small, font=font(SANS, 9), fill=GREY)

    # timeline bar
    ty = 186
    d.rectangle([margin, ty, right, ty + 22], fill=NAVY)
    d.text((margin + 8, ty + 5), "THURSDAY IN UTC", font=font(SANS_B, 11),
           fill=(255, 220, 150))
    line = "01:59 Riyadh debris · 02:21 Mackay quake · morning Kyiv mall hit · India vote 177–65 · 15:00 Huang at Senate · 20:14 Clipper flyby"
    d.text((margin + 128, ty + 5), line, font=font(SANS, 12), fill=(255, 255, 255))

    # heroes
    hy, hh, gap = 214, 174, 8
    hw = (right - margin - 2 * gap) / 3
    for i, story in enumerate(HEROES):
        card(d, story, margin + i * (hw + gap), hy, hw, hh, hero=True)

    # two rows of five scene cards
    cy, ch = 396, 158
    cw = (right - margin - 4 * gap) / 5
    for row in range(2):
        for col in range(5):
            story = CARDS[row * 5 + col]
            card(d, story, margin + col * (cw + gap), cy + row * (ch + gap), cw, ch)

    # briefs header
    by = cy + 2 * ch + gap + 8
    d.rectangle([margin, by, right, by + 22], fill=NAVY)
    d.text((margin + 8, by + 5), "ALSO ON THURSDAY 3 DECEMBER — 24 BRIEFS",
           font=font(SANS_B, 12), fill=(255, 255, 255))
    note = "EACH DATED · SOURCED · SQUARE = HOW SURE"
    nf = font(SANS_B, 11)
    d.text((right - 8 - text_w(d, note, nf), by + 6), note, font=nf, fill=(255, 220, 150))

    # briefs: 3 columns x 8 rows, two readable lines each
    grid_y = by + 28
    row_h = 26
    col_w = (right - margin - 2 * 12) / 3
    head_f, sub_f = font(SANS_B, 12), font(SANS, 11)
    for idx, (num, beat, headline, why, source, status) in enumerate(BRIEFS):
        col, row = idx // 8, idx % 8
        x = margin + col * (col_w + 12)
        y = grid_y + row * row_h
        if col:
            d.line([x - 6, grid_y, x - 6, grid_y + 8 * row_h - 6], fill=LINE, width=1)
        d.rectangle([x, y + 3, x + 9, y + 12], fill=STATUS_FILL[status])
        title = f"{num} {beat} — {headline}"
        lines = wrap(d, title, head_f, col_w - 16, 2)
        ly = draw_lines(d, x + 14, y, lines[:1], head_f, INK, 12)
        if len(lines) > 1:
            print(f"WARN brief {num} headline wraps: {title}")
        sub = f"{why} · {source} · {status}"
        sub_lines = wrap(d, sub, sub_f, col_w - 16, 2)
        draw_lines(d, x + 14, ly + 1, sub_lines[:1], sub_f, GREY, 11)
        if len(sub_lines) > 1:
            print(f"WARN brief {num} sub wraps: {sub}")
        d.line([x, y + row_h - 3, x + col_w, y + row_h - 3], fill=(226, 220, 204), width=1)

    # date-check footer
    fy = grid_y + 8 * row_h + 4
    d.rectangle([margin, fy, right, H - 12], fill=(255, 244, 214), outline=AMBER, width=1)
    d.text((margin + 8, fy + 4), "DATE CHECK — NOT 3 DEC, SO EXCLUDED:",
           font=font(SANS_B, 12), fill=RED)
    excl = "29 Nov Spain vote · 30 Nov Duterte trial · 1 Dec Buffett, Mauritania, Estonia crossings · 2 Dec Kyiv 24 dead, MLB lockout"
    d.text((margin + 8, fy + 19), excl, font=font(SANS, 12), fill=INK)
    foot = "Kyiv toll reported as “at least 4” pending official confirmation · Scenes are drawings, not photographs."
    d.text((margin + 8, fy + 33), foot, font=font(SANS, 11), fill=GREY)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out, optimize=True)
    print(f"wrote {out} {os.path.getsize(out)} bytes, stories={len(HEROES)+len(CARDS)+len(BRIEFS)}")


if __name__ == "__main__":
    main()
