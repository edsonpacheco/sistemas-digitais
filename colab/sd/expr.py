"""sd.expr: expressões booleanas (parser, árvore, avaliação e impressão).

Notação aceita pelo parser (variáveis de UMA letra; maiúscula e minúscula são variáveis diferentes):
    complemento   A'   ~A   !A   ¬A        (o ~ vale só para a letra ou o parêntese seguinte)
    E (AND)       AB   A·B  A*B  A.B  A&B
    OU (OR)       A+B  A|B
    OU-exclusivo  A^B  A⊕B
    constantes    0  1      parênteses ( )
Precedência (da mais forte para a mais fraca): complemento, E, OU-exclusivo, OU.

Convenção de índice: a PRIMEIRA variável é o bit mais significativo. Com variáveis A, B, C,
o mintermo 5 = 101 é A=1, B=0, C=1.

Funções públicas (as usadas pelos outros módulos e notebooks):
    parse(texto) -> Expr                      lê uma expressão
    como_expr(x) -> Expr                      aceita Expr ou str
    variaveis(e) -> list[str]                 em ordem alfabética
    avaliar(e, valores: dict) -> int          valores = {"A": 1, "B": 0, ...}
    vetor(e, variaveis) -> int                tabela-verdade como inteiro (bit i = saída no mintermo i)
    mintermos(e, variaveis=None) -> list[int]
    literais(e) -> int                        quantas letras aparecem (A'B + A conta 3)
    formatar(e) -> str                        o mesmo que str(e)
    latex(e) -> str                           com \\overline, para os slides
    termo(indices_ou_cubo, variaveis) -> Expr  ex.: termo("1-0", "ABC") = AC'
    portas(e) -> dict                         contagem de portas para desenhar/estimar custo
    de_circuito(ligacoes, saida) -> (Expr, passos)   circuito (lista de portas) -> expressão
    ler_ligacoes(texto) -> dict                 "S1 = AND(A, B); Y = OR(S1, C)" -> dict para de_circuito
    Nomes de exibição (variáveis de mais de uma letra, como T3 T2 T1 T0): o motor trabalha com letras e só a
    EXIBIÇÃO usa os nomes da aula, trocando por símbolo (a Var), nunca por caractere:
    nomes_de_exibicao({"A": "T3", ...})  contexto (with): formatar, tabelas, mapas e circuitos mostram os nomes
    nome_de(letra) -> str                o nome de exibição da letra (ou a própria letra)
    traduzir_nomes("T3 T2 T1 T0") -> (["A", "B", "C", "D"], {"A": "T3", ...})   ("ABCD" -> (letras, {}))
    traduzir_texto("T3T2 + T1'", nomes) -> "AB + C'"   (expressão ou resposta digitada com os nomes da aula)
    nome_saida(variaveis, preferido=None) -> str   nome da saída que NÃO colide com nenhuma entrada:
                                                o preferido (se livre), senão F, S, Y, Z, W, ... (nunca "F = F' + AT")
Construtores: Var("A"), Const(0|1), Not(x), And(x, y, ...), Or(...), Xor(...), Nand(...), Nor(...).
Também valem os operadores do Python: A & B, A | B, ~A, A ^ B.
"""
from __future__ import annotations

import re

__all__ = [
    "Expr", "Var", "Const", "Not", "And", "Or", "Xor", "Nand", "Nor", "ErroDeSintaxe",
    "parse", "como_expr", "variaveis", "avaliar", "vetor", "mintermos", "literais", "formatar",
    "latex", "termo", "termo_soma", "achatar", "copia", "eh_literal", "eh_sop", "eh_pos", "portas",
    "de_circuito", "ler_ligacoes", "nome_saida", "no_em", "caminhos", "nomes_de_exibicao", "nome_de",
    "traduzir_nomes", "traduzir_texto",
]


