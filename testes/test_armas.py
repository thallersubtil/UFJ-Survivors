import pygame
import pytest

from jogo.armas.chatgpt import MascoteChatGPT
from jogo.armas.claude import MascoteClaude
from jogo.armas.fusca import FuscaAzul
from jogo.armas.gemini import Gemini
from jogo.armas.pequi import PequiExplosivo
from jogo.armas.wifi import WifiEduroam
from jogo.inimigos.bug import Bug
from jogo.projeteis.projeteis import EstrelaGemini, TiroChatGPT

NOVAS = [MascoteChatGPT, MascoteClaude, Gemini, FuscaAzul, PequiExplosivo, WifiEduroam]


def parado(bug):
    bug.velocidade = 0
    return bug


@pytest.mark.parametrize("classe", NOVAS)
def test_tabelas_de_atributos(classe):
    for valores in classe.ATRIBUTOS.values():
        assert len(valores) == classe.NIVEL_MAXIMO
    assert len(classe.MELHORIAS) == classe.NIVEL_MAXIMO - 1
    assert classe.NOME and classe.DESCRICAO and classe.ICONE


def test_chatgpt_atira_no_mais_proximo_e_sem_alvo_atira_na_mira(jogo_limpo, monkeypatch):
    monkeypatch.setattr(MascoteChatGPT, "CHANCE_ALUCINAR", 0.0)
    jogo = jogo_limpo()
    arma = MascoteChatGPT()
    jogo.jogador.direcao_mira = pygame.Vector2(-1, 0)
    arma.atualizar(0.0, jogo, jogo.jogador)
    jogo._incorporar_novas()
    sem_alvo = [e for e in jogo.entidades if isinstance(e, TiroChatGPT)]
    assert len(sem_alvo) == 1 and sem_alvo[0].velocidade.x < 0     # ninguém perto: vai para a mira
    for tiro in sem_alvo:
        tiro.remover()
    jogo.adicionar(parado(Bug(jogo.jogador.posicao + (200, 0))))
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    arma.disparar(jogo, jogo.jogador)
    jogo._incorporar_novas()
    tiros = [e for e in jogo.entidades if isinstance(e, TiroChatGPT) and e.ativo]
    assert len(tiros) == 1 and tiros[0].velocidade.x > 0


def test_chatgpt_alucinado_da_dano_dobrado(jogo_limpo, monkeypatch):
    jogo = jogo_limpo()
    monkeypatch.setattr(MascoteChatGPT, "CHANCE_ALUCINAR", 1.0)
    arma = MascoteChatGPT()
    arma.atualizar(0.0, jogo, jogo.jogador)
    jogo.adicionar(parado(Bug(jogo.jogador.posicao + (200, 0))))
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    arma.disparar(jogo, jogo.jogador)
    jogo._incorporar_novas()
    tiro = [e for e in jogo.entidades if isinstance(e, TiroChatGPT)][0]
    assert tiro.alucinado and tiro.dano == pytest.approx(arma.valor("dano") * 2)


def test_claude_pensa_e_golpeia_o_inimigo_com_mais_vida(jogo_limpo):
    jogo = jogo_limpo()
    fraco = parado(Bug(jogo.jogador.posicao + (200, 0)))
    forte = parado(Bug(jogo.jogador.posicao + (-200, 0), escala=40))
    jogo.adicionar(fraco)
    jogo.adicionar(forte)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    arma = MascoteClaude()
    arma.atualizar(1.0, jogo, jogo.jogador)
    assert 0 < arma.progresso < 1
    arma.atualizar(5.0, jogo, jogo.jogador)
    assert arma.progresso == 0
    assert forte.vida < forte.vida_maxima
    assert fraco.vida == fraco.vida_maxima


def test_estrela_gemini_se_divide_ao_acertar(jogo_limpo):
    jogo = jogo_limpo()
    jogo.adicionar(parado(Bug(jogo.jogador.posicao + (100, 0), escala=20)))
    jogo.adicionar(EstrelaGemini(jogo.jogador.posicao + (60, 0), (380, 0), 10, geracoes=1))
    for _ in range(10):
        jogo.atualizar(1 / 60)
    assert sum(isinstance(e, EstrelaGemini) for e in jogo.entidades) == 2


