"""sd.tabela: tabela-verdade de uma ou mais saídas.

Funções públicas:
    tabela_verdade(saidas, variaveis=None) -> Tabela
        saidas: uma expressão (texto ou Expr), ou um dict {"nome": expressão}, ou uma função Python
        f(A, B, ...) que devolve 0/1 ou uma tupla de 0/1 (nesse caso passe nomes=...).
    de_funcao(variaveis, funcao, nomes=None) -> Tabela   ex.: de_funcao("ABC", lambda A,B,C: int(A+B+C >= 2))
    de_coluna(variaveis, coluna, nome=None) -> Tabela      coluna "01101001" ou lista; aceita "X"/"-" (irrelevante)
    equivalentes(e1, e2, variaveis=None) -> bool
    confere(e1, e2, variaveis=None, msg="") -> None        AssertionError se as funções diferem
    conferir(resposta, gabarito, variaveis=None, irrelevantes=(), minimo=False, mostrar=True) -> Conferencia
        "Confira a sua resposta": diz se a resposta do aluno é a mesma função do gabarito e, se não for,
        mostra a linha da tabela-verdade em que discordam, com a conta feita na expressão do aluno.
        gabarito: expressão (texto/Expr), lista de mintermos (exige variaveis) ou Tabela.
        minimo=True também exige o mesmo número de literais da soma de produtos mínima.
        Conferencia: .certo (bool; também vale bool(c)), .mensagem (texto), .linhas_erradas (lista de índices)
    conferir_coluna(coluna, gabarito, variaveis=None, mostrar=True) -> Conferencia
        o aluno escreveu a coluna de saída ("01110111"); diz quais linhas estão erradas e faz a conta de cada uma.
    plural(n, singular, plural) -> str        "1 literal", "3 literais"
Tabela: .variaveis, .nomes (saídas), .linhas (lista de (índice, entradas, saídas)), .coluna(nome),
    .mintermos(nome), .irrelevantes(nome), .maxtermos(nome), .texto(), .mostrar(destacar=...), _repr_html_.
Linhas na ordem binária: a primeira variável é o bit mais significativo.
"""
from __future__ import annotations

from .expr import Expr, como_expr, vetor, variaveis as _vars_de, _lista_vars, formatar, nome_saida, nome_de

__all__ = ["Tabela", "tabela_verdade", "de_funcao", "de_coluna", "equivalentes", "confere", "conferir",
           "Conferencia", "substituir", "conferir_coluna", "plural"]


class Tabela:
    def __init__(self, vs, nomes, colunas, exprs=None):
        self.variaveis = list(vs)
        self.nomes = list(nomes)
        self._col = {n: list(c) for n, c in zip(nomes, colunas)}  # valores 0, 1 ou "X"
        self.exprs = exprs or {}

    @property
    def n(self):
        return len(self.variaveis)

    @property
    def linhas(self):
        out = []
        for i in range(1 << self.n):
            ent = tuple((i >> (self.n - 1 - k)) & 1 for k in range(self.n))
            out.append((i, ent, tuple(self._col[nm][i] for nm in self.nomes)))
        return out

    def coluna(self, nome=None):
        return list(self._col[nome or self.nomes[0]])

    def mintermos(self, nome=None):
        return [i for i, v in enumerate(self.coluna(nome)) if v == 1]

    def maxtermos(self, nome=None):
        return [i for i, v in enumerate(self.coluna(nome)) if v == 0]

    def irrelevantes(self, nome=None):
        return [i for i, v in enumerate(self.coluna(nome)) if v not in (0, 1)]

    def texto(self, destacar=()):
        cab = " ".join(self.variaveis) + " | " + " ".join(self.nomes)
        out = ["  i | " + cab, "-" * (6 + len(cab))]
        for i, ent, sai in self.linhas:
            marca = "  <" if i in destacar else ""
            out.append(f"{i:3d} | " + " ".join(str(b) for b in ent) + " | " +
                       " ".join(str(s).rjust(len(nm)) for s, nm in zip(sai, self.nomes)) + marca)
        return "\n".join(out)

    def __str__(self):
        return self.texto()

    def html(self, destacar=(), destacar_uns=True):
        th = "".join(f"<th style='padding:2px 8px'>{v}</th>" for v in self.variaveis)
        th += "".join(f"<th style='padding:2px 8px;border-left:2px solid #888'>{nm}</th>" for nm in self.nomes)
        linhas = []
        for i, ent, sai in self.linhas:
            fundo = "background:#fff3b0;" if i in destacar else ""
            td = "".join(f"<td style='text-align:center'>{b}</td>" for b in ent)
            for k, s in enumerate(sai):
                cor = "color:#0a5;font-weight:bold;" if (destacar_uns and s == 1) else ""
                borda = "border-left:2px solid #888;" if k == 0 else ""
                td += f"<td style='text-align:center;{borda}{cor}'>{s}</td>"
            linhas.append(f"<tr style='{fundo}'><td style='color:#888;text-align:right;padding-right:6px'>{i}</td>{td}</tr>")
        leg = ""
        if self.exprs:
            leg = "<div style='font-size:0.9em;color:#555'>" + "; ".join(
                f"{nm} = {formatar(e)}" for nm, e in self.exprs.items()) + \
                ". A coluna cinza é o número da linha (o mintermo).</div>"
        return (f"<table style='border-collapse:collapse;font-family:monospace'><tr><th style='color:#888'>linha</th>{th}</tr>"
                + "".join(linhas) + "</table>" + leg)

    def _repr_html_(self):
        return self.html()

    def mostrar(self, destacar=()):
        """Mostra a tabela (HTML no notebook, texto no terminal). destacar: linhas a realçar."""
        try:
            from IPython.display import display, HTML
            from IPython import get_ipython
            if get_ipython() is not None:
                display(HTML(self.html(destacar)))
                return
        except Exception:
            pass
        print(self.texto(destacar))