# ----------------------------------------------------------------------------------------------
# Árvore
# ----------------------------------------------------------------------------------------------
class Expr:
    """Nó de uma expressão booleana. Imutável; igualdade é estrutural (mesma árvore)."""
    __slots__ = ()
    op = "?"

    @property
    def filhos(self) -> tuple:
        return ()

    def chave(self):
        return (self.op,) + tuple(f.chave() for f in self.filhos)

    def __eq__(self, outro):
        return isinstance(outro, Expr) and self.chave() == outro.chave()

    def __hash__(self):
        return hash(self.chave())

    def __str__(self):
        return formatar(self)

    def __repr__(self):
        return f"Expr({formatar(self)!r})"

    def _repr_html_(self):
        return f"<code style='font-size:1.15em'>{formatar(self)}</code>"

    # operadores do Python, para montar expressões em código
    def __and__(self, o):
        return And(self, como_expr(o))

    def __rand__(self, o):
        return And(como_expr(o), self)

    def __or__(self, o):
        return Or(self, como_expr(o))

    def __ror__(self, o):
        return Or(como_expr(o), self)

    def __xor__(self, o):
        return Xor(self, como_expr(o))

    def __invert__(self):
        return Not(self)


class Var(Expr):
    __slots__ = ("nome",)
    op = "var"

    def __init__(self, nome: str):
        object.__setattr__(self, "nome", nome)

    def chave(self):
        return ("var", self.nome)


class Const(Expr):
    __slots__ = ("valor",)
    op = "const"

    def __init__(self, valor: int):
        object.__setattr__(self, "valor", 1 if valor else 0)

    def chave(self):
        return ("const", self.valor)


class Not(Expr):
    __slots__ = ("x",)
    op = "not"

    def __init__(self, x: Expr):
        object.__setattr__(self, "x", x)

    @property
    def filhos(self):
        return (self.x,)


class _NAria(Expr):
    __slots__ = ("_f",)

    def __init__(self, *filhos):
        if len(filhos) == 1 and isinstance(filhos[0], (list, tuple)):
            filhos = tuple(filhos[0])
        object.__setattr__(self, "_f", tuple(filhos))

    @property
    def filhos(self):
        return self._f


class And(_NAria):
    __slots__ = ()
    op = "and"


class Or(_NAria):
    __slots__ = ()
    op = "or"


class Xor(_NAria):
    __slots__ = ()
    op = "xor"


class Nand(_NAria):
    __slots__ = ()
    op = "nand"


class Nor(_NAria):
    __slots__ = ()
    op = "nor"


def _refazer(e: Expr, filhos) -> Expr:
    """Mesmo tipo de nó com outros filhos."""
    if isinstance(e, Not):
        return Not(filhos[0])
    return type(e)(*filhos)


# ----------------------------------------------------------------------------------------------
# Parser
# ----------------------------------------------------------------------------------------------
class ErroDeSintaxe(ValueError):
    """Erro de digitação na expressão, com a posição marcada."""

    def __init__(self, texto, pos, msg):
        marca = " " * pos + "^"
        super().__init__(f"{msg}\n    {texto}\n    {marca}")
        self.pos = pos


_NEG_PREFIXO = "~!¬"
_NEG_POSFIXO = "'’′´`"
_E = "·*.&∧⋅"
_OU = "+|∨"
_XOU = "^⊕"


