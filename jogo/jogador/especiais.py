import math

import pygame

from jogo.config import Cor
from jogo.efeitos import (AuraDaRodadaExtra, AuraQueFere, ClaraoDoCodigo, DescargaTurbo, Efeito, FaiscaDeImpacto,
                          TextoFlutuante)
from jogo.armas.arma import ArmaDeDisparo
from jogo.jogador.bonus import BonusTemporario
from jogo.jogador.especial import Especial
from jogo.jogador.garrafa_de_cafe import GarrafaDeCafe
from jogo.nucleo.desenho import desenhar_sprite
from jogo.nucleo.recursos import Recursos
from jogo.projeteis.projeteis import ProjetilDoHeroi, ProjetilQueAtravessa


def gritar(jogo, dono, texto, cor=Cor.DESTAQUE):
    jogo.adicionar(TextoFlutuante(texto, dono.posicao - (0, 70), cor, 24, duracao=1.5))


class RodadaExtra(Especial):
    """Kit da Bae (Absolute Chaos): o Mestre se dá uma rodada extra; por 5 s, as armas atacam sem esperar a recarga
    (cada uma ainda respeita a espera mínima de ArmaDeDisparo.ESPERA_MINIMA)."""
    NOME = "Rodada Extra"
    DESCRICAO = "O Mestre se dá uma rodada extra: por 5 s, todas as armas atacam sem esperar a recarga."
    ICONE = "icones/rodada_extra.png"
    RECARGA = 90.0
    DURACAO = 5.0
    PRESSA = 1 / 10.99            # +999% de pressa: a recarga cai para 1/11

    def ativar(self, dono, jogo):
        dono.adicionar_bonus(BonusTemporario("rodada_extra", "recarga", self.PRESSA, self.DURACAO))
        for arma in dono.armas:                   # e a rodada começa agora: quem estava esperando ataca já
            arma.apressar(ArmaDeDisparo.ESPERA_MINIMA)
        jogo.adicionar(AuraDaRodadaExtra(dono, self.DURACAO))
        gritar(jogo, dono, "RODADA EXTRA!", (200, 150, 255))
        Recursos.tocar("especial", 0.6)


class PunhosDoStand(Efeito):
    """Os socos do Stand: uma área à frente do Otaku (para o lado que ele olha) que fere todo mundo dentro várias vezes
    por segundo e empurra um pouco. Os socos começam depois de um instante."""

    camada = 3
    LARGURA, ALTURA = 150, 170
    INTERVALO = 5 / 60               # cada inimigo leva um soco a cada 5 quadros
    COMECO = 25 / 60
    EMPURRAO = 60
    COR = (255, 90, 200)

    def __init__(self, dono, dano, duracao):
        super().__init__(pygame.Vector2(dono.posicao), duracao)
        self.dono = dono
        self.dano = dano
        self._espera = self.COMECO

    @property
    def lado(self):
        return -1 if self.dono.olhando_esquerda else 1

    @property
    def area(self):
        centro = self.dono.posicao + (self.lado * (self.LARGURA / 2 + 20), -10)
        return pygame.Rect(0, 0, self.LARGURA, self.ALTURA).move(round(centro.x - self.LARGURA / 2),
                                                                  round(centro.y - self.ALTURA / 2))

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)
        self._espera -= dt
        if self._espera > 0:
            return
        self._espera += self.INTERVALO
        area = self.area
        raio = math.hypot(self.LARGURA, self.ALTURA) / 2
        faisca = jogo.rng.random() < self.FAISCAS_POR_SEGUNDO * self.INTERVALO
        for inimigo in jogo.inimigos_proximos(pygame.Vector2(area.center), raio):
            if area.collidepoint(inimigo.posicao):
                jogo.causar_dano(inimigo, self.dano)
                inimigo.empurrar((self.lado, 0), self.EMPURRAO)
                if faisca:
                    faisca = False
                    jogo.adicionar(FaiscaDeImpacto(inimigo.posicao))

    QUADROS_POR_SEGUNDO = 16
    FAISCAS_POR_SEGUNDO = 10          # faíscas nos inimigos socados (não uma por soco, para não encher a tela)

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("stand_otaku").get("socar")
        if animacao is None:
            self.desenhar_simples(tela, camera)
            return
        quadros = animacao.quadros
        i = 0 if self.tempo < self.COMECO else 1 + int((self.tempo - self.COMECO) * self.QUADROS_POR_SEGUNDO) % (len(quadros) - 1)
        imagem = quadros[i] if self.lado > 0 else Recursos.espelhada(quadros[i])
        entrada = min(1.0, self.tempo / 0.15)                       # surge atrás do aluno
        saida = max(0.0, (self.tempo - (self.duracao - 0.3)) / 0.3)  # e se desfaz no fim
        imagem = imagem.copy()
        imagem.set_alpha(round(235 * entrada * (1 - saida)))
        centro = camera.para_tela(self.dono.posicao + (self.lado * 55, -45))
        tela.blit(imagem, imagem.get_rect(center=(round(centro.x), round(centro.y))))

    def desenhar_simples(self, tela, camera):
        area = self.area
        topo = camera.para_tela(area.topleft)
        sup = pygame.Surface(area.size, pygame.SRCALPHA)
        sup.fill((*self.COR, 35))
        pygame.draw.rect(sup, (*self.COR, 140), sup.get_rect(), 2, border_radius=12)
        tela.blit(sup, (round(topo.x), round(topo.y)))


