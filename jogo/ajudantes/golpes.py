"""O que as armas do semestre põem na arena: o dado jogado, o arco da régua, as teclas da rajada do teclado, as estocadas da caneta, o
lightstick que vai e volta, os alfinetes do mapa e os elos da corrente do WhatsApp. Desenhados por código até a
arte própria ser aprovada."""
import math

import pygame

from jogo.ajudantes.ajudantes import Ajudante
from jogo.efeitos import Efeito, FaiscaDoDado, FaiscaDoTeclado, TextoFlutuante
from jogo.formas_supremas import AreaQueFere
from jogo.nucleo.colisao import Colisao
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.recursos import Recursos
from jogo.projeteis.projeteis import ProjetilDoHeroi


def mostrar(jogo, texto, posicao, cor, tamanho=18):
    jogo.adicionar(TextoFlutuante(texto, pygame.Vector2(posicao) - (0, 40), cor, tamanho, duracao=0.9))


def camada_transparente(tela):
    return pygame.Surface(tela.get_size(), pygame.SRCALPHA)


# ------------------------------------------------------------------ Dado de 20 Lados

class DadoArremessado(ProjetilDoHeroi):
    """Um d20 voando, com o número que saiu. Atravessa todo mundo (cada inimigo leva de novo só depois de um
    instante) e, a cada acerto, quica para outro lado, até 3 vezes."""

    DURACAO = 80 / 60
    LADO = 15
    INTERVALO_POR_INIMIGO = 20 / 60
    QUIQUES = 3

    def __init__(self, posicao, velocidade, dano, numero, raio=14, empurra=False, ao_acertar_inimigo=None):
        super().__init__(posicao, velocidade, dano, perfuracao=10 ** 6, raio=raio)
        self.numero = numero
        self.empurra = empurra
        self.ao_acertar_inimigo = ao_acertar_inimigo
        self.quiques = 0
        self._ultimo_golpe = {}               # inimigo -> quando levou o último golpe deste dado

    def verificar_colisao(self, jogo):
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            quando = self._ultimo_golpe.get(inimigo)
            if quando is not None and self.tempo - quando < self.INTERVALO_POR_INIMIGO:
                continue
            self._ultimo_golpe[inimigo] = self.tempo
            self.ferir(inimigo, jogo, empurrar=self.empurra)
            jogo.adicionar(FaiscaDoDado(inimigo.posicao))
            if self.ao_acertar_inimigo is not None:
                self.ao_acertar_inimigo(inimigo, jogo)
            if self.quiques < self.QUIQUES:
                self.quiques += 1
                self.velocidade = self.velocidade.rotate(jogo.rng.uniform(100, 260))

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("dado_mestre").get("girar")
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 14) % len(quadros)]
            imagem = Recursos.na_altura(imagem, round(imagem.get_height() * self.raio / 14))
            desenhar_sprite(tela, camera, imagem, self.posicao, sombra=False, aura=self.aura)
        else:
            centro = camera.para_tela(self.posicao)
            giro = self.tempo * 720
            lado = self.LADO * self.raio / 14
            pontos = [centro + pygame.Vector2(lado, 0).rotate(giro + 60 * i) for i in range(6)]
            pygame.draw.polygon(tela, (150, 80, 230), pontos)
            pygame.draw.polygon(tela, (30, 20, 30), pontos, 2)
        centro = camera.para_tela(self.posicao)
        cor = (255, 214, 90) if self.numero == 20 else (255, 255, 255)
        texto = Recursos.fonte(14).render(str(self.numero), True, cor)
        sombra = Recursos.fonte(14).render(str(self.numero), True, (20, 10, 30))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            tela.blit(sombra, sombra.get_rect(center=(round(centro.x) + dx, round(centro.y) + dy)))
        tela.blit(texto, texto.get_rect(center=(round(centro.x), round(centro.y))))


# ------------------------------------------------------------------ golpes em arco (Régua, Teclado Mecânico)

def no_arco(inimigo, origem, direcao, alcance, abertura):
    """Se o inimigo está no arco de `abertura` graus à frente de `direcao`, até `alcance`."""
    falta = inimigo.posicao - origem
    if falta.length() > alcance + inimigo.raio:
        return False
    if falta.length_squared() < 1:
        return True
    desvio = (direcao.angle_to(falta) + 180) % 360 - 180      # ângulo entre a mira e o inimigo, de -180 a 180
    return abs(desvio) <= abertura / 2


