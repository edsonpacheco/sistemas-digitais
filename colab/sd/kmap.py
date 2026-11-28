"""sd.kmap: mapa de Karnaugh passo a passo (2 a 5 variáveis; 5 = dois mapas de 4).

O mapa é montado em código Gray, e os grupos são procurados GEOMETRICAMENTE no mapa (retângulos de 1, 2, 4, 8, 16
células que podem dar a volta pelas bordas), sem usar o Quine-McCluskey: os testes comparam os dois métodos.

Funções públicas:
    karnaugh(variaveis=None, mintermos=None, irrelevantes=(), expressao=None, tabela=None, forma="SOP", saida=None)
        -> ResultadoKarnaugh. Entrada por mintermos (com variaveis="ABCD"), por expressão ("A'B + C")
        ou por tabela (coluna "0110..." com X nos irrelevantes, ou um objeto Tabela).
        forma="POS" agrupa os zeros e devolve o produto de somas.
    minimizar(variaveis, mintermos, irrelevantes=(), forma="SOP") -> Expr      só o resultado
    grupos_do_mapa(variaveis, alvo, irrelevantes=()) -> list[Grupo]           todos os grupos válidos
    conferir_mapa(resposta, variaveis, mintermos, irrelevantes=(), forma="SOP") -> Conferencia
        "Confira a sua resposta" do mapa: função certa? cada termo é um grupo válido? é primo (máximo)?
        faltou grupo? sobrou grupo? Mostra o mapa com os grupos do aluno e as células que discordam.
ResultadoKarnaugh:
    .variaveis .mintermos .irrelevantes .forma .primos .essenciais .escolhidos (listas de Grupo)
    .expressao (Expr)  .custo (termos, literais)  .etapas (lista de Etapa)
    .mostrar(ia=None)          todas as etapas: figura + texto + explicar()
    .mostrar_etapa(k, ia=None) só a etapa k (1 a 6)
    .figura(k) -> Figure       a figura da etapa k
Grupo: .celulas (frozenset de mintermos) .cubo ("1-0-") .termo (Expr) .tamanho .literais .descricao
Critério de mínimo (o mesmo do quine): menos termos; empate, menos literais.
"""
from __future__ import annotations

from itertools import combinations

from .expr import (termo, termo_soma, Or, And, Const, formatar, _lista_vars, como_expr, vetor, variaveis as _vars_de,
                   nome_saida)
from .desenho import layout_mapa, celula_do_mintermo, mapa_karnaugh, exibir, CORES
from .explica import explicar, mostrar_md


def _n(n, um, varios):
    """'1 célula' / '4 células': o número com a palavra no singular ou no plural."""
    return f"{n} {um if n == 1 else varios}"

__all__ = ["karnaugh", "minimizar", "grupos_do_mapa", "conferir_mapa", "Grupo", "ResultadoKarnaugh", "Etapa"]


class Grupo:
    def __init__(self, celulas, vs, forma="SOP"):
        self.celulas = frozenset(celulas)
        self.variaveis = vs
        self.forma = forma
        n = len(vs)
        cubo = []
        for k in range(n):
            bits = {(m >> (n - 1 - k)) & 1 for m in self.celulas}
            cubo.append(str(bits.pop()) if len(bits) == 1 else "-")
        self.cubo = "".join(cubo)

    @property
    def tamanho(self):
        return len(self.celulas)

    @property
    def literais(self):
        return sum(1 for b in self.cubo if b != "-")

    @property
    def termo(self):
        return termo(self.cubo, self.variaveis) if self.forma == "SOP" else termo_soma(self.cubo, self.variaveis)

    @property
    def descricao(self):
        return f"grupo de {self.tamanho} {{{', '.join(map(str, sorted(self.celulas)))}}} = {formatar(self.termo)}"

    def leitura(self):
        """Explica, variável por variável, o que muda e o que não muda no grupo."""
        partes = []
        for v, b in zip(self.variaveis, self.cubo):
            if b == "-":
                partes.append(f"{v} muda (vale 0 e 1 no grupo): sai")
            elif self.forma == "SOP":
                partes.append(f"{v} fica sempre {b}: entra como {v if b == '1' else v + chr(39)}")
            else:
                partes.append(f"{v} fica sempre {b}: entra na soma como {v if b == '0' else v + chr(39)}")
        return "; ".join(partes)

    def __repr__(self):
        return f"Grupo({self.descricao})"

    def __eq__(self, o):
        return isinstance(o, Grupo) and self.celulas == o.celulas

    def __hash__(self):
        return hash(self.celulas)


