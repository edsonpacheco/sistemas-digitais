"""sd.quine: método de Quine-McCluskey, passo a passo, e o mínimo exato em soma de produtos.

Um implicante é escrito como cubo: "1-0" (com variáveis ABC) = A=1, B qualquer, C=0 = AC'.

Funções públicas:
    quine_mccluskey(variaveis, mintermos, irrelevantes=()) -> ResultadoQM
        .colunas  lista de colunas; cada coluna é uma lista de grupos (pelo número de 1s) de linhas
                  {"cubo", "mintermos", "usado"}
        .primos   lista de cubos (implicantes primos)
        .essenciais, .escolhidos (cobertura final), .expressao (Expr), .passos (dicts para explicar)
        .mostrar()  tabelas de combinação, tabela de cobertura e a escolha, em HTML/texto
        .mostrar_passo(k, ia=None)  k = 1 (coluna 1: binário e grupos), 2 (combinações), 3 (primos),
                    4 (tabela de cobertura e essenciais), 5 (cobertura final e resultado)
    minimo_sop(variaveis, mintermos, irrelevantes=()) -> Expr      soma de produtos mínima
    minimo_pos(variaveis, mintermos, irrelevantes=()) -> Expr      produto de somas mínimo (agrupa os zeros)
    custo(cubos) -> (termos, literais)
    cobertura_minima(primos, mintermos) -> list[cubo]   menor custo (termos, depois literais), exata
    coberturas_minimas(primos, mintermos, obrigatorios=(), limite=6) -> list[list[cubo]]   todas as de custo mínimo
Critério de "mínimo" (o mesmo do kmap): primeiro o menor número de termos, depois o menor número de literais.
"""
from __future__ import annotations

from itertools import combinations

from .expr import termo, termo_soma, Or, And, Const, _lista_vars, formatar, nome_saida

__all__ = ["quine_mccluskey", "minimo_sop", "minimo_pos", "custo", "cobertura_minima", "coberturas_minimas", "cubo_cobre",
           "ResultadoQM"]


def _uns(c):
    return c.count("1")


def cubo_cobre(cubo: str, m: int) -> bool:
    n = len(cubo)
    for k, b in enumerate(cubo):
        bit = (m >> (n - 1 - k)) & 1
        if b != "-" and int(b) != bit:
            return False
    return True


def _mins_do_cubo(cubo):
    out = [0]
    for b in cubo:
        if b == "-":
            out = [x * 2 for x in out] + [x * 2 + 1 for x in out]
        else:
            out = [x * 2 + int(b) for x in out]
    return sorted(out)


def _lits(c):
    return sum(1 for b in c if b != "-")


def custo(cubos):
    return (len(cubos), sum(_lits(c) for c in cubos))


def ordem_alfabetica(c):
    """Ordem de escrita dos termos: AB antes de A'C, antes de B... (1 antes de 0 antes de -, por variável)."""
    return tuple({"1": 0, "0": 1, "-": 2}[b] for b in c)


def _ordem(c):
    # ordem estável de exibição: mais "-" primeiro, depois menor mintermo
    return (_lits(c), _mins_do_cubo(c)[0], c)


def _combinar(a, b):
    dif = [k for k in range(len(a)) if a[k] != b[k]]
    if len(dif) != 1 or a[dif[0]] == "-" or b[dif[0]] == "-":
        return None
    k = dif[0]
    return a[:k] + "-" + a[k + 1:]


