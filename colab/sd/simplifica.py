"""sd.simplifica: simplificação algébrica passo a passo, com o teorema de cada passo.

Numeração dos teoremas: a MESMA das aulas e da folha de consulta (_agent/TEOREMAS.md, aulas 07 a 12), definida
num só lugar, o dicionário TEOREMAS abaixo. Identificadores: "T1a", "T1b", ..., "T5", ..., "T13b".
O OU-exclusivo não tem número: é a definição x ⊕ y = x'y + xy' ("DEF_XOR"); idem 0' = 1 e 1' = 0 ("DEF_0_1").

Como a simplificação é decidida:
    1. Cada teorema é uma REESCRITA explícita, aplicável em qualquer parte da expressão (T1 a T13, nos dois sentidos
       úteis: T8a distribui e também "põe em evidência"; T12 empurra o complemento para dentro).
    2. Uma BUSCA melhor-primeiro (com teto de nós e de fronteira) explora as reescritas preferindo expressões com
       menos literais; expressões iguais a menos da ordem (comutativa) são visitadas uma vez só.
    3. TODO passo gerado é conferido por tabela-verdade (assert): nenhum passo errado chega a ser mostrado.
    4. No fim, compara com o mínimo exato em soma de produtos (Quine-McCluskey) e diz, com honestidade, se a via
       algébrica chegou lá; se não chegou dentro do limite de busca, mostra o mínimo.
Comutativa (T6) e associativa (T7) são usadas sem passo próprio para reordenar e tirar parênteses inúteis; quando
mudam a expressão digitada, aparece um passo T7 no começo.

Funções públicas:
    TEOREMAS: dict id -> {"num", "nome", "forma"}      tabela_de_teoremas() mostra a tabela
    teorema(tid) -> str                                 "T10a · absorção do complemento: x + x'y = x + y"
    simplificar(expressao, forma="sop", max_expansoes=1500, usar_xor=None) -> Simplificacao
        forma="sop": o alvo é uma soma de produtos; forma="livre": a forma com menos literais (pode ser fatorada).
    Simplificacao: .entrada .final .passos (lista de Passo) .minimo (Expr do Quine-McCluskey) .chegou_ao_minimo
                   .melhor_fatorada .mostrar(ia=None) .passos_dict() .explicar()
    Passo: .tid .nome .antes .depois .marcas_antes .marcas_depois .nota  (marcas = caminhos da parte afetada)
    Sessao(expressao): o aluno escolhe o próximo teorema. .opcoes() lista numerada; .aplicar(k ou "T9a");
                       .desfazer(); .mostrar(); .atual
    vizinhos(expr, expandir=False) -> list[Movimento]   todas as reescritas aplicáveis (cada uma já conferida);
        expandir=True inclui também T8b (x + yz = (x + y)(x + z)), que aumenta a expressão (modo do aluno)
"""
from __future__ import annotations

import heapq
import html as _html

from .expr import (Expr, Var, Const, Not, And, Or, Xor, Nand, Nor, como_expr, formatar, literais, achatar, copia,
                   no_em, caminhos, vetor, variaveis as _vars_de, eh_sop, eh_literal, _refazer)
from .tabela import equivalentes

__all__ = ["TEOREMAS", "teorema", "tabela_de_teoremas", "simplificar", "Simplificacao", "Passo", "Sessao",
           "vizinhos", "Movimento"]

# ----------------------------------------------------------------------------------------------
# A numeração (fonte única no código; igual a _agent/TEOREMAS.md)
# ----------------------------------------------------------------------------------------------
TEOREMAS = {
    "T1a": {"num": "T1a", "nome": "elemento neutro", "forma": "x·1 = x"},
    "T1b": {"num": "T1b", "nome": "elemento neutro", "forma": "x + 0 = x"},
    "T2a": {"num": "T2a", "nome": "elemento nulo (anulação)", "forma": "x·0 = 0"},
    "T2b": {"num": "T2b", "nome": "elemento nulo (anulação)", "forma": "x + 1 = 1"},
    "T3a": {"num": "T3a", "nome": "idempotência", "forma": "x·x = x"},
    "T3b": {"num": "T3b", "nome": "idempotência", "forma": "x + x = x"},
    "T4a": {"num": "T4a", "nome": "complemento", "forma": "x·x' = 0"},
    "T4b": {"num": "T4b", "nome": "complemento", "forma": "x + x' = 1"},
    "T5": {"num": "T5", "nome": "involução (dupla negação)", "forma": "(x')' = x"},
    "T6a": {"num": "T6a", "nome": "comutativa", "forma": "x·y = y·x"},
    "T6b": {"num": "T6b", "nome": "comutativa", "forma": "x + y = y + x"},
    "T7a": {"num": "T7a", "nome": "associativa", "forma": "(x·y)·z = x·(y·z)"},
    "T7b": {"num": "T7b", "nome": "associativa", "forma": "(x + y) + z = x + (y + z)"},
    "T8a": {"num": "T8a", "nome": "distributiva", "forma": "x(y + z) = xy + xz"},
    "T8a_ev": {"num": "T8a", "nome": "distributiva: pôr em evidência", "forma": "xy + xz = x(y + z)"},
    "T8b": {"num": "T8b", "nome": "distributiva", "forma": "x + yz = (x + y)(x + z)"},
    "T8b_ev": {"num": "T8b", "nome": "distributiva (ao contrário)", "forma": "(x + y)(x + z) = x + yz"},
    "T9a": {"num": "T9a", "nome": "absorção", "forma": "x + xy = x"},
    "T9b": {"num": "T9b", "nome": "absorção", "forma": "x(x + y) = x"},
    "T10a": {"num": "T10a", "nome": "absorção do complemento", "forma": "x + x'y = x + y"},
    "T10b": {"num": "T10b", "nome": "absorção do complemento", "forma": "x(x' + y) = xy"},
    "T11a": {"num": "T11a", "nome": "adjacência (combinação)", "forma": "xy + xy' = x"},
    "T11b": {"num": "T11b", "nome": "adjacência (combinação)", "forma": "(x + y)(x + y') = x"},
    "T12a": {"num": "T12a", "nome": "De Morgan", "forma": "(xy)' = x' + y'"},
    "T12b": {"num": "T12b", "nome": "De Morgan", "forma": "(x + y)' = x'y'"},
    "T13a": {"num": "T13a", "nome": "consenso", "forma": "xy + x'z + yz = xy + x'z"},
    "T13b": {"num": "T13b", "nome": "consenso", "forma": "(x + y)(x' + z)(y + z) = (x + y)(x' + z)"},
    "DEF_XOR": {"num": "Def.", "nome": "definição do OU-exclusivo", "forma": "x ⊕ y = x'y + xy'"},
    "DEF_XNOR": {"num": "Def.", "nome": "definição do OU-exclusivo negado", "forma": "(x ⊕ y)' = xy + x'y'"},
    "DEF_NAND": {"num": "Def.", "nome": "definição de NAND e NOR", "forma": "NAND = (xy)', NOR = (x + y)'"},
    "DEF_0_1": {"num": "Def.", "nome": "complemento das constantes", "forma": "0' = 1 e 1' = 0"},
}


