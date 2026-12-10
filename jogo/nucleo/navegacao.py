"""Como contornar os prédios: quem anda até um alvo pergunta ao Navegador para onde ir agora."""
import heapq
import math

import pygame


class Navegador:
    """Acha o caminho de um corpo redondo até um alvo, sem passar por dentro dos prédios. Usado por composição.

    Com o caminho livre, o rumo é o próprio alvo. Com um prédio na frente, procura (A*) numa grade de células o
    trajeto mais curto em que o corpo inteiro cabe e devolve o ponto mais longe dele que já dá para ver. Se o
    corpo não cabe onde o alvo está, vai até o ponto mais perto em que couber. Por economia, só refaz a conta de
    tempos em tempos.
    """

    CELULA = 32                  # lado da célula, em pixels
    FOLGA = 3                    # espaço a mais em volta do corpo
    PASSO_DA_VISTA = 12          # de quanto em quanto se confere uma reta
    REFAZER = 0.3                # segundos entre uma conta e a próxima
    REFAZER_SEM_SAIDA = 1.2      # o mesmo, quando o corpo não cabe onde o alvo está (a busca é a mais cara)
    MAX_CELULAS = 2500           # limite da busca
    PRESSA = 1.4                 # acima de 1, a busca vai mais direto ao alvo: bem menos contas, quase o mesmo caminho
    ANEIS_DE_SAIDA = 8           # até quantas células de distância procura uma livre, se estiver fora do lugar
    VIZINHAS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2)))

    def __init__(self):
        self._livres = {}        # célula -> se o corpo cabe nela
        self._mapa = None
        self._raio = None
        self._espera = 0.0
        self._caminho = []       # pontos que faltam; vazio: o alvo está à vista

    def proximo_ponto(self, origem, alvo, raio, jogo, dt):
        """Para onde andar agora, saindo de `origem`, para chegar a `alvo`."""
        self._preparar(jogo, raio)
        self._espera -= dt
        if self._espera <= 0:
            self._espera = self.REFAZER
            self._caminho = [] if self.caminho_livre(jogo, origem, alvo, raio) else self._procurar(jogo, origem, alvo)
        while len(self._caminho) > 1 and self._caminho[0].distance_to(origem) < self.CELULA / 2:
            self._caminho.pop(0)
        if not self._caminho:
            return pygame.Vector2(alvo)
        return pygame.Vector2(self._caminho[0])

    def alcanca(self, origem, destino, raio, jogo):
        """O corpo consegue andar de `origem` até `destino`, contornando o que for preciso?"""
        self._preparar(jogo, raio)
        if self.caminho_livre(jogo, origem, destino, raio):
            return True
        return self._buscar(jogo, origem, destino)[1]

    def _preparar(self, jogo, raio):
        if self._mapa is not jogo.mapa or self._raio != raio:
            self._mapa, self._raio, self._livres, self._espera = jogo.mapa, raio, {}, 0.0

    @classmethod
    def caminho_livre(cls, jogo, origem, destino, raio):
        """O corpo passa em linha reta de `origem` a `destino`?"""
        origem, destino = pygame.Vector2(origem), pygame.Vector2(destino)
        passos = max(1, math.ceil(origem.distance_to(destino) / cls.PASSO_DA_VISTA))
        return not any(jogo.mapa.bloqueado(origem.lerp(destino, i / passos), raio) for i in range(1, passos + 1))

    def _centro(self, celula):
        return pygame.Vector2((celula[0] + 0.5) * self.CELULA, (celula[1] + 0.5) * self.CELULA)

    def _celula(self, ponto):
        return int(ponto[0] // self.CELULA), int(ponto[1] // self.CELULA)

    def _livre(self, celula, jogo):
        if celula not in self._livres:
            centro = self._centro(celula)
            self._livres[celula] = (jogo.arena.inflate(-2 * self._raio, -2 * self._raio).collidepoint(centro)
                                    and not jogo.mapa.bloqueado(centro, self._raio + self.FOLGA))
        return self._livres[celula]

    def _saida(self, jogo, origem):
        """A célula livre mais perto de `origem` (encostado num prédio, a própria célula pode não servir)."""
        cx, cy = self._celula(origem)
        for anel in range(self.ANEIS_DE_SAIDA + 1):
            achadas = [(cx + x, cy + y) for x in range(-anel, anel + 1) for y in range(-anel, anel + 1)
                       if max(abs(x), abs(y)) == anel and self._livre((cx + x, cy + y), jogo)]
            if achadas:
                retas = [c for c in achadas if self.caminho_livre(jogo, origem, self._centro(c), self._raio * 0.6)]
                if retas:
                    return min(retas, key=lambda c: self._centro(c).distance_to(origem))
        return None

    def _procurar(self, jogo, origem, alvo):
        trajeto, chegou = self._buscar(jogo, origem, alvo)
        if not chegou:
            self._espera = self.REFAZER_SEM_SAIDA
        return self._encurtar(jogo, origem, [self._centro(c) for c in trajeto])

    def _buscar(self, jogo, origem, alvo):
        """As células do caminho até o alvo (ou até o ponto mais perto dele em que o corpo cabe) e se chegou."""
        inicio = self._saida(jogo, origem)
        if inicio is None:
            return [], False
        fim = self._celula(alvo)

        def falta(celula):
            return math.hypot(celula[0] - fim[0], celula[1] - fim[1])

        custo, veio, fila, fechadas = {inicio: 0.0}, {}, [(falta(inicio), inicio)], set()
        melhor = inicio
        while fila and len(fechadas) < self.MAX_CELULAS:
            _, atual = heapq.heappop(fila)
            if atual in fechadas:
                continue
            fechadas.add(atual)
            if falta(atual) < falta(melhor):
                melhor = atual
            if atual == fim:
                break
            for dx, dy, peso in self.VIZINHAS:
                vizinha = (atual[0] + dx, atual[1] + dy)
                if vizinha in fechadas or not self._livre(vizinha, jogo):
                    continue
                if dx and dy and not (self._livre((atual[0] + dx, atual[1]), jogo)
                                      and self._livre((atual[0], atual[1] + dy), jogo)):
                    continue                                 # não corta a quina
                novo = custo[atual] + peso
                if novo < custo.get(vizinha, math.inf):
                    custo[vizinha], veio[vizinha] = novo, atual
                    heapq.heappush(fila, (novo + self.PRESSA * falta(vizinha), vizinha))
        trajeto = [melhor]
        while trajeto[-1] in veio:
            trajeto.append(veio[trajeto[-1]])
        return trajeto[::-1], falta(melhor) < 1.5

    def _encurtar(self, jogo, origem, pontos):
        """Pula os pontos do começo que já se alcançam em linha reta: o andar não fica em ziguezague."""
        ultimo = 0
        for i in range(len(pontos)):
            if not self.caminho_livre(jogo, origem, pontos[i], self._raio):
                break
            ultimo = i
        return pontos[ultimo:]