def _intervalos(tam):
    """Intervalos cíclicos de tamanho potência de 2 numa linha de 'tam' posições (dão a volta)."""
    out = []
    s = 1
    while s <= tam:
        if s == tam:
            out.append(tuple(range(tam)))
        else:
            for ini in range(tam):
                out.append(tuple((ini + j) % tam for j in range(s)))
        s *= 2
    return out


def grupos_do_mapa(variaveis, alvo, irrelevantes=(), forma="SOP"):
    """Todos os retângulos válidos do mapa (só células do alvo ou irrelevantes, ao menos uma do alvo)."""
    vs = _lista_vars(variaveis)
    L = layout_mapa(vs)
    nm, R, C = len(L["gray_mapa"]), len(L["gray_lin"]), len(L["gray_col"])
    pos_para_m = {}
    for m, (a, r, c) in celula_do_mintermo(vs).items():
        pos_para_m[(a, r, c)] = m
    ok = set(alvo) | set(irrelevantes)
    alvo = set(alvo)
    mapas = [(0,)] if nm == 1 else [(0,), (1,), (0, 1)]
    vistos = {}
    for ms in mapas:
        for rs in _intervalos(R):
            for cs in _intervalos(C):
                cels = frozenset(pos_para_m[(a, r, c)] for a in ms for r in rs for c in cs)
                if cels <= ok and cels & alvo and cels not in vistos:
                    vistos[cels] = Grupo(cels, vs, forma)
    return list(vistos.values())


def _ordem(g):
    return (-g.tamanho, min(g.celulas), g.cubo)


class Etapa:
    def __init__(self, numero, titulo, texto, passos, grupos=(), destaque=(), aula=""):
        self.numero = numero
        self.titulo = titulo
        self.texto = texto
        self.passos = passos
        self.grupos = grupos
        self.destaque = destaque
        self.aula = aula


