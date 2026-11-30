# Plano: semestre de 20 minutos

Especificação escrita pela sessão revisora (Windows, com o HoloCure decompilado como referência), aprovada pelo Thaller e ajustada nas conversas entre as sessões em 27/11/2026. A sessão de desenvolvimento implementa; a revisora revisa cada marco.

## 0. Processo

- Branch `semestre-20min`, a partir de `rascunho/chefes-horario-fixo` (bdb1dd8), que a revisora aprovou como ponto de partida. A árvore do pai dele (7a20c06) é igual à da `main` 488102d.
- Cinco marcos, M1 a M5, nessa ordem. Ao fim de cada um: `pytest -q` verde, push do branch e mensagem para a revisora com o hash, o que mudou, o que ficou de fora e, a partir do M2, a tabela do simulador. Nada vai para a `main` antes da revisão final e da aprovação do Thaller, e nunca antes do M3 aprovado (até lá a munição não existe no código).
- Siga o AGENTS.md: requisitos de POO intactos, teste primeiro, tudo em português, uma linha no `docs/registro_ia.md` por sessão.
- Sem código legado: o que for substituído sai no mesmo marco (classes, constantes, imagens, testes, documentação).
- Esta lista é o recorte; nada além dela.
- M1 a M4: sessão "Entrega da etapa 3". M5: sessão "Chefes em horário fixo", que até o M4 ser aprovado só mexe no simulador.
- `docs/entregas/` guarda o que foi entregue nas etapas 1 a 3 e não é reescrito. Para a entrega 4, o diagrama novo sai de `ferramentas/gerar_entrega.py`, já com a `GarrafaDeCafe`.

## 1. Decisões de design

1. Uma fase só, o semestre, com relógio contínuo.
2. Três chefes principais com hora marcada: Cálculo às 5:00, Arquitetura e ED às 10:00, TD e POO às 15:00, cada um com o aviso de PERIGO. O relógio não para na luta: se um chefe ainda está de pé quando chega a hora do próximo, o próximo vem mesmo assim. Na chegada de cada chefe saem do campo só os lacaios comuns; chefes vivos, mini-chefes e objetos quebráveis ficam.
3. O objetivo é caçar os mini-chefes do mapa (os círculos de invocação). Eles são a principal fonte de níveis; só com os inimigos comuns o aluno não fica forte o bastante para o 2º chefe.
4. Fim da partida, sem corte súbito: a partir das 15:00 a dificuldade escala até o aluno morrer, com certeza, por volta dos 20:00.
   - A curva começa suave e aperta no fim, para não matar quem ainda luta com o 3º chefe às 16:00 (base: a escalada multiplicativa do antigo modo sem fim, com expoente maior a partir das 18:00; o M5 calibra).
   - A partir das 20:00 a velocidade dos inimigos também sobe (fugir e rolar deixam de funcionar), o dano de contato passa da vida máxima possível e o spawn vai ao teto.
   - Avisos: aos 15:00, que a dificuldade começou a subir; aos 19:30, "Faltam 30 s para o fim do semestre!".
   - Três resultados (regra do Thaller, 27/11: "Matar os 3 bosses é "Fim do semestre" normal, caso sobreviva até a marca dos 20 minutos que ele ganha o "Fim do semestre com honras""; e "Sim, se não derrotar os bosses até 20 min ele está reprovado"):
     - **Reprovado**: morreu com algum chefe de pé (inclusive quem chega aos 20:00 com chefe de pé). Fica com as moedas pegas, sem bônus.
     - **"Fim do semestre!"**: derrotou os três chefes e morreu antes dos 20:00. É vitória (ranking e conquistas), sem o bônus de honras. Carimbo APROVADO.
     - **"Fim do semestre com honras!"**: derrotou os três chefes e estava vivo aos 20:00 (`Jogo.honras`, marcado nesse quadro, com anúncio). Paga o bônus (BONUS_HONRAS mais um valor por mini-chefe derrotado) e carimba HONRAS, mesmo morrendo logo depois na fúria.
   - O antigo modo sem fim vira essa reta final e deixa de existir como modo.
5. A loja tem que fazer diferença: sem melhorias, vencer os três chefes é raro; com a loja cheia, é o normal (metas no M5).

## M1. Estrutura da partida

- As três `Prova` viram uma fase `Semestre(Fase)` com a linha do tempo inteira. `Fase` continua abstrata, com `EventoDaFase`.
  - Pool de inimigos muda com o tempo: as apresentações das três provas numa linha só, cada lacaio entrando perto do chefe da matéria dele.
  - Formações com aviso a cada ~90 s; uma Greve (~7:30); no máximo 3 gigantes com hora marcada (ex.: 3:00, 8:00, 13:00).
  - Chefes: (5*60, "chefe_calculo"), (10*60, "chefe_arquitetura_ed"), (15*60, "chefe_td_poo").
  - Spawn reduzido enquanto há chefe vivo (já existe).