def parse(texto: str) -> Expr:
    """Lê a expressão digitada e devolve a árvore. Ex.: parse("A'B + (C ⊕ D)")."""
    if isinstance(texto, Expr):
        return texto
    if not isinstance(texto, str):
        raise TypeError("a expressão deve ser um texto, ex.: \"A'B + C\"")
    toks = [(i, c) for i, c in enumerate(texto) if not c.isspace()]
    if not toks:
        raise ErroDeSintaxe(texto, 0, "Expressão vazia.")
    pos = [0]

    def olhar():
        return toks[pos[0]][1] if pos[0] < len(toks) else None

    def onde():
        return toks[pos[0]][0] if pos[0] < len(toks) else len(texto)

    def comer():
        c = toks[pos[0]][1]
        pos[0] += 1
        return c

    def inicia_fator(c):
        return c is not None and (c.isalpha() or c in "01(" or c in _NEG_PREFIXO)

    def p_ou():
        termos = [p_xou()]
        while olhar() is not None and olhar() in _OU:
            comer()
            termos.append(p_xou())
        return termos[0] if len(termos) == 1 else Or(*termos)

    def p_xou():
        termos = [p_e()]
        while olhar() is not None and olhar() in _XOU:
            comer()
            termos.append(p_e())
        return termos[0] if len(termos) == 1 else Xor(*termos)

    def p_e():
        fatores = [p_unario()]
        while True:
            c = olhar()
            if c is not None and c in _E:
                comer()
                fatores.append(p_unario())
            elif inicia_fator(c):
                fatores.append(p_unario())
            else:
                break
        return fatores[0] if len(fatores) == 1 else And(*fatores)

    def p_unario():
        c = olhar()
        if c is not None and c in _NEG_PREFIXO:
            comer()
            return Not(p_unario())
        return p_primario()

    def p_primario():
        c = olhar()
        if c is None:
            raise ErroDeSintaxe(texto, onde(), "A expressão terminou antes da hora (faltou uma letra ou um parêntese?).")
        if c.isalpha():
            comer()
            no = Var(c)
        elif c in "01":
            comer()
            no = Const(int(c))
        elif c == "(":
            abre = onde()
            comer()
            no = p_ou()
            if olhar() != ")":
                raise ErroDeSintaxe(texto, abre, "Este parêntese foi aberto e não foi fechado.")
            comer()
        elif c == ")":
            raise ErroDeSintaxe(texto, onde(), "Parêntese fechado sem ter sido aberto (ou parêntese vazio).")
        elif c.isdigit():
            raise ErroDeSintaxe(texto, onde(), f"O número {c} não cabe numa expressão lógica: as constantes são só 0 e 1.")
        else:
            raise ErroDeSintaxe(texto, onde(), f"Símbolo '{c}' inesperado aqui.")
        while olhar() is not None and olhar() in _NEG_POSFIXO:
            comer()
            no = Not(no)
        return no

    e = p_ou()
    if pos[0] < len(toks):
        c = olhar()
        if c == ")":
            raise ErroDeSintaxe(texto, onde(), "Parêntese fechado sem ter sido aberto.")
        raise ErroDeSintaxe(texto, onde(), f"Não entendi a partir daqui ('{c}'): falta um operador?")
    return e


def como_expr(x) -> Expr:
    """Aceita uma Expr, um texto (que é lido com parse) ou 0/1."""
    if isinstance(x, Expr):
        return x
    if isinstance(x, bool) or isinstance(x, int):
        return Const(int(x))
    return parse(x)


# ----------------------------------------------------------------------------------------------
# Consultas
# ----------------------------------------------------------------------------------------------
def variaveis(e) -> list:
    e = como_expr(e)
    vs = set()

    def rec(n):
        if isinstance(n, Var):
            vs.add(n.nome)
        for f in n.filhos:
            rec(f)
    rec(e)
    return sorted(vs, key=lambda v: (v.upper(), v))


def _lista_vars(vs, e=None):
    if vs is None:
        return variaveis(e)
    if isinstance(vs, str):
        vs = [v for v in vs.replace(",", " ").split()] if (" " in vs or "," in vs) else list(vs)
    return list(vs)


def avaliar(e, valores: dict) -> int:
    """Valor (0 ou 1) da expressão para as entradas dadas."""
    e = como_expr(e)
    if isinstance(e, Var):
        if e.nome not in valores:
            raise KeyError(f"falta o valor da variável {e.nome}")
        return 1 if valores[e.nome] else 0
    if isinstance(e, Const):
        return e.valor
    if isinstance(e, Not):
        return 1 - avaliar(e.x, valores)
    v = [avaliar(f, valores) for f in e.filhos]
    if isinstance(e, And):
        return int(all(v))
    if isinstance(e, Or):
        return int(any(v))
    if isinstance(e, Xor):
        return sum(v) % 2
    if isinstance(e, Nand):
        return 1 - int(all(v))
    if isinstance(e, Nor):
        return 1 - int(any(v))
    raise TypeError(e)


def vetor(e, vs=None) -> int:
    """Tabela-verdade compacta: inteiro cujo bit i é a saída no mintermo i (rápido)."""
    e = como_expr(e)
    vs = _lista_vars(vs, e)
    n = len(vs)
    N = 1 << n
    cheio = (1 << N) - 1
    masc = {}
    for k, v in enumerate(vs):
        bit = n - 1 - k
        m = 0
        for i in range(N):
            if (i >> bit) & 1:
                m |= 1 << i
        masc[v] = m

    def rec(x):
        if isinstance(x, Var):
            if x.nome not in masc:
                raise KeyError(f"a variável {x.nome} não está na lista {vs}")
            return masc[x.nome]
        if isinstance(x, Const):
            return cheio if x.valor else 0
        if isinstance(x, Not):
            return cheio & ~rec(x.x)
        vals = [rec(f) for f in x.filhos]
        if isinstance(x, (And, Nand)):
            r = cheio
            for v in vals:
                r &= v
        elif isinstance(x, (Or, Nor)):
            r = 0
            for v in vals:
                r |= v
        else:
            r = 0
            for v in vals:
                r ^= v
        if isinstance(x, (Nand, Nor)):
            r = cheio & ~r
        return r
    return rec(e)


