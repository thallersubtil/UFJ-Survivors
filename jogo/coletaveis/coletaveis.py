"""Coisas que o herói pega no chão: notas (experiência), ímã, café, poção, moedas e baú."""
import math
from abc import ABC, abstractmethod

from jogo.config import Cor
from jogo.efeitos import ChoqueDaPilha, TextoFlutuante
from jogo.nucleo.colisao import Colisao
from jogo.nucleo.animacao import Animador
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.entidade import Entidade
from jogo.nucleo.recursos import Recursos


class Coletavel(Entidade, ABC):
    grupo = "coletavel"
    camada = 0
    IMAGEM = ""
    ALTURA = 24
    MAGNETICO = True
    PASTA_SPRITE = None
    VELOCIDADE_ATRACAO = 520

    def __init__(self, posicao, raio=12):
        super().__init__(posicao, raio)
        self.tempo = 0.0
        self.animador = Animador(Recursos.animacoes_ou_imagem(self.PASTA_SPRITE, self.IMAGEM, self.ALTURA))
        self.atraido = False

    def atualizar(self, dt, jogo):
        self.tempo += dt
        self.animador.atualizar(dt)
        jogador = jogo.jogador
        if self.MAGNETICO and not self.atraido and \
                self.posicao.distance_to(jogador.posicao) <= jogador.alcance_coleta * jogador.multiplicador("coleta"):
            self.atraido = True
        if self.atraido:
            falta = jogador.posicao - self.posicao
            if falta.length_squared() > 0:
                self.posicao += falta.normalize() * min(falta.length(), self.VELOCIDADE_ATRACAO * dt)
        if Colisao.circulos_colidem(self, jogador):
            self.ao_coletar(jogo)
            self.remover()

    @abstractmethod
    def ao_coletar(self, jogo):
        """Efeito de pegar o coletável."""

    def puxar_experiencia(self):
        """O Ímã (ou a Revisão para Prova) chamou: só o que é experiência atende. Os outros ficam onde estão."""

    def puxar_pelo_ajudante(self):
        """O pato de borracha do Programador passou por perto: notas e moedas vão até o aluno; o resto fica."""

    def altura_desenho(self):
        return self.ALTURA

    def desenhar(self, tela, camera):
        if len(self.animador.animacao.quadros) > 1:
            imagem = self.animador.quadro_atual
        else:
            imagem = Recursos.imagem(self.IMAGEM, self.altura_desenho())
        desenhar_sprite(tela, camera, imagem, self.posicao, deslocamento_y=3 + math.sin(self.tempo * 4) * 2)


class Nota(Coletavel):
    IMAGEM = "sprites/nota.png"
    PASTA_SPRITE = "nota"
    ALTURA = 20

    def __init__(self, posicao, valor=1):
        super().__init__(posicao)
        self.valor = valor

    def ao_coletar(self, jogo):
        jogo.dar_experiencia(self.valor)
        Recursos.tocar("coleta", 0.2)

    def puxar_experiencia(self):
        self.atraido = True         # voa até o aluno de onde estiver

    def puxar_pelo_ajudante(self):
        self.atraido = True

    def altura_desenho(self):
        return 26 if self.valor >= 5 else self.ALTURA


class Ima(Coletavel):
    """Ímã que um inimigo deixa cair muito de vez em quando: puxa toda a experiência do mapa até o aluno."""

    IMAGEM = "icones/ima.png"
    ALTURA = 30

    def ao_coletar(self, jogo):
        jogo.puxar_experiencia()
        jogo.adicionar(TextoFlutuante("ÍMÃ!", self.posicao, Cor.DESTAQUE, 20))
        Recursos.tocar("coleta", 0.5)


