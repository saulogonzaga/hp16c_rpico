"""Gera a folha de montagem elétrica em A4. Requer ReportLab e DejaVu Sans."""
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
for font in ('DejaVuSans', 'DejaVuSans-Bold'):
    pdfmetrics.registerFont(TTFont(font, '/usr/share/fonts/truetype/dejavu/' + font + '.ttf'))
c = Canvas(str(ROOT / 'Alimentacao-16C.pdf'), pagesize=A4)
c.setTitle('16C | Alimentação portátil do Pico')
c.setAuthor('Projeto 16C')
c.scale(mm, mm)
ink, gray, teal, orange = '#142d37', '#435d67', '#006b61', '#ab4509'
tint, warm, white = '#e6f4ef', '#fff1df', '#ffffff'
red, blue = '#b3392f', '#21538c'


def box(x, y, w, h, col, radius=2):
    c.setFillColor(HexColor(col))
    c.roundRect(x, 297 - y - h, w, h, radius, stroke=0, fill=1)


def label(x, y, s, size=3.2, color=ink, bold=False, center=False):
    c.setFont('DejaVuSans-Bold' if bold else 'DejaVuSans', size)
    c.setFillColor(HexColor(color))
    (c.drawCentredString if center else c.drawString)(x, 297-y, s)


def wire(x, y, x1, y1, col=teal, width=.6):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(col))
    c.line(x, 297-y, x1, 297-y1)


def dot(x, y, col):
    c.setFillColor(HexColor(col))
    c.circle(x, 297-y, 1, fill=1, stroke=0)


label(14, 15, '16C   /   Alimentação portátil', 6.7, ink, True)
label(14, 23, 'Raspberry Pi Pico RP2040    •    TFT NV3007    •    LiPo 1S    •    USB-C', 3.55, teal, True)
wire(14, 29, 196, 29, gray, .25)
label(14, 39, '01    Ligações de alimentação', 4.6, ink, True)
label(14, 45, 'Os números no Pico indicam os pinos físicos. Faça as conexões com todas as fontes desligadas.', 3, gray)

box(14, 53, 43, 18, tint)
label(35.5, 60, 'USB-C', 3.6, teal, True, True)
label(35.5, 66, '5 V  /  2 A', 3.15, ink, False, True)
wire(57, 62, 72, 62)
box(14, 78, 43, 28, warm)
label(35.5, 85, 'LiPo protegida', 3.35, orange, True, True)
label(35.5, 92, '3,7 V  /  2.000 mAh', 3.2, ink, False, True)
label(35.5, 99, 'JST-PH de 2 vias', 2.95, ink, False, True)
for y, mark, col in ((88, '+', red), (96, '−', blue)):
    wire(57, y, 72, y, col)
    label(64.5, y-1.4, mark, 3.5, col, True, True)

box(72, 53, 55, 53, ink)
label(76, 63, 'USB-C', 3.2, white, True)
label(99.5, 74, 'BQ24074', 4.6, white, True, True)
label(99.5, 80, 'Adafruit #4755', 3.1, '#a7dcd0', False, True)
label(76, 89, 'BAT +', 3, white, True)
label(76, 97, 'BAT −', 3, white, True)
label(104, 97, 'OUT +', 3, white, True)
label(104, 63, 'GND', 3, white, True)

box(146, 53, 50, 53, tint)
label(150, 63, 'GND  /  38', 3.1, teal, True)
label(171, 74, 'Pico', 4.6, ink, True, True)
label(171, 81, '3V3 OUT (36) → TFT', 3, teal, True, True)
label(150, 97, 'VSYS  /  39', 3.1, teal, True)
wire(127, 62, 146, 62, blue)
for x in (127, 146):
    dot(x, 62, blue)
wire(127, 96, 133, 96, red)
wire(133, 96, 133, 123, red)
wire(133, 123, 87, 123, red)
wire(87, 123, 87, 135, red)
wire(87, 135, 104, 135, red)
label(87, 120, 'Saída LOAD OUT', 3.25, red, True)
wire(104, 135, 116, 129, red)
dot(104, 135, red)
dot(118, 135, red)
wire(118, 135, 140, 135, red)
label(111, 143, 'S1   Liga / desliga', 3, ink, True, True)
# Símbolo do diodo, ânodo à esquerda e faixa do cátodo à direita.
path = c.beginPath()
path.moveTo(140, 297-131)
path.lineTo(140, 297-139)
path.lineTo(147, 297-135)
path.close()
c.setFillColor(HexColor(red))
c.drawPath(path, stroke=0, fill=1)
wire(147, 131, 147, 139, red, .85)
wire(147, 135, 175, 135, red)
wire(175, 135, 175, 113, red)
wire(140, 96, 146, 96, red)
wire(140, 96, 140, 113, red)
wire(140, 113, 175, 113, red)
dot(175, 113, red)
# Há um único condutor positivo que retorna a VSYS pelo lado direito.
label(144, 128, 'D1   1N5819', 3.15, ink, True, True)
label(157, 143, 'Faixa → VSYS', 3.1, red, True, True)
label(14, 118, 'Conectores JST do módulo', 3.45, ink, True)
label(14, 125, 'LiPo Batt recebe a bateria.', 3.2, gray)
label(14, 131, 'Load Out alimenta o Pico.', 3.2, gray)
label(14, 137, 'Confira a polaridade antes', 3.2, gray)
label(14, 143, 'de encaixar os conectores.', 3.2, gray)

box(14, 151, 182, 21, warm)
label(18, 159, 'Use VSYS (39) após a chave e o diodo.', 3.65, orange, True)
label(18, 166, 'Nunca ligue a bateria ou a saída do carregador a 3V3 OUT (36) ou a VBUS (40).', 3.2, ink)
label(14, 184, '02    Ajuste da corrente de carga', 4.6, ink, True)
for i, (rate, state, col, bg) in enumerate((('0,5 A', 'Fechar com solda', teal, tint),
                                          ('1,0 A', 'Cortar a ponte original', orange, warm),
                                          ('1,5 A', 'Manter aberto', gray, '#edf1f3'))):
    x = 14 + i * 62
    box(x, 190, 58, 19, bg)
    label(x+29, 197, rate, 3.9, col, True, True)
    label(x+29, 204, state, 3.05, ink, False, True)
label(14, 216, 'Desconecte a bateria e os dois cabos USB antes de alterar os jumpers. Ative apenas 0,5 A.', 3.15, gray)
label(14, 229, '03    Operação e segurança', 4.6, ink, True)
for i, (a, b) in enumerate((
        ('Recarga', 'Use o USB-C do módulo. A carga continua com S1 aberta.'),
        ('Programação', 'Use o micro-USB do Pico. Esse cabo alimenta o Pico mesmo com S1 aberta.'),
        ('Desligamento', 'Salve com ON, aguarde o visor apagar, abra S1 e retire o micro-USB.'),
        ('Montagem', 'Separe a célula do calor, de pontas de solda e de parafusos.'),
        ('Supervisão', 'Interrompa a carga se houver inchaço, odor ou aquecimento anormal.'))):
    y = 239 + i*7.2
    label(14, y, a, 3.1, teal, True)
    label(48, y, b, 3, ink)
wire(14, 276, 196, 276, gray, .25)
label(14, 283, 'Referências    /    Adafruit #2011 e #4755    •    Raspberry Pi Pico Datasheet, seção 4.5', 2.95, gray)
label(14, 289, 'Esquema de ligação para protótipo. A validação elétrica em bancada continua pendente.', 2.95, gray)
c.save()