AVANCO_DO_GOLPE = 40          # os golpes corpo a corpo nascem esta distância à frente do corpo, não colados nele


class ArcoDaRegua(Ajudante):
    """Um golpe que varre um arco na frente do aluno: fere quem estiver nele uma vez e some. O arco nasce
    AVANCO_DO_GOLPE à frente do corpo e vai até o alcance, como uma foice."""

    camada = 3
    DURACAO = 0.18
    COR_DO_ARCO = (250, 230, 120)
    MIOLO = 0.35                  # o desenho é uma faixa curva: começa nesta fração do alcance

    def __init__(self, dono, direcao, alcance, abertura, dano):
        super().__init__(dono.posicao, alcance)
        self.dono = dono
        self.direcao = pygame.Vector2(direcao)
        self.alcance = alcance
        self.abertura = abertura
        self.dano = dano
        self.tempo = 0.0
        self._ja_feriu = False

    def esta_visivel(self, camera):
        return True

    @property
    def centro(self):
        """De onde o arco sai: um pouco à frente do aluno, na direção do golpe."""
        return self.dono.posicao + self.direcao * AVANCO_DO_GOLPE

    def atualizar(self, dt, jogo):
        self.tempo += dt
        self.posicao = self.centro
        if not self._ja_feriu:
            self._ja_feriu = True
            for inimigo in jogo.inimigos_proximos(self.posicao, self.alcance):
                if no_arco(inimigo, self.posicao, self.direcao, self.alcance, self.abertura):
                    jogo.causar_dano(inimigo, self.dano, inimigo.posicao - self.posicao)
                    self.ao_ferir(inimigo, jogo)
        if self.tempo >= self.DURACAO:
            self.remover()

    def ao_ferir(self, inimigo, jogo):
        """Gancho: o que mais acontece com quem o golpe pegou."""

    def desenhar(self, tela, camera):
        centro = camera.para_tela(self.posicao)
        fracao = min(1.0, self.tempo / self.DURACAO)
        inicio = -self.abertura / 2
        varrido = inicio + self.abertura * fracao               # o golpe passa de um lado ao outro
        base = self.direcao.as_polar()[1]
        fora, dentro = [], []
        for passo in range(9):
            angulo = base + inicio + (varrido - inicio) * passo / 8
            fora.append(centro + pygame.Vector2(self.alcance, 0).rotate(angulo))
            dentro.append(centro + pygame.Vector2(self.alcance * self.MIOLO, 0).rotate(angulo))
        cor = self.aura or self.COR_DO_ARCO
        sup = camada_transparente(tela)
        pygame.draw.polygon(sup, (*cor, 90), fora + dentro[::-1])
        tela.blit(sup, (0, 0))
        ponta = pygame.Vector2(self.alcance, 0).rotate(base + varrido)
        self.desenhar_instrumento(tela, centro + ponta * self.MIOLO, centro + ponta)

    def desenhar_instrumento(self, tela, centro, ponta):
        pygame.draw.line(tela, (200, 150, 70), centro, ponta, 8)            # a régua de madeira
        pygame.draw.line(tela, (90, 60, 30), centro, ponta, 2)


