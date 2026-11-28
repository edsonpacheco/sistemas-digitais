"""sd.universais: circuitos só com NAND ou só com NOR, passo a passo (conferidos por tabela-verdade).

Funções públicas:
    nand_nand(expressao) -> Conversao   soma de produtos -> dois níveis NAND-NAND (T5 + T12)
    nor_nor(expressao) -> Conversao     produto de somas -> dois níveis NOR-NOR (T5 + T12)
    so_nand(expressao) -> Conversao     qualquer circuito: cada porta trocada pela equivalente em NAND,
                                        depois os pares de inversores (NAND com entradas ligadas) cancelados (T5)
    so_nor(expressao) -> Conversao      o mesmo com NOR
    universal(porta, tipo="NAND") -> Conversao   NOT, AND ou OR feitos só com NAND (ou NOR)
    estimar_cis(contagem) -> {"total", "descricao", "por_ci"}   CIs da série 74 para a contagem de expr.portas()
    conferir_so_nand(resposta, gabarito, tipo="NAND", mostrar=True) -> Conferencia
        a mesma função? e só há portas NAND (ou NOR)? NAND(A, B) escreve-se (AB)'; inversor, (AA)' ou A'.
Conversao: .original .resultado (Expr com nós Nand/Nor) .passos .portas_antes .portas_depois
           .mostrar(ia=None, desenhar=True)
Convenção do desenho: NAND (ou NOR) com as entradas ligadas juntas é um inversor.
"""
from __future__ import annotations

import html as _html

from .expr import Var, Const, Not, And, Or, Xor, Nand, Nor, como_expr, formatar, portas, eh_sop, eh_pos, eh_literal
from .tabela import equivalentes

__all__ = ["nand_nand", "nor_nor", "so_nand", "so_nor", "universal", "Conversao", "estimar_cis",
           "conferir_so_nand", "CIS_74"]


def _desc_portas(d):
    partes = [f"{v} {k}" for k, v in d.items() if k not in ("total", "entradas")]
    return ", ".join(partes) + f" (total {d['total']} portas)"


class Conversao:
    def __init__(self, original, resultado, passos, tipo):
        self.original = original
        self.resultado = resultado
        self.passos = passos
        self.tipo = tipo
        assert equivalentes(original, resultado), "conversão errada"
        self.portas_antes = portas(original)
        self.portas_depois = portas(resultado)

    def html(self):
        lin = "".join(f"<tr><td>{k}</td><td><b>{_html.escape(p['acao'])}</b></td><td style='font-family:monospace'>"
                      f"{_html.escape(p['antes'])}</td><td style='font-family:monospace'>{_html.escape(p['depois'])}"
                      f"</td><td>{_html.escape(p['porque'])}</td></tr>" for k, p in enumerate(self.passos, 1))
        return ("<table border=1 cellpadding=4 style='border-collapse:collapse'><tr style='background:#e8eef7'>"
                "<th>passo</th><th>o que foi feito</th><th>antes</th><th>depois</th><th>por quê</th></tr>" + lin +
                "</table>"
                f"<p>Antes: {_html.escape(_desc_portas(self.portas_antes))}.<br>Depois (só {self.tipo}): "
                f"{_html.escape(_desc_portas(self.portas_depois))}.<br><span style='color:#555'>Conferido por "
                f"tabela-verdade: o circuito novo faz exatamente a mesma função.</span></p>")

    def texto(self):
        out = [f"{k}. {p['acao']}: {p['antes']} -> {p['depois']} ({p['porque']})" for k, p in enumerate(self.passos, 1)]
        out.append(f"Antes: {_desc_portas(self.portas_antes)}. Depois: {_desc_portas(self.portas_depois)}.")
        return "\n".join(out)

    def _repr_html_(self):
        return self.html()

    def mostrar(self, ia=False, desenhar=True):
        from .explica import mostrar_html, explicar
        from .desenho import circuito, exibir
        mostrar_html(self.html(), self.texto())
        if desenhar:
            mostrar_html("<b>Circuito original</b>", "Circuito original:")
            exibir(circuito(self.original))
            mostrar_html(f"<b>Circuito só com {self.tipo}</b>", f"Circuito só com {self.tipo}:")
            exibir(circuito(self.resultado))
        if ia is not False:
            explicar(f"Conversão para só {self.tipo}", self.passos, usar_ia=ia)


