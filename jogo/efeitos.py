"""Efeitos visuais de curta duração: números de dano, explosões, raios."""
import math
from abc import ABC

import pygame

from jogo.config import Cor
from jogo.nucleo.colisao import Colisao
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.entidade import Entidade
from jogo.nucleo.recursos import Recursos


class Efeito(Entidade, ABC):
    grupo = "efeito"
    camada = 3

    def __init__(self, posicao, duracao, raio=0):
        super().__init__(posicao, raio)
        self.duracao = duracao
        self.tempo = 0.0

    def atualizar(self, dt, jogo):
        self.tempo += dt
        self.ao_atualizar(dt, jogo)
        if self.tempo >= self.duracao:
            self.remover()

    def ao_atualizar(self, dt, jogo):
        """Gancho para efeitos que interagem com o jogo enquanto duram."""

    @property
    def fracao(self):
        return min(1.0, self.tempo / self.duracao) if self.duracao > 0 else 1.0


class EfeitoAnimado(Efeito):
    """Efeito que toca uma vez a tira assets/sprites/<PASTA_SPRITE>/explodir-<n>.png, do começo ao fim.

    Sem a arte, a subclasse desenha a versão simples (formas geométricas) em `desenhar_simples`.
    """

    PASTA_SPRITE = None
    ANIMACAO = "explodir"

    def quadro(self, altura):
        """Quadro da vez já na altura pedida, ou None se a arte não existe."""
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get(self.ANIMACAO) if self.PASTA_SPRITE else None
        if animacao is None:
            return None
        quadros = animacao.quadros
        return Recursos.na_altura(quadros[min(len(quadros) - 1, int(self.fracao * len(quadros)))], max(8, int(altura)))

    def desenhar_simples(self, tela, camera):
        """Desenho usado quando a arte não está disponível."""

    def altura_do_quadro(self):
        return self.raio * 2

    def desenhar(self, tela, camera):
        imagem = self.quadro(self.altura_do_quadro())
        if imagem is None:
            self.desenhar_simples(tela, camera)
            return
        if self.aura is not None:
            imagem = Recursos.suprema(imagem, self.aura)
        c = camera.para_tela(self.posicao)
        tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))


class TextoFlutuante(Efeito):
    def __init__(self, texto, posicao, cor=Cor.DANO, tamanho=16, duracao=0.7, subida=36):
        super().__init__(posicao, duracao)
        self.subida = subida
        fonte = Recursos.fonte(tamanho)
        frente = fonte.render(texto, True, cor)
        contorno = fonte.render(texto, True, Cor.BORDA_ESCURA)
        self.imagem = pygame.Surface((frente.get_width() + 2, frente.get_height() + 2), pygame.SRCALPHA)
        for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
            self.imagem.blit(contorno, (dx, dy))
        self.imagem.blit(frente, (1, 1))

    def desenhar(self, tela, camera):
        p = camera.para_tela(self.posicao)
        p.y -= self.subida * self.fracao
        alfa = 255 if self.fracao < 0.6 else int(255 * (1 - self.fracao) / 0.4)
        self.imagem.set_alpha(alfa)
        tela.blit(self.imagem, self.imagem.get_rect(center=(round(p.x), round(p.y))))


class NumeroDeDano(TextoFlutuante):
    """O número de dano: salta para cima, cai com gravidade e se apaga. O crítico sai maior, amarelo e com "!"."""

    SALTO = 150                   # px/s para cima no começo
    GRAVIDADE = 520               # px/s² puxando para baixo
    COR_CRITICO = (255, 225, 60)

    def __init__(self, dano, posicao, critico=False, forte=False, lado=0.0):
        if critico:
            super().__init__(f"{dano}!", posicao, self.COR_CRITICO, 28, duracao=0.75, subida=0)
        else:
            super().__init__(str(dano), posicao, Cor.DANO_FORTE if forte else Cor.DANO, 22 if forte else 16,
                             duracao=0.6, subida=0)
        self.lado = lado          # px/s para o lado, para os números não caírem empilhados

    @property
    def deslocamento(self):
        t = self.tempo
        return pygame.Vector2(self.lado * t, -self.SALTO * t + self.GRAVIDADE * t * t / 2)

    def desenhar(self, tela, camera):
        p = camera.para_tela(self.posicao) + self.deslocamento
        alfa = 255 if self.fracao < 0.6 else int(255 * (1 - self.fracao) / 0.4)
        self.imagem.set_alpha(alfa)
        tela.blit(self.imagem, self.imagem.get_rect(center=(round(p.x), round(p.y))))


