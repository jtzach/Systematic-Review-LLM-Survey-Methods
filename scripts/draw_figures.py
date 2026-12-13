"""Rebuild the two original scientific diagrams in vector PDF and accessible SVG.

Run with Python and ReportLab. The workflow and methods PNGs are independent
illustrations and are never regenerated or changed by this script.
"""
from pathlib import Path
from html import escape
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'manuscript'
INK, MUTED, PAPER = '#172F49', '#425C74', '#FFFFFF'
BLUE, GOLD, ORANGE = '#3264AC', '#B27706', '#CE5525'
VIOLET, TEAL, GREEN = '#7853A6', '#147A7D', '#228058'
ROSE = '#BA4053'


class Plate:
    """A small shared drawing vocabulary keeps print and screen geometry identical."""

    def __init__(self, filename, height, title, description):
        self.out = OUT / filename
        self.h = height
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="{height}" '
            f'viewBox="0 0 1600 {height}" role="img" aria-labelledby="title description">',
            f'<title id="title">{escape(title)}</title><desc id="description">{escape(description)}</desc>'
        ]
        self.c = Canvas(str(self.out.with_suffix('.pdf')), pagesize=(1600, height), invariant=1)
        self.c.setTitle(title)
        self.c.setSubject(description)
        self.c.setAuthor('Persona Atlas')
        self.c.setLineCap(1)
        self.c.setLineJoin(1)
        self.box(0, 0, 1600, height, 0, PAPER)

    def style(self, fill, stroke, weight):
        if fill:
            self.c.setFillColor(HexColor(fill))
        if stroke:
            self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(weight)
        return (f'fill="{fill or "none"}" stroke="{stroke or "none"}" stroke-width="{weight}" '
                'stroke-linecap="round" stroke-linejoin="round"')

    def box(self, x, y, w, h, radius, fill, stroke=None, weight=3):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                        f'{self.style(fill, stroke, weight)}/>')
        self.c.roundRect(x, self.h-y-h, w, h, radius, stroke=int(bool(stroke)), fill=int(bool(fill)))

    def dot(self, x, y, r, fill, stroke=None, weight=3):
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" {self.style(fill, stroke, weight)}/>')
        self.c.circle(x, self.h-y, r, stroke=int(bool(stroke)), fill=int(bool(fill)))

    def path(self, points, stroke=INK, weight=3, fill=None, close=False):
        # A two-coordinate tuple makes a line. Six coordinates make a cubic curve.
        p = self.c.beginPath()
        p.moveTo(points[0][0], self.h-points[0][1])
        d = ['M' + ' '.join(map(str, points[0]))]
        for xy in points[1:]:
            d.append(('L' if len(xy) == 2 else 'C') + ' '.join(map(str, xy)))
            coords = [n if i % 2 == 0 else self.h-n for i, n in enumerate(xy)]
            (p.lineTo if len(xy) == 2 else p.curveTo)(*coords)
        if close:
            d.append('Z')
            p.close()
        self.svg.append(f'<path d="{" ".join(d)}" {self.style(fill, stroke, weight)}/>')
        self.c.drawPath(p, stroke=int(bool(stroke)), fill=int(bool(fill)))

    def line(self, x1, y1, x2, y2, color=INK, weight=3):
        self.path([(x1, y1), (x2, y2)], color, weight)

    def label(self, x, y, words, size, color=INK, bold=False, align='start', limit=None):
        face = 'Helvetica-Bold' if bold else 'Helvetica'
        width = stringWidth(words, face, size)
        if limit is not None and width > limit:
            raise ValueError(f'{words} needs {width:.1f} units, only {limit} allocated')
        self.svg.append(f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
                        f'font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{align}" '
                        f'fill="{color}">{escape(words)}</text>')
        self.c.setFillColor(HexColor(color))
        self.c.setFont(face, size)
        {'middle': self.c.drawCentredString, 'start': self.c.drawString,
         'end': self.c.drawRightString}[align](x, self.h-y, words)

    def finish(self):
        self.svg.append('</svg>')
        self.out.with_suffix('.svg').write_text(chr(10).join(self.svg) + chr(10), encoding='utf-8', newline='\n')
        self.c.showPage()
        self.c.save()


