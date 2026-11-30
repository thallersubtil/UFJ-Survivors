"""Armas exclusivas (a arma inicial de cada classe só ela tem, como no HoloCure), as quatro armas exclusivas novas
e as colabs que só usam armas comuns."""
import pygame
import pytest

from jogo.ajudantes.colabs_novas import FolhaEmEspiral, Latido, PequiEmArco, QuadroGigante, RastroDeSinal
from jogo.ajudantes.golpes import (AlfineteVoando, EstouroDoVisto, FuscaArrancando, LightstickGirando, TeclaDaRajada,
                                  VistoGirando)
from jogo.armas.apostila import Apostila
from jogo.armas.arma import Arma
from jogo.armas.caneta_correcao import CanetaDeCorrecao
from jogo.armas.caramelo import Caramelo
from jogo.armas.colabs import AulaExpositiva, Caramelo5G, CatapultaDoCerrado, Colab
from jogo.armas.controle import Controle
from jogo.armas.dado import DadoDeVinteLados
from jogo.armas.fusca import FuscaAzul
from jogo.armas.lightstick import Lightstick
from jogo.armas.mapa_do_campus import MapaDoCampus
from jogo.armas.pequi import PequiExplosivo
from jogo.armas.quadro_branco import QuadroBranco
from jogo.armas.regua import ReguaDeUmMetro
from jogo.armas.teclado import TecladoMecanico
from jogo.armas.wifi import WifiEduroam
from jogo.inimigos.bug import Bug
from jogo.jogador.classes import (CLASSES, Calouro, CaraDaCarona, Gamer, MestreDeRPG, Monitor, Otaku,
                                  Programador)
from jogo.progressao import Progressao

EXCLUSIVAS = {Otaku: Lightstick, Programador: TecladoMecanico, MestreDeRPG: DadoDeVinteLados,
              Monitor: CanetaDeCorrecao, Gamer: Controle, Calouro: MapaDoCampus, CaraDaCarona: FuscaAzul}
NOVAS = [Lightstick, TecladoMecanico, CanetaDeCorrecao, MapaDoCampus, FuscaAzul]
COLABS_NOVAS = [AulaExpositiva, Caramelo5G, CatapultaDoCerrado]


def jogo_com_bugs(jogo_limpo, *deslocamentos, classe=None):
    jogo = jogo_limpo(classe) if classe else jogo_limpo()
    jogo.jogador.armas = []
    bugs = []
    for deslocamento in deslocamentos:
        bug = Bug(jogo.jogador.posicao + deslocamento)
        bug.velocidade = 0
        bug.vida_maxima = 10_000
        bug.vida = 10_000
        bugs.append(bug)
        jogo.adicionar(bug)
    jogo._incorporar_novas()
    jogo.grade.reconstruir(jogo.inimigos)
    return jogo, bugs


def novas(jogo, tipo):
    jogo._incorporar_novas()
    return [e for e in jogo.entidades if isinstance(e, tipo)]


def no_maximo(arma):
    arma.nivel = arma.NIVEL_MAXIMO
    return arma


def rodar(jogo, entidades, segundos, dt=1 / 30):
    """Avança só as entidades dadas (e as que elas criarem do mesmo tipo), sem o resto do jogo."""
    tipos = tuple({type(e) for e in entidades})
    for _ in range(round(segundos / dt)):
        for entidade in [e for e in jogo.entidades if isinstance(e, tipos) and e.ativo]:
            entidade.atualizar(dt, jogo)
        jogo._incorporar_novas()


def vida(bug):
    return bug.vida


# ------------------------------------------------------------------ a regra

@pytest.mark.parametrize("classe, arma", EXCLUSIVAS.items())
def test_cada_classe_comeca_com_a_sua_arma_exclusiva(classe, arma):
    heroi = classe((0, 0))
    assert [type(a) for a in heroi.armas] == [arma] and heroi.arma_inicial is heroi.armas[0]
    assert arma.EXCLUSIVA


def test_so_as_armas_iniciais_sao_exclusivas():
    assert not Arma.EXCLUSIVA
    assert all(not a.EXCLUSIVA for a in Progressao.ARMAS)
    assert len(Progressao.ARMAS) == 11


