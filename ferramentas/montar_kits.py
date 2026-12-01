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
from montar_icones import encaixar
from montar_itens import celulas
from pixelizar import gravar_tira

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "nova_arte" / "_bruto"
PREPARACAO = RAIZ / "nova_arte" / "sprites"

# classe: (folha, células usadas, pasta, animação, altura em pixels de tela[, alinhamento])
# alinhamento "base": cada quadro é centrado na horizontal e apoiado na base do próprio desenho antes do recorte
# comum (anéis no chão, que o modelo nem sempre desenha no mesmo ponto de cada célula); "centro": centrado nos dois
# sentidos (anéis que se abrem em volta do aluno).
KITS = {
    "otaku": (
        ("stand_socos_6q.png", range(6), "stand_otaku", "socar", 190),
        ("lightstick_e_faisca_6q.png", (0, 1), "lightstick", "girar", 46),
        ("lightstick_e_faisca_6q.png", (2,), "lightstick_encore", "girar", 52),
        ("lightstick_e_faisca_6q.png", (3, 4, 5), "faisca_otaku", "explodir", 64),
        ("spoiler_6q.png", range(6), "spoiler", "explodir", 84),
        ("pulso_e_mira_6q.png", (0, 1, 2, 3), "pulso_otaku", "explodir", 120, "base"),
        ("pulso_e_mira_6q.png", (4, 5), "mira_otaku", "explodir", 64),
    ),
    "programador": (
        ("teclas_e_faisca_6q.png", (0,), "tecla_programador", "voar", 24),
        ("teclas_e_faisca_6q.png", (2,), "tecla_dourada", "voar", 30),
        ("teclas_e_faisca_6q.png", (3, 4, 5), "faisca_programador", "explodir", 56),
        ("pato_e_bolha_6q.png", (0, 1, 2), "pato_de_borracha", "voar", 46, "base"),
        ("pato_e_bolha_6q.png", (3,), "bolha_do_pato", "voar", 34),
        ("codigo_e_prazo_6q.png", (0,), "codigo_virada", "setas", 26),
        ("codigo_e_prazo_6q.png", (1,), "codigo_virada", "chaves", 26),
        ("codigo_e_prazo_6q.png", (2,), "clarao_virada", "explodir", 48),
        ("codigo_e_prazo_6q.png", (3, 4, 5), "estouro_do_prazo", "explodir", 200, "centro"),
    ),
    "mestre_de_rpg": (
        ("dado_e_faisca_6q.png", (0, 1, 2), "dado_mestre", "girar", 30, "centro"),
        ("dado_e_faisca_6q.png", (3, 4, 5), "faisca_mestre", "explodir", 56),
        ("selo_e_aura_6q.png", (0, 1, 2), "selo_imobilizar", "girar", 80, "base"),
        ("selo_e_aura_6q.png", (3, 4, 5), "aura_rodada_extra", "girar", 150, "centro"),
    ),
    "monitor": (
        ("visto_e_faisca_6q.png", (0,), "visto_monitor", "girar", 48),
        ("visto_e_faisca_6q.png", (1, 2), "estouro_do_visto", "explodir", 120, "centro"),
        ("visto_e_faisca_6q.png", (3, 4, 5), "faisca_monitor", "explodir", 56),
        ("ouvinte_e_onda_6q.png", (0, 1, 2), "aluno_ouvinte", "correr", 46, "base"),
        ("ouvinte_e_onda_6q.png", (3, 4, 5), "onda_do_plantao", "explodir", 120, "centro"),
    ),
    "gamer": (
        ("botoes_e_disparo_6q.png", (0,), "botoes_gamer", "triangulo", 26),
        ("botoes_e_disparo_6q.png", (1,), "botoes_gamer", "circulo", 26),
        ("botoes_e_disparo_6q.png", (2,), "botoes_gamer", "xis", 26),
        ("botoes_e_disparo_6q.png", (3,), "botoes_gamer", "quadrado", 26),
        ("botoes_e_disparo_6q.png", (4, 5), "disparo_hi_spec", "voar", 56, "centro"),
        ("faisca_e_anel_6q.png", (0, 1, 2), "faisca_gamer", "explodir", 56),
        ("faisca_e_anel_6q.png", (3, 4, 5), "anel_level_up", "girar", 120, "centro"),
        ("pilha_e_descarga_6q.png", (0,), "pilha_carregada", "parado", 30),
        ("pilha_e_descarga_6q.png", (1, 2), "choque_da_pilha", "explodir", 120, "centro"),
        ("pilha_e_descarga_6q.png", (3, 4, 5), "descarga_turbo", "explodir", 200, "centro"),
    ),
    "calouro": (
        ("alfinete_e_faisca_6q.png", (0,), "alfinete_mapa", "voar", 20),
        ("alfinete_e_faisca_6q.png", (1,), "alfinete_gps", "voar", 34),
        ("alfinete_e_faisca_6q.png", (3, 4, 5), "faisca_calouro", "explodir", 56),
    ),
    "geral": (                                  # o que não é de uma classe só
        ("orbe_xp_6q.png", range(6), "nota", "mover", 22),   # a experiência: orbe azul, não moeda
    ),
    "cara_da_carona": (
        ("fusca_e_faisca_6q.png", (0, 1, 2), "fusca_arrancando", "correr", 34, "base"),
        ("fusca_e_faisca_6q.png", (3, 4, 5), "faisca_carona", "explodir", 56),
        ("turbo_e_buzina_6q.png", (0, 1, 2), "fusca_turbo", "correr", 40, "base"),
        ("turbo_e_buzina_6q.png", (3, 4, 5), "onda_da_buzina", "explodir", 200, "centro"),
        ("buzinaco_e_lotacao_6q.png", (0, 1, 2), "onda_buzinaco", "voar", 140, "centro"),
        ("buzinaco_e_lotacao_6q.png", (3, 4, 5), "abordagem_lotacao", "explodir", 120, "centro"),
    ),
}