class CorpoCaindo(Efeito):
    """O inimigo que acabou de morrer: um quadro de silhueta branca, depois a imagem dele apagando enquanto
    escorrega para trás (para onde o golpe empurrou), achata um pouco e solta poeira. É só desenho: o inimigo já
    saiu do jogo."""

    camada = 1
    OPACIDADE = 0.75
    QUADRO_BRANCO = 1 / 30        # o primeiro instante: a silhueta acende
    ACHATAR = (1.15, 0.85)        # largura e altura no fim
    _cores = {}                   # cor média de cada imagem, para a poeira

    def __init__(self, imagem, posicao, direcao, espelhar=False, duracao=0.3, deslize=35, tremida=0.0,
                 particulas=4, rng=None):
        super().__init__(pygame.Vector2(posicao), duracao)
        self.imagem = imagem
        self.direcao = pygame.Vector2(direcao)
        if self.direcao.length_squared() > 0:
            self.direcao.normalize_ip()
        self.espelhar = espelhar
        self.deslize = deslize
        self.tremida = tremida
        cor = self.cor_media(imagem)
        sorteio = rng.uniform if rng is not None else (lambda a, b: (a + b) / 2)
        self.poeira = [(pygame.Vector2(sorteio(-1, 1), sorteio(-1.2, -0.2)) * sorteio(40, 110), sorteio(2, 4), cor)
                       for _ in range(particulas)]

    @classmethod
    def cor_media(cls, imagem):
        chave = id(imagem)
        if chave not in cls._cores:
            r, g, b, _ = pygame.transform.average_color(imagem)
            cls._cores[chave] = (r, g, b)
        return cls._cores[chave]

    def desenhar(self, tela, camera):
        f = self.fracao
        posicao = self.posicao + self.direcao * self.deslize * f * f            # escorrega acelerando
        if self.tremida:
            posicao += (math.sin(self.tempo * 90) * self.tremida, 0)
        escala = (1 + (self.ACHATAR[0] - 1) * f, 1 + (self.ACHATAR[1] - 1) * f)
        branco = self.tempo < self.QUADRO_BRANCO
        alfa = 255 if branco else int(255 * self.OPACIDADE * (1 - f))
        desenhar_sprite(tela, camera, self.imagem, posicao, espelhar=self.espelhar, piscar=branco, escala=escala,
                        sombra=False, alfa=alfa)
        base = camera.para_tela(self.posicao)
        for velocidade, raio, cor in self.poeira:
            ponto = base + velocidade * self.tempo + pygame.Vector2(0, 160 * self.tempo * self.tempo)
            pygame.draw.circle(tela, cor, (round(ponto.x), round(ponto.y)), max(1, round(raio * (1 - f))))


