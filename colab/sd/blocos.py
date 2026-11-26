"""Blocos combinacionais (MSI): decodificador, display de 7 segmentos,
codificador com prioridade, multiplexador (inclusive como gerador de função),
demultiplexador, comparador de magnitude, somadores e somador/subtrator.

Cada bloco é simulado "porta a porta" (pela sua equação lógica) e a resposta é
conferida contra uma referência independente (aritmética do Python ou tabela).
Convenção de índices: em strings de bits, o bit mais significativo fica à
esquerda; listas de entradas de dados (D0, D1, ...) começam pelo índice 0.
"""
from __future__ import annotations

from itertools import product

from .numeros import Conta, _passo
from .aritmetica import limpar, somar_c2, subtrair_c2, faixa


def _bits(x, n=None) -> str:
    if isinstance(x, int):
        if n is None:
            n = max(1, x.bit_length())
        if not 0 <= x < 2 ** n:
            raise ValueError(f"{x} não cabe em {n} bits")
        return format(x, f"0{n}b")
    t = limpar(x)
    if n is not None:
        if len(t) > n:
            raise ValueError(f"'{t}' tem mais de {n} bits")
        t = t.rjust(n, "0")
    return t


def _lista_bits(x):
    if isinstance(x, str):
        x = x.replace(" ", "").replace(",", "")
        return [int(c) for c in limpar(x)]
    return [int(v) for v in x]


# ------------------------------------------------------------ decodificador
def decodificador(entrada, n: int, ativo_baixo: bool = False) -> Conta:
    """Decodificador n → 2^n: só a saída Y_k com k = valor da entrada fica ativa.
    Cada saída é o mintermo m_k das entradas (uma porta AND por saída)."""
    e = _bits(entrada, n)
    k = int(e, 2)
    ativo, inativo = (0, 1) if ativo_baixo else (1, 0)
    y = [ativo if i == k else inativo for i in range(2 ** n)]
    nomes = [f"A{n - 1 - i}" for i in range(n)]
    termo = "·".join(v if b == "1" else v + "'" for v, b in zip(nomes, e))
    passos = [
        _passo("Ler a entrada como número", " ".join(f"{v}={b}" for v, b in zip(nomes, e)), f"k = {k}",
               "As entradas formam um número binário; o decodificador 'aponta' para a saída de mesmo número."),
        _passo(f"Ativar só a saída Y{k}", f"Y{k} = {termo}", f"Y{k} = {ativo}; as outras = {inativo}",
               f"Cada saída é um mintermo: Y{k} só vale 1 quando as entradas são exatamente {e}. "
               + ("Como as saídas são ativas em nível baixo, 'ativa' significa 0 (porta NAND no lugar da AND)."
                  if ativo_baixo else "")),
    ]
    # conferência independente: avaliar cada mintermo
    for i in range(2 ** n):
        mi = all((int(b) == int(c)) for b, c in zip(e, format(i, f"0{n}b")))
        assert y[i] == (ativo if mi else inativo)
    return Conta(y, passos, [[f"Y{i}", y[i]] for i in range(2 ** n)], ["saída", "nível"],
                 {"k": k, "ativo_baixo": ativo_baixo})


def tabela_decodificador(n: int, ativo_baixo: bool = False):
    """Linhas da tabela-verdade do decodificador n → 2^n (entradas, depois Y0..Y_{2^n-1})."""
    return [list(map(int, format(k, f"0{n}b"))) + decodificador(k, n, ativo_baixo).resultado
            for k in range(2 ** n)]


# ------------------------------------------------------ display 7 segmentos
#        a
#      f   b        catodo comum: 1 = segmento aceso
#        g          convenção: 6 e 9 COM a "perna" (a acesa no 6, d acesa no 9)
#      e   c
#        d
SEGMENTOS = {
    0: "1111110", 1: "0110000", 2: "1101101", 3: "1111001", 4: "0110011",
    5: "1011011", 6: "1011111", 7: "1110000", 8: "1111111", 9: "1111011",
    10: "1110111", 11: "0011111", 12: "1001110", 13: "0111101", 14: "1001111", 15: "1000111",
}
NOMES_SEG = "abcdefg"


def display7(digito, anodo_comum: bool = False) -> Conta:
    """Segmentos a..g acesos para um dígito de 0 a 15 (A a F em hexadecimal)."""
    d = int(str(digito), 16) if isinstance(digito, str) else int(digito)
    if not 0 <= d <= 15:
        raise ValueError("o dígito vai de 0 a 15 (0 a F)")
    seg = SEGMENTOS[d]
    nivel = "".join("0" if c == "1" else "1" for c in seg) if anodo_comum else seg
    acesos = [NOMES_SEG[i] for i, c in enumerate(seg) if c == "1"]
    apagados = [NOMES_SEG[i] for i, c in enumerate(seg) if c == "0"]
    passos = [
        _passo("Escrever a entrada BCD", d, format(d, "04b"), "O decodificador recebe o dígito em 4 bits (D C B A)."),
        _passo("Escolher os segmentos que desenham o dígito", f"dígito {d:X}",
               f"acesos: {' '.join(acesos)}; apagados: {' '.join(apagados) or 'nenhum'}",
               "Cada segmento é uma saída do decodificador: uma função lógica das 4 entradas."),
        _passo("Converter em níveis lógicos", "a b c d e f g", " ".join(nivel),
               "Anodo comum: o segmento acende com 0 (o LED liga quando o pino vai a nível baixo)."
               if anodo_comum else "Catodo comum: o segmento acende com 1."),
    ]
    return Conta(nivel, passos, [[s, c] for s, c in zip(NOMES_SEG, nivel)], ["segmento", "nível"],
                 {"segmentos": seg, "digito": d})