- Chefe derrotado: baú, cura de 50%, moedas e "Aprovado em <matéria>!". O Jogo conta quantos chefes caíram.
- Saem: `DURACAO_PROVA`; fases/índice de fase/troca de fase; `INICIO_DIFICULDADE` e `MULT_MOEDAS` por prova; `semestre()`/`PROVAS` se nada mais usar; o modo sem fim (nome "Projeto de extensão", `pontos_feitos`, o `getattr` na tela de fim, o parâmetro `sem_fim` do Jogo).
- Monitor Possuído com hora marcada sai da linha do tempo (vira mini-chefe de círculo ou é removido; a escolha vai na mensagem do marco).
- Treino: continua escolhendo o professor; "direto no chefe" começa 3 s antes da hora dele.
- Boletim: uma nota por chefe derrotado. Ranking: desempate por mais chefes, depois menos tempo.
- HUD: relógio em contagem regressiva até 20:00, contador "Mini-chefes: 3/12" e, na pausa, o "Calendário de provas".
- Correções da revisão do rascunho:
  - a mira (`inimigo_mais_proximo`) ignora objetos quebráveis, por atributo polimórfico; eles continuam acertáveis por colisão e área. Teste: caixa mais perto que um inimigo, a mira vai no inimigo;
  - pior quadro da lógica no simulador abaixo de 33 ms (o rascunho tinha 125 ms): achar a causa e mandar o número;
  - documentação sem "4, 8 e 12" nem "modo sem fim" (o registro de IA é histórico: só se acrescenta).
- Testes, no mínimo: chefes nas horas certas; relógio não para na luta; honras só com os 3 chefes, com bônus só nesse caso; reprovação sem eles; a reta final mata antes de 20:30 de jogo (semente fixa) um aluno com loja cheia, vida alta e regeneração, e outro com revive e desvio alto.

## M2. Mini-chefes como fonte de níveis e fase 2

- Experiência dos mini-chefes como proporção, sem calibrar números finos: ao morrer, cada mini-chefe solta a experiência equivalente a 2 a 3 níveis do nível atual do aluno, calculada a partir de `experiencia_necessaria` na hora da morte (acompanha qualquer curva que o M5 escolher). O baú continua. Teste: matar um mini-chefe sobe o aluno de 2 a 3 níveis, em níveis diferentes.
- A curva dos inimigos comuns saiu do M2 e foi para o M5 (decisão do Thaller, 27/11: "curva fica pro M5"), porque o M3 e o M4 mudam o dano e a resistência do aluno.
- Fase 2 dos mini-chefes aos 50% de vida, na base `MiniChefe` (método modelo): grito ou balão próprio, flash e aura; ataques 30% mais frequentes; um ataque novo por subclasse, no próprio `atacar`, pelo estado `segunda_fase`. Sem if por tipo.
- Cálculo ganha a segunda matéria (ex.: `CalculoII`, com integrais e séries). Vidas das matérias revistas no M5.
- Animação "atacar" (2 a 4 quadros) para chefes e mini-chefes no Animador, tocada antes do golpe; sem arte, cai no "parado". A arte fica com a sessão dos chefes.
- Base: o M2 parte do branch `mini-chefe/leao-do-proerd` (revisado antes, merge em commit próprio e creditado), que já tem na `MiniChefe` `mostrar`, `encenar`, `agendar`/`cumprir_agenda`, `escolher_animacao` e a segunda fase por constantes. Revisão de f916e84: cada um dos 12 já tem o ataque da fase 2 dentro do próprio `atacar`, decidido por `self.segunda_fase` (polimorfismo pelo estado, não pelo tipo), então o gancho `ataque_da_fase_2` saiu do plano. Ajustes no merge: ataques 30% mais frequentes na fase 2 por padrão na base (valor próprio só onde o golpe da fase 2 é mais pesado, com comentário), aura pulsando na `COR` do mini-chefe na fase 2 (em `MiniChefe.desenhar_corpo`, para todos), a experiência proporcional, e conferir à mão o `MiniChefe.ao_morrer` (CHAVE, Bigorna, `contar_mini_chefe`, anúncio). Com o Leão, os mini-chefes passam a 12: ajustar README e este plano.

## M3. Classes: 3 habilidades nas cartas, gimmick e especial

- `Passiva` vira `Habilidade` (abstrata): NOME, ICONE, DESCRICAO, MELHORIAS, NIVEL_MAXIMO = 3, `nivel` com @property e validação, `aplicar(jogador)` e ganchos vazios `atualizar(dt, jogador, jogo)`, `ao_eliminar(inimigo, jogo)`, `ao_ser_atingido(dano, jogo)`, `ao_critico(inimigo, jogo)`, `ao_rolar(jogo)`.
- O Jogo chama os ganchos por um método do Jogador que percorre itens e habilidades juntos (o laço de `Item.ao_eliminar` em `_contar_eliminacao` passa a ser esse método).
- Cada classe define `criar_habilidades()` com 3 instâncias; o aluno começa sem nenhuma; a carta "HABILIDADE" entra na Progressao com peso parecido com o de arma nova.
- Habilidades e especiais (números de partida; o M5 ajusta; * = gimmick):
  - Otaku: Instinto Otaku; Armadura de Roteiro (ao chegar a 0 fica com 1 e invencível 2/3/4 s, recarga 90/75/60 s); Poder da Amizade (+5/7/10% de ATK por ajudante em campo, até 50%). Especial*: Super Saiyajin em níveis (SSJ, SSJ2, SSJ3 a cada uso).
  - Programador: Laço de Repetição (projéteis extras, a do rascunho); Cafeinado (armas recarregam 1,6% mais rápido por nível e a garrafa ganha +20/40/60 doses); *Compilar (andando e atacando acumula "linhas"; parado 1 s, solta um pulso de 1/1,5/2x a força acumulada). Especial: Virada de Noite com a Garrafa de Café (abaixo).
  - Mestre de RPG: Rolagem de Iniciativa; Ficha de Personagem (a cada 15 s, +30/40/50% num atributo sorteado por 15 s); Teste de Resistência (ao levar golpe, d20 anula com 18+/16+/14+). Especial: Zoltraak com dano 8d6. *Gimmick: a arma inicial Dado de 20 Lados (M4).
  - Monitor: Plantão de Dúvidas; Caneta Vermelha (10/15/20% de marcar com X: +25/33/50% de dano, pode curar ao morrer); *Horário de Atendimento (parado 1 s: inimigos em volta -20/30/40% de velocidade e cura de 2/3/4% a cada 2 s). Especial: Revisão para Prova + 10 s de zona de revisão com invencibilidade.
  - Gamer: Reflexo; *Frame Perfect (rolar no último instante antes de um golpe: câmera lenta de 1 s e +30/45/60% de ATK por 8 s); Combo (50 acertos sem levar dano: +20/30/40% de velocidade e de golpe duplo por 10 s, contador no HUD). Especial: Tela Azul (a do rascunho, que trava os inimigos e apaga os projéteis), com ícone próprio. Saem Alt+F4 e Speedrun.
  - Calouro: Sede de Aprender; Veterano Camarada (ajudante com a arma inicial a 50/75/100%); Perdido no Campus (+3/4/5% de velocidade por inimigo perto, até 80%, e mais experiência de quem morre perto). *Períodos (a cada 10 níveis, "2º período!" e um bônus fixo pequeno). Especial: Calourada (40% de chance de os inimigos em volta virarem aliados por 8 s; os outros -30% de ATK), no lugar de Trote Reverso.
  - Cara da Carona: Carona Solidária; Buzina (a cada 10 s, onda de 100/150/200% com atordoamento); *Carro Lotado (+3/4/5% de ATK por passageiro ativo, até 60%). Especial: Lotação.
