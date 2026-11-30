"""Classes Monitor, Gamer, Calouro e Cara da Carona, com armas, habilidades e especiais."""
import pygame
import pytest

from jogo.ajudantes.ajudantes import FuscaVeiculo, QuadroBrancoNoChao
from jogo.armas.apostila import Apostila
from jogo.armas.controle import Controle
from jogo.armas.fusca import FuscaAzul
from jogo.armas.quadro_branco import QuadroBranco
from jogo.coletaveis.coletaveis import Moeda
from jogo.inimigos.fabrica import FabricaDeInimigos
from jogo.jogador.classes import CLASSES, CaraDaCarona, Calouro, Gamer, Monitor, Programador


def inimigo(jogo, deslocamento, nome="pente_ram"):
    e = FabricaDeInimigos.criar(nome, jogo.jogador.posicao + pygame.Vector2(deslocamento), 1.0)
    jogo.adicionar(e)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    return e


def test_sete_classes_com_arma_inicial_certa():
    assert len(CLASSES) == 7
    from jogo.armas.caneta_correcao import CanetaDeCorrecao
    from jogo.armas.mapa_do_campus import MapaDoCampus
    assert isinstance(Monitor((0, 0)).armas[0], CanetaDeCorrecao)
    assert isinstance(Gamer((0, 0)).armas[0], Controle)
    assert isinstance(Calouro((0, 0)).armas[0], MapaDoCampus)
    assert isinstance(CaraDaCarona((0, 0)).armas[0], FuscaAzul)


def test_habilidades_de_atributo_melhoram_com_a_carta():
    gamer = Gamer((0, 0))
    antes = gamer.mult_dano
    gamer.adicionar_habilidade(gamer.habilidades_da_classe[1])      # Nível do Jogador
    assert gamer.mult_dano > antes
    assert Calouro.VIDA <= Programador.VIDA + 10  # começa entre os frágeis (o Programador é o mais frágil)


def test_modo_turbo_descarrega_e_turbina_o_gamer(jogo_limpo):
    from jogo.efeitos import DescargaTurbo
    from jogo.jogador.especiais import ModoTurbo
    jogo = jogo_limpo(Gamer)
    heroi = jogo.jogador
    heroi.armas = []
    assert isinstance(heroi.especial, ModoTurbo)
    alvo = inimigo(jogo, (100, 0), "calculadora")
    vida = alvo.vida
    critico = heroi.chance_de_critico
    assert heroi.usar_especial(jogo)
    jogo._incorporar_novas()
    assert any(isinstance(e, DescargaTurbo) for e in jogo.entidades)
    for atributo in ("dano", "velocidade", "coleta"):
        assert heroi.multiplicador(atributo) == pytest.approx(ModoTurbo.TURBO)
    assert heroi.chance_de_critico == pytest.approx(critico + ModoTurbo.CRITICO)
    assert heroi.multiplicador("recarga") == pytest.approx(ModoTurbo.PRESSA)
    for _ in range(3):
        jogo.atualizar(1 / 30)
    assert alvo.vida < vida


def test_calourada_derruba_os_comuns_da_tela_e_acelera_as_armas(jogo_limpo):
    from jogo.jogador.especiais import Calourada
    jogo = jogo_limpo(Calouro)
    heroi = jogo.jogador
    jogo.camera.seguir(heroi.posicao)
    alvos = [inimigo(jogo, (120 + 20 * i, 0), "calculadora") for i in range(10)]
    longe = inimigo(jogo, (3000, 0), "calculadora")              # fora da tela: fica
    tia = inimigo(jogo, (0, 150), "tia_da_cantina")               # mini-chefe: aguenta
    assert heroi.usar_especial(jogo)
    assert all(not a.ativo for a in alvos) and longe.ativo and tia.ativo
    assert heroi.multiplicador("recarga") == pytest.approx(1 / (1 + Calourada.PRESSA_POR_INIMIGO * len(alvos)))
    assert not heroi.pode_levar_dano                               # um instante invencível


def test_lotacao_solta_um_fusca_por_faixa(jogo_limpo):
    jogo = jogo_limpo(CaraDaCarona)
    jogo.jogador.usar_especial(jogo)
    jogo._incorporar_novas()
    assert sum(isinstance(e, FuscaVeiculo) for e in jogo.entidades) == len(jogo.jogador.especial.FAIXAS) == 6


def test_carona_solidaria_solta_moeda_de_quem_morre_possuido(jogo_limpo):
    jogo = jogo_limpo(CaraDaCarona)
    jogo.jogador.chance_carona = 1.0
    alvo = inimigo(jogo, (300, 0), "bug")
    alvo.possuir(3)
    jogo.causar_dano(alvo, 9999)
    jogo._incorporar_novas()
    assert any(isinstance(e, Moeda) for e in jogo.entidades)