def _inv(x, tipo):
    """Inversor feito com NAND/NOR; se x já é um inversor desses, os dois se cancelam (T5)."""
    G = Nand if tipo == "NAND" else Nor
    if isinstance(x, G) and len(x.filhos) == 2 and x.filhos[0] == x.filhos[1]:
        return x.filhos[0], True
    return G(x, x), False


def _converter(e, tipo, passos):
    G = Nand if tipo == "NAND" else Nor
    if isinstance(e, (Var, Const)):
        return e
    if isinstance(e, Xor):
        a, b = e.filhos[0], (e.filhos[1] if len(e.filhos) == 2 else Xor(*e.filhos[1:]))
        sop = Or(And(Not(a), b), And(a, Not(b)))
        passos.append({"acao": "Escrever o OU-exclusivo com E, OU e NÃO", "antes": formatar(e), "depois": formatar(sop),
                       "porque": "definição: x ⊕ y = x'y + xy'"})
        return _converter(sop, tipo, passos)
    if isinstance(e, Not):
        x = _converter(e.x, tipo, passos)
        r, cancelou = _inv(x, tipo)
        passos.append({"acao": f"NÃO vira {tipo} com as entradas ligadas" if not cancelou else
                       "Dois inversores seguidos se cancelam (T5)",
                       "antes": formatar(e), "depois": formatar(r),
                       "porque": (f"{tipo}(x, x) = x'" if not cancelou else "(x')' = x: T5, involução")})
        return r
    xs = [_converter(f, tipo, passos) for f in e.filhos]
    mesma = (isinstance(e, And) and tipo == "NAND") or (isinstance(e, Or) and tipo == "NOR")
    if mesma:
        # AND = NOT(NAND)   |   OR = NOT(NOR)
        r, _ = _inv(G(*xs), tipo)
        regra = "xy = ((xy)')'" if tipo == "NAND" else "x + y = ((x + y)')'"
        passos.append({"acao": f"{'E' if tipo == 'NAND' else 'OU'} vira {tipo} seguida de inversor {tipo}",
                       "antes": formatar(e), "depois": formatar(r),
                       "porque": regra + ": T5, involução"})
        return r
    # OR com NAND: x + y = (x'y')' (T12)   |   AND com NOR: xy = (x' + y')'
    ent = []
    for x in xs:
        ix, cancelou = _inv(x, tipo)
        if cancelou:
            passos.append({"acao": "Dois inversores seguidos se cancelam (T5)", "antes": formatar(x),
                           "depois": formatar(ix), "porque": "(x')' = x: T5, involução"})
        ent.append(ix)
    r = G(*ent)
    passos.append({"acao": f"{'OU' if tipo == 'NAND' else 'E'} vira {tipo} com as entradas invertidas",
                   "antes": formatar(e), "depois": formatar(r),
                   "porque": ("x + y = (x'y')': De Morgan (T12a) lido ao contrário" if tipo == "NAND" else
                              "xy = (x' + y')': De Morgan (T12b) lido ao contrário")})
    return r


def so_nand(expressao):
    e = como_expr(expressao)
    passos = []
    r = _converter(e, "NAND", passos)
    return Conversao(e, r, passos, "NAND")


def so_nor(expressao):
    e = como_expr(expressao)
    passos = []
    r = _converter(e, "NOR", passos)
    return Conversao(e, r, passos, "NOR")


