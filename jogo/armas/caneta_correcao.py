"""Caneta de Correção: a arma exclusiva do Monitor. Kit da Sora (Bright Star): a caneta risca um visto vermelho
que sai girando à frente e atravessa todo mundo."""
from jogo.ajudantes.golpes import VistoGirando
from jogo.armas.arma import ArmaDeDisparo
from jogo.nucleo.recursos import Recursos


class CanetaDeCorrecao(ArmaDeDisparo):
    NOME = "Caneta de Correção"
    ICONE = "icones/caneta_vermelha.png"
    DESCRICAO = "Risca um visto vermelho que sai girando no inimigo mais perto e atravessa todo mundo."
    EXCLUSIVA = True
    ATRIBUTOS = {
        "dano": (20, 25, 25, 40),              # 80/100/100% da Bright Star (o 4º com a regra das supremas); 1% = 0,25
        "quantidade": (1, 1, 2, 3),
        "duracao": (0.5, 1.5, 1.5, 1.5),       # 30 e 90 quadros
        "raio": (16, 16, 21, 21),              # área 1,0 e 1,3
        "recarga": (1.25, 1.25, 1.25, 1.25),   # 75 quadros
    }
    MELHORIAS = (
        "Mais dano, e o visto dura 1 s a mais.",
        "Dois vistos maiores.",
        "CORREÇÃO EM MASSA: três vistos, mais dano, e cada um estoura no fim.",
    )
    VELOCIDADE = 420                           # 7 px por quadro
    ABERTURA = 16                              # graus entre os vistos de uma mesma vez
    DANO_DO_ESTOURO = 38                       # 150%
    RAIO_DO_ESTOURO = 60                       # área 1,5

    @property
    def ALCANCE(self):
        """Até onde o visto chega antes de sumir (mira e robô do simulador leem isto): 210 px no nível 1, 630 depois."""
        return self.VELOCIDADE * self.valor("duracao")

    def disparar(self, jogo, dono):
        rumo = self.rumo_do_ataque(jogo, dono, self.ALCANCE)
        dano = self.valor("dano") * dono.multiplicador_dano
        estouro = (self.DANO_DO_ESTOURO * dono.multiplicador_dano, self.RAIO_DO_ESTOURO) if self.no_maximo else None
        quantidade = self.valor("quantidade")
        for i in range(quantidade):
            direcao = rumo.rotate((i - (quantidade - 1) / 2) * self.ABERTURA)
            self.lancar(jogo, VistoGirando(dono.posicao + direcao * 24, direcao * self.VELOCIDADE, dano,
                                           self.valor("raio"), self.valor("duracao"), estouro,
                                           lambda inimigo, jogo: dono.avisar_acerto_da_arma_inicial(inimigo, jogo)))
        Recursos.tocar("disparo", 0.1)
