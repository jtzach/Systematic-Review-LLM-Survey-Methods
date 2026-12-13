"""Combine the four research illustrations into a printable landscape handout."""
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'manuscript'
WIDTH, HEIGHT = landscape(A4)
INK, MUTED = '#172F49', '#425C74'
PAGES = [
    ('Research map', '#3264AC', 'What do LLM personas model in transportation?',
     'figure1_research_map.pdf',
     'Read across the map. A commuter’s usual trips can inform a mode choice. A pedestrian’s past crossings '
     'can inform a decision to step off the curb. The second task also needs evidence about timing and interaction.'),
    ('Modeling workflow', '#B27706', 'Separate the traveler from today’s situation',
     'figure2_pipeline_panels.png',
     'A traveler usually cycles to work. Today the cycle path is closed. Their usual trips describe the person, '
     'while the closure describes the situation. Keep today’s actual choice aside for testing.'),
    ('Conditioning methods', '#7853A6', 'What changes when the model gets a persona?',
     'figure3_conditioning_panels.png',
     'Use the same trip and options in every condition. Compare A and B to test the value of extra information. '
     'To test how information is represented, give both models the same facts in different formats.'),
    ('Behavioral validation', '#228058', 'Check the people behind the percentages',
     'figure4_validation_example.pdf',
     'The mode split answers a question about the group. A person-level check asks whether Maya and Leo each '
     'received the right prediction. Choose the measure that matches the claim.'),
]


def line(c, x, top, value, size, color, bold=False, right=False):
    c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if right else c.drawString)(x, HEIGHT-top, value)


def paragraph(c, text, x, top, maxwidth, size, leading, maxlines):
    lines = []
    current = ''
    for word in text.split():
        candidate = (current+' '+word).strip()
        if stringWidth(candidate, 'Helvetica', size) > maxwidth:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    assert len(lines) <= maxlines, lines
    for i, value in enumerate(lines):
        line(c, x, top+i*leading, value, size, INK)


def create():
    writer = PdfWriter()
    writer.add_metadata({'/Title': 'LLM personas in transportation | An illustrated guide',
                         '/Author': 'Ioannis Tzachristas and Constantinos Antoniou | Persona Atlas'})
    for n, (section, accent, title, source, takeaway) in enumerate(PAGES, 1):
        stream = BytesIO()
        c = Canvas(stream, pagesize=(WIDTH, HEIGHT), invariant=1)
        line(c, 32, 26, 'PERSONA ATLAS', 11, accent, True)
        line(c, 142, 26, ' /   '+section.upper(), 10, MUTED, True)
        line(c, WIDTH-32, 26, f'VISUAL GUIDE     {n} / 4', 10, MUTED, True, True)
        line(c, 32, 58, title, 23, INK, True)
        c.setStrokeColor(HexColor('#D3E1EE'))
        c.line(32, HEIGHT-69, WIDTH-32, HEIGHT-69)
        f = SOURCE / source
        vector = f.suffix == '.pdf'
        if vector:
            diagram = PdfReader(f).pages[0]
            w, h = float(diagram.mediabox.width), float(diagram.mediabox.height)
        else:
            diagram = ImageReader(str(f))
            w, h = diagram.getSize()
        scale = min((WIDTH-64)/w, 406/h)
        x, y = (WIDTH-w*scale)/2, HEIGHT-79-h*scale
        if not vector:
            c.drawImage(diagram, x, y, w*scale, h*scale, mask='auto')
        if n == 4:
            line(c, 36, 411, 'A parallel test for road users', 15, accent, True)
            paragraph(c, 'Two models might produce the same number of crossings. Compare which pedestrians cross, '
                      'when they move and how drivers respond. A total alone cannot answer those questions.',
                      36, 433, WIDTH-72, 13.5, 18, 3)
        c.setFillColor(HexColor('#F0F5FA'))
        c.roundRect(32, HEIGHT-552, WIDTH-64, 59, 9, stroke=0, fill=1)
        c.setFillColor(HexColor(accent))
        c.roundRect(32, HEIGHT-552, 5, 59, 2.5, stroke=0, fill=1)
        paragraph(c, takeaway, 50, 516, WIDTH-98, 13.2, 18, 2)
        line(c, 32, 576, 'I. Tzachristas and C. Antoniou  /  Technical University of Munich', 9.5, MUTED)
        credit = 'Vector diagram drawn with OpenAI Codex' if vector else 'Illustration made with OpenAI image generation'
        line(c, WIDTH-32, 576, credit+'  /  Illustrative only', 9.5, MUTED, right=True)
        c.showPage()
        c.save()
        page = PdfReader(stream).pages[0]
        if vector:
            page.merge_transformed_page(diagram, Transformation().scale(scale).translate(x, y))
        writer.add_page(page)
        writer.add_outline_item(section, n-1)
    writer.write(ROOT / 'docs' / 'persona-atlas-visual-guide.pdf')


if __name__ == '__main__':
    create()
