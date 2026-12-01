"""O que as armas do semestre põem na arena: o dado jogado, o arco da régua, as teclas da rajada do teclado, o visto da caneta, o
lightstick que vai e volta, os alfinetes do mapa voando, o fusquinha arrancando e os elos da corrente do WhatsApp. Desenhados por código até a
arte própria ser aprovada."""
import math

import pygame

from jogo.ajudantes.ajudantes import Ajudante
from jogo.efeitos import (Efeito, FaiscaDaCaneta, FaiscaDoControle, FaiscaDoDado, FaiscaDoFusca, FaiscaDoMapa,
                          FaiscaDoTeclado, TextoFlutuante)
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.recursos import Recursos
from jogo.projeteis.projeteis import ProjetilDoHeroi, ProjetilQueAtravessa


def mostrar(jogo, texto, posicao, cor, tamanho=18):
    jogo.adicionar(TextoFlutuante(texto, pygame.Vector2(posicao) - (0, 40), cor, tamanho, duracao=0.9))


def camada_transparente(tela):
    return pygame.Surface(tela.get_size(), pygame.SRCALPHA)


# ------------------------------------------------------------------ Dado de 20 Lados

class DadoArremessado(ProjetilQueAtravessa):
    """Um d20 voando, com o número que saiu. Atravessa todo mundo (cada inimigo leva de novo só depois de um
    instante) e, a cada acerto, quica para outro lado, até 3 vezes."""

    DURACAO = 80 / 60
    LADO = 15
    INTERVALO_POR_INIMIGO = 20 / 60
    QUIQUES = 3

    def __init__(self, posicao, velocidade, dano, numero, raio=14, empurra=False, ao_acertar_inimigo=None):
        super().__init__(posicao, velocidade, dano, raio)
        self.numero = numero
        self.empurra = empurra
        self.ao_acertar_inimigo = ao_acertar_inimigo
        self.quiques = 0

    def ao_ferir(self, inimigo, jogo):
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

class VistoGirando(ProjetilQueAtravessa):
    """O visto vermelho da Caneta de Correção (kit da Sora, Bright Star): gira, avança atravessando todo mundo e
    empurra um pouco; o mesmo inimigo leva de novo a cada 10 quadros. No nível máximo, estoura no fim."""

    INTERVALO_POR_INIMIGO = 10 / 60
    EMPURRAO = 40

    def __init__(self, posicao, velocidade, dano, raio, duracao, estouro=None, ao_acertar_inimigo=None):
        super().__init__(posicao, velocidade, dano, raio)
        self.DURACAO = duracao
        self.estouro = estouro                # (dano, raio) do estouro no fim, ou None
        self.ao_acertar_inimigo = ao_acertar_inimigo

    def ao_ferir(self, inimigo, jogo):
        self.ferir(inimigo, jogo, empurrar=False)
        inimigo.empurrar(self.velocidade, self.EMPURRAO)
        jogo.adicionar(FaiscaDaCaneta(inimigo.posicao))
        if self.ao_acertar_inimigo is not None:
            self.ao_acertar_inimigo(inimigo, jogo)

    def ao_acabar(self, jogo):
        if self.estouro is not None:
            dano, raio = self.estouro
            jogo.adicionar(EstouroDoVisto(self.posicao, dano, raio))

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("visto_monitor").get("girar")
        if animacao is not None:
            imagem = animacao.quadros[0]
            imagem = Recursos.na_altura(imagem, round(self.raio * 1.8))
            desenhar_sprite(tela, camera, imagem, self.posicao, angulo=-self.tempo * 720, sombra=False, aura=self.aura)
            return
        c = camera.para_tela(self.posicao)
        rumo = pygame.Vector2(1, 0).rotate(self.tempo * 720)
        lado = rumo.rotate(90)
        r = self.raio
        pontos = [c - rumo * r * 0.6 + lado * r * 0.1, c - lado * r * 0.5, c + rumo * r + lado * r * 0.6]
        pygame.draw.lines(tela, (40, 0, 0), False, pontos, 9)
        pygame.draw.lines(tela, (225, 50, 60), False, pontos, 5)


