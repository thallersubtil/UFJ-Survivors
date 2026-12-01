"""Classes de personagem. Cada classe tem uma arma inicial exclusiva (só ela tem), três habilidades (nas cartas) e um especial.

Cada classe tem a sua aparência fixa: um chibi próprio em assets/sprites/<pasta>/ (parado e
andar), que é quem anda na partida, e o retrato grande em assets/retratos/ (a arte principal,
mostrada na matrícula). O rosto em assets/rostos/ é o retrato pequeno do HUD e da carteirinha. A personalização de gênero e cores
continua existindo em Jogador para quem herdar sem aparência fixa.
"""
from jogo.armas.caneta_correcao import CanetaDeCorrecao
from jogo.armas.controle import Controle
from jogo.armas.dado import DadoDeVinteLados
from jogo.armas.fusca import FuscaAzul
from jogo.armas.lightstick import Lightstick
from jogo.armas.mapa_do_campus import MapaDoCampus
from jogo.armas.teclado import TecladoMecanico
from jogo.jogador.especiais import Buzinaco, Calourada, ModoTurbo, RevisaoParaProva, RodadaExtra, Stand, ViradaDeNoite
from jogo.jogador.habilidades import (AlunoOuvinte, AprendendoRapido, Buzina, CodigoOtimizado, CriticoNatural,
                                      Deadline, FeNoFusca, Gabarito, ImobilizarPessoa, LevelUp, Lotacao, NivelDoJogador,
                                      OMestreManda, OmaeWaMouShindeiru, PatoDeBorracha, PegandoOJeito, PilhaNova,
                                      PlantaoDeDuvidas, PrimeiraFila, Spoiler, VeteranoCamarada)
from jogo.jogador.jogador import Jogador


class Otaku(Jogador):
    NOME = "Otaku"
    COR = (255, 79, 180)
    ARTE_DO_ESPECIAL = "especiais/otaku.png"
    DESCRICAO = "Resistente e lento. Arremessa lightsticks e chama o seu Stand."
    FRASE = "I have the powers of God and anime on my side"
    VIDA = 80
    VELOCIDADE = 180
    IMAGEM = "sprites/otaku.png"
    PASTA_SPRITE = "otaku"
    RETRATO = "retratos/otaku.png"
    ROSTO = "rostos/otaku.png"

    def criar_arma_inicial(self):
        return Lightstick()

    def criar_habilidades(self):
        return [Spoiler(), OmaeWaMouShindeiru(), PrimeiraFila()]

    def criar_especial(self):
        return Stand()


class Programador(Jogador):
    NOME = "Programador"
    COR = (70, 220, 110)
    DESCRICAO = "Ágil e frágil. Metralha teclas e vira a noite atirando código à base de café."
    FRASE = "Todo dia é dia de quebrar a produção"
    VIDA = 50
    VELOCIDADE = 230
    IMAGEM = "sprites/programador.png"
    PASTA_SPRITE = "programador"
    RETRATO = "retratos/programador.png"
    ARTE_DO_ESPECIAL = "especiais/programador.png"
    ROSTO = "rostos/programador.png"

    def criar_arma_inicial(self):
        return TecladoMecanico()

    def criar_habilidades(self):
        return [PatoDeBorracha(), CodigoOtimizado(), Deadline()]

    def criar_especial(self):
        return ViradaDeNoite()


class MestreDeRPG(Jogador):
    NOME = "Mestre de RPG"
    COR = (150, 80, 230)
    DESCRICAO = "Equilibrado. Joga dados que quicam e vive de críticos."
    FRASE = "Fazer vozes femininas é seu talento secreto"
    VIDA = 75
    VELOCIDADE = 205
    IMAGEM = "sprites/mestre_de_rpg.png"
    PASTA_SPRITE = "mestre_de_rpg"
    RETRATO = "retratos/mestre_de_rpg.png"
    ARTE_DO_ESPECIAL = "especiais/mestre_de_rpg.png"
    ROSTO = "rostos/mestre_de_rpg.png"

    def criar_arma_inicial(self):
        return DadoDeVinteLados()

    def criar_habilidades(self):
        return [CriticoNatural(), ImobilizarPessoa(), OMestreManda()]

    def criar_especial(self):
        return RodadaExtra()


