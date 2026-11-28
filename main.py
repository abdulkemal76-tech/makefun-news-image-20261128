#!/usr/bin/env python3
"""28 November 2026 - the world in one broadsheet.

Draws a dense, dated newspaper front page for Saturday 28 November 2026
entirely at runtime with the Python standard library only.  No image is
embedded: every pixel is produced by the code below (a small 5x7 bitmap
font, rectangles, and a hand-rolled PNG encoder).

Output: <MAKEFUN_OUTPUT_DIR or /output or ./output>/entry.png, 1024x1024.
Deterministic: two runs write byte-identical files.
"""

import binascii
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (246, 241, 229)
INK = (25, 25, 25)
NAVY = (20, 38, 74)
CREAM = (246, 241, 229)
RED = (140, 29, 24)
GREY = (90, 86, 76)

# ---------------------------------------------------------------------------
# 5x7 bitmap font.  Each glyph is 7 rows of 5 bits, '1' = ink.
# ---------------------------------------------------------------------------

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    # bullet, used as a separator dot
    "\u2022": ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    # check mark, used for confirmed stories
    "\u2713": ("00000", "00000", "00001", "00010", "10100", "01000", "00000"),
}

CHAR_W = 6  # glyph advance in font units (5 px glyph + 1 px gap)


def text_width(text, scale):
    return len(text) * CHAR_W * scale


# ---------------------------------------------------------------------------
# Canvas: an RGB bytearray we paint on, then encode as PNG by hand.
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg * (width * height))

    def set_pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def draw_text(self, x, y, text, scale, color, bold=False):
        text = text.upper()
        cx = x
        for ch in text:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += CHAR_W * scale
                continue
            for r in range(7):
                row = glyph[r]
                for c in range(5):
                    if row[c] == "1":
                        px = cx + c * scale
                        py = y + r * scale
                        self.fill_rect(px, py, scale, scale, color)
                        if bold:
                            self.fill_rect(px + 1, py, scale, scale, color)
            cx += CHAR_W * scale

    def draw_text_centered(self, y, text, scale, color, bold=False, cx=WIDTH // 2):
        w = text_width(text, scale)
        self.draw_text(cx - w // 2, y, text, scale, color, bold=bold)


def wrap_text(text, max_chars):
    """Greedy word wrap to at most max_chars per line; hard-splits long words."""
    words = text.upper().split(" ")
    lines = []
    cur = ""
    for word in words:
        while len(word) > max_chars:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:max_chars])
            word = word[max_chars:]
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur = cur + " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(text, max_chars, max_lines):
    """Wrap text, keeping at most max_lines lines (last line trimmed)."""
    lines = wrap_text(text, max_chars)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max_chars - 1] + "."
    return lines


# ---------------------------------------------------------------------------
# The news of Saturday 28 November 2026.
# Each story: (headline, one-line summary, source, confirmed?)
# confirmed=True  -> check mark: confirmed by the named outlet.
# confirmed=False -> "?" mark: a claim, disputed, or witness report.
# Every date below is 28 Nov 2026 unless noted in the summary.
# ---------------------------------------------------------------------------

LEAD = [
    (
        "BLAST BESIDE AFGHAN SCHOOL KILLS 10",
        "Most victims students; 110 hurt - AP",
        "AP",
        True,
    ),
    (
        "TAIWAN VOTES AS CHINA SENDS WARPLANES",
        "KMT holds Taipei; nuclear vote held - REUTERS",
        "REUTERS",
        True,
    ),
    (
        "STORM BLACKS OUT 900,000 IN US EAST",
        "Thanksgiving storm forces Macy's parade to Sat - AP",
        "AP",
        True,
    ),
]

