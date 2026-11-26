"""sd.canonicas: mintermos, maxtermos e as formas canônicas (soma de mintermos e produto de maxtermos).

Funções públicas:
    canonicas(variaveis=None, mintermos=None, irrelevantes=(), expressao=None, tabela=None) -> ResultadoCanonicas
        .sop (Expr: soma de mintermos)  .pos (Expr: produto de maxtermos)  .mintermos  .maxtermos
        .sigma ("Σm(1, 3) + d(5)")  .pi ("ΠM(0, 2) · D(5)")  .passos  .mostrar(ia=None)
    mintermo(i, variaveis) -> Expr     ex.: mintermo(5, "ABC") = AB'C   (vale 1 só na linha 5)
    maxtermo(i, variaveis) -> Expr     ex.: maxtermo(5, "ABC") = A' + B + C'  (vale 0 só na linha 5)
    sop_canonica(variaveis, mintermos) -> Expr
    pos_canonica(variaveis, maxtermos) -> Expr
    notacao_sigma(mintermos, irrelevantes=()) -> str ;  notacao_pi(maxtermos, irrelevantes=()) -> str
Regra de leitura (igual à da aula): no MINtermo, bit 1 = letra sem barra, bit 0 = letra com barra (A');
no MAXtermo é o contrário: bit 0 = letra sem barra, bit 1 = letra com barra.
"""
from __future__ import annotations

import html as _html

from .expr import termo, termo_soma, Or, And, Const, formatar, _lista_vars, vetor, nome_saida
from .tabela import equivalentes

__all__ = ["canonicas", "mintermo", "maxtermo", "sop_canonica", "pos_canonica", "notacao_sigma", "notacao_pi",
           "ResultadoCanonicas"]


def mintermo(i, variaveis):
    return termo(int(i), variaveis)


def maxtermo(i, variaveis):
    return termo_soma(int(i), variaveis)


def sop_canonica(variaveis, mintermos):
    vs = _lista_vars(variaveis)
    ts = [mintermo(i, vs) for i in sorted(mintermos)]
    return Const(0) if not ts else (ts[0] if len(ts) == 1 else Or(*ts))


def pos_canonica(variaveis, maxtermos):
    vs = _lista_vars(variaveis)
    ts = [maxtermo(i, vs) for i in sorted(maxtermos)]
    return Const(1) if not ts else (ts[0] if len(ts) == 1 else And(*ts))


def notacao_sigma(mintermos, irrelevantes=()):
    s = "Σm(" + ", ".join(map(str, sorted(mintermos))) + ")"
    if irrelevantes:
        s += " + d(" + ", ".join(map(str, sorted(irrelevantes))) + ")"
    return s


def notacao_pi(maxtermos, irrelevantes=()):
    s = "ΠM(" + ", ".join(map(str, sorted(maxtermos))) + ")"
    if irrelevantes:
        s += " · D(" + ", ".join(map(str, sorted(irrelevantes))) + ")"
    return s


def _leitura(i, vs, tipo):
    n = len(vs)
    bits = format(i, f"0{n}b")
    partes = []
    for v, b in zip(vs, bits):
        if tipo == "m":
            partes.append(f"{v}={b} → {v if b == '1' else v + chr(39)}")
        else:
            partes.append(f"{v}={b} → {v if b == '0' else v + chr(39)}")
    return ", ".join(partes)


