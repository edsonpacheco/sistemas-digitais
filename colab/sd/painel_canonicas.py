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
                     exemplo_meu_funcao, tabela_html, _lista, _pl, pede_a_expressao)

__all__ = ["resolver_canonicas", "meu_canonicas", "conferir_canonicas", "painel_canonicas", "erro_comum_canonicas", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Formas canônicas: escrever uma função direto da tabela-verdade, com mintermos (SOP) ou maxtermos (POS)"
COTIDIANO = "a lista de presença, um interruptor que acende uma lâmpada só, a chamada da turma"
from .cenario import nome_em_prosa as _np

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
    dados = (f"entradas {', '.join(vs)}; a saída {_np(s)} vale 1 nas linhas {_lista(C.mintermos) or '(nenhuma)'}"
             + (f"; linhas que nunca acontecem (X): {_lista(C.irrelevantes)}" if C.irrelevantes else "") + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, None, tente="Este é um exercício da lista. Com os dados do enunciado, escreva no papel a soma de mintermos e o "
                      "produto de maxtermos.")
    col = [1 if i in C.mintermos else ("X" if i in C.irrelevantes else 0) for i in range(N)]
    P.passo("A tabela-verdade", tabela_fig(de_coluna(vs, col, nome=s), titulo="a tabela (1 em verde)"), chave="tabela",
            secao="3",
            feito=f"A tabela tem {N} linhas; a saída {_np(s)} vale 1 em {len(C.mintermos)} "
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
    return (f"escrever {_np(C.saida)} direto da tabela-verdade, como soma de mintermos (Σm) e como produto de maxtermos "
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
    if ex["dados"].get("expressao"):   # o dado é a expressão: as linhas com 1 são a resposta, não o dado (Fable 3)
        from .expr import formatar, como_expr
        P.dados = (f"entradas {', '.join(C.variaveis)}; a saída é {C.saida}." if pede_a_expressao(ex) else
                   f"entradas {', '.join(C.variaveis)}; {C.saida} = {formatar(como_expr(ex['dados']['expressao']))}.")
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


def _indices(t):
    import re
    return sorted({int(x) for x in re.findall(r"\d+", t)})


def _forma_de(e, vs):
    """'SOP canônica', 'POS canônica', 'soma de produtos', 'produto de somas' ou 'outra'."""
    from .expr import Or, And, eh_sop, eh_pos, variaveis, literais
    n = len(vs)

    def completo(t):
        return len(variaveis(t)) == n and literais(t) == n
    if eh_sop(e):
        termos = list(e.filhos) if isinstance(e, Or) else [e]
        return "SOP canônica" if all(completo(t) for t in termos) else "soma de produtos"
    if eh_pos(e):
        fatores = list(e.filhos) if isinstance(e, And) else [e]
        return "POS canônica" if all(completo(t) for t in fatores) else "produto de somas"
    return "outra"


def conferir_canonicas(atual, resposta):
    """Aceita: a soma de mintermos ou o produto de maxtermos escritos (A'BC + ..., (A + B + C')(...)), qualquer SOP
    ou POS, ou a notação curta Σm(1, 3, 5) / ΠM(0, 2, 4) (também m(...) e M(...)). Compara pela tabela-verdade e diz em
    que forma a resposta está."""
    import re
    from .cenario import caixa
    from .tabela import conferir
    from .expr import como_expr, nomes_de_exibicao
    if not atual or "C" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    C = atual["C"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    t = str(resposta or "").strip()
    if not t:
        caixa(f"Escreva a resposta do {qual} e aperte ▶. Vale a soma de mintermos (A'BC + AB'C + ...), o "
              f"produto de maxtermos ((A + B + C)(A + B' + C)...), a notação curta Σm(3, 5, 6, 7) ou ΠM(0, 1, 2, 4) "
              f"(também m(...) e M(...)), ou qualquer soma de produtos ou produto de somas. O programa diz se é a mesma "
              f"função e em que forma ela está.", "info", "Como usar:")
        return None
    m = re.fullmatch(r"\s*(?:[Σ∑]\s*m|m)\s*\(([\d\s,;]*)\)\s*(?:\+\s*d\s*\(([\d\s,;]*)\))?\s*", t)
    M = re.fullmatch(r"\s*(?:[ΠΠ∏]\s*M|M)\s*\(([\d\s,;]*)\)\s*(?:[·*.]?\s*D\s*\(([\d\s,;]*)\))?\s*", t)
    if m or M:
        dados = _indices((m or M).group(1))
        certo = C.mintermos if m else C.maxtermos
        nome = "mintermos (Σm)" if m else "maxtermos (ΠM)"
        faltam = [i for i in certo if i not in dados]
        sobram = [i for i in dados if i not in certo]
        if not faltam and not sobram:
            caixa(f"Os {nome} conferem: {C.sigma if m else C.pi}.", "ok", "✔ Certo.")
            return True
        partes = []
        if faltam:
            partes.append(_pl(len(faltam), f"falta a linha {faltam[0]}", f"faltam as linhas {_lista(faltam)}"))
        if sobram:
            partes.append(_pl(len(sobram), f"sobra a linha {sobram[0]}", f"sobram as linhas {_lista(sobram)}")
                          + (" (as irrelevantes não entram)" if set(sobram) & set(C.irrelevantes) else ""))
        dica = ("Lembre: os mintermos são as linhas em que a saída vale 1." if m else
                "Lembre: os maxtermos são as linhas em que a saída vale 0.")
        caixa(f"Os {nome} não conferem: " + "; ".join(partes) + f". {dica}", "erro", "✘ Ainda não.")
        return False
    with nomes_de_exibicao({}):
        r = conferir(t, C.mintermos, variaveis=C.variaveis, irrelevantes=C.irrelevantes)
    try:
        forma = _forma_de(como_expr(t), C.variaveis)
    except Exception:
        return r
    if r.certo:
        msg = {"SOP canônica": "Está na forma de **soma de produtos canônica** (todas as letras em cada parcela).",
               "POS canônica": "Está na forma de **produto de somas canônico** (todas as letras em cada fator).",
               "soma de produtos": "É uma soma de produtos, mas **não canônica**: alguma parcela não tem todas as "
                                   f"letras ({''.join(C.variaveis)}).",
               "produto de somas": "É um produto de somas, mas **não canônico**: algum fator não tem todas as letras "
                                   f"({''.join(C.variaveis)}).",
               "outra": "A função está certa, mas a expressão não é soma de produtos nem produto de somas."}[forma]
        caixa(msg.replace("**", ""), "ok" if "canônic" in forma else "aviso", "Forma:")
    return r


def erro_comum_canonicas(atual=None):
    """O erro comum do maxtermo, com uma linha do item escolhido: escrever o maxtermo com a regra do mintermo."""
    from .canonicas import maxtermo
    from .expr import Var, Not, Or
    from .tabela import conferir
    from .cenario import caixa
    from .expr import formatar
    C = (atual or {}).get("C")
    vs = C.variaveis if C else list("ABC")
    n = len(vs)
    # a linha do exemplo: uma em que a saída vale 0 e os bits não são todos iguais (com 000 ou 111 o erro não ensina
    # nada); de preferência a linha 2, que é a do slide "erro comum" da aula 09 (010 na caldeira)
    cand = [i for i in (C.maxtermos if C else [2]) if 0 < i < (1 << n) - 1]
    i = 2 if 2 in cand else (cand[0] if cand else (C.maxtermos[0] if C and C.maxtermos else 2))
    bits = format(i, f"0{n}b")
    errado = Or(*[Var(v) if b == "1" else Not(Var(v)) for v, b in zip(vs, bits)])   # a regra do mintermo, trocada
    certo = maxtermo(i, vs)
    outra = (1 << n) - 1 - i
    caixa(f"Linha {i} ({bits}): o maxtermo certo é {formatar(certo)} (o bit 1 entra barrado). Com a regra do mintermo "
          f"(barrar o bit 0) sai {formatar(errado)}: essa soma vale 1 na linha {i} e só vale 0 na linha {outra} "
          f"({format(outra, f'0{n}b')}). Ela é o maxtermo de outra linha. Veja onde as duas discordam:",
          "info", "O erro, com uma linha do item escolhido:")
    return conferir(errado, certo, variaveis=vs)