# (region title, header colour, stories)
SECTIONS = [
    (
        "ASIA",
        (122, 31, 31),
        [
            (
                "MYANMAR STRIKE HITS WEDDING, ~20 DEAD",
                "Children among the dead - REPORTS",
                "REPORTS",
                False,
            ),
            (
                "INDONESIA ENDS SEARCH FOR MINERS",
                "14 missing after Java mine flood - AP",
                "AP",
                True,
            ),
            (
                "SHENZHOU CREWS HAND OVER IN ORBIT",
                "Shenzhou-23/-24 handover done - XINHUA",
                "XINHUA",
                True,
            ),
            (
                "JAPAN WEIGHS NUCLEAR SUBMARINE DEBATE",
                "Tokyo mulls sub debate - JAPAN TIMES",
                "JAPAN TIMES",
                True,
            ),
            (
                "KAMCHATKA HIT BY 6.7 EARTHQUAKE",
                "Strong quake jolts far east - ANI",
                "ANI",
                True,
            ),
        ],
    ),
    (
        "EUROPE",
        (31, 58, 95),
        [
            (
                "GERMANY PASSES RECORD 556BN-EURO BUDGET",
                "Passes 317-260; 12bn for Kyiv - AP",
                "AP",
                True,
            ),
            (
                "EU SUMMIT FAILS ON BUDGET, UKRAINE LOAN",
                "Leaders quit Brussels; loan held - AP",
                "AP",
                True,
            ),
            (
                "RUSSIA CLAIMS 1,246 DRONES DOWNED",
                "Unverified claim; 9 killed - REUTERS",
                "REUTERS",
                False,
            ),
            (
                "SPAIN HEADS TO SNAP ELECTION SUNDAY",
                "Polls put conservatives ahead - REUTERS",
                "REUTERS",
                True,
            ),
            (
                "DEPARDIEU ORDERED TO STAND TRIAL",
                "Star faces rape and assault trial - AFP",
                "AFP",
                True,
            ),
        ],
    ),
    (
        "NORTH AMERICA",
        (30, 90, 70),
        [
            (
                "BLACK FRIDAY SALES TOP 13BN DOLLARS",
                "Online sales set to cross $13bn - ADOBE",
                "ADOBE",
                True,
            ),
            (
                "HACKERS BREACH US AIR FORCE CLOUD",
                "Cloud One breached - REUTERS",
                "REUTERS",
                True,
            ),
            (
                "CANADA UPHOLDS QUEBEC SYMBOLS BAN",
                "Ban for public servants upheld - COURT",
                "COURT",
                True,
            ),
            (
                "MEXICO PROTESTS US DEA TIP LINE",
                "Mexico files complaint - PBS",
                "PBS",
                True,
            ),
            (
                "WALL ST BEST WEEK SINCE APRIL 2025",
                "S&P 500 up 1.6% Friday to 7,297 - AP",
                "AP",
                True,
            ),
        ],
    ),
    (
        "SOUTH AMERICA",
        (138, 90, 0),
        [
            (
                "EL NINO FLOODS DROWN PERU AND ECUADOR",
                "Ecuador: 34 dead, 47,000 hit - AP",
                "AP",
                True,
            ),
            (
                "PERU HELICOPTER CRASH KILLS EIGHT",
                "Air force chopper down in VRAEM - AP",
                "AP",
                True,
            ),
            (
                "ARGENTINA BANS MONEY PRINTING",
                "Congress bars bank funding bills - AP",
                "AP",
                True,
            ),
            (
                "TRIBUNAL REJECTS FALKLANDS OIL BLOCK",
                "Votes 18-3; lacks jurisdiction - ITLOS",
                "ITLOS",
                True,
            ),
            (
                "BRAZIL EDGES USA 92-88 IN QUALIFIER",
                "Brazil delay US qualification - FIBA",
                "FIBA",
                True,
            ),
        ],
    ),
    (
        "AFRICA",
        (91, 45, 110),
        [
            (
                "KENYA CULT LEADER GUILTY OF 123 DEATHS",
                "Convicted over Shakahola deaths - AP",
                "AP",
                True,
            ),
            (
                "DRC EBOLA CASES PASS 12,000",
                "Outbreak passes 12,000 cases - REPORTS",
                "REPORTS",
                False,
            ),
            (
                "GUINEA-BISSAU JUNTA DELAYS ELECTIONS",
                "Vote pushed to Nov 2028 - REUTERS",
                "REUTERS",
                True,
            ),
            (
                "RUSSIAN FLOTILLA TURNS BACK FROM LIBYA",
                "U-turn after corvette sunk - REUTERS",
                "REUTERS",
                True,
            ),
            (
                "SENEGAL YOUTH RISK SEA FOR EUROPE",
                "Youth brave deadly crossings - AP",
                "AP",
                True,
            ),
        ],
    ),
    (
        "MIDDLE EAST",
        (122, 74, 18),
        [
            (
                "SAUDI DEFENCES STOP HOUTHI MISSILE",
                "Riyadh missile stopped - COALITION",
                "COALITION",
                True,
            ),
            (
                "ISRAELI STRIKE KILLS TWO MSF STAFF",
                "Medics killed outside Gaza clinic - MSF",
                "MSF",
                True,
            ),
            (
                "US DISABLES SHIP IN IRAN BLOCKADE",
                "Ship struck after warnings - CENTCOM",
                "CENTCOM",
                True,
            ),
            (
                "IRAN TANKER CLAIMS CALLED FABRICATED",
                "Tehran claim denied by US - GULF NEWS",
                "GULF NEWS",
                False,
            ),
            (
                "NETANYAHU OFFERS EISENKOT ROTATION",
                "Offers rival first turn in govt - TOI",
                "TOI",
                True,
            ),
        ],
    ),
    (
        "OCEANIA",
        (15, 94, 110),
        [
            (
                "VICTORIA: LABOR OUT AFTER 12 YEARS",
                "Conservatives win landslide - ABC",
                "ABC",
                True,
            ),
            (
                "ALL BLACKS BEAT ENGLAND 26-8",
                "NZ bounce back at Twickenham - REUTERS",
                "REUTERS",
                True,
            ),
            (
                "NZ 356 AS AKASH DEEP TAKES FIVE",
                "India bowler stars on day 2 - REPORTS",
                "REPORTS",
                True,
            ),
            (
                "VON DELLINGSHAUSEN LEADS AUSSIE PGA",
                "German leads by 3 in Sydney - AP",
                "AP",
                True,
            ),
            (
                "SOLOMONS SIGN PACT WITH AUSTRALIA",
                "Pacific security ties tighten - REPORTS",
                "REPORTS",
                True,
            ),
        ],
    ),
]