@pytest.mark.parametrize("classe", CLASSES)
def test_nenhuma_carta_nem_bau_oferece_arma_exclusiva(classe):
    heroi = classe((0, 0))
    heroi.desbloqueios = frozenset(c.__name__ for c in Progressao.ARMAS)
    novas_armas = {o.origem for o in Progressao.candidatas(heroi) if o.tipo == "nova"}
    assert novas_armas and not any(getattr(o, "EXCLUSIVA", False) for o in novas_armas)


def test_exclusiva_nao_vira_carta_nem_se_alguem_puser_na_lista(monkeypatch):
    """A regra está em `candidatas`, não só na lista de armas comuns."""
    monkeypatch.setattr(Progressao, "ARMAS", Progressao.ARMAS + (Lightstick,))
    heroi = Programador((0, 0))
    assert not any(o.origem is Lightstick for o in Progressao.candidatas(heroi))


def test_nenhuma_colab_usa_arma_exclusiva():
    for receita in Colab.RECEITAS:
        assert not any(ingrediente.EXCLUSIVA for ingrediente in receita.INGREDIENTES), receita.NOME


def test_a_arma_exclusiva_continua_subindo_de_nivel_nas_cartas():
    heroi = Otaku((0, 0))
    assert any(o.tipo == "melhoria" and o.origem is Lightstick for o in Progressao.candidatas(heroi))


@pytest.mark.parametrize("classe", NOVAS)
def test_tabelas_das_armas_exclusivas_novas(classe):
    for valores in classe.ATRIBUTOS.values():
        assert len(valores) == classe.NIVEL_MAXIMO
    assert len(classe.MELHORIAS) == classe.NIVEL_MAXIMO - 1
    dano = classe.ATRIBUTOS["dano"]
    assert dano[3] >= 1.6 * dano[2]
    assert classe.NOME and classe.DESCRICAO and classe.ICONE


# ------------------------------------------------------------------ Lightstick

def test_lightstick_vai_acerta_volta_e_acerta_de_novo(jogo_limpo, monkeypatch):
    monkeypatch.setitem(Lightstick.ATRIBUTOS, "quantidade", (1, 1, 1, 1))
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    golpes = []
    original = jogo.causar_dano
    jogo.causar_dano = lambda alvo, *a, **k: golpes.append(alvo) or original(alvo, *a, **k)
    Lightstick().disparar(jogo, jogo.jogador)
    [bastao] = novas(jogo, LightstickGirando)
    rodar(jogo, [bastao], 2.0)
    assert golpes == [bug, bug]                       # na ida e na volta
    assert not bastao.ativo                           # voltou para a mão


def test_lightstick_sai_em_leque_com_mais_bastoes_por_nivel(jogo_limpo):
    jogo, _ = jogo_com_bugs(jogo_limpo, (150, 0))
    Lightstick().disparar(jogo, jogo.jogador)
    assert len(novas(jogo, LightstickGirando)) == Lightstick.ATRIBUTOS["quantidade"][0] == 2
    jogo, _ = jogo_com_bugs(jogo_limpo, (150, 0))
    no_maximo(Lightstick()).disparar(jogo, jogo.jogador)
    assert len(novas(jogo, LightstickGirando)) == 4