class TeclaDaRajada(ProjetilDoHeroi):
    """Uma tecla da rajada do Teclado Mecânico. Atravessa alguns inimigos (todos, do nível 3 em diante); a tecla
    dourada da forma suprema é o "headshot", com 4x o dano."""

    DURACAO = 2.0
    LETRAS = "QWERTYASDFGHZXCV"
    LADO = 18
    COR = (225, 230, 240)
    COR_DO_HEADSHOT = (255, 214, 90)

    def __init__(self, posicao, velocidade, dano, letra, perfuracao, escala=1.0, headshot=False, ao_acertar_inimigo=None):
        super().__init__(posicao, velocidade, dano, perfuracao=perfuracao, raio=round(10 * escala))
        self.letra = letra
        self.lado = round(self.LADO * escala)
        self.headshot = headshot
        self.ao_acertar_inimigo = ao_acertar_inimigo

    def ao_acertar(self, inimigo, jogo):
        jogo.adicionar(FaiscaDoTeclado(inimigo.posicao))
        if self.ao_acertar_inimigo is not None:
            self.ao_acertar_inimigo(inimigo, jogo)

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("tecla_dourada" if self.headshot else "tecla_programador").get("voar")
        if animacao is None:
            self.desenhar_simples(tela, camera)
            return
        imagem = animacao.quadros[0]
        if self.lado != self.LADO:                   # a suprema sai maior
            imagem = Recursos.na_altura(imagem, round(imagem.get_height() * self.lado / self.LADO))
        desenhar_sprite(tela, camera, imagem, self.posicao, angulo=self.angulo_desenho(), sombra=False,
                        aura=None if self.headshot else self.aura)

    def desenhar_simples(self, tela, camera):
        centro = camera.para_tela(self.posicao)
        caixa = pygame.Rect(0, 0, self.lado, self.lado)
        caixa.center = (round(centro.x), round(centro.y))
        cor = self.COR_DO_HEADSHOT if self.headshot else (self.aura or self.COR)
        pygame.draw.rect(tela, (20, 60, 30), caixa.inflate(6, 6), border_radius=5)       # contorno verde-terminal
        pygame.draw.rect(tela, cor, caixa, border_radius=3)
        texto = Recursos.fonte(max(10, self.lado - 6)).render(self.letra, True, (30, 30, 40))
        tela.blit(texto, texto.get_rect(center=caixa.center))


# ------------------------------------------------------------------ Caneta de Correção

class EstocadaDaCaneta(Ajudante):
    """Estocadas rápidas da caneta na direção da mira. Quem leva pode ficar marcado com um X; a última estocada da
    série pode deixar algo no chão (`rastro`, uma função que recebe a ponta e devolve a entidade)."""

    camada = 3
    INTERVALO = 0.07
    LARGURA = 18
    COR = (200, 40, 40)

    def __init__(self, dono, direcao, alcance, dano, estocadas, marca=None, rastro=None):
        super().__init__(dono.posicao, alcance)
        self.dono = dono
        self.direcao = pygame.Vector2(direcao)
        self.alcance = alcance
        self.dano = dano
        self.restantes = estocadas
        self.marca = marca                # (duração, dano extra) do X, ou None
        self.rastro = rastro
        self.tempo = 0.0
        self._espera = 0.0

    def esta_visivel(self, camera):
        return True

    @property
    def base(self):
        """A caneta sai um pouco à frente do aluno, não colada nele."""
        return self.dono.posicao + self.direcao * AVANCO_DO_GOLPE

    @property
    def ponta(self):
        return self.base + self.direcao * self.alcance

    def atualizar(self, dt, jogo):
        self.tempo += dt
        self._espera -= dt
        if self._espera > 0:
            return
        if self.restantes <= 0:
            self.remover()
            return
        self.restantes -= 1
        self._espera = self.INTERVALO
        for inimigo in jogo.inimigos_proximos(self.dono.posicao, self.alcance + AVANCO_DO_GOLPE):
            if Colisao.segmento_acerta_circulo(self.base, self.ponta, self.LARGURA, inimigo.posicao,
                                               inimigo.raio):
                jogo.causar_dano(inimigo, self.dano, self.direcao)
                if self.marca is not None and inimigo.ativo:
                    inimigo.marcar_com_x(*self.marca)
        if self.rastro is not None and self.restantes == 0:     # só a última estocada da série deixa rastro
            entidade = self.rastro(pygame.Vector2(self.ponta))
            entidade.aura = self.aura
            jogo.adicionar(entidade)

    def desenhar(self, tela, camera):
        inicio = camera.para_tela(self.base)
        avanco = 0.6 + 0.4 * abs(math.sin(self.tempo * 40))   # a caneta vai e volta
        fim = camera.para_tela(self.base + self.direcao * self.alcance * avanco)
        pygame.draw.line(tela, self.COR, inicio, fim, 7)
        pygame.draw.line(tela, self.aura or (240, 230, 230), inicio, fim, 2)


