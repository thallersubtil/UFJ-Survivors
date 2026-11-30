"""Mapa do Campus: a arma exclusiva do Calouro. Kit da Mumei (Bird Feather): o calouro joga em leque os alfinetes
do mapa, que atravessam os inimigos; na forma suprema, os alfinetes perseguem os inimigos."""
from jogo.ajudantes.golpes import AlfineteVoando
from jogo.armas.arma import ArmaDeDisparo
from jogo.nucleo.recursos import Recursos


class MapaDoCampus(ArmaDeDisparo):
    NOME = "Mapa do Campus"
    ICONE = "icones/mapa_do_campus.png"
    DESCRICAO = "Joga em leque 2 alfinetes do mapa que atravessam até 5 inimigos."
    EXCLUSIVA = True
    ATRIBUTOS = {
        "dano": (15, 18, 18, 29),              # 120/144/144% da Bird Feather (o 4º com a regra das supremas)
        "quantidade": (2, 2, 3, 4),
        "perfuracao": (5, 10, 10, 10),
        "intervalo": (5 / 60, 5 / 60, 4 / 60, 4 / 60),
        "duracao": (25 / 60, 25 / 60, 25 / 60, 1.0),
        "velocidade": (540, 540, 540, 1020),   # 9 e 17 px por quadro
        "raio": (10, 10, 10, 15),              # área 1 e 1,5
        "recarga": (1.5, 1.5, 1.05, 1.05),     # 90 e 63 quadros
    }
    MELHORIAS = (
        "Mais dano, e cada alfinete atravessa até 10 inimigos.",
        "3 alfinetes por vez, e a jogada volta mais cedo.",
        "GPS: 4 alfinetes maiores e mais rápidos, que vão mais longe e perseguem até 3 inimigos cada um.",
    )
    ABERTURA = 12                              # graus entre os alfinetes do leque
    PERSEGUICOES = 3

    def __init__(self):
        super().__init__()
        self._na_fila = 0
        self._proximo = 0.0
        self._indice = 0

    @property
    def ALCANCE(self):
        """Até onde o alfinete chega (mira e robô do simulador leem isto): 225 px, 1020 px na suprema."""
        return self.valor("velocidade") * self.valor("duracao")

    def atualizar(self, dt, jogo, dono):
        super().atualizar(dt, jogo, dono)
        self._proximo -= dt
        while self._na_fila > 0 and self._proximo <= 0:
            self._proximo += self.valor("intervalo")
            self._na_fila -= 1
            self.jogar_alfinete(jogo, dono)
        if self._na_fila == 0:
            self._proximo = max(0.0, self._proximo)

    def disparar(self, jogo, dono):
        self._na_fila = self.valor("quantidade")
        self._indice = 0
        self._proximo = 0.0

    def jogar_alfinete(self, jogo, dono):
        quantidade = self.valor("quantidade")
        rumo = self.rumo_do_ataque(jogo, dono, max(300, self.ALCANCE))
        direcao = rumo.rotate((self._indice - (quantidade - 1) / 2) * self.ABERTURA)
        self._indice += 1
        self.lancar(jogo, AlfineteVoando(dono.posicao + direcao * 20, direcao * self.valor("velocidade"),
                                         self.valor("dano") * dono.multiplicador_dano, self.valor("perfuracao"),
                                         self.valor("duracao"), self.valor("raio"),
                                         self.PERSEGUICOES if self.no_maximo else 0))
        Recursos.tocar("disparo", 0.06)