class ResultadoKarnaugh:
    def __init__(self, vs, mins, dc, forma, saida=None):
        self.variaveis = vs
        self.saida = nome_saida(vs, saida)
        self.mintermos = sorted(mins)
        self.irrelevantes = sorted(dc)
        self.forma = forma
        N = 1 << len(vs)
        self.alvo = self.mintermos if forma == "SOP" else [m for m in range(N) if m not in mins and m not in dc]
        self._resolver()
        self._montar_etapas()

    # -------------------------------------------------------------- algoritmo
    def _resolver(self):
        vs, alvo, dc = self.variaveis, self.alvo, self.irrelevantes
        todos = grupos_do_mapa(vs, alvo, dc, self.forma)
        self.todos_grupos = todos
        primos = [g for g in todos if not any(g.celulas < h.celulas for h in todos)]
        self.primos = sorted(primos, key=_ordem)
        self.cobertores = {m: [g for g in self.primos if m in g.celulas] for m in alvo}
        ess, motivo = [], {}
        for m in alvo:
            cob = self.cobertores[m]
            if len(cob) == 1:
                g = cob[0]
                if g not in ess:
                    ess.append(g)
                motivo.setdefault(g, []).append(m)
        self.essenciais = sorted(ess, key=_ordem)
        self.motivo_essencial = motivo
        coberto = set().union(*[g.celulas for g in self.essenciais]) if self.essenciais else set()
        self.faltando = [m for m in alvo if m not in coberto]
        cand = [g for g in self.primos if g not in self.essenciais and g.celulas & set(self.faltando)]
        extra = []
        if self.faltando:
            melhor = None
            for k in range(1, len(cand) + 1):
                for comb in combinations(cand, k):
                    cob = set().union(*[g.celulas for g in comb])
                    if set(self.faltando) <= cob:
                        c = (k, sum(g.literais for g in comb), [_ordem(g) for g in comb])
                        if melhor is None or c < melhor[0]:
                            melhor = (c, comb)
                if melhor is not None:
                    break
            extra = sorted(melhor[1], key=_ordem)
        self.candidatos = cand
        self.extras = extra
        self.escolhidos = self.essenciais + extra
        from .quine import ordem_alfabetica
        ts = [g.termo for g in sorted(self.escolhidos, key=lambda g: ordem_alfabetica(g.cubo))]
        if self.forma == "SOP":
            self.expressao = Const(0) if not ts else (ts[0] if len(ts) == 1 else Or(*ts))
        else:
            self.expressao = Const(1) if not ts else (ts[0] if len(ts) == 1 else And(*ts))
        # conferência por tabela-verdade (irrelevantes livres)
        v = vetor(self.expressao, vs)
        self.linhas_conferidas = 0
        for m in range(1 << len(vs)):
            if m in dc:
                continue
            esperado = 1 if m in self.mintermos else 0
            assert ((v >> m) & 1) == esperado, f"Karnaugh errou no mintermo {m}"
            self.linhas_conferidas += 1

    @property
    def custo(self):
        return (len(self.escolhidos), sum(g.literais for g in self.escolhidos))

    def valores(self):
        return {m: (1 if m in self.mintermos else ("X" if m in self.irrelevantes else 0))
                for m in range(1 << len(self.variaveis))}

    # -------------------------------------------------------------- etapas
    def _montar_etapas(self):
        vs = self.variaveis
        L = layout_mapa(vs)
        sop = self.forma == "SOP"
        alvo_nome = "1" if sop else "0"
        E = []
        # 1. preencher
        gl = " ".join(L["gray_lin"])
        gc = " ".join(L["gray_col"])
        t = (f"O mapa tem uma célula para cada linha da tabela-verdade ({1 << len(vs)} células). "
             f"As linhas são {''.join(L['linhas'])} na ordem {gl} e as colunas são {''.join(L['colunas'])} na ordem "
             f"{gc}: é o **código Gray**, em que duas posições vizinhas diferem em um só bit. Por isso duas células "
             f"vizinhas (inclusive pelas bordas: a primeira coluna é vizinha da última) diferem numa só variável. "
             f"O número pequeno no canto de cada célula é o mintermo (a linha da tabela).")
        if L["mapa"]:
            t += (f" Com 5 variáveis são dois mapas, um para {L['mapa'][0]} = 0 e outro para {L['mapa'][0]} = 1; a "
                  f"célula na mesma posição nos dois mapas também é vizinha.")
        passos = [
            {"acao": "Ordenar linhas e colunas em código Gray", "antes": "ordem binária 00 01 10 11",
             "depois": "ordem Gray 00 01 11 10", "porque": "células vizinhas passam a diferir em uma só variável"},
            {"acao": "Colocar 1 nos mintermos", "antes": "", "depois": f"m = {self.mintermos}",
             "porque": "são as linhas da tabela em que a saída vale 1"},
        ]
        if self.irrelevantes:
            passos.append({"acao": "Colocar X nos irrelevantes", "antes": "", "depois": f"X = {self.irrelevantes}",
                           "porque": "nessas linhas a saída pode valer 0 ou 1; usamos o X só se ele ajudar a crescer um grupo"})
        passos.append({"acao": "Colocar 0 no resto", "antes": "", "depois": "células restantes = 0",
                       "porque": "a saída vale 0 nessas linhas"})
        E.append(Etapa(1, "Preencher o mapa", t, passos, aula="Aula 10 · o mapa e a vizinhança"))
        # 2. primos
        alvo_txt = "os 1" if sop else "os 0"
        t = (f"Um **grupo** é um retângulo de 1, 2, 4, 8 (ou 16) células, só com {alvo_txt} e X, que pode dar a volta "
             f"pelas bordas. Um **implicante primo** é um grupo que não cabe dentro de nenhum grupo maior. "
             f"Este mapa tem {_n(len(self.primos), 'implicante primo', 'implicantes primos')}:\n\n" +
             "\n".join(f"- {formatar(g.termo)}: {_n(g.tamanho, 'célula', 'células')}, {{{', '.join(map(str, sorted(g.celulas)))}}}"
                       for g in self.primos))
        if self.irrelevantes:
            t += "\n\nOs X entram num grupo só quando o deixam maior; um grupo só de X não serve para nada."
        passos = [{"acao": f"Grupo máximo {formatar(g.termo)}", "antes": f"células {sorted(g.celulas)}",
                   "depois": formatar(g.termo),
                   "porque": f"retângulo de {_n(g.tamanho, 'célula', 'células')} que não cresce mais sem pegar um "
                             f"{'0' if sop else '1'}"} for g in self.primos]
        E.append(Etapa(2, "Encontrar os implicantes primos", t, passos, grupos=self.primos,
                       aula="Aula 10 · agrupamentos e implicantes primos"))
        # 3. essenciais
        if self.essenciais:
            linhas = []
            for g in self.essenciais:
                ms = self.motivo_essencial[g]
                linhas.append(f"- {formatar(g.termo)} é essencial: "
                              + (f"a célula {ms[0]} só está" if len(ms) == 1 else
                                 f"as células {', '.join(map(str, ms))} só estão")
                              + " neste grupo (marcadas com círculo).")
            t = ("Um primo é **essencial** quando cobre alguma célula que nenhum outro primo cobre: sem ele, essa "
                 "célula ficaria de fora. Os essenciais entram com certeza.\n\n" + "\n".join(linhas))
            nao = [g for g in self.primos if g not in self.essenciais]
            if nao:
                t += "\n\nNão essenciais (cada célula deles também está noutro primo): " + \
                     ", ".join(formatar(g.termo) for g in nao) + "."
        else:
            t = ("Um primo é **essencial** quando cobre alguma célula que nenhum outro primo cobre. Aqui **nenhum** "
                 "primo é essencial: toda célula está em pelo menos dois primos (é um mapa \"cíclico\"). "
                 "A escolha toda fica para a próxima etapa.")
        passos = [{"acao": f"{formatar(g.termo)} é essencial",
                   "antes": ("célula " if len(self.motivo_essencial[g]) == 1 else "células ")
                            + ", ".join(map(str, self.motivo_essencial[g])),
                   "depois": f"{formatar(g.termo)} entra",
                   "porque": "é o único grupo que cobre " + ("essa célula" if len(self.motivo_essencial[g]) == 1
                                                             else "essas células")} for g in self.essenciais]
        if not passos:
            passos = [{"acao": "Nenhum essencial", "antes": "", "depois": "",
                       "porque": "toda célula do alvo está em dois ou mais primos"}]
        dest = [m for g in self.essenciais for m in self.motivo_essencial[g]]
        E.append(Etapa(3, "Marcar os essenciais", t, passos, grupos=self.essenciais, destaque=dest,
                       aula="Aula 10 · implicantes primos essenciais"))
        # 4. completar
        if not self.faltando:
            t = (f"Os essenciais já cobrem todos {alvo_txt}: não é preciso mais nenhum grupo. Os outros primos "
                 f"seriam redundantes (cobririam células já cobertas).")
            passos = [{"acao": "Conferir a cobertura", "antes": "", "depois": "tudo coberto pelos essenciais",
                       "porque": "nenhuma célula do alvo ficou de fora"}]
        else:
            t = ("Depois dos essenciais ainda " + (f"falta a célula {self.faltando[0]}" if len(self.faltando) == 1
                                                    else f"faltam as células {', '.join(map(str, self.faltando))}")
                 + ". "
                 f"Candidatos (primos não essenciais que cobrem alguma delas): "
                 f"{', '.join(formatar(g.termo) for g in self.candidatos)}. "
                 f"Escolhemos o menor conjunto (menos grupos; no empate, grupos maiores = menos literais): "
                 f"**{', '.join(formatar(g.termo) for g in self.extras)}**.")
            passos = [{"acao": f"Acrescentar {formatar(g.termo)}",
                       "antes": f"faltavam {self.faltando}",
                       "depois": f"cobre {sorted(set(g.celulas) & set(self.faltando))}",
                       "porque": "a menor escolha que cobre o que faltou"} for g in self.extras]
        E.append(Etapa(4, "Completar a cobertura mínima", t, passos, grupos=self.escolhidos,
                       destaque=self.faltando, aula="Aula 10 · cobertura mínima"))
        # 5. ler
        linhas = []
        for g in self.escolhidos:
            linhas.append(f"- {formatar(g.termo)}: {g.leitura()}.")
        regra = ("No grupo, a variável que **muda** sai; a que **fica** entra: sem complemento se fica 1, com "
                 "complemento se fica 0. O termo é um produto (E)." if sop else
                 "Agrupando zeros, cada grupo vira uma **soma** (OU): a variável que fica 0 entra sem complemento, a "
                 "que fica 1 entra complementada (é o De Morgan do grupo de zeros).")
        t = regra + "\n\n" + "\n".join(linhas)
        passos = [{"acao": f"Ler o grupo {sorted(g.celulas)}", "antes": g.cubo, "depois": formatar(g.termo),
                   "porque": g.leitura()} for g in self.escolhidos]
        E.append(Etapa(5, "Ler cada grupo como termo", t, passos, grupos=self.escolhidos,
                       aula="Aula 10 · do grupo ao termo"))
        # 6. final
        n = len(vs)
        t = (f"**{self.saida}({', '.join(vs)}) = {formatar(self.expressao)}**  ({_n(self.custo[0], 'termo', 'termos')}, "
             f"{_n(self.custo[1], 'literal', 'literais')}). Conferida por tabela-verdade: vale o mesmo que a função dada nas {self.linhas_conferidas} "
             f"linhas especificadas" + (f" (nas {len(self.irrelevantes)} irrelevantes ela vale o que for mais simples)."
                                        if self.irrelevantes else f" (todas as {1 << n})."))
        passos = [{"acao": "Somar os termos" if sop else "Multiplicar as somas", "antes": "",
                   "depois": formatar(self.expressao),
                   "porque": f"conferida por tabela-verdade nas {self.linhas_conferidas} linhas especificadas"}]
        E.append(Etapa(6, "Expressão final, conferida", t, passos, grupos=self.escolhidos,
                       aula="Aula 10 · conferir por tabela-verdade" if sop else "Aula 11 · POS pelo mapa"))
        self.etapas = E

    # -------------------------------------------------------------- exibição
    def figura(self, k):
        et = self.etapas[k - 1]
        grupos = [{"celulas": g.celulas, "rotulo": formatar(g.termo),
                   "tracejado": (k == 4 and g in self.extras)}
                  for g in et.grupos]
        titulo = f"Passo {k}: {et.titulo}"
        return mapa_karnaugh(self.variaveis, self.valores(), grupos=grupos, destaque=et.destaque, titulo=titulo)

    def mostrar_etapa(self, k, ia=None):
        et = self.etapas[k - 1]
        mostrar_md(f"### Passo {k}: {et.titulo}\n*{et.aula}*\n\n{et.texto}")
        exibir(self.figura(k))
        if ia is not False:
            explicar(f"Mapa de Karnaugh, passo {k}: {et.titulo}", et.passos,
                     contexto=f"Função de {len(self.variaveis)} variáveis ({', '.join(self.variaveis)}), "
                              f"forma {self.forma}.", usar_ia=ia)

    def mostrar(self, ia=None):
        for k in range(1, len(self.etapas) + 1):
            self.mostrar_etapa(k, ia=ia)

    def __repr__(self):
        return f"Karnaugh({self.forma}): {self.saida} = {formatar(self.expressao)}"


