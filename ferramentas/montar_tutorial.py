"""Monta as imagens do TUTORIAL.md: as capturas do jogo com destaques e rótulos curtos, e a tela de controles.

Uso: .venv/bin/python ferramentas/montar_tutorial.py <pasta das capturas> docs/tutorial
(as capturas saem de ferramentas/capturar_tutorial.py)
"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFont

CAP = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
FONTE = "assets/fontes/pixelify-sans-ufj-700.ttf"
AMARELO, ESCURO, BRANCO = (255, 214, 64), (22, 20, 44), (255, 255, 255)

def fonte(t): return ImageFont.truetype(FONTE, t)

def rotulo(d, xy, texto, tam=30, ancora="la"):
    f = fonte(tam)
    x0, y0, x1, y1 = d.textbbox(xy, texto, font=f, anchor=ancora)
    d.rounded_rectangle((x0 - 14, y0 - 10, x1 + 14, y1 + 10), 12, fill=ESCURO, outline=AMARELO, width=4)
    d.text(xy, texto, font=f, fill=AMARELO, anchor=ancora)
    return (x0 - 14, y0 - 10, x1 + 14, y1 + 10)

def caixa(d, r, raio=10):
    d.rounded_rectangle(r, raio, outline=AMARELO, width=5)

def anel(d, c, raio):
    d.ellipse((c[0] - raio, c[1] - raio, c[0] + raio, c[1] + raio), outline=AMARELO, width=6)

def seta(d, de, para):
    import math
    d.line((de, para), fill=AMARELO, width=6)
    a = math.atan2(para[1] - de[1], para[0] - de[0])
    p1 = (para[0] - 22 * math.cos(a - 0.45), para[1] - 22 * math.sin(a - 0.45))
    p2 = (para[0] - 22 * math.cos(a + 0.45), para[1] - 22 * math.sin(a + 0.45))
    d.polygon((para, p1, p2), fill=AMARELO)

def salvar(im, nome):
    im.convert("RGB").save(OUT / f"{nome}.jpg", quality=86, optimize=True)
    print(nome, (OUT / f"{nome}.jpg").stat().st_size // 1024, "KB")

def abrir(nome):
    im = Image.open(CAP / f"{nome}.png").convert("RGBA")
    return im, ImageDraw.Draw(im)

# 1. Título
im, d = abrir("01_titulo")
caixa(d, (24, 236, 430, 300)); rotulo(d, (470, 252), "Clique em JOGAR")
salvar(im, "01_jogar")

# 2. Matrícula
im, d = abrir("02_matricula")
caixa(d, (52, 596, 1252, 652)); rotulo(d, (640, 566), "<  >  escolha o aluno", ancora="mm")
caixa(d, (376, 442, 904, 488)); rotulo(d, (640, 405), "Enter: começar", ancora="mm")
salvar(im, "02_aluno")

# 4. Partida com o HUD
im, d = abrir("03_partida")
caixa(d, (112, 42, 344, 68)); rotulo(d, (360, 46), "Vida")
caixa(d, (112, 70, 344, 86)); rotulo(d, (360, 92), "Especial (Espaço)")
caixa(d, (0, 0, 1280, 14), 4); rotulo(d, (880, 22), "Experiência")
caixa(d, (8, 138, 210, 236)); rotulo(d, (16, 250), "Armas e itens")
caixa(d, (564, 16, 716, 64)); rotulo(d, (730, 22), "Tempo")
salvar(im, "04_partida")

# 5. Cartas
im, d = abrir("04_nivel")
rotulo(d, (640, 104), "Escolha 1 carta (1, 2 ou 3)", 32, ancora="mm")
salvar(im, "05_cartas")

# 6. Círculo do mini-chefe
im, d = abrir("05a_circulo")
anel(d, (896, 104), 100); rotulo(d, (896, 250), "Entre no círculo", ancora="mt")
salvar(im, "06_circulo")

# 7. Luta com mini-chefe
im, d = abrir("05_mini_chefe")
rotulo(d, (640, 668), "Mini-chefe: vença e ganhe níveis", 32, ancora="mm")
salvar(im, "07_mini_chefe")

# 8. Professor chega
im, d = abrir("07_chefe_chega")
rotulo(d, (640, 668), "5:00   10:00   15:00", 34, ancora="mm")
salvar(im, "08_professor")

# 9. Luta com o professor
im, d = abrir("08_chefe")
caixa(d, (356, 118, 924, 144), 4); rotulo(d, (640, 176), "Vida do professor", ancora="mt")
salvar(im, "09_luta")

# 10. Mapa
im, d = abrir("06_minimapa")
rotulo(d, (1110, 300), "M", 60, ancora="mm"); rotulo(d, (1110, 380), "mapa", 32, ancora="mm")
salvar(im, "10_mapa")

# 11. Centro Acadêmico e loja
im, d = abrir("10_loja")
caixa(d, (1184, 6, 1276, 38), 6); rotulo(d, (1262, 60), "Moedas", ancora="rt")
rotulo(d, (640, 668), "Moedas compram melhorias", 32, ancora="mm")
salvar(im, "11_loja")

# 3. Controles (tela desenhada)
W, H = 1280, 720
im = Image.new("RGBA", (W, H), (34, 30, 64)); d = ImageDraw.Draw(im)
for y in range(H):
    t = y / H
    d.line((0, y, W, y), fill=(int(34 + 20 * t), int(30 + 10 * t), int(64 + 26 * t)))
def tecla(x, y, texto, w=86, h=86, tam=38):
    d.rounded_rectangle((x, y + 8, x + w, y + h + 8), 14, fill=(20, 16, 36))
    d.rounded_rectangle((x, y, x + w, y + h), 14, fill=(236, 230, 214), outline=(20, 16, 36), width=4)
    d.text((x + w / 2, y + h / 2 - 2), texto, font=fonte(tam), fill=(30, 26, 50), anchor="mm")
def legenda(x, y, texto, tam=36):
    d.text((x, y), texto, font=fonte(tam), fill=AMARELO, anchor="lm")
d.text((W / 2, 58), "CONTROLES", font=fonte(54), fill=BRANCO, anchor="mm")
# WASD
tecla(170, 120, "W"); tecla(74, 216, "A"); tecla(170, 216, "S"); tecla(266, 216, "D")
legenda(390, 216, "Andar")
d.text((390, 262), "armas atacam sozinhas", font=fonte(22), fill=(210, 205, 230), anchor="lm")
# mouse
d.rounded_rectangle((110, 352, 230, 512), 56, fill=(236, 230, 214), outline=(20, 16, 36), width=4)
d.line((170, 352, 170, 430), fill=(20, 16, 36), width=4); d.line((110, 430, 230, 430), fill=(20, 16, 36), width=4)
d.rounded_rectangle((112, 354, 168, 428), 30, fill=(255, 214, 64))
legenda(270, 400, "Mirar"); d.text((270, 446), "clique: mira automática", font=fonte(24), fill=(210, 205, 230), anchor="lm")
# Shift, Espaço, Esc, M
tecla(760, 120, "Shift", 170, 86, 34); legenda(960, 163, "Rolar")
tecla(760, 240, "Espaço", 260, 86, 34); legenda(1050, 283, "Especial")
tecla(760, 360, "M"); legenda(880, 403, "Mapa")
tecla(760, 480, "Esc", 120, 86, 34); legenda(910, 523, "Pausa")
tecla(110, 560, "1"); tecla(206, 560, "2"); tecla(302, 560, "3"); legenda(420, 603, "Escolher carta")
salvar(im, "03_controles")