def smile(p, x, y, k=1):
    """White face, raised mouth corners, round eyes, antenna and blue ear pieces."""
    p.line(x, y-44*k, x, y-65*k, INK, 5*k)
    p.dot(x, y-69*k, 9*k, '#FFBD46', INK, 4*k)
    for sign in (-1, 1):
        p.box(x+sign*64*k-9*k, y-15*k, 18*k, 32*k, 7*k, '#61BBEF', INK, 4*k)
    p.box(x-60*k, y-42*k, 120*k, 88*k, 23*k, PAPER, INK, 5*k)
    for sign in (-1, 1):
        p.dot(x+sign*23*k, y-7*k, 8*k, INK)
        p.dot(x+sign*23*k+2*k, y-10*k, 2.2*k, PAPER)
        p.dot(x+sign*40*k, y+11*k, 5*k, '#FFBDB0')
    p.path([(x-20*k, y+10*k), (x-14*k, y+31*k, x+14*k, y+31*k, x+20*k, y+10*k)], INK, 5.7*k)


def bus(p, x, y, k=1, color=BLUE):
    for xx in (-29, 29):
        p.dot(x+xx*k, y+20*k, 9*k, INK)
        p.dot(x+xx*k, y+20*k, 3.8*k, PAPER)
    p.box(x-45*k, y-25*k, 90*k, 44*k, 8*k, color, INK, 3*k)
    for xx in (-37, -18, 1, 20):
        p.box(x+xx*k, y-18*k, 15*k, 18*k, 3*k, '#EDFAFF', INK, 1.8*k)
    p.line(x-38*k, y+8*k, x+35*k, y+8*k, '#FCDA77', 4*k)
    p.dot(x+41*k, y+10*k, 2.7*k, PAPER)


def bike(p, x, y, k=1, color=TEAL):
    for xx in (-30, 30):
        p.dot(x+xx*k, y+11*k, 17*k, PAPER, INK, 3.5*k)
    for nodes in [[(-30, 11), (-14, -12), (1, 11), (-30, 11)],
                  [(1, 11), (20, -12), (-14, -12), (-18, -21)],
                  [(30, 11), (16, -24), (25, -24)]]:
        p.path([(x+a*k, y+b*k) for a, b in nodes], color, 4.5*k)
    p.line(x-25*k, y-21*k, x-12*k, y-21*k, INK, 4*k)
    p.dot(x+k, y+11*k, 4*k, INK)


def walker(p, x, y, k=1, color=TEAL):
    p.dot(x+5*k, y-21*k, 6*k, color)
    for nodes in [[(3, -10), (-2, 6), (-15, 23)], [(-2, 6), (9, 12), (13, 23)],
                  [(-15, 1), (-9, -8), (3, -10), (9, -2), (17, 1)]]:
        p.path([(x+a*k, y+b*k) for a, b in nodes], color, k*5)