def tabela_verdade(saidas, variaveis=None, nomes=None) -> Tabela:
    """Tabela-verdade. Ex.: tabela_verdade("AB + C") ou tabela_verdade({"S": "A^B", "C": "AB"})."""
    if callable(saidas) and not isinstance(saidas, (str, Expr)):
        if variaveis is None:
            raise ValueError("com uma função Python, informe variaveis=\"ABC\"")
        return de_funcao(variaveis, saidas, nomes)
    if not isinstance(saidas, dict):
        e0 = como_expr(saidas)
        saidas = {(nomes[0] if nomes else nome_saida(_vars_de(e0) if variaveis is None else _lista_vars(variaveis))): e0}
    exprs = {nm: como_expr(e) for nm, e in saidas.items()}
    if variaveis is None:
        vs = set()
        for e in exprs.values():
            vs.update(_vars_de(e))
        vs = sorted(vs, key=lambda v: (v.upper(), v))
    else:
        vs = _lista_vars(variaveis)
    colunas = []
    for e in exprs.values():
        v = vetor(e, vs)
        colunas.append([(v >> i) & 1 for i in range(1 << len(vs))])
    return Tabela(vs, list(exprs), colunas, exprs)


def de_funcao(variaveis, funcao, nomes=None) -> Tabela:
    vs = _lista_vars(variaveis)
    n = len(vs)
    linhas = []
    for i in range(1 << n):
        ent = [(i >> (n - 1 - k)) & 1 for k in range(n)]
        r = funcao(*ent)
        if not isinstance(r, (tuple, list)):
            r = (r,)
        linhas.append([("X" if x in ("X", "x", "-", None) else int(bool(x))) for x in r])
    k = len(linhas[0])
    nomes = list(nomes) if nomes else ([nome_saida(vs)] if k == 1 else [f"{nome_saida(vs)}{j}" for j in range(k)])
    colunas = [[lin[j] for lin in linhas] for j in range(k)]
    return Tabela(vs, nomes, colunas)


def de_coluna(variaveis, coluna, nome=None) -> Tabela:
    """Tabela a partir da coluna de saída, de cima para baixo: de_coluna("AB", "0110")."""
    vs = _lista_vars(variaveis)
    nome = nome_saida(vs, nome)
    if isinstance(coluna, str):
        coluna = [c for c in coluna if not c.isspace() and c != ","]
    col = []
    for c in coluna:
        if c in (1, "1", True):
            col.append(1)
        elif c in (0, "0", False):
            col.append(0)
        elif str(c).upper() in ("X", "-", "D"):
            col.append("X")
        else:
            raise ValueError(f"valor inválido na coluna: {c!r} (use 0, 1 ou X)")
    if len(col) != 1 << len(vs):
        raise ValueError(f"com {len(vs)} variáveis a coluna precisa de {1 << len(vs)} valores; vieram {len(col)}")
    return Tabela(vs, [nome], [col])


def equivalentes(e1, e2, variaveis=None) -> bool:
    e1, e2 = como_expr(e1), como_expr(e2)
    if variaveis is None:
        vs = sorted(set(_vars_de(e1)) | set(_vars_de(e2)), key=lambda v: (v.upper(), v))
    else:
        vs = _lista_vars(variaveis)
    return vetor(e1, vs) == vetor(e2, vs)


def confere(e1, e2, variaveis=None, msg=""):
    """Confere por tabela-verdade que e1 e e2 são a mesma função (AssertionError se não forem)."""
    assert equivalentes(e1, e2, variaveis), (
        f"ERRO: {formatar(como_expr(e1))} e {formatar(como_expr(e2))} NÃO são a mesma função. {msg}")


