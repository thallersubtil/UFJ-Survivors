"""Teclado Mecânico: a arma exclusiva do Programador. Kit da Towa (Devil Assault Rifle): uma rajada rápida de
teclas na direção do inimigo mais perto (ou da mira), uma atrás da outra."""
from jogo.ajudantes.golpes import TeclaDaRajada
from jogo.armas.arma import ArmaDeDisparo
from jogo.nucleo.recursos import Recursos


class TecladoMecanico(ArmaDeDisparo):
    NOME = "Teclado Mecânico"
    ICONE = "icones/teclado_mecanico.png"
    DESCRICAO = "Dispara uma rajada de 3 teclas no inimigo mais perto; cada tecla atravessa até 5 inimigos."
    EXCLUSIVA = True
    TODOS = 10 ** 6                           # perfuração "sem limite"
    ATRIBUTOS = {
        "dano": (8, 10, 10, 16),              # por tecla: 60/72/72/93,6% do fuzil (o 4º com a regra das supremas)
        "quantidade": (3, 4, 4, 6),           # teclas por rajada
        "perfuracao": (5, 5, TODOS, TODOS),
        "velocidade": (360, 360, 540, 540),   # px/s (6 e 9 px por quadro)
        "recarga": (1.67, 1.67, 1.33, 1.33),  # 100 e 80 quadros
    }
    MELHORIAS = (
        "4 teclas por rajada e mais dano.",
        "As teclas atravessam todo mundo, voam 50% mais rápido e a rajada volta mais cedo.",
        "CTRL+ALT+DEL: 6 teclas maiores, mais dano e 5% de chance de uma tecla dourada com 4x o dano.",
    )
    INTERVALO_DA_RAJADA = 4 / 60              # entre uma tecla e a próxima
    ALCANCE_DA_MIRA = 700
    ESCALA_SUPREMA = 1.25
    CHANCE_DE_HEADSHOT = 0.05
    DANO_DO_HEADSHOT = 4

    def __init__(self):
        super().__init__()
        self._na_fila = 0                     # teclas da rajada que ainda vão sair
        self._proxima_tecla = 0.0

    def atualizar(self, dt, jogo, dono):
        super().atualizar(dt, jogo, dono)
        self._proxima_tecla -= dt
        while self._na_fila > 0 and self._proxima_tecla <= 0:
            self._proxima_tecla += self.INTERVALO_DA_RAJADA
            self._na_fila -= 1
            self.atirar_tecla(jogo, dono)
        if self._na_fila == 0:
            self._proxima_tecla = max(0.0, self._proxima_tecla)

    def disparar(self, jogo, dono):
        """Começa a rajada: as teclas saem uma a uma, cada uma mirando de novo."""
        self._na_fila = self.valor("quantidade")
        self._proxima_tecla = 0.0

    def atirar_tecla(self, jogo, dono):
        direcao = self.rumo_do_ataque(jogo, dono, self.ALCANCE_DA_MIRA)
        dano = self.valor("dano") * dono.multiplicador_dano * dono.multiplicador("cafe")
        headshot = self.no_maximo and jogo.rng.random() < dono.chance(self.CHANCE_DE_HEADSHOT)
        if headshot:
            dano *= self.DANO_DO_HEADSHOT
        self.lancar(jogo, TeclaDaRajada(dono.posicao + direcao * 30, direcao * self.valor("velocidade"), dano,
                                        jogo.rng.choice(TeclaDaRajada.LETRAS), self.valor("perfuracao"),
                                        self.ESCALA_SUPREMA if self.no_maximo else 1.0, headshot,
                                        lambda inimigo, jogo: dono.avisar_acerto_da_arma_inicial(inimigo, jogo)))
        Recursos.tocar("disparo", 0.06)