def icon(p, name, x, y, color):
    """Six branch pictograms, each in a white medallion."""
    p.dot(x, y, 31, PAPER)
    if name == 'sources':
        p.box(x-21, y-15, 42, 30, 5, PAPER, color, 3)
        p.dot(x-9, y-5, 5, color)
        p.path([(x-16, y+9), (x-16, y-1, x-2, y-1, x-2, y+9)], color, 2.8)
        for dy in (-6, 1, 8):
            p.line(x+4, y+dy, x+15, y+dy, color, 2.6)
    elif name == 'methods':
        for dy, dx in [(-14, 6), (0, -7), (14, 9)]:
            p.line(x-17, y+dy, x+17, y+dy, color, 3.4)
            p.dot(x+dx, y+dy, 4.6, PAPER, color, 3.4)
    elif name == 'study':
        p.box(x-15, y-18, 30, 38, 4, PAPER, color, 3)
        p.box(x-7, y-22, 14, 8, 3, PAPER, color, 2.8)
        for d in (-4, 8):
            p.path([(x-10, y+d), (x-7, y+d+3), (x-3, y+d-3)], color, 2.5)
            p.line(x+2, y+d, x+9, y+d, color, 2.5)
    elif name == 'travel':
        bus(p, x, y, .49, color)
    elif name == 'road':
        walker(p, x-4, y-3, .77, color)
        for dx in (-15, -5, 5, 15):
            p.line(x+dx-1, y+20, x+dx+2, y+16, color, 3)
        p.box(x+11, y-18, 9, 18, 3, color)
        p.dot(x+15.5, y-13, 2.4, PAPER)
        p.dot(x+15.5, y-5, 2.4, '#73E0BE')
        p.line(x+15.5, y, x+15.5, y+10, color, 2.5)
    elif name == 'validation':
        p.dot(x-3, y-3, 16, PAPER, color, 3.6)
        p.path([(x-11, y-3), (x-5, y+3), (x+5, y-9)], color, 3.6)
        p.line(x+9, y+9, x+19, y+19, color, 5.5)


def skyline(p):
    """A small transit scene above the central topic."""
    p.dot(866, 95, 29, '#FFD988')
    for x, y, w in [(685, 140, 45), (733, 99, 49), (780, 128, 40), (819, 116, 46), (868, 150, 44)]:
        p.box(x, y, w, 203-y, 5, '#E0ECF7', '#A2BDDA', 2)
        for xx in range(x+10, x+w-5, 13):
            for yy in range(y+12, 181, 18):
                p.line(xx, yy, xx, yy+5, '#92AFCD', 4)
    p.line(656, 203, 942, 203, '#6A8BAA', 3)
    for x, y in [(678, 170), (916, 161)]:
        p.line(x, y, x, 202, INK, 3)
        p.dot(x, y-8, 18, '#A6DBBE', '#318969', 2.5)
    bus(p, 795, 169, 1.17, '#528BD9')
    p.line(742, 218, 795, 218, '#C0D4E7', 3)
    p.line(805, 218, 842, 218, '#C0D4E7', 3)


def street(p):
    """A marked crossing below the central topic."""
    p.line(644, 836, 956, 836, '#7296B1', 3)
    p.line(661, 872, 939, 872, '#C5D6E4', 3)
    for xx in range(793, 887, 22):
        p.path([(xx, 844), (xx+12, 844), (xx+5, 865), (xx-8, 865)], None, 0, '#9DB2C7', True)
    p.path([(655, 820), (655, 798, 656, 795, 678, 792), (693, 772), (733, 772),
            (750, 792), (771, 795), (778, 796, 780, 802, 780, 820)], INK, 3.5, '#FFA55C', True)
    p.path([(684, 793), (697, 777), (730, 777), (743, 793)], INK, 2.5, '#FFF5DC', True)
    p.line(713, 778, 713, 793, INK, 2.5)
    for xx in (681, 756):
        p.dot(xx, 822, 12, INK)
        p.dot(xx, 822, 5, '#DBE9F4')
    walker(p, 839, 790, 1.78, '#227C79')
    p.line(919, 779, 919, 834, INK, 5)
    p.box(903, 721, 32, 63, 9, INK)
    for y, c in [(734, '#FF9C93'), (752, '#FFDC87'), (770, '#73D7AF')]:
        p.dot(919, y, 6, c)


