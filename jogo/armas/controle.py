"""Controle: a arma exclusiva do Gamer. Kit da Roboco (Hi-Spec Pistol): uma rajada de botões na direção do
inimigo mais perto (ou da mira); na forma suprema, um disparo grande só, que atravessa tudo."""
from jogo.ajudantes.golpes import BotaoDaRajada, DisparoHiSpec
from jogo.armas.arma import ArmaDeDisparo
from jogo.nucleo.recursos import Recursos


class Controle(ArmaDeDisparo):
    NOME = "Controle"
    ICONE = "icones/controle.png"
    DESCRICAO = "Dispara uma rajada de 4 botões no inimigo mais perto; cada botão atravessa até 3 inimigos."
    EXCLUSIVA = True
    TODOS = 10 ** 6
    ATRIBUTOS = {
        "dano": (8, 8, 9, 34),                # 60/60/72/260% (1% = 0,13; balanço do M6: era 0,1)
        "quantidade": (4, 5, 5, 1),
        "perfuracao": (3, 4, 4, TODOS),
        "recarga": (1.33, 1.33, 1.13, 1.13),  # 80 e 68 quadros
    }
    MELHORIAS = (
        "5 botões por rajada, que atravessam até 4 inimigos.",
        "Mais dano e a rajada volta mais cedo.",
        "HI-SPEC: um disparo só, grande, que atravessa tudo e fere várias vezes quem está no caminho.",
    )
    INTERVALO_DA_RAJADA = 5 / 60
    VELOCIDADE = 360                          # 6 px por quadro
    VELOCIDADE_SUPREMA = 300
    RAIO_SUPREMO = 24                         # área 2
    ALCANCE = 600

    def __init__(self):
        super().__init__()
        self._na_fila = 0
        self._proximo = 0.0
        self._botao = 0

    def atualizar(self, dt, jogo, dono):
        super().atualizar(dt, jogo, dono)
        self._proximo -= dt
        while self._na_fila > 0 and self._proximo <= 0:
            self._proximo += self.INTERVALO_DA_RAJADA
            self._na_fila -= 1
            self.atirar_botao(jogo, dono)
        if self._na_fila == 0:
            self._proximo = max(0.0, self._proximo)

    def disparar(self, jogo, dono):
        if self.no_maximo:
            rumo = self.rumo_do_ataque(jogo, dono, self.ALCANCE)
            self.lancar(jogo, DisparoHiSpec(dono.posicao + rumo * 30, rumo * self.VELOCIDADE_SUPREMA,
                                            self.valor("dano") * dono.multiplicador_dano, self.RAIO_SUPREMO))
            Recursos.tocar("disparo", 0.15)
            return
        self._na_fila = self.valor("quantidade")
        self._proximo = 0.0

    def atirar_botao(self, jogo, dono):
        rumo = self.rumo_do_ataque(jogo, dono, self.ALCANCE)
        simbolo = BotaoDaRajada.SIMBOLOS[self._botao % len(BotaoDaRajada.SIMBOLOS)]
        self._botao += 1
        self.lancar(jogo, BotaoDaRajada(dono.posicao + rumo * 24, rumo * self.VELOCIDADE,
                                        self.valor("dano") * dono.multiplicador_dano, simbolo, self.valor("perfuracao")))
        Recursos.tocar("disparo", 0.06)