def cobertura_minima(primos, mintermos, obrigatorios=()):
    """Cobertura exata (método de Petrick com absorção; com recuo por força bruta se crescer demais)."""
    obrig = list(obrigatorios)
    falta = [m for m in mintermos if not any(cubo_cobre(c, m) for c in obrig)]
    if not falta:
        return sorted(obrig, key=_ordem)
    cand = [c for c in primos if c not in obrig]
    # Petrick: produto (para cada mintermo) da soma dos primos que o cobrem
    produtos = {frozenset()}
    for m in falta:
        cobrem = [c for c in cand if cubo_cobre(c, m)]
        novos = set()
        for p in produtos:
            if any(c in p for c in cobrem):
                novos.add(p)
            else:
                for c in cobrem:
                    novos.add(p | {c})
        # absorção: X + XY = X
        lst = sorted(novos, key=len)
        enxuto = []
        for p in lst:
            if not any(q <= p for q in enxuto):
                enxuto.append(p)
        produtos = set(enxuto)
        if len(produtos) > 20000:  # não acontece até 5 variáveis na prática; garantia
            return _forca_bruta(cand, falta, obrig)
    melhor = min(produtos, key=lambda p: (custo(list(p)), sorted(_ordem(c) for c in p)))
    return sorted(obrig + list(melhor), key=_ordem)


def coberturas_minimas(primos, mintermos, obrigatorios=(), limite=6):
    """TODAS as coberturas de custo mínimo (menos termos; no empate, menos literais), até `limite` delas.
    Cada uma é a lista de cubos (os obrigatórios, isto é, os essenciais, mais a escolha). A 1ª é a de
    cobertura_minima (a que o resto do programa mostra)."""
    obrig = list(obrigatorios)
    primeira = cobertura_minima(primos, mintermos, obrig)
    alvo = custo(primeira)
    falta = [m for m in mintermos if not any(cubo_cobre(c, m) for c in obrig)]
    cand = [c for c in primos if c not in obrig and any(cubo_cobre(c, m) for m in falta)]
    k = alvo[0] - len(obrig)
    todas = [sorted(primeira, key=_ordem)]
    if falta and k > 0:
        for comb in combinations(sorted(cand, key=_ordem), k):
            if all(any(cubo_cobre(c, m) for c in comb) for m in falta):
                sol = sorted(obrig + list(comb), key=_ordem)
                if custo(sol) == alvo and sol not in todas:
                    todas.append(sol)
                    if len(todas) >= limite:
                        break
    return todas


def _forca_bruta(cand, falta, obrig):
    for k in range(1, len(cand) + 1):
        boas = [s for s in combinations(cand, k) if all(any(cubo_cobre(c, m) for c in s) for m in falta)]
        if boas:
            s = min(boas, key=lambda s: (custo(list(s)), sorted(_ordem(c) for c in s)))
            return sorted(obrig + list(s), key=_ordem)
    raise RuntimeError("sem cobertura")