BRANCHES = [
    ('sources', 'Persona sources', GOLD, '#FFFAEB', 'Whose behavior is represented?',
     ['Observed profiles and trip histories', 'Inferred preferences or groups', 'Authored roles and traits']),
    ('methods', 'Conditioning methods', ORANGE, '#FFF3EB', 'How does the model use a persona?',
     ['Prompts, histories and retrieval', 'Learned representations or tuning', 'Interacting agents and hybrid models']),
    ('study', 'Study design', BLUE, '#F1F6FF', 'What explains a change in predictions?',
     ['Compare with context alone', 'Vary one model component at a time', 'Reserve unseen outcomes for testing']),
    ('travel', 'Travel and activity', VIOLET, '#F8F3FF', 'Which trips does a person make?',
     ['Mode, route and destination', 'Daily schedules and household needs', 'Responses to fares and service changes']),
    ('road', 'Road users', TEAL, '#EBF9F9', 'How do people interact on the road?',
     ['Crossing and yielding decisions', 'Driving style and trajectories', 'Responses to other road users']),
    ('validation', 'Validation', GREEN, '#EFF9F2', 'What does the evidence support?',
     ['Individual choices and group shares', 'Timing and physical feasibility', 'Transfer to new people or places']),
]


def mind_map():
    p = Plate('figure1_research_map', 960, 'LLM personas in transportation',
              'Six branches connect people and modeling methods to transportation behavior and evidence. '
              + ' '.join(title + '. ' + ' '.join(s + '.' for s in lines)
                         for _, title, _, _, _, lines in BRANCHES))
    # Continuous colored stems connect the central hub to six tributary trees.
    for i, (_, _, color, _, _, _) in enumerate(BRANCHES):
        j = i % 3
        x = (lambda u: u) if i < 3 else (lambda u: 1600-u)
        end_y = (155, 480, 805)[j]
        start_y = (392, 480, 568)[j]
        p.path([(x(691), start_y), (x(580), start_y, x(649), end_y, x(551), end_y)],
               color, 9)
    skyline(p)
    street(p)
    for i, (name, title, tint, pale, question, leaves) in enumerate(BRANCHES):
        # Reserve a separate connector beside every label, so no line crosses text.
        x, y = (10 if i < 3 else 1035), 10+(i % 3)*325
        p.box(x, y, 555, 290, 24, pale, tint, 2.2)
        p.box(x, y, 555, 78, 24, tint)
        p.box(x, y+39, 555, 39, 0, tint)
        icon(p, name, x+43, y+39, tint)
        p.label(x+91, y+51, title, 36, PAPER, True, limit=452)
        p.label(x+22, y+117, question, 26, INK, True, limit=519)
        p.line(x+28, y+147, x+28, y+248, tint, 3.2)
        for n, s in enumerate(leaves):
            yy = y+154+n*47
            p.path([(x+28, yy-9), (x+28, yy+1, x+31, yy+4, x+42, yy+4), (x+48, yy+4)], tint, 3.2)
            p.dot(x+49, yy+4, 5, tint)
            p.label(x+65, yy+13, s, 25.5, INK, limit=481)
        p.dot(x+555 if i < 3 else x, y+145, 8, PAPER, tint, 4)
    # The hub has one friendly LLM face. Decorative scenes distinguish trips
    # from street interactions without encoding magnitudes or extra observations.
    p.dot(800, 480, 178, PAPER, '#C7D9EB', 3)
    p.dot(800, 480, 164, '#EDF5FF')
    smile(p, 800, 424, 1.13)
    p.label(800, 528, 'LLM personas', 38, INK, True, 'middle', 300)
    p.label(800, 572, 'in transportation', 31, INK, True, 'middle', 271)
    p.finish()


