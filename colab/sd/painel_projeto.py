"""sd.painel_projeto: o painel do nb10_projeto_comb (do enunciado ao circuito, e a escolha do recurso).

    resolver_projeto(exemplos, item, ia=True) -> ATUAL
    meu_projeto(variaveis, funcao, irrelevantes, nome_da_saida="", ia=True, exemplos=None) -> ATUAL | None
    conferir_projeto(ATUAL, resposta)
    CHAVES, SECAO_CHAVE, CAMPOS_MEU
Os termos são os da aula 13: enunciado, tabela-verdade, irrelevante (X, combinação que nunca acontece), soma de
produtos, produto de somas, circuito, porta, CI (chip) da série 74, AND-OR, NAND-NAND, NOR-NOR, recurso.
"""
from __future__ import annotations

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, ler_funcao, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_funcao, tabela_html, CORES_GRUPO, _lista, _pl)

__all__ = ["resolver_projeto", "meu_projeto", "conferir_projeto", "painel_projeto", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Projeto de circuito combinacional: do enunciado à tabela, à expressão mínima, ao circuito e à escolha dos CIs"
COTIDIANO = "a boia da caixa d'água, o alarme do carro, o portão da garagem"
CHAVES = ["tabela", "tente", "minima", "circuito", "simular", "recurso", "irrelevantes"]
SECAO_CHAVE = {3: "tabela", 4: "minima", 5: "circuito", 6: "simular", 7: "recurso", 8: "tabela", 9: "minima",
               10: "irrelevantes"}
CAMPOS_MEU = [
    ("variaveis", "as letras das entradas, sem espaço (ex.: AMBC), ou nomes separados por espaço, como na aula "
                  "(ex.: T3 T2 T1 T0)"),
    ("funcao", "os mintermos, as linhas em que a saída vale 1 (1, 3); ou uma expressão (M'C); ou a coluna de saída da "
               "tabela-verdade (0101..., com X nas linhas que nunca acontecem)"),
    ("irrelevantes", "as linhas que nunca acontecem (X), separadas por vírgula; vazio se não houver"),
    ("nome_da_saida", "o nome da saída (ex.: P); vazio = F, ou outro que não seja uma entrada"),
]


def _comparar(KS, KP):
    from .universais import nand_nand, nor_nor, estimar_cis
    from .expr import portas, formatar
    mont = {"AND-OR (soma de produtos)": KS.expressao, "OR-AND (produto de somas)": KP.expressao,
            "NAND-NAND (da soma de produtos)": nand_nand(KS.expressao).resultado,
            "NOR-NOR (do produto de somas)": nor_nor(KP.expressao).resultado}
    linhas, cand = [], []
    for nome, ex in mont.items():
        p = portas(ex)
        cis = estimar_cis(p)
        cand.append(((cis["total"], len(cis["por_ci"]), p["total"]), nome, ex))
        linhas.append([nome, f"<code>{formatar(ex)}</code>", str(p["total"]), str(cis["total"]), cis["descricao"]])
    melhor = min(cand, key=lambda c: c[0])
    i = [c[1] for c in cand].index(melhor[1])
    html = tabela_html(["montagem", "expressão", "portas", "CIs", "quais CIs"], linhas, {i: "ok"},
                       "Em verde, a montagem recomendada: menos CIs; no empate, menos tipos de CI; depois, menos portas.")
    return html, melhor


def painel_projeto(KS, KP, codigo="", titulo="", origem="", contexto="", lista=False):
    from .expr import formatar, portas, avaliar
    from .desenho import tabela_fig, circuito
    from .tabela import de_coluna, Tabela
    from .kmap import karnaugh
    from .painel_karnaugh import _mapa
    f = formatar
    vs, s = KS.variaveis, KS.saida
    N = 1 << len(vs)
    col = [1 if i in KS.mintermos else ("X" if i in KS.irrelevantes else 0) for i in range(N)]
    from .expr import nome_de
    dados = (f"entradas {', '.join(nome_de(v) for v in vs)}; a saída {s} vale 1 nas linhas {_lista(KS.mintermos) or '(nenhuma)'}"
             + (f"; linhas que nunca acontecem (X): {_lista(KS.irrelevantes)}" if KS.irrelevantes else "") + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, None, tente="Este é um exercício da lista. Com os dados do enunciado, encontre a expressão mínima e desenhe o "
                      "circuito no papel.")
    nx = len(KS.irrelevantes)
    P.passo("Do enunciado à tabela-verdade", tabela_fig(de_coluna(vs, col, nome=s), titulo=f"{s}: 1 em verde, X = "
                                                                                       "nunca acontece"),
            chave="tabela", secao="3",
            feito=f"A tabela tem {N} linhas: {s} vale 1 em {len(KS.mintermos)}, 0 em {N - len(KS.mintermos) - nx}"
                  + (f" e X em {nx} (combinações que nunca acontecem)." if nx else "."),
            porque="Todo projeto começa assim: dar nome a cada entrada (o que vale 1?) e à saída, e preencher a tabela "
                   "linha por linha, perguntando \"nesta situação, a saída liga?\".",
            repare=("As linhas X não são erro: são leituras impossíveis. Na hora de simplificar, elas podem valer 0 ou "
                    "1, o que deixar o circuito menor." if nx else
                    "Cada linha é uma situação possível das entradas; nenhuma ficou de fora."),
            alt="Tabela-verdade do projeto")
    cs = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(KS.primos)}
    cp = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(KP.primos)}
    figs = [_mapa(KS, 6, cs, "agrupando os 1"), _mapa(KP, 6, cp, "agrupando os 0")] if 2 <= len(vs) <= 5 else None
    P.passo("Da tabela à expressão mínima (SOP e POS)", figs, chave="minima", secao="4",
            feito=f"Soma de produtos: `{s} = {f(KS.expressao)}` ({KS.custo[1]} letras). Produto de somas: "
                  f"`{s} = {f(KP.expressao)}` ({KP.custo[1]} letras).",
            porque="Agrupando os 1 no mapa sai a soma de produtos; agrupando os 0, o produto de somas. Os X entram num "
                   "grupo só se o deixam maior.",
            repare="As duas são a mesma função (conferido pela tabela); a que tem menos letras costuma dar o circuito "
                   "menor.",
            alt="Os mapas da soma de produtos e do produto de somas")
    try:
        circs = [circuito(KS.expressao, saida=s), circuito(KP.expressao, saida=s)]
    except Exception:
        circs = None
    ps, pp = portas(KS.expressao), portas(KP.expressao)
    P.passo("O circuito desenhado", circs, chave="circuito", secao="5",
            feito=f"A soma de produtos vira portas E seguidas de uma OU ({ps['total']} "
                  f"{_pl(ps['total'], 'porta', 'portas')}); o produto de somas, portas OU seguidas de uma E "
                  f"({pp['total']} {_pl(pp['total'], 'porta', 'portas')}).",
            porque="Cada produto é uma porta E, cada soma uma porta OU, cada barra um inversor (NOT).",
            repare="No celular os dois circuitos ficam um embaixo do outro: o de cima é a soma de produtos.",
            alt="Circuitos da soma de produtos e do produto de somas")
    sim = [avaliar(KS.expressao, {v: (i >> (len(vs) - 1 - k)) & 1 for k, v in enumerate(vs)}) for i in range(N)]
    t = Tabela(vs, ["pedido", "circuito"], [col, sim])
    P.passo("Simular e conferir", tabela_fig(t, titulo="todas as linhas: pedido × circuito"), chave="simular",
            secao="6",
            feito=f"O programa simulou o circuito da soma de produtos nas {N} linhas e comparou com o pedido.",
            porque="Conferir antes de ir à bancada: um erro na tabela ou na expressão aparece aqui, de graça.",
            repare=("Nas linhas X o circuito dá 0 ou 1, tanto faz; em todas as outras ele faz exatamente o pedido."
                    if nx else "As duas colunas são iguais em todas as linhas: o circuito faz o pedido."),
            alt="Tabela comparando o pedido com o circuito")
    html, melhor = _comparar(KS, KP)
    try:
        fig_m = circuito(melhor[2], saida=s)
    except Exception:
        fig_m = None
    P.passo("Escolher o recurso: AND-OR, NAND-NAND ou NOR-NOR?", [html] + ([fig_m] if fig_m is not None else []),
            chave="recurso", secao="7",
            resultado=f"{melhor[1]}: {melhor[0][0]} {_pl(melhor[0][0], 'CI', 'CIs')}, {melhor[0][2]} portas",
            feito="A mesma função foi montada de quatro jeitos; a tabela conta portas e CIs (chips) da série 74 de "
                  "cada um.",
            porque="Na bancada pesa **quantos CIs** e de **quantos tipos**: um 7400 traz 4 portas NAND; uma porta "
                   "sobrando no chip não custa nada.",
            repare="Se a oficina só tiver um tipo de CI, NAND-NAND (ou NOR-NOR) resolve com um tipo só.",
            alt="Tabela comparando as montagens e o circuito recomendado")
    if KS.irrelevantes:
        K0 = karnaugh(vs, KS.mintermos, [], saida=s)
        c0 = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(K0.primos)}
        P.passo("E se os X valessem 0?", [_mapa(K0, 6, c0, "X trocados por 0"), _mapa(KS, 6, cs, "usando os X")]
                if len(vs) <= 5 else None, chave="irrelevantes", secao="10",
                feito=f"Com 0 no lugar dos X: `{s} = {f(K0.expressao)}` ({portas(K0.expressao)['total']} portas). "
                      f"Usando os X: `{s} = {f(KS.expressao)}` ({ps['total']} portas).",
                porque="Marcar 0 numa linha que nunca acontece obriga o circuito a fazer algo desnecessário.",
                repare="Esquecer os irrelevantes é o erro comum do projeto: o circuito fica maior sem motivo.",
                alt="Mapas com e sem os irrelevantes")
    P.aposta("quantas portas o circuito mínimo (soma de produtos) vai ter?", ["1", "2", "3", "4", "5", "6 ou mais"],
             certo=ps["total"], revela_em=P.indice("circuito"))
    return P


