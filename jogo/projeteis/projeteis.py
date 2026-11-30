"""Projéteis do herói e dos inimigos."""
import math
from abc import ABC, abstractmethod

import pygame

from jogo.nucleo.colisao import Colisao
from jogo.nucleo.animacao import Animador
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.entidade import Entidade
from jogo.nucleo.recursos import Recursos


class Projetil(Entidade, ABC):
    grupo = "projetil"
    camada = 2
    IMAGEM = ""
    ALTURA = 24
    DURACAO = 2.0
    PASTA_SPRITE = None

    def __init__(self, posicao, velocidade, dano, raio=10):
        super().__init__(posicao, raio)
        self.velocidade = pygame.Vector2(velocidade)
        self.dano = dano
        self.tempo = 0.0
        self.animador = Animador(Recursos.animacoes_ou_imagem(self.PASTA_SPRITE, self.IMAGEM, self.ALTURA))

    def atualizar(self, dt, jogo):
        self.tempo += dt
        self.animador.atualizar(dt)
        if self.tempo >= self.DURACAO or not jogo.arena.collidepoint(self.posicao):
            if self.tempo >= self.DURACAO:
                self.ao_acabar(jogo)
            self.remover()
            return
        self.mover(dt)
        self.verificar_colisao(jogo)

    def mover(self, dt):
        self.posicao += self.velocidade * dt

    def ao_acabar(self, jogo):
        """Gancho: o tempo do projétil acabou (o visto supremo da Caneta estoura aqui)."""

    @abstractmethod
    def verificar_colisao(self, jogo):
        """Testa se acertou alguém e aplica o dano."""

    def angulo_desenho(self):
        return -math.degrees(math.atan2(self.velocidade.y, self.velocidade.x))

    def desenhar(self, tela, camera):
        imagem = self.animador.quadro_atual
        desenhar_sprite(tela, camera, imagem, self.posicao, angulo=self.angulo_desenho(), sombra=False,
                        aura=self.aura)


class ProjetilDoHeroi(Projetil):
    def __init__(self, posicao, velocidade, dano, perfuracao=1, raio=10, atingidos=None):
        super().__init__(posicao, velocidade, dano, raio)
        self.perfuracao = perfuracao
        self.atingidos = set(atingidos or ())

    def verificar_colisao(self, jogo):
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            if inimigo in self.atingidos:
                continue
            self.atingidos.add(inimigo)
            self.ferir(inimigo, jogo)
            self.ao_acertar(inimigo, jogo)
            self.perfuracao -= 1
            if self.perfuracao <= 0:
                self.remover()
                return

    def ferir(self, inimigo, jogo, empurrar=True):
        """Fere o inimigo como projétil: o dano passa pelo que reforça projéteis e o acerto avisa quem reage a
        projéteis (Código Otimizado), o que golpes, áreas e ajudantes não fazem."""
        jogador = jogo.jogador
        jogo.causar_dano(inimigo, jogador.dano_de_projetil(self.dano), self.velocidade if empurrar else None)
        jogador.avisar_acerto_de_projetil(inimigo, jogo)

    def ao_acertar(self, inimigo, jogo):
        """Gancho para projéteis com efeito extra ao acertar."""


class ProjetilQueAtravessa(ProjetilDoHeroi):
    """Projétil que atravessa todo mundo; o mesmo inimigo só leva de novo depois de INTERVALO_POR_INIMIGO
    segundos (o dado do Mestre, o visto da Caneta)."""

    INTERVALO_POR_INIMIGO = 1 / 6

    def __init__(self, posicao, velocidade, dano, raio=10):
        super().__init__(posicao, velocidade, dano, perfuracao=10 ** 6, raio=raio)
        self._ultimo_golpe = {}               # inimigo -> quando levou o último golpe deste projétil

    def verificar_colisao(self, jogo):
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            quando = self._ultimo_golpe.get(inimigo)
            if quando is not None and self.tempo - quando < self.INTERVALO_POR_INIMIGO:
                continue
            self._ultimo_golpe[inimigo] = self.tempo
            self.ao_ferir(inimigo, jogo)

    def ao_ferir(self, inimigo, jogo):
        """Fere o inimigo; quem herda acrescenta o que acontece depois (quicar, faísca)."""
        self.ferir(inimigo, jogo)


class ProjetilDivisivel(ProjetilDoHeroi):
    """Ao acertar, se divide em duas cópias de si mesmo (Gemini, Cobras Gêmeas)."""

    DESVIO = 35
    FATOR_DANO = 0.7

    def __init__(self, posicao, velocidade, dano, geracoes=1, perfuracao=1, raio=10, atingidos=None):
        super().__init__(posicao, velocidade, dano, perfuracao, raio, atingidos)
        self.geracoes = geracoes

    def ao_acertar(self, inimigo, jogo):
        if self.geracoes <= 0:
            return
        for desvio in (-self.DESVIO, self.DESVIO):
            filha = type(self)(self.posicao, self.velocidade.rotate(desvio), self.dano * self.FATOR_DANO,
                               geracoes=self.geracoes - 1, raio=self.raio, atingidos=self.atingidos)
            filha.aura = self.aura
            jogo.adicionar(filha)


class ProjetilInimigo(Projetil):
    grupo = "projetil_inimigo"

    def verificar_colisao(self, jogo):
        if Colisao.circulos_colidem(self, jogo.jogador):
            jogo.ferir_jogador(self.dano)
            self.remover()


class MovimentoSerpente:
    """Mixin: avança ondulando para os lados, como uma cobra."""

    AMPLITUDE = 14
    FREQUENCIA = 12

    def mover(self, dt):
        if not hasattr(self, "_base"):
            self._base = pygame.Vector2(self.posicao)
        self._base += self.velocidade * dt
        lado = pygame.Vector2(-self.velocidade.y, self.velocidade.x)
        if lado.length_squared() > 0:
            lado.scale_to_length(math.sin(self.tempo * self.FREQUENCIA) * self.AMPLITUDE)
        self.posicao = self._base + lado