def _entrada(variaveis, mintermos, irrelevantes, expressao, tabela):
    from .tabela import Tabela, de_coluna
    if expressao is not None:
        e = como_expr(expressao)
        vs = _lista_vars(variaveis, e) if variaveis is not None else _vars_de(e)
        v = vetor(e, vs)
        mins = [i for i in range(1 << len(vs)) if (v >> i) & 1]
        return vs, mins, sorted(set(irrelevantes) - set(mins))
    if tabela is not None:
        if not isinstance(tabela, Tabela):
            if variaveis is None:
                raise ValueError("com a coluna da tabela, informe variaveis=\"ABC\"")
            tabela = de_coluna(variaveis, tabela)
        return tabela.variaveis, tabela.mintermos(), tabela.irrelevantes()
    if variaveis is None or mintermos is None:
        raise ValueError("informe variaveis e mintermos, ou expressao=..., ou tabela=...")
    vs = _lista_vars(variaveis)
    mins = sorted(set(int(m) for m in mintermos))
    dc = sorted(set(int(m) for m in irrelevantes) - set(mins))
    N = 1 << len(vs)
    for m in mins + dc:
        if not 0 <= m < N:
            raise ValueError(f"o mintermo {m} não existe com {len(vs)} variáveis (vai de 0 a {N - 1})")
    return vs, mins, dc


