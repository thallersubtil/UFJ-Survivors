"""A munição do jogo: a Garrafa de Café da Virada de Noite (Programador), com @property e validação."""
import pygame
import pytest

from jogo.coletaveis.coletaveis import CopoDeCafe
from jogo.jogador.classes import MestreDeRPG, Programador
from jogo.jogador.especiais import CodigoDisparado, ViradaDeNoite
from jogo.jogador.garrafa_de_cafe import GarrafaDeCafe


def test_municao_so_aceita_inteiro_dentro_da_capacidade():
    garrafa = GarrafaDeCafe(100)
    for errado in (True, 1.5, "10", None):
        with pytest.raises(TypeError):
            garrafa.municao = errado
    for errado in (-1, 101):
        with pytest.raises(ValueError):
            garrafa.municao = errado
    assert garrafa.municao == 0                  # valor inválido não muda nada
    garrafa.municao = 100
    assert garrafa.municao == 100


def test_capacidade_tambem_e_validada_e_corta_a_municao():
    garrafa = GarrafaDeCafe(100)
    garrafa.encher()
    with pytest.raises(TypeError):
        garrafa.capacidade = 50.5
    with pytest.raises(ValueError):
        garrafa.capacidade = 0
    garrafa.capacidade = 60
    assert garrafa.municao == 60


def test_gastar_tira_uma_dose_e_nao_fica_negativa():
    garrafa = GarrafaDeCafe(2)
    garrafa.encher()
    assert garrafa.gastar() and garrafa.municao == 1
    assert garrafa.gastar() and garrafa.vazia
    assert not garrafa.gastar() and garrafa.municao == 0


def jogo_do_programador(jogo_limpo):
    jogo = jogo_limpo(Programador)
    jogo.jogador.imortal = True
    jogo.jogador.armas = []
    return jogo


def tiros(jogo):
    jogo._incorporar_novas()
    return sum(isinstance(e, CodigoDisparado) for e in jogo.entidades)


def rodar(jogo, segundos):
    for _ in range(round(30 * segundos)):
        jogo.atualizar(1 / 30)


def test_virada_so_atira_enquanto_espaco_esta_apertado(jogo_limpo):
    jogo = jogo_do_programador(jogo_limpo)
    heroi, virada = jogo.jogador, jogo.jogador.especial
    assert heroi.usar_especial(jogo) and virada.garrafa.municao == 100
    rodar(jogo, 1)                                    # sem segurar Espaço: nada sai, o café fica guardado
    assert virada.garrafa.municao == 100 and tiros(jogo) == 0
    jogo.entrada.segurando_especial = True
    rodar(jogo, 1)
    gastas = 100 - virada.garrafa.municao
    assert gastas == pytest.approx(ViradaDeNoite.TIROS_POR_SEGUNDO, abs=1) and tiros(jogo) > 0
    jogo.entrada.segurando_especial = False
    rodar(jogo, 1)
    assert virada.garrafa.municao == 100 - gastas     # soltou: guarda o resto


def test_virada_atira_ate_o_cafe_acabar_e_depois_nada(jogo_limpo):
    jogo = jogo_do_programador(jogo_limpo)
    heroi, virada = jogo.jogador, jogo.jogador.especial
    heroi.usar_especial(jogo)
    jogo.entrada.segurando_especial = True
    rodar(jogo, 100 / ViradaDeNoite.TIROS_POR_SEGUNDO + 0.2)
    assert virada.garrafa.vazia and not virada.tem_cafe
    rodar(jogo, 2)                                    # tiros antigos somem; sem café, nenhum novo
    assert tiros(jogo) == 0


def test_tiro_da_virada_atravessa_cinco(jogo_limpo):
    jogo = jogo_do_programador(jogo_limpo)
    jogo.jogador.usar_especial(jogo)
    jogo.entrada.segurando_especial = True
    rodar(jogo, 0.1)
    jogo._incorporar_novas()
    tiro = next(e for e in jogo.entidades if isinstance(e, CodigoDisparado))
    assert tiro.perfuracao == ViradaDeNoite.PERFURACAO


def test_a_recarga_da_virada_corre_desde_a_ativacao(jogo_limpo):
    jogo = jogo_do_programador(jogo_limpo)
    heroi, virada = jogo.jogador, jogo.jogador.especial
    heroi.usar_especial(jogo)
    assert not virada.pronto and virada.restante == pytest.approx(ViradaDeNoite.RECARGA)
    rodar(jogo, ViradaDeNoite.RECARGA + 0.5)
    assert virada.pronto and virada.garrafa.municao == 100   # o café não usado continua lá
    assert heroi.usar_especial(jogo) and virada.garrafa.municao == 100


def test_cafe_caido_poe_doses_a_qualquer_hora(jogo_limpo):
    jogo = jogo_do_programador(jogo_limpo)
    heroi, virada = jogo.jogador, jogo.jogador.especial
    CopoDeCafe(heroi.posicao).ao_coletar(jogo)
    assert virada.garrafa.municao == ViradaDeNoite.DOSES_DO_COPO    # sem ativar: dá para atirar 10 vezes
    jogo.entrada.segurando_especial = True
    rodar(jogo, 2)
    assert virada.garrafa.vazia
    heroi.usar_especial(jogo)
    CopoDeCafe(heroi.posicao).ao_coletar(jogo)
    assert virada.garrafa.municao <= virada.garrafa.capacidade


def test_para_as_outras_classes_o_cafe_adianta_o_especial(jogo_limpo):
    jogo = jogo_limpo(MestreDeRPG)
    especial = jogo.jogador.especial
    especial.restante = especial.RECARGA
    CopoDeCafe(jogo.jogador.posicao).ao_coletar(jogo)
    assert especial.restante == pytest.approx(especial.RECARGA * (1 - especial.CARGA_DO_CAFE))


def test_hud_mostra_a_barra_de_cafe_so_para_quem_tem_garrafa(jogo_limpo):
    from jogo.cenas.hud import Hud
    jogo = jogo_do_programador(jogo_limpo)
    assert jogo.jogador.especial.medidor_extra[1] == 100
    assert MestreDeRPG((0, 0)).especial.medidor_extra is None
    Hud().desenhar(pygame.Surface((1280, 720)), jogo)