def teorema(tid) -> str:
    t = TEOREMAS[tid]
    return f"{t['num']} · {t['nome']}: {t['forma']}"


def tabela_de_teoremas():
    """Mostra a tabela numerada (a mesma da folha de consulta)."""
    from .explica import mostrar_html
    vistos = []
    for tid, t in TEOREMAS.items():
        if tid.endswith("_ev") or tid.startswith("DEF_NAND"):
            continue
        vistos.append((t["num"], t["nome"], t["forma"]))
    linhas = "".join(f"<tr><td><b>{n}</b></td><td>{_html.escape(no)}</td><td style='font-family:monospace'>"
                     f"{_html.escape(f)}</td></tr>" for n, no, f in vistos)
    mostrar_html("<table><tr><th>nº</th><th>nome</th><th>forma</th></tr>" + linhas + "</table>"
                 "<div style='font-size:0.9em;color:#555'>Forma b = dual da forma a (troque · por +, 0 por 1). "
                 "T8a usado ao contrário (xy + xz = x(y + z)) é \"pôr em evidência\".</div>",
                 "\n".join(f"{n:5s} {no}: {f}" for n, no, f in vistos))


# ----------------------------------------------------------------------------------------------
# Auxiliares
# ----------------------------------------------------------------------------------------------
def _canon(e) -> str:
    """Chave que ignora a ordem (comutativa)."""
    if isinstance(e, Var):
        return e.nome
    if isinstance(e, Const):
        return str(e.valor)
    if isinstance(e, Not):
        return "~" + _canon(e.x)
    sep = {"and": "&", "or": "|", "xor": "^", "nand": "!&", "nor": "!|"}[e.op]
    return sep + "(" + ",".join(sorted(_canon(f) for f in e.filhos)) + ")"


def _fatores(t):
    return list(t.filhos) if isinstance(t, And) else [t]


def _parcelas(s):
    return list(s.filhos) if isinstance(s, Or) else [s]


def _complementares(a, b) -> bool:
    return (isinstance(a, Not) and _canon(a.x) == _canon(b)) or (isinstance(b, Not) and _canon(b.x) == _canon(a))


def _prod(xs):
    xs = list(xs)
    if not xs:
        return Const(1)
    return xs[0] if len(xs) == 1 else And(*xs)


def _soma(xs):
    xs = list(xs)
    if not xs:
        return Const(0)
    return xs[0] if len(xs) == 1 else Or(*xs)


def _nos(e) -> int:
    return 1 + sum(_nos(f) for f in e.filhos)


def _f(e):
    return formatar(e)


