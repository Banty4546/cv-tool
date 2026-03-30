"""
pdf_generator.py  -  Synpulse branded resume PDF

Font sizes:
  - Name         : 32pt, Title Case  #8B0000 (dark red) just first name
  - Job title    : 14pt, ALL CAPS
  - Quote        : 14pt, Orange colour
  - Headings     : 18pt, #8B0000 (dark red)
  - Body text    : 11pt Tahoma

Layout:
  - Right column : Languages + Interests (min 3, default: Reading/Music/Travelling)
  - About heading: "About (PERSON_NAME)"
  - Bullet colour: Orange (#E8501A)

Fonts: Built-in Tahoma family only — zero file loading, zero hangs.
Single-pass rendering via canvas callback.
"""

import os
import html
import random

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable, KeepTogether,
)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.colors import HexColor

# ── Brand colours ─────────────────────────────────────────────────────────────
ORANGE       = HexColor('#E8501A')
HEADING_RED  = HexColor('#8B0000')   # all section headings
DARK_GRAY    = HexColor('#3D3D3D')
MID_GRAY     = HexColor('#6B6B6B')
WHITE        = colors.white

PAGE_W, PAGE_H = A4
ML, MR, MT, MB = 20*mm, 20*mm, 25*mm, 20*mm

LOGO_PATH = os.path.join(os.path.dirname(__file__), 'static', 'Synpulse-logo.jpg')

DEFAULT_INTERESTS = ['Reading', 'Music', 'Travelling']

# ── Motivational quotes ───────────────────────────────────────────────────────
_QUOTES = [
    "The only way to do great work is to love what you do. - Steve Jobs",
    "Success is not final, failure is not fatal: courage to continue is what counts. - Churchill",
    "Believe you can and you are halfway there. - Theodore Roosevelt",
    "Your limitation is only your imagination.",
    "Great things never come from comfort zones.",
    "Dream it. Wish it. Do it.",
    "The harder you work, the greater you feel when you achieve it.",
    "Don't stop when you're tired. Stop when you're done.",
    "Opportunities don't happen, you create them. - Chris Grosser",
    "The secret of getting ahead is getting started. - Mark Twain",
    "It always seems impossible until it's done. - Nelson Mandela",
    "Act as if what you do makes a difference. It does. - William James",
    "Don't watch the clock; do what it does. Keep going. - Sam Levenson",
]

# ── Helper: safe XML escape ───────────────────────────────────────────────────
def _esc(text) -> str:
    return html.escape(str(text or ''), quote=False)


# ── Helper: resolve interests list (min 3) ────────────────────────────────────
def _resolve_languages(raw) -> list:
    items = [i for i in (raw or []) if str(i).strip()]
    if not items:
        items = ['English', 'Hindi']
    return items


def _resolve_interests(raw) -> list:
    items = [i for i in (raw or []) if str(i).strip()]
    if len(items) < 3:
        for d in DEFAULT_INTERESTS:
            if d not in items:
                items.append(d)
            if len(items) >= 3:
                break
    return items


# ── Canvas callback: logo + page number on every page ─────────────────────────
def _draw_header_footer(canvas, doc):
    canvas.saveState()

    lh = 18 * mm          # bigger logo
    lw = lh * 4.2          # maintain aspect ratio
    ly = PAGE_H - 13 * mm  # position from top
    drawn = False
    if os.path.exists(LOGO_PATH):
        try:
            canvas.drawImage(LOGO_PATH, ML, ly - lh,
                             width=lw, height=lh,
                             preserveAspectRatio=True)
            drawn = True
        except Exception:
            pass
    if not drawn:
        _text_logo(canvas, ML, ly)

    # Thin separator — placed with extra gap below logo
    canvas.setStrokeColor(HexColor('#EEEEEE'))
    canvas.setLineWidth(0.5)
    canvas.line(ML, PAGE_H - MT + 0*mm, PAGE_W - MR, PAGE_H - MT + 0*mm)

    canvas.setFillColor(MID_GRAY)
    canvas.setFont('Helvetica', 7)
    canvas.drawRightString(PAGE_W - MR, MB - 8*mm, f'Page {doc.page}')

    canvas.restoreState()