class ResultadoCanonicas:
    def __init__(self, vs, mins, dc, saida=None):
        self.variaveis = vs
        self.saida = nome_saida(vs, saida)
        self.mintermos = sorted(mins)
        self.irrelevantes = sorted(dc)
        N = 1 << len(vs)
        self.maxtermos = [i for i in range(N) if i not in mins and i not in dc]
        self.sop = sop_canonica(vs, self.mintermos)
        self.pos = pos_canonica(vs, self.maxtermos)
        self.sigma = notacao_sigma(self.mintermos, self.irrelevantes)
        self.pi = notacao_pi(self.maxtermos, self.irrelevantes)
        # conferência: as duas formas valem o mesmo nas linhas especificadas
        vs_ = vs
        a, b = vetor(self.sop, vs_), vetor(self.pos, vs_)
        for i in range(N):
            if i in dc:
                continue
            esperado = 1 if i in mins else 0
            assert (a >> i) & 1 == esperado and (b >> i) & 1 == esperado, f"canônica errada na linha {i}"

    @property
    def passos(self):
        vs = self.variaveis
        p = [{"acao": "Ler na tabela as linhas em que a saída vale 1 (mintermos) e 0 (maxtermos)",
              "antes": "tabela-verdade", "depois": f"1 nas linhas {self.mintermos}; 0 nas linhas {self.maxtermos}",
              "porque": "cada linha tem um número: as entradas lidas como número binário"}]
        for i in self.mintermos[:4]:
            p.append({"acao": f"Mintermo m{i}", "antes": format(i, f"0{len(vs)}b"),
                      "depois": formatar(mintermo(i, vs)),
                      "porque": f"{_leitura(i, vs, 'm')}: o produto vale 1 só nesta linha"})
        p.append({"acao": "Somar os mintermos (OU)", "antes": self.sigma, "depois": formatar(self.sop),
                  "porque": "a saída é 1 se a entrada for a linha de qualquer um deles"})
        for i in self.maxtermos[:4]:
            p.append({"acao": f"Maxtermo M{i}", "antes": format(i, f"0{len(vs)}b"),
                      "depois": formatar(maxtermo(i, vs)),
                      "porque": f"{_leitura(i, vs, 'M')}: a soma vale 0 só nesta linha"})
        p.append({"acao": "Multiplicar os maxtermos (E)", "antes": self.pi, "depois": formatar(self.pos),
                  "porque": "a saída é 0 se a entrada for a linha de qualquer um deles"})
        return p

    def html(self):
        vs = self.variaveis
        n = len(vs)
        th = "".join(f"<th>{v}</th>" for v in vs)
        linhas = []
        for i in range(1 << n):
            bits = format(i, f"0{n}b")
            if i in self.mintermos:
                f, mt, Mt, cor = "1", f"m{i} = {formatar(mintermo(i, vs))}", "", "#eaffea"
            elif i in self.irrelevantes:
                f, mt, Mt, cor = "X", "(irrelevante: fica de fora)", "(irrelevante)", "#fff6e0"
            else:
                f, mt, Mt, cor = "0", "", f"M{i} = {formatar(maxtermo(i, vs))}", "#fff"
            tds = "".join(f"<td style='text-align:center'>{b}</td>" for b in bits)
            linhas.append(f"<tr style='background:{cor}'><td style='color:#888'>{i}</td>{tds}"
                          f"<td style='text-align:center'><b>{f}</b></td><td style='font-family:monospace'>"
                          f"{_html.escape(mt)}</td><td style='font-family:monospace'>{_html.escape(Mt)}</td></tr>")
        tabela = ("<table border=1 cellpadding=3 style='border-collapse:collapse'><tr><th>linha</th>" + th +
                  f"<th>{self.saida}</th><th>mintermo (onde {self.saida} = 1)</th><th>maxtermo (onde {self.saida} = 0)</th></tr>" + "".join(linhas)
                  + "</table>")
        return (tabela + "<div style='font-size:0.9em;color:#555'>Mintermo: bit 1 = letra sem barra, bit 0 = "
                f"letra com barra. Maxtermo: o contrário. Verde: {self.saida} = 1; branco: {self.saida} = 0.</div>"
                f"<p><b>Soma de produtos canônica:</b> {self.saida} = {self.sigma} = <code>{_html.escape(formatar(self.sop))}"
                f"</code></p><p><b>Produto de somas canônico:</b> {self.saida} = {self.pi} = <code>"
                f"{_html.escape(formatar(self.pos))}</code></p><p style='color:#555'>As duas formas foram "
                f"conferidas por tabela-verdade: valem o mesmo que F em todas as linhas especificadas.</p>")

    def _repr_html_(self):
        return self.html()

    def texto(self):
        return f"{self.saida} = {self.sigma} = {formatar(self.sop)}\n{self.saida} = {self.pi} = {formatar(self.pos)}"

    def mostrar(self, ia=False):
        from .explica import mostrar_html, explicar
        mostrar_html(self.html(), self.texto())
        if ia is not False:
            explicar("Formas canônicas", self.passos, usar_ia=ia)


def canonicas(variaveis=None, mintermos=None, irrelevantes=(), expressao=None, tabela=None, saida=None):
    from .kmap import _entrada
    vs, mins, dc = _entrada(variaveis, mintermos, irrelevantes, expressao, tabela)
    return ResultadoCanonicas(vs, mins, dc, saida)