# ----------------------------------------------------------------------------------------------
# As reescritas (cada uma: tid, índices afetados ou None = nó inteiro, nó novo, nota)
# ----------------------------------------------------------------------------------------------
def _regras(no, usar_xor=False, expandir=False):
    out = []
    if isinstance(no, Not):
        x = no.x
        if isinstance(x, Not):
            out.append(("T5", None, x.x, f"x = {_f(x.x)}"))
        elif isinstance(x, Const):
            out.append(("DEF_0_1", None, Const(1 - x.valor), ""))
        elif isinstance(x, And):
            out.append(("T12a", None, Or(*[Not(f) for f in x.filhos]),
                        "o complemento de um produto vira a soma dos complementos"))
        elif isinstance(x, Or):
            out.append(("T12b", None, And(*[Not(f) for f in x.filhos]),
                        "o complemento de uma soma vira o produto dos complementos"))
        elif isinstance(x, Xor) and len(x.filhos) >= 2:
            a = x.filhos[0]
            b = x.filhos[1] if len(x.filhos) == 2 else Xor(*x.filhos[1:])
            out.append(("DEF_XNOR", None, Or(And(a, b), And(Not(a), Not(b))), f"x = {_f(a)}, y = {_f(b)}"))
        elif isinstance(x, (Nand, Nor)):
            out.append(("DEF_NAND", None, Not(Not(And(*x.filhos) if isinstance(x, Nand) else Or(*x.filhos))), ""))
        return out
    if isinstance(no, (Nand, Nor)):
        out.append(("DEF_NAND", None, Not(And(*no.filhos) if isinstance(no, Nand) else Or(*no.filhos)), ""))
        return out
    if isinstance(no, Xor):
        a, b = no.filhos[0], no.filhos[1]
        novo = Or(And(Not(a), b), And(a, Not(b)))
        if len(no.filhos) == 2:
            out.append(("DEF_XOR", None, novo, f"x = {_f(a)}, y = {_f(b)}"))
        else:
            out.append(("DEF_XOR", [0, 1], novo, f"x = {_f(a)}, y = {_f(b)}"))
        return out
    if not isinstance(no, (And, Or)):
        return out
    cs = list(no.filhos)
    ks = [_canon(c) for c in cs]
    n = len(cs)
    E = isinstance(no, And)
    neutro, nulo = (1, 0) if E else (0, 1)
    suf = "a" if E else "b"
    dual = "b" if E else "a"
    # T2 nulo / T1 neutro
    for i, c in enumerate(cs):
        if isinstance(c, Const) and c.valor == nulo:
            out.append((f"T2{suf}", None, Const(nulo), f"x = {_f(_prod(cs[:i] + cs[i + 1:]) if E else _soma(cs[:i] + cs[i + 1:]))}"))
            return out
    for i, c in enumerate(cs):
        if isinstance(c, Const) and c.valor == neutro and n > 1:
            out.append((f"T1{suf}", [i], None, ""))
    for i in range(n):
        for j in range(i + 1, n):
            # T3 idempotência
            if ks[i] == ks[j]:
                out.append((f"T3{suf}", [i, j], cs[i], f"x = {_f(cs[i])}"))
            # T4 complemento
            elif _complementares(cs[i], cs[j]):
                x = cs[i] if not isinstance(cs[i], Not) or isinstance(cs[j], Not) and False else cs[i]
                out.append((f"T4{suf}", [i, j], Const(nulo), f"x = {_f(cs[j] if isinstance(cs[i], Not) and not isinstance(cs[j], Not) else cs[i])}"))
    grupo = _fatores if not E else _parcelas  # o que forma cada filho
    interno = And if not E else Or
    for i in range(n):
        Fi = grupo(cs[i])
        kFi = [_canon(f) for f in Fi]
        for j in range(n):
            if i == j:
                continue
            Fj = grupo(cs[j])
            kFj = [_canon(f) for f in Fj]
            # T9 absorção: x + xy = x  |  x(x + y) = x
            if isinstance(cs[j], interno) and set(kFi) < set(kFj):
                y = [f for f, k in zip(Fj, kFj) if k not in set(kFi)]
                out.append((f"T9{dual}", [i, j], cs[i],
                            f"x = {_f(cs[i])}, y = {_f(_prod(y) if not E else _soma(y))}"))
            # T10 absorção do complemento: x + x'y = x + y  |  x(x' + y) = xy
            if isinstance(cs[j], interno):
                for q, f in enumerate(Fj):
                    if _complementares(f, cs[i]):
                        resto = Fj[:q] + Fj[q + 1:]
                        y = _prod(resto) if not E else _soma(resto)
                        novo = (Or if not E else And)(cs[i], y)
                        out.append((f"T10{dual}", [i, j], novo, f"x = {_f(cs[i])}, y = {_f(y)}"))
                        break
    for i in range(n):
        for j in range(i + 1, n):
            Fi, Fj = grupo(cs[i]), grupo(cs[j])
            if len(Fi) != len(Fj) or len(Fi) < 2:
                continue
            kFi, kFj = [_canon(f) for f in Fi], [_canon(f) for f in Fj]
            si, sj = set(kFi), set(kFj)
            di = [f for f, k in zip(Fi, kFi) if k not in sj]
            dj = [f for f, k in zip(Fj, kFj) if k not in si]
            # T11 adjacência: xy + xy' = x
            if len(di) == 1 and len(dj) == 1 and _complementares(di[0], dj[0]):
                comum = [f for f, k in zip(Fi, kFi) if k in sj]
                x = _prod(comum) if not E else _soma(comum)
                y = di[0] if not isinstance(di[0], Not) else dj[0]
                out.append((f"T11{dual}", [i, j], x, f"x = {_f(x)}, y = {_f(y)}"))
    # T13 consenso
    if n >= 3:
        Fs = [grupo(c) for c in cs]
        kFs = [set(_canon(f) for f in F) for F in Fs]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                for a in Fs[i]:
                    if isinstance(a, Not):
                        continue
                    ka = _canon(a)
                    kna = "~" + ka
                    if ka in kFs[i] and kna in kFs[j]:
                        resto_i = kFs[i] - {ka}
                        resto_j = kFs[j] - {kna}
                        alvo = resto_i | resto_j
                        if not alvo or any(("~" + k) in alvo for k in alvo):
                            continue
                        for k in range(n):
                            if k in (i, j) or kFs[k] != alvo:
                                continue
                            yz = cs[k]
                            novo = (Or if not E else And)(cs[i], cs[j])
                            out.append((f"T13{dual}", [i, j, k], novo,
                                        f"x = {_f(a)}, o termo {_f(yz)} é o consenso de {_f(cs[i])} e {_f(cs[j])}"))
    if not E and expandir:
        # T8b: x + yz = (x + y)(x + z) (aumenta a expressão; só no modo em que o aluno escolhe o teorema)
        for i in range(n):
            for j in range(n):
                if i == j or not isinstance(cs[j], And):
                    continue
                novo = And(*[Or(cs[i], f) for f in cs[j].filhos])
                out.append(("T8b", sorted([i, j]), novo, f"x = {_f(cs[i])}, yz = {_f(cs[j])}"))
    if not E:
        # T8a ao contrário: pôr em evidência
        por_fator = {}
        for i, c in enumerate(cs):
            if isinstance(c, And):
                for f in c.filhos:
                    por_fator.setdefault(_canon(f), (f, []))[1].append(i)
        for kf, (f, idx) in por_fator.items():
            idx = sorted(set(idx))
            if len(idx) < 2:
                continue
            grupos = [idx]
            if len(idx) > 2:
                grupos += [[a, b] for a in idx for b in idx if a < b][:6]
            for g in grupos:
                restos = []
                for i in g:
                    fs = list(cs[i].filhos)
                    for q, h in enumerate(fs):
                        if _canon(h) == kf:
                            del fs[q]
                            break
                    restos.append(_prod(fs))
                novo = And(f, Or(*restos))
                out.append(("T8a_ev", g, novo, f"fator comum x = {_f(f)}"))
        # OU-exclusivo ao contrário: x'y + xy' = x ⊕ y (um termo com só x barrado, o outro com só y barrado)
        if usar_xor:
            def _base(l):
                return (l.x.nome, True) if isinstance(l, Not) else (l.nome, False)
            for i in range(n):
                for j in range(i + 1, n):
                    a, b = cs[i], cs[j]
                    if not (isinstance(a, And) and isinstance(b, And) and len(a.filhos) == 2 and len(b.filhos) == 2
                            and all(eh_literal(f) for f in a.filhos + b.filhos)):
                        continue
                    pa = dict(_base(f) for f in a.filhos)
                    pb = dict(_base(f) for f in b.filhos)
                    if len(pa) != 2 or set(pa) != set(pb) or sum(pa.values()) != 1:
                        continue
                    if any(pa[v] == pb[v] for v in pa):
                        continue
                    x = [v for v in pa if pa[v]][0]
                    y = [v for v in pa if not pa[v]][0]
                    out.append(("DEF_XOR", [i, j], Xor(Var(x), Var(y)), f"x = {x}, y = {y} (lido ao contrário)"))
    else:
        # T8a: distribuir um fator sobre uma soma
        for k, c in enumerate(cs):
            if not isinstance(c, Or):
                continue
            for j, x in enumerate(cs):
                if j == k:
                    continue
                novo = Or(*[And(x, y) for y in c.filhos])
                out.append(("T8a", sorted([j, k]), novo, f"x = {_f(x)}, y + z = {_f(c)}"))
        # T8b ao contrário: (x + y)(x + z) = x + yz
        for i in range(n):
            for j in range(i + 1, n):
                if not (isinstance(cs[i], Or) and isinstance(cs[j], Or)):
                    continue
                ki = [_canon(f) for f in cs[i].filhos]
                kj = [_canon(f) for f in cs[j].filhos]
                comum = [f for f, k in zip(cs[i].filhos, ki) if k in set(kj)]
                yi = [f for f, k in zip(cs[i].filhos, ki) if k not in set(kj)]
                zj = [f for f, k in zip(cs[j].filhos, kj) if k not in set(ki)]
                if comum and yi and zj:
                    novo = Or(*comum, And(_soma(yi), _soma(zj)))
                    out.append(("T8b_ev", [i, j], novo, f"x = {_f(_soma(comum))}, y = {_f(_soma(yi))}, z = {_f(_soma(zj))}"))
    return out