NOTES_LINES = [
    "ALSO IN BRIEF - 28 NOV 2026:",
    "HUAWEI GUILTY ON 10 OF 12 COUNTS.",
    "BEPICOLOMBO REACHES MERCURY.",
    "PANDA RAN RAN ARRIVES IN BELGIUM.",
    "JETS CLIP WINGS AT REAGAN NATIONAL.",
    "",
    "HOW TO READ: \u2713 = CONFIRMED BY THE",
    "NAMED OUTLET. ? = CLAIM OR DISPUTED.",
    "EVERY STORY DATED 28 NOV 2026.",
]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

MARGIN = 16
COL_W = 488
COL_X = (MARGIN, MARGIN + COL_W + 16)
ROW_Y = (230, 422, 614, 806)
ROW_H = 190
SECTION_HEAD_H = 26
STORY_PITCH = 31


def draw_masthead(cv):
    cv.fill_rect(8, 8, WIDTH - 16, 112, NAVY)
    cv.draw_text_centered(20, "THE WORLD IN ONE DAY", 3, CREAM, bold=True)
    cv.draw_text_centered(50, "SATURDAY 28 NOVEMBER 2026", 5, CREAM, bold=True)
    cv.hline(60, 96, WIDTH - 120, (200, 170, 90), thick=2)
    cv.draw_text_centered(
        100, "ONE DAY  -  ONE PAGE  -  EVERY REGION  -  38 STORIES", 2, CREAM
    )