def _text_logo(c, x, y):
    rh, rw = 10*mm, 38*mm
    c.setFillColor(ORANGE)
    c.roundRect(x, y - rh, rw, rh, 2.5, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(x + 3*mm, y - rh * 0.55, 'synpulse')
    c.setFillColor(MID_GRAY)
    c.setFont('Helvetica', 5.5)
    c.drawString(x + 3*mm, y - rh * 0.95, 'solve . evolve')


# ── Paragraph styles ──────────────────────────────────────────────────────────
def _make_styles():
    return {
        # 32pt – First name only, dark red (#8B0000)
        'name': ParagraphStyle('pname',
            fontName='Helvetica-Bold', fontSize=32, leading=38,
            textColor=HEADING_RED, spaceAfter=2*mm, letterSpacing=0.5),

        # 14pt – ALL CAPS applied manually
        'subtitle': ParagraphStyle('psubtitle',
            fontName='Helvetica', fontSize=14, leading=18,
            textColor=MID_GRAY, spaceAfter=2*mm),

        # 14pt – Orange
        'quote': ParagraphStyle('pquote',
            fontName='Helvetica-Oblique', fontSize=14, leading=18,
            textColor=ORANGE, spaceAfter=5*mm, spaceBefore=2*mm, leftIndent=4),

        # 13pt – #8B0000 dark red (reduced for better layout)
        'h': ParagraphStyle('ph',
            fontName='Helvetica-Bold', fontSize=13, leading=16,
            textColor=HEADING_RED, spaceBefore=4*mm, spaceAfter=1.5*mm),

        # 11pt body
        'body': ParagraphStyle('pbody',
            fontName='Helvetica', fontSize=11, leading=15,
            textColor=DARK_GRAY, spaceAfter=2*mm, alignment=TA_JUSTIFY),

        # 11pt bullet
        'bul': ParagraphStyle('pbul',
            fontName='Helvetica', fontSize=11, leading=15,
            textColor=DARK_GRAY,
            leftIndent=12, firstLineIndent=-6,
            spaceAfter=1.5*mm),

        # 9.5pt company (orange bold)
        'co': ParagraphStyle('pco',
            fontName='Helvetica-Bold', fontSize=11, leading=14,
            textColor=ORANGE, spaceBefore=4*mm, spaceAfter=1*mm),

        # 11pt role/duration
        'role': ParagraphStyle('prole',
            fontName='Helvetica', fontSize=11, leading=14,
            textColor=DARK_GRAY, spaceAfter=0.5*mm),

        # 11pt label bold
        'lbl': ParagraphStyle('plbl',
            fontName='Helvetica-Bold', fontSize=11, leading=14,
            textColor=DARK_GRAY),

        # 11pt education
        'edu': ParagraphStyle('pedu',
            fontName='Helvetica', fontSize=11, leading=15,
            textColor=DARK_GRAY,
            leftIndent=12, firstLineIndent=-6,
            spaceAfter=2*mm),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────
def _ob(text: str, style) -> Paragraph:
    """Orange bullet (•) + body text."""
    return Paragraph(
        f'<font color="#E8501A">&#8226;</font>  {_esc(text)}',
        style
    )


def _hr():
    return HRFlowable(width='100%', thickness=0.5,
                      color=HexColor('#DDDDDD'), spaceAfter=2*mm, spaceBefore=1*mm)


def _two_col(left, right, lf=0.60):
    usable = PAGE_W - ML - MR
    t = Table([[left, right]], colWidths=[usable * lf, usable * (1 - lf)])
    t.setStyle(TableStyle([
        ('VALIGN',        (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING',   (0, 0), (-1, -1), 0),
        ('RIGHTPADDING',  (0, 0), (0, -1), 10),   # 10pt gap right of About
        ('LEFTPADDING',   (1, 0), (1, -1), 10),   # 10pt gap left of Languages
        ('RIGHTPADDING',  (1, 0), (1, -1), 0),
        ('TOPPADDING',    (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    return t


def _avaloq(mod_str, s):
    if not (mod_str or '').strip():
        return []
    usable = PAGE_W - ML - MR
    t = Table([[
        Paragraph('<b>Avaloq Modules</b>', s['lbl']),
        Paragraph(_esc(mod_str), s['body'])
    ]], colWidths=[usable * 0.26, usable * 0.74])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1, -1), HexColor('#F0F0F0')),
        ('LINEABOVE',     (0, 0), (-1, -1), 0.5, HexColor('#D8D8D8')),
        ('LINEBELOW',     (0, 0), (-1, -1), 0.5, HexColor('#D8D8D8')),
        ('LEFTPADDING',   (0, 0), (-1, -1), 7),
        ('RIGHTPADDING',  (0, 0), (-1, -1), 7),
        ('TOPPADDING',    (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return [Spacer(1, 3*mm), t]


# ── Story builder ─────────────────────────────────────────────────────────────
def _build_story(data: dict, s: dict, quote: str) -> list:
    story = []
    name      = _esc(data.get('name', '') or '')
    interests = _resolve_interests(data.get('interests'))
    languages = _resolve_languages(data.get('languages'))

    # ── Name (32pt, First Name only, dark red) ──────────────────────────────
    first_name = name.split()[0].title() if name.split() else name.title()
    story += [
        Spacer(1, 2*mm),
        Paragraph(first_name, s['name']),
        # Job title 14pt ALL CAPS
        Paragraph(_esc(data.get('title', '') or '').upper(), s['subtitle']),
        # Quote 14pt Orange
        Paragraph(f'"{ _esc(quote)}"', s['quote']),
        _hr(),
    ]

    # ── About (left) | Languages + Interests (right) ─────────────────────────
    person_name_upper = (data.get('name') or '').upper()
    about_left = [
        Paragraph(f'About ({_esc(person_name_upper)})', s['h']),
        Paragraph(_esc(data.get('about') or 'No summary provided.'), s['body']),
    ]

    # Right column: Languages then Interests
    right_col = [Paragraph('Languages', s['h'])]
    for lang in languages:
        right_col.append(_ob(lang, s['bul']))

    right_col.append(Spacer(1, 3*mm))
    right_col.append(Paragraph('Interests', s['h']))
    for interest in interests:
        right_col.append(_ob(interest, s['bul']))

    story.append(_two_col(about_left, right_col, lf=0.60))
    story.append(Spacer(1, 4*mm))

    # ── Expertise ─────────────────────────────────────────────────────────────
    story.append(Paragraph('Expertise', s['h']))
    for skill in (data.get('expertise') or []):
        story.append(_ob(skill, s['bul']))

    # ── Avaloq Modules ────────────────────────────────────────────────────────
    story += _avaloq(data.get('avaloq_modules') or '', s)
    story += [Spacer(1, 5*mm), _hr()]

    # ── Project Experience ────────────────────────────────────────────────────
    story.append(Paragraph('Project experience', s['h']))
    for proj in (data.get('projects') or []):
        block = []
        co  = _esc(proj.get('company', ''))
        loc = _esc(proj.get('location', ''))
        block.append(Paragraph(f'{co} - {loc}' if loc else co, s['co']))
        if proj.get('role'):
            block.append(Paragraph(f'<b>Role :</b> {_esc(proj["role"])}', s['role']))
        if proj.get('duration'):
            block.append(Paragraph(f'<b>Duration:</b> {_esc(proj["duration"])}', s['role']))
        block.append(Spacer(1, 1.5*mm))
        for resp in (proj.get('responsibilities') or []):
            block.append(_ob(resp, s['bul']))
        story.append(KeepTogether(block))
        story.append(Spacer(1, 2*mm))

    # ── Education ─────────────────────────────────────────────────────────────
    edu_list = data.get('education') or []
    if edu_list:
        story += [_hr(), Paragraph('Education', s['h'])]
        for edu in edu_list:
            parts = [edu.get('degree', '')]
            if edu.get('institution'):
                parts.append(edu['institution'])
            det  = ', '.join(x for x in [edu.get('duration',''), edu.get('grade','')] if x)
            line = ' | '.join(parts) + (f' ({det})' if det else '')
            story.append(_ob(line, s['edu']))

    return story


# ── Public API ────────────────────────────────────────────────────────────────
def generate_synpulse_pdf(data: dict, output_path: str) -> str:
    """Generate a Synpulse-branded PDF resume. Single-pass, fast."""
    quote = random.choice(_QUOTES)
    s     = _make_styles()
    story = _build_story(data, s, quote)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=ML, rightMargin=MR,
        topMargin=MT, bottomMargin=MB + 5*mm,
    )
    doc.build(story,
              onFirstPage=_draw_header_footer,
              onLaterPages=_draw_header_footer)
    return output_path
