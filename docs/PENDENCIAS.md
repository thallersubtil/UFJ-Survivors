# Pendências

O jogo está completo e jogável (um semestre de 20 minutos com os chefes às 5, 10 e 15 min e a reta final até os 20:00, no mapa do Campus Jatobá, pixel art animada, 3 chefes possuídos por 6 matérias, 12 mini-chefes, 11 armas comuns e 7 armas iniciais exclusivas, 6 colabs, 18 itens, 7 classes com o kit de um personagem do HoloCure (arma inicial, 3 habilidades e especial, com arte própria), rolamento com invencibilidade, Centro Acadêmico com loja e cassino, todas as telas, 855 testes passando). Esta é a lista do que ainda vale fazer, mais ou menos em ordem de prioridade. Ao terminar um item, apague-o daqui no mesmo commit.

## Para o grupo decidir ou fazer

- [ ] **Jogar e calibrar.** O balanceamento foi feito com um jogador automático (`ferramentas/simular_partida.py`). Joguem partidas inteiras com as três classes e ajustem os números se estiver fácil ou difícil demais: `VIDA` e ritmo de cada matéria (`jogo/inimigos/materias/`), o calendário e a reta final (`Semestre` em `jogo/fase.py`; metas no `docs/plano_semestre_20min.md`, marco M5), `Fase.alvo_de_inimigos` e `Fase.escala_dificuldade` (`jogo/fase.py`), `DANO`/`VIDA` dos lacaios, `Jogador.experiencia_necessaria`, as habilidades das classes (`jogo/jogador/habilidades.py`) e o limite de 4 armas e 4 itens (`MAX_ARMAS`, `MAX_ITENS`).
- [ ] **Caricaturas do grupo e do professor.** Gerar as folhas animadas com as caricaturas (receita no `AGENTS.md`).
- [ ] **Boneco articulado com arte gerada (Thaller).** Aluno masculino ou feminino com cabeça, tronco, braços e pernas separados (animação no estilo Scribblenauts, braços e pernas girando separados do tronco) e mais opções de personalização além das cores (penteado, roupas, acessórios). As partes devem ser geradas no ChatGPT no mesmo estilo Disgaea, com roupas e cabelo em tom neutro para serem recoloridos por código. Uma versão desenhada só por código existiu no commit 4cfec8b (revertido) e pode servir de base para o esqueleto e as poses.
- [ ] **Balanço da segunda metade do semestre.** O balanço dos 7 kits do M6 (`docs/plano_semestre_20min.md`) foi medido até 11 min (1º e 2º chefe), com 12 sementes por classe e loja cheia. Falta medir o 3º chefe e a reta final até os 20:00 com os kits novos (`--minutos 21`), e jogar com cada classe para ver se a sensação bate com o simulador.
- [ ] **Áudio do 67.** `assets/sons/67.wav` é uma voz sintetizada provisória; troquem pelo áudio do meme se quiserem (mesmo nome de arquivo, formato WAV).
- [ ] **Registro de IA.** Revisar e completar `docs/registro_ia.md` com as próprias palavras (etapas 1 e 2 estão adiantadas).

## Centro Acadêmico, rolamento e velocidade (novos em 30/10)

- [ ] **Calibrar a economia.** Preços em `jogo/loja/melhorias.py` e `PRECO_DESBLOQUEIO` das armas e itens novos; ganhos em `Inimigo.CHANCE_MOEDA`, `MOEDAS_GIGANTE`, `Jogo.MOEDAS_POR_PROVA` e `MOEDAS_POR_MINUTO`. Joguem algumas partidas e vejam quantas são precisas para comprar algo.
- [ ] **Calibrar rolamento e velocidade.** `Rolamento.DURACAO`, `IMPULSO`, `RECARGA`; `Inimigo.GANHO_VELOCIDADE` e `TETO_VELOCIDADE`; `Jogador.GANHO_VELOCIDADE_POR_NIVEL`. O robô do simulador não rola.
- [ ] Animação própria de rolamento (hoje o sprite gira) e arte própria do projétil do Wi-Fi.
- [ ] Ideias tiradas da referência, em ordem de valor: `docs/referencia_holocure.md`.

## Visual e mapa

- [ ] Ícones das armas e itens no HUD e nas cartas ainda usam a arte antiga (alta resolução, suavizada); trocar por versões em pixel art para combinar com o resto.
- [ ] A tela de título usa a ilustração antiga; dá para refazer em pixel art com o mapa da UFJ ao fundo.
- [ ] O robô do simulador às vezes fica encurralado entre prédios; se pessoas também ficarem, abrir passagens (afastar decorações) ou reduzir os contornos de colisão.

## Entrega 4 (10/12 ou 14/12)

- [ ] Roteiro da defesa oral: perguntas prováveis ("por que `Inimigo` é abstrata?", "o que muda se eu criar um inimigo novo?", "onde está o polimorfismo?", "por que composição e não herança entre `Jogador` e `Arma`?") e respostas apontando o código.
- [ ] Ensaio do requisito surpresa: cada integrante deve conseguir criar um inimigo, uma arma e um item novos em 10 minutos seguindo as receitas do `AGENTS.md`.
- [ ] Slides da apresentação: o jogo funcionando, o diagrama, os requisitos de POO e o processo (commits e registro de IA).

## Ideias para depois (fora do escopo atual)

Fases 2 em diante com outros professores, música, cooperativo local.