def draw_lead(cv):
    y0 = 128
    cv.fill_rect(8, y0, WIDTH - 16, 94, (255, 253, 245))
    cv.hline(8, y0, WIDTH - 16, RED, thick=3)
    cv.draw_text(16, y0 + 8, "THE DAY IN BRIEF", 2, RED, bold=True)
    cv.hline(16, y0 + 26, WIDTH - 32, INK, thick=1)
    col_w = 320
    for i, (headline, summary, source, confirmed) in enumerate(LEAD):
        x = 16 + i * (col_w + 16)
        mark = "\u2713" if confirmed else "?"
        cv.draw_text(x + col_w - 12, y0 + 8, mark, 2, RED, bold=True)
        head_lines = fit_lines(headline, 26, 2)
        yy = y0 + 32
        for line in head_lines:
            cv.draw_text(x, yy, line, 2, INK, bold=True)
            yy += 15
        sum_lines = fit_lines(summary, 26, 2)
        for line in sum_lines:
            cv.draw_text(x, yy, line, 2, GREY)
            yy += 14


def draw_section(cv, col, row, title, colour, stories):
    x = COL_X[col]
    y = ROW_Y[row]
    cv.fill_rect(x, y, COL_W, SECTION_HEAD_H, colour)
    cv.draw_text(
        x + 8, y + 6, title + "  -  " + str(len(stories)) + " STORIES", 2, CREAM, bold=True
    )
    cv.draw_text(x + COL_W - 8 - text_width("28 NOV 2026", 2), y + 6, "28 NOV 2026", 2, CREAM)
    cv.fill_rect(x, y + SECTION_HEAD_H, COL_W, 2, colour)
    yy = y + SECTION_HEAD_H + 8
    for headline, summary, source, confirmed in stories:
        head = fit_lines(headline, 39, 1)[0]
        cv.draw_text(x + 4, yy, head, 2, INK, bold=True)
        mark = "\u2713" if confirmed else "?"
        cv.draw_text(x + COL_W - 14, yy, mark, 2, RED, bold=True)
        body_lines = fit_lines(summary, 39, 1)
        cv.draw_text(x + 4, yy + 15, body_lines[0], 2, GREY)
        yy += STORY_PITCH


def draw_notes(cv):
    x = COL_X[1]
    y = ROW_Y[3]
    cv.fill_rect(x, y, COL_W, SECTION_HEAD_H, INK)
    cv.draw_text(x + 8, y + 6, "ALSO IN BRIEF  +  HOW TO READ", 2, CREAM, bold=True)
    cv.fill_rect(x, y + SECTION_HEAD_H, COL_W, 2, INK)
    yy = y + SECTION_HEAD_H + 8
    for line in NOTES_LINES:
        if line == "":
            yy += 6
            continue
        cv.draw_text(x + 4, yy, line, 2, INK)
        yy += 15


def draw_footer(cv):
    cv.hline(8, 996, WIDTH - 16, INK, thick=2)
    cv.draw_text_centered(
        1002,
        "ALL EVENTS 28 NOVEMBER 2026 - SOURCES NAMED WITH EACH STORY",
        2,
        INK,
    )


def draw_page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    # outer frame
    cv.fill_rect(0, 0, WIDTH, 4, NAVY)
    cv.fill_rect(0, HEIGHT - 4, WIDTH, 4, NAVY)
    cv.fill_rect(0, 0, 4, HEIGHT, NAVY)
    cv.fill_rect(WIDTH - 4, 0, 4, HEIGHT, NAVY)
    draw_masthead(cv)
    draw_lead(cv)
    for i, (title, colour, stories) in enumerate(SECTIONS):
        col = i % 2
        row = i // 2
        draw_section(cv, col, row, title, colour, stories)
    draw_notes(cv)
    draw_footer(cv)
    return cv


# ---------------------------------------------------------------------------
# PNG encoder (truecolour RGB, filter 0, zlib level 9 - fully deterministic)
# ---------------------------------------------------------------------------

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.path.isdir("/output"):
        return "/output"
    return os.path.join(".", "output")


def main():
    outdir = output_dir()
    os.makedirs(outdir, exist_ok=True)
    cv = draw_page()
    data = encode_png(cv)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