class EstouroDoVisto(Efeito):
    """O fim do visto supremo: um estouro vermelho que fere uma vez quem está em volta."""

    PASTA_SPRITE = "estouro_do_visto"
    camada = 3
    DURACAO = 0.3

    def __init__(self, posicao, dano, raio):
        super().__init__(pygame.Vector2(posicao), self.DURACAO, raio)
        self.dano = dano
        self._feriu = False

    def ao_atualizar(self, dt, jogo):
        if self._feriu:
            return
        self._feriu = True
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio):
            jogo.causar_dano(inimigo, self.dano, inimigo.posicao - self.posicao)

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes(self.PASTA_SPRITE).get("explodir")
        c = camera.para_tela(self.posicao)
        if animacao is not None:
            quadros = animacao.quadros
            imagem = Recursos.na_altura(quadros[min(len(quadros) - 1, int(self.fracao * len(quadros)))], self.raio * 2)
            tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))
            return
        raio = max(4, round(self.raio * (0.4 + 0.6 * self.fracao)))
        pygame.draw.circle(tela, (225, 50, 60), (round(c.x), round(c.y)), raio, 4)


# ------------------------------------------------------------------ Controle

class BotaoDaRajada(ProjetilDoHeroi):
    """Um botão (triângulo, círculo, xis ou quadrado) da rajada do Controle do Gamer, atravessando alguns inimigos."""

    DURACAO = 2.0                         # 120 quadros
    SIMBOLOS = ("triangulo", "circulo", "xis", "quadrado")
    CORES = {"triangulo": (60, 220, 170), "circulo": (255, 80, 90), "xis": (90, 150, 255), "quadrado": (240, 110, 220)}

    def __init__(self, posicao, velocidade, dano, simbolo, perfuracao):
        super().__init__(posicao, velocidade, dano, perfuracao=perfuracao, raio=10)
        self.simbolo = simbolo

    def ao_acertar(self, inimigo, jogo):
        jogo.adicionar(FaiscaDoControle(inimigo.posicao))

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("botoes_gamer").get(self.simbolo)
        if animacao is not None:
            desenhar_sprite(tela, camera, animacao.quadros[0], self.posicao, espelhar=self.velocidade.x < 0,
                            sombra=False, aura=self.aura)          # o rastro fica sempre atrás do botão
            return
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (20, 30, 60), (round(c.x), round(c.y)), 11)
        pygame.draw.circle(tela, self.CORES[self.simbolo], (round(c.x), round(c.y)), 8, 3)