# ----------------------------------------------------------------------------------------------
# "Confira a sua resposta"
# ----------------------------------------------------------------------------------------------
def substituir(e, valores: dict) -> str:
    """Escreve a expressão com os valores no lugar das letras: AB' + C com A=1,B=0,C=0 -> 1·0' + 0."""
    from .expr import Var, Const, Not, And, Or, Xor, Nand, Nor
    e = como_expr(e)

    def rec(n, prec_pai=0):
        if isinstance(n, Var):
            return str(valores[n.nome])   # (o valor, não o nome: igual com ou sem nomes de exibição)
        if isinstance(n, Const):
            return str(n.valor)
        if isinstance(n, Not):
            x = n.x
            s = rec(x, 9)
            return s + "'" if isinstance(x, (Var, Const, Not)) else "(" + s + ")'"
        if isinstance(n, (Nand, Nor)):
            return "(" + ("·" if isinstance(n, Nand) else " + ").join(rec(f, 4) for f in n.filhos) + ")'"
        prec = {"or": 1, "xor": 2, "and": 3}[n.op]
        sep = {"or": " + ", "xor": " ⊕ ", "and": "·"}[n.op]
        s = sep.join(rec(f, prec + (1 if n.op == "and" else 0)) for f in n.filhos)
        return "(" + s + ")" if prec < prec_pai else s
    return rec(e)


class Conferencia:
    def __init__(self, certo, mensagem, linhas_erradas=(), html=None, tabela=None):
        self.tabela = tabela
        self.certo = bool(certo)
        self.mensagem = mensagem
        self.linhas_erradas = list(linhas_erradas)
        self._html = html

    def __bool__(self):
        return self.certo

    def __repr__(self):
        return ("CERTO: " if self.certo else "AINDA NÃO: ") + self.mensagem

    def _ipython_display_(self):
        pass  # a mensagem já foi mostrada (caixa colorida); não repetir no fim da célula


def _gabarito(gabarito, vs_resp, variaveis, irrelevantes):
    """Devolve (variaveis, coluna esperada como lista 0/1/'X', descrição)."""
    if isinstance(gabarito, Tabela):
        col = gabarito.coluna()
        dc = set(irrelevantes) | set(gabarito.irrelevantes())
        return gabarito.variaveis, ["X" if i in dc else v for i, v in enumerate(col)], "a tabela dada"
    if isinstance(gabarito, (list, tuple, set, frozenset, range)) and all(isinstance(m, int) for m in gabarito):
        if variaveis is None:
            raise ValueError("com o gabarito em mintermos, informe variaveis=\"ABC\"")
        vs = _lista_vars(variaveis)
        ms = set(gabarito)
        dc = set(irrelevantes)
        col = ["X" if i in dc else (1 if i in ms else 0) for i in range(1 << len(vs))]
        return vs, col, f"Σm({', '.join(map(str, sorted(ms)))})"
    g = como_expr(gabarito)
    if variaveis is None:
        vs = sorted(set(_vars_de(g)) | set(vs_resp), key=lambda v: (v.upper(), v))
    else:
        vs = _lista_vars(variaveis)
    v = vetor(g, vs)
    dc = set(irrelevantes)
    col = ["X" if i in dc else (v >> i) & 1 for i in range(1 << len(vs))]
    return vs, col, formatar(g)