def test_encore_enfraquece_o_inimigo_de_um_de_tres_jeitos(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    arma = no_maximo(Lightstick())
    jogo.rng.random = lambda: 0.0                     # sempre enfraquece
    for jeito, confere in ((0, lambda b: b.fraqueza > 0), (1, lambda b: b.lento > 0), (2, lambda b: b.exposto > 0)):
        jogo.rng.choice = lambda opcoes, j=jeito: opcoes[j]
        arma.ao_acertar(bug, jogo, jogo.jogador)
        assert confere(bug)
    assert bug.fator_de_dano_recebido == pytest.approx(1 + Lightstick.ENFRAQUECIMENTO)


def test_lightstick_abaixo_do_maximo_nao_enfraquece(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    jogo.rng.random = lambda: 0.0
    Lightstick().ao_acertar(bug, jogo, jogo.jogador)
    assert bug.fraqueza == bug.lento == bug.exposto == 0


# ------------------------------------------------------------------ Teclado Mecânico

def test_teclado_solta_a_rajada_tecla_por_tecla_no_inimigo_mais_perto(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (0, 200))
    teclado = TecladoMecanico()
    teclado.atualizar(1 / 60, jogo, jogo.jogador)
    assert len(novas(jogo, TeclaDaRajada)) == 1                   # a primeira sai na hora...
    for _ in range(12):
        teclado.atualizar(1 / 60, jogo, jogo.jogador)
    teclas = novas(jogo, TeclaDaRajada)
    assert len(teclas) == 3                                       # ...e as outras uma a uma, 4 quadros depois
    assert all(t.velocidade.y > 0 and t.perfuracao == 5 for t in teclas)
    assert teclado.espera > 1.3                                   # a rajada volta só depois da recarga
    rodar(jogo, teclas, 1.0)
    assert bug.vida < 10_000


def test_teclado_atravessa_todo_mundo_do_nivel_3(jogo_limpo):
    jogo, _ = jogo_com_bugs(jogo_limpo, (200, 0))
    teclado = TecladoMecanico()
    teclado.nivel = 3
    teclado.atualizar(1 / 60, jogo, jogo.jogador)
    [tecla] = novas(jogo, TeclaDaRajada)
    assert tecla.perfuracao >= TecladoMecanico.TODOS and tecla.velocidade.length() == pytest.approx(540)


def test_ctrl_alt_del_seis_teclas_maiores_e_headshot(jogo_limpo):
    jogo, _ = jogo_com_bugs(jogo_limpo, (200, 0))
    jogo.rng.random = lambda: 0.0                                 # toda tecla sai dourada
    teclado = no_maximo(TecladoMecanico())
    for _ in range(30):
        teclado.atualizar(1 / 60, jogo, jogo.jogador)
    teclas = novas(jogo, TeclaDaRajada)
    assert len(teclas) == 6 and all(t.headshot for t in teclas)
    comum = TeclaDaRajada((0, 0), (1, 0), 1, "Q", 1)
    assert teclas[0].raio > comum.raio
    assert teclas[0].dano == pytest.approx(teclado.valor("dano") * TecladoMecanico.DANO_DO_HEADSHOT)


# ------------------------------------------------------------------ Caneta de Correção

def test_caneta_risca_um_visto_que_atravessa_e_volta_a_ferir(jogo_limpo):
    jogo, (perto, longe) = jogo_com_bugs(jogo_limpo, (60, 0), (160, 0))
    CanetaDeCorrecao().disparar(jogo, jogo.jogador)
    [visto] = novas(jogo, VistoGirando)
    assert visto.velocidade.x > 0 and visto.DURACAO == pytest.approx(0.5)
    rodar(jogo, [visto], 0.5)
    assert perto.vida < 10_000 and longe.vida < 10_000             # atravessou os dois
    visto2 = VistoGirando(perto.posicao, (0, 0), 10, 16, 1.0)
    jogo.adicionar(visto2)
    visto2.verificar_colisao(jogo)
    vida = perto.vida
    visto2.verificar_colisao(jogo)
    assert perto.vida == vida                                       # o mesmo visto não fere de novo na hora...
    visto2.tempo += VistoGirando.INTERVALO_POR_INIMIGO
    visto2.verificar_colisao(jogo)
    assert perto.vida < vida                                        # ...só a cada 10 quadros


def test_correcao_em_massa_tres_vistos_que_estouram_no_fim(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (300, 0))
    caneta = no_maximo(CanetaDeCorrecao())
    caneta.disparar(jogo, jogo.jogador)
    vistos = novas(jogo, VistoGirando)
    assert len(vistos) == 3 and all(v.estouro is not None for v in vistos)
    rodar(jogo, vistos, caneta.valor("duracao") + 0.1)
    assert len(novas(jogo, EstouroDoVisto)) == 3


def test_mapa_joga_alfinetes_em_leque_um_depois_do_outro(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    mapa = MapaDoCampus()
    mapa.atualizar(1 / 60, jogo, jogo.jogador)
    assert len(novas(jogo, AlfineteVoando)) == 1
    for _ in range(6):
        mapa.atualizar(1 / 60, jogo, jogo.jogador)
    alfinetes = novas(jogo, AlfineteVoando)
    assert len(alfinetes) == 2 and alfinetes[0].velocidade.angle_to(alfinetes[1].velocidade) != 0
    assert all(a.perfuracao == 5 and a.velocidade.x > 0 for a in alfinetes)
    rodar(jogo, alfinetes, 0.5)
    assert bug.vida < 10_000
    assert mapa.ALCANCE == pytest.approx(540 * 25 / 60)


def test_gps_os_alfinetes_perseguem_outros_inimigos(jogo_limpo):
    jogo, (primeiro, segundo) = jogo_com_bugs(jogo_limpo, (100, 0), (100, 200))
    alfinete = AlfineteVoando(jogo.jogador.posicao + (80, 0), (1020, 0), 10, 10, 1.0, 15, perseguicoes=3)
    jogo.adicionar(alfinete)
    jogo._incorporar_novas()
    alfinete.posicao = pygame.Vector2(primeiro.posicao)
    alfinete.verificar_colisao(jogo)
    assert primeiro.vida < 10_000 and alfinete.perseguicoes == 2
    assert alfinete.velocidade.y > 0                                # virou para o segundo, embaixo
    no_maximo_mapa = no_maximo(MapaDoCampus())
    no_maximo_mapa.disparar(jogo, jogo.jogador)
    for _ in range(20):
        no_maximo_mapa.atualizar(1 / 60, jogo, jogo.jogador)
    assert sum(a.perseguicoes == MapaDoCampus.PERSEGUICOES for a in novas(jogo, AlfineteVoando)) == 4


# ------------------------------------------------------------------ Fusca Azul

def test_fusca_arranca_em_linha_reta_no_mais_perto_e_atropela_ate_3(jogo_limpo):
    jogo, bugs = jogo_com_bugs(jogo_limpo, (150, 0), (200, 0), (250, 0), (300, 0))
    fusca = FuscaAzul()
    fusca.disparar(jogo, jogo.jogador)
    [carro] = novas(jogo, FuscaArrancando)
    assert carro.velocidade.x == pytest.approx(480) and carro.velocidade.y == pytest.approx(0)
    rodar(jogo, [carro], 1.0, dt=1 / 60)
    assert [b.vida < 10_000 for b in bugs] == [True, True, True, False]
    assert all(b.empurrao.length() == 0 for b in bugs)            # no nível 1 ainda não empurra
    assert fusca.ALCANCE == pytest.approx(960)


def test_fusca_do_nivel_3_corre_o_dobro_e_empurra(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    fusca = FuscaAzul()
    fusca.nivel = 3
    fusca.disparar(jogo, jogo.jogador)
    [carro] = novas(jogo, FuscaArrancando)
    assert carro.velocidade.length() == pytest.approx(960) and carro.empurra
    rodar(jogo, [carro], 0.3, dt=1 / 60)
    assert bug.vida < 10_000 and bug.empurrao.x > 0


def test_fusca_turbo_dobra_o_dano_na_arrancada_e_atropela_8(jogo_limpo):
    jogo, _ = jogo_com_bugs(jogo_limpo)
    no_maximo(FuscaAzul()).disparar(jogo, jogo.jogador)
    [carro] = novas(jogo, FuscaArrancando)
    assert carro.turbo and carro.perfuracao == 8 and carro.raio == 16
    assert carro.fator_da_arrancada == pytest.approx(2.0)
    carro.tempo = FuscaArrancando.ARRANCADA / 2
    assert carro.fator_da_arrancada == pytest.approx(1.5)
    carro.tempo = FuscaArrancando.ARRANCADA + 0.1
    assert carro.fator_da_arrancada == pytest.approx(1.0)
    comum = FuscaArrancando(pygame.Vector2(), (480, 0), 18, 3, 14, 2.0)
    assert comum.fator_da_arrancada == 1.0


# ------------------------------------------------------------------ colabs novas

@pytest.mark.parametrize("receita, ingredientes", [(AulaExpositiva, {Apostila, QuadroBranco}),
                                                    (Caramelo5G, {Caramelo, WifiEduroam}),
                                                    (CatapultaDoCerrado, {ReguaDeUmMetro, PequiExplosivo})])
def test_colab_nova_aparece_com_os_dois_no_maximo_e_libera_vaga(jogo_limpo, receita, ingredientes):
    assert receita in Colab.RECEITAS and set(receita.INGREDIENTES) == ingredientes
    jogo = jogo_limpo()
    heroi = jogo.jogador
    armas = [no_maximo(c()) for c in receita.INGREDIENTES]
    assert receita not in Colab.colabs_disponiveis(armas[:1] + [type(armas[1])()])
    for arma in armas:
        heroi.adicionar_arma(arma)
    assert receita in Colab.colabs_disponiveis(heroi.armas)
    antes = len(heroi.armas)
    heroi.aplicar_colab(receita, jogo)
    assert len(heroi.armas) == antes - 1 and any(type(a) is receita for a in heroi.armas)


def test_aula_expositiva_gira_o_quadro_fere_e_solta_folhas_que_atrasam(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (150, 0))
    aula = AulaExpositiva()
    aula.atualizar(1 / 30, jogo, jogo.jogador)
    [quadro] = novas(jogo, QuadroGigante)
    rodar(jogo, [quadro], 3.0)
    assert bug.vida < 10_000
    folhas = novas(jogo, FolhaEmEspiral)
    assert folhas
    folhas[0].ao_acertar(bug, jogo)
    assert bug.lento > 0


def test_caramelo_5g_deixa_rastro_e_late_quando_o_sinal_cai(jogo_limpo):
    jogo, (bug,) = jogo_com_bugs(jogo_limpo, (130, 0))
    colab = Caramelo5G()
    for _ in range(round(30 * (colab.valor("queda") + 0.2))):
        colab.atualizar(1 / 30, jogo, jogo.jogador)
        jogo._incorporar_novas()
    assert novas(jogo, RastroDeSinal)
    [latido] = novas(jogo, Latido)
    latido.posicao = pygame.Vector2(bug.posicao)
    latido.atualizar(1 / 30, jogo)
    assert bug.vida < 10_000 and bug.travado > 0


def test_catapulta_lanca_pequis_por_cima_e_estouram_no_bolo(jogo_limpo):
    jogo, (perto, *bolo) = jogo_com_bugs(jogo_limpo, (60, 0), (400, 0), (410, 20), (420, -20))
    colab = CatapultaDoCerrado()
    colab.atualizar(1 / 30, jogo, jogo.jogador)
    pequis = novas(jogo, PequiEmArco)
    assert len(pequis) == colab.valor("quantidade")
    assert all(p.destino.distance_to(bolo[0].posicao) < 120 for p in pequis)
    from jogo.efeitos import EstouroDePequi
    rodar(jogo, pequis, PequiEmArco.VOO + 0.1)
    estouros = novas(jogo, EstouroDePequi)
    rodar(jogo, estouros, 0.1)
    assert perto.vida == 10_000                          # passou por cima de quem estava no caminho
    assert any(b.vida < 10_000 for b in bolo)


# ------------------------------------------------------------------ desenho

def test_armas_exclusivas_e_colabs_novas_desenham_sem_erro(jogo_limpo):
    jogo, _ = jogo_com_bugs(jogo_limpo, (80, 0), (200, 60), (400, 0), (410, 30))
    jogo.jogador.direcao_mira = pygame.Vector2(1, 0)
    for suprema in (False, True):
        for classe in NOVAS:
            arma = classe()
            if suprema:
                no_maximo(arma)
            arma.disparar(jogo, jogo.jogador)
    for receita in COLABS_NOVAS:
        receita().atualizar(1 / 30, jogo, jogo.jogador)
    tela = pygame.Surface((1280, 720))
    for _ in range(8):
        jogo._incorporar_novas()
        for entidade in list(jogo.entidades):
            if entidade.grupo in ("ajudante", "projetil", "efeito") and entidade.ativo:
                entidade.atualizar(1 / 30, jogo)
        jogo._incorporar_novas()
        jogo.desenhar(tela)


@pytest.mark.parametrize("classe", CLASSES)
def test_veterano_camarada_usa_a_arma_exclusiva_da_classe(jogo_limpo, classe):
    from jogo.ajudantes.ajudantes import Veterano
    from jogo.jogador.habilidades import VeteranoCamarada
    jogo, _ = jogo_com_bugs(jogo_limpo, (120, 0), (200, 40), classe=classe)
    heroi = jogo.jogador
    heroi.armas = [heroi.arma_inicial]
    habilidade = VeteranoCamarada()
    for _ in range(90):
        habilidade.atualizar(1 / 30, heroi, jogo)
        jogo._incorporar_novas()
        for entidade in [e for e in jogo.entidades if e.grupo in ("ajudante", "projetil", "efeito") and e.ativo]:
            entidade.atualizar(1 / 30, jogo)
    [veterano] = novas(jogo, Veterano)
    copia = veterano.armas[0]
    assert type(copia) is type(heroi.arma_inicial) and copia is not heroi.arma_inicial