class Movimento:
    """Uma reescrita aplicada: teorema, onde, antes e depois (já conferida)."""
    __slots__ = ("tid", "caminho", "idxs", "antes", "depois", "marcas_antes", "marcas_depois", "nota")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    @property
    def nome(self):
        return teorema(self.tid)

    def __repr__(self):
        return f"{self.nome}:  {formatar(self.antes, self.marcas_antes)}  →  {formatar(self.depois, self.marcas_depois)}"


def _trocar(raiz, caminho, novo):
    if not caminho:
        return novo
    i = caminho[0]
    fs = list(raiz.filhos)
    fs[i] = _trocar(fs[i], caminho[1:], novo)
    return _refazer(raiz, fs)


def _chave_fator(f):
    if isinstance(f, Var):
        return (0, f.nome.upper(), f.nome, 0)
    if isinstance(f, Not) and isinstance(f.x, Var):
        return (0, f.x.nome.upper(), f.x.nome, 1)
    return (1, "", "", 0)


def _ordenar(e):
    """Dentro de cada produto, letras em ordem alfabética (comutativa, sem passo próprio): CA vira AC."""
    if isinstance(e, (Var, Const)):
        return e
    fs = [_ordenar(f) for f in e.filhos]
    if isinstance(e, And):
        fs = sorted(fs, key=_chave_fator)
    return _refazer(e, fs)