def conferir(resposta, gabarito, variaveis=None, irrelevantes=(), minimo=False, mostrar=True) -> Conferencia:
    """Confere a resposta do aluno contra o gabarito, por tabela-verdade, e explica onde difere."""
    from .expr import ErroDeSintaxe, literais as _lit
    try:
        r = como_expr(resposta)
    except ErroDeSintaxe as e:
        c = Conferencia(False, f"Não consegui ler a sua resposta. {e}")
        _mostrar_conf(c, mostrar)
        return c
    vs, col, desc = _gabarito(gabarito, _vars_de(r), variaveis, irrelevantes)
    sobra = [v for v in _vars_de(r) if v not in vs]
    if sobra:
        c = Conferencia(False, (f"A sua resposta usa a variável {sobra[0]}, que não existe" if len(sobra) == 1 else
                                f"A sua resposta usa as variáveis {', '.join(sobra)}, que não existem")
                        + f" no problema (variáveis: {', '.join(vs)}).")
        _mostrar_conf(c, mostrar)
        return c
    vr = vetor(r, vs)
    n = len(vs)
    erradas = [i for i in range(1 << n) if col[i] != "X" and ((vr >> i) & 1) != col[i]]
    if erradas:
        i = erradas[0]
        vals = {v: (i >> (n - 1 - k)) & 1 for k, v in enumerate(vs)}
        ent = ", ".join(f"{nome_de(v)}={b}" for v, b in vals.items())
        obtido = (vr >> i) & 1
        msg = (f"A sua resposta {formatar(r)} não é a mesma função que {desc}. Ela erra em {len(erradas)} de "
               f"{1 << n} linhas da tabela-verdade: {', '.join(map(str, erradas))}. "
               f"Exemplo, a linha {i} ({ent}): na sua expressão, {formatar(r)} = {substituir(r, vals)} = {obtido}, "
               f"mas o certo é {col[i]}. ")
        if obtido == 1:
            msg += "A sua expressão liga a saída numa linha em que ela deveria ficar desligada (sobrou um termo ou falta uma variável num termo)."
        else:
            msg += "A sua expressão deixa de cobrir uma linha em que a saída deveria ser 1 (falta um termo ou sobra uma variável num termo)."
        tab = Tabela(vs, ["certo", "sua"], [col, [(vr >> k) & 1 for k in range(1 << n)]])
        c = Conferencia(False, msg, erradas, tabela=tab)
        _mostrar_conf(c, mostrar)
        return c
    msg = f"A sua resposta {formatar(r)} é a mesma função que {desc}: confere nas {1 << n} linhas"
    ndc = sum(1 for x in col if x == "X")
    msg += f" (as {ndc} irrelevantes podem valer qualquer coisa)." if ndc else "."
    if minimo:
        from .quine import quine_mccluskey
        mins = [i for i in range(1 << n) if col[i] == 1]
        dcs = [i for i in range(1 << n) if col[i] == "X"]
        qm = quine_mccluskey(vs, mins, dcs)
        lr, lm = _lit(r), qm.custo[1]
        if lr > lm:
            c = Conferencia(False, msg + f" Mas ainda não é a mínima: tem {lr} literais, e a soma de produtos mínima "
                                         f"tem {plural(lm, 'literal', 'literais')}. Tente simplificar mais.")
            _mostrar_conf(c, mostrar)
            return c
        msg += f" E é mínima: {plural(lr, 'literal', 'literais')} (a soma de produtos mínima tem {lm})."
    c = Conferencia(True, msg)
    _mostrar_conf(c, mostrar)
    return c


def _mostrar_conf(c, mostrar):
    if not mostrar:
        return
    from .explica import mostrar_html
    cor = "#0a7a2f" if c.certo else "#b00020"
    titulo = "✔ Certo" if c.certo else "✘ Ainda não"
    mostrar_html(f"<div style='border-left:5px solid {cor};padding:6px 10px;background:#fafafa'>"
                 f"<b style='color:{cor}'>{titulo}.</b> {c.mensagem}</div>", f"{titulo}. {c.mensagem}")
    if c.tabela is not None and c.linhas_erradas and len(c.tabela.variaveis) <= 5:
        from .desenho import tabela_fig, exibir
        exibir(tabela_fig(c.tabela, destacar=c.linhas_erradas,
                          titulo="Marcadas com ► (fundo laranja): as linhas em que a sua resposta discorda"))


def plural(n, singular, plural_):
    return f"{n} {singular if n == 1 else plural_}"


def conferir_coluna(coluna, gabarito, variaveis=None, mostrar=True) -> Conferencia:
    """Confere a coluna de saída que o aluno preencheu (de cima para baixo) contra a expressão do gabarito."""
    g = como_expr(gabarito)
    vs = _lista_vars(variaveis) if variaveis is not None else _vars_de(g)
    N = 1 << len(vs)
    col = [c for c in str(coluna) if c in "01"]
    if len(col) != N:
        c = Conferencia(False, f"A tabela tem {N} linhas, então a sua coluna precisa de {N} valores (0 ou 1); "
                               f"vieram {len(col)}.")
        _mostrar_conf(c, mostrar)
        return c
    v = vetor(g, vs)
    erradas = [i for i in range(N) if int(col[i]) != (v >> i) & 1]
    if not erradas:
        c = Conferencia(True, f"As {N} linhas conferem com {formatar(g)}.")
    else:
        contas = []
        for i in erradas[:4]:
            vals = {x: (i >> (len(vs) - 1 - k)) & 1 for k, x in enumerate(vs)}
            contas.append(f"linha {i} (" + ", ".join(f"{nome_de(x)}={b}" for x, b in vals.items()) + f"): {formatar(g)} = "
                          f"{substituir(g, vals)} = {(v >> i) & 1}, e você escreveu {col[i]}")
        tab = Tabela(vs, ["certo", "sua"], [[(v >> i) & 1 for i in range(N)], [int(x) for x in col]])
        c = Conferencia(False, f"{plural(len(erradas), 'linha errada', 'linhas erradas')}: "
                               f"{', '.join(map(str, erradas))}. Veja a conta: " + "; ".join(contas) + ".", erradas,
                        tabela=tab)
    _mostrar_conf(c, mostrar)
    return c