def tabela_7seg(ate: int = 9):
    """Linhas (D C B A | a b c d e f g) para 0..`ate`."""
    return [list(map(int, format(d, "04b"))) + list(map(int, SEGMENTOS[d])) for d in range(ate + 1)]


def mintermos_segmento(seg: str, bcd: bool = True):
    """(mintermos, irrelevantes) do segmento `seg` em função de D C B A.
    Com bcd=True, as entradas 10 a 15 são irrelevantes (nunca ocorrem)."""
    i = NOMES_SEG.index(seg)
    ate = 9 if bcd else 15
    m = [d for d in range(ate + 1) if SEGMENTOS[d][i] == "1"]
    x = list(range(10, 16)) if bcd else []
    return m, x


def desenhar_7seg(digito_ou_segmentos, ax=None, cor="#d62728", titulo=None):
    """Desenha um display de 7 segmentos (matplotlib). Aceita o dígito ou a
    string 'abcdefg' de 7 bits (1 = aceso)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    s = digito_ou_segmentos
    if not (isinstance(s, str) and len(s) == 7 and set(s) <= {"0", "1"}):
        s = SEGMENTOS[int(str(s), 16) if isinstance(s, str) else int(s)]
    if ax is None:
        _, ax = plt.subplots(figsize=(1.6, 2.6))
    w, L = 0.18, 1.0

    def hseg(x, y):
        return [(x, y), (x + w / 2, y + w / 2), (x + L - w / 2, y + w / 2), (x + L, y),
                (x + L - w / 2, y - w / 2), (x + w / 2, y - w / 2)]

    def vseg(x, y):
        return [(x, y), (x + w / 2, y - w / 2), (x + w / 2, y - L + w / 2), (x, y - L),
                (x - w / 2, y - L + w / 2), (x - w / 2, y - w / 2)]
    forma = {"a": hseg(0, 2 * L), "g": hseg(0, L), "d": hseg(0, 0),
             "f": vseg(0, 2 * L), "b": vseg(L, 2 * L), "e": vseg(0, L), "c": vseg(L, L)}
    for i, nome in enumerate(NOMES_SEG):
        aceso = s[i] == "1"
        ax.add_patch(Polygon(forma[nome], closed=True, fc=cor if aceso else "#eeeeee",
                             ec="#999999", lw=0.5))
    ax.set_xlim(-0.4, L + 0.4)
    ax.set_ylim(-0.4, 2 * L + 0.4)
    ax.set_aspect("equal")
    ax.axis("off")
    if titulo:
        ax.set_title(titulo, fontsize=9)
    return ax


# ------------------------------------------------- codificador com prioridade
def codificador_prioridade(entradas, ativo_baixo: bool = False) -> Conta:
    """Codificador com prioridade 2^n → n. `entradas` é a string I_{N-1} ... I1 I0
    (a entrada de MAIOR índice fica à esquerda e tem prioridade). Devolve o código
    da entrada ativa de maior índice e o bit V (válido: alguma entrada ativa)."""
    t = limpar(entradas)
    N = len(t)
    n = max(1, (N - 1).bit_length())
    ativo = "0" if ativo_baixo else "1"
    ativas = [N - 1 - i for i, c in enumerate(t) if c == ativo]
    passos = [_passo("Listar as entradas ativas", " ".join(f"I{N - 1 - i}={c}" for i, c in enumerate(t)),
                     ", ".join(f"I{k}" for k in ativas) or "nenhuma",
                     "Uma entrada está ativa quando vale " + ("0 (ativa em nível baixo)." if ativo_baixo else "1."))]
    if not ativas:
        cod, v = "0" * n, 0
        passos.append(_passo("Nenhuma entrada ativa", "-", f"código = {cod}, V = 0",
                             "V = 0 avisa que o código na saída não significa nada (sem V, 'nenhuma ativa' "
                             "e 'I0 ativa' dariam o mesmo código 0...0)."))
    else:
        k = max(ativas)
        cod, v = format(k, f"0{n}b"), 1
        ign = [f"I{j}" for j in ativas if j != k]
        passos.append(_passo("Escolher a de maior prioridade", ", ".join(f"I{j}" for j in ativas), f"I{k}",
                             "A entrada de maior índice vence" + (f"; {', '.join(ign)} são ignoradas." if ign else ".")))
        passos.append(_passo("Escrever o índice em binário", k, f"código = {cod}, V = 1",
                             f"A saída é o número da entrada vencedora com {n} bits."))
    return Conta(cod, passos, extra={"V": v, "n_saida": n})


# -------------------------------------------------------- multiplexador
def mux(dados, sel) -> Conta:
    """Multiplexador 2^k → 1. `dados` = D0, D1, ... (lista ou string com D0 PRIMEIRO);
    `sel` = bits de seleção S_{k-1}...S0 (string, MSB à esquerda) ou inteiro."""
    d = _lista_bits(dados)
    k = max(1, (len(d) - 1).bit_length())
    if len(d) != 2 ** k:
        raise ValueError(f"um mux tem 2, 4, 8, 16... entradas de dados; vieram {len(d)}")
    s = _bits(sel, k)
    i = int(s, 2)
    y = d[i]
    # conferência: soma de produtos Y = Σ m_j(S)·D_j
    y2 = 0
    for j in range(2 ** k):
        y2 |= int(format(j, f"0{k}b") == s) & d[j]
    assert y == y2
    passos = [
        _passo("Ler a seleção como número", f"S = {s}", f"i = {i}",
               "As entradas de seleção escolhem qual entrada de dados chega à saída."),
        _passo(f"Ligar D{i} à saída", f"D{i} = {d[i]}", f"Y = {y}",
               f"Y = Σ m_j·D_j: só o mintermo m_{i} da seleção vale 1, então só D{i} 'passa'. "
               f"O mux é uma chave rotativa controlada por S."),
    ]
    return Conta(y, passos, extra={"i": i})


def mux_gerador(mintermos, n_vars: int, nomes=None, irrelevantes=(), metodo: str = "residuo") -> Conta:
    """Implementa f(variáveis) = Σm(mintermos) com um multiplexador.

    metodo="direto":  mux 2^n → 1; as variáveis vão na seleção e D_i = f(i) (0 ou 1).
    metodo="residuo": mux 2^(n-1) → 1; as n-1 primeiras variáveis vão na seleção e a
                      última (x) vira entrada: cada D_i é 0, 1, x ou x'.
    Os irrelevantes viram 0 no método direto e são escolhidos para simplificar no
    método do resíduo. Confere por simulação de todas as combinações."""
    nomes = list(nomes or "ABCDEFGH"[:n_vars])
    if len(nomes) != n_vars:
        raise ValueError("número de nomes diferente de n_vars")
    m = set(int(v) for v in mintermos)
    x = set(int(v) for v in irrelevantes)
    if not m | x <= set(range(2 ** n_vars)):
        raise ValueError(f"com {n_vars} variáveis os mintermos vão de 0 a {2 ** n_vars - 1}")
    if m & x:
        raise ValueError("um índice não pode ser mintermo e irrelevante ao mesmo tempo")
    f = {i: (1 if i in m else ("X" if i in x else 0)) for i in range(2 ** n_vars)}
    passos, tab = [], []
    if metodo == "direto":
        D = [1 if f[i] == 1 else 0 for i in range(2 ** n_vars)]
        for i in range(2 ** n_vars):
            tab.append([format(i, f"0{n_vars}b"), f[i], D[i]])
        passos.append(_passo(f"Ligar {', '.join(nomes)} na seleção de um mux {2 ** n_vars}→1",
                             f"f = Σm({', '.join(map(str, sorted(m)))})",
                             "D_i = 1 nos mintermos, 0 nos demais",
                             "Cada combinação das variáveis seleciona uma entrada D_i; basta ligar nela o "
                             "valor que a tabela-verdade pede para aquela linha (1 = Vcc, 0 = terra)."))
        sel_vars, residuo = nomes, None
    else:
        sel_vars, residuo = nomes[:-1], nomes[-1]
        D = []
        for i in range(2 ** (n_vars - 1)):
            f0, f1 = f[2 * i], f[2 * i + 1]
            # escolha: irrelevantes viram o que simplificar (constante, se possível)
            if f0 in (0, "X") and f1 in (0, "X"):
                Di = "0"
            elif f0 in (1, "X") and f1 in (1, "X"):
                Di = "1"
            elif f0 in (0, "X") and f1 in (1, "X"):
                Di = residuo
            else:
                Di = residuo + "'"
            D.append(Di)
            tab.append([format(i, f"0{n_vars - 1}b"), f"{residuo}=0 → {f0}", f"{residuo}=1 → {f1}", Di])
        passos.append(_passo(f"Ligar {', '.join(sel_vars)} na seleção de um mux {2 ** (n_vars - 1)}→1",
                             f"f = Σm({', '.join(map(str, sorted(m)))})",
                             f"a variável {residuo} sobra para as entradas de dados",
                             "Com uma variável a menos na seleção, o mux fica com metade do tamanho. "
                             f"Cada D_i vê duas linhas da tabela-verdade: {residuo}=0 e {residuo}=1."))
        passos.append(_passo("Escolher cada D_i olhando o par de linhas", "pares (f com x=0, f com x=1)",
                             "  ".join(f"D{i}={d}" for i, d in enumerate(D)),
                             f"Se f vale 0 nas duas linhas, D_i = 0; se vale 1 nas duas, D_i = 1; se acompanha "
                             f"{residuo}, D_i = {residuo}; se é o contrário de {residuo}, D_i = {residuo}'. "
                             f"Um irrelevante (X) pode assumir o valor mais conveniente."))
    # conferência por simulação
    for i in range(2 ** n_vars):
        bits = format(i, f"0{n_vars}b")
        if metodo == "direto":
            y = D[i]
        else:
            s, xv = int(bits[:-1] or "0", 2), int(bits[-1])
            Di = D[s]
            y = {"0": 0, "1": 1, residuo: xv, residuo + "'": 1 - xv}[Di]
        if f[i] != "X":
            assert y == f[i], f"mux não reproduz f na linha {bits}"
    passos.append(_passo("Conferir por simulação", f"{2 ** n_vars} combinações das entradas",
                         "o mux reproduz f em todas as linhas especificadas",
                         "Simulamos o mux para cada combinação e comparamos com a tabela-verdade."))
    cab = ["entradas", "f", "D_i"] if metodo == "direto" else ["seleção", "f (x=0)", "f (x=1)", "D_i"]
    return Conta(D, passos, tab, cab, {"selecao": sel_vars, "residuo": residuo, "metodo": metodo})


def demux(d, sel, n_sel: int) -> Conta:
    """Demultiplexador 1 → 2^n: o dado d vai para a saída escolhida por `sel`; as outras ficam em 0."""
    s = _bits(sel, n_sel)
    i = int(s, 2)
    y = [int(d) if j == i else 0 for j in range(2 ** n_sel)]
    passos = [_passo("Ler a seleção", f"S = {s}", f"i = {i}", "A seleção diz para qual saída o dado vai."),
              _passo(f"Copiar o dado em Y{i}", f"D = {d}", " ".join(f"Y{j}={v}" for j, v in enumerate(y)),
                     f"Y_j = m_j(S)·D: é um decodificador com o dado na habilitação. As demais saídas ficam em 0.")]
    return Conta(y, passos, extra={"i": i})


# ------------------------------------------------------------- comparador
def comparador(a, b, n: int | None = None) -> Conta:
    """Comparador de magnitude A × B (sem sinal), bit a bit a partir do MSB.
    x_i = (A_i ⊙ B_i) indica bits iguais; o primeiro par diferente decide."""
    a, b = limpar(a), limpar(b)
    n = n or max(len(a), len(b))
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    passos, iguais, res = [], True, "A=B"
    for i in range(n):
        k = n - 1 - i
        xa, xb = int(a[i]), int(b[i])
        xi = int(xa == xb)
        if not iguais:
            continue
        if xi:
            passos.append(_passo(f"Bit {k}", f"A{k}={xa}, B{k}={xb}", f"x{k} = 1 (iguais)",
                                 "Bits iguais não decidem nada: olhamos o próximo bit, de menor peso."))
        else:
            res = "A>B" if xa > xb else "A<B"
            iguais = False
            passos.append(_passo(f"Bit {k}", f"A{k}={xa}, B{k}={xb}", res,
                                 f"Primeiro bit diferente, a partir do mais significativo: quem tem 1 aqui é maior, "
                                 f"pois o peso 2^{k} supera a soma de todos os bits de menor peso."))
    if iguais:
        passos.append(_passo("Fim", "todos os x_i = 1", "A=B", "A = B quando x_{n-1}·...·x_0 = 1."))
    va, vb = int(a, 2), int(b, 2)
    assert res == ("A>B" if va > vb else "A<B" if va < vb else "A=B")
    saidas = {"A>B": int(res == "A>B"), "A=B": int(res == "A=B"), "A<B": int(res == "A<B")}
    return Conta(res, passos, extra={"saidas": saidas, "a": a, "b": b})


def comparador_cascata(a, b, bits_por_bloco: int = 4) -> Conta:
    """Comparação de números longos com blocos de `bits_por_bloco` bits em cascata.
    O bloco menos significativo recebe (>,=,<) = (0,1,0); cada bloco passa adiante
    sua decisão, e um bloco só usa a entrada de cascata se os seus bits forem iguais."""
    a, b = limpar(a), limpar(b)
    k = bits_por_bloco
    n = -(-max(len(a), len(b)) // k) * k
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    blocos = [(a[i:i + k], b[i:i + k]) for i in range(0, n, k)][::-1]   # do menos significativo
    cascata = "A=B"
    passos, tab = [], []
    for j, (ba, bb) in enumerate(blocos):
        local = comparador(ba, bb).resultado
        novo = local if local != "A=B" else cascata
        tab.append([j, ba, bb, local, cascata, novo])
        passos.append(_passo(f"Bloco {j} (bits {j * k + k - 1} a {j * k})", f"A={ba}, B={bb}; cascata: {cascata}",
                             novo, "Os bits do bloco decidem se forem diferentes; se forem iguais, o bloco "
                             "repassa o que veio dos blocos menos significativos."))
        cascata = novo
    va, vb = int(a, 2), int(b, 2)
    assert cascata == ("A>B" if va > vb else "A<B" if va < vb else "A=B")
    return Conta(cascata, passos, tab, ["bloco", "A", "B", "decisão local", "entrada cascata", "saída"])


# ---------------------------------------------------------------- somadores
def meio_somador(a: int, b: int):
    """(S, C) com S = A ⊕ B e C = A·B."""
    s, c = a ^ b, a & b
    assert 2 * c + s == a + b
    return s, c


def somador_completo(a: int, b: int, cin: int):
    """(S, Cout) com S = A ⊕ B ⊕ Cin e Cout = A·B + Cin·(A ⊕ B)."""
    s = a ^ b ^ cin
    cout = (a & b) | (cin & (a ^ b))
    assert 2 * cout + s == a + b + cin
    return s, cout


def tabela_somador_completo():
    return [[a, b, c, *somador_completo(a, b, c)] for a, b, c in product((0, 1), repeat=3)]


def ripple_carry(a, b, cin: int = 0, n: int | None = None) -> Conta:
    """Somador ripple-carry de n bits: n somadores completos em cascata, o vai-um
    de cada estágio entra no seguinte. Mostra estágio a estágio e quanto o
    vai-um 'andou' (a cadeia de propagação mais longa nestes dados)."""
    a, b = limpar(a), limpar(b)
    n = n or max(len(a), len(b))
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    c = [int(cin)]
    s = [0] * n
    passos, tab = [], []
    cadeia, maior = 0, 0
    for k in range(n):
        ak, bk = int(a[n - 1 - k]), int(b[n - 1 - k])
        sk, co = somador_completo(ak, bk, c[k])
        s[k] = sk
        c.append(co)
        propaga = ak ^ bk
        cadeia = cadeia + 1 if (propaga and c[k]) else (1 if (ak & bk) else 0)
        maior = max(maior, cadeia)
        tab.append([f"SC{k}", ak, bk, c[k], sk, co])
        passos.append(_passo(f"Estágio {k} (somador completo SC{k})", f"A{k}={ak}, B{k}={bk}, Cin={c[k]}",
                             f"S{k}={sk}, Cout={co}",
                             "S = A ⊕ B ⊕ Cin; Cout = A·B + Cin·(A ⊕ B). "
                             + ("Este estágio GERA vai-um (A=B=1)." if ak & bk else
                                "Este estágio PROPAGA o vai-um que chegou (A ⊕ B = 1)." if propaga and c[k] else
                                "O vai-um que sai não depende de estágios anteriores.")))
    sres = "".join(str(s[k]) for k in range(n - 1, -1, -1))
    passos.append(_passo("Atraso", f"{n} estágios em cascata", f"cadeia de vai-um mais longa nestes dados: {maior}",
                         f"No pior caso o vai-um atravessa os {n} estágios, um depois do outro: o atraso cresce "
                         f"com n. É o preço da simplicidade do ripple-carry (somadores com vai-um antecipado, "
                         f"'carry look-ahead', evitam essa espera)."))
    assert int(sres, 2) + c[n] * 2 ** n == int(a, 2) + int(b, 2) + int(cin)
    return Conta(sres, passos, tab, ["estágio", "A", "B", "Cin", "S", "Cout"],
                 {"carry_out": c[n], "vai_um": c, "cadeia_maxima": maior})


def somador_subtrator(a, b, M: int, n: int = 4) -> Conta:
    """Somador/subtrator em complemento de 2: cada B_i passa por uma XOR com M
    (M=0: B passa; M=1: B invertido) e M entra como Cin. Overflow = C_n ⊕ C_{n-1}.
    `a` e `b` são inteiros com sinal ou padrões de n bits."""
    from .aritmetica import _bits_c2, interpretar
    ab, bb = _bits_c2(a, n), _bits_c2(b, n)
    bx = "".join(str(int(x) ^ M) for x in bb)
    r = ripple_carry(ab, bx, M, n)
    c = r.extra["vai_um"]
    ov = c[n] ^ c[n - 1]
    va, vb = interpretar(ab).resultado, interpretar(bb).resultado
    passos = [_passo("Passar B pelas XOR controladas por M", f"B = {bb}, M = {M}", f"B ⊕ M = {bx}",
                     "XOR com 0 deixa o bit passar; XOR com 1 inverte. Assim, M=1 entrega B invertido."),
              _passo("Colocar M no vai-um inicial", f"Cin = M = {M}",
                     f"{ab} + {bx} + {M}",
                     "Com M=1, B invertido + 1 = -B em complemento de 2: o mesmo circuito faz A - B.")]
    passos += r.passos[:-1]
    passos.append(_passo("Overflow = C_n ⊕ C_(n-1)", f"C{n}={c[n]}, C{n - 1}={c[n - 1]}",
                         "OVERFLOW" if ov else "sem overflow",
                         "Uma única XOR entre o vai-um que entra e o que sai do bit de sinal detecta o overflow."))
    ref = subtrair_c2(ab, bb, n) if M else somar_c2(ab, bb, n)
    assert ref.resultado == r.resultado and ref.extra["overflow"] == bool(ov)
    return Conta(r.resultado, passos, r.tabela, r.cabecalho,
                 {"overflow": bool(ov), "valor": interpretar(r.resultado).resultado,
                  "operacao": f"{va} {'-' if M else '+'} {vb if vb >= 0 else f'({vb})'}", "verdadeiro": va - vb if M else va + vb})


# ----------------------------------------------------------- qual bloco usar
GUIA_BLOCOS = [
    ("Acender um entre 8 LEDs conforme um número de 3 bits", "decodificador 3→8",
     "Uma saída ativa por combinação de entrada é exatamente o que o decodificador faz."),
    ("Mostrar um dígito BCD num display", "decodificador BCD → 7 segmentos",
     "Cada segmento é uma função das 4 entradas; o bloco pronto já traz as 7 funções."),
    ("Saber qual de 8 botões, apertados ao mesmo tempo, tem maior prioridade", "codificador com prioridade 8→3",
     "Ele devolve o índice da entrada ativa de maior prioridade e o bit V (algum botão apertado)."),
    ("Escolher qual de 4 sensores vai para um único fio", "multiplexador 4→1",
     "A seleção escolhe a fonte; é uma chave rotativa digital."),
    ("Implementar uma função de 4 variáveis com um só CI", "multiplexador 8→1 (com resíduo)",
     "Três variáveis na seleção e a quarta (ou 0/1/x/x') nas entradas de dados."),
    ("Mandar um sinal para um entre 4 destinos", "demultiplexador 1→4",
     "O inverso do mux: o dado vai para a saída escolhida."),
    ("Ligar um alarme quando a temperatura (8 bits) passar de um limite", "comparador de magnitude",
     "A saída A>B já é o alarme; para 8 bits, dois comparadores de 4 bits em cascata."),
    ("Somar dois números de 8 bits", "somador (ripple-carry ou com vai-um antecipado)",
     "Somadores completos em cascata; o vai-um antecipado se a velocidade importar."),
    ("Somar ou subtrair conforme um bit de controle", "somador/subtrator em complemento de 2",
     "XOR em cada B_i e o controle no vai-um inicial: um só somador faz as duas operações."),
]


# ------------------------------------------------------------------ visual
def desenhar_bloco(titulo, entradas, saidas, selecao=(), ligacao=None, nome_bloco=None, ax=None):
    """O bloco como uma caixa: entradas à esquerda, saídas à direita, seleção embaixo.
    Cada pino é uma bolinha verde (1) ou cinza (0); a saída ativa ganha contorno laranja.
    `ligacao` = (índice da entrada, índice da saída): uma linha laranja por dentro do bloco
    (o caminho que o mux ou o demux fecha)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    from .numeros import PALETA
    ne, ns = len(entradas), len(saidas)
    h = max(ne, ns, 2) * 0.55 + 0.6
    if ax is None:
        _, ax = plt.subplots(figsize=(5.2, h + 1.1))
    ax.add_patch(Rectangle((0, 0), 2.4, h, fc="#eef4fb", ec="#1f4e79", lw=2))
    ax.text(1.2, h - 0.25, nome_bloco or "", ha="center", va="center", fontsize=10, fontweight="bold",
            color="#1f4e79")

    def pino(x, y, val, lado, nome, ativo=False):
        cor = PALETA["um"] if val == 1 else PALETA["zero"]
        x2 = x - 0.6 if lado == "e" else x + 0.6
        ax.plot([x, x2], [y, y], color="#555555", lw=1.2)
        ax.add_patch(Circle((x2, y), 0.14, fc=cor, ec=PALETA["mudou"] if ativo else "#555555",
                            lw=2.8 if ativo else 0.8, zorder=3))
        ax.text(x2 + (-0.25 if lado == "e" else 0.25), y, f"{nome}={val}", ha="right" if lado == "e" else "left",
                va="center", fontsize=9, fontweight="bold" if ativo else "normal")
        ax.text(x + (0.08 if lado == "e" else -0.08), y, nome, ha="left" if lado == "e" else "right",
                va="center", fontsize=8, color="#444444")
    ye = [h - 0.6 - k * (h - 0.9) / max(1, ne - 1) for k in range(ne)] if ne > 1 else [h / 2]
    ys = [h - 0.6 - k * (h - 0.9) / max(1, ns - 1) for k in range(ns)] if ns > 1 else [h / 2]
    for k, (nm, v) in enumerate(entradas):
        pino(0, ye[k], v, "e", nm, ligacao is not None and ligacao[0] == k)
    for k, item in enumerate(saidas):
        nm, v = item[0], item[1]
        ativo = item[2] if len(item) > 2 else False
        pino(2.4, ys[k], v, "d", nm, ativo)
    for k, (nm, v) in enumerate(selecao):
        x = 0.5 + k * 1.4 / max(1, len(selecao) - 1) if len(selecao) > 1 else 1.2
        cor = PALETA["um"] if v == 1 else PALETA["zero"]
        ax.plot([x, x], [0, -0.5], color="#555555", lw=1.2)
        ax.add_patch(Circle((x, -0.5), 0.14, fc=cor, ec="#555555", lw=0.8, zorder=3))
        ax.text(x, -0.8, f"{nm}={v}", ha="center", va="center", fontsize=9)
    if ligacao is not None:
        i, o = ligacao
        ax.plot([0.15, 1.2, 2.25], [ye[i] if ne > 1 else h / 2, (ye[i] + ys[o]) / 2, ys[o] if ns > 1 else h / 2],
                color=PALETA["mudou"], lw=2.5)
    ax.set_xlim(-2.0, 4.4)
    ax.set_ylim(-1.1, h + 0.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(titulo, fontsize=11, loc="left")
    return ax


def desenhar_ripple(conta: Conta, titulo: str = ""):
    """Os somadores completos em fila (o menos significativo à direita), com A e B em cima,
    S embaixo e o vai-um entre eles: laranja quando vale 1."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, FancyArrowPatch
    from .numeros import PALETA
    est = conta.tabela                 # [SCk, A, B, Cin, S, Cout], k = 0 (LSB) primeiro
    n = len(est)
    fig, ax = plt.subplots(figsize=(min(16, 2.1 * n + 1.5), 2.8))
    for k, (_, a, b, ci, s, co) in enumerate(est):
        x = (n - 1 - k) * 2.0
        ax.add_patch(Rectangle((x, 0), 1.3, 1.0, fc="#eef4fb", ec="#1f4e79", lw=1.8))
        ax.text(x + 0.65, 0.5, f"SC{k}", ha="center", va="center", fontsize=10, fontweight="bold")
        for dx, nm, v in ((0.35, "A", a), (0.95, "B", b)):
            ax.text(x + dx, 1.35, f"{nm}{k}={v}", ha="center", fontsize=9, color=PALETA["um"] if v else "#666")
            ax.plot([x + dx, x + dx], [1.0, 1.25], color="#555", lw=1)
        ax.plot([x + 0.65, x + 0.65], [0, -0.3], color="#555", lw=1)
        ax.text(x + 0.65, -0.5, f"S{k}={s}", ha="center", fontsize=10, fontweight="bold",
                color=PALETA["um"] if s else "#666")
        cor = PALETA["mudou"] if co else "#999999"
        ax.add_patch(FancyArrowPatch((x, 0.5), (x - 0.7, 0.5), arrowstyle="-|>", mutation_scale=14, color=cor,
                                     lw=2.6 if co else 1.2))
        ax.text(x - 0.35, 0.68, f"C{k + 1}={co}", ha="center", fontsize=8, color=cor)
        if k == 0:
            cor0 = PALETA["mudou"] if ci else "#999999"
            ax.add_patch(FancyArrowPatch((x + 2.0, 0.5), (x + 1.3, 0.5), arrowstyle="-|>", mutation_scale=14,
                                         color=cor0, lw=2.6 if ci else 1.2))
            ax.text(x + 1.65, 0.68, f"C0={ci}", ha="center", fontsize=8, color=cor0)
    ax.set_xlim(-1.0, 2.0 * n + 0.8)
    ax.set_ylim(-0.8, 1.7)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(titulo or "Ripple-carry: o vai-um (laranja = 1) anda da direita para a esquerda", fontsize=11, loc="left")
    return fig


# ------------------------------------------------- exemplo do registro (nb11)
def mostrar_dados(dados: dict):
    """Simula, desenha e explica o exemplo do registro no formato do nb11:
    {"bloco": "decodificador"|"codificador"|"mux"|"mux_gerador"|"demux"|"comparador"|"somador"|
     "somador_subtrator"|"display7", ...}. Campos aceitos (além dos do PLANO): decodificador: "n", "entrada",
    "ativo_baixo", "enable" (0 desliga todas as saídas), "funcoes" ({"M": [mintermos], ...}: decodificador + OR),
    "display7": true com "segmento" (e mintermos/irrelevantes) ou "digito"; codificador: "entradas", "ativo_baixo";
    mux: "dados", "sel"; mux_gerador: "variaveis", "mintermos", "irrelevantes", "metodo"; demux: "d", "sel";
    comparador: "a", "b"; somador: "a", "b", "cin"; somador_subtrator: "a", "b", "M", "bits"."""
    import matplotlib.pyplot as plt
    from .explica import explicar, mostrar_md
    from .numeros import desenhar_grade, mostrar_figura
    b = str(dados.get("bloco", "")).lower()
    ab = bool(dados.get("ativo_baixo", False))
    if b == "display7" or dados.get("display7"):
        if "digito" in dados:
            d = int(dados["digito"])
            r = display7(d, bool(dados.get("anodo_comum", False)))
            desenhar_7seg(d, titulo=f"dígito {d:X}")
            mostrar_figura()
            explicar(f"Dígito {d:X} no display", r.passos)
        seg = dados.get("segmento")
        if seg:
            m, x = mintermos_segmento(seg)
            m = list(dados.get("mintermos", m))
            x = list(dados.get("irrelevantes", x))
            fig, axs = plt.subplots(1, 10, figsize=(11, 2))
            for k in range(10):
                desenhar_7seg(k, axs[k], cor="#2ca02c" if k in m else "#bbbbbb", titulo=f"{k}: {seg}={int(k in m)}")
            mostrar_figura(fig)
            mostrar_md(f"O segmento **{seg}** acende nos dígitos {m}; {x} são irrelevantes (não existem em BCD).")
            from .kmap import karnaugh
            karnaugh(dados.get("variaveis", "DCBA"), m, x).mostrar()
        return
    if b == "decodificador":
        n = int(dados.get("n", len(str(dados.get("entrada", "000")))))
        if dados.get("funcoes"):
            fun = dados["funcoes"]
            vs = str(dados.get("variaveis", "ABCDEFGH"[:n]))
            linhas = []
            for k in range(2 ** n):
                y = decodificador(k, n).resultado
                linhas.append(list(format(k, f"0{n}b")) + [f"Y{k}"] + [int(k in ms) for ms in fun.values()])
                for nome, ms in fun.items():
                    assert int(any(y[i] for i in ms)) == int(k in ms)
            desenhar_grade(linhas, list(vs) + ["saída ativa"] + list(fun),
                           "Decodificador + uma porta OU por função: cada função junta as saídas dos seus mintermos")
            mostrar_figura()
            mostrar_md("  \n".join(f"**{nome}** = OU das saídas " + " + ".join(f"Y{i}" for i in ms) +
                                   f" (Σm({', '.join(map(str, ms))}))" for nome, ms in fun.items()))
            return
        e = str(dados.get("entrada", "0" * n))
        en = int(dados.get("enable", 1))
        r = decodificador(e, n, ab)
        y = r.resultado if en else [1 if ab else 0] * (2 ** n)
        at = 0 if ab else 1
        desenhar_bloco(f"Decodificador {n}→{2 ** n}, entrada {e}" + ("" if en else " (DESABILITADO)") +
                       (" — saídas ativas em 0" if ab else ""),
                       [(f"A{n - 1 - i}", int(c)) for i, c in enumerate(e)] + [("EN", en)],
                       [(f"Y{i}", v, en and v == at) for i, v in enumerate(y)], nome_bloco=f"DEC {n}→{2 ** n}")
        mostrar_figura()
        passos = r.passos if en else [_passo("Habilitação desligada", "EN = 0", "nenhuma saída ativa",
                                             "Com a habilitação desligada, o decodificador ignora a entrada.")]
        explicar(f"Decodificador {n}→{2 ** n}", passos)
        return
    if b == "codificador":
        e = str(dados.get("entradas"))
        r = codificador_prioridade(e, ab)
        N = len(e)
        at = "0" if ab else "1"
        desenhar_bloco("Codificador com prioridade", [(f"I{N - 1 - i}", int(c)) for i, c in enumerate(e)],
                       [(f"Q{len(r.resultado) - 1 - i}", int(c)) for i, c in enumerate(r.resultado)] +
                       [("V", r.extra["V"], True)], ligacao=(e.index(at), 0) if at in e else None,
                       nome_bloco="COD. PRIOR.")
        mostrar_figura()
        explicar(f"Codificador com prioridade, entradas {e}", r.passos)
        return
    if b == "mux" and "mintermos" in dados:      # mux como gerador de função
        dados = {**dados, "bloco": "mux_gerador",
                 "variaveis": dados.get("variaveis") or "ABCDE"[:int(dados.get("n_vars", 3))]}
        b = "mux_gerador"
    if b == "mux" and dados.get("sequencia_sel"):
        d = _lista_bits(dados["dados"])
        linhas = [[s_, f"D{int(s_, 2)}", mux(d, s_).resultado] for s_ in dados["sequencia_sel"]]
        desenhar_grade(linhas, ["seleção", "entrada escolhida", "Y"], "A seleção varrendo as entradas, uma por vez")
        mostrar_figura()
    if b == "mux":
        d = _lista_bits(dados["dados"])
        s = _bits(dados["sel"], max(1, (len(d) - 1).bit_length()))
        r = mux(d, s)
        desenhar_bloco(f"Mux {len(d)}→1", [(f"D{i}", v) for i, v in enumerate(d)], [("Y", r.resultado, True)],
                       [(f"S{len(s) - 1 - i}", int(c)) for i, c in enumerate(s)], ligacao=(int(s, 2), 0),
                       nome_bloco=f"MUX {len(d)}→1")
        mostrar_figura()
        explicar(f"Mux com seleção {s}", r.passos)
        return
    if b == "mux_gerador":
        vs = str(dados.get("variaveis", "ABC"))
        r = mux_gerador(dados.get("mintermos", []), len(vs), list(vs), dados.get("irrelevantes", []),
                        dados.get("metodo", "residuo"))
        desenhar_grade(r.tabela, r.cabecalho, "Cada D_i olha um par de linhas da tabela-verdade")
        mostrar_figura()
        explicar("Mux como gerador de função", r.passos)
        return
    if b == "demux":
        s = str(dados["sel"])
        s = s.rjust(int(dados.get("n_sel", len(s))), "0")
        r = demux(int(dados.get("d", 1)), s, len(s))
        desenhar_bloco(f"Demux 1→{2 ** len(s)}", [("D", int(dados.get("d", 1)))],
                       [(f"Y{i}", v, i == int(s, 2)) for i, v in enumerate(r.resultado)],
                       [(f"S{len(s) - 1 - i}", int(c)) for i, c in enumerate(s)], ligacao=(0, int(s, 2)),
                       nome_bloco="DEMUX")
        mostrar_figura()
        explicar("Demux", r.passos)
        return
    if b == "comparador" and (dados.get("cascata") or dados.get("bits_por_bloco")):
        kb = int(dados.get("bits_por_bloco", 4))
        c = comparador_cascata(dados["a"], dados["b"], kb)
        desenhar_grade([[l[0], l[1], l[2], l[3], l[4], l[5]] for l in c.tabela], c.cabecalho,
                       f"Comparadores de {kb} bits em cascata (o bloco 0 é o menos significativo; laranja = quem decidiu)",
                       destaque=[(i, 3) for i, l in enumerate(c.tabela) if l[3] != "A=B"])
        mostrar_figura()
        explicar(f"Cascata de comparadores de {kb} bits", c.passos)
        return
    if b == "comparador":
        r = comparador(dados["a"], dados["b"])
        a, bb = r.extra["a"], r.extra["b"]
        dec = next((i for i in range(len(a)) if a[i] != bb[i]), None)
        desenhar_grade([list(a), list(bb)], [f"2^{len(a) - 1 - i}" for i in range(len(a))],
                       "A e B: laranja = o primeiro bit diferente (decide)",
                       destaque=[(0, dec), (1, dec)] if dec is not None else [])
        mostrar_figura()
        explicar("Comparador", r.passos)
        return
    if b == "somador":
        r = ripple_carry(dados["a"], dados["b"], int(dados.get("cin", 0)))
        desenhar_ripple(r)
        mostrar_figura()
        explicar("Somador ripple-carry", r.passos)
        return
    if b == "somador_subtrator":
        r = somador_subtrator(dados["a"], dados["b"], int(dados.get("M", 0)), int(dados.get("bits", 4)))
        desenhar_ripple(r, r.extra["operacao"])
        mostrar_figura()
        explicar(r.extra["operacao"], r.passos)
        return
    raise ValueError(f"bloco '{dados.get('bloco')}' desconhecido")