class CobraProjetil(MovimentoSerpente, ProjetilDoHeroi):
    IMAGEM = "sprites/cobra.png"
    PASTA_SPRITE = "cobra"
    ALTURA = 22
    DURACAO = 1.6


class ProjetilDaMateria(ProjetilInimigo):
    """Símbolo da matéria lançado pelo chefe ("dx" no Cálculo, "*p" em ED...)."""

    DURACAO = 4.5
    _imagens = {}

    def __init__(self, posicao, velocidade, dano, simbolo, cor, raio=12):
        super().__init__(posicao, velocidade, dano, raio)
        self.simbolo = simbolo
        self.cor = tuple(cor)

    @classmethod
    def imagem_do_simbolo(cls, simbolo, cor, raio):
        """Bolinha escura com borda na cor da matéria e o símbolo no meio (guardada em cache)."""
        chave = (simbolo, tuple(cor), raio)
        if chave not in cls._imagens:
            texto = Recursos.fonte(max(10, raio)).render(simbolo, True, cor)
            largura = max(raio * 2, texto.get_width() + 10)
            imagem = pygame.Surface((largura + 4, raio * 2 + 4), pygame.SRCALPHA)
            caixa = imagem.get_rect().inflate(-4, -4)
            pygame.draw.rect(imagem, (24, 18, 34), caixa, border_radius=raio)
            pygame.draw.rect(imagem, cor, caixa, 2, border_radius=raio)
            imagem.blit(texto, texto.get_rect(center=caixa.center))
            cls._imagens[chave] = imagem
        return cls._imagens[chave]

    def desenhar(self, tela, camera):
        imagem = self.imagem_do_simbolo(self.simbolo, self.cor, round(self.raio))
        tela.blit(imagem, imagem.get_rect(center=camera.para_tela(self.posicao)))


class TiroChatGPT(ProjetilDoHeroi):
    """Rajada de energia do mascote, com cauda. Quando alucinado, é rosa e com '?'."""

    DURACAO = 1.4
    ALTURA = 22
    PASTA_SPRITE = "tiro_chatgpt"
    PASTA_ALUCINADO = "tiro_chatgpt_alucinado"

    def __init__(self, posicao, velocidade, dano, alucinado=False):
        super().__init__(posicao, velocidade, dano, raio=8)
        self.alucinado = alucinado
        if alucinado and Recursos.animacoes(self.PASTA_ALUCINADO):
            self.animador = Animador(Recursos.animacoes(self.PASTA_ALUCINADO))

    def desenhar(self, tela, camera):
        c = camera.para_tela(self.posicao)
        if "mover" in self.animador.animacoes:
            super().desenhar(tela, camera)
        else:                                   # sem a arte: bolinha simples
            cor = (255, 110, 200) if self.alucinado else (120, 240, 200)
            pygame.draw.circle(tela, (*cor, 255), (round(c.x), round(c.y)), 8)
            pygame.draw.circle(tela, (255, 255, 255), (round(c.x), round(c.y)), 4)
        if self.alucinado:
            marca = Recursos.fonte(14).render("?", True, (255, 255, 255))
            tela.blit(marca, marca.get_rect(center=(round(c.x), round(c.y - 16))))


class EstrelaGemini(ProjetilDivisivel):
    IMAGEM = "sprites/estrela_gemini.png"
    ALTURA = 26
    DURACAO = 1.8

    def angulo_desenho(self):
        return self.tempo * 540


class PequiArremessado(ProjetilDoHeroi):
    """Pequi que estoura no primeiro inimigo, espalhando espinhos em volta (Pequi Explosivo)."""

    IMAGEM = "icones/pequi.png"
    ALTURA = 24
    DURACAO = 1.4

    def __init__(self, posicao, velocidade, dano, raio_explosao):
        super().__init__(posicao, velocidade, dano, perfuracao=1, raio=12)
        self.raio_explosao = raio_explosao

    def angulo_desenho(self):
        return self.tempo * 360

    def ao_acertar(self, inimigo, jogo):
        from jogo.efeitos import EstouroDePequi
        estouro = EstouroDePequi(self.posicao, self.raio_explosao, self.dano * 0.8, excluir=inimigo)
        estouro.aura = self.aura
        jogo.adicionar(estouro)


class ControleRicochete(ProjetilDoHeroi):
    """Controle do Gamer: ao acertar, ricocheteia para o inimigo mais perto que ainda não levou."""

    IMAGEM = "sprites/controle.png"
    ALTURA = 22
    DURACAO = 1.6
    ALCANCE_RICOCHETE = 320

    def __init__(self, posicao, velocidade, dano, ricochetes=1):
        super().__init__(posicao, velocidade, dano, perfuracao=1, raio=12)
        self.ricochetes = ricochetes

    def angulo_desenho(self):
        return self.tempo * 720

    def ao_acertar(self, inimigo, jogo):
        if self.ricochetes <= 0:
            return
        candidatos = [e for e in jogo.inimigos_proximos(inimigo.posicao, self.ALCANCE_RICOCHETE)
                      if e is not inimigo and e not in self.atingidos]
        if not candidatos:
            return
        proximo = min(candidatos, key=lambda e: e.posicao.distance_squared_to(inimigo.posicao))
        rumo = proximo.posicao - self.posicao
        if rumo.length_squared() > 0:
            self.velocidade = rumo.normalize() * self.velocidade.length()
        self.ricochetes -= 1
        self.perfuracao += 1         # o acerto que ricocheteia não gasta o controle
        self.tempo = 0.0