def mintermos(e, vs=None) -> list:
    e = como_expr(e)
    vs = _lista_vars(vs, e)
    v = vetor(e, vs)
    return [i for i in range(1 << len(vs)) if (v >> i) & 1]


def literais(e) -> int:
    """Número de letras (com ou sem complemento) escritas na expressão."""
    e = como_expr(e)
    if isinstance(e, Var):
        return 1
    return sum(literais(f) for f in e.filhos)


def eh_literal(e) -> bool:
    return isinstance(e, Var) or (isinstance(e, Not) and isinstance(e.x, Var))


def eh_sop(e) -> bool:
    """Soma de produtos: OU de E's de literais (também um literal, um produto ou uma constante)."""
    e = como_expr(e)
    if isinstance(e, Const) or eh_literal(e):
        return True

    def produto(t):
        return eh_literal(t) or (isinstance(t, And) and all(eh_literal(f) for f in t.filhos))
    if isinstance(e, And):
        return produto(e)
    if isinstance(e, Or):
        return all(produto(t) for t in e.filhos)
    return False


def eh_pos(e) -> bool:
    """Produto de somas: E de OU's de literais."""
    e = como_expr(e)
    if isinstance(e, Const) or eh_literal(e):
        return True

    def soma(t):
        return eh_literal(t) or (isinstance(t, Or) and all(eh_literal(f) for f in t.filhos))
    if isinstance(e, Or):
        return soma(e)
    if isinstance(e, And):
        return all(soma(t) for t in e.filhos)
    return False


# ----------------------------------------------------------------------------------------------
# Impressão
# ----------------------------------------------------------------------------------------------
_PREC = {"or": 1, "xor": 2, "and": 3, "nand": 4, "nor": 4, "not": 5, "var": 6, "const": 6}


def formatar(e, marcas=None, abre="⟦", fecha="⟧") -> str:
    """Escreve a expressão como no quadro: A'B + C(D + E)'.

    marcas: conjunto de caminhos (tuplas de índices) cujos nós saem entre abre/fecha
    (é assim que o simplificador destaca a parte afetada por um teorema).
    """
    e = como_expr(e)
    marcas = set(marcas or ())

    def rec(n, cam):
        s = _fmt(n, cam)
        if cam in marcas:
            return abre + s + fecha
        return s

    def filho(n, cam, prec_pai):
        if _PREC[n.op] < prec_pai:
            s = "(" + _fmt(n, cam) + ")"
            return abre + s + fecha if cam in marcas else s
        return rec(n, cam)

    def _fmt(n, cam):
        if isinstance(n, Var):
            return nome_de(n.nome)
        if isinstance(n, Const):
            return str(n.valor)
        if isinstance(n, Not):
            x = n.x
            s = rec(x, cam + (0,))
            if isinstance(x, (Var, Const, Not)):
                return s + "'"
            return "(" + s + ")'"
        if isinstance(n, (Nand, Nor)):
            interno = And(*n.filhos) if isinstance(n, Nand) else Or(*n.filhos)
            partes = [filho(f, cam + (i,), _PREC[interno.op] + (0 if isinstance(n, Nor) else 1))
                      for i, f in enumerate(n.filhos)]
            sep = "·" if isinstance(n, Nand) else " + "
            return "(" + sep.join(partes) + ")'"
        partes = [filho(f, cam + (i,), _PREC[n.op] + (1 if n.op == "and" else 0)) for i, f in enumerate(n.filhos)]
        if isinstance(n, Or):
            return " + ".join(partes)
        if isinstance(n, Xor):
            return " ⊕ ".join(partes)
        # E: justaposição, com "·" quando houver constante (A·1) para não confundir
        usa_ponto = any(isinstance(f, Const) or (isinstance(f, Not) and isinstance(f.x, Const)) for f in n.filhos) \
            or any(len(nome_de(v)) > 1 for v in variaveis(n))   # T3·T2: com nomes longos, o ponto separa
        return ("·" if usa_ponto else "").join(partes)

    return rec(e, ())


