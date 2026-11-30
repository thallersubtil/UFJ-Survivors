"""Classes de personagem: cada uma com arma inicial (ativa), três habilidades e especial próprios."""
import random

import pytest

from jogo.armas.lightstick import Lightstick
from jogo.armas.teclado import TecladoMecanico
from jogo.armas.dado import DadoDeVinteLados
from jogo.inimigos.bug import Bug
from jogo.jogador.classes import CLASSES, MestreDeRPG, Otaku, Programador
from jogo.jogador.especiais import RodadaExtra, Stand, ViradaDeNoite
from jogo.jogador.habilidade import Habilidade
from jogo.jogador.habilidades import (CodigoOtimizado, CriticoNatural, Deadline, ImobilizarPessoa, OMestreManda,
                                      OmaeWaMouShindeiru, PatoDeBorracha, PrimeiraFila, Spoiler)


def test_habilidade_e_abstrata():
    with pytest.raises(TypeError):
        Habilidade()


@pytest.mark.parametrize("classe, arma, habilidades, especial", [
    (Otaku, Lightstick, (Spoiler, OmaeWaMouShindeiru, PrimeiraFila), Stand),
    (Programador, TecladoMecanico, (PatoDeBorracha, CodigoOtimizado, Deadline), ViradaDeNoite),
    (MestreDeRPG, DadoDeVinteLados, (CriticoNatural, ImobilizarPessoa, OMestreManda), RodadaExtra),
])
def test_cada_classe_tem_ativa_habilidades_e_especial_proprios(classe, arma, habilidades, especial):
    j = classe((0, 0))
    assert [type(a) for a in j.armas] == [arma]
    assert tuple(type(h) for h in j.habilidades_da_classe) == habilidades
    assert j.habilidades == []                      # começa sem nenhuma: elas vêm nas cartas
    assert isinstance(j.especial, especial)
    assert classe in CLASSES


def test_classes_tem_nome_descricao_e_tres_habilidades():
    for classe in CLASSES:
        j = classe((0, 0))
        assert classe.NOME and classe.DESCRICAO
        assert len(j.habilidades_da_classe) == 3
        for h in j.habilidades_da_classe:
            assert h.NOME and h.DESCRICAO and h.ICONE and len(h.MELHORIAS) == h.NIVEL_MAXIMO - 1


def test_classes_comecam_sem_critico():
    assert Otaku((0, 0)).chance_critico == 0
    assert Programador((0, 0)).chance_critico == 0
    assert MestreDeRPG((0, 0)).chance_critico == 0


def test_codigo_otimizado_reforca_todo_projetil_e_nenhum_golpe(jogo_limpo):
    from jogo.ajudantes.golpes import ArcoDaRegua
    from jogo.ajudantes.ajudantes import BolhaDoPato
    jogo = jogo_limpo(Programador)
    heroi = jogo.jogador
    heroi.armas = []
    codigo = heroi.habilidades_da_classe[1]
    heroi.adicionar_habilidade(codigo)
    jogo.rng.random = lambda: 0.0                   # toda vez sai a lentidão
    jogo.rng.uniform = lambda a, b: 1.0             # sem a variação de ±10% no dano
    alvo = Bug(heroi.posicao + (0, 300), escala=100)
    outro = Bug(heroi.posicao + (0, -300), escala=100)
    for bug in (alvo, outro):
        bug.velocidade = 0
        jogo.adicionar(bug)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    bolha = BolhaDoPato(alvo.posicao, (0, 1), 10)               # projétil único: reforçado e deixa lento
    vida = alvo.vida
    bolha.verificar_colisao(jogo)
    assert vida - alvo.vida == round(10 * CodigoOtimizado.BONUS[0]) and alvo.lento > 0
    regua = ArcoDaRegua(heroi, (0, -1), 400, 60, 10)            # golpe: nem reforço nem lentidão
    vida = outro.vida
    regua.atualizar(1 / 30, jogo)
    assert vida - outro.vida == 10 and outro.lento == 0


def test_critico_dobra_o_dano(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    jogo.jogador.chance_critico = 1.0
    bug = Bug(jogo.jogador.posicao + (300, 0), escala=100)
    jogo.adicionar(bug)
    jogo._incorporar_novas()
    vida = bug.vida
    jogo.causar_dano(bug, 10)
    assert vida - bug.vida == 10 * jogo.jogador.MULT_CRITICO


def test_sem_chance_de_critico_o_dano_e_o_normal(jogo_limpo):
    jogo = jogo_limpo(Programador)
    bug = Bug(jogo.jogador.posicao + (300, 0), escala=100)
    jogo.adicionar(bug)
    jogo._incorporar_novas()
    vida = bug.vida
    jogo.causar_dano(bug, 10)
    assert 9 <= vida - bug.vida <= 11            # variação de ±10%, sem crítico


def test_especial_do_programador_enche_a_garrafa_e_nao_mexe_na_recarga_das_armas(jogo_limpo):
    jogo = jogo_limpo(Programador)
    j = jogo.jogador
    assert j.usar_especial(jogo)
    assert j.especial.garrafa.municao == j.especial.garrafa.capacidade
    assert not j.especial.pronto
    assert j.multiplicador_recarga == j.mult_recarga


def test_cartas_de_nivel_funcionam_com_todas_as_classes(jogo_limpo):
    from jogo.progressao import Progressao
    for classe in CLASSES:
        jogo = jogo_limpo(classe)
        for _ in range(30):
            Progressao.gerar_opcoes(jogo.jogador, random.Random(1))[0].aplicar(jogo.jogador, jogo)
        assert len(jogo.jogador.armas) <= jogo.jogador.MAX_ARMAS