class CopoDeCafe(Coletavel):
    """Café caído (de inimigos ou do pato de borracha): para o Programador, mais doses na garrafa da Virada de
    Noite; para os outros, adianta o especial (cada especial decide em `ao_pegar_cafe`)."""
    IMAGEM = "sprites/cafe.png"
    ALTURA = 30

    def ao_coletar(self, jogo):
        jogo.jogador.ao_pegar_cafe(jogo)
        jogo.adicionar(TextoFlutuante("CAFÉ!", self.posicao, Cor.CAFE, 18))
        Recursos.tocar("coleta", 0.4)


class PilhaCarregada(Coletavel):
    """A pilha da Pilha Nova do Gamer: dá experiência extra e um choque nos inimigos em volta de onde foi pega. O
    Ímã também a puxa."""
    IMAGEM = "sprites/pilha_carregada/parado-1.png"   # um quadro só: a própria tira
    ALTURA = 28
    RAIO_DO_CHOQUE = 120
    CHOQUE = 0.5                  # segundos parados
    DANO_DO_CHOQUE = 4             # 30% (1% = 0,13, como o Controle)

    def __init__(self, posicao, experiencia):
        super().__init__(posicao)
        self.experiencia = experiencia

    def puxar_experiencia(self):
        self.atraido = True

    def ao_coletar(self, jogo):
        jogo.dar_experiencia(self.experiencia)
        for inimigo in jogo.inimigos_proximos(self.posicao, self.RAIO_DO_CHOQUE):
            inimigo.travar(self.CHOQUE)
            jogo.causar_dano(inimigo, self.DANO_DO_CHOQUE * jogo.jogador.multiplicador_dano)
        jogo.adicionar(ChoqueDaPilha(self.posicao, self.RAIO_DO_CHOQUE))
        Recursos.tocar("coleta", 0.4)


class PocaoDeVida(Coletavel):
    IMAGEM = "legado/itens/potion_hp_s.png"
    ALTURA = 30
    CURA = 30

    def ao_coletar(self, jogo):
        jogo.jogador.curar(self.CURA)
        jogo.adicionar(TextoFlutuante(f"+{self.CURA}", self.posicao, Cor.CURA, 18))
        Recursos.tocar("coleta", 0.4)


class Moeda(Coletavel):
    """Moeda do Centro Acadêmico: gasta na loja e no cassino, entre as partidas."""

    IMAGEM = "icones/moeda.png"
    ALTURA = 20

    def __init__(self, posicao, valor=1):
        super().__init__(posicao, raio=10)
        self.valor = valor

    def puxar_pelo_ajudante(self):
        self.atraido = True

    def ao_coletar(self, jogo):
        jogo.ganhar_moedas(self.valor)
        Recursos.tocar("moeda", 0.25)

    def altura_desenho(self):
        return 28 if self.valor >= 5 else self.ALTURA


class Bigorna(Coletavel):
    """Bigorna: afia uma arma (+15% de dano, até 3 vezes por arma). Prefere as que já estão no nível máximo."""

    IMAGEM = "icones/bigorna.png"
    ALTURA = 40
    MAGNETICO = False

    def __init__(self, posicao):
        super().__init__(posicao, raio=20)

    def ao_coletar(self, jogo):
        afiaveis = [a for a in jogo.jogador.armas if a.pode_afiar]
        if not afiaveis:
            jogo.jogador.curar(30)
            jogo.anunciar("Bigorna: nada para afiar, +30 de vida", 2.5)
            return
        no_maximo = [a for a in afiaveis if a.no_maximo]
        arma = jogo.rng.choice(no_maximo or afiaveis)
        arma.carimbos += 1
        if not arma.pode_afiar:
            jogo.marcos.add("bigorna_max")
        jogo.anunciar(f"Bigorna: {arma.NOME} +{round(arma.BONUS_CARIMBO * 100 * arma.carimbos)}% de dano", 3)
        Recursos.tocar("bau", 0.6)


class Bau(Coletavel):
    IMAGEM = "legado/itens/chest_f0.png"
    ALTURA = 52
    MAGNETICO = False

    def __init__(self, posicao):
        super().__init__(posicao, raio=22)

    def ao_coletar(self, jogo):
        jogo.pedir_bau()