def latex(e) -> str:
    """Versão LaTeX: complemento com \\overline, OU com +, XOR com \\oplus."""
    e = como_expr(e)

    def rec(n, prec_pai=0):
        if isinstance(n, Var):
            s = n.nome
        elif isinstance(n, Const):
            s = str(n.valor)
        elif isinstance(n, Not):
            return r"\overline{" + rec(n.x, 0) + "}"
        elif isinstance(n, (Nand, Nor)):
            interno = And(*n.filhos) if isinstance(n, Nand) else Or(*n.filhos)
            return r"\overline{" + rec(interno, 0) + "}"
        elif isinstance(n, Or):
            s = " + ".join(rec(f, 1) for f in n.filhos)
        elif isinstance(n, Xor):
            s = r" \oplus ".join(rec(f, 2) for f in n.filhos)
        else:
            sep = r"\cdot " if any(isinstance(f, Const) for f in n.filhos) else " "
            s = sep.join(rec(f, 4) for f in n.filhos)
        if _PREC[n.op] < prec_pai:
            return r"\left(" + s + r"\right)"
        return s
    return rec(e)


# ----------------------------------------------------------------------------------------------
# Montagem
# ----------------------------------------------------------------------------------------------
def termo(cubo, vs) -> Expr:
    """Produto (termo E) de um cubo: termo("1-0", "ABC") = AC'. Aceita também um mintermo inteiro."""
    vs = _lista_vars(vs)
    if isinstance(cubo, int):
        cubo = format(cubo, f"0{len(vs)}b")
    lits = []
    for v, b in zip(vs, cubo):
        if b == "1":
            lits.append(Var(v))
        elif b == "0":
            lits.append(Not(Var(v)))
    if not lits:
        return Const(1)
    return lits[0] if len(lits) == 1 else And(*lits)


def termo_soma(cubo, vs) -> Expr:
    """Soma (termo OU) que vale 0 no cubo: termo_soma("1-0", "ABC") = A' + C. Aceita maxtermo inteiro."""
    vs = _lista_vars(vs)
    if isinstance(cubo, int):
        cubo = format(cubo, f"0{len(vs)}b")
    lits = []
    for v, b in zip(vs, cubo):
        if b == "0":
            lits.append(Var(v))
        elif b == "1":
            lits.append(Not(Var(v)))
    if not lits:
        return Const(0)
    return lits[0] if len(lits) == 1 else Or(*lits)


def achatar(e: Expr) -> Expr:
    """Associativa: A(BC) vira ABC e A+(B+C) vira A+B+C; E/OU de um só filho vira o filho.
    Preserva a identidade dos nós que não mudam (importante para o destaque dos passos)."""
    if isinstance(e, (Var, Const)):
        return e
    novos = [achatar(f) for f in e.filhos]
    if isinstance(e, (And, Or)):
        planos = []
        for f in novos:
            if type(f) is type(e):
                planos.extend(f.filhos)
            else:
                planos.append(f)
        if len(planos) == 1:
            return planos[0]
        if len(planos) == len(e.filhos) and all(a is b for a, b in zip(planos, e.filhos)):
            return e
        return type(e)(*planos)
    if all(a is b for a, b in zip(novos, e.filhos)):
        return e
    return _refazer(e, novos)


def copia(e: Expr) -> Expr:
    """Cópia nova (objetos novos) da árvore."""
    if isinstance(e, Var):
        return Var(e.nome)
    if isinstance(e, Const):
        return Const(e.valor)
    return _refazer(e, [copia(f) for f in e.filhos])


def no_em(e: Expr, caminho) -> Expr:
    for i in caminho:
        e = e.filhos[i]
    return e


def caminhos(e: Expr, ids: set, cam=()):
    """Caminhos dos nós (mais altos) cujo id() está em ids."""
    if id(e) in ids:
        return [cam]
    out = []
    for i, f in enumerate(e.filhos):
        out.extend(caminhos(f, ids, cam + (i,)))
    return out


