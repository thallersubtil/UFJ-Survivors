"""As 21 habilidades das classes (3 por classe). Aparecem nas cartas de nível e têm 3 níveis.

Números de partida: o balanceamento (marco M5 do plano do semestre) ajusta. Cada uma tem o próprio ícone em
assets/icones/: o chibi da classe com o objeto da habilidade (os do M6 refeitos em 30/11/2026, aprovados pelo Thaller).
"""

from jogo.coletaveis.coletaveis import PilhaCarregada
from jogo.config import Cor
from jogo.efeitos import (AbordagemDaLotacao, AnelDeLevelUp, EstouroDeSpoiler, EstouroDoPrazo, MiraDoDestino,
                          OndaDaBuzina, OndaDoPlantao, PulsoDeCura, SeloDeImobilizar, TextoFlutuante)
from jogo.jogador.bonus import BonusTemporario
from jogo.jogador.habilidade import Habilidade
from jogo.nucleo.recursos import Recursos


def avisar(jogo, jogador, texto, cor=Cor.DESTAQUE, tamanho=20):
    jogo.adicionar(TextoFlutuante(texto, jogador.posicao - (0, 70), cor, tamanho, duracao=1.2))


class HabilidadeComRelogio(Habilidade):
    """Habilidade que confere a partida de tempos em tempos (contar ajudantes, inimigos perto...), em vez de a
    cada quadro. Quem herda implementa `conferir`."""

    INTERVALO_DE_CONFERENCIA = 0.4

    def __init__(self):
        super().__init__()
        self._relogio = 0.0

    def atualizar(self, dt, jogador, jogo):
        self._relogio -= dt
        if self._relogio <= 0:
            self._relogio = self.INTERVALO_DE_CONFERENCIA
            self.conferir(jogador, jogo)

    def conferir(self, jogador, jogo):
        """O que a habilidade confere a cada INTERVALO_DE_CONFERENCIA segundos."""


# ---------------------------------------------------------------- Otaku

class Spoiler(Habilidade):
    """Kit da Mio (Omen): quem leva o lightstick pode levar um spoiler junto. Spoiler que mata adianta o especial."""
    NOME = "Spoiler"
    ICONE = "icones/spoiler.png"
    CHANCE = (0.10, 0.15, 0.20)
    DANO = (20, 25, 30)              # 200/250/300% (1% = 0,1, como o lightstick)
    ESPERA = 1 / 6                   # no máximo um spoiler a cada 10 quadros
    ADIANTA_O_ESPECIAL = 1.0         # segundos a menos na recarga do especial a cada eliminação por spoiler
    DESCRICAO = "Cada acerto do lightstick tem 10% de chance de soltar um spoiler, que fere o inimigo; " \
                "eliminar com spoiler adianta o especial em 1 s."
    MELHORIAS = ("15% de chance; spoiler mais forte.", "20% de chance; spoiler ainda mais forte.")

    def __init__(self):
        super().__init__()
        self._espera = 0.0

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem dos acertos do lightstick."""

    def atualizar(self, dt, jogador, jogo):
        self._espera = max(0.0, self._espera - dt)

    def ao_acertar_com_a_arma_inicial(self, inimigo, jogador, jogo):
        if self._espera > 0 or not inimigo.ativo or jogo.rng.random() >= jogador.chance(self.valor(self.CHANCE)):
            return
        self._espera = self.ESPERA
        jogo.adicionar(EstouroDeSpoiler(inimigo, self.valor(self.DANO) * jogador.multiplicador_dano,
                                        lambda: jogador.especial.adiantar_segundos(self.ADIANTA_O_ESPECIAL)))


class OmaeWaMouShindeiru(HabilidadeComRelogio):
    """Kit da Mio (Mama): de tempos em tempos, quem está em volta cura o aluno, e um ou outro já estava morto."""
    NOME = "Omae wa Mou Shindeiru"
    ICONE = "icones/omae_wa_mou_shindeiru.png"
    INTERVALO_DE_CONFERENCIA = 4.0
    RAIO = (100, 125, 150)
    CURA_POR_INIMIGO = 0.01
    CURA_MAXIMA = (0.10, 0.20, 0.30)
    CHANCE_DE_MORTE = 0.03           # cada inimigo comum em volta, a cada 4 s
    DESCRICAO = "A cada 4 s, cura 1% da vida por inimigo a até 100 px (até 10%); cada inimigo comum ali tem 3% de " \
                "chance de cair na hora."
    MELHORIAS = ("Alcance de 125 px; cura até 20%.", "Alcance de 150 px; cura até 30%.")

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem a cada 4 s."""

    def conferir(self, jogador, jogo):
        perto = [i for i in jogo.inimigos_proximos(jogador.posicao, self.valor(self.RAIO)) if i.ALVO_DA_MIRA]
        if not perto:
            return
        jogador.curar(jogador.vida_maxima * min(self.valor(self.CURA_MAXIMA), self.CURA_POR_INIMIGO * len(perto)))
        jogo.adicionar(PulsoDeCura(jogador, self.valor(self.RAIO)))
        for inimigo in perto:
            if inimigo.MORTE_INSTANTANEA and jogo.rng.random() < jogador.chance(self.CHANCE_DE_MORTE):
                avisar(jogo, inimigo, "NANI?!", (255, 120, 200), 18)
                jogo.adicionar(MiraDoDestino(inimigo.posicao))
                jogo.causar_dano(inimigo, inimigo.vida * 2)