class Stand(Especial):
    """Kit da Mio (Hatotaurus): o Stand do Otaku aparece e soca à frente por 6 s; enquanto isso, o Otaku leva 30%
    menos dano."""
    NOME = "Stand"
    DESCRICAO = "O seu Stand aparece por 6 s e soca sem parar à sua frente; enquanto isso, você leva 30% menos dano."
    ICONE = "icones/stand.png"
    RECARGA = 80.0
    DURACAO = 6.0
    DANO = 19                         # por soco (190%; 1% = 0,1, como o lightstick)
    PROTECAO = 0.70                   # multiplica o dano recebido

    def ativar(self, dono, jogo):
        dono.adicionar_bonus(BonusTemporario("stand", "dano_recebido", self.PROTECAO, self.DURACAO))
        jogo.adicionar(PunhosDoStand(dono, self.DANO * dono.multiplicador_dano * self.reforco, self.DURACAO))
        gritar(jogo, dono, "STAND!", (255, 120, 210))
        Recursos.tocar("especial", 0.6)


class ModoTurbo(Especial):
    """Kit da Roboco (Hi-Spec Mode): uma descarga fere em volta e, por 8 s, o Gamer fica com o dobro de dano,
    velocidade e alcance de coleta, +50% de crítico e armas 50% mais rápidas."""
    NOME = "Modo Turbo"
    DESCRICAO = "Uma descarga fere em volta e, por 8 s, você fica com o dobro de dano, velocidade e alcance de " \
                "coleta, +50% de crítico e armas 50% mais rápidas."
    ICONE = "icones/modo_turbo.png"
    RECARGA = 60.0
    DURACAO = 8.0
    DANO_DA_DESCARGA = 39         # 300% (1% = 0,13, como o Controle)
    TURBO = 2.0
    CRITICO = 0.50
    PRESSA = 1 / 1.5              # +50% de pressa

    def ativar(self, dono, jogo):
        jogo.adicionar(DescargaTurbo(dono, self.DANO_DA_DESCARGA * dono.multiplicador_dano * self.reforco))
        for atributo in ("dano", "velocidade", "coleta"):
            dono.adicionar_bonus(BonusTemporario(f"turbo_{atributo}", atributo, self.TURBO, self.DURACAO))
        dono.adicionar_bonus(BonusTemporario("turbo_critico", "critico", 1 + self.CRITICO, self.DURACAO))
        dono.adicionar_bonus(BonusTemporario("turbo_recarga", "recarga", self.PRESSA, self.DURACAO))
        jogo.adicionar(AuraTurbo(dono, self.DURACAO))
        gritar(jogo, dono, "MODO TURBO!", (90, 170, 255))
        Recursos.tocar("especial", 0.6)