def _aplicar(raiz, caminho, idxs, novo):
    no = no_em(raiz, caminho)
    novo_c = copia(_ordenar(achatar(novo))) if novo is not None else None
    if idxs is None:
        novo_no = novo_c
        marcas_antes = {caminho}
    else:
        marcas_antes = {caminho + (i,) for i in idxs}
        resto = [f for k, f in enumerate(no.filhos) if k not in idxs]
        if novo_c is not None:
            resto.insert(min(idxs), novo_c)
        if not resto:
            novo_no = Const(1 if isinstance(no, And) else 0)
        elif len(resto) == 1:
            novo_no = resto[0]
        else:
            novo_no = _refazer(no, resto)
    nova = achatar(_trocar(raiz, caminho, novo_no))
    if novo_c is not None:
        ids = {id(novo_c)} | {id(f) for f in novo_c.filhos}
        marcas_depois = set(caminhos(nova, ids))
    else:
        marcas_depois = set()
    return nova, marcas_antes, marcas_depois


def _percorrer(e, cam=()):
    yield cam, e
    for i, f in enumerate(e.filhos):
        yield from _percorrer(f, cam + (i,))


def vizinhos(expr, usar_xor=None, vs=None, conferir=True, expandir=False):
    """Todas as reescritas aplicáveis a expr (cada uma conferida por tabela-verdade)."""
    e = como_expr(expr)
    if usar_xor is None:
        usar_xor = any(isinstance(n, Xor) for _, n in _percorrer(e))
    vs = vs or _vars_de(e)
    v0 = vetor(e, vs) if conferir else None
    out = []
    for cam, no in _percorrer(e):
        for tid, idxs, novo, nota in _regras(no, usar_xor, expandir):
            nova, ma, md = _aplicar(e, cam, idxs, novo)
            if conferir:
                assert vetor(nova, vs) == v0, f"reescrita {tid} errada: {formatar(e)} -> {formatar(nova)}"
            out.append(Movimento(tid=tid, caminho=cam, idxs=idxs, antes=e, depois=nova, marcas_antes=ma,
                                 marcas_depois=md, nota=nota))
    return out


# ----------------------------------------------------------------------------------------------
# Resultado
# ----------------------------------------------------------------------------------------------
class Passo(Movimento):
    __slots__ = ()


def _html_marcado(e, marcas, cor):
    s = formatar(e, marcas, abre="\x01", fecha="\x02")
    s = _html.escape(s)
    return s.replace("\x01", f"<span style='background:{cor};border-radius:3px;padding:0 2px'>").replace("\x02", "</span>")


def _termos(e):
    if isinstance(e, Const):
        return 0 if e.valor == 0 else 1
    return len(e.filhos) if isinstance(e, Or) else 1