- Saem: `Passiva` e as passivas que não viraram habilidade, Speedrun e Trote Reverso (com testes e textos).
- **Munição: Garrafa de Café** (mesmo commit, para o requisito não ficar quebrado no meio):
  - `jogo/jogador/garrafa_de_cafe.py`, classe `GarrafaDeCafe`: `capacidade`; `municao` com @property e setter que valida (TypeError se não for int, bool não vale; ValueError abaixo de 0 ou acima da capacidade); `encher()`, `gastar(doses=1) -> bool`, `vazia`.
  - `ViradaDeNoite(Especial)` contém uma `GarrafaDeCafe`. Ativar enche 100 doses; segurando Espaço, dispara uma rajada de código na mira, 10 tiros por segundo, 1 dose por tiro; soltar guarda as doses. Vazia: a Virada acaba e o Programador fica 3 s com "SEM CAFÉ!" (-30% de velocidade); com o botão apertado e a garrafa vazia, não sai tiro.
  - O coletável Café vale +10 doses para quem tem garrafa e +3% de carga do especial para os outros, por `Jogador.ao_pegar_cafe(jogo)` sobrescrito (sem isinstance).
  - HUD: barra de café (`Cor.CAFE`) abaixo da barra do especial, com "64/100", só para quem tem garrafa (o especial devolve `medidor_extra` ou `None`), piscando abaixo de 20%.
  - Testes em `testes/test_garrafa_de_cafe.py`: setter recusa `True`, `1.5`, `"10"`, `-1`, `capacidade+1`; `gastar` não fica negativo; com a Virada ativa e o botão apertado sai tiro até zerar e depois nenhum; o café coletado não passa da capacidade.
  - No mesmo commit, reescrever os testes do rascunho que proíbem munição e café (`test_sem_municao.py`) e atualizar a linha da munição no README, no AGENTS e no `.mmd` para `GarrafaDeCafe.municao`. O `espera` com @property nas armas fica, mas não é ele que cumpre o requisito.

## M4. Armas e itens

- Armas continuam com NIVEL_MAXIMO = 4 e forma suprema no 4º. Novas: Dado de 20 Lados (arma inicial do Mestre de RPG: dano = número tirado, 20 crítico triplo, 1 erra; suprema com 3 dados e vantagem; o Gemini vira arma comum); Régua de 1 Metro (arco à frente na mira; suprema frente e trás); Caneta Bic (estocadas à frente; suprema deixa poça de tinta que fere); Corrente de WhatsApp (pula de inimigo em inimigo). Colab: Corrente de WhatsApp + Mascote do ChatGPT = Fake News. As corpo a corpo têm animação de golpe.
- Itens que saem: Caderno de Resumos e Relógio de Pulso.
- Refeitos: Energético (+40% de velocidade, +10% de recarga, -20% de vida máxima); Mochila Pesada (-25% de dano recebido, -10% de velocidade, 50% de devolver 200%); Marmita do RU (+15 de vida máxima; cada 6 de vida máxima dá +1% de dano da arma inicial e do especial); Fone de Ouvido (15% de anular um golpe e soltar onda que empurra).
- Novos: Atestado Médico (1 revive com 50%, derruba os não-chefes em volta); Noite sem Dormir (1,3x de dano e +10% de recarga, leva +30%); Pré-treino Duvidoso (perde 5% de vida por segundo até 1, +40% de ATK); Parcelar no Cartão (30% do golpe na hora, o resto aos poucos); Mensalidade da Atlética (-3 moedas por segundo; com moedas, +30% de ATK e -10% de dano recebido).
- Ficam: Cola, Convite da Atlética, Pendrive, Moeda da Sorte, Jogo de Cintura, Óculos de Grau, Garrafa Térmica (a do rascunho, que faz a cura render mais), Tênis de Corrida, Kit de Primeiros Socorros (com ícone próprio). O Bandejão Completo sai do plano (igual à Garrafa Térmica).
- O `isinstance(item, OculosDeGrau)` da Cola vira atributo polimórfico (ex.: `disfarce_de_cola`).
- Conferir lanches e melhorias da loja que usam ícones de itens removidos.

