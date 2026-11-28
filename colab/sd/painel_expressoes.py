"""sd.painel_expressoes: o painel do nb04_expressoes (e do nb00_comece_aqui): expressão, tabela-verdade, circuito e
diagrama de tempo.

    resolver_expressoes(exemplos, item, ia=True) -> ATUAL
    meu_expressoes(expressao, nome_da_saida="", ia=True, exemplos=None) -> ATUAL | None
    conferir_expressoes(ATUAL, coluna)       a coluna de saída que o aluno escreveu ("01110111")
    circuito_para_expressao(ligacoes, saida="Y")   "S1 = AND(A, B); Y = OR(S1, C)" -> passos + figura
    CHAVES, SECAO_CHAVE, CAMPOS_MEU
Os termos são os das aulas 05 e 06: variável, nível 0 e 1, porta E (AND), OU (OR), NÃO (NOT, inversor), barra,
tabela-verdade, linha, circuito, diagrama de tempo.
"""
from __future__ import annotations

import html as _h

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_expressao, tabela_html, _pl, pede_a_expressao)

from .cenario import nome_em_prosa as _np

__all__ = ["resolver_expressoes", "meu_expressoes", "conferir_expressoes", "painel_expressoes", "ler_ondas",
           "circuito_para_expressao", "CHAVES", "SECAO_CHAVE", "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Expressões lógicas: a mesma função escrita como expressão, tabela-verdade, circuito e diagrama de tempo"
COTIDIANO = "interruptor, lâmpada, campainha, alarme do carro"
CHAVES = ["notacao", "tabela", "tente", "circuito", "tempo", "comparar"]
SECAO_CHAVE = {2: "tabela", 3: "notacao", 4: "tabela", 5: "circuito", 6: "circuito", 7: "tempo", 8: "tabela",
               9: "tabela", 10: "comparar"}
CAMPOS_MEU = [
    ("expressao", "uma letra por variável: A' (A barra, o contrário de A), AB ou A·B (E), A+B (OU), A^B "
                  "(OU-exclusivo) e parênteses; ex.: AP + V"),
    ("nome_da_saida", "o nome da saída (vazio = F; nunca o nome de uma entrada)"),
    ("formas_de_onda", "opcional: as ondas das entradas, um 0 ou 1 por intervalo (ex.: A = 00110110; B = 01011100); "
                       "vazio = o diagrama passa por todas as combinações"),
]


def _contas(E, T):
    from .tabela import substituir
    vs = T.variaveis
    linhas, dest = [], {}
    for i, ent, sai in T.linhas:
        vals = dict(zip(vs, ent))
        cor = "#1e7d32" if sai[0] else "#888"
        linhas.append([f"<span style=\"color:#888\">{i}</span>", ", ".join(f"{v}={b}" for v, b in vals.items()),
                       f"<code>{_h.escape(substituir(E, vals))}</code>", f"<b style=\"color:{cor}\">{sai[0]}</b>"])
        if sai[0]:
            dest[i] = "ok"
    return tabela_html(["linha", "entradas", "a conta", T.nomes[0]], linhas, dest,
                       "Verde: as linhas em que a saída vale 1.")


def _barra_repartida(E, O):
    """Uma das expressões é uma barra longa sobre um produto ou uma soma (o erro comum das aulas 05 e 06: repartir
    a barra longa)?"""
    from .expr import Not, And, Or
    return any(isinstance(x, Not) and isinstance(x.x, (And, Or)) for x in (E, O))


def painel_expressoes(E, texto, saida="F", codigo="", titulo="", origem="", contexto="", lista=False,
                      comparar_com=None, passos=("notacao", "tabela", "circuito", "tempo"), entradas=None,
                      enunciado=""):
    from .expr import formatar, variaveis, portas, avaliar, como_expr, Var, Not, And, Or, Xor
    from .desenho import painel_expressao, circuito, diagrama_tempo, tabela_fig
    from .tabela import tabela_verdade, substituir
    f = formatar
    vs = variaveis(E)
    T = tabela_verdade({saida: E}, vs)
    N, k1 = len(T.linhas), len(T.mintermos())
    dados = f"{saida} = {f(E)}; entradas {', '.join(vs)}."
    P = Painel(codigo, titulo, origem, contexto, dados)
    entradas = {k: [int(b) for b in str(v) if b in "01"] for k, v in (entradas or {}).items()}
    if lista:   # passo 1 = só o que o exercício dá: o circuito (se ele pede a expressão), as ondas de entrada, ou nada
        do_circuito = "circuito à expressão" in f"{contexto} {enunciado}".lower()
        if do_circuito:
            fig = None
            try:
                fig = circuito(E, saida=saida)
            except Exception:
                fig = None
        elif entradas:
            fig = diagrama_tempo({k: entradas[k] for k in vs if k in entradas}, titulo="as entradas")
        else:
            fig = None
        passo_enunciado(P, fig, tente="Este é um exercício da lista. Resolva no papel: monte a tabela-verdade, "
                                      "desenhe o circuito ou a saída, como o exercício pede.")
    if "notacao" in passos:
        notas = [["`A'` ou `~A` ou `!A`", "A barra: o contrário de A (NÃO)"],
                 ["`AB` ou `A·B` ou `A*B`", "A **e** B: 1 só se as duas forem 1"],
                 ["`A+B`", "A **ou** B: 1 se pelo menos uma for 1"],
                 ["`A^B`", "A ou B, mas não as duas (OU-exclusivo)"]]
        from .painel import _fmt
        P.passo("Como o programa leu a expressão", tabela_html(["digitado", "quer dizer"],
                                                               [[_fmt(a), _fmt(b)] for a, b in notas]),
                chave="notacao", secao="3",
                feito=f"O programa leu `{texto}` como **{f(E)}**, com {len(vs)} "
                      f"{_pl(len(vs), 'variável', 'variáveis')}: {', '.join(vs)}.",
                porque="Cada variável é **uma letra**: `AB` quer dizer A·B, e não uma variável chamada AB.",
                repare="A barra vale para a letra (ou o parêntese) logo antes dela: `(AB)'` é diferente de `A'B'`.",
                alt="Tabela com a notação das operações")
    if "tabela" in passos:
        ex_l = T.mintermos()[0] if k1 else 0
        vals = {v: (ex_l >> (len(vs) - 1 - j)) & 1 for j, v in enumerate(vs)}
        P.passo("Da expressão à tabela-verdade", [painel_expressao(E, saida), _contas(E, T)], chave="tabela", secao="4",
                feito=f"A tabela tem {N} linhas, uma para cada combinação das entradas; {_np(saida)} vale 1 em {k1} "
                      f"{_pl(k1, 'delas', 'delas')}.",
                porque="Em cada linha, troque cada letra pelo seu valor e faça a conta: E dá 1 só se tudo for 1; OU dá "
                       "1 se algum for 1; a barra troca 0 por 1.",
                repare=f"Exemplo, a linha {ex_l}: {f(E)} = {substituir(E, vals)} = {avaliar(E, vals)}. Cada variável "
                       f"a mais **dobra** o número de linhas.",
                alt=f"Circuito e tabela-verdade de {f(E)}")
    if "circuito" in passos:
        p = portas(E)
        lista_p = ", ".join(f"{v} {k}" for k, v in p.items() if k not in ("total", "entradas"))
        P.passo("Da expressão ao circuito", circuito(E, saida=saida), chave="circuito", secao="5",
                feito=f"Cada operação virou uma porta: {lista_p or 'nenhuma porta (só um fio)'}. Total: {p['total']} "
                      f"{_pl(p['total'], 'porta', 'portas')}.",
                porque="A barra vira um inversor (NOT), cada produto uma porta E (AND), cada soma uma porta OU (OR). A "
                       "operação feita por último é a porta que dá a saída.",
                repare="Uma letra que aparece duas vezes na expressão aparece duas vezes na entrada do desenho: é o "
                       "mesmo fio.",
                alt=f"Circuito de {f(E)}")
    usa_entradas = bool(entradas) and all(v in entradas for v in vs)
    if "tempo" in passos and (len(vs) <= 4 or usa_entradas):
        if usa_entradas:   # as ondas que o item dá (dados["entradas"]: {"A": "00110110", ...})
            n = min(len(entradas[v]) for v in vs)
            sinais = {v: entradas[v][:n] for v in vs}
        else:
            n = 2 ** len(vs)
            sinais = {v: [(i >> (len(vs) - 1 - j)) & 1 for i in range(n)] for j, v in enumerate(vs)}
        sinais[saida] = [avaliar(E, {v: sinais[v][t] for v in vs}) for t in range(n)]
        P.passo("Diagrama de tempo", diagrama_tempo(sinais, titulo=f"{saida} = {f(E)}"), chave="tempo", secao="7",
                feito=(f"As entradas seguiram as ondas dadas, {n} intervalos de tempo, e a saída foi calculada em cada "
                       f"intervalo." if usa_entradas else
                       f"As entradas passaram por todas as {n} combinações, uma por intervalo de tempo, e a saída foi "
                       f"calculada em cada intervalo."),
                porque="No laboratório as entradas mudam com o tempo: o diagrama de tempo desenha cada sinal como uma "
                       "linha que sobe (1) e desce (0).",
                repare=f"Em cada intervalo, {_np(saida)} é a linha correspondente da tabela-verdade, deitada.",
                alt="Diagrama de tempo das entradas e da saída")
    if comparar_com:
        O = como_expr(comparar_com)
        t2 = tabela_verdade({"exemplo": E, "comparado": O}, sorted(set(vs) | set(variaveis(O)),
                                                                   key=lambda v: (v.upper(), v)))
        dif = [i for i, _, s_ in t2.linhas if s_[0] != s_[1]]
        P.passo(f"Compare: {f(E)} e {f(O)}", tabela_fig(t2, destacar=dif, titulo="as duas colunas, lado a lado"),
                chave="comparar", secao="10",
                feito=f"Montamos a tabela de **{f(E)}** e de **{f(O)}**, lado a lado.",
                porque=("As duas colunas são iguais em todas as linhas: é a mesma função." if not dif else
                        f"As colunas discordam em {len(dif)} {_pl(len(dif), 'linha', 'linhas')} (marcadas com ►): "
                        f"não é a mesma função."),
                repare=("Duas expressões escritas de jeitos diferentes podem ser a mesma função: quem decide é a "
                        "tabela-verdade, linha a linha." if not dif else
                        f"Uma linha diferente já mostra que não é a mesma função. Na linha {dif[0]}, a primeira dá "
                        f"{t2.linhas[dif[0]][2][0]} e a segunda dá {t2.linhas[dif[0]][2][1]}."
                        + (" A **barra longa** cobre a operação inteira: ela não se reparte em uma barra para cada "
                           "letra." if _barra_repartida(E, O) else "")),
                alt="Tabela comparando as duas expressões")
    if "tabela" in passos:
        P.aposta("em quantas linhas da tabela a saída vale 1?", ["0", "1", "2", "3", "4", "5", "6 ou mais"], certo=k1,
                 revela_em=P.indice("tabela"))
    return P


def objetivo_padrao(E, saida):
    return (f"ver a mesma função de três jeitos: a expressão {saida} = {E}, a tabela-verdade (o que ela faz em cada "
            f"caso) e o circuito (o que se monta com portas).")


def resolver_expressoes(exemplos, item, ia=True, passos=("notacao", "tabela", "circuito", "tempo")):
    from .cenario import validar_expressao, saida_do_exemplo
    from .expr import variaveis, formatar
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, nome_da_saida=""))
        return {"meu_pendente": True}
    texto = str(ex["dados"].get("expressao"))
    E = validar_expressao(texto)
    s = saida_do_exemplo(variaveis(E), "", ex["dados"], (ex.get("enunciado"), ex.get("contexto")))
    P = painel_expressoes(E, texto, s, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                          ex.get("contexto", ""), lista=eh_lista(ex), comparar_com=ex["dados"].get("comparar_com"),
                          passos=passos, entradas=ex["dados"].get("entradas"), enunciado=ex.get("enunciado", ""))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(formatar(E), s)
    if pede_a_expressao(ex):   # o item pede a expressão: o quadro "O que vamos fazer" não a entrega
        P.dados = f"entradas {', '.join(variaveis(E))}; a saída é {s}."
    P.meu_campos = [("expressao", texto), ("nome_da_saida", s)] + (
        [("formas_de_onda", "; ".join(f"{k} = {v}" for k, v in ex["dados"]["entradas"].items()))]
        if ex["dados"].get("entradas") else [])
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"E": E, "saida": s, "exemplo": ex, "painel": P}