class Simplificacao:
    def __init__(self, entrada, passos, final, minimo, melhor_fatorada, vs, forma, completo, expandidos):
        self.entrada = entrada
        self.passos = passos
        self.final = final
        self.minimo = minimo
        self.melhor_fatorada = melhor_fatorada
        self.variaveis = vs
        self.forma = forma
        self.busca_completa = completo
        self.expandidos = expandidos
        self.lit_min = literais(minimo)
        self.chegou_ao_minimo = (literais(final) <= self.lit_min) if forma == "livre" else \
            (literais(final) == self.lit_min and _termos(final) == _termos(minimo))

    def conclusao(self) -> str:
        lf = literais(self.final)
        if self.forma == "sop" and not eh_sop(self.final):
            msg = (f"A busca não chegou a uma soma de produtos dentro do limite. A melhor forma encontrada é "
                   f"{_f(self.final)} ({lf} literais). A soma de produtos mínima (Quine-McCluskey) é "
                   f"{_f(self.minimo)} ({self.lit_min} literais).")
        elif self.chegou_ao_minimo:
            msg = (f"Chegou ao mínimo: {_f(self.final)} tem {lf} {'literal' if lf == 1 else 'literais'}, o mesmo número da soma de produtos "
                   f"mínima encontrada pelo método exato (Quine-McCluskey): {_f(self.minimo)}.")
            if self.forma == "livre" and lf < self.lit_min:
                msg = (f"A forma {_f(self.final)} tem {lf} literais, MENOS que a soma de produtos mínima "
                       f"{_f(self.minimo)} ({self.lit_min} literais): fatorar pode economizar literais, mas o "
                       f"circuito deixa de ter só dois níveis.")
        else:
            msg = (f"A via algébrica, dentro do limite de busca, parou em {_f(self.final)} ({lf} literais), mas o "
                   f"mínimo exato (Quine-McCluskey) é {_f(self.minimo)} ({self.lit_min} literais). Nem sempre "
                   f"aplicar teoremas um a um mostra o caminho; o mapa de Karnaugh e o Quine-McCluskey garantem o "
                   f"mínimo.")
        if self.melhor_fatorada is not None and literais(self.melhor_fatorada) < lf and self.forma == "sop":
            msg += (f" Observação: a forma fatorada {_f(self.melhor_fatorada)} tem só "
                    f"{literais(self.melhor_fatorada)} literais (não é soma de produtos).")
        return msg

    def passos_dict(self):
        out = []
        for k, p in enumerate(self.passos, 1):
            out.append({"acao": f"{p.nome}", "antes": formatar(p.antes, p.marcas_antes),
                        "depois": formatar(p.depois, p.marcas_depois),
                        "porque": (p.nota + ". " if p.nota else "") +
                                  f"literais: {literais(p.antes)} → {literais(p.depois)}"})
        return out

    def texto(self):
        linhas = [f"Expressão: {_f(self.entrada)}   ({literais(self.entrada)} literais)"]
        for k, p in enumerate(self.passos, 1):
            linhas.append(f"Passo {k}. {p.nome}")
            if p.nota:
                linhas.append(f"   ({p.nota})")
            linhas.append(f"   antes:  {formatar(p.antes, p.marcas_antes)}")
            linhas.append(f"   depois: {formatar(p.depois, p.marcas_depois)}   ({literais(p.depois)} literais)")
        linhas.append(f"Resultado: {_f(self.final)}  (cada passo conferido por tabela-verdade)")
        linhas.append(self.conclusao())
        return "\n".join(linhas)

    def html(self):
        cab = ("<tr style='background:#e8eef7'><th>passo</th><th>teorema aplicado</th><th>antes (parte afetada em "
               "amarelo)</th><th>depois (resultado em verde)</th><th>literais</th></tr>")
        lin = [f"<tr><td>0</td><td>expressão digitada</td><td colspan=2 style='font-family:monospace;"
               f"font-size:1.1em'>{_html.escape(_f(self.entrada))}</td><td>{literais(self.entrada)}</td></tr>"]
        for k, p in enumerate(self.passos, 1):
            nota = f"<br><span style='color:#666;font-size:0.9em'>{_html.escape(p.nota)}</span>" if p.nota else ""
            lin.append(f"<tr><td>{k}</td><td><b>{_html.escape(TEOREMAS[p.tid]['num'])}</b> "
                       f"{_html.escape(TEOREMAS[p.tid]['nome'])}<br><code>{_html.escape(TEOREMAS[p.tid]['forma'])}"
                       f"</code>{nota}</td>"
                       f"<td style='font-family:monospace;font-size:1.1em'>{_html_marcado(p.antes, p.marcas_antes, '#ffe066')}</td>"
                       f"<td style='font-family:monospace;font-size:1.1em'>{_html_marcado(p.depois, p.marcas_depois, '#b2f2bb')}</td>"
                       f"<td style='text-align:center'>{literais(p.depois)}</td></tr>")
        cor = "#0a7a2f" if self.chegou_ao_minimo else "#b26b00"
        return ("<table style='border-collapse:collapse' border=1 cellpadding=4>" + cab + "".join(lin) + "</table>"
                f"<p style='font-size:1.15em'>Resultado: <b>{_html.escape(_f(self.final))}</b> "
                f"<span style='color:#555'>(cada passo foi conferido por tabela-verdade)</span></p>"
                f"<div style='border-left:5px solid {cor};padding:4px 10px'>{_html.escape(self.conclusao())}</div>")

    def _repr_html_(self):
        return self.html()

    def __repr__(self):
        return self.texto()

    def figura(self, k, circuitos=True):
        """Figura do passo k (1, 2, ...): teorema, antes/depois coloridos e os dois circuitos."""
        from .desenho import figura_passo
        p = self.passos[k - 1]
        t = TEOREMAS[p.tid]
        return figura_passo(f"Passo {k} · {t['num']} {t['nome']}: {t['forma']}", p.antes, p.marcas_antes,
                            p.depois, p.marcas_depois, nota=p.nota, circuitos=circuitos)

    def mostrar(self, ia=False, figuras=True, circuitos=True):
        """Um quadro por passo (figura + texto curto), depois o resumo, a conclusão e a explicação."""
        from .explica import mostrar_html, mostrar_md
        from .desenho import exibir
        if figuras:
            mostrar_md(f"**Expressão digitada:** `{_f(self.entrada)}` ({literais(self.entrada)} literais). "
                       f"Em cada quadro: em amarelo, a parte em que o teorema age; em verde, o que ela virou.")
            for k, p in enumerate(self.passos, 1):
                exibir(self.figura(k, circuitos))
                mostrar_md(f"*Passo {k}:* {teorema(p.tid)}" + (f" ({p.nota})" if p.nota else "") +
                           f". Literais: {literais(p.antes)} → {literais(p.depois)}. Conferido por tabela-verdade.")
            if not self.passos:
                mostrar_md("Nenhum teorema diminuiu a expressão: ela já está na forma mais simples que a busca encontrou.")
        mostrar_html(self.html(), self.texto())
        if ia is not False and self.passos:
            self.explicar(ia)

    def explicar(self, ia=None):
        from .explica import explicar
        return explicar(f"Simplificação algébrica de {_f(self.entrada)}", self.passos_dict(),
                        contexto=self.conclusao(), usar_ia=ia)


