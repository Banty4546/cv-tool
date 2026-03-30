"""
docx_generator.py  –  Synpulse branded resume Word document

Font sizes:
  - Name         : 32pt, Title Case  #8B0000 (dark red) just first name
  - Job title    : 14pt, ALL CAPS
  - Quote        : 14pt, Orange colour
  - Headings     : 18pt, #8B0000 (dark red)
  - Body text    : 11pt Tahoma

Layout:
  - Right column: Languages + Interests (min 3, defaults: Reading/Music/Travelling)
  - About heading: "About (PERSON_NAME)"

No TTF file loading — python-docx embeds font names as strings.
"""

import os
import random

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── Brand colours ─────────────────────────────────────────────────────────────
ORANGE       = RGBColor(0xE8, 0x50, 0x1A)
HEADING_RED  = RGBColor(0x8B, 0x00, 0x00)
DARK_GRAY    = RGBColor(0x3D, 0x3D, 0x3D)
MID_GRAY     = RGBColor(0x6B, 0x6B, 0x6B)

LOGO_PATH        = os.path.join(os.path.dirname(__file__), 'static', 'Synpulse-logo.jpg')
DEFAULT_INTERESTS = ['Reading', 'Music', 'Travelling']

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


# ── Low-level helpers ─────────────────────────────────────────────────────────
def _font(run, name: str, size_pt: float, bold=False, italic=False, color=None):
    run.font.name   = name
    run.font.size   = Pt(size_pt)
    run.font.bold   = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = color
    rPr    = run._r.get_or_add_rPr()
    rFonts = OxmlElement('w:rFonts')
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rFonts.set(qn(attr), name)
    rPr.insert(0, rFonts)


def _sp(para, before=0, after=4):
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after  = Pt(after)


def _hr(doc: Document, color='DDDDDD'):
    p   = doc.add_paragraph()
    _sp(p, before=2, after=2)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bot  = OxmlElement('w:bottom')
    bot.set(qn('w:val'),   'single')
    bot.set(qn('w:sz'),    '4')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), color)
    pBdr.append(bot)
    pPr.append(pBdr)


def _heading(doc: Document, text: str):
    """13pt heading in #8B0000 (reduced for clean layout)."""
    p = doc.add_paragraph()
    _sp(p, before=8, after=3)
    _font(p.add_run(text), 'Tahoma', 13, bold=True, color=HEADING_RED)


def _bullet(doc: Document, text: str):
    """Orange bullet (•) + 11pt Tahoma body text."""
    p = doc.add_paragraph()
    _sp(p, before=1, after=2)
    p.paragraph_format.left_indent = Cm(0.5)
    _font(p.add_run('•  '),          'Tahoma', 11, color=ORANGE)
    _font(p.add_run(str(text or '')), 'Tahoma', 11, color=DARK_GRAY)


def _body(doc: Document, text: str):
    p = doc.add_paragraph()
    _sp(p, before=0, after=3)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _font(p.add_run(str(text or '')), 'Tahoma', 11, color=DARK_GRAY)


def _set_margins(doc: Document):
    for sec in doc.sections:
        sec.top_margin    = Cm(2.0)
        sec.bottom_margin = Cm(1.5)
        sec.left_margin   = Cm(2.0)
        sec.right_margin  = Cm(2.0)


def _shading(para, fill_hex='F0F0F0'):
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  fill_hex)
    pPr.append(shd)


