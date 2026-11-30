"""Habilidades das classes (3 por classe, nas cartas, 3 níveis) e os especiais novos."""
import random

import pygame
import pytest

from jogo.ajudantes.ajudantes import Veterano
from jogo.coletaveis.coletaveis import Nota
from jogo.inimigos.fabrica import FabricaDeInimigos
from jogo.jogador.classes import CLASSES, Calouro, CaraDaCarona, Gamer, MestreDeRPG, Monitor, Otaku, Programador
from jogo.jogador.habilidade import Habilidade
from jogo.jogador.especiais import RodadaExtra
from jogo.jogador.habilidades import HABILIDADES, CodigoOtimizado, ImobilizarPessoa, OMestreManda
from jogo.progressao import Progressao


def pegar(jogo, indice, nivel=1):
    """O aluno pega a habilidade `indice` da classe dele, no `nivel`."""
    heroi = jogo.jogador
    habilidade = heroi.habilidades_da_classe[indice]
    heroi.adicionar_habilidade(habilidade)
    while habilidade.nivel < nivel:
        heroi.subir_nivel_habilidade(habilidade)
    return habilidade


def colocar(jogo, deslocamento, nome="bug", escala=1.0):
    inimigo = FabricaDeInimigos.criar(nome, jogo.jogador.posicao + pygame.Vector2(deslocamento), escala)
    jogo.adicionar(inimigo)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    return inimigo


def rodar(jogo, segundos, dt=1 / 30):
    for _ in range(round(segundos / dt)):
        jogo.atualizar(dt)


# ---------------------------------------------------------------- base e cartas

def test_habilidade_tem_nivel_validado_de_1_a_3():
    habilidade = HABILIDADES[0]()
    with pytest.raises(TypeError):
        habilidade.nivel = 2.0
    with pytest.raises(ValueError):
        habilidade.nivel = 4
    habilidade.subir_nivel()
    habilidade.subir_nivel()
    assert habilidade.no_maximo and habilidade.descricao_proxima() == ""
    assert all(issubclass(h, Habilidade) for h in HABILIDADES) and len(HABILIDADES) == 21


def test_as_21_sao_tres_por_classe_sem_repetir():
    vistas = [type(h) for classe in CLASSES for h in classe((0, 0)).habilidades_da_classe]
    assert len(vistas) == 21 and set(vistas) == set(HABILIDADES)