## M4b. Armas exclusivas (proposta da revisora, aprovada pelo Thaller em 27/11)

- `Arma.EXCLUSIVA`: a arma inicial de cada classe só ela tem, como no HoloCure. Não entra em `Progressao.ARMAS` (cartas e baú) nem em colab, mas sobe de nível nas cartas de quem a tem.
- Exclusivas: Lightstick (Otaku; vai e volta; suprema Coreografia, três em leque que estouram em notas), Teclado Mecânico (Programador; arco que solta teclas nos vizinhos; suprema Ctrl+Alt+Del, onda de teclas), Dado de 20 Lados (Mestre), Caneta de Correção (Monitor; estocadas que marcam com X; suprema Correção em Massa, X gigante no chão), Controle (Gamer), Mapa do Campus (Calouro; alfinetes com aviso no chão; suprema GPS, rota até o maior bolo) e Fusca Azul (Cara da Carona).
- Comuns (11): Caramelo, Cobra Python, Quadro Branco, Apostila, Mascote do ChatGPT, Mascote do Claude, Gemini, Pequi Explosivo, Wi-Fi Eduroam, Régua de 1 Metro e Corrente de WhatsApp. A Caneta Bic saiu (virou a base da Caneta de Correção).
- Colabs: ficam Serpente Estelar, Metralhadora de Prompts e Fake News; sai o Carrossel de Fuscas (o Fusca é exclusivo; a arte foi para `nova_arte/legado/caramelo_no_fusca`); entram Aula Expositiva (Apostila + Quadro Branco), Caramelo 5G (Caramelo + Wi-Fi) e Catapulta do Cerrado (Régua + Pequi).
- A habilidade Caneta Vermelha do Monitor virou Gabarito (mesmo efeito).
- Ícones do Lightstick, do Teclado, do Mapa, do Gabarito (o Monitor com a prancheta) e das 3 colabs novas aprovados pelo Thaller e no jogo. Os golpes e as formas supremas continuam desenhados por código; sprite próprio só se o Thaller pedir.

## M4c. Kit do Otaku, Virada de Noite automática e especiais mais fortes (pedido do Thaller em 28/11)

- Otaku: com o Lightstick, o kit vira o do fã em show. Instinto Otaku vira **Wotagei** (8/16/25% de crítico; cada crítico solta uma nota musical no inimigo mais perto, no máximo 4 por segundo); Armadura de Roteiro vira **Bis!** (o mesmo golpe fatal segurado, com uma onda que empurra e fere em volta); Poder da Amizade sai (dependia do Caramelo) e entra **Hype do Show** (+1% de dano por eliminação, até 20/30/40%, esfria depois de 3 s sem eliminar, contador no HUD). Sai junto o `Ajudante.AMIGO`, que só ela usava. Ícones provisórios: os três antigos do Otaku, até a arte nova ser aprovada.
- Virada de Noite: a garrafa enche aos poucos enquanto o especial recarrega (a recarga para durante a rajada); cheia, Espaço solta a rajada, que segue sozinha até o café acabar. Café caído: na rajada, +10 doses; fora dela, adianta a garrafa em 10 doses. Sai o "segurar Espaço" (`Entrada.segurando_especial`) e a lentidão do "SEM CAFÉ!". Tiros maiores (símbolos de 34 px com contorno e brilho), 14 por segundo, dano 13, atravessam 2.
- Reforço de todos os especiais: Super Saiyajin 2,5/3/3,5x por 12/14/16 s, recarga 50 s; Zoltraak 1,0 por ponto, recarga 45 s; Tela Azul 6 s, erro fatal de 40 na tela, recarga 40 s; Revisão para Prova cura 50% e zona de 12 s, recarga 40 s; Calourada 60% de aliados por 12 s, outros -40%, recarga 40 s; Lotação 6 fuscas de 45 de dano, 6 s de posse, recarga 35 s.
- Para o M5: o robô não precisa mais segurar o especial do Programador (a linha saiu do simulador).

## M5. Balanceamento e loja (sessão "Chefes em horário fixo")

