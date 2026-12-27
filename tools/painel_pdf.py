"""Exporta o subconjunto SVG de painel.py para PDF A4 vetorial."""
from pathlib import Path
from xml.etree.ElementTree import parse
import re
from reportlab.lib.colors import toColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

root = Path(__file__).resolve().parents[1]
for name in ('DejaVuSans', 'DejaVuSans-Bold'):
    pdfmetrics.registerFont(TTFont(name, '/usr/share/fonts/truetype/dejavu/' + name + '.ttf'))
c = Canvas(str(root / 'Painel-16C.pdf'), pagesize=A4)
c.setTitle('16C | Painel frontal e pinagem do TFT NV3007')
c.setAuthor('Projeto 16C')
c.scale(mm, mm)
for el in parse(root / 'painel.svg').getroot():
    tag = el.tag.split('}')[-1]
    a = el.attrib
    x, y = float(a.get('x', 0)), 297 - float(a.get('y', 0))
    if 'fill' in a:
        c.setFillColor(toColor(a['fill']))
    stroke = a.get('stroke', 'none') != 'none'
    if stroke:
        c.setLineWidth(float(a['stroke-width']))
        c.setStrokeColor(toColor(a['stroke']))
    if tag in ('image', 'rect'):
        w, h = float(a['width']), float(a['height'])
        if tag == 'rect':
            c.roundRect(x, y-h, w, h, float(a['rx']), stroke=int(stroke), fill=1)
        else:
            c.drawImage(str(root / 'visor-nv3007.png'), x, y-h, w, h)
    elif tag == 'text':
        c.setFont('DejaVuSans-Bold' if a['font-weight']=='700' else 'DejaVuSans', float(a['font-size']))
        {'start':c.drawString, 'end':c.drawRightString, 'middle':c.drawCentredString}[a['text-anchor']](x,y,el.text)
    elif tag == 'path':
        x1, y1, x2, y2 = map(float,re.split('L| ', a['d'][1:]))
        c.line(x1, 297-y1, x2, 297-y2)
    else:
        raise ValueError(tag)
c.save()