# ----------------------------------------------------------------------------------------------
# A busca
# ----------------------------------------------------------------------------------------------
def simplificar(expressao, forma="sop", max_expansoes=1500, usar_xor=None, max_fronteira=6000) -> Simplificacao:
    """Simplifica passo a passo. Cada passo é um teorema numerado, conferido por tabela-verdade."""
    from .quine import quine_mccluskey
    bruto = como_expr(expressao)
    vs = _vars_de(bruto)
    if not vs:
        vs = ["A"]
    if usar_xor is None:
        usar_xor = any(isinstance(n, Xor) for _, n in _percorrer(bruto))
    v0 = vetor(bruto, vs)
    passos0 = []
    inicio = achatar(bruto)
    if formatar(inicio) != formatar(bruto):
        passos0.append(Passo(tid="T7b" if isinstance(inicio, Or) else "T7a", caminho=(), idxs=None, antes=bruto,
                             depois=inicio, marcas_antes=set(), marcas_depois=set(),
                             nota="só tira parênteses que não mudam nada"))
    N = 1 << len(vs)
    qm = quine_mccluskey(vs, [i for i in range(N) if (v0 >> i) & 1])
    minimo = qm.expressao
    alvo_sop = (literais(minimo), _termos(minimo))

    def custo(e):
        return (literais(e), _nos(e))

    info = {}
    k0 = _canon(inicio)
    info[k0] = {"e": inicio, "pai": None, "mov": None, "prof": 0}
    heap = [(custo(inicio), 0, 0, k0)]
    fechados = set()
    cont = 1
    expandidos = 0
    completo = True

    def chave_sop(k):
        e = info[k]["e"]
        return (literais(e), _termos(e), info[k]["prof"])

    melhor_sop = k0 if eh_sop(inicio) else None
    melhor_livre = k0
    while heap:
        if expandidos >= max_expansoes:
            completo = False
            break
        if forma == "sop" and melhor_sop is not None and chave_sop(melhor_sop)[:2] <= alvo_sop:
            break
        _, prof, _, k = heapq.heappop(heap)
        if k in fechados:
            continue
        fechados.add(k)
        expandidos += 1
        e = info[k]["e"]
        for mv in vizinhos(e, usar_xor, vs, conferir=False):
            assert vetor(mv.depois, vs) == v0, f"passo errado ({mv.tid}): {formatar(e)} -> {formatar(mv.depois)}"
            kn = _canon(mv.depois)
            if kn in fechados:
                continue
            if kn not in info or info[kn]["prof"] > prof + 1:
                info[kn] = {"e": mv.depois, "pai": k, "mov": mv, "prof": prof + 1}
                heapq.heappush(heap, (custo(mv.depois), prof + 1, cont, kn))
                cont += 1
                if eh_sop(mv.depois) and (melhor_sop is None or chave_sop(kn) < chave_sop(melhor_sop)):
                    melhor_sop = kn
                ck = (literais(mv.depois), _nos(mv.depois), prof + 1)
                cm = (literais(info[melhor_livre]["e"]), _nos(info[melhor_livre]["e"]), info[melhor_livre]["prof"])
                if ck < cm:
                    melhor_livre = kn
        if len(heap) > max_fronteira:
            heap = heapq.nsmallest(max_fronteira // 2, heap)
            heapq.heapify(heap)
    if forma == "sop":
        fim = melhor_sop if melhor_sop is not None else melhor_livre
    else:
        fim = melhor_livre
    # reconstrói o caminho
    cadeia = []
    k = fim
    while info[k]["pai"] is not None:
        cadeia.append(info[k]["mov"])
        k = info[k]["pai"]
    cadeia.reverse()
    passos = list(passos0)
    for mv in cadeia:
        assert equivalentes(mv.antes, mv.depois, vs), "passo não confere"
        passos.append(Passo(tid=mv.tid, caminho=mv.caminho, idxs=mv.idxs, antes=mv.antes, depois=mv.depois,
                            marcas_antes=mv.marcas_antes, marcas_depois=mv.marcas_depois, nota=mv.nota))
    final = info[fim]["e"]
    assert equivalentes(bruto, final, vs)
    fatorada = info[melhor_livre]["e"] if forma == "sop" else None
    return Simplificacao(bruto, passos, final, minimo, fatorada, vs, forma, completo, expandidos)


def _marcas_da_diferenca(a, b, cam=()):
    """Caminhos do que mudou de a para b: o destaque de um passo escrito à mão (o caminho de um slide)."""
    if _canon(a) == _canon(b):
        return set(), set()
    if type(a) is type(b) and isinstance(a, Not):
        return _marcas_da_diferenca(a.x, b.x, cam + (0,))
    if type(a) is type(b) and isinstance(a, (And, Or)):
        fa, fb = list(a.filhos), list(b.filhos)
        if len(fa) == len(fb):
            ma, mb = set(), set()
            for i, (x, y) in enumerate(zip(fa, fb)):
                xa, xb = _marcas_da_diferenca(x, y, cam + (i,))
                ma |= xa
                mb |= xb
            return ma, mb
        ca, cb = [_canon(x) for x in fa], [_canon(y) for y in fb]
        ma = {cam + (i,) for i, c in enumerate(ca) if c not in cb} or {cam}
        mb = {cam + (j,) for j, c in enumerate(cb) if c not in ca} or {cam}
        return ma, mb
    return {cam}, {cam}


def simplificar_por_roteiro(expressao, roteiro) -> Simplificacao:
    """O caminho escrito no slide, passo a passo: `roteiro` = [[teorema, expressão depois, nota], ...].
    Cada passo é conferido pela tabela-verdade (a mesma função antes e depois) e o teorema tem de existir na
    tabela T1 a T13; o destaque marca o que mudou. Serve para o painel seguir a aula quando a busca acharia
    outro caminho igualmente certo (por exemplo, pôr um produto inteiro em evidência de uma vez)."""
    from .quine import quine_mccluskey
    bruto = como_expr(expressao)
    vs = _vars_de(bruto) or ["A"]
    v0 = vetor(bruto, vs)
    passos, e = [], bruto
    for k, item in enumerate(roteiro, 1):
        tid, depois = item[0], como_expr(item[1])
        nota = item[2] if len(item) > 2 else ""
        if tid not in TEOREMAS:
            raise ValueError(f"roteiro, passo {k}: o teorema {tid} não está na tabela")
        if vetor(depois, vs) != v0:
            raise ValueError(f"roteiro, passo {k} ({tid}): {formatar(e)} -> {formatar(depois)} muda a função")
        ma, md = _marcas_da_diferenca(e, depois)
        passos.append(Passo(tid=tid, caminho=(), idxs=None, antes=e, depois=depois, marcas_antes=ma,
                            marcas_depois=md, nota=nota))
        e = depois
    N = 1 << len(vs)
    minimo = quine_mccluskey(vs, [i for i in range(N) if (v0 >> i) & 1]).expressao
    forma = "sop" if eh_sop(e) else "livre"
    return Simplificacao(bruto, passos, e, minimo, None if forma == "sop" else e, vs, forma, True, 0)


# ----------------------------------------------------------------------------------------------
# O aluno escolhe o teorema
# ----------------------------------------------------------------------------------------------
class Sessao:
    """Simplificação guiada pelo aluno: veja as opções e escolha o próximo teorema.

        s = Sessao("AB + AB' + A'B")
        s.opcoes()        # lista numerada dos teoremas que se aplicam agora
        s.aplicar(2)      # ou s.aplicar("T11a"): aplica e mostra (conferido por tabela-verdade)
        s.desfazer()
    """

    def __init__(self, expressao):
        self.inicio = achatar(como_expr(expressao))
        self.vs = _vars_de(self.inicio) or ["A"]
        self.historico = []
        self._ops = None

    @property
    def atual(self):
        return self.historico[-1].depois if self.historico else self.inicio

    def opcoes(self, mostrar=True):
        ops = vizinhos(self.atual, vs=self.vs, expandir=True)
        ordem = {t: i for i, t in enumerate(TEOREMAS)}
        ops.sort(key=lambda m: (ordem[m.tid], literais(m.depois)))
        self._ops = ops
        if mostrar:
            from .explica import mostrar_html
            if not ops:
                mostrar_html("<p>Nenhum teorema da lista se aplica mais.</p>", "Nenhum teorema se aplica mais.")
                return None
            lin = "".join(
                f"<tr><td><b>{k}</b></td><td>{_html.escape(teorema(m.tid))}</td>"
                f"<td style='font-family:monospace'>{_html_marcado(m.antes, m.marcas_antes, '#ffe066')}</td>"
                f"<td style='font-family:monospace'>{_html_marcado(m.depois, m.marcas_depois, '#b2f2bb')}</td>"
                f"<td>{literais(m.depois)}</td></tr>" for k, m in enumerate(ops, 1))
            mostrar_html(f"<p>Expressão atual: <b><code>{_html.escape(_f(self.atual))}</code></b> "
                         f"({literais(self.atual)} literais). Escolha o número de uma opção, digite-o no campo <code>opcao</code> da "
                         f"célula «B. Aplicar a opção escolhida» e aperte o ▶ dela.</p>"
                         "<table border=1 cellpadding=3 style='border-collapse:collapse'><tr><th>opção</th>"
                         "<th>teorema</th><th>onde</th><th>resultado</th><th>literais</th></tr>" + lin + "</table>",
                         "\n".join(f"{k}) {m!r}" for k, m in enumerate(ops, 1)))
            return None
        return ops

    def aplicar(self, escolha):
        ops = self._ops if self._ops is not None else self.opcoes(mostrar=False)
        if not ops:
            from .explica import mostrar_html
            mostrar_html("<p>Nenhum teorema da lista se aplica a esta expressão: não há o que aplicar.</p>",
                         "Nenhum teorema se aplica a esta expressão.")
            return None
        if isinstance(escolha, str):
            cand = [m for m in ops if m.tid == escolha or TEOREMAS[m.tid]["num"] == escolha]
            if not cand:
                raise ValueError(f"o teorema {escolha} não se aplica agora: escolha um dos teoremas da tabela de "
                                 f"opções")
            m = cand[0]
        else:
            if not 1 <= escolha <= len(ops):
                raise ValueError(f"a opção {escolha} não existe: escolha um número de 1 a {len(ops)}")
            m = ops[escolha - 1]
        assert equivalentes(m.antes, m.depois, self.vs)
        self.historico.append(m)
        self._ops = None
        self.mostrar()
        return m

    def desfazer(self):
        if self.historico:
            self.historico.pop()
        self._ops = None
        self.mostrar()

    def mostrar(self):
        from .explica import mostrar_html
        from .quine import quine_mccluskey
        passos = [Passo(tid=m.tid, caminho=m.caminho, idxs=m.idxs, antes=m.antes, depois=m.depois,
                        marcas_antes=m.marcas_antes, marcas_depois=m.marcas_depois, nota=m.nota)
                  for m in self.historico]
        v0 = vetor(self.inicio, self.vs)
        mins = [i for i in range(1 << len(self.vs)) if (v0 >> i) & 1]
        minimo = quine_mccluskey(self.vs, mins).expressao
        s = Simplificacao(self.inicio, passos, self.atual, minimo, None, self.vs, "sop", True, 0)
        html = s.html()
        if not s.chegou_ao_minimo:
            html = html.rsplit("<div", 1)[0] + (
                f"<div style='border-left:5px solid #888;padding:4px 10px'>Ainda há o que simplificar: a soma de "
                f"produtos mínima tem {s.lit_min} literais (a sua está com {literais(self.atual)}). "
                f"Escolha a próxima opção na tabela abaixo e aplique de novo na célula B.</div>")
        mostrar_html(html, s.texto())