def test_carta_de_habilidade_nova_e_depois_de_nivel(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    novas = [o for o in Progressao.candidatas(heroi) if o.rotulo == "HABILIDADE"]
    assert {o.titulo for o in novas} == {h.NOME for h in heroi.habilidades_da_classe}
    novas[0].aplicar(heroi, jogo)
    assert len(heroi.habilidades) == 1
    melhorias = [o for o in Progressao.candidatas(heroi) if o.origem is type(heroi.habilidades[0])]
    assert len(melhorias) == 1 and melhorias[0].rotulo == "nível 2"
    melhorias[0].aplicar(heroi, jogo)
    assert heroi.habilidades[0].nivel == 2


def test_sorteio_de_cartas_ate_o_fim_com_todas_as_classes(jogo_limpo):
    for classe in CLASSES:
        jogo = jogo_limpo(classe)
        for _ in range(40):
            Progressao.gerar_opcoes(jogo.jogador, random.Random(1))[0].aplicar(jogo.jogador, jogo)
        rodar(jogo, 2)
        assert len(jogo.jogador.habilidades) <= 3


# ---------------------------------------------------------------- Otaku

def test_spoiler_sai_no_acerto_do_lightstick_e_adianta_o_especial_quando_mata(jogo_limpo):
    from jogo.efeitos import EstouroDeSpoiler
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    spoiler = pegar(jogo, 0)
    alvo = colocar(jogo, (100, 0))
    heroi.especial.cargas = 0
    heroi.especial.restante = heroi.especial.RECARGA
    jogo.rng.random = lambda: 0.0                  # o spoiler sai sempre
    heroi.avisar_acerto_da_arma_inicial(alvo, jogo)
    heroi.avisar_acerto_da_arma_inicial(alvo, jogo)      # dentro da espera: um só
    jogo._incorporar_novas()
    estouros = [e for e in jogo.entidades if isinstance(e, EstouroDeSpoiler)]
    assert len(estouros) == 1
    estouros[0].atualizar(1 / 60, jogo)            # o bug não aguenta: morre pelo spoiler
    assert not alvo.ativo
    assert heroi.especial.restante == pytest.approx(heroi.especial.RECARGA - spoiler.ADIANTA_O_ESPECIAL)


def test_spoiler_nao_sai_de_outras_armas(jogo_limpo):
    from jogo.efeitos import EstouroDeSpoiler
    jogo = jogo_limpo(Otaku)
    pegar(jogo, 0)
    jogo.rng.random = lambda: 0.0
    alvo = colocar(jogo, (100, 0), escala=50)
    jogo.causar_dano(alvo, 1)                      # um golpe qualquer, sem ser do lightstick
    jogo._incorporar_novas()
    assert not any(isinstance(e, EstouroDeSpoiler) for e in jogo.entidades)


def test_omae_wa_mou_shindeiru_cura_por_inimigo_perto_e_derruba_comuns(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    heroi.armas = []
    omae = pegar(jogo, 1)
    comuns = [colocar(jogo, (30 + 10 * i, 0), escala=50) for i in range(5)]
    tia = colocar(jogo, (60, 20), "tia_da_cantina")
    heroi.vida = heroi.vida_maxima / 2
    jogo.rng.random = lambda: 0.0                  # todos os comuns caem; a tia não
    omae.conferir(heroi, jogo)
    assert heroi.vida == pytest.approx(heroi.vida_maxima * (0.5 + 0.06))     # 6 inimigos perto: 6%
    assert not any(c.ativo for c in comuns) and tia.ativo


def test_omae_wa_mou_shindeiru_tem_teto_de_cura(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    heroi.armas = []
    omae = pegar(jogo, 1)
    for i in range(20):
        colocar(jogo, (20 + i * 3, 0), escala=50)
    heroi.vida = 1
    jogo.rng.random = lambda: 0.99                 # ninguém cai
    omae.conferir(heroi, jogo)
    assert heroi.vida == pytest.approx(1 + heroi.vida_maxima * omae.CURA_MAXIMA[0])


def test_primeira_fila_bate_mais_forte_em_quem_esta_perto(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    heroi.armas = []
    fila = pegar(jogo, 2)
    colado, meio, longe = colocar(jogo, (0, 0), escala=50), colocar(jogo, (75, 0), escala=50), colocar(jogo, (200, 0), escala=50)
    assert heroi.dano_contra(10, colado) == pytest.approx(10 * (1 + fila.BONUS[0]))     # +100% colado
    assert heroi.dano_contra(10, meio) == pytest.approx(10 * (1 + 0.5 * fila.BONUS[0]))
    assert heroi.dano_contra(10, longe) == 10


def test_primeira_fila_chega_a_zero_na_borda_sem_salto(jogo_limpo):
    jogo = jogo_limpo(Otaku)
    jogo.jogador.armas = []
    pegar(jogo, 2, nivel=3)
    dentro, fora = colocar(jogo, (149.9, 0), escala=50), colocar(jogo, (150, 0), escala=50)
    assert jogo.jogador.dano_contra(10, dentro) == pytest.approx(10, abs=0.02)
    assert jogo.jogador.dano_contra(10, fora) == 10


def test_stand_soca_a_frente_e_protege(jogo_limpo):
    from jogo.jogador.especiais import PunhosDoStand
    jogo = jogo_limpo(Otaku)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.olhando_esquerda = False
    frente, atras = colocar(jogo, (90, 0), escala=50), colocar(jogo, (-90, 0), escala=50)
    for inimigo in (frente, atras):
        inimigo.travar(30)                         # parados no lugar: um na frente, outro atrás
    vida_frente, vida_atras = frente.vida, atras.vida
    assert heroi.usar_especial(jogo)
    assert heroi.multiplicador("dano_recebido") == pytest.approx(heroi.especial.PROTECAO)
    rodar(jogo, PunhosDoStand.COMECO / 2)
    assert frente.vida == vida_frente              # os socos começam depois de um instante
    rodar(jogo, 1.0)
    assert frente.vida < vida_frente and atras.vida == vida_atras
    rodar(jogo, heroi.especial.DURACAO)
    assert not heroi.tem_bonus("stand")


# ---------------------------------------------------------------- Programador

def test_pato_de_borracha_passeia_atira_junta_notas_e_deixa_cafe(jogo_limpo):
    from jogo.ajudantes.ajudantes import BolhaDoPato, PatoDeBorrachaVoando
    from jogo.coletaveis.coletaveis import CopoDeCafe
    jogo = jogo_limpo(Programador)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    pato = pegar(jogo, 0)
    alvo = colocar(jogo, (250, 0), "pente_ram", escala=10)
    alvo.travar(60)
    rodar(jogo, 0.1)
    voando = pato.pato
    assert isinstance(voando, PatoDeBorrachaVoando) and voando.ativo
    nota = Nota(voando.posicao + (20, 0))
    jogo.adicionar(nota)
    rodar(jogo, PatoDeBorrachaVoando.INTERVALO_DOS_TIROS + 0.5)
    assert any(isinstance(e, BolhaDoPato) for e in jogo.entidades) or alvo.vida < alvo.vida_maxima
    assert nota.atraido or not nota.ativo                             # o pato puxou a nota para o aluno
    antes = heroi.especial.garrafa.municao
    voando._cafe = 0.01
    rodar(jogo, 0.1)
    caiu = any(isinstance(e, CopoDeCafe) for e in jogo.entidades)
    assert caiu or heroi.especial.garrafa.municao > antes              # caiu um café (ou o aluno já pegou)


def test_pato_de_borracha_reforca_teclado_e_virada_com_cafe_na_garrafa(jogo_limpo):
    jogo = jogo_limpo(Programador)
    heroi = jogo.jogador
    heroi.armas = []
    pegar(jogo, 0)
    rodar(jogo, 0.1)
    assert heroi.multiplicador("cafe") == 1                            # garrafa vazia: nada
    heroi.especial.garrafa.encher()
    rodar(jogo, 0.1)
    assert heroi.multiplicador("cafe") == pytest.approx(1.2)
    assert Otaku((0, 0)).multiplicador("cafe") == 1


def test_codigo_otimizado_deixa_mais_lento_ate_a_metade(jogo_limpo):
    jogo = jogo_limpo(Programador)
    jogo.jogador.armas = []
    codigo = pegar(jogo, 1)
    alvo = colocar(jogo, (300, 0), escala=50)
    jogo.rng.random = lambda: 0.0                                      # toda vez sai a lentidão
    for _ in range(40):
        codigo.ao_acertar_com_projetil(alvo, jogo.jogador, jogo)
    assert alvo.fator_lento == pytest.approx(CodigoOtimizado.PISO)
    assert alvo.lento == pytest.approx(CodigoOtimizado.DURACAO)
    outro = colocar(jogo, (-300, 0), escala=50)
    codigo.ao_acertar_com_projetil(outro, jogo.jogador, jogo)
    assert outro.fator_lento == pytest.approx(1 - CodigoOtimizado.LENTIDAO)


def test_deadline_enche_com_inimigo_colado_e_estoura(jogo_limpo):
    jogo = jogo_limpo(Programador)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    prazo = pegar(jogo, 2)
    longe = colocar(jogo, (200, 0), escala=50)
    longe.travar(60)
    rodar(jogo, 1)
    assert prazo.prazo == 0                                            # ninguém perto: o prazo não aperta
    colado = colocar(jogo, (40, 0), "pente_ram", escala=50)
    colado.travar(60)
    vida = colado.vida
    rodar(jogo, 2)
    assert 40 < prazo.prazo < 60 and prazo.contador.startswith("PRAZO")
    rodar(jogo, 2.1)
    assert prazo.prazo < 10 and colado.vida < vida                       # estourou e feriu
    assert colado.empurrao.length() > 0 or colado.posicao.distance_to(heroi.posicao) > 40


# ---------------------------------------------------------------- Mestre de RPG

def test_critico_natural_rola_de_novo_e_bate_mais_forte(jogo_limpo):
    jogo = jogo_limpo(MestreDeRPG)
    heroi = jogo.jogador
    heroi.armas = []
    natural = pegar(jogo, 0)
    heroi.chance_critico = 1.0
    jogo.rng.uniform = lambda a, b: 1.0
    alvo = colocar(jogo, (300, 0), escala=100)
    vida = alvo.vida
    jogo.causar_dano(alvo, 10)
    assert vida - alvo.vida == round(10 * natural.ESTENDIDO[0])       # 3x em vez de 2x
    heroi.chance_critico = 0.0
    assert natural.multiplicar_critico(2.0, alvo, heroi, jogo) == 2.0  # sem a segunda rolagem: crítico comum


def test_imobilizar_pessoa_prende_os_comuns_e_nao_os_chefes(jogo_limpo):
    from jogo.efeitos import SeloDeImobilizar
    jogo = jogo_limpo(MestreDeRPG)
    jogo.jogador.armas = []
    imobilizar = pegar(jogo, 1)
    jogo.rng.random = lambda: 0.0
    bug = colocar(jogo, (300, 0), escala=50)
    imobilizar.ao_acertar(bug, jogo.jogador, jogo)
    assert bug.travado == pytest.approx(ImobilizarPessoa.DURACAO)
    jogo._incorporar_novas()
    assert any(isinstance(e, SeloDeImobilizar) for e in jogo.entidades)
    chefe = colocar(jogo, (0, 300), "chefe_calculo")
    imobilizar.ao_acertar(chefe, jogo.jogador, jogo)
    assert chefe.travado == 0


def test_o_mestre_manda_da_critico_e_o_critico_adianta_o_especial(jogo_limpo):
    jogo = jogo_limpo(MestreDeRPG)
    heroi = jogo.jogador
    manda = pegar(jogo, 2, nivel=3)
    assert heroi.chance_critico == pytest.approx(OMestreManda.CRITICO[2])
    heroi.especial.restante = 50
    jogo.rng.random = lambda: 0.0
    manda.ao_critico(None, heroi, jogo)
    assert heroi.especial.restante == pytest.approx(50 - OMestreManda.ADIANTA_O_ESPECIAL)


def test_rodada_extra_faz_as_armas_atacarem_quase_sem_parar(jogo_limpo):
    from jogo.armas.arma import ArmaDeDisparo
    jogo = jogo_limpo(MestreDeRPG)
    heroi = jogo.jogador
    heroi.imortal = True
    dado = heroi.armas[0]
    assert heroi.usar_especial(jogo)
    dado.espera = 0
    dado.atualizar(1 / 60, jogo, heroi)
    assert dado.espera == pytest.approx(max(ArmaDeDisparo.ESPERA_MINIMA, 1.25 * RodadaExtra.PRESSA))
    dado.espera = 0
    heroi.armas[0].ATRIBUTOS = {**dado.ATRIBUTOS, "recarga": (0.5,) * 4}    # recarga curta esbarra no mínimo
    dado.atualizar(1 / 60, jogo, heroi)
    assert dado.espera == pytest.approx(ArmaDeDisparo.ESPERA_MINIMA)
    rodar(jogo, RodadaExtra.DURACAO + 0.1)
    assert heroi.multiplicador("recarga") == 1


def test_rodada_extra_dispara_na_hora_quem_estava_no_meio_da_recarga(jogo_limpo):
    from jogo.armas.arma import ArmaDeDisparo
    jogo = jogo_limpo(MestreDeRPG)
    heroi = jogo.jogador
    dado = heroi.armas[0]
    dado.espera = 1.0                                   # faltava 1 s para o próximo dado
    assert heroi.usar_especial(jogo)
    assert dado.espera <= ArmaDeDisparo.ESPERA_MINIMA


# ---------------------------------------------------------------- Monitor

def test_gabarito_marca_e_o_marcado_leva_mais_dano(jogo_limpo):
    jogo = jogo_limpo(Monitor)
    pegar(jogo, 2)
    jogo.rng.random = lambda: 0.0                       # sempre marca, nunca crítico
    alvo = colocar(jogo, (300, 0), "pente_ram", escala=100)
    jogo.causar_dano(alvo, 10)
    assert alvo.marcado
    vida = alvo.vida
    jogo.rng.uniform = lambda a, b: 1.0                 # sem a variação de ±10%
    jogo.causar_dano(alvo, 100)
    assert vida - alvo.vida == pytest.approx(125)


def test_gabarito_marca_no_maximo_13(jogo_limpo):
    from jogo.jogador.habilidades import Gabarito
    jogo = jogo_limpo(Monitor)
    jogo.jogador.armas = []
    gabarito = pegar(jogo, 2)
    jogo.rng.random = lambda: 0.0
    bugs = [colocar(jogo, (300 + 30 * i, 0), escala=50) for i in range(15)]
    for bug in bugs:
        gabarito.ao_acertar(bug, jogo.jogador, jogo)
    assert sum(b.marcado for b in bugs) == Gabarito.MAXIMO_DE_MARCADOS


def test_aluno_ouvinte_corre_ate_o_inimigo_e_empurra(jogo_limpo):
    from jogo.ajudantes.ajudantes import AlunoOuvinteCorrendo
    jogo = jogo_limpo(Monitor)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    pegar(jogo, 0)
    jogo.rng.random = lambda: 0.0                       # o encontrão sempre prende
    alvo = colocar(jogo, (250, 0), "pente_ram", escala=50)
    rodar(jogo, 0.1)
    ouvinte = next(e for e in jogo.entidades if isinstance(e, AlunoOuvinteCorrendo))
    rodar(jogo, 1.5)
    assert alvo.vida < alvo.vida_maxima and alvo.travado > 0
    assert ouvinte.posicao.distance_to(heroi.posicao) > 100       # foi até lá


def test_plantao_de_duvidas_fere_em_volta_quando_o_monitor_se_cura(jogo_limpo):
    jogo = jogo_limpo(Monitor)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    plantao = pegar(jogo, 1)
    perto, longe = colocar(jogo, (60, 0), escala=50), colocar(jogo, (300, 0), escala=50)
    for bug in (perto, longe):
        bug.travar(30)
    heroi.regeneracao = 5                               # regeneração contínua não dispara
    rodar(jogo, 1)
    assert perto.vida == perto.vida_maxima
    heroi.regeneracao = 0
    heroi.vida = 10
    heroi.curar(20)
    rodar(jogo, 0.1)
    assert perto.vida < perto.vida_maxima and longe.vida == longe.vida_maxima
    perdeu = perto.vida_maxima - perto.vida
    assert perdeu >= (plantao.DANO[0] + plantao.DANO_POR_VIDA * 20) * 0.9 - 1


def test_revisao_para_prova_reforca_e_as_asas_ferem_e_curam(jogo_limpo):
    from jogo.jogador.especiais import AsasDaRevisao, RevisaoParaProva
    jogo = jogo_limpo(Monitor)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    jogo.rng.random = lambda: 0.0                       # toda asa cura
    perto = colocar(jogo, (80, 0), "pente_ram", escala=50)
    perto.travar(30)
    heroi.vida = 10
    assert heroi.usar_especial(jogo)
    assert heroi.multiplicador("dano") == pytest.approx(RevisaoParaProva.REFORCO)
    assert heroi.multiplicador("cura") == pytest.approx(RevisaoParaProva.REFORCO)
    rodar(jogo, 0.1)
    assert any(isinstance(e, AsasDaRevisao) for e in jogo.entidades)
    assert perto.vida < perto.vida_maxima and heroi.vida > 10
    vida = perto.vida
    rodar(jogo, 0.5)
    assert perto.vida == vida                           # a mesma asa só volta a ferir depois de 1 s
    rodar(jogo, 0.6)
    assert perto.vida < vida


# ---------------------------------------------------------------- Gamer

def test_pilha_nova_cai_de_quem_morre_e_da_experiencia_e_choque(jogo_limpo):
    from jogo.coletaveis.coletaveis import PilhaCarregada
    jogo = jogo_limpo(Gamer)
    heroi = jogo.jogador
    heroi.armas = []
    pilha = pegar(jogo, 0)
    jogo.rng.random = lambda: 0.0
    morto = colocar(jogo, (300, 0), escala=50)
    pilha.ao_eliminar(morto, heroi, jogo)
    jogo._incorporar_novas()
    [caida] = [e for e in jogo.entidades if isinstance(e, PilhaCarregada)]
    assert caida.experiencia == max(1, round(morto.valor_em_experiencia * pilha.EXPERIENCIA_EXTRA[0]))
    perto = colocar(jogo, (300, 40), escala=50)
    antes = heroi.experiencia
    caida.ao_coletar(jogo)
    assert heroi.experiencia > antes or heroi.nivel > 1
    assert perto.travado > 0 and perto.vida < perto.vida_maxima
    caida.atraido = False
    caida.puxar_experiencia()                           # o Ímã também puxa a pilha
    assert caida.atraido


def test_nivel_do_jogador_cresce_com_o_nivel(jogo_limpo):
    from jogo.jogador.habilidades import NivelDoJogador
    jogo = jogo_limpo(Gamer)
    heroi = jogo.jogador
    pegar(jogo, 1)
    base = heroi.mult_dano
    heroi.nivel = 20
    heroi.recalcular_atributos()
    assert heroi.mult_dano == pytest.approx(base / (1 + NivelDoJogador.DANO_POR_NIVEL[0]) * (1 + 0.20))
    assert heroi.chance_critico == pytest.approx(2 * NivelDoJogador.CRITICO_A_CADA_10[0])


def test_level_up_solta_um_anel_que_fere_a_cada_nivel(jogo_limpo):
    from jogo.efeitos import AnelDeLevelUp
    jogo = jogo_limpo(Gamer)
    heroi = jogo.jogador
    heroi.armas = []
    heroi.imortal = True
    pegar(jogo, 2)
    alvo = colocar(jogo, (60, 0), "pente_ram", escala=50)
    alvo.travar(30)
    heroi.ao_subir_de_nivel(jogo)
    jogo._incorporar_novas()
    [anel] = [e for e in jogo.entidades if isinstance(e, AnelDeLevelUp)]
    assert anel.duracao == pytest.approx(5.0)
    rodar(jogo, 0.1)
    vida = alvo.vida
    assert vida < alvo.vida_maxima
    rodar(jogo, 0.6)
    assert alvo.vida < vida                             # fere de novo a cada meio segundo


# ---------------------------------------------------------------- Calouro

def test_veterano_camarada_entra_em_campo_e_ataca(jogo_limpo):
    jogo = jogo_limpo(Calouro)
    pegar(jogo, 1)
    rodar(jogo, 0.1)
    veteranos = [e for e in jogo.entidades if isinstance(e, Veterano)]
    assert len(veteranos) == 1 and veteranos[0].multiplicador_dano == pytest.approx(0.5)
    assert [type(a) for a in veteranos[0].armas] == [type(jogo.jogador.armas[0])]


def test_veterano_camarada_usa_mais_armas_do_aluno_nos_niveis_2_e_3(jogo_limpo):
    """Como o Friend da Mumei: 50/65/80% da força; a inicial e mais 1 e 2 armas que o aluno carrega, sorteadas,
    nunca colab. Sem arma para emprestar, a vaga espera."""
    from jogo.armas.caramelo import Caramelo
    from jogo.armas.colabs import AulaExpositiva
    from jogo.armas.pequi import PequiExplosivo
    jogo = jogo_limpo(Calouro)
    heroi = jogo.jogador
    heroi.armas = [heroi.arma_inicial, Caramelo(), AulaExpositiva()]
    camarada = pegar(jogo, 1, nivel=2)
    rodar(jogo, 0.1)
    [veterano] = [e for e in jogo.entidades if isinstance(e, Veterano)]
    assert veterano.forca == pytest.approx(0.65)
    assert [type(a) for a in veterano.armas] == [type(heroi.arma_inicial), Caramelo]
    heroi.subir_nivel_habilidade(camarada)
    rodar(jogo, 0.1)
    assert veterano.forca == pytest.approx(0.80)
    assert len(veterano.armas) == 2                                  # a colab não entra: a vaga espera
    heroi.armas.append(PequiExplosivo())
    rodar(jogo, 0.1)
    assert {type(a) for a in veterano.armas[1:]} == {Caramelo, PequiExplosivo}
    copia_do_caramelo = next(a for a in veterano.armas if type(a) is Caramelo)
    heroi.armas = [a for a in heroi.armas if type(a) is not Caramelo]    # o caramelo saiu (virou colab)
    rodar(jogo, 0.1)
    assert [type(a) for a in veterano.armas] == [type(heroi.arma_inicial), PequiExplosivo]
    assert not copia_do_caramelo.cachorros                            # os cachorros da cópia foram embora


def test_aprendendo_rapido_cresce_com_a_turma_na_tela(jogo_limpo):
    jogo = jogo_limpo(Calouro)
    jogo.jogador.armas = []
    pegar(jogo, 0)
    jogo.camera.seguir(jogo.jogador.posicao)
    for i in range(5):
        colocar(jogo, pygame.Vector2(150, 0).rotate(72 * i), "pente_ram").travar(30)
    jogo.placar.eliminacoes = 250
    rodar(jogo, 0.5)
    assert jogo.jogador.multiplicador("dano") == pytest.approx(1 + 5 * 0.01 + 2 * 0.01)


def test_pegando_o_jeito_a_cada_20_eliminacoes(jogo_limpo):
    from jogo.jogador.habilidades import PegandoOJeito
    jogo = jogo_limpo(Calouro)
    heroi = jogo.jogador
    jeito = pegar(jogo, 2)
    heroi.vida = 10
    alvo = colocar(jogo, (300, 0), escala=50)
    for _ in range(19):
        jeito.ao_eliminar(alvo, heroi, jogo)
    assert jeito.contador == "JEITO 19/20" and not heroi.tem_bonus("pegando_o_jeito")
    jeito.ao_eliminar(alvo, heroi, jogo)
    assert heroi.tem_bonus("pegando_o_jeito") and heroi.multiplicador("dano") == pytest.approx(1 + PegandoOJeito.BONUS[0])
    assert heroi.vida > 10 and jeito.eliminacoes == 0


def test_calouro_muda_de_periodo_a_cada_10_niveis(jogo_limpo):
    jogo = jogo_limpo(Calouro)
    heroi = jogo.jogador
    dano = heroi.mult_dano
    jogo.dar_experiencia(sum(heroi.experiencia_do_nivel(n) for n in range(1, 11)))
    assert heroi.nivel == 11 and heroi.periodo == 2
    assert heroi.mult_dano == pytest.approx(dano * 1.05)
    assert any("2º período" in texto for texto, _ in jogo.anuncios)


# ---------------------------------------------------------------- Cara da Carona

def test_buzina_a_cada_10_s_fere_mais_quem_esta_perto_e_atordoa_ate_75_px(jogo_limpo):
    jogo = jogo_limpo(CaraDaCarona)
    jogo.jogador.armas = []
    jogo.jogador.imortal = True
    buzina = pegar(jogo, 0)
    assert buzina.multiplicador_da_distancia(0) == pytest.approx(4.0)
    assert buzina.multiplicador_da_distancia(20) == pytest.approx(4.0)
    assert buzina.multiplicador_da_distancia(200) == pytest.approx(1.0)
    perto = colocar(jogo, (50, 0), "pente_ram", escala=10)
    longe = colocar(jogo, (-150, 0), "pente_ram", escala=10)
    for alvo in (perto, longe):
        alvo.velocidade = 0
    rodar(jogo, 9.9)
    assert perto.vida == perto.vida_maxima
    rodar(jogo, 0.2)
    assert perto.vida_maxima - perto.vida > longe.vida_maxima - longe.vida > 0
    assert perto.travado > 1.5 and longe.travado == 0


def test_lotacao_ganha_caronas_e_um_desce_no_golpe_derrubando_os_colados(jogo_limpo):
    from jogo.jogador.habilidades import Lotacao
    jogo = jogo_limpo(CaraDaCarona)
    heroi = jogo.jogador
    heroi.armas = []
    lotacao = pegar(jogo, 1)
    assert lotacao.caronas == 0
    lotacao.atualizar(Lotacao.INTERVALO, heroi, jogo)
    assert lotacao.contador == "CARONAS 2/4"
    for _ in range(5):
        lotacao.atualizar(Lotacao.INTERVALO, heroi, jogo)
    assert lotacao.caronas == 4                                       # para no máximo do nível
    colado = colocar(jogo, (40, 0), "pente_ram")
    tia = colocar(jogo, (0, 45), "tia_da_cantina")
    longe = colocar(jogo, (200, 0), "pente_ram")
    vida = heroi.vida
    assert not jogo.ferir_jogador(10, atacante=colado)               # o encostão não dói
    assert heroi.vida == vida and lotacao.caronas == 3
    assert not colado.ativo and tia.ativo and longe.ativo


def test_lotacao_nao_segura_golpe_de_chefe_mini_chefe_nem_projetil(jogo_limpo):
    """Como no HoloCure, a algema só pega quem encosta e pode ser preso: o resto dói e não gasta carona."""
    from jogo.jogador.habilidades import Lotacao
    jogo = jogo_limpo(CaraDaCarona)
    heroi = jogo.jogador
    heroi.armas = []
    lotacao = pegar(jogo, 1)
    lotacao.atualizar(Lotacao.INTERVALO, heroi, jogo)
    tia = colocar(jogo, (0, 45), "tia_da_cantina")
    for golpe in ({"atacante": tia}, {}):                            # mini-chefe encostando; projétil ou ataque de longe
        heroi.invencivel = 0
        vida = heroi.vida
        assert jogo.ferir_jogador(5, **golpe)
        assert heroi.vida < vida and lotacao.caronas == 2


def test_encostao_algemado_pela_lotacao_ainda_soma_fe(jogo_limpo):
    """Como no HoloCure: quem é algemado não dói, mas a Fé no Fusca conta o golpe."""
    from jogo.jogador.habilidades import Lotacao
    jogo = jogo_limpo(CaraDaCarona)
    heroi = jogo.jogador
    heroi.armas = []
    fe = pegar(jogo, 2)                                              # pega a fé antes: mesmo assim ela vê o golpe por último
    lotacao = pegar(jogo, 1)
    lotacao.atualizar(Lotacao.INTERVALO, heroi, jogo)
    jogo.rng.random = lambda: 0.0
    bug = colocar(jogo, (30, 0), "pente_ram")
    vida = heroi.vida
    assert not jogo.ferir_jogador(10, atacante=bug)
    assert heroi.vida == vida and lotacao.caronas == 1 and fe.fe == 1


def test_fe_no_fusca_acelera_as_armas_junta_fe_e_salva_da_queda(jogo_limpo):
    from jogo.jogador.habilidades import FeNoFusca
    jogo = jogo_limpo(CaraDaCarona)
    heroi = jogo.jogador
    recarga = heroi.mult_recarga
    fe = pegar(jogo, 2)
    assert heroi.mult_recarga == pytest.approx(recarga / 1.05)
    assert fe.ao_ser_atingido(50, heroi, jogo) == 50                  # sem fé, o golpe que derruba derruba
    jogo.rng.random = lambda: 0.0
    for _ in range(12):
        assert fe.ao_ser_atingido(1, heroi, jogo) == 1
    assert fe.contador == "FÉ 10/10"
    heroi.vida = 3
    assert fe.ao_ser_atingido(50, heroi, jogo) == 0
    assert heroi.vida == pytest.approx(heroi.vida_maxima * FeNoFusca.VIDA_POR_FE * 10)
    assert heroi.invencivel == pytest.approx(FeNoFusca.INVENCIVEL_POR_FE * 10) and fe.fe == 0


# ---------------------------------------------------------------- polimorfismo dos ganchos

def test_itens_e_habilidades_reagem_pelos_mesmos_ganchos(jogo_limpo):
    from jogo.itens.item import Item
    from jogo.jogador.reacao import ReageAoJogo
    assert issubclass(Item, ReageAoJogo) and issubclass(Habilidade, ReageAoJogo)
    jogo = jogo_limpo(Otaku)
    pegar(jogo, 0)
    alvo = colocar(jogo, (300, 0))
    jogo.causar_dano(alvo, 9999)
    jogo._incorporar_novas()
    assert any(isinstance(e, Nota) for e in jogo.entidades)


def test_gabarito_marca_tambem_mini_chefe(jogo_limpo):
    """MiniChefe tem o próprio `marcar` (efeitos na tela): o X da caneta não pode colidir com ele."""
    jogo = jogo_limpo(Monitor)
    pegar(jogo, 2)
    jogo.rng.random = lambda: 0.0
    tia = colocar(jogo, (300, 0), "tia_da_cantina")
    jogo.causar_dano(tia, 10)
    assert tia.marcado


def test_cada_habilidade_e_especial_tem_o_proprio_icone():
    from jogo.jogador.especiais import Calourada, ModoTurbo, ViradaDeNoite
    from jogo.nucleo.recursos import Recursos
    classes = list(HABILIDADES) + [ModoTurbo, Calourada, ViradaDeNoite]
    icones = [c.ICONE for c in classes]
    assert all((Recursos.pasta / icone).is_file() for icone in icones)
    assert len(set(icones)) == len(icones)               # nenhum ícone repetido entre elas