# ----------------------------------------------------------------------------------------------
# Portas e circuitos
# ----------------------------------------------------------------------------------------------
def portas(e, complementos_disponiveis=False) -> dict:
    """Conta as portas para implementar a expressão como está escrita (cada operador = uma porta; subexpressões
    idênticas são o mesmo fio, então a porta que as produz conta uma vez).

    Devolve {"NOT": n, "AND2": n, "AND3": n, ..., "total": n, "entradas": soma das entradas}.
    Com complementos_disponiveis=True, A' na entrada não conta como inversor.
    """
    e = como_expr(e)
    cont = {}
    vistos = set()  # a mesma subexpressão é um fio só: a porta que a produz conta uma vez (ex.: um inversor de M)

    def soma(nome):
        cont[nome] = cont.get(nome, 0) + 1

    def rec(n):
        if isinstance(n, (Var, Const)):
            return
        k = n.chave()
        if k in vistos:
            return
        vistos.add(k)
        if isinstance(n, Not):
            if not (complementos_disponiveis and isinstance(n.x, Var)):
                soma("NOT")
            rec(n.x)
            return
        nome = {"and": "AND", "or": "OR", "xor": "XOR", "nand": "NAND", "nor": "NOR"}[n.op]
        soma(f"{nome}{len(n.filhos)}")
        if isinstance(n, (Nand, Nor)) and all(f == n.filhos[0] for f in n.filhos):
            rec(n.filhos[0])  # entradas ligadas juntas: o que vem antes é um circuito só
            return
        for f in n.filhos:
            rec(f)
    rec(e)
    total = sum(cont.values())
    entradas = sum((int(k[-1]) if k[-1].isdigit() else 1) * v for k, v in cont.items())
    out = dict(sorted(cont.items()))
    out["total"] = total
    out["entradas"] = entradas
    return out


def de_circuito(ligacoes, saida="Y"):
    """Do circuito para a expressão, porta a porta.

    ligacoes: dict {nome_do_fio: (PORTA, entrada1, entrada2, ...)}, PORTA em AND, OR, NOT, NAND, NOR, XOR,
    XNOR, BUF; entradas são variáveis de uma letra ou nomes de outros fios. Ex.:
        {"S1": ("AND", "A", "B"), "S2": ("NOT", "C"), "Y": ("OR", "S1", "S2")}
    Devolve (expressão da saída, passos), em que cada passo diz o que sai de cada porta.
    """
    feitos = {}
    passos = []
    ops = {"AND": And, "OR": Or, "XOR": Xor, "NAND": Nand, "NOR": Nor}

    def rec(nome, pilha=()):
        if nome in feitos:
            return feitos[nome]
        if nome not in ligacoes:
            if len(nome) == 1 and nome.isalpha():
                return Var(nome)
            raise KeyError(f"o fio '{nome}' não é entrada (uma letra) nem saída de nenhuma porta")
        if nome in pilha:
            raise ValueError(f"o fio '{nome}' depende dele mesmo: isso é realimentação (circuito sequencial)")
        porta, *ent = ligacoes[nome]
        porta = porta.upper()
        xs = [rec(x, pilha + (nome,)) for x in ent]
        if porta == "NOT":
            e = Not(xs[0])
        elif porta == "BUF":
            e = xs[0]
        elif porta == "XNOR":
            e = Not(Xor(*xs))
        elif porta in ops:
            if porta in ("NAND", "NOR"):
                e = Not(And(*xs) if porta == "NAND" else Or(*xs))
            else:
                e = ops[porta](*xs)
        else:
            raise ValueError(f"porta desconhecida: {porta}")
        feitos[nome] = e
        passos.append({
            "acao": f"Saída da porta {porta} ({nome})",
            "antes": f"{porta}(" + ", ".join(ent) + ")",
            "depois": f"{nome} = {formatar(e)}",
            "porque": f"a porta {porta} recebe " + ", ".join(a if a == formatar(x) else f"{a} = {formatar(x)}"
                                                          for a, x in zip(ent, xs)),
        })
        return e

    return rec(saida), passos