class ResultadoQM:
    def __init__(self, vs, mins, dc, colunas, primos, essenciais, motivo_ess, escolhidos, forma="SOP", saida=None):
        self.variaveis = vs
        self.saida = nome_saida(vs, saida)
        self.mintermos = list(mins)
        self.irrelevantes = list(dc)
        self.colunas = colunas
        self.primos = primos
        self.essenciais = essenciais
        self.motivo_essencial = motivo_ess  # cubo -> mintermo que só ele cobre
        self.escolhidos = sorted(escolhidos, key=ordem_alfabetica)
        self.forma = forma
        if forma == "SOP":
            ts = [termo(c, vs) for c in self.escolhidos]
            self.expressao = Const(0) if not ts else (ts[0] if len(ts) == 1 else Or(*ts))
        else:
            ts = [termo_soma(c, vs) for c in self.escolhidos]
            self.expressao = Const(1) if not ts else (ts[0] if len(ts) == 1 else And(*ts))

    @property
    def custo(self):
        return custo(self.escolhidos)

    def termo(self, c):
        return termo(c, self.variaveis) if self.forma == "SOP" else termo_soma(c, self.variaveis)

    # ---------------------------------------------------------------- passos para explicar()
    @property
    def passos(self):
        vs = "".join(self.variaveis)
        alvo = "mintermos (1)" if self.forma == "SOP" else "maxtermos (0)"
        p = [{"acao": "Listar os " + alvo + " e irrelevantes em binário e agrupar pelo número de 1s",
              "antes": f"m = {self.mintermos}, irrelevantes = {self.irrelevantes}",
              "depois": f"{len(self.colunas[0])} grupos na primeira coluna",
              "porque": "só termos de grupos vizinhos (que diferem em um 1) podem diferir em um único bit"}]
        for k in range(1, len(self.colunas)):
            novos = [lin["cubo"] for g in self.colunas[k] for lin in g]
            if not novos:
                continue
            p.append({"acao": f"Combinar a coluna {k} (pares que diferem em um só bit)",
                      "antes": f"coluna {k}", "depois": f"coluna {k + 1}: " + ", ".join(novos),
                      "porque": "xy + xy' = x: o bit que muda vira '-' (a variável some); quem combinou recebe ✓"})
        p.append({"acao": "Implicantes primos (os que não receberam ✓)", "antes": "",
                  "depois": ", ".join(f"{c} = {formatar(self.termo(c))}" for c in self.primos),
                  "porque": "não dá para crescer mais nenhum deles"})
        if self.essenciais:
            p.append({"acao": "Essenciais (único primo a cobrir algum mintermo)", "antes": "",
                      "depois": ", ".join(f"{formatar(self.termo(c))} (só ele cobre {self.motivo_essencial[c]})"
                                          for c in self.essenciais),
                      "porque": "sem ele aquele mintermo ficaria descoberto, então entra com certeza"})
        resto = [c for c in self.escolhidos if c not in self.essenciais]
        if resto:
            p.append({"acao": "Completar a cobertura com o menor custo", "antes": "",
                      "depois": ", ".join(formatar(self.termo(c)) for c in resto),
                      "porque": "entre as escolhas que cobrem o que faltou, a de menos termos e depois menos literais"})
        p.append({"acao": "Expressão mínima, conferida por tabela-verdade", "antes": "",
                  "depois": f"{self.saida}({', '.join(vs)}) = {formatar(self.expressao)}",
                  "porque": f"{self.custo[0]} termos e {self.custo[1]} literais"})
        return p

    # ---------------------------------------------------------------- exibição
    def mostrar_passo(self, k, ia=None):
        from .explica import mostrar_html, mostrar_md, explicar
        alvo = "mintermos" if self.forma == "SOP" else f"maxtermos (as linhas em que {self.saida} = 0)"
        if k == 1:
            mostrar_md(f"Cada {alvo[:-1]} (e cada irrelevante) é escrito em binário e posto no grupo do seu número "
                       f"de 1s. Só termos de grupos vizinhos podem diferir em **um** bit.")
            mostrar_html(self._html_colunas(ate=1), self.texto())
            ps = self.passos[:1]
        elif k == 2:
            mostrar_md("Compare cada termo com os do grupo de baixo. Se diferem em **um só bit**, combine: o bit que "
                       "muda vira '-' (T11, adjacência: xy + xy' = x). Quem combinou ganha ✓; repita na coluna nova.")
            mostrar_html(self._html_colunas(), self.texto())
            ps = [p for p in self.passos if p["acao"].startswith("Combinar")]
        elif k == 3:
            itens = "".join(f"<li><code>{c}</code> = <b>{formatar(self.termo(c))}</b> (cobre "
                            f"{', '.join(map(str, _mins_do_cubo(c)))})</li>" for c in self.primos)
            mostrar_md("Os termos que **não** ganharam ✓ não combinam com mais ninguém: são os **implicantes primos**.")
            mostrar_html(f"<ol>{itens}</ol>", "\n".join(self.primos))
            ps = [p for p in self.passos if p["acao"].startswith("Implicantes")]
        elif k == 4:
            mostrar_md("Tabela de cobertura: uma linha por primo, uma coluna por " + alvo[:-1] + ". Coluna com um X só "
                       "(⊗) = só aquele primo a cobre: ele é **essencial**.")
            mostrar_html(self._html_cobertura(), self.texto())
            ps = [p for p in self.passos if p["acao"].startswith("Essenciais")] or self.passos[-1:]
        else:
            resto = [c for c in self.escolhidos if c not in self.essenciais]
            txt = ("Os essenciais já cobrem tudo." if not resto else
                   "Para o que sobrou, escolhemos a combinação de menor custo (menos termos; no empate, menos "
                   "literais), testando as possibilidades (método de Petrick): " +
                   ", ".join(formatar(self.termo(c)) for c in resto) + ".")
            mostrar_md(txt + f"\n\n**{self.saida} = {formatar(self.expressao)}** ({self.custo[0]} termos, {self.custo[1]} "
                       f"literais), conferida por tabela-verdade.")
            ps = self.passos[-2:]
        if ia is not False:
            explicar(f"Quine-McCluskey, passo {k}", ps, usar_ia=ia)

    def _html_colunas(self, ate=None):
        partes = []
        for k, col in enumerate(self.colunas[:ate] if ate else self.colunas):
            if not any(col):
                continue
            linhas = []
            for g, grupo in enumerate(col):
                if not grupo:
                    continue
                for j, lin in enumerate(grupo):
                    borda = "border-top:2px solid #888;" if j == 0 else ""
                    marca = "✓" if lin["usado"] else "<b style='color:#c00'>primo</b>"
                    linhas.append(f"<tr style='{borda}'><td>{lin['nuns']}</td><td>{','.join(map(str, lin['mintermos']))}</td>"
                                  f"<td style='font-family:monospace'>{lin['cubo']}</td><td>{marca}</td></tr>")
            partes.append(f"<div style='display:inline-block;vertical-align:top;margin-right:18px'>"
                          f"<b>Coluna {k + 1}</b><table style='border-collapse:collapse'>"
                          f"<tr><th>nº de 1s</th><th>mintermos</th><th>{''.join(self.variaveis)}</th><th></th></tr>"
                          + "".join(linhas) + "</table></div>")
        return "".join(partes)

    def _html_cobertura(self):
        ms = self.mintermos if self.forma == "SOP" else self.mintermos
        th = "".join(f"<th style='padding:0 5px'>{m}</th>" for m in ms)
        linhas = []
        for c in self.primos:
            cor = "#d7f5d7" if c in self.essenciais else ("#e6eefc" if c in self.escolhidos else "")
            tds = ""
            for m in ms:
                if cubo_cobre(c, m):
                    unico = sum(cubo_cobre(o, m) for o in self.primos) == 1
                    tds += f"<td style='text-align:center'>{'<b>⊗</b>' if unico else 'X'}</td>"
                else:
                    tds += "<td></td>"
            linhas.append(f"<tr style='background:{cor}'><td style='font-family:monospace'>{c}</td>"
                          f"<td>{formatar(self.termo(c))}</td>{tds}</tr>")
        return ("<table style='border-collapse:collapse'><tr><th>primo</th><th>termo</th>" + th + "</tr>"
                + "".join(linhas) + "</table><div style='font-size:0.9em;color:#555'>Linhas: implicantes primos; "
                "colunas: mintermos a cobrir (irrelevantes não entram). ⊗ = só este primo cobre a coluna. "
                "Verde: essencial; azul: escolhido para completar.</div>")

    def texto(self):
        out = []
        for k, col in enumerate(self.colunas):
            if not any(col):
                continue
            out.append(f"Coluna {k + 1}:")
            for grupo in col:
                for lin in grupo:
                    out.append(f"  {lin['nuns']}  {','.join(map(str, lin['mintermos'])):>14}  {lin['cubo']}  "
                               + ("✓" if lin["usado"] else "primo"))
                if grupo:
                    out.append("  " + "-" * 30)
        out.append("Primos: " + ", ".join(f"{c}={formatar(self.termo(c))}" for c in self.primos))
        out.append("Essenciais: " + ", ".join(formatar(self.termo(c)) for c in self.essenciais))
        out.append(f"{self.saida} = " + formatar(self.expressao))
        return "\n".join(out)

    def mostrar(self):
        from .explica import mostrar_html
        html = ("<h4>1. Tabelas de combinação</h4>" + self._html_colunas() +
                "<h4>2. Tabela de cobertura</h4>" + self._html_cobertura() +
                f"<h4>3. Resultado</h4><p style='font-size:1.15em'>{self.saida} = <b>{formatar(self.expressao)}</b> "
                f"({self.custo[0]} termos, {self.custo[1]} literais; conferido por tabela-verdade)</p>")
        mostrar_html(html, self.texto())

    def _repr_html_(self):
        return self._html_colunas() + self._html_cobertura()


