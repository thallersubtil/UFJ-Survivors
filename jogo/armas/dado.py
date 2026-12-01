"""Dado de 20 Lados: a arma inicial do Mestre de RPG. Kit da Bae (Play Dice): o número que sai multiplica o dano,
e o dado quica pelo campo atravessando os inimigos."""
from jogo.ajudantes.golpes import DadoArremessado, mostrar
from jogo.armas.arma import ArmaDeDisparo
from jogo.config import Cor
from jogo.nucleo.recursos import Recursos


class DadoDeVinteLados(ArmaDeDisparo):
    NOME = "Dado de 20 Lados"
    ICONE = "icones/dado_20.png"
    DESCRICAO = "Joga um d20 que atravessa os inimigos e quica até 3 vezes: o número que sai multiplica o dano."
    EXCLUSIVA = True
    ATRIBUTOS = {
        "dano": (1.5, 1.95, 1.95, 3.15),       # dano por ponto do dado: 40/52/52/84% com 1% = 0,0375 (balanço do M6: era 0,025)
        "quantidade": (1, 2, 2, 3),
        "raio": (14, 14, 18, 18),              # área 1,2 e 1,5
        "velocidade": (520, 520, 620, 620),
        "recarga": (1.25, 1.25, 1.25, 1.25),   # 75 quadros
    }
    MELHORIAS = (
        "Mais 1 dado e mais dano por ponto.",
        "Dados maiores e mais rápidos, que empurram quem acertam.",
        "ROLAGEM CRÍTICA: três dados e bem mais dano por ponto.",
    )
    FACES = 20
    ALCANCE = 560
    ABERTURA = 14                              # graus entre os dados de uma mesma jogada
    EMPURRA_DO_NIVEL = 3

    def rolar(self, rng):
        return rng.randint(1, self.FACES)

    def dano_da_rolagem(self, numero, dono):
        """O dano de um dado: o número vezes o dano por ponto (o número multiplica o dano base, antes dos bônus)."""
        return numero * self.valor("dano") * dono.multiplicador_dano

    def disparar(self, jogo, dono):
        rumo = self.rumo_do_ataque(jogo, dono, self.ALCANCE)
        quantidade = self.valor("quantidade")
        for i in range(quantidade):
            numero = self.rolar(jogo.rng)
            if numero == self.FACES:
                mostrar(jogo, "20 NATURAL!", dono.posicao, Cor.DESTAQUE, 20)
            direcao = rumo.rotate((i - (quantidade - 1) / 2) * self.ABERTURA)
            self.lancar(jogo, DadoArremessado(dono.posicao, direcao * self.valor("velocidade"),
                                              self.dano_da_rolagem(numero, dono), numero, self.valor("raio"),
                                              self.nivel >= self.EMPURRA_DO_NIVEL,
                                              lambda inimigo, jogo: dono.avisar_acerto_da_arma_inicial(inimigo, jogo)))
        Recursos.tocar("disparo", 0.12)