def ler_ligacoes(texto):
    """Lê o circuito escrito porta a porta: "S1 = AND(A, B); S2 = NOT(C); Y = OR(S1, S2)" (ou uma por linha)."""
    import re
    out = {}
    partes = [p.strip() for p in re.split(r"[;\n]", texto) if p.strip()]
    for p in partes:
        m = re.match(r"^([A-Za-z]\w*)\s*=\s*([A-Za-z]+)\s*\(([^)]*)\)\s*$", p)
        if not m:
            raise ValueError(f"não entendi a ligação '{p}'. Escreva assim: S1 = AND(A, B)")
        nome, porta, ent = m.group(1), m.group(2).upper(), [x.strip() for x in m.group(3).split(",") if x.strip()]
        if porta not in ("AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR", "BUF"):
            raise ValueError(f"porta '{porta}' desconhecida em '{p}'. Use AND, OR, NOT, NAND, NOR, XOR ou XNOR.")
        if porta in ("NOT", "BUF") and len(ent) != 1:
            raise ValueError(f"a porta {porta} tem uma entrada só ('{p}').")
        if porta not in ("NOT", "BUF") and len(ent) < 2:
            raise ValueError(f"a porta {porta} precisa de pelo menos duas entradas ('{p}').")
        if nome in out:
            raise ValueError(f"o fio {nome} aparece como saída de duas portas.")
        out[nome] = (porta, *ent)
    if not out:
        raise ValueError("nenhuma porta descrita. Exemplo: S1 = AND(A, B); Y = OR(S1, C)")
    return out


def nome_saida(vs, preferido=None):
    """Nome para a saída que não seja uma das entradas: o preferido, se livre; senão F, S, Y, Z, W, ..."""
    if isinstance(vs, Expr):
        vs = variaveis(vs)
    usados = {str(v).strip() for v in (vs or [])}
    pref = str(preferido).strip() if preferido else ""
    if pref and pref not in usados:
        return pref
    for c in ["F", "S", "Y", "Z", "W", "G", "H", "P", "Q", "R", "U", "V"] + [chr(x) for x in range(65, 91)]:
        if c not in usados:
            return c
    k = 1
    while f"F{k}" in usados:
        k += 1
    return f"F{k}"


# ----------------------------------------------------------------------------------------------
# Nomes de exibição (o motor usa letras; a tela, os nomes da aula)
# ----------------------------------------------------------------------------------------------
_NOMES = {}


def nome_de(v):
    return _NOMES.get(v, v)


class nomes_de_exibicao:
    """with nomes_de_exibicao({"A": "T3", "B": "T2"}): ... (tudo o que é desenhado ou escrito dentro usa os nomes)."""

    def __init__(self, nomes):
        self.nomes = dict(nomes or {})

    def __enter__(self):
        self.antes = dict(_NOMES)
        _NOMES.clear()
        _NOMES.update(self.nomes)
        return self

    def __exit__(self, *a):
        _NOMES.clear()
        _NOMES.update(self.antes)
        return False


_LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def traduzir_nomes(texto):
    """"T3 T2 T1 T0" (ou "T3, T2, T1, T0") -> (["A", "B", "C", "D"], {"A": "T3", ...}). Letras soltas sem separador
    ("ABCD") ficam como estão, sem tradução. Nomes de mais de uma letra ganham letras internas na ordem dada."""
    t = str(texto or "").strip()
    partes = [p for p in re.split(r"[\s,;]+", t) if p]
    if len(partes) <= 1 and partes and re.fullmatch(r"[A-Za-z]+", partes[0]):
        return list(partes[0]), {}
    if all(len(p) == 1 for p in partes):
        return partes, {}
    for p in partes:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", p):
            raise ValueError(f"o nome de variável '{p}' não serve: use letras e números, começando por letra (ex.: T3)")
    if len(set(partes)) != len(partes):
        raise ValueError("há nome de variável repetido")
    letras = list(_LETRAS[:len(partes)])
    return letras, dict(zip(letras, partes))


def traduzir_texto(texto, nomes):
    """Troca os nomes da aula pelas letras internas, POR SÍMBOLO: casa o nome inteiro (o mais longo primeiro) e só
    onde ele não faz parte de um nome maior. "T3T2 + T1'" -> "AB + C'" com {"A": "T3", "B": "T2", "C": "T1"}."""
    if not nomes:
        return texto
    inv = {v: k for k, v in nomes.items()}
    padrao = re.compile("|".join(re.escape(n) for n in sorted(inv, key=len, reverse=True)))
    saida, i, t = [], 0, str(texto)
    while i < len(t):
        m = padrao.match(t, i)
        if m and not (m.end() < len(t) and t[m.end()].isdigit()):
            saida.append(inv[m.group(0)])
            i = m.end()
        else:
            saida.append(t[i])
            i += 1
    return "".join(saida)