def karnaugh(variaveis=None, mintermos=None, irrelevantes=(), expressao=None, tabela=None, forma="SOP", saida=None):
    vs, mins, dc = _entrada(variaveis, mintermos, irrelevantes, expressao, tabela)
    if not 2 <= len(vs) <= 5:
        raise ValueError("o mapa de Karnaugh aqui vai de 2 a 5 variáveis")
    return ResultadoKarnaugh(vs, mins, dc, "POS" if str(forma).upper() == "POS" else "SOP", saida)


def minimizar(variaveis, mintermos, irrelevantes=(), forma="SOP"):
    return karnaugh(variaveis, mintermos, irrelevantes, forma=forma).expressao


def conferir_mapa(resposta, variaveis=None, mintermos=None, irrelevantes=(), forma="SOP", expressao=None,
                  tabela=None, mostrar=True):
    """Confere a resposta do aluno grupo a grupo (função, grupos válidos, primos, cobertura mínima)."""
    from .tabela import conferir, Conferencia
    from .expr import Or as _Or, And as _And
    vs, mins, dc = _entrada(variaveis, mintermos, irrelevantes, expressao, tabela)
    res = karnaugh(vs, mins, dc, forma=forma)
    r = como_expr(resposta)
    base = conferir(r, mins, variaveis=vs, irrelevantes=dc, mostrar=False)
    sop = res.forma == "SOP"
    termos = list(r.filhos) if isinstance(r, (_Or if sop else _And)) else [r]
    grupos_aluno, problemas = [], []
    validos = {g.celulas: g for g in grupos_do_mapa(vs, res.alvo, dc, res.forma)}
    for t in termos:
        ms = [i for i in range(1 << len(vs)) if ((vetor(t, vs) >> i) & 1) == (1 if sop else 0)]
        g = Grupo(ms, vs, res.forma) if ms else None
        if g is None:
            problemas.append(f"o termo {formatar(t)} não corresponde a nenhuma célula")
            continue
        grupos_aluno.append((t, g))
        if g.celulas not in validos:
            ruins = sorted(m for m in g.celulas if m not in set(res.alvo) | set(dc))
            problemas.append(f"o termo {formatar(t)} cobre "
                             + (f"a célula {ruins[0]}, que vale" if len(ruins) == 1 else
                                f"as células {', '.join(map(str, ruins))}, que valem")
                             + f" {'0' if sop else '1'}: esse grupo não pode existir")
        elif not any(g.celulas == p.celulas for p in res.primos):
            maior = [p for p in res.primos if g.celulas < p.celulas]
            problemas.append(f"o grupo de {formatar(t)} não é máximo: cabe dentro de {formatar(maior[0].termo)} "
                             f"(um grupo maior dá um termo com menos literais)")
    if base.certo:
        faltam_ess = [g for g in res.essenciais if all(g.celulas != ga.celulas for _, ga in grupos_aluno)]
        if len(termos) > res.custo[0]:
            problemas.append(f"há grupos demais: a cobertura mínima usa {_n(res.custo[0], 'grupo', 'grupos')}, você usou {len(termos)}")
        for g in faltam_ess:
            problemas.append(f"faltou o essencial {formatar(g.termo)} (a célula {res.motivo_essencial[g][0]} só cabe nele)")
    else:
        cobertas = set().union(*[g.celulas for _, g in grupos_aluno]) if grupos_aluno else set()
        descobertas = [m for m in res.alvo if m not in cobertas]
        if descobertas:
            problemas.append((f"ficou sem grupo a célula {descobertas[0]}" if len(descobertas) == 1 else
                              f"ficaram sem grupo as células {', '.join(map(str, descobertas))}"))
    from .explica import mostrar_html
    certo = base.certo and not problemas
    msg = base.mensagem
    if problemas:
        msg += ((" A função está certa, mas esta ainda não é a expressão mais simples. Grupo a grupo: "
                 if base.certo else " Grupo a grupo: ") + "; ".join(problemas) + ".")
    elif certo:
        msg += (f" E é mínima: {_n(res.custo[0], 'grupo', 'grupos')}, {_n(res.custo[1], 'literal', 'literais')}, "
                f"como a do programa.")
    c = Conferencia(certo, msg, base.linhas_erradas)
    if mostrar:
        cor = "#0a7a2f" if certo else "#b00020"
        mostrar_html(f"<div style='border-left:5px solid {cor};padding:6px 10px;background:#fafafa;color:#1b1b1b'>"
                     f"<b style='color:{cor}'>{'✔ Certo' if certo else '✘ Ainda não'}.</b> {msg}</div>",
                     ("Certo. " if certo else "Ainda não. ") + msg)
        cobertas = set().union(*[g.celulas for _, g in grupos_aluno]) if grupos_aluno else set()
        faltou = [p for p in res.escolhidos
                  if (set(p.celulas) & set(res.alvo)) - cobertas and all(p.celulas != g.celulas for _, g in grupos_aluno)]
        from .painel import CORES_GRUPO, LARANJA_FIG
        # grupos do aluno na paleta sem verde, vermelho e laranja; o que falta e as células erradas em laranja,
        # com forma (tracejado, círculo): nada de vermelho sobre o 1 verde
        desenho_grupos = [{"celulas": g.celulas, "rotulo": formatar(t), "cor": CORES_GRUPO[i % len(CORES_GRUPO)]}
                          for i, (t, g) in enumerate(grupos_aluno)]
        desenho_grupos += [{"celulas": p.celulas, "rotulo": "faltou um grupo aqui", "cor": LARANJA_FIG, "tracejado": True}
                           for p in faltou]
        fig = mapa_karnaugh(vs, res.valores(), grupos=desenho_grupos,
                            destaque=base.linhas_erradas, cor_destaque=LARANJA_FIG,
                            titulo="Os seus grupos (círculo laranja: célula em que a sua expressão erra)")
        exibir(fig)
    return c