class Monitor(Jogador):
    NOME = "Monitor"
    COR = (225, 50, 60)
    DESCRICAO = "Paciente. Corrige com vistos que giram e se cura castigando quem chega perto."
    FRASE = "Nada pelo povo, tudo pela bolsa"
    VIDA = 60
    VELOCIDADE = 200
    IMAGEM = "sprites/monitor.png"
    PASTA_SPRITE = "monitor"
    RETRATO = "retratos/monitor.png"
    ARTE_DO_ESPECIAL = "especiais/monitor.png"
    ROSTO = "rostos/monitor.png"

    def criar_arma_inicial(self):
        return CanetaDeCorrecao()

    def criar_habilidades(self):
        return [AlunoOuvinte(), PlantaoDeDuvidas(), Gabarito()]

    def criar_especial(self):
        return RevisaoParaProva()


class Gamer(Jogador):
    NOME = "Gamer"
    COR = (60, 150, 255)
    DESCRICAO = "Rápido e frágil. Metralha botões e sobe de nível com estilo."
    FRASE = "Mestre em virar noites, ou jogando ou estudando"
    VIDA = 55
    VELOCIDADE = 235
    IMAGEM = "sprites/gamer.png"
    PASTA_SPRITE = "gamer"
    RETRATO = "retratos/gamer.png"
    ARTE_DO_ESPECIAL = "especiais/gamer.png"
    ROSTO = "rostos/gamer.png"

    def criar_arma_inicial(self):
        return Controle()

    def criar_habilidades(self):
        return [PilhaNova(), NivelDoJogador(), LevelUp()]

    def criar_especial(self):
        return ModoTurbo()


class Calouro(Jogador):
    NOME = "Calouro"
    COR = (250, 200, 40)
    DESCRICAO = "Começa fraco, mas aprende rápido. Joga os alfinetes do mapa e faz a festa da calourada."
    FRASE = '"Eu não sou calouro burro" - Calouro Burro'
    VIDA = 60
    VELOCIDADE = 215
    IMAGEM = "sprites/calouro.png"
    PASTA_SPRITE = "calouro"
    RETRATO = "retratos/calouro.png"
    ARTE_DO_ESPECIAL = "especiais/calouro.png"
    ROSTO = "rostos/calouro.png"

    def criar_arma_inicial(self):
        return MapaDoCampus()

    def criar_habilidades(self):
        return [AprendendoRapido(), VeteranoCamarada(), PegandoOJeito()]

    def criar_especial(self):
        return Calourada()

    # Gimmick: os períodos. A cada 10 níveis o calouro avança um período e fica um pouco mais forte.
    NIVEIS_POR_PERIODO = 10
    DANO_POR_PERIODO = 0.05
    VELOCIDADE_POR_PERIODO = 0.03

    @property
    def periodo(self):
        return 1 + (self.nivel - 1) // self.NIVEIS_POR_PERIODO

    def _redefinir_atributos(self):
        super()._redefinir_atributos()
        self.mult_dano *= 1 + self.DANO_POR_PERIODO * (self.periodo - 1)
        self.mult_velocidade *= 1 + self.VELOCIDADE_POR_PERIODO * (self.periodo - 1)

    def ao_subir_de_nivel(self, jogo):
        super().ao_subir_de_nivel(jogo)
        if (self.nivel - 1) % self.NIVEIS_POR_PERIODO == 0:
            jogo.anunciar(f"{self.periodo}º período!", 3)


class CaraDaCarona(Jogador):
    NOME = "Cara da Carona"
    COR = (40, 110, 220)
    DESCRICAO = "Todo mundo quer carona. Arranca o fusquinha azul e buzina até abrir caminho."
    FRASE = "O herói nunca está atrasado, ele chega na hora que deve chegar"
    VIDA = 65
    VELOCIDADE = 195
    IMAGEM = "sprites/cara_da_carona.png"
    PASTA_SPRITE = "cara_da_carona"
    RETRATO = "retratos/cara_da_carona.png"
    ROSTO = "rostos/cara_da_carona.png"
    ARTE_DO_ESPECIAL = "especiais/cara_da_carona.png"

    def criar_arma_inicial(self):
        return FuscaAzul()

    def criar_habilidades(self):
        return [Buzina(), Lotacao(), FeNoFusca()]

    def criar_especial(self):
        return Buzinaco()


CLASSES = (Otaku, Programador, MestreDeRPG, Monitor, Gamer, Calouro, CaraDaCarona)
