"""sd.painel_canonicas: o painel do nb07_canonicas (mintermos, maxtermos, SOP e POS canônicas).

    resolver_canonicas(exemplos, item, ia=True) -> ATUAL
    meu_canonicas(variaveis, funcao, irrelevantes, ia=True, exemplos=None) -> ATUAL | None
    conferir_canonicas(ATUAL, resposta)      a soma de mintermos do aluno: mesma função? está na forma canônica?
    CHAVES, SECAO_CHAVE, CAMPOS_MEU
Os termos são os da aula 09: mintermo, maxtermo, soma de produtos canônica (Σm), produto de somas canônico (ΠM),
linha da tabela, bit, letra com barra.
"""
from __future__ import annotations

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, ler_funcao, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_funcao, tabela_html, _lista, _pl)

__all__ = ["resolver_canonicas", "meu_canonicas", "conferir_canonicas", "painel_canonicas", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Formas canônicas: escrever uma função direto da tabela-verdade, com mintermos (SOP) ou maxtermos (POS)"
COTIDIANO = "a lista de presença, um interruptor que acende uma lâmpada só, a chamada da turma"
CHAVES = ["tabela", "tente", "mintermos", "sop", "pos", "simplificar"]
SECAO_CHAVE = {3: "tabela", 4: "sop", 5: "pos", 6: "simplificar", 7: "tabela", 8: "sop", 9: "pos"}
CAMPOS_MEU = [
    ("variaveis", "as letras das entradas, uma por variável, sem espaço (ex.: ABC)"),
    ("funcao", "os mintermos, as linhas em que a saída vale 1 (3, 5, 6, 7); ou uma expressão (A + B'C); ou a coluna "
               "de saída da tabela-verdade (00010111, com X nas linhas que nunca acontecem)"),
    ("irrelevantes", "as linhas que nunca acontecem (X), separadas por vírgula; vazio se não houver"),
]


def _tabela_termos(C):
    from .canonicas import mintermo, maxtermo
    from .expr import formatar
    n = len(C.variaveis)
    linhas, dest = [], {}
    for i in range(1 << n):
        bits = list(format(i, f"0{n}b"))
        if i in C.mintermos:
            v, mt, Mt = "<b style=\"color:#1e7d32\">1</b>", f"m{i} = {formatar(mintermo(i, C.variaveis))}", ""
            dest[i] = "ok"
        elif i in C.irrelevantes:
            v, mt, Mt = "<b style=\"color:#b35c00\">X</b>", "(fica de fora)", "(fica de fora)"
        else:
            v, mt, Mt = "<span style=\"color:#888\">0</span>", "", f"M{i} = {formatar(maxtermo(i, C.variaveis))}"
        linhas.append([f"<span style=\"color:#888\">{i}</span>"] + bits + [v, f"<code>{mt}</code>" if mt else "",
                                                                         f"<code>{Mt}</code>" if Mt else ""])
    return tabela_html(["linha"] + list(C.variaveis) + [C.saida, "mintermo (onde vale 1)", "maxtermo (onde vale 0)"],
                       linhas, dest, "Verde: as linhas em que a saída vale 1.")


def _leitura(i, vs, tipo):
    n = len(vs)
    b = format(i, f"0{n}b")
    if tipo == "m":
        return ", ".join(f"{v}={x} vira {v if x == '1' else v + chr(39)}" for v, x in zip(vs, b))
    return ", ".join(f"{v}={x} vira {v if x == '0' else v + chr(39)}" for v, x in zip(vs, b))


def _figura_expr(e, saida, titulo):
    """Circuito + tabela, ou só a tabela quando o circuito ficaria grande demais para a tela."""
    from .expr import literais
    from .desenho import painel_expressao, tabela_fig
    from .tabela import tabela_verdade
    if literais(e) <= 24:
        return painel_expressao(e, saida, titulo=titulo)
    return tabela_fig(tabela_verdade({saida: e}), titulo=titulo)


def painel_canonicas(C, codigo="", titulo="", origem="", contexto="", lista=False):
    from .expr import formatar, literais
    from .desenho import tabela_fig
    from .tabela import de_coluna
    from .canonicas import mintermo, maxtermo
    from .quine import minimo_sop
    f = formatar
    vs, s = C.variaveis, C.saida
    N = 1 << len(vs)
    dados = (f"entradas {', '.join(vs)}; a saída {s} vale 1 nas linhas {_lista(C.mintermos) or '(nenhuma)'}"
             + (f"; linhas que nunca acontecem (X): {_lista(C.irrelevantes)}" if C.irrelevantes else "") + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, None, tente="Este é um exercício da lista. Com os dados do enunciado, escreva no papel a soma de mintermos e o "
                      "produto de maxtermos.")
    col = [1 if i in C.mintermos else ("X" if i in C.irrelevantes else 0) for i in range(N)]
    P.passo("A tabela-verdade", tabela_fig(de_coluna(vs, col, nome=s), titulo="a tabela (1 em verde)"), chave="tabela",
            secao="3",
            feito=f"A tabela tem {N} linhas; a saída {s} vale 1 em {len(C.mintermos)} "
                  f"{_pl(len(C.mintermos), 'delas', 'delas')} e 0 em {len(C.maxtermos)}.",
            porque=f"Cada linha tem um número: as entradas lidas como número binário ({vs[0]} é o bit mais "
                   f"significativo).",
            repare=("As linhas X nunca acontecem: ficam fora das duas formas canônicas." if C.irrelevantes else
                    "O número da linha é o que aparece nas notações Σm e ΠM."),
            alt="Tabela-verdade da função")
    ex_m = C.mintermos[0] if C.mintermos else None
    ex_M = C.maxtermos[0] if C.maxtermos else None
    rep = []
    if ex_m is not None:
        rep.append(f"a linha {ex_m} dá o mintermo {f(mintermo(ex_m, vs))} ({_leitura(ex_m, vs, 'm')})")
    if ex_M is not None:
        rep.append(f"a linha {ex_M} dá o maxtermo {f(maxtermo(ex_M, vs))} ({_leitura(ex_M, vs, 'M')})")
    P.passo("Da tabela aos mintermos e maxtermos", _tabela_termos(C), chave="mintermos", secao="3",
            feito=f"Cada linha com 1 ganhou o seu **mintermo**; cada linha com 0, o seu **maxtermo**.",
            porque="Mintermo: o produto que vale 1 **só** naquela linha (bit 1 = letra sem barra, bit 0 = letra com "
                   "barra). Maxtermo: a soma que vale 0 **só** naquela linha (o contrário).",
            repare=("Exemplo: " + "; ".join(rep) + ".") if rep else "",
            alt="Tabela com o mintermo ou o maxtermo de cada linha")
    P.passo("Soma de produtos canônica (Σm)", _figura_expr(C.sop, s, f"{s} = {C.sigma}"), chave="sop", secao="4",
            resultado=f"{s} = {C.sigma} = {f(C.sop)}",
            feito=f"Somamos (OU) os {len(C.mintermos)} {_pl(len(C.mintermos), 'mintermo', 'mintermos')}.",
            porque="A saída vale 1 quando a entrada é a linha de qualquer um deles: cada mintermo \"acende\" uma linha "
                   "só.",
            repare="Cada parcela tem **todas** as letras, uma vez cada: é isso que a torna canônica.",
            alt="Circuito e tabela da soma de mintermos")
    P.passo("Produto de somas canônico (ΠM)", _figura_expr(C.pos, s, f"{s} = {C.pi}"), chave="pos", secao="5",
            resultado=f"{s} = {C.pi} = {f(C.pos)}",
            feito=f"Multiplicamos (E) os {len(C.maxtermos)} {_pl(len(C.maxtermos), 'maxtermo', 'maxtermos')}.",
            porque="A saída vale 0 quando a entrada é a linha de qualquer um deles: cada maxtermo \"apaga\" uma linha "
                   "só.",
            repare=(f"A soma de mintermos tem {len(C.mintermos)} parcelas e o produto de maxtermos tem "
                    f"{len(C.maxtermos)} fatores: escolha a forma mais curta."),
            alt="Circuito e tabela do produto de maxtermos")
    mn = minimo_sop(vs, C.mintermos, C.irrelevantes)
    P.passo("A canônica é o começo: a forma mínima", _figura_expr(mn, s, f"{s} = {f(mn)}"), chave="simplificar",
            secao="6", resultado=f"{s} = {f(mn)}",
            feito=f"A soma de mintermos tem {literais(C.sop)} letras; a soma de produtos mínima tem {literais(mn)}.",
            porque="A forma canônica sai direto da tabela, sem pensar, mas é longa. Para montar o circuito, simplifique "
                   "(teoremas, mapa de Karnaugh).",
            repare="As duas são a **mesma função**: a tabela-verdade de uma e da outra é igual linha a linha.",
            alt="Circuito e tabela da forma mínima")
    P.aposta("quantas parcelas (mintermos) a soma de produtos canônica vai ter?", ["1", "2", "3", "4", "5", "6 ou mais"],
             certo=len(C.mintermos), revela_em=P.indice("sop"))
    return P


def objetivo_padrao(C):
    return (f"escrever {C.saida} direto da tabela-verdade, como soma de mintermos (Σm) e como produto de maxtermos "
            f"(ΠM), e comparar com a forma mínima.")


def _campos(C):
    return [("variaveis", "".join(C.variaveis)), ("funcao", ", ".join(map(str, C.mintermos))),
            ("irrelevantes", ", ".join(map(str, C.irrelevantes)))]


def resolver_canonicas(exemplos, item, ia=True):
    from .cenario import validar_funcao, saida_do_exemplo
    from .canonicas import canonicas
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos))
        return {"meu_pendente": True}
    d = dict(ex["dados"], **validar_funcao(ex["dados"]))
    C = canonicas(d["variaveis"], d["mintermos"], d["irrelevantes"], saida=saida_do_exemplo(d["variaveis"], "", d, (ex.get("enunciado"), ex.get("contexto"))))
    P = painel_canonicas(C, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""),
                         lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(C)
    P.meu_campos = _campos(C)
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"C": C, "exemplo": ex, "painel": P}