- Linha de base (main 488102d, semente 3, robô antigo): o robô morre cedo demais para servir de medida.
- Primeira medida do robô novo (sessão dos chefes, 27/11, sem imortal): loja vazia caçando morre na mediana às 3:44 e nunca vence o Cálculo; loja cheia caçando morre às 4:37, vence o Cálculo em 14% e os três em 10%. O jogo está difícil demais no começo, não no fim: a primeira alavanca é a pressão dos primeiros 5 minutos (alvo inicial, intervalo de nascimento, dano dos lacaios), antes de qualquer ajuste na reta final.
- Caçar hoje mata mais cedo do que não caçar. Conferir se o robô espera um nível mínimo para invocar (o jogador de verdade espera) e se `escala_dos_mini_chefes` (1 + tempo/180) não deixa o mini-chefe forte demais para os níveis 1 a 3. O objetivo do Thaller é que caçar seja o caminho para ficar forte: caçar tem que compensar.
- Revisão do robô (0349e51, no Windows, `--todas-as-classes --sementes 2`): loja vazia, ninguém vence o Cálculo, mediana de morte às 3:59 e nenhum mini-chefe, porque o robô morre antes do nível 6 que exige para caçar; loja cheia, 14% de honras (Programador e Monitor), mediana às 3:18, Gamer caindo às 2:12; diferença entre classes de 50 pontos (limite: 25). Antes de mexer em números, conferir com `--detalhe` se Gamer, Cara da Carona e Mestre de RPG morrem cedo por causa do robô (alcance do Controle, Fusca fora do alcance) e não das classes.
- Robô: no M4c a Virada de Noite atirava sozinha; desde o M6 ela volta a atirar só com Espaço apertado, e o robô segura Espaço enquanto tem alvo. Na carta de nível máximo, trocar a busca da palavra "vida" na descrição por um campo da Opcao (ex.: `cura=True`).
- Primeiro mini-chefe: no `--detalhe` (Monitor, loja cheia, semente 1) o robô invocou no nível 6 com 89/100 de vida e caiu em 6 segundos. Para caçar ser o caminho para ficar forte, o primeiro mini-chefe precisa ser vencível por volta do nível 5 a 6 sem loja: conferir vida e dano com `escala_dos_mini_chefes` perto de 1 e o `NIVEL_PARA_CACAR` do robô. Os multiplicadores de experiência (loja, Cola) continuam valendo sobre os 2,5 níveis do mini-chefe (decisão da revisão do M2).
- Rodada do M3 (`--todas-as-classes --sementes 2 --loja cheia`): Mestre de RPG, Gamer, Calouro e Cara da Carona em 0%, com mediana de 2:51 a 5:01, contra Otaku, Programador e Monitor em 50%. Antes de mexer nos números da classe, conferir com `--detalhe` se é o robô usando mal o Gemini (ou o Dado do M4), o Controle, a Apostila e o Fusca.
- Rodada do M4 (`--heroi 1` e `--heroi 2`, `--sementes 8 --loja cheia`, antes e depois do M4): Otaku e Programador vencem o 1º chefe em 12% nas duas versões, então o M4 não mudou a dificuldade; os 50% do M3 eram ruído de duas sementes. Use 8 sementes ou mais para comparar versões. O robô pega qualquer item da carta, inclusive os de risco (Pré-treino Duvidoso, Noite sem Dormir, Parcelar no Cartão, Mensalidade da Atlética): eles ficam com a última prioridade nas cartas do robô, para a meta medir um jogador razoável.
- Ordem das alavancas (revisão do M4): 1) a pressão dos primeiros 5 minutos; 2) a força do primeiro mini-chefe (vencível no nível 5 a 6 sem loja); 3) as classes que zeram (conferir o robô com `--detalhe` antes); 4) a curva de experiência dos comuns; 5) a reta final; 6) a loja. Toda comparação com 8 sementes ou mais.
- Rodadas 0 e 1 do M5 (sessão dos chefes, 27/11): o que mata cedo é o 1º mini-chefe. O robô invoca por volta das 2:35, no nível 6 a 7, e perde em 30 a 50 s; com o mini-chefe a 25% da vida ainda vence só metade, porque 90 a 97% do dano do aluno vai para os lacaios em volta e quem o fere é o campo, não o mini-chefe. Decisões aprovadas (revisão e Thaller: "concordo, mini-chefes escalando pela ordem da caçada"):
  - `Jogo.escala_dos_mini_chefes = 1 + FORCA_POR_MINI_CHEFE x mini-chefes derrotados`: o 1º vem na força base a qualquer hora (sai `TEMPO_DO_MINI_CHEFE`).
  - Alívio na luta: cada inimigo tem `ALIVIO_NO_CAMPO` (comuns 1, chefes 0,6, mini-chefes 0,5) e a fase usa o menor entre os vivos (`Jogo.alivio_de_nascimento`; sai `Fase.ALIVIO_COM_CHEFE`).
  - Piso: a vida do mini-chefe não desce abaixo de 50% da atual. Meta da alavanca 2: loja vazia, caçando, vence o 1º mini-chefe em >= 80%, entre os níveis 5 e 7.
  - Limpar o campo na invocação (Thaller: "concordo, limpar o campo na invocação do mini-chefe"): `Jogo.abrir_espaco(centro, raio)` chama `ao_chegar_o_chefe` nos inimigos a até a `GUARDA` do mini-chefe; saem os lacaios comuns, ficam gigantes, possuídos, chefes e outros mini-chefes. A chegada dos chefes usa o mesmo método no campo todo.
  - Armas mirando chefe primeiro: ainda não (no HoloCure miram o mais perto); só volta se a limpeza e o alívio não chegarem perto da meta.
  - Nenhum círculo a menos de `Fase.LONGE_DO_INICIO` (900) de onde o aluno nasce.
  - A mesma semente repete a partida em qualquer processo (teste com `PYTHONHASHSEED` diferentes).
- Alavancas 1 e 2 fechadas (rodadas F a L, sessão dos chefes, 27/11): o que faltava era força contra o relógio, não nível (esperar o nível 9 só levava a 1ª luta para perto do Cálculo). Números escolhidos (rodada L1, loja vazia, caçando: vence a 1ª luta em 60% de quem luta, 74% das lutas, 1º chefe em 11%):
  - `Fase.PASSO_DIFICULDADE` 180 -> 400 e `Fase.ALVO_POR_SEGUNDO` 0,5 -> 0,3;
  - `FRACAO_DO_DANO` por família: lacaios 0,6, mini-chefes 0,7, professores 1; `MiniChefe.FRACAO_DA_VIDA` 0,5 (o piso);
  - `MiniChefe.ALIVIO_NO_CAMPO` 0,3.
  - Meta da alavanca 2 passa de 80% para 65% de vitória na 1ª luta, entre quem lutou (Thaller: "Aceito 65%"). Motivo: o robô não foge, não escolhe a hora de invocar e mira mal. Condição: o Thaller joga 2 ou 3 partidas de verdade com a versão calibrada antes do merge na `main`. A rodada M1 deu 64%: alavanca 2 fechada.