class AuraTurbo(Efeito):
    """O brilho RGB em volta do Gamer enquanto o Modo Turbo dura."""

    camada = 1

    def __init__(self, dono, duracao):
        super().__init__(pygame.Vector2(dono.posicao), duracao, 50)
        self.dono = dono

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)

    def esta_visivel(self, camera):
        return True

    def desenhar(self, tela, camera):
        alfa = round(200 * max(0.0, min(1.0, self.tempo / 0.2, (self.duracao - self.tempo) / 0.3)))
        animacao = Recursos.animacoes("aura_turbo").get("girar")
        c = camera.para_tela(self.posicao + (0, 10))
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[int(self.tempo * 12) % len(quadros)].copy()
            imagem.set_alpha(alfa)
            tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))
            return
        cor = pygame.Color(0)
        cor.hsva = ((self.tempo * 360) % 360, 80, 100, 100)
        pygame.draw.circle(tela, cor, (round(c.x), round(c.y)), self.raio, 3)


class AsasDaRevisao(AuraQueFere):
    """As asas de folhas de caderno da Revisão para Prova: ferem quem está em volta do Monitor, cada inimigo uma vez
    por segundo, e cada golpe tem 50% de chance de curar 10% do dano."""

    RAIO = 120                    # área 3
    INTERVALO_POR_INIMIGO = 1.0   # 60 quadros
    CHANCE_DE_CURA = 0.50
    CURA = 0.10                   # do dano do golpe
    COR = (225, 50, 60)

    def __init__(self, dono, dano, duracao):
        super().__init__(dono, self.RAIO, dano, duracao)

    def ao_ferir(self, inimigo, jogo):
        if jogo.rng.random() < self.CHANCE_DE_CURA:
            self.dono.curar(self.dano * self.CURA)

    def desenhar(self, tela, camera):
        if not self.desenhar_quadro(tela, camera, "asas_da_revisao", "bater", 8, self.RAIO * 2, (0, -20)):
            self.desenhar_circulo(tela, camera, self.COR)


class RevisaoParaProva(Especial):
    """Kit da Sora (Idol Dream): por 10 s, o Monitor bate e se cura 50% mais, e asas de folhas de caderno ferem quem
    chega perto, às vezes devolvendo um pouco de vida."""
    NOME = "Revisão para Prova"
    DESCRICAO = "Por 10 s, você bate e se cura 50% mais, e asas de folhas de caderno ferem quem chega perto e às " \
                "vezes te curam."
    ICONE = "icones/revisao_para_prova.png"
    RECARGA = 70.0
    DURACAO = 10.0
    REFORCO = 1.5
    DANO_DAS_ASAS = 18            # 70% (1% = 0,25, como a caneta)

    def ativar(self, dono, jogo):
        dono.adicionar_bonus(BonusTemporario("revisao", "dano", self.REFORCO, self.DURACAO))
        dono.adicionar_bonus(BonusTemporario("revisao_cura", "cura", self.REFORCO, self.DURACAO))
        jogo.adicionar(AsasDaRevisao(dono, self.DANO_DAS_ASAS * dono.multiplicador_dano * self.reforco, self.DURACAO))
        gritar(jogo, dono, "REVISÃO!", (255, 120, 130))
        Recursos.tocar("especial", 0.6)


class Calourada(Especial):
    """Kit da Mumei (True Horror): a festa da calourada derruba todo inimigo comum que está na tela (chefes e
    mini-chefes aguentam), o calouro fica um instante invencível e, por 10 s, as armas recarregam 1% mais rápido
    por inimigo derrubado."""
    NOME = "Calourada"
    DESCRICAO = "A festa derruba todo inimigo comum da tela; por 10 s, suas armas ficam 1% mais rápidas por " \
                "inimigo derrubado."
    ICONE = "icones/calourada.png"
    RECARGA = 80.0
    DURACAO = 10.0
    PRESSA_POR_INIMIGO = 0.01
    INVENCIVEL = 0.5              # 30 quadros

    def ativar(self, dono, jogo):
        tela = jogo.camera.retangulo
        derrubados = 0
        for inimigo in list(jogo.inimigos):
            if inimigo.ativo and inimigo.MORTE_INSTANTANEA and tela.collidepoint(inimigo.posicao):
                jogo.causar_dano(inimigo, inimigo.vida * 2 + 1)
                derrubados += 1
        dono.invencivel = max(dono.invencivel, self.INVENCIVEL)
        if derrubados:
            dono.adicionar_bonus(BonusTemporario("calourada", "recarga", 1 / (1 + self.PRESSA_POR_INIMIGO * derrubados),
                                                 self.DURACAO))
        jogo.adicionar(FestaDaCalourada(self.INVENCIVEL + 0.4))
        gritar(jogo, dono, f"CALOURADA! x{derrubados}", (250, 200, 40))
        Recursos.tocar("especial", 0.6)