class XDeCorrecao(AreaQueFere):
    """Correção em Massa: um X vermelho gigante riscado no chão, que fere quem está nele."""

    camada = 0

    def desenhar(self, tela, camera):
        centro = camera.para_tela(self.posicao)
        alfa = round(200 * self.alfa_do_fim / 255)
        sup = pygame.Surface((self.raio * 2, self.raio * 2), pygame.SRCALPHA)
        cor = (*(self.aura or (220, 40, 40)), alfa)
        r = self.raio
        largura = max(6, r // 4)
        pygame.draw.line(sup, cor, (r * 0.25, r * 0.25), (r * 1.75, r * 1.75), largura)
        pygame.draw.line(sup, cor, (r * 1.75, r * 0.25), (r * 0.25, r * 1.75), largura)
        tela.blit(sup, sup.get_rect(center=(round(centro.x), round(centro.y))))


# ------------------------------------------------------------------ Lightstick

class LightstickGirando(ProjetilDoHeroi):
    """O lightstick do Otaku: sai girando, atravessa quem estiver no caminho e volta para a mão (acerta de novo na
    volta). Quem a arma escolher recebe cada acerto em `ao_acertar_inimigo` (o enfraquecimento do nível máximo e o
    aviso para as habilidades)."""

    DURACAO = 4.0
    COR = (255, 110, 200)

    def __init__(self, dono, velocidade, dano, alcance, ao_acertar_inimigo=None, encore=False):
        super().__init__(dono.posicao, velocidade, dano, perfuracao=10 ** 6, raio=16)
        self.dono = dono
        self.encore = encore              # nível máximo: o bastão dourado com brilhos
        self.alcance = alcance
        self.ao_acertar_inimigo = ao_acertar_inimigo
        self.voltando = False
        self.rapidez = pygame.Vector2(velocidade).length()

    def mover(self, dt):
        if not self.voltando:
            self.posicao += self.velocidade * dt
            if self.posicao.distance_to(self.dono.posicao) >= self.alcance:
                self.voltando = True
                self.atingidos.clear()                       # na volta, acerta de novo
            return
        falta = self.dono.posicao - self.posicao
        if falta.length() <= self.rapidez * dt + 8:
            self.chegou = True
            return
        self.velocidade = falta.normalize() * self.rapidez
        self.posicao += self.velocidade * dt

    chegou = False

    def atualizar(self, dt, jogo):
        super().atualizar(dt, jogo)
        if self.chegou and self.ativo:
            self.remover()

    def ao_acertar(self, inimigo, jogo):
        if self.ao_acertar_inimigo is not None:
            self.ao_acertar_inimigo(inimigo, jogo)

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("lightstick_encore" if self.encore else "lightstick").get("girar")
        if animacao is not None:          # o bastão gira no ar (o desenho gira; os quadros alternam o rastro)
            quadro = animacao.quadros[int(self.tempo * 12) % len(animacao.quadros)]
            imagem = Recursos.rotacionada(quadro, -self.tempo * 900)
            centro = camera.para_tela(self.posicao)
            tela.blit(imagem, imagem.get_rect(center=(round(centro.x), round(centro.y))))
            return
        centro = camera.para_tela(self.posicao)
        eixo = pygame.Vector2(14, 0).rotate(self.tempo * 900)
        cor = self.aura or self.COR
        sup = pygame.Surface((60, 60), pygame.SRCALPHA)
        pygame.draw.circle(sup, (*cor, 70), (30, 30), 24)               # brilho
        tela.blit(sup, sup.get_rect(center=(round(centro.x), round(centro.y))))
        pygame.draw.line(tela, (60, 30, 60), centro - eixo, centro + eixo, 9)
        pygame.draw.line(tela, cor, centro - eixo, centro + eixo, 5)
        pygame.draw.line(tela, (255, 240, 250), centro - eixo * 0.6, centro + eixo * 0.6, 2)


# ------------------------------------------------------------------ Mapa do Campus

class AlfineteDoMapa(Efeito):
    """"Você está aqui!": um aviso no chão e, depois de um instante, um alfinete cai do céu e fere quem está perto."""

    camada = 3
    ATRASO = 0.6
    ALTURA_DA_QUEDA = 220

    def __init__(self, posicao, raio, dano, atraso=0.0):
        super().__init__(posicao, atraso + self.ATRASO + 0.25, raio)
        self.dano = dano
        self.espera = atraso                 # no GPS, os alfinetes caem em sequência
        self.caiu = False

    def esta_visivel(self, camera):
        return True

    @property
    def queda(self):
        """0 enquanto não começou a cair, 1 quando o alfinete toca o chão."""
        return max(0.0, min(1.0, (self.tempo - self.espera) / self.ATRASO))

    def ao_atualizar(self, dt, jogo):
        if self.caiu or self.queda < 1:
            return
        self.caiu = True
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            jogo.causar_dano(inimigo, self.dano, inimigo.posicao - self.posicao)

    def desenhar(self, tela, camera):
        if self.tempo < self.espera:
            return
        centro = camera.para_tela(self.posicao)
        cor = self.aura or (230, 50, 60)
        sup = pygame.Surface((self.raio * 2 + 4, self.raio * 2 + 4), pygame.SRCALPHA)
        meio = self.raio + 2
        pygame.draw.circle(sup, (*cor, 60 if not self.caiu else 120), (meio, meio), self.raio)
        pygame.draw.circle(sup, (*cor, 200), (meio, meio), self.raio, 2)
        tela.blit(sup, sup.get_rect(center=(round(centro.x), round(centro.y))))
        topo = centro - (0, self.ALTURA_DA_QUEDA * (1 - self.queda))
        x, y = round(topo.x), round(topo.y)
        pygame.draw.polygon(tela, (60, 20, 20), [(x - 9, y - 18), (x + 9, y - 18), (x, y)])
        pygame.draw.circle(tela, (60, 20, 20), (x, y - 22), 11)
        pygame.draw.circle(tela, cor, (x, y - 22), 9)
        pygame.draw.circle(tela, (255, 255, 255), (x, y - 22), 3)


# ------------------------------------------------------------------ Corrente de WhatsApp

class ElosDaCorrente(Efeito):
    """As linhas entre quem a corrente do WhatsApp acertou, piscando por um instante."""

    camada = 3

    def __init__(self, pontos, cor=(70, 210, 100), duracao=0.3):
        super().__init__(pontos[0], duracao)
        self.pontos = [pygame.Vector2(p) for p in pontos]
        self.cor = cor

    def esta_visivel(self, camera):
        return True

    def desenhar(self, tela, camera):
        if len(self.pontos) < 2:
            return
        na_tela = [camera.para_tela(p) for p in self.pontos]
        cor = self.aura or self.cor
        pygame.draw.lines(tela, (20, 40, 20), False, na_tela, 6)
        pygame.draw.lines(tela, cor, False, na_tela, 3)
        for ponto in na_tela[1:]:
            pygame.draw.circle(tela, cor, (round(ponto.x), round(ponto.y)), 6)


def corrente(jogo, origem, alcance_inicial, saltos, alcance_do_salto, ao_acertar):
    """Acerta o inimigo mais perto de `origem` e pula de inimigo em inimigo, sem repetir. Chama `ao_acertar` em
    cada um e devolve os pontos do caminho (para desenhar os elos), ou [] se não havia ninguém."""
    alvo = jogo.inimigo_mais_proximo(origem, alcance_inicial)
    if alvo is None:
        return []
    pontos, atingidos = [pygame.Vector2(origem)], set()
    while alvo is not None and len(atingidos) <= saltos:
        atingidos.add(alvo)
        pontos.append(pygame.Vector2(alvo.posicao))
        ao_acertar(alvo)
        perto = [i for i in jogo.inimigos_proximos(alvo.posicao, alcance_do_salto)
                 if i not in atingidos and i.ativo and i.ALVO_DA_MIRA]
        alvo = min(perto, key=lambda i: i.posicao.distance_squared_to(pontos[-1]), default=None)
    return pontos


def mais_cheio(jogo, origem, alcance, raio=150):
    """A posição do inimigo com mais vizinhos em volta (o maior bolo), dentro do alcance, ou None."""
    perto = [e for e in jogo.inimigos_proximos(origem, alcance) if e.ALVO_DA_MIRA]
    if not perto:
        return None
    return max(perto, key=lambda e: len(jogo.inimigos_proximos(e.posicao, raio))).posicao
