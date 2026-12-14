"""Draw original conceptual diagrams for the COMMTR review and Persona Atlas."""
from pathlib import Path
from html import escape
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'manuscript'
INK, MUTED, PAPER = '#252827', '#445455', '#FFFFFF'
BLUE, GOLD, ORANGE = '#9FBCC6', '#F3B44E', '#BB6247'
TEAL, GREEN, ROSE = '#327978', '#A4CE99', '#BF4036'
CREAM, MIST, SUN = '#F9E2B8', '#D6EBF0', '#F5CD49'
from math import hypot

class Plate:
    """A small shared drawing vocabulary keeps print and screen geometry identical."""

    def __init__(self, filename, height, title, description, width=1600):
        self.out = OUT / filename
        self.h = height
        self.is_abstract = filename == 'graphical_abstract'
        size_attr = f'width="{width}" height="{height}"'
        self.scale = 1
        if self.is_abstract:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            import os
            pdfmetrics.registerFont(TTFont("TNR",os.environ.get("TIMES_TTF","C:/Windows/Fonts/times.ttf")))
            self.scale = 15.85*72/2.54/width
            size_attr = f'width="15.85cm" height="{15.85*height/width}cm"'
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" {size_attr} '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
            f'<title id="title">{escape(title)}</title><desc id="description">{escape(description)}</desc>'
        ]
        self.c = Canvas(str(self.out.with_suffix('.pdf')), pagesize=(width*self.scale, height*self.scale), invariant=1)
        self.c.setTitle(title)
        self.c.setSubject(description)
        if self.is_abstract:
            self.c.setAuthor('Ioannis Tzachristas and Constantinos Antoniou')
            self.c.scale(self.scale,self.scale)
        else:
            self.c.setAuthor('Persona Atlas')
        self.c.setLineCap(1)
        self.c.setLineJoin(1)


    def style(self, fill, stroke, weight):
        if self.is_abstract:
            if fill in (INK, MUTED): fill = "#000000"
            if stroke in (INK, MUTED): stroke = "#000000"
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
        face = 'Times-Bold' if bold else 'Times-Roman'
        if self.is_abstract:
            face, bold = 'TNR', False
            if color in (INK, MUTED): color = '#000000'
            if size < 36: size = 9/self.scale
        display_size = f'{size:.4f}' if self.is_abstract else str(size)
        width = stringWidth(words, face, size)
        if limit is not None and width > limit:
            raise ValueError(f'{words} needs {width:.1f} units, only {limit} allocated')
        self.svg.append(f'<text x="{x}" y="{y}" font-family="Times New Roman, Times, serif" '
                        f'font-size="{display_size}" font-weight="{700 if bold else 400}" text-anchor="{align}" '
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
    p.dot(x, y-69*k, 9*k, GOLD, INK, 4*k)
    for sign in (-1, 1):
        p.box(x+sign*64*k-9*k, y-15*k, 18*k, 32*k, 7*k, BLUE, INK, 4*k)
    p.box(x-60*k, y-42*k, 120*k, 88*k, 23*k, PAPER, INK, 5*k)
    for sign in (-1, 1):
        p.dot(x+sign*23*k, y-7*k, 8*k, INK)
        p.dot(x+sign*23*k+2*k, y-10*k, 2.2*k, PAPER)
        p.dot(x+sign*40*k, y+11*k, 5*k, '#E8B4A3')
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
    p.dot(x, y, 26, PAPER)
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


def portrait(p, x, y, alternative):
    skin = '#AF7050' if alternative else '#F6C39C'
    shirt = BLUE if alternative else GOLD
    hair = INK
    p.dot(x, y, 49, MIST if alternative else CREAM)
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


def center(p, x, y, text, size=34, bold=False, width=None, color=INK):
    p.label(x, y, text, size, color, bold, 'middle', width)


def arrow(p, x, y, u, v, color=INK, width=4, tip=15):
    length = hypot(u-x, v-y)
    a, b = (u-x)/length, (v-y)/length
    i, j = u-tip*a, v-tip*b
    p.line(x, y, i, j, color, width)
    p.path([(u,v), (i+.48*tip*b,j-.48*tip*a), (i-.48*tip*b,j+.48*tip*a)], color, 1, color, True)


def tag(p, x, y, text, width, tint=PAPER, size=34):
    p.box(x-width/2, y-31, width, 59, 0, tint, INK, 2.5)
    center(p, x, y+10, text, size, False, width-13)


def num(p, x, y, a, r=23):
    p.dot(x, y, r, ORANGE)
    center(p, x, y+r*.47, str(a), r*1.35, True, 2*r, PAPER)


def database(p, x, y, k=1):
    w, h = 61*k, 46*k
    p.box(x-w, y-h, 2*w, 2*h, 0, GOLD, INK, 3*k)
    for n in range(4):
        t = y-h+n*(2*h/3)
        p.path([(x-w,t), (x-w,t+29*k,x+w,t+29*k,x+w,t),
                (x+w,t-29*k,x-w,t-29*k,x-w,t)] if n == 0 else
               [(x-w,t), (x-w,t+29*k,x+w,t+29*k,x+w,t)], INK, 3*k,
               GOLD if n in [0,3] else None)


def profile(p, x, y):
    p.box(x-87, y-67, 174, 134, 10, CREAM, INK, 3)
    portrait(p, x-23, y, False)
    for dy, end in [(-27,74),(-6,62),(15,71),(36,55)]:
        p.line(x+39, y+dy, x+end, y+dy, MUTED, 4)


def bars(p,x,y):
    p.box(x-78,y-50,144,99,6,MIST,INK,3)
    for dx,h,c in [(-59,28,BLUE),(-27,64,GOLD),(5,47,TEAL)]:
        p.box(x+dx,y+31-h,22,h,0,c,INK,2)
    p.line(x-66,y+31,x+42,y+31,INK,3)
    p.line(x+66,y+18,x+98,y+51,INK,14)
    p.dot(x+50,y+1,36,PAPER,INK,4)
    p.dot(x+50,y+1,30,PAPER,BLUE,6)
    p.path([(x+35,y+2),(x+45,y+11),(x+65,y-10)],TEAL,5)


def travels(p,x,y,k=1):
    bus(p, x-67*k, y, 1.17*k, BLUE)
    bike(p,x+66*k,y,1.12*k,TEAL)


def crossing(p, x, y):
    p.line(x-119,y+37,x+124,y+37,INK,2.4)
    for dx in [-17,7,31,55,79]:
        p.line(x+dx,y+55,x+dx+10,y+42,BLUE,10)
    walker(p,x+35,y-12,1.7,INK)
    p.box(x+91,y-61,30,57,4,INK)
    p.line(x+106,y-4,x+106,y+37,INK,4)
    p.dot(x+106,y-47,8,'#EA8C68')
    p.dot(x+106,y-19,8,GREEN)
    bus(p,x-62,y-1,1.22, GOLD)


BRANCHES = [
    ('sources','Persona sources', 'Whose behavior is represented?',
     ['Observed profiles and trips','Inferred preferences or groups','Authored roles and traits']),
    ('methods','Conditioning methods','How does the model use a persona?',
     ['Prompts, histories and retrieval','Learned representations or tuning','Interacting agents and hybrid models']),
    ('study','Study design','What changes the predictions?',
     ['Compare with context alone','Vary one component at a time','Reserve unseen outcomes for testing']),
    ('travel','Travel and activity','Which trips does a person make?',
     ['Mode, route and destination','Daily schedules and household needs','Responses to fares or service changes']),
    ('road','Road users','How do people interact on the road?',
     ['Crossing and yielding decisions','Driving style and trajectories','Responses to other road users']),
    ('validation','Validation','What does the evidence support?',
     ['Individual choices and group shares','Timing and physical feasibility','Transfer to new people or places'])
]


def mind_map():
    p = Plate('figure1_research_map',960,'Personas in transportation',
              'Six branches connect model design and transportation decisions. '+
              ' '.join(title+'. '+question+' '+'. '.join(lines)+'.' for _,title,question,lines in BRANCHES))
    for i, (name,title,question,leaves) in enumerate(BRANCHES):
        left = i < 3
        x,y = (12 if left else 1034), 12+(i%3)*325
        end = x+554 if left else x
        stem = 690 if left else 910
        p.path([(stem,446+(i%3-1)*50), ((stem+end)/2,446+(i%3-1)*50,
                (stem+end)/2,y+155,end,y+155)],INK,3)
        tint = [CREAM,MIST,'#E7E8DE',CREAM,MIST,'#E7E8DE'][i]
        p.box(x,y+30,554,261,15,PAPER,INK,2.8)
        p.dot(end,y+155,8,GOLD,INK,2)
        p.box(x+22,y+3,425,57,0,tint,INK,2.4)
        icon(p,name,x+58,y+31,INK)
        p.label(x+103,y+43,title,34,INK,True,limit=330)
        p.label(x+24,y+105,question,31,INK,True,limit=510)
        p.line(x+31,y+142,x+31,y+244,INK,2.4)
        for j,leaf in enumerate(leaves):
            row=y+142+j*51
            p.line(x+31,row,x+52,row,INK,2.4)
            p.dot(x+31,row,5.5,GOLD,INK,2)
            p.label(x+62,row+10,leaf,31,INK,limit=481)
    profile(p,800,123)
    center(p,800,242,'Person information',33)
    p.box(654,327,292,271,48,PAPER,INK,3)
    smile(p,800,427,1.05)
    center(p,800,529,'LLM personas',37,True)
    center(p,800,571,'in transportation',33)
    crossing(p,800,788)
    center(p,800,905,'Transport decisions',33)
    p.finish()


def pipeline():
    p = Plate('figure2_pipeline_panels',674,'A test of persona conditioning',
              'Past trips inform a traveler profile. A cycle path closure changes the situation. '
              'Compare a simulated travel choice with the observed choice reserved for testing.')
    xs=[163,569,1009,1441]
    headers=['Past trips','Person profile','Travel choice','Validation']
    for i,x in enumerate(xs):
        num(p,x-130,237,i+1)
        tag(p,x,237,headers[i],203 if i!=1 else 209,size=33)
    database(p,xs[0],380,1.09)
    profile(p,xs[1],378)
    smile(p,xs[2],395,1.24)
    bars(p,xs[3],375)
    for a,b in [(247,468),(668,904),(1115,1348)]:
        arrow(p,a,375,b,375)
    for x,s,t in zip(xs,['Earlier journeys','Usually cycles','Bus or bicycle?','Check the choice'],
                    ['in a travel diary','to work','Predict one trip','for this traveler']):
        center(p,x,506,s,33,width=306)
        center(p,x,546,t,33,width=310)
    tag(p,1009,45,'Current situation',308,MIST)
    center(p,1009,125,'The cycle path is closed today',34)
    arrow(p,1009,146,1009,196)
    p.path([(1441,594),(1441,623),(1150,623)],INK,3.8)
    arrow(p,1441,622,1441,566)
    tag(p,802,623,'Observed trip held out from model development',692,CREAM,size=33)
    p.finish()


def conditioning():
    p=Plate('figure3_conditioning_panels',856,'Four ways to condition a mode choice',
            'Fix the trip and travel options. Compare context alone with a profile, '
            'selected history and a learned representation. No performance is implied.')
    rows=[
        ('(a) Context only', 'Trip and options', 'No person information', 'Scenario prompt', 'Frozen model'),
        ('(b) Explicit profile', 'Same trip and options', 'Usually cycles to work', 'Profile in prompt', 'Frozen model'),
        ('(c) Retrieved history', 'Same trip and options', 'Selected earlier trips', 'History in prompt', 'Frozen model'),
        ('(d) Learned adaptation', 'Same trip and options', 'Training examples', 'Learned parameters', 'Adapted system')
    ]
    for i,(name,trip,info,action,system) in enumerate(rows):
        y=36+i*211
        p.box(10,y,1580,174,24,PAPER,ROSE,4)
        p.box(41,y-30,365,52,0,PAPER,ROSE,3)
        center(p,223,y+7,name,33,False,352)
        p.box(42,y+39,423,112,15,PAPER,'#DBA823',4)
        center(p,253,y+83,trip,33,False,400)
        center(p,253,y+126,info,33,False,400)
        arrow(p,484,y+96,568,y+96,'#DBA823',16,29)
        p.box(590,y+39,540,112,15,PAPER,'#DBA823',4)
        smile(p,674,y+106,.74)
        center(p,916,y+83,action,33,False,371)
        center(p,916,y+126,system,33,False,375)
        arrow(p,1152,y+96,1231,y+96,'#DBA823',16,29)
        travels(p,1402,y+75,.91)
        center(p,1402,y+145,'Mode choice',33)
    p.finish()


def example():
    p=Plate('figure4_validation_example',574,'Correct totals can conceal two individual errors',
             'Illustration only. Maya takes the bus and Leo cycles. Both model predictions are wrong. '
             'The observed and predicted shares still match.')
    for x,s in [(117,'Traveler'),(413,'Observed'),(806,'Predicted')]:
        tag(p,x,46,s,207,MIST if s=='Observed' else CREAM if s=='Predicted' else PAPER)
    smile(p,630,56,.52)
    p.line(992,15,992,555,INK,2)
    for i,(name,f,g) in enumerate([('Maya',bus,bike),('Leo',bike,bus)]):
        y=196+204*i
        portrait(p,117,y,i)
        center(p,117,y+96,name,34)
        for x,m in [(413,f),(806,g)]:
            m(p,x,y,1.64)
            center(p,x,y+96,'Bus' if m==bus else 'Bicycle',34)
        p.line(512,y,581,y,INK,2.5)
        p.line(646,y,710,y,INK,2.5)
        p.line(597,y-17,631,y+17,ROSE,6)
        p.line(597,y+17,631,y-17,ROSE,6)
    center(p,506,552,'Correct individual predictions = 0 of 2',35,True)
    center(p,1298,56,'Group mode shares',36,True)
    for i,(s,c) in enumerate([('Observed',BLUE),('Predicted',GOLD)]):
        x=1038+265*i
        p.box(x,104,34,28,0,c,INK,2)
        p.label(x+44,129,s,32)
    for i,s in enumerate(['Bus','Bicycle']):
        x=1165+i*260
        for j,c in enumerate([BLUE,GOLD]):
            u=x-92+j*97
            p.box(u,223,86,180,0,c,INK,2)
            center(p,u+43,206,'50%',32)
        center(p,x,454,s,34)
    p.line(1030,404,1562,404,INK,2.8)
    center(p,1295,550,'Both shares match',35,True)
    p.finish()


def graphical_abstract():
    INK = "#000000"
    p=Plate('graphical_abstract',640,'Testing persona-conditioned transportation predictions',
            'A persona and a travel setting inform a large language model. '
            'Validation can test travel choices or crossing times. In a hypothetical example, '
            'the model swaps the two travelers’ modes. Both group shares match, but neither prediction is correct.')
    slate,sea,coral='#182F40','#1F6660','#AD3E31'
    def head(x,w,words,tint):
        p.box(x,9,w,65,6,tint,INK,2.4)
        center(p,x+w/2,53,words,38,False,w-20,slate)
    head(9,986,'How do personas shape transportation predictions?',MIST)
    head(1031,560,'Two hypothetical travelers',CREAM)
    for y in range(13,553,22):p.line(1013,y,1013,y+11,slate,2.2)
    # A person and a setting enter the same model.
    center(p,160,130,'Traveler profile',32,color=sea)
    portrait(p,160,205,False)
    center(p,160,299,'Usually cycles',32)
    center(p,160,373,'Current setting',32,color=sea)
    bike(p,104,453,1.21)
    # A temporary closure sign next to the bicycle.
    p.line(188,479,253,479,INK,3)
    p.line(220,465,220,479,INK,4)
    p.dot(220,437,31,coral,INK,2.7)
    p.box(197,431,46,12,1,PAPER)
    center(p,160,542,'Cycle path closed',32)
    arrow(p,264,210,363,271,slate,4.2,17)
    arrow(p,264,448,363,362,slate,4.2,17)
    smile(p,485,316,1.36)
    center(p,485,438,'Large language',32,color=slate)
    center(p,485,474,'model',32,color=slate)
    # The two kinds of transport response require distinct validation.
    arrow(p,606,271,697,210,slate,4.2,17)
    arrow(p,606,362,687,448,slate,4.2,17)
    center(p,835,130,'Travel choices',32,color=sea)
    travels(p,835,205,1.01)
    center(p,835,299,'Who changes mode?',32)
    center(p,835,373,'Road interactions',32,color=sea)
    crossing(p,833,446)
    center(p,835,542,'Who crosses when?',32)
    # A paired comparison retains both individual outcomes.
    for x,s in [(1110,'Traveler'),(1291,'Observed'),(1507,'Predicted')]:
        center(p,x,130,s,32,color=sea)
    for i,(name,actual,pred) in enumerate([('Maya',bus,bike),('Leo',bike,bus)]):
        y=207+i*194
        portrait(p,1110,y,i)
        center(p,1110,y+94,name,32)
        for x,m in [(1291,actual),(1507,pred)]:
            m(p,x,y,1.31)
            center(p,x,y+94,'Bus' if m==bus else 'Bicycle',32)
        p.line(1387,y-14,1415,y+14,coral,6)
        p.line(1387,y+14,1415,y-14,coral,6)
    p.line(1052,333,1573,333,'#B9C9C9',2.4)
    p.box(9,564,1582,67,6,'#E7F2EB',INK,2.4)
    center(p,800,609,'Both mode shares are correct (50% each), yet both individual predictions are wrong.',38,False,1552,slate)
    p.finish()


if __name__ == '__main__':
    mind_map()
    pipeline()
    conditioning()
    example()
    graphical_abstract()