def test_gemini_dispara_estrela_com_geracoes_do_nivel(jogo_limpo):
    jogo = jogo_limpo()
    arma = Gemini()
    arma.disparar(jogo, jogo.jogador)
    jogo._incorporar_novas()
    estrela = [e for e in jogo.entidades if isinstance(e, EstrelaGemini)][0]
    assert estrela.geracoes == arma.valor("geracoes")


def test_possuido_soca_outro_inimigo(jogo_limpo):
    jogo = jogo_limpo()
    possuido = Bug(jogo.jogador.posicao + (300, 0))
    vitima = parado(Bug(jogo.jogador.posicao + (330, 0), escala=10))
    jogo.adicionar(possuido)
    jogo.adicionar(vitima)
    possuido.possuir(3)
    for _ in range(60):
        jogo.atualizar(1 / 60)
    assert vitima.vida < vitima.vida_maxima


def test_pequi_estoura_e_fere_quem_esta_em_volta(jogo_limpo):
    jogo = jogo_limpo()
    jogo.jogador.armas.clear()
    alvo = parado(Bug(jogo.jogador.posicao + (150, 0)))
    vizinho = parado(Bug(jogo.jogador.posicao + (150, 40)))
    longe = parado(Bug(jogo.jogador.posicao + (150, 400)))
    for bug in (alvo, vizinho, longe):
        bug.vida_maxima = bug.vida = 1000
        jogo.adicionar(bug)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    PequiExplosivo().disparar(jogo, jogo.jogador)
    for _ in range(40):
        jogo.atualizar(1 / 60)
    assert alvo.vida < 1000 and vizinho.vida < 1000 and longe.vida == 1000


def test_wifi_fere_quem_esta_no_sinal_e_some_ao_remover(jogo_limpo, monkeypatch):
    monkeypatch.setattr(WifiEduroam, "ATRIBUTOS", {**WifiEduroam.ATRIBUTOS, "queda": (0.0,) * 7})
    jogo = jogo_limpo()
    jogo.jogador.armas.clear()
    arma = WifiEduroam()
    jogo.jogador.adicionar_arma(arma)
    perto = parado(Bug(jogo.jogador.posicao + (50, 0)))
    longe = parado(Bug(jogo.jogador.posicao + (400, 0)))
    for bug in (perto, longe):
        bug.vida_maxima = bug.vida = 1000
        jogo.adicionar(bug)
    for _ in range(60):
        jogo.atualizar(1 / 60)
    assert perto.vida < 1000 and longe.vida == 1000
    sinal = arma.sinal
    jogo.jogador.remover_arma(arma, jogo)
    assert not sinal.ativo


@pytest.mark.parametrize("modulo, classe", [
    ("pequi", "PequiExplosivo"), ("dado", "DadoDeVinteLados"), ("regua", "ReguaDeUmMetro"),
    ("corrente_whatsapp", "CorrenteDeWhatsApp"), ("lightstick", "Lightstick"), ("caneta_correcao", "CanetaDeCorrecao"),
    ("mapa_do_campus", "MapaDoCampus"), ("teclado", "TecladoMecanico"), ("chatgpt", "MascoteChatGPT"),
    ("fusca", "FuscaAzul"),
])
def test_arma_de_disparo_ataca_mesmo_sem_inimigo_na_direcao_da_mira(jogo_limpo, modulo, classe):
    """Como no HoloCure, a arma nunca para: sem ninguém no alcance, ataca na direção da mira."""
    import importlib
    arma = getattr(importlib.import_module(f"jogo.armas.{modulo}"), classe)()
    jogo = jogo_limpo()
    jogo.rng.randint = lambda a, b: b                 # números fixos (o dado tira 20)
    jogo.jogador.direcao_mira = pygame.Vector2(-1, 0)
    antes = len(jogo.entidades)
    arma.atualizar(0.0, jogo, jogo.jogador)
    jogo._incorporar_novas()
    assert len(jogo.entidades) > antes
    assert arma.espera > 0                            # e volta a esperar a recarga inteira, não um instante