class PrimeiraFila(Habilidade):
    """Kit da Mio (Cheerful Laugh): na primeira fila do show, quem chega perto apanha muito mais."""
    NOME = "Primeira Fila"
    ICONE = "icones/primeira_fila.png"
    DISTANCIA = 150
    BONUS = (1.0, 1.5, 2.0)          # dano a mais em quem está colado; cai até 0 a 150 px, sem salto na borda
    DESCRICAO = "Inimigos a menos de 150 px levam mais dano quanto mais perto estiverem: até +100% colados."
    MELHORIAS = ("Até +150% colados.", "Até +200% colados.")

    def aplicar(self, jogador):
        """Nada fixo: o bônus depende da distância de cada inimigo."""

    def multiplicar_dano(self, dano, inimigo, jogador):
        distancia = inimigo.posicao.distance_to(jogador.posicao)
        if distancia >= self.DISTANCIA:
            return dano
        return dano * (1 + (1 - distancia / self.DISTANCIA) * self.valor(self.BONUS))


# ---------------------------------------------------------------- Programador

class PatoDeBorracha(Habilidade):
    """Kit da Towa (Devil's Familiar Bibi): o pato de borracha do debug anda com o Programador, junta notas e
    moedas, atira bolhas e deixa cair café. Com café na garrafa, o teclado e a Virada de Noite batem 1,2x."""
    NOME = "Pato de Borracha"
    ICONE = "icones/pato_de_borracha.png"
    DANO = (10, 17, 23)              # cada bolha: 75/125/175% do teclado no nível 1
    BONUS_DO_CAFE = 1.2
    DESCRICAO = "Um pato de borracha passeia com você, junta notas e moedas, atira 3 bolhas a cada 3 s e deixa " \
                "cair café. Com café na garrafa, o teclado e a Virada de Noite batem 20% mais forte."
    MELHORIAS = ("Bolhas mais fortes.", "Bolhas ainda mais fortes.")

    def __init__(self):
        super().__init__()
        self.pato = None

    def aplicar(self, jogador):
        """Nada fixo: o pato entra em campo."""

    def atualizar(self, dt, jogador, jogo):
        from jogo.ajudantes.ajudantes import PatoDeBorrachaVoando
        if self.pato is None or not self.pato.ativo:
            self.pato = PatoDeBorrachaVoando(jogador, self.valor(self.DANO))
            jogo.adicionar(self.pato)
        self.pato.dano = self.valor(self.DANO)
        if jogador.especial.tem_cafe:
            jogador.adicionar_bonus(BonusTemporario("cafe_na_garrafa", "cafe", self.BONUS_DO_CAFE, 0.2))


