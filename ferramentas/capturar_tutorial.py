"""Joga uma partida com o robô do simulador (Otaku, loja cheia, imortal) e fotografa as telas do tutorial.

Uso: .venv/bin/python ferramentas/capturar_tutorial.py <pasta das capturas>
Depois: .venv/bin/python ferramentas/montar_tutorial.py <pasta das capturas> docs/tutorial
"""
import os, sys, pathlib, tempfile
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0, "."); sys.path.insert(0, "ferramentas"); sys.path.insert(0, "testes")
import pygame
pygame.init(); pygame.display.set_mode((1280,720))
from test_interface_nova import _app
from jogo.cenas.titulo import CenaTitulo
from jogo.cenas.matricula import CenaMatricula
from jogo.cenas.partida import CenaPartida
from jogo.cenas.nivel import CenaNivel
from jogo.cenas.chefe import CenaChefe
from jogo.cenas.minimapa import CenaMiniMapa
from jogo.cenas.centro_academico import CenaCentroAcademico
from jogo.cenas.loja import CenaLoja
from jogo.opcoes import OpcoesDePartida
from jogo.jogador.classes import Otaku
from jogo.progressao import Progressao
import simular_partida as sp
from jogo.inimigos.mini_chefes import MiniChefe
from jogo.invocacao import LocalDeInvocacao

SAIDA = pathlib.Path(sys.argv[1])
app = _app(pathlib.Path(tempfile.mkdtemp()))
app.progresso.moedas = 1234 if hasattr(app.progresso, "moedas") else None
def foto(cena, nome, passos=60):
    app.trocar(cena)
    for _ in range(passos): cena.atualizar(1/60)
    tela = pygame.Surface((1280, 720)); cena.desenhar(tela)
    pygame.image.save(tela, str(SAIDA / f"{nome}.png")); print(nome)

foto(CenaTitulo(app), "01_titulo")
m = CenaMatricula(app); m.indice = 0
foto(m, "02_matricula", 90)

melhorias, desbloqueios = sp.montar_loja("cheia")
opcoes = OpcoesDePartida(melhorias=melhorias, desbloqueios=desbloqueios)
partida = CenaPartida(app, Otaku, opcoes)
app.trocar(partida)
jogo = partida.jogo
jogo.jogador.imortal = True
robo = sp.Robo(jogo, cacar=True)
tiradas = set()
def tirar(nome, cena=None):
    if nome in tiradas: return
    tiradas.add(nome)
    tela = pygame.Surface((1280, 720))
    partida.desenhar(tela)
    if cena is not None:
        cena.desenhar(tela)
    pygame.image.save(tela, str(SAIDA / f"{nome}.png")); print(nome, round(jogo.placar.tempo))
q = 0
while jogo.placar.tempo < 5 * 60 + 25 and not jogo.terminou:
    robo.agir(sp.DT)
    jogo.atualizar(sp.DT)
    partida.hud.atualizar(sp.DT, jogo)
    t = jogo.placar.tempo
    if jogo.niveis_pendentes > 0:
        if t > 40 and "04_nivel" not in tiradas:
            cena = CenaNivel(app, jogo)
            for _ in range(40): cena.atualizar(1/60)
            tirar("04_nivel", cena)
        while jogo.niveis_pendentes > 0:
            sp.escolher_carta(Progressao.gerar_opcoes(jogo.jogador, jogo.rng), jogo.jogador).aplicar(jogo.jogador, jogo)
            jogo.niveis_pendentes -= 1
    if jogo.chefe_a_apresentar is not None:
        chefe, jogo.chefe_a_apresentar = jogo.chefe_a_apresentar, None
        cena = CenaChefe(app, chefe)
        for _ in range(170): cena.atualizar(1/60)
        if isinstance(chefe, MiniChefe):
            tirar("05b_mini_chefe_chega", cena)
        else:
            tirar("07_chefe_chega", cena)
            ate = t + 8
    if t > 75 and "03_partida" not in tiradas and len(jogo.inimigos) > 15:
        tirar("03_partida")
    lutando = any(isinstance(e, MiniChefe) and e.ativo for e in jogo.inimigos)
    tela_r = jogo.camera.retangulo
    circulo = any(isinstance(e, LocalDeInvocacao) and e.ativo and tela_r.inflate(-300, -200).collidepoint(e.posicao) for e in jogo.entidades)
    if circulo and not lutando and t > 50 and "05a_circulo" not in tiradas:
        tirar("05a_circulo")
    if lutando and "05_mini_chefe" not in tiradas and "05b_mini_chefe_chega" in tiradas:
        robo.agir(sp.DT)
        tirar("05_mini_chefe")
    professores = [e for e in jogo.inimigos if e.ativo and getattr(e, "CHEFE", False) and not isinstance(e, MiniChefe)]
    if "07_chefe_chega" in tiradas and t > ate and "08_chefe" not in tiradas and professores \
            and all(getattr(e, "piscar", 0) <= 0 for e in professores) \
            and all(jogo.camera.retangulo.inflate(-200, -150).collidepoint(e.posicao) for e in professores):
        tirar("08_chefe")
    if t > 100 and "06_minimapa" not in tiradas:
        cena = CenaMiniMapa(app, jogo)
        for _ in range(20): cena.atualizar(1/60)
        tirar("06_minimapa", cena)
    q += 1
print("tempo", round(jogo.placar.tempo), "nivel", jogo.jogador.nivel, "chefes", jogo.chefes_derrotados)
foto(CenaCentroAcademico(app), "09_centro_academico")
foto(CenaLoja(app), "10_loja")