def nand_nand(expressao):
    """Soma de produtos -> NAND-NAND: F = ((F)')' e De Morgan na negação de dentro."""
    e = como_expr(expressao)
    if isinstance(e, Const):
        return Conversao(e, e, [{"acao": "Função constante", "antes": formatar(e), "depois": formatar(e),
                                  "porque": "a saída é um fio ligado em {} (nenhuma porta)".format(formatar(e))}], "NAND")
    if not eh_sop(e):
        raise ValueError("a estrutura NAND-NAND sai de uma SOMA DE PRODUTOS (ex.: AB + C'D). Simplifique antes.")
    termos = list(e.filhos) if isinstance(e, Or) else [e]
    vs = [formatar(t) for t in termos]
    passos = [
        {"acao": "Partir da soma de produtos", "antes": "", "depois": formatar(e),
         "porque": "dois níveis: as portas E alimentam uma porta OU"},
        {"acao": "Negar duas vezes (não muda nada)", "antes": formatar(e), "depois": f"(({formatar(e)})')'",
         "porque": "T5, involução: (x')' = x"},
        {"acao": "De Morgan na negação de dentro", "antes": f"({formatar(e)})'",
         "depois": "·".join(f"({v})'" for v in vs),
         "porque": "T12b: (x + y)' = x'y': a soma negada vira o produto dos termos negados"},
        {"acao": "Ler como portas", "antes": "",
         "depois": f"NAND( {', '.join('NAND(' + v + ')' if len(v) > 2 else v for v in vs)} )",
         "porque": "cada (produto)' é uma NAND do primeiro nível; a negação de fora do produto é a NAND de saída"},
    ]
    nivel1 = []
    for t in termos:
        if eh_literal(t):
            # termo de uma letra só: entra na NAND de saída complementado
            x = t.x if isinstance(t, Not) else Nand(t, t)
            nivel1.append(x)
            passos.append({"acao": f"Termo de uma letra só: {formatar(t)}", "antes": formatar(t),
                           "depois": formatar(x),
                           "porque": "a NAND de saída precisa de " + formatar(Not(t)) +
                                     ("; A' já invertido vira A (T5)" if isinstance(t, Not) else
                                      ": um inversor feito de NAND (entradas ligadas)")})
        else:
            # entrada complementada (A') também sai de uma NAND: inversor com as entradas ligadas
            nivel1.append(Nand(*[Nand(f.x, f.x) if isinstance(f, Not) else f for f in t.filhos]))
    r = Nand(*nivel1) if len(nivel1) > 1 else Nand(nivel1[0], nivel1[0])
    return Conversao(e, r, passos, "NAND")


def nor_nor(expressao):
    """Produto de somas -> NOR-NOR (o dual do NAND-NAND)."""
    e = como_expr(expressao)
    if isinstance(e, Const):
        return Conversao(e, e, [{"acao": "Função constante", "antes": formatar(e), "depois": formatar(e),
                                  "porque": "a saída é um fio ligado em {} (nenhuma porta)".format(formatar(e))}], "NOR")
    if not eh_pos(e):
        raise ValueError("a estrutura NOR-NOR sai de um PRODUTO DE SOMAS (ex.: (A + B)(C' + D)). Simplifique antes.")
    fatores = list(e.filhos) if isinstance(e, And) else [e]
    vs = [formatar(t) for t in fatores]
    passos = [
        {"acao": "Partir do produto de somas", "antes": "", "depois": formatar(e),
         "porque": "dois níveis: as portas OU alimentam uma porta E"},
        {"acao": "Negar duas vezes (não muda nada)", "antes": formatar(e), "depois": f"(({formatar(e)})')'",
         "porque": "T5, involução: (x')' = x"},
        {"acao": "De Morgan na negação de dentro", "antes": f"({formatar(e)})'",
         "depois": " + ".join(f"({v})'" for v in vs),
         "porque": "T12a: (xy)' = x' + y': o produto negado vira a soma das somas negadas"},
        {"acao": "Ler como portas", "antes": "", "depois": f"NOR( {', '.join('NOR(' + v + ')' for v in vs)} )",
         "porque": "cada (soma)' é uma NOR do primeiro nível; a negação de fora é a NOR de saída"},
    ]
    nivel1 = []
    for t in fatores:
        if eh_literal(t):
            x = t.x if isinstance(t, Not) else Nor(t, t)
            nivel1.append(x)
            passos.append({"acao": f"Fator de uma letra só: {formatar(t)}", "antes": formatar(t),
                           "depois": formatar(x), "porque": "a NOR de saída precisa dele invertido"})
        else:
            nivel1.append(Nor(*[Nor(f.x, f.x) if isinstance(f, Not) else f for f in t.filhos]))
    r = Nor(*nivel1) if len(nivel1) > 1 else Nor(nivel1[0], nivel1[0])
    return Conversao(e, r, passos, "NOR")


def universal(porta, tipo="NAND"):
    """NOT, AND ou OR (de duas entradas A e B) feitos só com NAND ou só com NOR."""
    porta = porta.upper()
    base = {"NOT": Not(Var("A")), "AND": And(Var("A"), Var("B")), "OR": Or(Var("A"), Var("B"))}
    if porta not in base:
        raise ValueError("escolha a porta NOT, AND ou OR")
    return so_nand(base[porta]) if tipo.upper() == "NAND" else so_nor(base[porta])