- Alavanca 3 (rodadas N a Q, 16 sementes por classe):
  - Calouro com 60 de vida (o Programador fica como o mais frágil, com 50).
  - Fusca Azul: cruza na altura do chefe ou mini-chefe da tela, senão do maior bolo (antes, numa altura qualquer); recarga 5 / 4,5 / 4 / 2,5 e dano 14 / 18 / 24 / 39 (Thaller: "Vamos bufar o ataque exclusivo do cara da carona").
  - Com a loja vazia, metade das partidas da Carona morre antes do nível 6: fica para a curva (alavanca 4) ou a vida da classe, não mais número no Fusca.
  - Fechada com o que deu (rodada P, 7 classes x 16 sementes): loja vazia, vence a 1ª luta de 12% (Carona) a 81% (Otaku), 1º chefe de 0 a 25%; loja cheia, 1º chefe de 19% (Carona) a 75% (Otaku, Monitor). A meta de 25 pontos entre classes só fecha no 1º chefe sem loja. Ficaram de fora, para depois da curva: a Carona (morre antes do nível 6 sem loja), o Monitor (perde metade das 1ªs lutas sem loja) e Mestre, Calouro e Gamer com a loja cheia (morrem entre 6 e 9 min).
  - Mapa do Campus mira onde o inimigo vai estar (`Inimigo.onde_estara`): errava um terço dos alfinetes por desenho.
  - Ficou de fora: armas preferindo chefe (desvio do HoloCure; +3 pontos na 1ª luta), formações menores no começo (não ajudou), o robô de corpo a corpo chegando mais perto (piorou).
  - Referência da loja cheia com esses números (rodada L3): vence o 1º mini-chefe em 87% de quem luta, o 1º chefe em 54%, os três em 36%, honras 16%.
- Alavanca 5 (reta final) fechada sem mudança: com o `PASSO_DIFICULDADE` 400 a dificuldade está em 3,25 às 15:00 (antes 6), mas o fator 1,15 a cada 15 s, o 1,3 depois das 18:00 e a fúria depois das 20:00 compensam. Rodada P2 (loja cheia, 112 partidas): das 49 que chegaram às 15:00, só as 6 com o 3º chefe de pé caíram antes das 18:00; 19 caíram entre 19:00 e 20:00 com "Fim do semestre" e 23 entre 20:00 e 20:11 com honras. Os testes de 20:07 e 20:30 passam.
- Alavanca 4 (curva de experiência) fechada com a V3 (Thaller: "V3, caça decide"). Com a curva antiga, os comuns davam quase todos os níveis e caçar rendia só +2 / +4 / +6 níveis nos três chefes. Agora a curva é igual até o nível 10 e soma `Jogador.XP_CUBICO x (n - NIVEL_DA_VIRADA)³` (10 e 10) depois disso, e `MiniChefe.NIVEIS_DE_EXPERIENCIA` passa de 2,5 para 4. Imortal, loja vazia, 56 partidas: sem caça, nível 10,5 / 14,5 / 16,9 nos três chefes; caçando, 15,8 / 26,2 / 33,1 (a caça rende +5 / +12 / +16). Mortal, loja vazia: caçando, 1º chefe em 7% (antes 9%); sem caça, 1º em 7% e 2º em 5% (Otaku e Monitor, 3 de 56), perto mas não em cima da meta "nunca vence o 2º chefe". Loja cheia caçando: vence os três em 48% (antes 38%). A meta de nível 7 / 10 / 13 sem caça não cabe com o nível 6 às 2:00; o que vale é a distância entre caçar e não caçar.
- Vida dos mini-chefes: um corte para 0,25 da `VIDA` (crescendo em dobro com a caçada) levou a 1ª luta sem loja de 59% para 86% (rodada W1), mas não entrou. Jogando a versão M5 + M4c com a loja zerada e a vida em 0,5, o Thaller derrotou 11 dos 12 mini-chefes antes dos 10 min: "Eu não quero que os mini-boss apareçam em levas pelo mapa. Vamos apenas aumentar a vida deles de novo." Todos os círculos continuam abertos desde o começo, e `MiniChefe.FRACAO_DA_VIDA` passa de 0,5 para 1,0 (proposta da revisora, Thaller: "Eu aprovo"), com o mesmo +50% da vida base por mini-chefe derrotado (`Jogo.FORCA_POR_MINI_CHEFE`). Medir de novo depois dos kits do HoloCure, da mira no mais perto e do nascimento na borda: o robô não serve de medida para a força dos mini-chefes, então vale a partida do Thaller.
- Curva de experiência dos comuns (veio do M2): XP_BASE/XP_LINEAR/XP_QUADRATICO e valor das notas para quem não caça chegar ~ao nível 7 / 10 / 13 nos três chefes. Nada de mexer nisso, nas vidas ou na loja antes do M4 aprovado.
- Robô: desviar com o rolamento, chegar perto o bastante, escolher cartas por prioridade simples, caçar mini-chefes (sem chefe vivo, ir ao círculo mais perto, invocar e lutar).
- Simulador: `--loja nada|metade|cheia`, `--sementes N`, `--todas-as-classes`, `--sem-caca`. Uma linha por partida (nível na chegada de cada chefe, hora em que cada chefe caiu, mini-chefes derrotados, resultado, moedas) e uma tabela-resumo por classe.
- Metas (sem `--imortal`; 7 classes x 5 sementes):
  - sem caça, loja vazia: nunca vence o 2º chefe;
  - caçando, loja vazia: vence o 1º em >= 80%, os três em <= 15%, partida mediana de 9 a 14 min ("vence os três" conta "Fim do semestre" e honras juntos);
  - caçando, loja pela metade (~5.000 moedas): vence os três em 40 a 60%;
  - caçando, loja cheia: vence os três em >= 85%;
  - nível na chegada dos chefes (caçando, sem loja): perto de 10 / 17 / 23;
  - classe mais forte contra a mais fraca: no máximo 25 pontos percentuais de vitória.