# Folhas em faixa (uma linha só), cortadas nas colunas dadas em pixels da folha: (classe, folha, cortes, pasta,
# animação, altura). As asas da Revisão vieram em três pares lado a lado, sem a grade de 3 x 2.
FAIXAS = (
    ("monitor", "asas_3q.png", (610, 1276), "asas_da_revisao", "bater", 260),
    ("gamer", "aura_turbo_3q.png", (630, 1270), "aura_turbo", "girar", 110),
    ("calouro", "festa_calourada.png", (), "festa_calourada", "explodir", 360),
)

# classe: (arte do pop-up do especial, altura em pixels de tela). Vai para assets/especiais/<classe>.png.
POPUPS = {
    "otaku": ("especial_popup_chuuni.png", 230),
    "programador": ("especial_popup_chuuni.png", 230),
    "mestre_de_rpg": ("especial_popup_chuuni.png", 230),
    "monitor": ("especial_popup_chuuni.png", 230),
    "gamer": ("especial_popup_chuuni.png", 230),
    "calouro": ("especial_popup_chuuni.png", 230),
    "cara_da_carona": ("especial_popup_chuuni.png", 230),
}

# classe: {ícone: folha}. Vai para assets/icones/<ícone>.png (64 x 64, como os outros).
ICONES = {
    "otaku": {"stand": "icone_stand.png"},
}
DESTINO_DOS_ICONES = RAIZ / "assets" / "icones"
DESTINO_DOS_POPUPS = RAIZ / "assets" / "especiais"


def alinhar(quadros, modo):
    """Põe todos os quadros numa tela do mesmo tamanho, cada desenho centrado na horizontal e, na vertical, apoiado
    na base ("base") ou centrado ("centro"). (As células da folha saem com tamanhos diferentes.)"""
    desenhos = [q.crop(q.getbbox()) for q in quadros if q.getbbox()]
    largura, altura = max(d.width for d in desenhos), max(d.height for d in desenhos)
    saida = []
    for d in desenhos:
        tela = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
        y = altura - d.height if modo == "base" else (altura - d.height) // 2
        tela.paste(d, ((largura - d.width) // 2, y))
        saida.append(tela)
    return saida


def montar(classe):
    for folha, usados, pasta, animacao, altura, *modo in KITS[classe]:
        partes = celulas(Image.open(BRUTO / classe / folha).convert("RGBA"), 2, 3, borda=0.01)
        quadros = [partes[i] for i in usados]
        if modo:
            quadros = alinhar(quadros, modo[0])
        quadros = mesma_caixa(quadros, altura)
        publicar(pasta, animacao, gravar_tira(quadros, PREPARACAO / pasta, animacao))
    for dono, folha, cortes, pasta, animacao, altura in FAIXAS:
        if dono != classe:
            continue
        imagem = Image.open(BRUTO / classe / folha).convert("RGBA")
        bordas = (0, *cortes, imagem.width)
        quadros = alinhar([imagem.crop((bordas[i], 0, bordas[i + 1], imagem.height)) for i in range(len(bordas) - 1)],
                          "centro")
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
    for nome, folha in ICONES.get(classe, {}).items():
        encaixar(Image.open(BRUTO / classe / folha).convert("RGBA")).save(DESTINO_DOS_ICONES / f"{nome}.png")
        print(DESTINO_DOS_ICONES / f"{nome}.png")


def main():
    for classe in sys.argv[1:] or KITS:
        montar(classe)


if __name__ == "__main__":
    main()