class FaiscaExplosao(Efeito):
    """Explosão da Pilha AA: fere o herói uma vez se ele estiver perto."""

    def __init__(self, posicao, raio=70, dano=10):
        super().__init__(posicao, 0.35, raio)
        self.dano = dano
        self._feriu = False

    def ao_atualizar(self, dt, jogo):
        if not self._feriu:
            self._feriu = True
            if Colisao.circulos_colidem(self, jogo.jogador):
                jogo.ferir_jogador(self.dano)

    def desenhar(self, tela, camera):
        lado = int(self.raio * 2.4)
        sup = pygame.Surface((lado, lado), pygame.SRCALPHA)
        centro = pygame.Vector2(lado / 2, lado / 2)
        r = self.raio * (0.4 + 0.6 * self.fracao)
        alfa = int(255 * (1 - self.fracao))
        pygame.draw.circle(sup, (255, 220, 80, alfa // 2), centro, int(r))
        pygame.draw.circle(sup, (255, 255, 200, alfa), centro, int(r), 3)
        for i in range(8):
            direcao = pygame.Vector2(1, 0).rotate(i * 45 + self.fracao * 60)
            pygame.draw.line(sup, (255, 240, 120, alfa), centro + direcao * r * 0.5, centro + direcao * r * 1.15, 3)
        c = camera.para_tela(self.posicao)
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class FaiscaDeImpacto(EfeitoAnimado):
    """A faísca do golpe acertando, na cor da classe (por enquanto a do Otaku)."""

    PASTA_SPRITE = "faisca_otaku"
    DURACAO = 0.18

    def __init__(self, posicao):
        super().__init__(pygame.Vector2(posicao), self.DURACAO, 32)

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (255, 230, 245), (round(c.x), round(c.y)), max(2, round(10 * (1 - self.fracao))))


class SeloDeImobilizar(Efeito):
    """O selo roxo de Imobilizar Pessoa preso ao inimigo enquanto ele está imobilizado."""

    PASTA_SPRITE = "selo_imobilizar"
    camada = 1
    COR = (170, 90, 255)

    def __init__(self, alvo, duracao):
        super().__init__(pygame.Vector2(alvo.posicao), duracao, alvo.raio)
        self.alvo = alvo

    def ao_atualizar(self, dt, jogo):
        if not self.alvo.ativo:
            self.remover()
            return
        self.posicao = pygame.Vector2(self.alvo.posicao)

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get("girar")
        largura = max(40, self.alvo.raio * 3)
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 10) % len(quadros)]
            imagem = pygame.transform.smoothscale(imagem, (largura, round(largura * imagem.get_height() / imagem.get_width())))
            c = camera.para_tela(self.posicao + (0, self.alvo.raio * 0.8))
            tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))
            return
        c = camera.para_tela(self.posicao + (0, self.alvo.raio * 0.8))
        caixa = pygame.Rect(0, 0, largura, largura // 3)
        caixa.center = (round(c.x), round(c.y))
        pygame.draw.ellipse(tela, self.COR, caixa, 3)


class AuraDaRodadaExtra(Efeito):
    """A Rodada Extra do Mestre: dados mágicos girando em volta dele enquanto as armas não esperam."""

    PASTA_SPRITE = "aura_rodada_extra"
    camada = 1
    COR = (170, 90, 255)

    def __init__(self, dono, duracao):
        super().__init__(pygame.Vector2(dono.posicao), duracao, 70)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def desenhar(self, tela, camera):
        alfa = round(200 * min(1.0, self.tempo / 0.2, (self.duracao - self.tempo) / 0.3))   # deixa ver o aluno
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get("girar")
        c = camera.para_tela(self.posicao + (0, 12))
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 12) % len(quadros)].copy()
            imagem.set_alpha(max(0, alfa))
            tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))
            return
        for i in range(6):
            p = c + pygame.Vector2(self.raio, 0).rotate(self.tempo * 240 + i * 60)
            pygame.draw.circle(tela, self.COR, (round(p.x), round(p.y)), 7)


class OndaDoPlantao(EfeitoAnimado):
    """Plantão de Dúvidas: a cura do Monitor sai num anel vermelho e branco que fere quem está em volta."""

    PASTA_SPRITE = "onda_do_plantao"
    camada = 1
    DURACAO = 0.35
    COR = (225, 50, 60)

    def __init__(self, dono, raio):
        super().__init__(pygame.Vector2(dono.posicao), self.DURACAO, raio)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def altura_do_quadro(self):
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get(self.ANIMACAO)
        if animacao is None:
            return self.raio
        primeiro = animacao.quadros[0]
        return self.raio * 2 * primeiro.get_height() / primeiro.get_width()

    PES = 30                      # do centro do aluno até os pés: o anel é no chão

    def desenhar(self, tela, camera):
        imagem = self.quadro(self.altura_do_quadro())
        if imagem is None:
            self.desenhar_simples(tela, camera)
            return
        pes = camera.para_tela(self.posicao + (0, self.PES))
        tela.blit(imagem, imagem.get_rect(center=(round(pes.x), round(pes.y))))

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao + (0, self.PES))
        raio = max(4, round(self.raio * (0.4 + 0.6 * self.fracao)))
        pygame.draw.ellipse(tela, self.COR, pygame.Rect(0, 0, raio * 2, raio).move(round(c.x - raio), round(c.y - raio / 2)), 4)


