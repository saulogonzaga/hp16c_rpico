"""Desenho cotado em milímetros para conferência em papel A4."""
from pathlib import Path
from base64 import b64encode
from xml.sax.saxutils import escape
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'firmware'))
from calc import KEYS, GOLD, BLUE

art = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
       'width="210mm" height="297mm" viewBox="0 0 210 297" font-family="DejaVu Sans">']
ink, gray, teal, orange = '#132b35', '#46616b', '#006b61', '#aa4b08'


def rect(x, y, w, h, fill, r=0, stroke='none'):
    art.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".25"/>')


def line(x1, y1, x2, y2, color=gray, width=.24):
    art.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>')


def label(x, y, t, size=3, color=ink, weight=400, anchor='start'):
    art.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(t)}</text>')


def center(x, y, t, *args):
    label(x, y, t, *args, anchor='middle')


rect(0, 0, 210, 297, 'white')
label(18, 15, '16C   /   Raspberry Pi Pico', 6.3, ink, 700)
label(192, 14.6, 'NV3007    •    2,79″    /    SPI0', 3.4, teal, 700, 'end')
label(18, 22, 'Estudo do painel frontal     /     Dimensões em mm     /     A4 a 100%     /     Escala 1:1', 3.05, gray)
line(18, 30, 192, 30)
for x in (18, 192):
    line(x, 28, x, 33)
rect(95, 27.5, 20, 5, 'white')
center(105, 31.1, '174', 3.1, gray, 700)
line(13, 35, 13, 141)
for y in (35, 141):
    line(11, y, 16, y)
rect(7, 85, 10, 6, 'white')
center(12, 89, '106', 3.1, gray, 700)
rect(18, 35, 174, 106, '#232a30', 4)
rect(20.5, 37.5, 169, 31, '#dce3e0', 2)
rect(66, 40.05, 78, 25.9, '#25383f', 1.2)
rect(72, 41.5, 66, 23, '#050d10', 1)
img = b64encode((ROOT / 'visor-nv3007.png').read_bytes()).decode()
art.append(f'<image x="72.93" y="42.36" width="64.14" height="21.28" preserveAspectRatio="none" xlink:href="data:image/png;base64,{img}"/>')
center(43, 54.1, '16C', 9.5, ink, 700)
center(43, 60.4, 'R P N', 3.3, teal, 700)
center(166.5, 50.1, 'RP2040', 4.1, ink, 700)
center(166.5, 56.1, '428 × 142', 3.25, teal, 700)
center(166.5, 61.1, 'TFT    /    SPI', 2.6, gray)
alias = dict(RDN='R↓', RUP='R↑', SWAP='x⇄y', XRI='x⇄(i)', I='x⇄I', IND='(i)', INDEX='I',
             CLPRG='CLR PRG', CLREG='CLR REG', PRGM='P/R', LEFT='◂', RIGHT='▸', LASTX='LST x',
             SQRT='√x', INV='1/x', UNS='UNSGN', DBLR='DBLR', RLn='RLn')
alias.update({'/':'÷', '*':'×', '-':'−', 'DBL*':'DBL×', 'DBL/':'DBL÷', '1C':'1’S', '2C':'2’S'})


def keyname(k):
    if k.startswith("SHOW"):
        return 'SHOW'
    return alias.get(k, k).replace("!=","≠").replace("<=","≤").replace('X=', 'x=')


for i, key in enumerate(KEYS):
    if key == '_':
        continue
    x, y = 31.2 + i % 10 * 16.4, 75.3 + i // 10 * 16.6
    height = 28.1 if key == 'ENTER' else 11.5
    color = {'f':'#ffb651','g':'#62bee9'}.get(key, '#3b454f')
    rect(x-6.6, y, 13.2, height, color, 1, '#10191f')
    if key not in ('ON', 'f', 'g'):
        center(x, y-1.15, keyname(GOLD[i]), 2.05, '#ffc262', 700)
        center(x, y+height-1.1, keyname(BLUE[i]), 2.05, '#8bd8fc', 700)
    if key == 'ENTER':
        for j, ch in enumerate(key):
            center(x, y+4.7+j*4.7, ch, 3.3, 'white', 700)
    else:
        center(x, y+(7.3 if key in ('ON','f','g') else 5.9), keyname(key),
               3 if len(key) > 2 else 3.9, ink if key in ('f','g') else 'white', 700)

label(18, 149, 'Módulo de 78 × 25,9 × 6 mm', 3.35, teal, 700)
label(192, 149, 'Área ativa de 64,14 × 21,28 mm', 3.35, teal, 700, 'end')
label(18, 155, 'Teclas de 13,2 × 11,5 mm, com passo de 16,4 × 16,6 mm. ENTER usa um único contato.', 3.02, gray)
label(18, 160, 'O centro da tela é estimado. Confira a abertura, o conector e os furos na peça antes de cortar.', 3.02, gray)
label(18, 173, 'Conector do TFT', 4.7, ink, 700)
label(192, 173, 'Siga a serigrafia da placa', 3.05, teal, 700, 'end')
table = [
    ('TFT', 'Sinal', 'Pico', 'Pino físico', 'Função'),
    ('1', 'GND', 'GND', '23', 'Terra comum'),
    ('2', 'VDD', '3V3 OUT', '36', 'Alimentação de 3,3 V'),
    ('3', 'SCL', 'GP18', '24', 'SPI0 SCK   /   relógio'),
    ('4', 'SDA', 'GP19', '25', 'SPI0 MOSI   /   dados'),
    ('5', 'RES', 'GP21', '27', 'Reset ativo em nível baixo'),
    ('6', 'DC', 'GP20', '26', 'Seleção de comando ou dados'),
    ('7', 'CS', 'GP17', '22', 'Seleção do TFT em nível baixo'),
    ('8', 'BL', 'GP22*', '29*', 'Controle opcional da luz de fundo'),
]
for i, row in enumerate(table):
    top = 178 + i * 8
    rect(18, top, 174, 8, (ink if i == 0 else '#eaf1f0' if i%2 else '#f7f9f9'))
    for j, (x, t) in enumerate(zip([21, 39, 62, 90, 118], row)):
        label(x, top+5.23, t, 3, 'white' if not i else ink if i < 8 else orange, 700 if not i or j in (1,2) else 400)
label(18, 257, '* BL depende do circuito do módulo', 3.25, orange, 700)
label(18, 262.6, 'Só ligue GP22 via 1 kΩ se BL for uma entrada lógica ativa em 3,3 V. Para LED direto, use um', 3, gray)
label(18, 267.2, 'driver com limitação de corrente. A corrente da iluminação não deve passar pelo GPIO.', 3, gray)
line(18, 279, 68, 279, ink, .5)
for x in range(18, 69, 10):
    line(x, 277.4, x, 280.6, ink)
label(18, 286, 'Verificação de escala    /    50 mm', 2.7, gray)
label(192, 285.8, '16C     /     ESTUDO DE MONTAGEM     •     01', 2.78, teal, 700, 'end')
art.append('</svg>')
(ROOT / 'painel.svg').write_text('\n'.join(art))