class DisparoHiSpec(ProjetilQueAtravessa):
    """A forma suprema do Controle: um disparo grande e lento que atravessa tudo e fere de novo a cada 6 quadros."""

    DURACAO = 2.0
    INTERVALO_POR_INIMIGO = 6 / 60

    def ao_ferir(self, inimigo, jogo):
        self.ferir(inimigo, jogo, empurrar=False)
        jogo.adicionar(FaiscaDoControle(inimigo.posicao))

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("disparo_hi_spec").get("voar")
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 12) % len(quadros)]
            desenhar_sprite(tela, camera, imagem, self.posicao, angulo=self.angulo_desenho(), sombra=False)
            return
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (90, 150, 255), (round(c.x), round(c.y)), self.raio)
        pygame.draw.circle(tela, (230, 240, 255), (round(c.x), round(c.y)), self.raio // 2)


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

class AlfineteVoando(ProjetilDoHeroi):
    """Um alfinete do Mapa do Campus voando em leque (kit da Mumei, Bird Feather): atravessa alguns inimigos. Na
    forma suprema, quando acerta alguém ou chega ao fim do alcance, vira e persegue outro inimigo, até 3 vezes."""

    CORES = (230, 50, 60)
    ALCANCE_DA_PERSEGUICAO = 500

    def __init__(self, posicao, velocidade, dano, perfuracao, duracao, raio=10, perseguicoes=0):
        super().__init__(posicao, velocidade, dano, perfuracao=perfuracao, raio=raio)
        self.DURACAO = duracao
        self.perseguicoes = perseguicoes

    def atualizar(self, dt, jogo):
        if self.perseguicoes > 0 and self.tempo + dt >= self.DURACAO:
            self.perseguir(jogo)                     # no fim do alcance, ainda pode virar e perseguir
        super().atualizar(dt, jogo)

    def ao_acertar(self, inimigo, jogo):
        jogo.adicionar(FaiscaDoMapa(inimigo.posicao))
        if self.perseguicoes > 0:
            self.perseguir(jogo, excluir=inimigo)

    def perseguir(self, jogo, excluir=None):
        alvo = jogo.inimigo_mais_proximo(self.posicao, self.ALCANCE_DA_PERSEGUICAO, excluir=excluir)
        if alvo is None or alvo.posicao == self.posicao:
            return
        self.perseguicoes -= 1
        self.velocidade = (alvo.posicao - self.posicao).normalize() * self.velocidade.length()
        self.atingidos.discard(alvo)
        self.tempo = 0.0

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("alfinete_gps" if self.raio > 10 else "alfinete_mapa").get("voar")
        if animacao is not None:                     # o alfinete do GPS (suprema) já vem dourado e maior
            desenhar_sprite(tela, camera, animacao.quadros[0], self.posicao, angulo=self.angulo_desenho(), sombra=False)
            return
        c = camera.para_tela(self.posicao)
        rumo = self.velocidade.normalize() if self.velocidade.length_squared() > 0 else pygame.Vector2(1, 0)
        ponta, cabeca = c + rumo * 10, c - rumo * 8
        pygame.draw.line(tela, (60, 20, 20), ponta, cabeca, 4)
        pygame.draw.circle(tela, self.CORES, (round(cabeca.x), round(cabeca.y)), 7)


class FuscaArrancando(ProjetilDoHeroi):
    """O fusquinha do Fusca Azul (kit da Subaru, Baseball Pitch): arranca em linha reta, muito rápido, e atropela
    alguns inimigos. Do nível 3 em diante, empurra quem atropela. No turbo (forma suprema), o dano dobra na
    arrancada e cai até o normal em 15 quadros: 1 + o que falta da arrancada / 15 quadros."""

    ARRANCADA = 0.25                         # 15 quadros
    INCLINACAO_MAXIMA = 35                   # graus: indo para cima ou para baixo, o fusca só inclina

    def __init__(self, posicao, velocidade, dano, perfuracao, raio, duracao, empurra=False, turbo=False):
        super().__init__(posicao, velocidade, dano, perfuracao=perfuracao, raio=raio)
        self.DURACAO = duracao
        self.empurra = empurra
        self.turbo = turbo
        self.dano_base = dano

    @property
    def fator_da_arrancada(self):
        """Quanto o dano vale agora: 2x no instante da arrancada do turbo, caindo até 1x; 1x fora do turbo."""
        if not self.turbo:
            return 1.0
        return 1 + max(0.0, self.ARRANCADA - self.tempo) / self.ARRANCADA

    def ferir(self, inimigo, jogo, empurrar=True):
        self.dano = self.dano_base * self.fator_da_arrancada
        super().ferir(inimigo, jogo, empurrar=self.empurra)

    def ao_acertar(self, inimigo, jogo):
        jogo.adicionar(FaiscaDoFusca(inimigo.posicao))

    def desenhar(self, tela, camera):
        """O fusca de lado, de nariz para onde corre: indo para a esquerda, espelhado (nunca de rodas para cima), e
        inclinado no máximo 35 graus (indo para cima, não fica em pé)."""
        animacao = Recursos.animacoes("fusca_turbo" if self.turbo else "fusca_arrancando").get("correr")
        rumo = self.velocidade if self.velocidade.length_squared() > 0 else pygame.Vector2(1, 0)
        angulo = -math.degrees(math.atan2(rumo.y, rumo.x))
        para_esquerda = rumo.x < 0
        if para_esquerda:                    # espelhado, o nariz já aponta para a esquerda: gira o que falta
            angulo = angulo - 180 if angulo > 0 else angulo + 180
        angulo = max(-self.INCLINACAO_MAXIMA, min(self.INCLINACAO_MAXIMA, angulo))   # de lado, nunca em pé
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 18) % len(quadros)]
            desenhar_sprite(tela, camera, imagem, self.posicao, espelhar=para_esquerda, angulo=angulo, sombra=False)
            return
        c = camera.para_tela(self.posicao)
        pygame.draw.circle(tela, (40, 110, 220), (round(c.x), round(c.y)), round(self.raio))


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