def portrait(p, x, y, alternative):
    skin = '#AF7050' if alternative else '#F6C39C'
    shirt = '#74CABC' if alternative else '#FFAF89'
    hair = '#243951'
    p.dot(x, y, 49, '#E7F5F1' if alternative else '#FFEDDA')
    if not alternative:
        p.box(x-33, y-36, 66, 62, 24, hair)
    p.path([(x-35, y+36), (x-34, y+5, x+34, y+5, x+35, y+36),
            (x+20, y+52, x-20, y+52, x-35, y+36)], INK, 3, shirt, True)
    p.dot(x, y-7, 25, skin, INK, 2.8)
    if alternative:
        for dx, dy, rad in [(-20,-23,10), (-11,-29,11), (0,-28,13), (13,-27,11), (21,-20,9)]:
            p.dot(x+dx, y+dy, rad, hair)
        for dx in (-11, 11):
            p.dot(x+dx, y-6, 8, skin, INK, 2.3)
        p.line(x-3, y-6, x+3, y-6, INK, 2)
    else:
        p.path([(x-26, y-5), (x-29, y-42, x+23, y-46, x+27, y-6),
                (x+18, y-8, x+14, y-15, x+7, y-22), (x-1, y-12, x-15, y-7, x-26, y-5)], hair, 2, hair)
    for d in (-11, 11):
        p.dot(x+d, y-5, 2.8, INK)
    p.path([(x-7, y+5), (x-5, y+12, x+5, y+12, x+7, y+5)], INK, 2.8)


def example():
    p = Plate('figure4_validation_example', 610, 'When group shares hide individual errors',
              'Hypothetical example. Maya takes the bus and Leo cycles. The model predicts the opposite '
              'for each. Both sets have half bus and half bicycle trips. Neither person is predicted correctly.')
    p.box(10, 10, 1580, 590, 26, PAPER, '#CFDDEA', 2.5)
    p.box(10, 10, 1580, 86, 26, INK)
    p.box(10, 54, 1580, 42, 0, INK)
    p.label(46, 67, 'Can the model get the totals right and both people wrong?', 38, PAPER, True, limit=1130)
    p.box(1232, 29, 325, 48, 24, '#E9F2FF')
    p.label(1394, 62, 'Hypothetical example', 26, INK, True, 'middle', 303)
    p.label(60, 161, 'Commuter', 30, MUTED, True)
    p.label(456, 161, 'Observed trip', 30, BLUE, True, 'middle')
    smile(p, 669, 147, .43)
    p.label(720, 161, 'Model prediction', 30, VIOLET, True)
    p.line(48, 184, 1000, 184, '#C8D6E4', 2)
    p.line(48, 365, 1000, 365, '#DCE5EC', 2)
    for n, (name, first, second) in enumerate([('Maya', bus, bike), ('Leo', bike, bus)]):
        y = 273+n*185
        portrait(p, 105, y, n)
        p.label(180, y+10, name, 32, INK, True)
        for x, method in [(446, first), (820, second)]:
            method(p, x, y-21, 1.26)
            p.label(x, y+58, 'Bus' if method is bus else 'Bicycle', 28, INK, True, 'middle')
        # Explicit mismatches avoid relying on color to communicate correctness.
        p.dot(630, y-2, 26, '#FFF1EF', ROSE, 2.6)
        p.line(619, y-13, 641, y+9, ROSE, 5)
        p.line(641, y-13, 619, y+9, ROSE, 5)
    p.line(1023, 121, 1023, 571, '#D8E2ED', 2.5)
    p.box(1052, 121, 510, 266, 22, '#EBF7F1')
    p.label(1080, 167, 'Group shares match', 32, GREEN, True)
    for n, header in enumerate(['Observed', 'Predicted']):
        y = 196+n*68
        p.label(1080, y+34, header, 25, INK, True)
        for i, color in enumerate([BLUE, TEAL]):
            x = 1222+i*154
            p.box(x, y, 154, 48, 0, color)
            p.label(x+77, y+33, '50%', 25, PAPER, True, 'middle')
    for x, color, label in [(1223, BLUE, 'Bus'), (1375, TEAL, 'Bicycle')]:
        p.dot(x+10, 349, 9, color)
        p.label(x+30, 358, label, 25, INK)
    p.box(1052, 404, 510, 166, 22, '#FFF0F1')
    p.label(1080, 453, 'Individual choices differ', 32, ROSE, True, limit=455)
    p.label(1080, 532, '0 of 2', 54, ROSE, True)
    p.label(1252, 528, 'predicted correctly', 28, INK, True, limit=290)
    p.finish()


if __name__ == '__main__':
    mind_map()
    example()