# ── Public API ────────────────────────────────────────────────────────────────
def generate_synpulse_docx(data: dict, output_path: str) -> str:
    doc = Document()
    _set_margins(doc)

    name      = data.get('name', '') or ''
    interests = _resolve_interests(data.get('interests'))
    languages = _resolve_languages(data.get('languages'))

    # ── Logo ──────────────────────────────────────────────────────────────────
    if os.path.exists(LOGO_PATH):
        try:
            lp = doc.add_paragraph()
            _sp(lp, before=0, after=10)  # extra space below logo
            lp.add_run().add_picture(LOGO_PATH, width=Cm(6.5))  # bigger logo
        except Exception:
            pass
    _hr(doc, 'EEEEEE')
    # Extra breathing room after the separator
    gap = doc.add_paragraph()
    _sp(gap, before=0, after=4)

    # ── Name (32pt, First Name only, dark red #8B0000) ──────────────────────
    first_name = name.split()[0].title() if name.split() else name.title()
    np = doc.add_paragraph()
    _sp(np, before=6, after=2)
    _font(np.add_run(first_name), 'Tahoma', 32, bold=True, color=HEADING_RED)

    # ── Job Title (14pt ALL CAPS) ─────────────────────────────────────────────
    tp = doc.add_paragraph()
    _sp(tp, before=0, after=3)
    _font(tp.add_run((data.get('title', '') or '').upper()), 'Tahoma', 14, color=MID_GRAY)

    # ── Motivational Quote (14pt Orange, Verdana italic) ──────────────────────
    qp = doc.add_paragraph()
    _sp(qp, before=2, after=6)
    _font(qp.add_run(f'"{random.choice(_QUOTES)}"'),
          'Verdana', 14, italic=True, color=ORANGE)

    _hr(doc)

    # ── About (PERSON_NAME) – left section ───────────────────────────────────
    _heading(doc, f'About ({name.upper()})')
    _body(doc, data.get('about') or 'No summary provided.')

    # ── Languages ─────────────────────────────────────────────────────────────
    _heading(doc, 'Languages')
    for lang in languages:
        _bullet(doc, lang)

    # ── Interests (min 3) ─────────────────────────────────────────────────────
    _heading(doc, 'Interests')
    for interest in interests:
        _bullet(doc, interest)

    # ── Expertise ─────────────────────────────────────────────────────────────
    _heading(doc, 'Expertise')
    for skill in (data.get('expertise') or []):
        _bullet(doc, skill)

    # ── Avaloq Modules ────────────────────────────────────────────────────────
    mods = (data.get('avaloq_modules') or '').strip()
    if mods:
        mp = doc.add_paragraph()
        _sp(mp, before=6, after=6)
        _font(mp.add_run('Avaloq Modules:  '), 'Tahoma', 11, bold=True, color=DARK_GRAY)
        _font(mp.add_run(mods), 'Tahoma', 11, color=DARK_GRAY)
        _shading(mp)

    _hr(doc)

    # ── Project Experience ────────────────────────────────────────────────────
    _heading(doc, 'Project experience')
    for proj in (data.get('projects') or []):
        co  = proj.get('company', '')
        loc = proj.get('location', '')
        cp  = doc.add_paragraph()
        _sp(cp, before=6, after=2)
        _font(cp.add_run(f'{co} - {loc}' if loc else co),
              'Tahoma', 11, bold=True, color=ORANGE)

        if proj.get('role'):
            rp = doc.add_paragraph()
            _sp(rp, before=0, after=1)
            _font(rp.add_run('Role :  '),    'Tahoma', 11, bold=True, color=DARK_GRAY)
            _font(rp.add_run(proj['role']),   'Tahoma', 11, color=DARK_GRAY)

        if proj.get('duration'):
            dp = doc.add_paragraph()
            _sp(dp, before=0, after=2)
            _font(dp.add_run('Duration:  '),    'Tahoma', 11, bold=True, color=DARK_GRAY)
            _font(dp.add_run(proj['duration']), 'Tahoma', 11, color=DARK_GRAY)

        for resp in (proj.get('responsibilities') or []):
            _bullet(doc, resp)

    # ── Education ─────────────────────────────────────────────────────────────
    edu_list = data.get('education') or []
    if edu_list:
        _hr(doc)
        _heading(doc, 'Education')
        for edu in edu_list:
            parts = [edu.get('degree', '')]
            if edu.get('institution'):
                parts.append(edu['institution'])
            det  = ', '.join(x for x in [edu.get('duration',''), edu.get('grade','')] if x)
            line = ' | '.join(parts) + (f' ({det})' if det else '')
            _bullet(doc, line)

    # ── Page-number footer ────────────────────────────────────────────────────
    for section in doc.sections:
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr = fp.add_run()
        _font(fr, 'Tahoma', 7, color=MID_GRAY)
        for tag, txt in [('begin', None), (None, 'PAGE'), ('end', None)]:
            if tag:
                fld = OxmlElement('w:fldChar')
                fld.set(qn('w:fldCharType'), tag)
                fr._r.append(fld)
            else:
                it = OxmlElement('w:instrText')
                it.text = txt
                fr._r.append(it)

    doc.save(output_path)
    return output_path