def meu_canonicas(variaveis="", funcao="", irrelevantes="", ia=True, exemplos=None):
    from .canonicas import canonicas
    if not str(variaveis or "").strip() and not str(funcao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos),
                         motivo="Os campos estão vazios: preencha pelo menos variaveis e funcao.")
        return None
    d, como = ler_funcao(variaveis, funcao, irrelevantes)
    C = canonicas(d["variaveis"], d["mintermos"], d["irrelevantes"])
    P = painel_canonicas(C, "✏️", "Seu problema", "os dados que você digitou", f"Li o campo funcao como {como}.")
    P.objetivo = objetivo_padrao(C)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"C": C, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_canonicas(atual, resposta):
    from .cenario import caixa
    from .tabela import conferir
    from .expr import como_expr, variaveis, literais, Or
    if not atual or "C" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    C = atual["C"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    if not str(resposta or "").strip():
        caixa(f"Escreva no papel a soma de mintermos do item {qual}, digite no campo minha_resposta (por exemplo: "
              f"A'BC + AB'C + ABC' + ABC) e aperte ▶. O programa diz se é a mesma função e se está na forma "
              f"canônica.", "info", "Como usar:")
        return None
    r = conferir(resposta, C.mintermos, variaveis=C.variaveis, irrelevantes=C.irrelevantes)
    try:
        e = como_expr(resposta)
        termos = list(e.filhos) if isinstance(e, Or) else [e]
        falt = [str(t) for t in termos if len(variaveis(t)) < len(C.variaveis) or literais(t) != len(C.variaveis)]
        if falt:
            caixa(f"Não está na forma canônica: as parcelas {', '.join(falt)} não têm todas as letras "
                  f"({''.join(C.variaveis)}) exatamente uma vez.", "aviso")
    except Exception:
        pass
    return r