class CodigoOtimizado(Habilidade):
    """Kit da Towa (Apex Shooter): todo ataque de projétil bate mais forte e pode deixar o inimigo um pouco mais
    lento (acumula até a metade da velocidade). Golpes corpo a corpo, áreas e ajudantes não contam."""
    NOME = "Código Otimizado"
    ICONE = "icones/codigo_otimizado.png"
    BONUS = (1.10, 1.20, 1.30)
    CHANCE_DE_LENTIDAO = 0.20        # a wiki não dá a chance
    LENTIDAO = 0.02
    PISO = 0.50
    DURACAO = 10.0
    DESCRICAO = "Projéteis dão +10% de dano; cada acerto de projétil tem 20% de chance de deixar o inimigo 2% " \
                "mais lento por 10 s (acumula até a metade da velocidade)."
    MELHORIAS = ("Projéteis dão +20% de dano.", "Projéteis dão +30% de dano.")

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem dos projéteis."""

    def multiplicar_dano_de_projetil(self, dano, jogador):
        return dano * self.valor(self.BONUS)

    def ao_acertar_com_projetil(self, inimigo, jogador, jogo):
        if inimigo.ativo and jogo.rng.random() < jogador.chance(self.CHANCE_DE_LENTIDAO):
            inimigo.acumular_lentidao(self.LENTIDAO, self.PISO, self.DURACAO)


class Deadline(Habilidade):
    """Kit da Towa (Mad Devilish): com inimigo colado, o prazo aperta; quando a barra enche, ela estoura em volta do
    Programador e joga todo mundo longe."""
    NOME = "Deadline"
    ICONE = "icones/deadline.png"
    RAIO = (50, 60, 70)              # da borda do corpo do aluno
    ENCHE_POR_SEGUNDO = 25           # a wiki não diz quão rápido enche
    MAXIMO = 100
    DANO = (20, 23, 27)              # 150/175/200% do teclado no nível 1
    RAIO_DO_ESTOURO = 150
    EMPURRAO = 420
    DESCRICAO = "Com inimigos a até 50 px, o prazo aperta; com a barra cheia, ele estoura em volta de você e " \
                "joga todos longe."
    MELHORIAS = ("Aperta a até 60 px; estouro mais forte.", "Aperta a até 70 px; estouro ainda mais forte.")

    def __init__(self):
        super().__init__()
        self.prazo = 0.0

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem de deixar os inimigos chegarem perto."""

    def atualizar(self, dt, jogador, jogo):
        raio = self.valor(self.RAIO) + jogador.raio
        if any(i.ALVO_DA_MIRA for i in jogo.inimigos_proximos(jogador.posicao, raio)):
            self.prazo = min(self.MAXIMO, self.prazo + self.ENCHE_POR_SEGUNDO * dt)
        if self.prazo >= self.MAXIMO:
            self.estourar(jogador, jogo)

    def estourar(self, jogador, jogo):
        dano = self.valor(self.DANO) * jogador.multiplicador_dano
        for inimigo in jogo.inimigos_proximos(jogador.posicao, self.RAIO_DO_ESTOURO):
            jogo.causar_dano(inimigo, dano, forte=True)
            inimigo.empurrar(inimigo.posicao - jogador.posicao, self.EMPURRAO)
        jogo.adicionar(EstouroDoPrazo(jogador, self.RAIO_DO_ESTOURO))
        avisar(jogo, jogador, "DEADLINE!", (255, 90, 70))
        self.prazo = 0.0

    @property
    def contador(self):
        return f"PRAZO {int(self.prazo)}%"


# ---------------------------------------------------------------- Mestre de RPG

class CriticoNatural(Habilidade):
    """Kit da Bae (Rat's Ninja Way): depois de um crítico, o Mestre rola o crítico de novo; se sair, o golpe vira
    um crítico natural, bem mais forte. Vale para todas as armas."""
    NOME = "Crítico Natural"
    ICONE = "icones/critico_natural.png"
    ESTENDIDO = (3.0, 4.0, 5.0)      # 2x/3x/4x do HoloCure, na escala do nosso crítico (2x em vez de 1,5x)
    DESCRICAO = "Depois de um crítico, rola o crítico de novo: se sair, o golpe dá 3x o dano em vez de 2x."
    MELHORIAS = ("O crítico natural dá 4x o dano.", "O crítico natural dá 5x o dano.")

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem dos críticos."""

    def multiplicar_critico(self, multiplicador, inimigo, jogador, jogo):
        if jogo.rng.random() >= jogador.chance(jogador.chance_de_critico):
            return multiplicador
        avisar(jogo, inimigo, "CRÍTICO NATURAL!", (255, 214, 90), 16)
        return multiplicador - jogador.MULT_CRITICO + self.valor(self.ESTENDIDO)


class ImobilizarPessoa(Habilidade):
    """Kit da Bae (Down Under): cada golpe pode prender o inimigo no lugar por 2 s com uma magia de imobilizar.
    Chefes e mini-chefes resistem (tenacidade)."""
    NOME = "Imobilizar Pessoa"
    ICONE = "icones/imobilizar_pessoa.png"
    CHANCE = (0.10, 0.15, 0.20)
    DURACAO = 2.0
    DESCRICAO = "Cada golpe tem 10% de chance de prender o inimigo no lugar por 2 s."
    MELHORIAS = ("15% de chance.", "20% de chance.")

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem dos golpes."""

    def ao_acertar(self, inimigo, jogador, jogo):
        if not inimigo.ativo or inimigo.travado > 0 or inimigo.TENACIDADE >= 1:
            return
        if jogo.rng.random() < jogador.chance(self.valor(self.CHANCE)):
            inimigo.travar(self.DURACAO)
            jogo.adicionar(SeloDeImobilizar(inimigo, self.DURACAO))


