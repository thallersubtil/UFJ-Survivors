"""Lightstick: a arma exclusiva do Otaku. Os bastões saem girando em leque e voltam para a mão.

Segue o kit da Mio no HoloCure (as Tarot Cards): mais bastões e mais dano por nível, e no máximo cada acerto
pode enfraquecer o inimigo de um de três jeitos.
"""
from jogo.ajudantes.golpes import LightstickGirando
from jogo.armas.arma import ArmaDeDisparo
from jogo.efeitos import FaiscaDeImpacto
from jogo.nucleo.recursos import Recursos


class Lightstick(ArmaDeDisparo):
    NOME = "Lightstick"
    ICONE = "icones/lightstick.png"
    DESCRICAO = "Arremessa dois lightsticks em leque, que giram, acertam quem estiver no caminho e voltam para a mão."
    EXCLUSIVA = True
    ATRIBUTOS = {
        "dano": (14, 17, 24, 39),             # 140/168/235/390% (1% = 0,1; balanço do M6: era 0,0714)
        "quantidade": (2, 3, 3, 4),
        "alcance": (260, 260, 340, 340),
        "recarga": (1.33, 1.33, 1.13, 1.13),
    }
    MELHORIAS = (
        "Mais 1 lightstick e mais dano.",
        "Mais dano, mais longe e recarga menor.",
        "ENCORE: mais 1 lightstick, bem mais dano, e cada acerto tem 30% de chance de enfraquecer o inimigo "
        "(bate 20% mais fraco, anda 20% mais devagar ou leva 20% a mais de dano).",
    )
    VELOCIDADE = 480
    ABERTURA = 25                     # graus entre os lightsticks do leque
    CHANCE_DE_ENFRAQUECER = 0.30
    ENFRAQUECIMENTO = 0.20
    DURACAO_DO_ENFRAQUECIMENTO = 5.0

    def disparar(self, jogo, dono):
        rumo = self.rumo_do_ataque(jogo, dono, self.valor("alcance") + 120)
        quantidade = self.valor("quantidade")

        def ao_acertar(inimigo, jogo):
            self.ao_acertar(inimigo, jogo, dono)

        for i in range(quantidade):
            direcao = rumo.rotate((i - (quantidade - 1) / 2) * self.ABERTURA)
            self.lancar(jogo, LightstickGirando(dono, direcao * self.VELOCIDADE,
                                                self.valor("dano") * dono.multiplicador_dano, self.valor("alcance"),
                                                ao_acertar, encore=self.no_maximo))
        Recursos.tocar("disparo", 0.12)

    def ao_acertar(self, inimigo, jogo, dono):
        """Cada acerto avisa as habilidades do dono (o Spoiler) e, no máximo, pode enfraquecer o inimigo."""
        dono.avisar_acerto_da_arma_inicial(inimigo, jogo)
        jogo.adicionar(FaiscaDeImpacto(inimigo.posicao))
        if self.no_maximo and inimigo.ativo and jogo.rng.random() < self.CHANCE_DE_ENFRAQUECER:
            jogo.rng.choice((self._enfraquecer, self._atrasar, self._expor))(inimigo)

    def _enfraquecer(self, inimigo):
        inimigo.enfraquecer(self.DURACAO_DO_ENFRAQUECIMENTO, 1 - self.ENFRAQUECIMENTO)

    def _atrasar(self, inimigo):
        inimigo.atrasar(self.DURACAO_DO_ENFRAQUECIMENTO, 1 - self.ENFRAQUECIMENTO)

    def _expor(self, inimigo):
        inimigo.expor(self.DURACAO_DO_ENFRAQUECIMENTO, self.ENFRAQUECIMENTO)