def quine_mccluskey(variaveis, mintermos, irrelevantes=(), forma="SOP", saida=None) -> ResultadoQM:
    """Quine-McCluskey. forma="POS" agrupa os ZEROS (os maxtermos são os índices que valem 0)."""
    vs = _lista_vars(variaveis)
    n = len(vs)
    N = 1 << n
    mins = sorted(set(int(m) for m in mintermos))
    dc = sorted(set(int(m) for m in irrelevantes) - set(mins))
    for m in mins + dc:
        if not 0 <= m < N:
            raise ValueError(f"o índice {m} não existe com {n} variáveis (vai de 0 a {N - 1})")
    if forma.upper() == "POS":
        alvo = [m for m in range(N) if m not in mins and m not in dc]
        forma = "POS"
    else:
        alvo = mins
        forma = "SOP"
    termos = sorted(set(alvo) | set(dc))
    # coluna 1
    atual = {format(m, f"0{n}b"): {"cubo": format(m, f"0{n}b"), "mintermos": [m], "usado": False} for m in termos}
    colunas = []
    primos = []
    while atual:
        grupos = [[] for _ in range(n + 1)]
        for c in sorted(atual, key=lambda c: (_uns(c), _mins_do_cubo(c))):
            lin = atual[c]
            lin["nuns"] = _uns(c)
            grupos[_uns(c)].append(lin)
        colunas.append(grupos)
        prox = {}
        for g in range(n):
            for a in grupos[g]:
                for b in grupos[g + 1]:
                    c = _combinar(a["cubo"], b["cubo"])
                    if c is not None:
                        a["usado"] = b["usado"] = True
                        if c not in prox:
                            prox[c] = {"cubo": c, "mintermos": sorted(set(a["mintermos"]) | set(b["mintermos"])),
                                       "usado": False}
        primos += [lin["cubo"] for g in grupos for lin in g if not lin["usado"]]
        atual = prox
    # primos que cobrem só irrelevantes não servem
    primos = sorted({c for c in primos if any(cubo_cobre(c, m) for m in alvo)}, key=_ordem)
    essenciais, motivo = [], {}
    for m in alvo:
        cob = [c for c in primos if cubo_cobre(c, m)]
        if len(cob) == 1 and cob[0] not in essenciais:
            essenciais.append(cob[0])
            motivo[cob[0]] = m
    essenciais.sort(key=_ordem)
    escolhidos = cobertura_minima(primos, alvo, essenciais)
    r = ResultadoQM(vs, alvo, dc, colunas, primos, essenciais, motivo, escolhidos, forma, saida)
    # conferência por tabela-verdade (irrelevantes livres)
    from .expr import vetor
    v = vetor(r.expressao, vs)
    for m in range(N):
        if m in dc:
            continue
        esperado = 1 if m in mins else 0
        assert ((v >> m) & 1) == esperado, f"Quine-McCluskey errou no mintermo {m}"
    return r


def minimo_sop(variaveis, mintermos, irrelevantes=()):
    return quine_mccluskey(variaveis, mintermos, irrelevantes).expressao


def minimo_pos(variaveis, mintermos, irrelevantes=()):
    return quine_mccluskey(variaveis, mintermos, irrelevantes, forma="POS").expressao