- Economia: partida sem loja que morre no 2º chefe, 250 a 450 moedas; com honras, 900 a 1.300; encher a loja leva de 15 a 25 partidas.
- Medir se a cura (quebráveis, Kit, cartas de nível máximo) basta para as metas sem loja antes de mexer em vida.
- `MAX_INIMIGOS` 450 só fica se o pior quadro ficar abaixo de 33 ms com o pico real. Hoje formações, gigantes e chamadas dos chefes passam do teto (pico de 479 antes das 20:00): decidir se o teto vale para todos antes dos 20:00.
- Reta final: às 15:00 a dificuldade está em 6 e chega a 9,1 às 15:59, 27,9 às 17:59 e 70 às 18:59, com o 3º chefe chegando às 15:00. Se "loja cheia vence os três em >= 85%" não fechar, suavizar primeiro 15:00 a 18:00 (fator menor, ou a reta final começando quando o 3º chefe cai, com teto às 16:30). Não mexer na vida do chefe.
- Bigorna: saem 11 por partida (uma por mini-chefe) contra 12 carimbos possíveis (4 armas x 3). Conferir se isso não deixa carimbar tudo sempre.

## M6. Reformulação: kits do HoloCure com os nossos temas (aprovada pelo Thaller em 28/11, no semestre-m5)

Pedido do Thaller: manter os kits dos personagens originais do HoloCure (mecânica e números) e mudar só o tema; armas que nunca param; mobs desde o primeiro segundo; visuais de todos os ataques refeitos. Só as mecânicas vêm de lá: nomes, personagens e arte continuam nossos. A Virada de Noite volta a atirar só enquanto Espaço está apertado (decisão dele em 28/11).

- **Passo 1 (correções rápidas):**
  - Mira automática no inimigo mais perto da tela inteira; sem ninguém, fica a última direção.
  - As armas de disparo nunca param: sem inimigo no alcance, atacam na direção da mira (`Arma.rumo_do_ataque`). Saem o `ESPERA_SEM_ALVO` e o retorno de `disparar`. Vale para Teclado, Caneta, Régua, Dado, Lightstick, Pequi, ChatGPT, Corrente (o raio se perde na mira) e Mapa (os alfinetes caem à frente).
  - Golpes corpo a corpo nascem `AVANCO_DO_GOLPE` (40 px) à frente do corpo: o arco é uma faixa curva até o alcance, e a caneta sai dali.
  - Inimigos nascem 60 px fora da borda da tela (`FORA_DA_TELA`), e uma turma de 10 do primeiro lacaio nasce no primeiro instante (`TURMA_INICIAL`).
  - Morte: `Inimigo.criar_corpo` devolve um `CorpoCaindo` (um quadro de silhueta branca, depois a imagem a 75% apagando em 0,3 s, escorregando 35 px para onde o golpe empurrou, achatando e soltando poeira). Mini-chefes caem em 0,8 s, tremendo, com mais poeira; quebráveis não deixam corpo.
  - Dano: piscada branca de 2 quadros; o número (`NumeroDeDano`) salta e cai com gravidade; o crítico sai maior, amarelo e com "!"; mini-chefes e gigantes tremem 2 px no golpe.
  - Para o M5: o robô demora mais para encher o círculo com a turma do começo em volta (o teste do simulador limpa a turma antes).