def objetivo_padrao(KS):
    return (f"sair do enunciado e chegar ao circuito mínimo de {KS.saida}, conferido por simulação, e escolher com que "
            f"portas e CIs montá-lo.")


def _resolver_dados(d, saida):
    from .kmap import karnaugh
    if not 2 <= len(d["variaveis"]) <= 5:
        from .cenario import ErroAluno
        raise ErroAluno("Aqui o projeto vai de 2 a 5 entradas (o mapa de Karnaugh cabe na tela).")
    KS = karnaugh(d["variaveis"], d["mintermos"], d["irrelevantes"], forma="SOP", saida=saida)
    KP = karnaugh(d["variaveis"], d["mintermos"], d["irrelevantes"], forma="POS", saida=saida)
    return KS, KP


def _variaveis_campo(vs, nomes):
    return " ".join(nomes.get(v, v) for v in vs) if nomes else "".join(vs)


def resolver_projeto(exemplos, item, ia=True):
    from .cenario import validar_funcao, saida_do_exemplo
    from .expr import nomes_de_exibicao
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos, nome_da_saida=""))
        return {"meu_pendente": True}
    d = dict(ex["dados"], **validar_funcao(ex["dados"]))
    nomes = dict(ex["dados"].get("nomes") or {})        # ex.: {"A": "T3", ...}: a tela usa os nomes da aula
    with nomes_de_exibicao(nomes):
        KS, KP = _resolver_dados(d, saida_do_exemplo(list(d["variaveis"]) + list(nomes.values()), "", d,
                                                     (ex.get("enunciado"), ex.get("contexto"))))
        P = painel_projeto(KS, KP, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                           ex.get("contexto", ""), lista=eh_lista(ex))
        P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(KS)
        P.meu_campos = [("variaveis", _variaveis_campo(KS.variaveis, nomes)),
                        ("funcao", ", ".join(map(str, KS.mintermos))),
                        ("irrelevantes", ", ".join(map(str, KS.irrelevantes))), ("nome_da_saida", KS.saida)]
        abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"KS": KS, "KP": KP, "nomes": nomes, "exemplo": ex, "painel": P}