class OMestreManda(Habilidade):
    """Kit da Bae (Harbinger of Chaos): mais chance de crítico; de vez em quando, o crítico adianta o especial."""
    NOME = "O Mestre Manda"
    ICONE = "icones/o_mestre_manda.png"
    CRITICO = (0.10, 0.20, 0.30)
    CHANCE_DE_ADIANTAR = 0.10        # a wiki não dá o número
    ADIANTA_O_ESPECIAL = 1.0
    DESCRICAO = "+10% de chance de crítico; cada crítico tem 10% de chance de adiantar o especial em 1 s."
    MELHORIAS = ("+20% de chance de crítico.", "+30% de chance de crítico.")

    def aplicar(self, jogador):
        jogador.chance_critico += self.valor(self.CRITICO)

    def ao_critico(self, inimigo, jogador, jogo):
        if jogo.rng.random() < self.CHANCE_DE_ADIANTAR:
            jogador.especial.adiantar_segundos(self.ADIANTA_O_ESPECIAL)


# ---------------------------------------------------------------- Monitor

class AlunoOuvinte(Habilidade):
    """Kit da Sora (Ankimo): um aluno ouvinte corre até o inimigo mais perto do Monitor e o empurra para longe; o
    empurrado pode ficar parado 3 s. No caminho, ele junta notas e moedas."""
    NOME = "Aluno Ouvinte"
    ICONE = "icones/aluno_ouvinte.png"
    DANO = (13, 19, 25)              # 50/75/100% (1% = 0,25, como a caneta)
    VELOCIDADE = (1.5, 1.75, 2.0)    # vezes a velocidade do Monitor
    CHANCE_DE_PRENDER = (0.20, 0.25, 0.30)
    PRESO = 3.0
    DESCRICAO = "Um aluno ouvinte corre até o inimigo mais perto e o empurra para longe (20% de chance de deixá-lo " \
                "parado 3 s); no caminho, junta notas e moedas."
    MELHORIAS = ("Mais rápido e mais forte; 25% de chance de prender.",
                 "Ainda mais rápido e forte; 30% de chance de prender.")

    def __init__(self):
        super().__init__()
        self.ouvinte = None

    def aplicar(self, jogador):
        """Nada fixo: o ouvinte entra em campo."""

    def atualizar(self, dt, jogador, jogo):
        from jogo.ajudantes.ajudantes import AlunoOuvinteCorrendo
        if self.ouvinte is None or not self.ouvinte.ativo:
            self.ouvinte = AlunoOuvinteCorrendo(jogador)
            jogo.adicionar(self.ouvinte)
        self.ouvinte.dano = self.valor(self.DANO)
        self.ouvinte.fator_de_velocidade = self.valor(self.VELOCIDADE)
        self.ouvinte.chance_de_prender = self.valor(self.CHANCE_DE_PRENDER)
        self.ouvinte.preso = self.PRESO