- **Passo 2:** um commit por classe com o kit do personagem do HoloCure correspondente. As armas têm 4 níveis aqui (7 no HoloCure): os níveis 1 a 3 seguem os níveis 1, 3 e 5 de lá, e o 4º é a forma suprema (dano do 4º >= 1,6x o do 3º, regra do M4). O dano em números absolutos parte do nível 1 da nossa arma, na proporção das porcentagens de lá. Ganchos novos: `ReageAoJogo.ao_acertar_com_a_arma_inicial` e `multiplicar_dano`, `Inimigo.MORTE_INSTANTANEA` (chefes e mini-chefes não), `Inimigo.expor` e o atributo `dano_recebido` dos bônus.
  - **Otaku ← Mio:** Lightstick como as Tarot Cards (2/3/3/4 bastões que vão e voltam; no máximo, 30% de chance de enfraquecer: -20% de força, -20% de velocidade ou +20% de dano recebido, por 5 s). Spoiler = Omen (10/15/20% por acerto do lightstick, estouro de 200/250/300%, eliminação adianta o especial em 1 s). Omae wa Mou Shindeiru = Mama (a cada 4 s, 1% de cura por inimigo a 100/125/150 px, até 10/20/30%; comuns ali com 3% de chance de cair na hora, número que a wiki não dá). Primeira Fila = Cheerful Laugh (a menos de 150 px, dano x 1 + (1 - d/150) x 1/1,5/2: +100/150/200% colado, 0 na borda). Especial Stand = Hatotaurus (80 s de recarga, 6 s socando à frente, 190% por soco a cada 5 quadros, -30% de dano recebido). Saem Wotagei, Bis!, Hype do Show, Super Saiyajin, a forma transformada (`PASTA_TRANSFORMADO`, `Animador.trocar_conjunto`, os sprites `otaku_ssj`) e a `NotaMusical`. Ícones das habilidades provisórios (os antigos do Otaku); o do Stand é novo (`icones/stand.png`, feito do próprio Stand) e o `ssj.png` saiu.
  - **Programador ← Towa:** Teclado como o Devil Assault Rifle: rajada de 3/4/4/6 teclas (4 quadros entre elas) no inimigo mais perto, 8/10/10/16 de dano por tecla, atravessando 5/5/todos/todos, 360/360/540/540 px/s, recarga de 1,67/1,67/1,33/1,33 s; na suprema, teclas 25% maiores e 5% de chance de "headshot" (tecla dourada, 4x). O dano parte de 8 por tecla (60%), para o teclado render por segundo o mesmo que o arco antigo; os outros números da Towa usam a mesma conta (1% = 0,133). Pato de Borracha = Bibi (anda sem rumo em volta, puxa notas e moedas, 3 bolhas a cada 3 s de 10/17/23 que atravessam 10, um café a cada 15 s; com café na garrafa, teclado e Virada dão 1,2x). Código Otimizado = Apex Shooter (armas com mais de um projétil por ataque, `Arma.multiplos_projeteis`, dão 1,1/1,2/1,3x; cada golpe tem 20% de chance, número que a wiki não dá, de deixar o inimigo 2% mais lento por 10 s, até a metade). Deadline = Mad Devilish (com inimigo a 50/60/70 px da borda do corpo, o prazo enche 25 por segundo, número que a wiki não dá; em 100, estoura a 150 px com 20/23/27 e empurrão forte). Especial Virada de Noite = TMDevil Machine Gun (70 s de recarga; enche a garrafa com 100 doses; segurando Espaço, 14 tiros por segundo de 19, atravessando 5, a 780 px/s por 0,75 s; soltar guarda o café; copo de café põe 10 doses a qualquer hora). Saem Laço de Repetição (`chance_repeticao`, `ESPERA_DA_REPETICAO`), Cafeinado (`capacidade_cafe`), Compilar, o arco do teclado (`GolpeDoTeclado`, `OndaDeTeclas`, `TeclaVoadora`) e a Virada automática do M4c. Ícones provisórios: os antigos do Programador. Revisão do Otaku: a Primeira Fila vai de +100/150/200% colado a 0 na borda, sem salto.
- **Passo 3:** visuais de todos os ataques e habilidades, com a arte aprovada pelo Thaller em `nova_arte/`. A arte é gerada pelo modelo de imagem só a partir da arte do próprio jogo (retrato, boneco e ícones da classe); as folhas do HoloCure ficam fora do repositório e do gerador, no máximo como consulta de formato. Cada folha (3 x 2 células, fundo transparente) fica em `nova_arte/_bruto/<classe>/` e vira tiras em `assets/sprites/` com `ferramentas/montar_kits.py`; a arte do pop-up do especial vai para `assets/especiais/<classe>.png`.
  - **Otaku (aprovado em 29/11):** lightstick girando (e o dourado do Encore), faísca rosa de acerto, balão violeta do Spoiler, onda de luzes de lightstick nos pés e mira violeta do Omae wa Mou Shindeiru, espírito rosa do Stand socando e o pop-up chuuni.
  - **Programador (aprovado em 30/11):** tecla voando e a dourada do headshot, faísca verde-terminal, pato de borracha de óculos e gravata (3 quadros), bolha de sabão, tiros de código da Virada (setas e chaves) com clarão na saída, anel vermelho do Deadline e o pop-up chuuni (o Programador com o café, lentes brilhando).
  - **Pop-up de todo especial** (`EntradaDoEspecial`): painel escuro inclinado entra pela esquerda com a arte da classe (`Jogador.ARTE_DO_ESPECIAL`; sem ela, o retrato), círculo mágico girando, nome inclinado com "!" na cor da classe (`Jogador.COR`), cerca de 1,2 s, sem escurecer a tela.

## Arte para gerar (no estilo atual)

Ícones das 21 habilidades e dos especiais novos (Calourada, Tela Azul); SSJ2 e SSJ3 (variações de cor ou aura); armas novas (Dado de 20 Lados, Régua de 1 Metro com golpe e suprema, Corrente de WhatsApp, colab Fake News; do M4b: Lightstick, Teclado Mecânico, Caneta de Correção, Mapa do Campus, Gabarito e as colabs Aula Expositiva, Caramelo 5G e Catapulta do Cerrado); ícones dos itens novos e refeitos; animação "atacar" dos 3 professores e dos mini-chefes, aura da fase 2 e ilustração de apresentação para quem não tem; cor e símbolo da matéria nova de Cálculo; telas de fim "Fim do semestre com honras!" e "Reprovado: o semestre acabou".

## Limpeza e documentação (último commit antes da revisão final)

README (calendário de provas, classes com habilidades, controles); AGENTS.md (mapa do código, receitas "Habilidade nova" e "Mini-chefe novo com fase 2", classe com `criar_habilidades()`); `docs/PENDENCIAS.md` em dia; diagrama `.mmd` com `Habilidade`, `Semestre` e `GarrafaDeCafe`; linha no registro de IA. Grep por nomes removidos (Prova, DURACAO_PROVA, Passiva, Speedrun, TroteReverso, CadernoDeResumos, RelogioDePulso, ModoSemFim, sem_fim) só pode achar o que é intencional. Apagar imagens que nada mais carrega.