class AuraQueFere(Efeito):
    """Uma área presa ao aluno que fere quem está dentro, cada inimigo uma vez a cada INTERVALO_POR_INIMIGO
    segundos, enquanto dura (as asas da Revisão, o anel do LEVEL UP!, a descarga do Modo Turbo). Quem herda diz o
    que acontece depois de cada golpe (`ao_ferir`) e como se desenha."""

    camada = 1
    INTERVALO_POR_INIMIGO = 0.5

    def __init__(self, dono, raio, dano, duracao):
        super().__init__(pygame.Vector2(dono.posicao), duracao, raio)
        self.dono = dono
        self.dano = dano
        self._feridos = {}

    def esta_visivel(self, camera):
        return True

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)
        for inimigo in list(self._feridos):
            self._feridos[inimigo] -= dt
            if self._feridos[inimigo] <= 0:
                del self._feridos[inimigo]
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            if inimigo in self._feridos:
                continue
            self._feridos[inimigo] = self.INTERVALO_POR_INIMIGO
            jogo.causar_dano(inimigo, self.dano, inimigo.posicao - self.posicao)
            self.ao_ferir(inimigo, jogo)

    def ao_ferir(self, inimigo, jogo):
        """Gancho: o que acontece depois de cada golpe."""

    @property
    def alfa(self):
        return round(230 * max(0.0, min(1.0, self.tempo / 0.2, (self.duracao - self.tempo) / 0.3)))

    def desenhar_quadro(self, tela, camera, pasta, animacao, quadros_por_segundo, largura, deslocamento=(0, 0)):
        """Desenha a arte em laço com a largura dada (True) ou devolve False se ela não existe."""
        tira = Recursos.animacoes(pasta).get(animacao)
        if tira is None:
            return False
        quadros = tira.quadros
        imagem = quadros[int(self.tempo * quadros_por_segundo) % len(quadros)]
        imagem = pygame.transform.smoothscale(imagem, (round(largura), round(largura * imagem.get_height() / imagem.get_width())))
        imagem.set_alpha(self.alfa)
        c = camera.para_tela(self.posicao + deslocamento)
        tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))
        return True

    def desenhar_circulo(self, tela, camera, cor):
        c = camera.para_tela(self.posicao)
        sup = pygame.Surface((self.raio * 2 + 6, self.raio * 2 + 6), pygame.SRCALPHA)
        meio = (self.raio + 3, self.raio + 3)
        pygame.draw.circle(sup, (*cor, self.alfa // 5), meio, self.raio)
        pygame.draw.circle(sup, (*cor, self.alfa), meio, self.raio, 3)
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class AnelDeLevelUp(AuraQueFere):
    """LEVEL UP! do Gamer: um anel elétrico em volta dele por 5 s que fere quem encosta."""

    INTERVALO_POR_INIMIGO = 0.5
    COR = (90, 170, 255)

    def desenhar(self, tela, camera):
        if not self.desenhar_quadro(tela, camera, "anel_level_up", "girar", 14, self.raio * 2, (0, 12)):
            self.desenhar_circulo(tela, camera, self.COR)


class DescargaTurbo(AuraQueFere):
    """A descarga que abre o Modo Turbo do Gamer: fere em volta duas vezes no pouco mais de 1 s que dura."""

    INTERVALO_POR_INIMIGO = 40 / 60
    RAIO = 140
    DURACAO = 70 / 60
    COR = (120, 200, 255)

    def __init__(self, dono, dano):
        super().__init__(dono, self.RAIO, dano, self.DURACAO)

    def desenhar(self, tela, camera):
        if not self.desenhar_quadro(tela, camera, "descarga_turbo", "explodir", 10, self.raio * 2.2):
            self.desenhar_circulo(tela, camera, self.COR)


class ChoqueDaPilha(EfeitoAnimado):
    """O choque da pilha do Gamer, em volta de onde ela foi pega."""

    PASTA_SPRITE = "choque_da_pilha"
    DURACAO = 0.4

    def __init__(self, posicao, raio):
        super().__init__(pygame.Vector2(posicao), self.DURACAO, raio)

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (255, 230, 90), (round(c.x), round(c.y)), max(4, round(self.raio * self.fracao)), 3)


class FaiscaDoTeclado(FaiscaDeImpacto):
    """A faísca verde-terminal da tecla do Programador acertando."""

    PASTA_SPRITE = "faisca_programador"


class FaiscaDoDado(FaiscaDeImpacto):
    """A faísca roxa do dado do Mestre acertando."""

    PASTA_SPRITE = "faisca_mestre"


class FaiscaDaCaneta(FaiscaDeImpacto):
    """A faísca vermelha do visto da Caneta acertando."""

    PASTA_SPRITE = "faisca_monitor"


class FaiscaDoControle(FaiscaDeImpacto):
    """A faísca azul-RGB dos botões do Controle do Gamer acertando."""

    PASTA_SPRITE = "faisca_gamer"


class FaiscaDoMapa(FaiscaDeImpacto):
    """A faísca amarela do alfinete do Mapa do Campus acertando."""

    PASTA_SPRITE = "faisca_calouro"


class FaiscaDoFusca(FaiscaDeImpacto):
    """A faísca azul do Fusca Azul atropelando."""

    PASTA_SPRITE = "faisca_carona"


class OndaDaBuzina(EfeitoAnimado):
    """Buzina do Cara da Carona: a onda sonora que se abre em volta dele, do tamanho da área."""

    PASTA_SPRITE = "onda_da_buzina"
    camada = 1
    DURACAO = 0.45
    COR = (90, 170, 255)

    def __init__(self, dono, raio):
        super().__init__(pygame.Vector2(dono.posicao), self.DURACAO, raio)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        raio = max(4, int(self.raio * (0.25 + 0.75 * self.fracao)))
        pygame.draw.circle(tela, self.COR, (round(c.x), round(c.y)), raio, 4)


class AbordagemDaLotacao(OndaDoPlantao):
    """Lotação do Cara da Carona: um carona desce do fusca e a turma colada cai de uma vez (anel dourado no chão,
    nos pés do aluno, como o do Plantão)."""

    PASTA_SPRITE = "abordagem_lotacao"
    DURACAO = 0.4
    COR = (250, 210, 60)


class ClaraoDoCodigo(EfeitoAnimado):
    """O clarão na saída de cada tiro da Virada de Noite."""

    PASTA_SPRITE = "clarao_virada"
    DURACAO = 0.07

    def __init__(self, posicao):
        super().__init__(pygame.Vector2(posicao), self.DURACAO, 20)


class PulsoDeCura(EfeitoAnimado):
    """O anel de cura que se abre no chão em volta do aluno (Omae wa Mou Shindeiru), do tamanho do alcance."""

    PASTA_SPRITE = "pulso_otaku"
    camada = 0
    DURACAO = 0.5

    def __init__(self, dono, raio):
        super().__init__(pygame.Vector2(dono.posicao), self.DURACAO, raio)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def altura_do_quadro(self):
        """O anel tem a largura do alcance (2 x raio); a altura segue a proporção da arte."""
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get(self.ANIMACAO)
        if animacao is None:
            return self.raio
        primeiro = animacao.quadros[0]
        return self.raio * 2 * primeiro.get_height() / primeiro.get_width()

    ACHATAMENTO = 0.17            # meia altura do anel no chão, como fração da largura (a base da arte é a borda dele)
    PES = 30                      # do centro do aluno até os pés

    def desenhar(self, tela, camera):
        """O anel fica no chão, em volta dos pés do aluno (as luzes sobem acima dele), e não na altura do corpo."""
        imagem = self.quadro(self.altura_do_quadro())
        if imagem is None:
            self.desenhar_simples(tela, camera)
            return
        pes = camera.para_tela(self.posicao + (0, self.PES))
        base = pes.y + imagem.get_width() * self.ACHATAMENTO
        tela.blit(imagem, imagem.get_rect(midbottom=(round(pes.x), round(base))))

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        pygame.draw.ellipse(tela, (255, 120, 210), pygame.Rect(0, 0, self.raio * 2, self.raio).move(
            round(c.x - self.raio), round(c.y - self.raio / 2)), 3)


class MiraDoDestino(EfeitoAnimado):
    """A mira violeta que se fecha sobre o inimigo que cai na hora (Omae wa Mou Shindeiru) e o corta em rosa."""

    PASTA_SPRITE = "mira_otaku"
    DURACAO = 0.35

    def __init__(self, posicao):
        super().__init__(pygame.Vector2(posicao) - (0, 16), self.DURACAO, 32)

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (140, 60, 210), (round(c.x), round(c.y)), 16, 3)


