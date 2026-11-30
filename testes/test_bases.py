from types import SimpleNamespace

import pytest

from jogo.armas.arma import Arma, ArmaContinua, ArmaDeDisparo
from jogo.itens.item import Item
from jogo.jogador.bonus import BonusTemporario
from jogo.jogador.especial import Especial


class Estilingue(ArmaDeDisparo):
    NOME = "Estilingue"
    ATRIBUTOS = {"recarga": (1.0,) * 7}
    MELHORIAS = ("+",) * 6

    def __init__(self):
        super().__init__()
        self.disparos = 0

    def disparar(self, jogo, dono):
        self.disparos += 1
        return True


class Soco(ArmaContinua):
    NOME = "Soco"
    MELHORIAS = ("a", "b", "c", "d", "e", "f")

    def atualizar(self, dt, jogo, dono):
        pass


class Amuleto(Item):
    NOME = "Amuleto"
    MELHORIAS = ("x", "y")

    def aplicar(self, jogador):
        jogador.sorte += self.nivel


class Grito(Especial):
    NOME = "Grito"
    RECARGA = 10.0

    def ativar(self, dono, jogo):
        dono.gritou = True


def dono_falso():
    return SimpleNamespace(mult_recarga=1.0, multiplicador_recarga=1.0, multiplicador_dano=1.0,
                           chance_repeticao=0.0, chance=lambda base: base)


def test_arma_e_abstrata():
    with pytest.raises(TypeError):
        Arma()
    with pytest.raises(TypeError):
        ArmaDeDisparo()


def test_nivel_da_arma_validado():
    s = Soco()
    assert s.nivel == 1
    with pytest.raises(ValueError):
        s.nivel = 0
    with pytest.raises(ValueError):
        s.nivel = Soco.NIVEL_MAXIMO + 1
    with pytest.raises(TypeError):
        s.nivel = 2.0
    for _ in range(Soco.NIVEL_MAXIMO - 1):
        s.subir_nivel()
    assert s.no_maximo
    with pytest.raises(ValueError):
        s.subir_nivel()


def test_descricao_do_proximo_nivel_e_str():
    s = Soco()
    assert s.descricao_proxima() == "a"
    s.subir_nivel()
    assert s.descricao_proxima() == "b"
    assert str(s) == "Soco (nível 2)"
    assert s.fracao_de_recarga is None


def test_espera_da_arma_validada():
    """A munição saiu do jogo; o atributo protegido da arma de disparo agora é a espera até o próximo tiro."""
    e = Estilingue()
    assert e.espera == 0
    with pytest.raises(ValueError):
        e.espera = -1
    with pytest.raises(TypeError):
        e.espera = "já"
    e.espera = 2
    assert e.espera == 2.0 and e.fracao_de_recarga == 0


def test_disparo_so_depende_da_recarga():
    e = Estilingue()
    dono = dono_falso()
    e.atualizar(0.0, None, dono)
    assert e.disparos == 1 and e.espera == 1.0
    e.atualizar(0.5, None, dono)
    assert e.disparos == 1 and e.fracao_de_recarga == pytest.approx(0.5)
    for _ in range(20):                     # 20 recargas seguidas: atira em todas, sem nada para acabar
        e.atualizar(1.0, None, dono)
    assert e.disparos == 21


def test_item_nivel_ate_4_e_aplicar():
    a = Amuleto()
    jogador = SimpleNamespace(sorte=0)
    a.subir_nivel()
    a.subir_nivel()
    assert not a.no_maximo
    a.subir_nivel()
    assert a.no_maximo and a.nivel == 4
    with pytest.raises(ValueError):
        a.subir_nivel()
    a.aplicar(jogador)
    assert jogador.sorte == 4


def test_especial_recarga():
    g = Grito()
    dono = SimpleNamespace(gritou=False, posicao=(0, 0), RETRATO=None, ARTE_DO_ESPECIAL=None,
                           COR=(255, 255, 255))
    efeitos = []
    jogo = SimpleNamespace(adicionar=efeitos.append)
    assert g.pronto
    assert g.usar(dono, jogo) is True
    assert dono.gritou
    assert [type(e).__name__ for e in efeitos] == ["EntradaDoEspecial"]     # todo especial tem a entrada
    assert not g.pronto
    assert g.usar(dono, jogo) is False
    g.atualizar(5.0)
    assert g.progresso == pytest.approx(0.5)
    g.atualizar(2.5, mult_recarga=0.5)
    assert g.pronto


def test_bonus_temporario_expira():
    b = BonusTemporario("ssj", "dano", 2.0, 1.0)
    assert b.ativo
    b.atualizar(1.0)
    assert not b.ativo