def ler_ondas(texto, vs):
    """"A = 00110110; B = 01011100" (ou uma por linha, ou separadas por vírgula) -> {"A": "00110110", ...}.
    Vazio -> {} (o diagrama passa por todas as combinações)."""
    import re
    from .cenario import ErroAluno
    t = str(texto or "").strip()
    if not t:
        return {}
    ondas = {}
    for nome, bits in re.findall(r"([A-Za-z]\w*)\s*[=:]\s*([01][01\s]*)", t):
        ondas[nome] = re.sub(r"\s", "", bits)
    if not ondas:
        raise ErroAluno("Não entendi as formas de onda. Escreva assim: A = 00110110; B = 01011100 (um 0 ou 1 por "
                        "intervalo de tempo).")
    falta = [v for v in vs if v not in ondas]
    if falta:
        raise ErroAluno(f"Falta a forma de onda de {', '.join(falta)}. Escreva uma para cada entrada da expressão: "
                        + "; ".join(f"{v} = 0101" for v in vs) + ".")
    return ondas


def meu_expressoes(expressao="", nome_da_saida="", ia=True, exemplos=None,
                   passos=("notacao", "tabela", "circuito", "tempo"), ondas=""):
    """A célula ✏️. ondas (opcional): as formas de onda das entradas ("A = 0011; B = 0101"); sem elas, o diagrama de
    tempo passa por todas as combinações."""
    from .cenario import validar_expressao, saida_do_exemplo
    from .expr import variaveis, formatar
    if not str(expressao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, nome_da_saida=""),
                         motivo="O campo expressao está vazio.")
        return None
    E = validar_expressao(expressao)
    s = saida_do_exemplo(variaveis(E), str(nome_da_saida or "")[:3])
    ent = ler_ondas(ondas, variaveis(E))
    P = painel_expressoes(E, expressao, s, "✏️", "Seu problema", "a expressão que você digitou", passos=passos,
                          entradas=ent)
    P.objetivo = objetivo_padrao(formatar(E), s)
    apresentar(P, P.indice("tempo") if ent else 1, ia, TEMA, COTIDIANO)
    return {"E": E, "saida": s, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_expressoes(atual, resposta):
    """Aceita a coluna de saída da tabela ("01110111") OU uma expressão ("(A+B)'C + AB'"): compara pela tabela."""
    import re
    from .cenario import caixa
    from .tabela import conferir_coluna, conferir
    if not atual or "E" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    t = str(resposta or "").strip()
    if not t:
        from .expr import variaveis
        n = 2 ** len(variaveis(atual["E"]))
        caixa(f"Digite no campo minha_resposta a coluna de saída da tabela-verdade, de cima para baixo ({n} "
              f"algarismos 0 ou 1, por exemplo 01110111), ou uma expressão (por exemplo A'B + C), e aperte ▶. O "
              f"programa compara pela tabela-verdade, marca com ► as linhas erradas e faz a conta de cada uma.",
              "info", "Como usar:")
        return None
    if re.fullmatch(r"[01\s,]+", t):
        return conferir_coluna(t, atual["E"])
    return conferir(t, atual["E"])


def circuito_para_expressao(ligacoes, saida="Y", ia=False):
    """Do circuito à expressão: "S1 = AND(A, B); S2 = NOT(C); Y = OR(S1, S2)" -> os passos e a figura."""
    from .expr import ler_ligacoes, de_circuito
    from .desenho import painel_expressao, exibir
    from .explica import explicar
    E, passos = de_circuito(ler_ligacoes(ligacoes), str(saida).strip() or "Y")
    explicar("Do circuito à expressão", passos, usar_ia=ia)
    exibir(painel_expressao(E, str(saida).strip() or "Y"))
    return E
