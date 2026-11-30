"""Base dos ataques especiais (tecla Espaço)."""
from abc import ABC, abstractmethod

from jogo.efeitos import EntradaDoEspecial


class Especial(ABC):
    NOME = "Especial"
    DESCRICAO = ""
    ICONE = ""
    RECARGA = 60.0

    def __init__(self):
        self.restante = 0.0          # tempo até a próxima carga
        self.cargas = 1
        self._cargas_maximas = 1     # o Pendrive guarda mais cargas
        self.reforco = 1.0           # multiplica o dano do especial (Marmita do RU)

    @property
    def cargas_maximas(self):
        return self._cargas_maximas

    @cargas_maximas.setter
    def cargas_maximas(self, valor):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise ValueError("o especial guarda pelo menos 1 carga")
        self._cargas_maximas = valor
        self.cargas = min(self.cargas, valor)

    @property
    def pronto(self):
        return self.cargas > 0

    @property
    def progresso(self):
        """Quanto falta para a próxima carga (1 quando não há nada recarregando)."""
        return max(0.0, min(1.0, 1 - self.restante / self.RECARGA))

    def atualizar(self, dt, mult_recarga=1.0):
        if self.cargas < self._cargas_maximas and self.restante <= 0:
            self.restante = self.RECARGA
        if self.restante <= 0:
            return
        self.restante = max(0.0, self.restante - dt / mult_recarga)
        if self.restante <= 0 and self.cargas < self._cargas_maximas:
            self.cargas += 1
            if self.cargas < self._cargas_maximas:
                self.restante = self.RECARGA

    def usar(self, dono, jogo):
        if not self.pronto:
            return False
        self.ativar(dono, jogo)
        jogo.adicionar(EntradaDoEspecial(dono, self.NOME))
        self.cargas -= 1
        if self.restante <= 0:
            self.restante = self.RECARGA
        return True

    @abstractmethod
    def ativar(self, dono, jogo):
        """Efeito do especial."""

    def agir(self, dt, dono, jogo):
        """Chamado a cada quadro. Só especiais que duram (a Virada de Noite, que atira enquanto Espaço está apertado) usam."""

    def adiantar(self, fracao):
        """Adianta a recarga em `fracao` da RECARGA (o café caído dá um empurrão no especial)."""
        if self.restante > 0:
            self.restante = max(0.0, self.restante - self.RECARGA * fracao)

    def adiantar_segundos(self, segundos):
        """Adianta a recarga em `segundos` (o Spoiler do Otaku)."""
        self.adiantar(segundos / self.RECARGA)

    CARGA_DO_CAFE = 0.03          # quanto um copo de café adianta a recarga

    def ao_pegar_cafe(self, dono, jogo):
        """O aluno pegou um copo de café. Por padrão adianta a recarga; a Virada de Noite usa na garrafa."""
        self.adiantar(self.CARGA_DO_CAFE)

    @property
    def tem_cafe(self):
        """Se há café guardado para atirar. Só a Virada de Noite guarda (o Pato de Borracha reforça com ele)."""
        return False

    @property
    def medidor_extra(self):
        """Um medidor a mais no HUD, como (valor, máximo, cor), ou None. Só a Virada de Noite tem (o café)."""
        return None