class PlantaoDeDuvidas(Habilidade):
    """Kit da Sora (Idol Healing): toda vez que o Monitor se cura, quem está em volta apanha, mais forte quanto
    maior a cura. A regeneração contínua não conta."""
    NOME = "Plantão de Dúvidas"
    ICONE = "icones/plantao_de_duvidas.png"
    RAIO = (100, 125, 150)
    DANO = (31, 38, 44)              # 125/150/175% (1% = 0,25, como a caneta)...
    DANO_POR_VIDA = 0.5              # ...mais 2% por ponto de vida curado
    ESPERA = 0.25                    # curas seguidas viram um pulso só
    DESCRICAO = "Toda vez que você se cura, os inimigos a até 100 px levam dano, mais forte quanto maior a cura."
    MELHORIAS = ("Alcance de 125 px; mais dano.", "Alcance de 150 px; ainda mais dano.")

    def __init__(self):
        super().__init__()
        self._espera = 0.0
        self._cura_guardada = 0.0

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem das curas."""

    def atualizar(self, dt, jogador, jogo):
        self._espera = max(0.0, self._espera - dt)
        if self._cura_guardada > 0 and self._espera <= 0:
            self.pulsar(jogador, jogo)

    def ao_ser_curado(self, cura, jogador, jogo):
        self._cura_guardada += cura
        if self._espera <= 0:
            self.pulsar(jogador, jogo)

    def pulsar(self, jogador, jogo):
        raio = self.valor(self.RAIO)
        dano = (self.valor(self.DANO) + self.DANO_POR_VIDA * self._cura_guardada) * jogador.multiplicador_dano
        for inimigo in jogo.inimigos_proximos(jogador.posicao, raio):
            jogo.causar_dano(inimigo, dano, inimigo.posicao - jogador.posicao)
        jogo.adicionar(OndaDoPlantao(jogador, raio))
        self._cura_guardada = 0.0
        self._espera = self.ESPERA


class Gabarito(Habilidade):
    """Kit da Sora (You're The Enemy, Then): o Monitor tem o gabarito, sabe onde o inimigo erra e marca com um X.
    O marcado apanha mais e, ao morrer, pode curar o Monitor."""
    NOME = "Gabarito"
    ICONE = "icones/gabarito.png"
    CHANCE = (0.10, 0.15, 0.20)
    DANO_EXTRA = (0.25, 0.33, 0.50)
    DURACAO_DA_MARCA = 5.0
    MAXIMO_DE_MARCADOS = 13
    CHANCE_DE_CURA = (0.20, 0.25, 0.30)   # quem morre marcado pode curar o aluno...
    CURA = (2, 3, 4)                       # ...estes pontos de vida
    DESCRICAO = "10% de chance de marcar o inimigo com um X (até 13 de cada vez): ele leva 25% a mais de dano e, " \
                "ao morrer, tem 20% de chance de te curar 2 de vida."
    MELHORIAS = ("15% de chance; o marcado leva 33% a mais e cura 3.", "20% de chance; o marcado leva 50% a mais e cura 4.")

    def aplicar(self, jogador):
        """Nada fixo: a marca sai nos acertos."""

    def ao_acertar(self, inimigo, jogador, jogo):
        if inimigo.marcado or jogo.rng.random() >= jogador.chance(self.valor(self.CHANCE)):
            return
        if sum(1 for e in jogo.inimigos if e.marcado) >= self.MAXIMO_DE_MARCADOS:
            return
        inimigo.marcar_com_x(self.DURACAO_DA_MARCA, self.valor(self.DANO_EXTRA))

    def ao_eliminar(self, inimigo, jogador, jogo):
        if inimigo.marcado and jogo.rng.random() < jogador.chance(self.valor(self.CHANCE_DE_CURA)):
            jogador.curar(self.valor(self.CURA))


# ---------------------------------------------------------------- Gamer

class PilhaNova(Habilidade):
    """Kit da Roboco (Battery Charged): quem morre pode deixar uma pilha. Pegar a pilha dá experiência extra e dá um
    choque nos inimigos em volta. O Ímã também puxa as pilhas."""
    NOME = "Pilha Nova"
    ICONE = "icones/pilha_nova.png"
    CHANCE = (0.10, 0.15, 0.20)
    EXPERIENCIA_EXTRA = (0.50, 0.75, 1.00)   # da experiência de quem morreu
    DESCRICAO = "Cada inimigo eliminado tem 10% de chance de deixar uma pilha: ela dá +50% da experiência dele e " \
                "dá um choque nos inimigos em volta."
    MELHORIAS = ("15% de chance; +75% de experiência.", "20% de chance; +100% de experiência.")

    def aplicar(self, jogador):
        """Nada fixo: as pilhas caem das eliminações."""

    def ao_eliminar(self, inimigo, jogador, jogo):
        if jogo.rng.random() < jogador.chance(self.valor(self.CHANCE)):
            experiencia = max(1, round(inimigo.valor_em_experiencia * self.valor(self.EXPERIENCIA_EXTRA)))
            jogo.adicionar(PilhaCarregada(inimigo.posicao, experiencia))


class NivelDoJogador(Habilidade):
    """Kit da Roboco (Hi-Level): o Gamer fica mais forte a cada nível e mais certeiro a cada 10."""
    NOME = "Nível do Jogador"
    ICONE = "icones/nivel_do_jogador.png"
    DANO_POR_NIVEL = (0.010, 0.011, 0.012)
    CRITICO_A_CADA_10 = (0.03, 0.04, 0.05)
    DESCRICAO = "+1% de dano por nível do aluno e +3% de chance de crítico a cada 10 níveis."
    MELHORIAS = ("+1,1% de dano por nível; +4% de crítico a cada 10.", "+1,2% de dano por nível; +5% de crítico a cada 10.")

    def aplicar(self, jogador):
        jogador.mult_dano *= 1 + self.valor(self.DANO_POR_NIVEL) * jogador.nivel
        jogador.chance_critico += self.valor(self.CRITICO_A_CADA_10) * (jogador.nivel // 10)


class LevelUp(Habilidade):
    """Kit da Roboco (Robo-Discharge): a cada nível ganho, um anel elétrico envolve o Gamer por 5 s e fere quem
    encosta. Vale do próximo nível depois de pegar a carta."""
    NOME = "LEVEL UP!"
    ICONE = "icones/level_up.png"
    DURACAO = 5.0
    DANO = (13, 16.25, 19.5)             # 100/125/150% (1% = 0,13, como o Controle)...
    DANO_POR_NIVEL = 0.13                # ...mais 1% por nível do aluno
    RAIO = (90, 112, 162)                # 25% maior no nível 2 e 80% no 3
    DESCRICAO = "A cada nível ganho, um anel elétrico te envolve por 5 s e fere quem encosta, mais forte quanto " \
                "maior o seu nível."
    MELHORIAS = ("Anel 25% maior e mais forte.", "Anel 80% maior e ainda mais forte.")

    def aplicar(self, jogador):
        """Nada fixo: o anel sai a cada nível."""

    def ao_subir_de_nivel(self, jogador, jogo):
        dano = (self.valor(self.DANO) + self.DANO_POR_NIVEL * jogador.nivel) * jogador.multiplicador_dano
        jogo.adicionar(AnelDeLevelUp(jogador, self.valor(self.RAIO), dano, self.DURACAO))
        avisar(jogo, jogador, "LEVEL UP!", (90, 170, 255), 22)


# ---------------------------------------------------------------- Calouro

class AprendendoRapido(HabilidadeComRelogio):
    """Kit da Mumei (Civilization): quanto mais gente na tela, mais o calouro aprende (e bate); e cada 100
    eliminações da partida somam mais um pouco."""
    NOME = "Aprendendo Rápido"
    ICONE = "icones/sede_de_aprender.png"
    POR_INIMIGO = (0.010, 0.015, 0.020)
    MAXIMO = (1.00, 1.20, 1.50)
    POR_CEM_ELIMINACOES = 0.01
    DESCRICAO = "+1% de dano por inimigo na tela (até +100%) e +1% a cada 100 inimigos eliminados na partida."
    MELHORIAS = ("+1,5% por inimigo na tela (até +120%).", "+2% por inimigo na tela (até +150%).")

    def aplicar(self, jogador):
        """Nada fixo: o bônus depende de quem está na tela."""

    def conferir(self, jogador, jogo):
        tela = jogo.camera.retangulo
        na_tela = sum(1 for inimigo in jogo.inimigos if inimigo.ALVO_DA_MIRA and tela.collidepoint(inimigo.posicao))
        bonus = min(self.valor(self.MAXIMO), na_tela * self.valor(self.POR_INIMIGO))
        bonus += self.POR_CEM_ELIMINACOES * (jogo.placar.eliminacoes // 100)
        if bonus > 0:
            jogador.adicionar_bonus(BonusTemporario("aprendendo", "dano", 1 + bonus, self.INTERVALO_DE_CONFERENCIA + 0.2))


class VeteranoCamarada(Habilidade):
    """Kit da Mumei (Friend): um veterano anda junto e usa a arma inicial do calouro e, nos níveis seguintes, mais 1
    e 2 armas sorteadas das que ele carrega, com 50/65/80% da força."""
    NOME = "Veterano Camarada"
    ICONE = "icones/veterano_camarada.png"
    FORCA = (0.50, 0.65, 0.80)
    VAGAS = (0, 1, 2)                # armas emprestadas além da inicial
    DESCRICAO = "Um veterano anda com você e usa a sua arma inicial com 50% da força."
    MELHORIAS = ("O veterano também usa outra arma sua, sorteada, e bate com 65% da força.",
                 "O veterano usa mais uma arma sua e bate com 80% da força.")

    def __init__(self):
        super().__init__()
        self.veterano = None

    def aplicar(self, jogador):
        """Nada fixo: o veterano entra em campo."""

    def atualizar(self, dt, jogador, jogo):
        from jogo.ajudantes.ajudantes import Veterano
        if self.veterano is None or not self.veterano.ativo:
            self.veterano = Veterano(jogador, jogador.criar_arma_inicial())
            jogo.adicionar(self.veterano)
        self.veterano.forca = self.valor(self.FORCA)
        self.veterano.vagas = self.valor(self.VAGAS)


class PegandoOJeito(Habilidade):
    """Kit da Mumei (Bloodthirsty): cada eliminação conta; a cada 20, o calouro pega o jeito, cura 10% da vida e bate
    mais forte por 10 s."""
    NOME = "Pegando o Jeito"
    ICONE = "icones/pegando_o_jeito.png"
    ELIMINACOES = 20
    CURA = 0.10
    BONUS = (0.30, 0.45, 0.60)
    DURACAO = 10.0
    DESCRICAO = "A cada 20 inimigos eliminados, cura 10% da vida e ganha +30% de dano por 10 s."
    MELHORIAS = ("+45% de dano.", "+60% de dano.")

    def __init__(self):
        super().__init__()
        self.eliminacoes = 0

    def aplicar(self, jogador):
        """Nada fixo: o efeito vem das eliminações."""

    def ao_eliminar(self, inimigo, jogador, jogo):
        self.eliminacoes += 1
        if self.eliminacoes < self.ELIMINACOES:
            return
        self.eliminacoes = 0
        jogador.curar(jogador.vida_maxima * self.CURA)
        jogador.adicionar_bonus(BonusTemporario("pegando_o_jeito", "dano", 1 + self.valor(self.BONUS), self.DURACAO))
        avisar(jogo, jogador, "PEGOU O JEITO!", (250, 200, 40), 20)

    @property
    def contador(self):
        return f"JEITO {self.eliminacoes}/{self.ELIMINACOES}"


# ---------------------------------------------------------------- Cara da Carona

class Buzina(Habilidade):
    """Kit da Subaru (Duck Whisper): a cada 10 s, uma buzinada em volta. Quem está mais perto leva mais (até 4x
    colado) e, a menos de 75 px, fica atordoado 2 s."""
    NOME = "Buzina"
    ICONE = "icones/buzina.png"
    INTERVALO = 10.0
    ALCANCE = 180                    # a força cai até aqui, depois dos 20 px colados
    COLADO = 20
    DANO = (12.5, 18.75, 25)         # 100/150/200% (1% = 0,125, como o Fusca)
    REFORCO_NO_CENTRO = 3            # colado: dano x (1 + 3) = 4x
    ATORDOAMENTO = 2.0
    RAIO_DO_ATORDOAMENTO = 75
    DESCRICAO = "A cada 10 s, uma buzinada em volta fere (até 4x mais forte colado) e atordoa 2 s quem está perto."
    MELHORIAS = ("Buzinada 50% mais forte.", "Buzinada com o dobro de dano.")

    def __init__(self):
        super().__init__()
        self._espera = self.INTERVALO

    @property
    def raio(self):
        return self.ALCANCE + self.COLADO

    def aplicar(self, jogador):
        """Nada fixo: a buzina toca de tempos em tempos."""

    def multiplicador_da_distancia(self, distancia):
        """1 + 3 x (180 - max(0, d - 20)) / 180: 4x até 20 px, caindo até 1x na borda (200 px)."""
        perto = max(0.0, self.ALCANCE - max(0.0, distancia - self.COLADO)) / self.ALCANCE
        return 1 + self.REFORCO_NO_CENTRO * perto

    def atualizar(self, dt, jogador, jogo):
        self._espera -= dt
        if self._espera > 0:
            return
        self._espera = self.INTERVALO
        base = self.valor(self.DANO) * jogador.multiplicador_dano
        for inimigo in jogo.inimigos_proximos(jogador.posicao, self.raio):
            distancia = inimigo.posicao.distance_to(jogador.posicao)
            jogo.causar_dano(inimigo, base * self.multiplicador_da_distancia(distancia), inimigo.posicao - jogador.posicao)
            if distancia <= self.RAIO_DO_ATORDOAMENTO:
                inimigo.travar(self.ATORDOAMENTO)
        jogo.adicionar(OndaDaBuzina(jogador, self.raio))
        Recursos.tocar("buzina", 0.4)


class Lotacao(Habilidade):
    """Kit da Subaru (Oozora Police): a cada 15 s entram 2 caronas no fusca (até 4/6/8). Quando um inimigo comum
    encosta no Cara da Carona, um carona desce: o encostão não dói e todo inimigo comum a 60 px cai na hora.
    Golpe de chefe, de mini-chefe e projétil passam (como no HoloCure, a algema não pega o que vem de longe)."""
    NOME = "Lotação"
    ICONE = "icones/carro_lotado.png"
    INTERVALO = 15.0
    POR_VEZ = 2
    MAXIMO = (4, 6, 8)
    RAIO = 60
    DESCRICAO = "A cada 15 s entram 2 caronas (até 4). Quando um inimigo comum encosta em você, um carona desce: " \
                "o encostão não dói e quem está colado em você cai na hora (chefes, mini-chefes e projéteis não)."
    MELHORIAS = ("Até 6 caronas.", "Até 8 caronas.")

    def __init__(self):
        super().__init__()
        self.caronas = 0
        self._espera = self.INTERVALO

    def aplicar(self, jogador):
        """Nada fixo: os caronas chegam com o tempo."""

    def atualizar(self, dt, jogador, jogo):
        self._espera -= dt
        if self._espera <= 0:
            self._espera = self.INTERVALO
            self.caronas = min(self.valor(self.MAXIMO), self.caronas + self.POR_VEZ)

    def ao_ser_atingido(self, dano, jogador, jogo, atacante=None):
        if dano <= 0 or self.caronas <= 0 or atacante is None or not atacante.MORTE_INSTANTANEA:
            return dano
        self.caronas -= 1
        for inimigo in jogo.inimigos_proximos(jogador.posicao, self.RAIO):
            if inimigo.MORTE_INSTANTANEA:
                jogo.causar_dano(inimigo, inimigo.vida * 2 + 1, inimigo.posicao - jogador.posicao)
        jogo.adicionar(AbordagemDaLotacao(jogador, self.RAIO))
        avisar(jogo, jogador, "DESCE, CARONA!", (250, 210, 60), 20)
        return 0

    @property
    def contador(self):
        return f"CARONAS {self.caronas}/{self.valor(self.MAXIMO)}"


class FeNoFusca(Habilidade):
    """Kit da Subaru (Sunny Optimism): armas mais rápidas; cada golpe levado pode somar fé (até 10), e o encostão
    que a Lotação anulou também conta. Quando a vida zeraria, a fé toda vira 2% de vida e 0,5 s de invencibilidade
    por ponto. Vê o golpe depois de todos (ORDEM_NO_GOLPE), com o dano que de fato entraria."""
    NOME = "Fé no Fusca"
    ICONE = "icones/fe_no_fusca.png"
    PRESSA = (0.05, 0.10, 0.15)
    CHANCE = (0.20, 0.25, 0.30)
    MAXIMO = 10
    VIDA_POR_FE = 0.02
    INVENCIVEL_POR_FE = 0.5
    DESCRICAO = "Armas 5% mais rápidas. Cada golpe levado tem 20% de chance de somar fé (até 10); se a vida zerar, " \
                "a fé toda vira 2% de vida e 0,5 s de invencibilidade por ponto."
    MELHORIAS = ("Armas 10% mais rápidas e 25% de chance de fé.", "Armas 15% mais rápidas e 30% de chance de fé.")

    def __init__(self):
        super().__init__()
        self.fe = 0

    ORDEM_NO_GOLPE = 1

    def aplicar(self, jogador):
        jogador.mult_recarga /= 1 + self.valor(self.PRESSA)

    @staticmethod
    def algemado(atacante):
        """O golpe foi anulado porque a Lotação prendeu quem encostou (ele já caiu)."""
        return atacante is not None and atacante.MORTE_INSTANTANEA and not atacante.esta_vivo

    def ao_ser_atingido(self, dano, jogador, jogo, atacante=None):
        if dano <= 0 and not self.algemado(atacante):
            return dano
        if dano >= jogador.vida and self.fe > 0:
            jogador.vida = jogador.vida_maxima * self.VIDA_POR_FE * self.fe
            jogador.invencivel = max(jogador.invencivel, self.INVENCIVEL_POR_FE * self.fe)
            avisar(jogo, jogador, f"FÉ NO FUSCA! x{self.fe}", (90, 170, 255), 22)
            self.fe = 0
            return 0
        if self.fe < self.MAXIMO and jogo.rng.random() < jogador.chance(self.valor(self.CHANCE)):
            self.fe += 1
        return dano

    @property
    def contador(self):
        return f"FÉ {self.fe}/{self.MAXIMO}"


HABILIDADES = (Spoiler, OmaeWaMouShindeiru, PrimeiraFila, PatoDeBorracha, CodigoOtimizado, Deadline,
               CriticoNatural, ImobilizarPessoa, OMestreManda, AlunoOuvinte, PlantaoDeDuvidas, Gabarito,
               PilhaNova, NivelDoJogador, LevelUp, AprendendoRapido, VeteranoCamarada, PegandoOJeito,
               Buzina, Lotacao, FeNoFusca)
