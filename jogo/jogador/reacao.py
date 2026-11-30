"""O que reage ao que acontece na partida: itens e habilidades têm os mesmos ganchos.

O Jogador percorre itens e habilidades juntos (`Jogador.reagentes`) e chama o mesmo método em cada um,
sem perguntar o tipo de ninguém: cada classe sobrescreve só os ganchos de que precisa.
"""


class ReageAoJogo:
    """Ganchos vazios por padrão. Quem herda sobrescreve os que usa."""

    def atualizar(self, dt, jogador, jogo):
        """Chamado a cada quadro."""

    def ao_acertar(self, inimigo, jogador, jogo):
        """O aluno acabou de acertar um inimigo (antes de saber se ele morreu)."""

    def ao_acertar_com_a_arma_inicial(self, inimigo, jogador, jogo):
        """A arma inicial (exclusiva da classe) acabou de acertar um inimigo."""

    def multiplicar_dano(self, dano, inimigo, jogador):
        """O dano de um golpe do aluno neste inimigo, depois deste item ou habilidade dizer o seu."""
        return dano

    def multiplicar_dano_de_projetil(self, dano, jogador):
        """O dano de um projétil do aluno (teclas, dados, bolhas...), depois deste item ou habilidade dizer o seu."""
        return dano

    def ao_acertar_com_projetil(self, inimigo, jogador, jogo):
        """Um projétil do aluno acabou de acertar um inimigo (golpes, áreas e ajudantes não contam)."""

    def multiplicar_critico(self, multiplicador, inimigo, jogador, jogo):
        """Quanto um acerto crítico multiplica o dano, depois deste item ou habilidade dizer o seu."""
        return multiplicador

    def ao_critico(self, inimigo, jogador, jogo):
        """O golpe no inimigo foi crítico."""

    def ao_eliminar(self, inimigo, jogador, jogo):
        """O aluno eliminou um inimigo."""

    ORDEM_NO_GOLPE = 0     # quem tem número maior vê o golpe depois dos outros (a Fé no Fusca é a última rede)

    def ao_ser_atingido(self, dano, jogador, jogo, atacante=None):
        """Um golpe vai acertar o aluno. Devolve o dano que de fato entra (0 anula o golpe). `atacante` é o
        inimigo que encostou no aluno; golpes de longe (projéteis, ataques de chefe) chegam sem atacante."""
        return dano

    def ao_ser_curado(self, cura, jogador, jogo):
        """O aluno foi curado de `cura` neste quadro (a regeneração contínua não conta)."""

    def ao_rolar(self, jogador, jogo):
        """O aluno começou um rolamento."""

    def ao_subir_de_nivel(self, jogador, jogo):
        """O aluno subiu um nível."""
