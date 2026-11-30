"""Bases das armas. O Jogador contém uma lista de Armas (composição)."""
from abc import ABC, abstractmethod
from numbers import Real

import pygame


class Arma(ABC):
    NOME = "Arma"
    DESCRICAO = ""
    ICONE = ""
    NIVEL_MAXIMO = 4           # poucos níveis, cada um pesa; o último é a forma suprema da arma
    ATRIBUTOS = {}
    MELHORIAS = ()
    PRECO_DESBLOQUEIO = 0      # > 0: só aparece nas cartas depois de comprado no Centro Acadêmico
    EXCLUSIVA = False          # arma inicial de uma classe: só ela tem; não aparece nas cartas nem entra em colab
    EMPRESTAVEL = True         # o Veterano Camarada pode usar uma cópia (as colabs não)

    PESO = 1.0                 # chance relativa de aparecer nas cartas
    MAX_CARIMBOS = 3           # vezes que a Bigorna pode afiar esta arma
    BONUS_CARIMBO = 0.15       # +15% de dano por carimbo
    COR_SUPREMA = (255, 214, 90)   # contorno do que a arma solta quando está no nível máximo

    def __init__(self):
        self._nivel = 1
        self.carimbos = 0
        self.reforco = 1.0         # multiplica o dano (Marmita do RU, na arma inicial)

    @classmethod
    def liberada(cls, desbloqueios):
        """Se pode aparecer nas cartas, dado o conjunto de nomes de classes desbloqueadas."""
        return cls.PRECO_DESBLOQUEIO <= 0 or cls.__name__ in desbloqueios

    @property
    def nivel(self):
        return self._nivel

    @nivel.setter
    def nivel(self, valor):
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise TypeError("o nível deve ser um número inteiro")
        if not 1 <= valor <= self.NIVEL_MAXIMO:
            raise ValueError(f"o nível de {self.NOME} vai de 1 a {self.NIVEL_MAXIMO}")
        self._nivel = valor

    @property
    def no_maximo(self):
        return self._nivel >= self.NIVEL_MAXIMO

    @property
    def emprestavel(self):
        """Se o Veterano Camarada pode copiar esta arma do aluno: nem colab nem arma exclusiva de classe."""
        return self.EMPRESTAVEL and not self.EXCLUSIVA

    @property
    def aura(self):
        """Cor do contorno da forma suprema (nível máximo), ou None antes disso."""
        return self.COR_SUPREMA if self.no_maximo else None

    def lancar(self, jogo, entidade):
        """Põe no jogo o que a arma cria (projétil, ajudante, efeito), já com o visual do nível dela."""
        entidade.aura = self.aura
        jogo.adicionar(entidade)
        return entidade

    def subir_nivel(self):
        self.nivel = self._nivel + 1
        self.ao_subir_nivel()

    def ao_subir_nivel(self):
        """Gancho para armas que precisam reagir à melhoria."""

    def valor(self, atributo):
        valor = self.ATRIBUTOS[atributo][self._nivel - 1]
        if atributo == "dano":
            valor *= (1 + self.BONUS_CARIMBO * self.carimbos) * self.reforco
        return valor

    @property
    def pode_afiar(self):
        return self.carimbos < self.MAX_CARIMBOS

    def descricao_proxima(self):
        return "" if self.no_maximo else self.MELHORIAS[self._nivel - 1]

    @abstractmethod
    def atualizar(self, dt, jogo, dono):
        """Avança a arma; é aqui que ela ataca."""

    def apressar(self, segundos):
        """A Rodada Extra do Mestre: quem espera a recarga ataca em no máximo `segundos`. Armas que agem o tempo
        todo, no próprio ritmo, não esperam nada e ignoram."""

    def ao_remover(self, jogo):
        """Chamado quando a arma sai do jogador (por exemplo, virou colab)."""

    @property
    def fracao_de_recarga(self):
        """Quanto da recarga já passou (0 a 1) para o HUD, ou None se a arma não espera para atirar."""
        return None

    def __str__(self):
        return f"{self.NOME} (nível {self._nivel})"

    @staticmethod
    def rumo_do_ataque(jogo, dono, alcance, origem=None):
        """Para onde atacar: o inimigo mais perto dentro do alcance ou, sem ninguém, a direção da mira. A arma
        nunca para de atacar, como no HoloCure."""
        origem = dono.posicao if origem is None else origem
        alvo = jogo.inimigo_mais_proximo(origem, alcance)
        if alvo is not None and alvo.posicao.distance_squared_to(origem) > 0:
            return (alvo.posicao - origem).normalize()
        return pygame.Vector2(dono.direcao_mira)


class ArmaDeDisparo(Arma, ABC):
    """Arma que dispara e espera a recarga para disparar de novo. Não gasta nada: só o tempo. Dispara mesmo sem
    inimigo por perto (na direção da mira), como no HoloCure."""

    ESPERA_MINIMA = 0.1            # nem a Rodada Extra do Mestre faz a arma atacar mais rápido que isto

    def __init__(self):
        super().__init__()
        self._espera = 0.0         # segundos até o próximo disparo
        self._recarga_atual = 0.0  # quanto durava a espera quando ela começou (para o HUD)

    @property
    def espera(self):
        """Segundos que faltam para o próximo disparo."""
        return self._espera

    @espera.setter
    def espera(self, valor):
        if isinstance(valor, bool) or not isinstance(valor, Real):
            raise TypeError("a espera deve ser um número")
        if valor < 0:
            raise ValueError("a espera não pode ser negativa")
        self._espera = float(valor)
        self._recarga_atual = max(self._recarga_atual, self._espera) if self._espera > 0 else 0.0

    @property
    def fracao_de_recarga(self):
        return 1.0 if self._recarga_atual <= 0 else 1 - self._espera / self._recarga_atual

    def apressar(self, segundos):
        self.espera = min(self._espera, segundos)

    def atualizar(self, dt, jogo, dono):
        self.espera = max(0.0, self._espera - dt)
        if self._espera > 0:
            return
        self.disparar(jogo, dono)
        self.espera = max(self.ESPERA_MINIMA, self.valor("recarga") * dono.multiplicador_recarga)

    @abstractmethod
    def disparar(self, jogo, dono):
        """Cria os projéteis: no inimigo mais perto do alcance ou, sem ninguém, na direção da mira."""


class ArmaContinua(Arma, ABC):
    """Arma que age o tempo todo, no próprio ritmo: ajudantes, veículos, golpes e campos
    (Caramelo, Claude, Fusca, Wi-Fi, Apostila, Quadro Branco e as colabs)."""
