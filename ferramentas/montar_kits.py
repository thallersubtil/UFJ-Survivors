"""Monta as tiras dos golpes, habilidades e especiais dos kits das classes (M6).

Cada folha bruta fica em nova_arte/_bruto/<classe>/ (fora do git), numa grade de 3 colunas por 2 linhas com
fundo transparente, e foi gerada a partir da arte do próprio jogo (o retrato e os ícones da classe). Os quadros
de um mesmo efeito são recortados pela mesma caixa e reduzidos na mesma escala (montar_efeitos.mesma_caixa),
então o efeito não pula de um quadro para o outro.

Grava em nova_arte/sprites/<pasta>/<animacao>-<n>.png e copia para assets/sprites/.
Uso: .venv/bin/python ferramentas/montar_kits.py [classe ...]   (sem nomes, monta todas)
"""
import sys
from pathlib import Path

from PIL import Image

from montar_efeitos import mesma_caixa, publicar
from montar_itens import celulas
from pixelizar import gravar_tira

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "nova_arte" / "_bruto"
PREPARACAO = RAIZ / "nova_arte" / "sprites"

# classe: (folha, células usadas, pasta, animação, altura em pixels de tela[, alinhar pela base])
# "alinhar pela base": cada quadro é centrado na horizontal e apoiado na base do próprio desenho antes do recorte
# comum (anéis no chão, que o modelo nem sempre desenha no mesmo ponto de cada célula).
KITS = {
    "otaku": (
        ("stand_socos_6q.png", range(6), "stand_otaku", "socar", 190),
        ("lightstick_e_faisca_6q.png", (0, 1), "lightstick", "girar", 46),
        ("lightstick_e_faisca_6q.png", (2,), "lightstick_encore", "girar", 52),
        ("lightstick_e_faisca_6q.png", (3, 4, 5), "faisca_otaku", "explodir", 64),
        ("spoiler_6q.png", range(6), "spoiler", "explodir", 84),
        ("pulso_e_mira_6q.png", (0, 1, 2, 3), "pulso_otaku", "explodir", 120, True),
        ("pulso_e_mira_6q.png", (4, 5), "mira_otaku", "explodir", 64),
    ),
}

# classe: (arte do pop-up do especial, altura em pixels de tela). Vai para assets/especiais/<classe>.png.
POPUPS = {
    "otaku": ("especial_popup_chuuni.png", 230),
}
DESTINO_DOS_POPUPS = RAIZ / "assets" / "especiais"


def apoiar_na_base(quadros):
    """Põe todos os quadros numa tela do mesmo tamanho, cada desenho centrado na horizontal e apoiado na base.
    (As células da folha saem com tamanhos diferentes, então é preciso uma tela comum.)"""
    desenhos = [q.crop(q.getbbox()) for q in quadros if q.getbbox()]
    largura, altura = max(d.width for d in desenhos), max(d.height for d in desenhos)
    saida = []
    for d in desenhos:
        tela = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
        tela.paste(d, ((largura - d.width) // 2, altura - d.height))
        saida.append(tela)
    return saida


def montar(classe):
    for folha, usados, pasta, animacao, altura, *alinhar in KITS[classe]:
        partes = celulas(Image.open(BRUTO / classe / folha).convert("RGBA"), 2, 3, borda=0.01)
        quadros = [partes[i] for i in usados]
        if alinhar and alinhar[0]:
            quadros = apoiar_na_base(quadros)
        quadros = mesma_caixa(quadros, altura)
        publicar(pasta, animacao, gravar_tira(quadros, PREPARACAO / pasta, animacao))
    if classe in POPUPS:
        folha, altura = POPUPS[classe]
        arte = Image.open(BRUTO / classe / folha).convert("RGBA")
        arte = arte.crop(arte.getbbox())
        arte = arte.resize((round(arte.width * altura / arte.height), altura), Image.LANCZOS)
        DESTINO_DOS_POPUPS.mkdir(parents=True, exist_ok=True)
        arte.save(DESTINO_DOS_POPUPS / f"{classe}.png")
        print(DESTINO_DOS_POPUPS / f"{classe}.png")


def main():
    for classe in sys.argv[1:] or KITS:
        montar(classe)


if __name__ == "__main__":
    main()
