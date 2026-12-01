"""Fusca Azul: a arma exclusiva do Cara da Carona. Kit da Subaru (Baseball Pitch): um fusquinha azul arranca em
linha reta, muito rápido, na direção do inimigo mais perto (ou da mira), atropelando quem estiver no caminho."""
from jogo.ajudantes.golpes import FuscaArrancando
from jogo.armas.arma import ArmaDeDisparo
from jogo.nucleo.recursos import Recursos


class FuscaAzul(ArmaDeDisparo):
    NOME = "Fusca Azul"
    ICONE = "sprites/fusca.png"
    DESCRICAO = "Um fusquinha azul arranca em linha reta no inimigo mais perto e atropela até 3 inimigos."
    EXCLUSIVA = True
    ATRIBUTOS = {
        "dano": (18, 21, 21, 34),              # 140/168/168% (1% = 0,125, como o Calouro); o 4º com a regra das supremas
        "perfuracao": (3, 3, 3, 8),
        "velocidade": (480, 480, 960, 960),    # 8 e 16 px por quadro
        "raio": (14, 14, 14, 16),              # área 1,2 e 1,4
        "recarga": (1.0, 0.7, 0.35, 0.35),     # 60, 42 e 21 quadros
    }
    MELHORIAS = (
        "Mais dano, e o fusca arranca 30% mais cedo.",
        "O fusca corre o dobro, empurra quem atropela e arranca na metade do tempo.",
        "FUSCA TURBO: maior, atropela até 8 inimigos e tem o dobro do dano logo na arrancada.",
    )
    DURACAO = 2.0                              # 120 quadros: atravessa a tela
    ALCANCE_DA_MIRA = 700
    NIVEL_DO_EMPURRAO = 3                      # o empurrão chega no nível 4 do HoloCure (o nosso 3)

    @property
    def ALCANCE(self):
        """Até onde o fusca chega (o robô do simulador lê isto): 960 px, 1920 px a partir do nível 3."""
        return self.valor("velocidade") * self.DURACAO

    def disparar(self, jogo, dono):
        direcao = self.rumo_do_ataque(jogo, dono, self.ALCANCE_DA_MIRA)
        self.lancar(jogo, FuscaArrancando(dono.posicao + direcao * 20, direcao * self.valor("velocidade"),
                                          self.valor("dano") * dono.multiplicador_dano, self.valor("perfuracao"),
                                          self.valor("raio"), self.DURACAO,
                                          empurra=self.nivel >= self.NIVEL_DO_EMPURRAO, turbo=self.no_maximo))
        Recursos.tocar("disparo", 0.08)