class EntradaDoEspecial(Efeito):
    """O pop-up de todo especial, no estilo chuunibyou: um painel escuro inclinado entra rasgando pela esquerda, com
    um círculo mágico girando atrás da arte da classe (a cabeça escapa por cima do painel) e o nome do especial
    inclinado, com brilho e um "!". Ocupa só um canto da tela e some sozinho; desenhado sem câmera."""

    camada = 6
    DURACAO = 1.25
    ENTRAR, SAIR = 0.16, 0.95          # segundos: termina de entrar / começa a sair
    ALTURA_DA_ARTE = 230
    LARGURA_DO_PAINEL, ALTURA_DO_PAINEL = 430, 140
    INCLINACAO = 46                    # px que o painel avança no topo em relação à base
    BASE_NA_TELA = 0.66                # base do painel (fração da altura da tela)

    def __init__(self, dono, nome):
        super().__init__(pygame.Vector2(dono.posicao), self.DURACAO)
        self.arte = dono.ARTE_DO_ESPECIAL or dono.RETRATO
        self.nome = nome
        self.cor = dono.COR

    def esta_visivel(self, camera):
        return True

    def desenho_da_arte(self):
        return Recursos.imagem(self.arte, self.ALTURA_DA_ARTE) if self.arte else None

    def desenhar(self, tela, camera):
        t = self.tempo
        entra = 1 - (1 - min(1.0, t / self.ENTRAR)) ** 3                       # entra rápido e freia
        sai = max(0.0, (t - self.SAIR) / (self.DURACAO - self.SAIR)) ** 2
        forca = max(0.0, 1 - sai)
        x = round(-self.LARGURA_DO_PAINEL + (self.LARGURA_DO_PAINEL - 20) * entra - 300 * sai)
        base = round(tela.get_height() * self.BASE_NA_TELA)
        topo = base - self.ALTURA_DO_PAINEL
        self._desenhar_circulo(tela, (x + 150, topo - 6), forca)
        self._desenhar_painel(tela, x, topo, base, forca)
        arte = self.desenho_da_arte()
        if arte is not None:
            tela.blit(arte, arte.get_rect(bottomleft=(x + 40, base - 4)))
        self._desenhar_nome(tela, (x + 262, topo + 22), forca)

    def _desenhar_painel(self, tela, x, topo, base, forca):
        """Paralelogramo escuro com borda dupla na cor da classe e riscos de velocidade."""
        largura, inclina = self.LARGURA_DO_PAINEL, self.INCLINACAO
        cantos = [(x, base), (x + inclina, topo), (x + largura + inclina, topo), (x + largura, base)]
        sup = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(sup, (14, 6, 22, round(225 * forca)), cantos)
        for k in range(5):                                       # riscos de velocidade dentro do painel
            y = topo + 18 + k * 26
            comeco = x + inclina * (base - y) / self.ALTURA_DO_PAINEL
            pygame.draw.line(sup, (*self.cor, round(60 * forca)), (comeco + 20 + k * 37, y),
                             (comeco + 150 + k * 37, y), 2)
        pygame.draw.polygon(sup, (*self.cor, round(255 * forca)), cantos, 4)
        externos = [(cx + dx, cy + dy) for (cx, cy), (dx, dy) in zip(cantos, ((-8, 8), (-6, -8), (8, -8), (8, 8)))]
        pygame.draw.polygon(sup, (255, 255, 255, round(170 * forca)), externos, 2)
        tela.blit(sup, (0, 0))

    def _desenhar_circulo(self, tela, centro, forca):
        """Círculo mágico na cor da classe, girando atrás da arte."""
        raio = 150
        sup = pygame.Surface((raio * 2 + 8, raio * 2 + 8), pygame.SRCALPHA)
        meio = pygame.Vector2(raio + 4, raio + 4)
        alfa = round(235 * forca)
        giro = self.tempo * 90
        pygame.draw.circle(sup, (*self.cor, alfa // 4), meio, raio)
        pygame.draw.circle(sup, (*self.cor, alfa), meio, raio, 4)
        pygame.draw.circle(sup, (*self.cor, alfa), meio, raio - 16, 2)
        pygame.draw.circle(sup, (255, 255, 255, alfa // 2), meio, raio * 0.45, 2)
        pontas = [meio + pygame.Vector2(raio - 16, 0).rotate(giro + k * 72) for k in range(5)]
        for k in range(5):                                       # estrela riscada de uma ponta à segunda seguinte
            pygame.draw.line(sup, (*self.cor, alfa), pontas[k], pontas[(k + 2) % 5], 2)
        for k in range(24):                                      # marquinhas na borda
            rumo = pygame.Vector2(1, 0).rotate(-giro * 1.5 + k * 15)
            pygame.draw.line(sup, (*self.cor, alfa), meio + rumo * (raio - 12), meio + rumo * (raio - 4), 2)
        tela.blit(sup, sup.get_rect(center=centro))

    def _desenhar_nome(self, tela, ponto, forca):
        """O nome do especial inclinado, branco com brilho na cor da classe, e um "!" afiado."""
        fonte = Recursos.fonte(38)
        texto = self.nome.upper()
        largura = fonte.size(texto)[0] + 40
        sup = pygame.Surface((largura + 20, 70), pygame.SRCALPHA)
        brilho = fonte.render(texto, True, self.cor)
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
            sup.blit(brilho, (10 + dx, 12 + dy))
        sup.blit(fonte.render(texto, True, (255, 255, 255)), (10, 12))
        marca = Recursos.fonte(50).render("!", True, self.cor)
        sup.blit(marca, (largura - 14, 4))
        pygame.draw.line(sup, (*self.cor, 255), (6, 58), (largura, 58), 3)        # risco embaixo do nome
        sup = pygame.transform.rotate(sup, 8)
        sup.set_alpha(round(255 * forca))
        tela.blit(sup, ponto)


class EstouroDeSpoiler(EfeitoAnimado):
    """O spoiler do Otaku: um balão violeta com "!" que estoura no inimigo e o fere uma vez. Se matar, chama
    `ao_eliminar` (o Spoiler adianta o especial)."""

    PASTA_SPRITE = "spoiler"
    camada = 3
    DURACAO = 0.4
    RAIO = 34
    COR = (150, 60, 200)

    def __init__(self, alvo, dano, ao_eliminar=None):
        super().__init__(pygame.Vector2(alvo.posicao), self.DURACAO, self.RAIO)
        self.alvo = alvo
        self.dano = dano
        self.ao_eliminar = ao_eliminar
        self._feriu = False

    def ao_atualizar(self, dt, jogo):
        if self._feriu:
            return
        self._feriu = True
        if self.alvo.ativo and jogo.causar_dano(self.alvo, self.dano) and self.ao_eliminar is not None:
            self.ao_eliminar()

    def altura_do_quadro(self):
        return 84

    def desenhar_simples(self, tela, camera):
        centro = camera.para_tela(self.posicao)
        f = self.fracao
        raio = round(self.RAIO * (0.4 + 0.6 * f))
        sup = pygame.Surface((raio * 2 + 8, raio * 2 + 8), pygame.SRCALPHA)
        meio = (raio + 4, raio + 4)
        alfa = round(230 * (1 - f))
        pygame.draw.circle(sup, (40, 10, 60, alfa // 2), meio, raio)
        pygame.draw.circle(sup, (*self.COR, alfa), meio, raio, 4)
        for i in range(6):                                 # raios curtos saindo do estouro
            rumo = pygame.Vector2(1, 0).rotate(i * 60 + 30 * f)
            pygame.draw.line(sup, (230, 190, 255, alfa), meio + rumo * raio * 0.5, meio + rumo * raio, 3)
        tela.blit(sup, sup.get_rect(center=(round(centro.x), round(centro.y))))
        marca = Recursos.fonte(18).render("!", True, (240, 210, 255))
        marca.set_alpha(alfa)
        tela.blit(marca, marca.get_rect(center=(round(centro.x), round(centro.y))))


class GolpeClaude(EfeitoAnimado):
    """Golpe do Claude: um risco laranja sai do mascote e estoura em estrela onde bateu."""

    PASTA_SPRITE = "golpe_claude"
    DURACAO = 0.5
    TEMPO_DO_RISCO = 0.35          # fração da duração em que o risco do mascote ao alvo aparece
    ALTURA_MINIMA = 130

    def __init__(self, posicao, raio, origem=None):
        super().__init__(posicao, self.DURACAO, raio)
        self.origem = pygame.Vector2(origem) if origem is not None else None

    def altura_do_quadro(self):
        return max(self.ALTURA_MINIMA, self.raio * 2.6)

    def _desenhar_risco(self, tela, camera):
        if self.origem is None or self.fracao >= self.TEMPO_DO_RISCO:
            return
        avanco = self.fracao / self.TEMPO_DO_RISCO
        inicio, fim = camera.para_tela(self.origem), camera.para_tela(self.posicao)
        cauda = inicio + (fim - inicio) * max(0.0, avanco * 1.6 - 0.6)
        ponta = inicio + (fim - inicio) * min(1.0, avanco * 1.6)
        if self.aura is not None:              # raciocínio profundo: risco mais grosso, com brilho
            pygame.draw.line(tela, self.aura, cauda, ponta, 15)
        pygame.draw.line(tela, (150, 60, 30), cauda, ponta, 9)
        pygame.draw.line(tela, (240, 130, 60), cauda, ponta, 6)
        pygame.draw.line(tela, (255, 236, 210), cauda, ponta, 2)

    def desenhar(self, tela, camera):
        self._desenhar_risco(tela, camera)
        super().desenhar(tela, camera)

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        r = self.raio * (0.5 + 0.7 * self.fracao)
        alfa = int(255 * (1 - self.fracao))
        lado = int(self.raio * 3)
        sup = pygame.Surface((lado, lado), pygame.SRCALPHA)
        meio = pygame.Vector2(lado / 2, lado / 2)
        pontas = []
        for i in range(8):
            distancia = r if i % 2 == 0 else r * 0.35
            pontas.append(meio + pygame.Vector2(distancia, 0).rotate(i * 45 + 22.5))
        pygame.draw.polygon(sup, (240, 130, 60, alfa), pontas)
        pygame.draw.circle(sup, (255, 230, 200, alfa), meio, int(r * 0.25))
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class EstouroDePequi(EfeitoAnimado):
    """Explosão de espinhos do Pequi: fere uma vez cada inimigo na área (menos o que já levou o pequi)."""

    PASTA_SPRITE = "estouro_pequi"

    def __init__(self, posicao, raio, dano, excluir=None):
        super().__init__(posicao, 0.4, raio)
        self.dano = dano
        self.excluir = excluir
        self._feriu = False

    def ao_atualizar(self, dt, jogo):
        if self._feriu:
            return
        self._feriu = True
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            if inimigo is not self.excluir:
                jogo.causar_dano(inimigo, self.dano, inimigo.posicao - self.posicao)

    def altura_do_quadro(self):
        return self.raio * 2.4

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        r = self.raio * (0.5 + 0.5 * self.fracao)
        alfa = int(230 * (1 - self.fracao))
        lado = int(self.raio * 2.4)
        sup = pygame.Surface((lado, lado), pygame.SRCALPHA)
        meio = pygame.Vector2(lado / 2, lado / 2)
        pygame.draw.circle(sup, (250, 200, 40, alfa // 3), meio, int(r))
        for i in range(12):
            direcao = pygame.Vector2(1, 0).rotate(i * 30 + 15 * self.fracao)
            pygame.draw.line(sup, (120, 170, 40, alfa), meio + direcao * r * 0.3, meio + direcao * r, 3)
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class OndaDoGrito(Efeito):
    """Anel que se abre em volta do herói no grito de guerra da Atlética."""

    camada = 1

    def __init__(self, dono, raio, duracao=0.45):
        super().__init__(dono.posicao, duracao)
        self.dono = dono
        self.raio_final = raio

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def desenhar(self, tela, camera):
        c = camera.para_tela(self.posicao)
        raio = max(4, int(self.raio_final * (0.25 + 0.75 * self.fracao)))
        alfa = int(200 * (1 - self.fracao))
        sup = pygame.Surface((raio * 2 + 8, raio * 2 + 8), pygame.SRCALPHA)
        meio = (raio + 4, raio + 4)
        pygame.draw.circle(sup, (255, 200, 60, alfa // 4), meio, raio)
        pygame.draw.circle(sup, (255, 230, 120, alfa), meio, raio, 4)
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class EstouroDoPrazo(EfeitoAnimado):
    """Deadline do Programador: o prazo estoura num anel vermelho de alarme em volta do aluno, do tamanho da área."""

    PASTA_SPRITE = "estouro_do_prazo"
    camada = 1
    COR = (255, 70, 60)

    def __init__(self, dono, raio, duracao=0.35):
        super().__init__(pygame.Vector2(dono.posicao), duracao, raio)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def altura_do_quadro(self):
        """O anel tem a largura da área (2 x raio); a altura segue a proporção da arte."""
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get(self.ANIMACAO)
        if animacao is None:
            return self.raio
        primeiro = animacao.quadros[0]
        return self.raio * 2 * primeiro.get_height() / primeiro.get_width()

    def desenhar_simples(self, tela, camera):
        c = camera.para_tela(self.posicao)
        raio = max(4, int(self.raio * (0.35 + 0.65 * self.fracao)))
        alfa = int(220 * (1 - self.fracao))
        sup = pygame.Surface((raio * 2 + 8, raio * 2 + 8), pygame.SRCALPHA)
        meio = (raio + 4, raio + 4)
        pygame.draw.circle(sup, (*self.COR, alfa // 3), meio, raio)
        pygame.draw.circle(sup, (255, 220, 200, alfa), meio, raio, 5)
        tela.blit(sup, sup.get_rect(center=(round(c.x), round(c.y))))


class AvisoDeFormacao(Efeito):
    """Setas piscando na borda da tela antes de um cerco ou de uma parede; no fim, chama a formação.

    `lados`: -1 esquerda, 1 direita, -2 em cima, 2 embaixo.
    """

    camada = 4

    def __init__(self, lados, duracao, ao_terminar):
        super().__init__(pygame.Vector2(), duracao)
        self.lados = tuple(lados)
        self.ao_terminar = ao_terminar

    def atualizar(self, dt, jogo):
        self.tempo += dt
        if self.tempo >= self.duracao:
            self.remover()
            self.ao_terminar()

    def esta_visivel(self, camera):
        return True

    def desenhar(self, tela, camera):
        if int(self.tempo * 8) % 2:
            return
        largura, altura = tela.get_size()
        for lado in self.lados:
            for i in (-1, 0, 1):
                if abs(lado) == 1:
                    x = 26 if lado < 0 else largura - 26
                    y = altura // 2 + i * 120
                    base = x - 16 * lado
                    pontos = [(x, y), (base, y - 18), (base, y + 18)]
                else:
                    y = 26 if lado < 0 else altura - 26
                    x = largura // 2 + i * 200
                    base = y - 16 * (1 if lado > 0 else -1)
                    pontos = [(x, y), (x - 18, base), (x + 18, base)]
                pygame.draw.polygon(tela, (235, 70, 60), pontos)
                pygame.draw.polygon(tela, Cor.BORDA_ESCURA, pontos, 3)
