"""Aritmética binária passo a passo: soma e subtração coluna a coluna,
complemento de 1 e de 2, números com sinal, overflow e multiplicação simples.

Convenções: números binários são strings de '0'/'1' com o bit mais
significativo (MSB) à esquerda. Toda conta é conferida contra a aritmética
inteira do Python antes de ser devolvida (AssertionError se não bater).
"""
from __future__ import annotations

from .numeros import Conta, _passo

SISTEMAS = {"sm": "sinal-magnitude", "c1": "complemento de 1", "c2": "complemento de 2"}


# ----------------------------------------------------------------- utilidades
def limpar(bits) -> str:
    t = str(bits).strip().replace("_", "").replace(" ", "")
    if t.lower().startswith("0b"):
        t = t[2:]
    if not t or any(c not in "01" for c in t):
        raise ValueError(f"'{bits}' não é um número binário (use só 0 e 1)")
    return t


def alinhar(a: str, b: str, n: int | None = None):
    n = max(len(a), len(b), n or 0)
    return a.rjust(n, "0"), b.rjust(n, "0"), n


def inverter(bits: str) -> str:
    return "".join("1" if c == "0" else "0" for c in bits)


def _soma_colunas(a: str, b: str, cin: int = 0):
    """Soma coluna a coluna (da direita para a esquerda). Devolve
    (bits da soma com n bits, lista de vai-uns c[0..n], linhas de detalhe)."""
    n = len(a)
    c = [cin]
    s = [""] * n
    det = []
    for k in range(n):                  # k = peso 2^k
        i = n - 1 - k
        x, y = int(a[i]), int(b[i])
        tot = x + y + c[k]
        s[i] = str(tot % 2)
        c.append(tot // 2)
        det.append((k, x, y, c[k], tot, tot % 2, tot // 2))
    return "".join(s), c, det


def _tabela_soma(a, b, s, c, n, rotulos=("A", "B", "S")):
    # vai-um que ENTRA em cada coluna fica em cima dela
    linha_vai = [str(c[n])] + [str(c[k]) for k in range(n - 1, -1, -1)]
    return [
        ["vai-um"] + [v if v != "0" else "" for v in linha_vai],
        [rotulos[0], ""] + list(a),
        [rotulos[1], ""] + list(b),
        [rotulos[2], str(c[n])] + list(s),
    ]


# -------------------------------------------------------- soma sem sinal
def somar(a, b) -> Conta:
    """Soma binária sem sinal, coluna a coluna, com o vai-um (carry)."""
    a, b = limpar(a), limpar(b)
    a, b, n = alinhar(a, b)
    s, c, det = _soma_colunas(a, b)
    passos = []
    for k, x, y, ci, tot, sb, co in det:
        passos.append(_passo(
            f"Coluna de peso 2^{k}", f"{x} + {y} + vai-um {ci}",
            f"{tot} = ({co}{sb})₂: escreve {sb}, vai {co}",
            "Em binário, 1 + 1 = 2 = (10)₂: o bit da coluna é o resto (0) e o 1 vai para a "
            "coluna seguinte, como o 'vai-um' do decimal quando a soma passa de 9." if tot >= 2 else
            "A soma da coluna cabe em um bit, então não há vai-um.", regra="vai-um"))
    res = (str(c[n]) + s) if c[n] else s
    if c[n]:
        passos.append(_passo("Vai-um final", f"vai-um {c[n]} saindo da coluna 2^{n - 1}",
                             f"resultado com {n + 1} bits: {res}",
                             f"O vai-um da última coluna vira um bit novo à esquerda: a soma precisou "
                             f"de {n + 1} bits. Num circuito de {n} bits, ele é o 'carry out'."))
    assert int(res, 2) == int(a, 2) + int(b, 2)
    cab = ["", "2^" + str(n)] + [f"2^{k}" for k in range(n - 1, -1, -1)]
    return Conta(res, passos, _tabela_soma(a, b, s, c, n), cab,
                 {"vai_um": c, "carry_out": c[n], "a": a, "b": b,
                  "decimal": f"{int(a, 2)} + {int(b, 2)} = {int(res, 2)}"})


def subtrair(a, b) -> Conta:
    """Subtração binária direta A - B, coluna a coluna, com o empresta-um (borrow).

    Se B > A, sobra um empresta-um final: o resultado é negativo, e os bits
    obtidos são exatamente a representação em complemento de 2 com n bits."""
    a, b = limpar(a), limpar(b)
    a, b, n = alinhar(a, b)
    emp = [0]
    s = [""] * n
    passos = []
    for k in range(n):
        i = n - 1 - k
        x, y, e = int(a[i]), int(b[i]), emp[k]
        d = x - y - e
        if d < 0:
            d += 2
            emp.append(1)
            porque = (f"{x} - {y} - {e} não dá (resultado negativo): pedimos emprestado 1 da coluna "
                      f"seguinte, que vale 2 nesta coluna. Então {x}+2 - {y} - {e} = {d}, "
                      f"e a coluna seguinte fica devendo 1. [empresta-um]")
        else:
            emp.append(0)
            porque = f"{x} - {y} - {e} = {d} é possível sem pedir emprestado."
        s[i] = str(d)
        passos.append(_passo(f"Coluna de peso 2^{k}", f"{x} - {y} - empresta {e}",
                             f"escreve {d}, empresta {emp[k + 1]}", porque))
    res = "".join(s)
    if emp[n]:
        passos.append(_passo("Empresta-um final", res, f"{res} (negativo)",
                             f"Sobrou um empresta-um: B era maior que A, o resultado é negativo. "
                             f"Os {n} bits obtidos são o complemento de 2 de |A - B|: "
                             f"valem {int(res, 2) - 2 ** n} lidos como número com sinal."))
        assert int(res, 2) - 2 ** n == int(a, 2) - int(b, 2)
    else:
        assert int(res, 2) == int(a, 2) - int(b, 2)
    # o empresta-um que uma coluna DEVE (pedido pela coluna da direita) fica em cima dela
    tab = [["empresta"] + [str(emp[k]) if emp[k] else "" for k in range(n, -1, -1)],
           ["A", ""] + list(a), ["B", ""] + list(b), ["A-B", ""] + list(res)]
    cab = ["", "fora"] + [f"2^{k}" for k in range(n - 1, -1, -1)]
    return Conta(res, passos, tab, cab, {"empresta": emp, "negativo": bool(emp[n])})


# ----------------------------------------------------------- complementos
def complemento1(bits) -> Conta:
    """Complemento de 1: inverte cada bit."""
    t = limpar(bits)
    r = inverter(t)
    p = [_passo("Inverter todos os bits", t, r,
                "No complemento de 1, cada 0 vira 1 e cada 1 vira 0 (é o que uma porta NOT faz "
                "em cada bit).", regra="complemento de 1")]
    assert int(t, 2) + int(r, 2) == 2 ** len(t) - 1
    return Conta(r, p)


def complemento2(bits) -> Conta:
    """Complemento de 2: inverte os bits e soma 1 (o vai-um além de n bits é descartado).
    Também mostra o atalho: copiar da direita até o primeiro 1 (inclusive) e inverter o resto."""
    t = limpar(bits)
    n = len(t)
    c1 = inverter(t)
    s, c, _ = _soma_colunas(c1, "0" * n, 1)
    passos = [
        _passo("Passo 1: complemento de 1", t, c1, "Invertemos cada bit.", regra="complemento de 2"),
        _passo("Passo 2: somar 1", f"{c1} + 1", s,
               "Somamos 1 ao complemento de 1." +
               (" O vai-um que sai do bit mais significativo é descartado: trabalhamos sempre "
                f"com {n} bits." if c[n] else "")),
    ]
    j = t.rfind("1")
    atalho = t if j < 0 else inverter(t[:j]) + t[j:]
    passos.append(_passo("Conferência pelo atalho", t, atalho,
                         "Atalho: da direita para a esquerda, copie os bits até o primeiro 1 "
                         "(inclusive) e inverta todos os outros. Tem de dar o mesmo resultado.",
                         notar="somar o número com o seu complemento de 2 dá 0 (com o vai-um final descartado)."))
    assert atalho == s
    assert (int(t, 2) + int(s, 2)) % 2 ** n == 0
    return Conta(s, passos)


# ------------------------------------------------------ números com sinal
def faixa(n: int, sistema: str = "c2"):
    """Menor e maior valor representáveis com n bits."""
    if sistema == "c2":
        return -(2 ** (n - 1)), 2 ** (n - 1) - 1
    if sistema in ("c1", "sm"):
        return -(2 ** (n - 1) - 1), 2 ** (n - 1) - 1
    if sistema == "us":
        return 0, 2 ** n - 1
    raise ValueError("sistema deve ser 'sm', 'c1', 'c2' ou 'us' (sem sinal)")


def representar(valor: int, n: int, sistema: str = "c2") -> Conta:
    """Escreve o inteiro `valor` com n bits em sinal-magnitude ('sm'),
    complemento de 1 ('c1') ou complemento de 2 ('c2')."""
    valor = int(valor)
    lo, hi = faixa(n, sistema)
    if not lo <= valor <= hi:
        raise ValueError(f"{valor} não cabe em {n} bits em {SISTEMAS[sistema]}: "
                         f"a faixa vai de {lo} a {hi}. Use mais bits.")
    mag = format(abs(valor), f"0{n}b")
    passos = [_passo("Escrever o módulo em binário", abs(valor), mag,
                     f"Primeiro escrevemos |{valor}| = {abs(valor)} com {n} bits, como número sem sinal.")]
    if valor >= 0:
        r = mag
        passos.append(_passo("Número positivo: nada muda", mag, r,
                             "Nos três sistemas, um número positivo é o próprio binário, com o bit "
                             "mais à esquerda (bit de sinal) igual a 0."))
    elif sistema == "sm":
        r = "1" + mag[1:]
        passos.append(_passo("Ligar o bit de sinal", mag, r,
                             "Em sinal-magnitude, o bit mais à esquerda é o sinal (1 = negativo) e o "
                             "resto é o módulo."))
    elif sistema == "c1":
        r = inverter(mag)
        passos.append(_passo("Inverter todos os bits", mag, r,
                             "Em complemento de 1, o negativo é o positivo com todos os bits invertidos."))
    else:
        cc = complemento2(mag)
        r = cc.resultado
        passos += cc.passos
    assert interpretar(r, sistema).resultado == valor
    return Conta(r, passos, extra={"faixa": (lo, hi)})


def interpretar(bits, sistema: str = "c2") -> Conta:
    """Valor decimal de um padrão de bits lido em 'us' (sem sinal), 'sm', 'c1' ou 'c2'."""
    t = limpar(bits)
    n = len(t)
    if sistema == "us":
        v = int(t, 2)
        p = [_passo("Somar os pesos", t, v, "Sem sinal: todos os bits têm peso positivo 2^k.")]
    elif sistema == "c2":
        v = -int(t[0]) * 2 ** (n - 1) + int(t[1:] or "0", 2)
        termos = [f"{'-' if k == 0 else ''}{t[k]}×{2 ** (n - 1 - k)}" for k in range(n)]
        p = [_passo("Somar os pesos (o do bit de sinal é negativo)", t, " + ".join(termos) + f" = {v}",
                    f"Em complemento de 2, o bit mais à esquerda pesa -2^{n - 1} = {-2 ** (n - 1)}; "
                    f"os demais têm peso positivo, como sempre.", regra="bit de sinal")]
    elif sistema == "c1":
        v = int(t, 2) if t[0] == "0" else -int(inverter(t), 2)
        p = [_passo("Ler o sinal e o módulo", t, v,
                    "Se o bit de sinal é 0, é o binário comum. Se é 1, invertemos todos os bits para "
                    "obter o módulo." + (" Atenção: 11...1 é o 'zero negativo'." if set(t) == {"1"} else ""))]
    elif sistema == "sm":
        v = (-1 if t[0] == "1" else 1) * int(t[1:] or "0", 2)
        p = [_passo("Ler o sinal e o módulo", t, v,
                    "O primeiro bit é o sinal (1 = negativo) e os outros são o módulo."
                    + (" Atenção: 10...0 é o 'zero negativo'." if t[0] == "1" and "1" not in t[1:] else ""))]
    else:
        raise ValueError("sistema deve ser 'us', 'sm', 'c1' ou 'c2'")
    return Conta(v, p)


def _bits_c2(x, n):
    if isinstance(x, str):
        t = limpar(x)
        if len(t) > n:
            raise ValueError(f"'{t}' tem mais de {n} bits")
        return t.rjust(n, "0")   # padrão mais curto: completa com zeros à esquerda
    return representar(int(x), n, "c2").resultado


def somar_c2(a, b, n: int = 8) -> Conta:
    """Soma em complemento de 2 com n bits e detecção de overflow.

    `a` e `b` podem ser inteiros (com sinal) ou padrões de n bits. O overflow é
    detectado pelas duas regras clássicas (que sempre concordam):
      1) as parcelas têm o mesmo sinal e o resultado tem sinal diferente;
      2) o vai-um que ENTRA no bit de sinal é diferente do que SAI dele."""
    return _soma_c2(_bits_c2(a, n), _bits_c2(b, n), n, sub=False)


def subtrair_c2(a, b, n: int = 8) -> Conta:
    """A - B em complemento de 2, como o hardware faz: A + (B invertido) + 1,
    num único somador (o '+1' entra como vai-um inicial)."""
    return _soma_c2(_bits_c2(a, n), _bits_c2(b, n), n, sub=True)


def _soma_c2(a, b, n, sub):
    va, vb = interpretar(a, "c2").resultado, interpretar(b, "c2").resultado
    passos = [_passo("Escrever as parcelas com n bits", f"A = {va}, B = {vb}", f"A = {a}, B = {b}",
                     f"Em complemento de 2 com {n} bits a faixa é de {-2 ** (n - 1)} a {2 ** (n - 1) - 1}.")]
    if sub:
        bb, cin = inverter(b), 1
        passos.append(_passo("Transformar a subtração em soma", f"A - B = A + (-B)",
                             f"A + {bb} + 1",
                             "-B em complemento de 2 é 'inverter os bits de B e somar 1'. O circuito "
                             "inverte B e coloca o 1 como vai-um inicial, sem precisar de um subtrator."))
        verdadeiro = va - vb
    else:
        bb, cin = b, 0
        verdadeiro = va + vb
    s, c, det = _soma_colunas(a, bb, cin)
    for k, x, y, ci, tot, sb, co in det:
        passos.append(_passo(f"Coluna de peso 2^{k}" + (" (bit de sinal)" if k == n - 1 else ""),
                             f"{x} + {y} + vai-um {ci}", f"escreve {sb}, vai {co}",
                             "Soma binária comum: o bit de sinal é somado como qualquer outro."))
    vs = interpretar(s, "c2").resultado
    passos.append(_passo("Descartar o vai-um final", f"vai-um final = {c[n]}", f"resultado = {s}",
                         f"Trabalhamos com {n} bits: o vai-um que sai do bit de sinal não faz parte do "
                         f"resultado (e, sozinho, não indica erro).",
                         notar="vai-um final e overflow são coisas diferentes."))
    regra2 = c[n - 1] != c[n]
    sa, sb_ = a[0], bb[0]
    regra1 = sa == sb_ and s[0] != sa
    assert regra1 == regra2
    lo, hi = faixa(n, "c2")
    overflow = not lo <= verdadeiro <= hi
    assert overflow == regra2, "detecção de overflow não confere"
    if overflow:
        porque = (f"Regra dos sinais: as duas parcelas somadas têm sinal {sa} e o resultado tem sinal {s[0]}. "
                  f"Regra dos vai-uns: entra {c[n - 1]} e sai {c[n]} do bit de sinal, diferentes. "
                  f"O resultado verdadeiro, {verdadeiro}, não cabe em {n} bits (faixa {lo} a {hi}); "
                  f"o padrão {s} vale {vs}, que está ERRADO.")
    else:
        porque = (f"Regra dos vai-uns: entra {c[n - 1]} e sai {c[n]} do bit de sinal, iguais. "
                  f"O resultado {s} vale {vs}, que é o valor correto.")
    passos.append(_passo("Verificar overflow", f"vai-um para o sinal = {c[n - 1]}, vai-um final = {c[n]}",
                         "OVERFLOW" if overflow else "sem overflow", porque,
                         regra="regra dos sinais e regra dos vai-uns"))
    if not overflow:
        assert vs == verdadeiro
    tab = _tabela_soma(a, bb, s, c, n, ("A", "B'" if sub else "B", "S"))
    cab = ["", "fora"] + [f"2^{k}" for k in range(n - 1, -1, -1)]
    return Conta(s, passos, tab, cab,
                 {"overflow": overflow, "valor": vs, "verdadeiro": verdadeiro, "vai_um": c,
                  "a": a, "b": b, "b_somado": bb, "cin": cin})


# ---------------------------------------------------------- multiplicação
def multiplicar(a, b) -> Conta:
    """Multiplicação binária sem sinal por deslocamento e soma dos produtos parciais."""
    a, b = limpar(a), limpar(b)
    passos, parciais = [], []
    for k, bit in enumerate(reversed(b)):
        pp = (a if bit == "1" else "0" * len(a)) + "0" * k
        parciais.append(pp)
        passos.append(_passo(f"Produto parcial do bit {k} de B (B_{k} = {bit})", f"A × {bit}, deslocado {k}",
                             pp, "Multiplicar por um bit é copiar A (bit 1) ou escrever zeros (bit 0); "
                             f"o deslocamento de {k} casas à esquerda multiplica por 2^{k}."))
    total = "0"
    for pp in parciais:
        total = somar(total, pp).resultado
    total = total.lstrip("0") or "0"
    passos.append(_passo("Somar os produtos parciais", " + ".join(parciais), total,
                         "Como na multiplicação decimal armada, somamos as linhas deslocadas."))
    assert int(total, 2) == int(a, 2) * int(b, 2)
    w = max(len(p) for p in parciais + [total])
    tab = [[a.rjust(w)], ["× " + b.rjust(w - 2) if w > 2 else "×" + b]] + [[p.rjust(w)] for p in parciais] + [[total.rjust(w)]]
    return Conta(total, passos, tab, [], {"parciais": parciais})


def desenhar_conta(conta: Conta, titulo: str = ""):
    """A conta armada em colunas: vai-um (ou empresta-um) em laranja em cima, bits
    1 em verde e 0 em cinza; com overflow, a coluna do bit de sinal fica destacada."""
    from .numeros import desenhar_grade
    vai = {i for i, l in enumerate(conta.tabela) if str(l[0]).startswith(("vai", "empresta"))}
    cols = set()
    if conta.extra.get("overflow"):
        cols = {2}      # coluna do bit de sinal (depois de rótulo e "fora")
    return desenhar_grade(conta.tabela, conta.cabecalho, titulo, linhas_vai_um=vai, destaque_colunas=cols)