class FestaDaCalourada(Efeito):
    """A tela inteira vira festa por um instante: confete e luz na tela toda (desenhado sem câmera)."""

    camada = 5

    def __init__(self, duracao):
        super().__init__(pygame.Vector2(), duracao)

    def esta_visivel(self, camera):
        return True

    def desenhar(self, tela, camera):
        alfa = round(255 * max(0.0, min(1.0, self.tempo / 0.08, (self.duracao - self.tempo) / 0.35)))
        animacao = Recursos.animacoes("festa_calourada").get("explodir")
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[min(len(quadros) - 1, int(self.fracao * len(quadros)))]
            imagem = pygame.transform.smoothscale(imagem, tela.get_size())
            imagem.set_alpha(alfa)
            tela.blit(imagem, (0, 0))
            return
        sup = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        sup.fill((255, 220, 90, alfa // 3))
        tela.blit(sup, (0, 0))


class Buzinaco(Especial):
    """Kit da Subaru (Duck Shout): por 4 s, o Cara da Carona buzina sem parar na direção da mira; a cada 10 quadros
    sai uma onda sonora que cresce enquanto avança, atravessa todo mundo e empurra."""
    NOME = "Buzinaço"
    DESCRICAO = "Por 4 s, você buzina sem parar na direção da mira: ondas sonoras que crescem, atravessam todo " \
                "mundo e empurram."
    ICONE = "icones/buzinaco.png"
    RECARGA = 70.0
    DURACAO = 4.0
    DANO = 15                     # por onda (120%; 1% = 0,125, como o Fusca)

    def ativar(self, dono, jogo):
        jogo.adicionar(BuzinacoEmCurso(dono, self.DANO * dono.multiplicador_dano * self.reforco, self.DURACAO))
        gritar(jogo, dono, "BUZINAÇO!", (90, 170, 255))
        Recursos.tocar("buzina", 0.7)


class BuzinacoEmCurso(Efeito):
    """O Buzinaço acontecendo: segue o aluno e solta uma onda na direção da mira a cada 10 quadros (24 ondas)."""

    INTERVALO = 10 / 60
    SAIDA = 30                    # a onda nasce à frente do aluno

    def __init__(self, dono, dano, duracao):
        super().__init__(pygame.Vector2(dono.posicao), duracao)
        self.dono = dono
        self.dano = dano
        self._espera = 0.0
        self.ondas = 0

    def esta_visivel(self, camera):
        return False

    def ao_atualizar(self, dt, jogo):
        self.posicao = pygame.Vector2(self.dono.posicao)
        self._espera -= dt
        while self._espera <= 0 and self.ondas < round(self.duracao / self.INTERVALO):
            self._espera += self.INTERVALO
            self.ondas += 1
            rumo = pygame.Vector2(self.dono.direcao_mira)
            if rumo.length_squared() == 0:
                rumo = pygame.Vector2(1, 0)
            rumo = rumo.normalize()
            jogo.adicionar(OndaDoBuzinaco(self.dono.posicao + rumo * self.SAIDA, rumo, self.dano))
            if self.ondas % 3 == 1:
                Recursos.tocar("buzina", 0.25)

    def desenhar(self, tela, camera):
        """Nada próprio: quem aparece são as ondas."""


class OndaDoBuzinaco(ProjetilQueAtravessa):
    """Uma onda sonora do Buzinaço: um arco que avança a 360 px/s por 1 s e cresce de 10 x 40 px até 70 x 280 px
    (fina na direção em que corre, larga para os lados). Fere todo mundo que toca, o mesmo inimigo a cada 10
    quadros, e empurra até quem resiste a empurrão."""

    DURACAO = 1.0                 # 60 quadros
    VELOCIDADE = 360              # 6 px por quadro
    INTERVALO_POR_INIMIGO = 10 / 60
    BASE = 100                    # px: a onda vai de 0,1 a 0,7 disto na espessura e de 0,4 a 2,8 na largura
    ESPESSURA = (0.1, 0.7)
    LARGURA = (0.4, 2.8)
    EMPURRAO = 240
    COR = (120, 190, 255)

    def __init__(self, posicao, rumo, dano):
        super().__init__(posicao, pygame.Vector2(rumo) * self.VELOCIDADE, dano, raio=self.BASE * self.LARGURA[0] / 2)
        self.rumo = pygame.Vector2(rumo)

    def _medida(self, faixa):
        fracao = min(1.0, self.tempo / self.DURACAO)
        return self.BASE * (faixa[0] + (faixa[1] - faixa[0]) * fracao)

    @property
    def espessura(self):
        return self._medida(self.ESPESSURA)

    @property
    def largura(self):
        return self._medida(self.LARGURA)

    def toca(self, inimigo):
        """Se o inimigo encosta na onda (um retângulo girado na direção em que ela corre)."""
        distancia = inimigo.posicao - self.posicao
        ao_longo = abs(distancia.dot(self.rumo))
        de_lado = abs(distancia.x * -self.rumo.y + distancia.y * self.rumo.x)
        return ao_longo <= self.espessura / 2 + inimigo.raio and de_lado <= self.largura / 2 + inimigo.raio

    def verificar_colisao(self, jogo):
        self.raio = self.largura / 2
        for inimigo in jogo.inimigos_proximos(self.posicao, self.raio + 40):
            if not self.toca(inimigo):
                continue
            quando = self._ultimo_golpe.get(inimigo)
            if quando is not None and self.tempo - quando < self.INTERVALO_POR_INIMIGO:
                continue
            self._ultimo_golpe[inimigo] = self.tempo
            self.ao_ferir(inimigo, jogo)

    def ao_ferir(self, inimigo, jogo):
        self.ferir(inimigo, jogo, empurrar=False)
        inimigo.empurrar(self.rumo, self.EMPURRAO / (0.25 if inimigo.gigante else 1))   # ignora a resistência

    def desenhar(self, tela, camera):
        alfa = round(230 * max(0.0, min(1.0, (self.DURACAO - self.tempo) / 0.25)))
        animacao = Recursos.animacoes("onda_buzinaco").get("voar")
        largura, espessura = max(2, round(self.largura)), max(2, round(self.espessura))
        if animacao is not None:
            quadros = animacao.quadros
            imagem = quadros[min(len(quadros) - 1, int(self.tempo / self.DURACAO * len(quadros)))]
            imagem = pygame.transform.smoothscale(imagem, (espessura * 2, largura))
        else:
            imagem = pygame.Surface((espessura * 2, largura), pygame.SRCALPHA)
            pygame.draw.arc(imagem, self.COR, imagem.get_rect(), -math.pi / 2, math.pi / 2, max(2, espessura // 3))
        imagem = pygame.transform.rotate(imagem, -math.degrees(math.atan2(self.rumo.y, self.rumo.x)))
        imagem.set_alpha(alfa)
        c = camera.para_tela(self.posicao)
        tela.blit(imagem, imagem.get_rect(center=(round(c.x), round(c.y))))


class CodigoDisparado(ProjetilDoHeroi):
    """Um pedaço de código da rajada da Virada de Noite: símbolos grandes numa telinha escura, com contorno e brilho."""

    SIMBOLOS = ("{ }", "=>", "</>", "()", "&&", "++", "[ ]", "!=")
    COR = (130, 240, 130)
    CONTORNO = (10, 40, 20)
    TAMANHO = 34
    DURACAO = 0.75                # 45 quadros
    _imagens = {}                 # um desenho por símbolo, feito uma vez só

    VARIANTES = ("setas", "chaves")   # as duas formas da arte (assets/sprites/codigo_virada/)

    def __init__(self, posicao, velocidade, dano, simbolo, perfuracao=2):
        super().__init__(posicao, velocidade, dano, perfuracao=perfuracao, raio=18)
        self.simbolo = simbolo
        self.variante = self.VARIANTES[len(simbolo) % len(self.VARIANTES)]

    @classmethod
    def imagem(cls, simbolo):
        if simbolo not in cls._imagens:
            fonte = Recursos.fonte(cls.TAMANHO)
            texto = fonte.render(simbolo, True, cls.COR)
            borda = fonte.render(simbolo, True, cls.CONTORNO)
            sup = pygame.Surface((texto.get_width() + 20, texto.get_height() + 12), pygame.SRCALPHA)
            meio = (sup.get_width() // 2, sup.get_height() // 2)
            pygame.draw.rect(sup, (*cls.COR, 70), sup.get_rect(), border_radius=10)              # brilho
            pygame.draw.rect(sup, (16, 28, 20, 225), sup.get_rect().inflate(-6, -6), border_radius=8)   # tela de código
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
                sup.blit(borda, borda.get_rect(center=(meio[0] + dx, meio[1] + dy)))
            sup.blit(texto, texto.get_rect(center=meio))
            cls._imagens[simbolo] = sup
        return cls._imagens[simbolo]

    def desenhar(self, tela, camera):
        animacao = Recursos.animacoes("codigo_virada").get(self.variante)
        if animacao is None:                       # sem a arte: o símbolo numa telinha, desenhado por código
            imagem = self.imagem(self.simbolo)
            tela.blit(imagem, imagem.get_rect(center=camera.para_tela(self.posicao)))
            return
        desenhar_sprite(tela, camera, animacao.quadros[0], self.posicao, angulo=self.angulo_desenho(), sombra=False)


class ViradaDeNoite(Especial):
    """O especial do Programador e a munição do jogo. Kit da Towa (TMDevil Machine Gun): ativar enche a Garrafa de
    Café com 100 doses; enquanto Espaço está apertado, cada dose vira um tiro de código na mira. Soltar guarda o
    café; o café caído (de inimigos ou do pato de borracha) põe mais doses."""

    NOME = "Virada de Noite"
    DESCRICAO = ("Enche a garrafa com 100 doses de café; segurando Espaço, cada dose é um tiro de código na mira "
                 "que atravessa 5 inimigos.")
    ICONE = "icones/virada_de_noite.png"
    RECARGA = 70.0
    DOSES = 100
    TIROS_POR_SEGUNDO = 14        # a wiki não dá a cadência
    DANO = 19                     # 140% do teclado no nível 1
    PERFURACAO = 5
    VELOCIDADE = 780              # 13 px por quadro
    ABERTURA = 6                  # graus de espalhamento da rajada
    DOSES_DO_COPO = 10            # cada copo de café caído

    def __init__(self):
        super().__init__()
        self.garrafa = GarrafaDeCafe(self.DOSES)
        self._espera = 0.0

    @property
    def tem_cafe(self):
        return not self.garrafa.vazia

    def ativar(self, dono, jogo):
        self.garrafa.encher()
        gritar(jogo, dono, "VIRADA DE NOITE!", Cor.CAFE)
        Recursos.tocar("especial", 0.6)

    def agir(self, dt, dono, jogo):
        if self.garrafa.vazia or not jogo.entrada.segurando_especial:
            self._espera = max(0.0, self._espera - dt)
            return
        self._espera -= dt
        while self._espera <= 0 and not self.garrafa.vazia:      # cadência exata, qualquer que seja o quadro
            self._espera += 1 / self.TIROS_POR_SEGUNDO
            self._disparar(dono, jogo)
            if self.garrafa.vazia:
                gritar(jogo, dono, "SEM CAFÉ!", Cor.CAFE)

    def _disparar(self, dono, jogo):
        self.garrafa.gastar()
        direcao = dono.direcao_mira.rotate(jogo.rng.uniform(-self.ABERTURA, self.ABERTURA))
        dano = self.DANO * dono.multiplicador_dano * self.reforco * dono.multiplicador("cafe")
        jogo.adicionar(CodigoDisparado(dono.posicao, direcao * self.VELOCIDADE, dano,
                                       jogo.rng.choice(CodigoDisparado.SIMBOLOS), self.PERFURACAO))
        jogo.adicionar(ClaraoDoCodigo(dono.posicao + direcao * 34))

    def ao_pegar_cafe(self, dono, jogo):
        """O copo vira mais doses na garrafa, a qualquer hora."""
        self.garrafa.acrescentar(self.DOSES_DO_COPO)

    @property
    def medidor_extra(self):
        return self.garrafa.municao, self.garrafa.capacidade, Cor.CAFE