# CIs da série 74 (portas por CI)
CIS_74 = {"NAND2": ("7400", 4), "NAND3": ("7410", 3), "NAND4": ("7420", 2), "NAND8": ("7430", 1),
          "NOR2": ("7402", 4), "NOR3": ("7427", 3), "NOR4": ("7425", 2),
          "AND2": ("7408", 4), "AND3": ("7411", 3), "AND4": ("7421", 2),
          "OR2": ("7432", 4), "NOT": ("7404", 6), "XOR2": ("7486", 4)}


def _portas_txt(k, n):
    """'NAND2', 4 -> '4 portas NAND de 2 entradas'; 'NOT', 1 -> '1 inversor' (o nome que as aulas e o CIS.md usam)."""
    if k == "NOT":
        return f"{n} {'inversor' if n == 1 else 'inversores'}"
    base = "".join(ch for ch in k if ch.isalpha())
    ent = "".join(ch for ch in k if ch.isdigit()) or "2"
    return f"{n} {'porta' if n == 1 else 'portas'} {base} de {ent} entradas"


def estimar_cis(contagem):
    """Quantos CIs 74xx para as portas contadas. Porta sem CI direto: NAND de 5 a 8 entradas usa o 7430;
    E/OU/XOR de muitas entradas viram uma cascata de portas de 2 entradas (k entradas = k - 1 portas)."""
    import math
    precisa = {}
    for k, n in contagem.items():
        if k in ("total", "entradas"):
            continue
        if k in CIS_74:
            precisa[k] = precisa.get(k, 0) + n
            continue
        base = "".join(ch for ch in k if ch.isalpha())
        ent = int("".join(ch for ch in k if ch.isdigit()) or 2)
        if base == "NAND" and ent <= 8:
            precisa["NAND8"] = precisa.get("NAND8", 0) + n
        elif base == "NOR" and ent <= 4:
            precisa["NOR4"] = precisa.get("NOR4", 0) + n
        elif base in ("AND", "OR", "XOR"):
            precisa[base + "2"] = precisa.get(base + "2", 0) + n * (ent - 1)
        else:
            precisa[base + "4"] = precisa.get(base + "4", 0) + n * math.ceil(ent / 4)
    por_ci, partes, total = {}, [], 0
    for k, n in sorted(precisa.items()):
        ci, cap = CIS_74.get(k, ("?", 1))
        q = math.ceil(n / cap)
        por_ci[ci] = por_ci.get(ci, 0) + q
        total += q
        partes.append(f"{q}× {ci} ({_portas_txt(k, n)}; cabem {cap} por CI)")
    return {"total": total, "descricao": "; ".join(partes) if partes else "nenhum (só fios)", "por_ci": por_ci}


def conferir_so_nand(resposta, gabarito, tipo="NAND", mostrar=True):
    from .tabela import conferir, Conferencia
    from .cenario import caixa
    r = como_expr(resposta)
    proibidos, soltos = [], []
    certa, outra = (And, Or) if tipo.upper() == "NAND" else (Or, And)

    def rec(n, pai):
        if isinstance(n, (Xor, outra)):
            proibidos.append(formatar(n))
        if isinstance(n, certa) and not isinstance(pai, Not):
            soltos.append(formatar(n))
        for f in n.filhos:
            rec(f, n)
    rec(r, None)
    c = conferir(r, gabarito, mostrar=mostrar)
    problemas = []
    if proibidos:
        problemas.append(f"aparecem portas que não são {tipo}: {', '.join(proibidos[:3])}")
    if soltos:
        problemas.append(f"há {'produto' if tipo.upper() == 'NAND' else 'soma'} sem a barra em cima, ou seja, uma porta "
                         f"{'AND' if tipo.upper() == 'NAND' else 'OR'}: {', '.join(soltos[:3])}")
    if problemas:
        msg = "; ".join(problemas) + "."
        msg = msg[0].upper() + msg[1:]
        if mostrar:
            caixa(msg, "erro", "A expressão ainda não usa só " + tipo + ":")
        return Conferencia(False, c.mensagem + " " + msg, c.linhas_erradas)
    if mostrar and c.certo:
        caixa(f"A expressão usa só portas {tipo} (o inversor conta: é uma {tipo} com as duas entradas ligadas "
              f"juntas).", "ok", "Só " + tipo + ":")
    return c