def meu_projeto(variaveis="", funcao="", irrelevantes="", nome_da_saida="", ia=True, exemplos=None):
    """variaveis aceita letras (ABCD) ou nomes separados por espaço ou vírgula (T3 T2 T1 T0): o motor usa letras
    por dentro e a tela mostra os nomes digitados."""
    from .cenario import saida_do_exemplo, ErroAluno
    from .expr import traduzir_nomes, traduzir_texto, nomes_de_exibicao
    if not str(variaveis or "").strip() and not str(funcao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos, nome_da_saida=""),
                         motivo="Os campos estão vazios: preencha pelo menos variaveis e funcao.")
        return None
    try:
        letras, nomes = traduzir_nomes(variaveis)
    except ValueError as e:
        raise ErroAluno(f"No campo variaveis, {e}.") from None
    if nomes:   # nome que não está em variaveis (ex.: T9): avisar com o nome que o aluno digitou, não com a letra interna
        import re as _re
        soltos = [x for x in _re.findall(r"[A-Za-z]+\d+", str(funcao)) if x not in nomes.values()]
        if soltos:
            raise ErroAluno(f"No campo funcao, {soltos[0]} não está no campo variaveis "
                            f"({' '.join(nomes.values())}).")
    funcao_l = traduzir_texto(funcao, nomes)
    with nomes_de_exibicao(nomes):
        d, como = ler_funcao("".join(letras), funcao_l, irrelevantes)
        KS, KP = _resolver_dados(d, saida_do_exemplo(list(letras) + list(nomes.values()), str(nome_da_saida or "")[:3]))
        P = painel_projeto(KS, KP, "✏️", "Seu problema", "os dados que você digitou",
                           f"Li o campo funcao como {como}." + (f" Variáveis: {', '.join(nomes.values())}."
                                                                 if nomes else ""))
        P.objetivo = objetivo_padrao(KS)
        apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"KS": KS, "KP": KP, "nomes": nomes, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"},
            "painel": P}


def conferir_projeto(atual, resposta):
    from .cenario import caixa
    from .tabela import conferir
    if not atual or "KS" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    KS = atual["KS"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    if not str(resposta or "").strip():
        caixa(f"Projete o {qual} no papel, digite a sua expressão no campo minha_resposta (por exemplo: M'C) e "
              f"aperte ▶. Os X podem valer qualquer coisa; o programa diz se está certa e se é mínima.",
              "info", "Como usar:")
        return None
    from .expr import traduzir_texto, nomes_de_exibicao
    nomes = atual.get("nomes") or {}
    with nomes_de_exibicao(nomes):
        return conferir(traduzir_texto(resposta, nomes), KS.mintermos, variaveis=KS.variaveis,
                        irrelevantes=KS.irrelevantes, minimo=True)
