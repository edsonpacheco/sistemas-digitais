"""Códigos numéricos e não numéricos, passo a passo: BCD 8421, Excesso-3,
Gray (ida e volta), ASCII/Unicode (UTF-8), paridade e Hamming(7,4).

Toda codificação é conferida pela decodificação (ida e volta) antes de ser
devolvida (AssertionError se não bater).
"""
from __future__ import annotations

from .numeros import Conta, _passo
from .aritmetica import limpar

BCD_INVALIDOS = {format(v, "04b") for v in range(10, 16)}


def _digitos_decimais(n) -> str:
    t = str(n).strip().replace(" ", "").replace("_", "")
    if not t.isdigit():
        raise ValueError(f"'{n}' tem de ser um número decimal sem sinal (só dígitos 0 a 9)")
    return t


def _grupos(bits: str, k: int = 4):
    t = limpar(bits)
    if len(t) % k:
        t = t.rjust(-(-len(t) // k) * k, "0")
    return [t[i:i + k] for i in range(0, len(t), k)]


# ------------------------------------------------------------------ BCD
def para_bcd(n) -> Conta:
    """Decimal para BCD 8421: cada dígito decimal vira seus 4 bits."""
    t = _digitos_decimais(n)
    tab = [[d, format(int(d), "04b")] for d in t]
    r = " ".join(x[1] for x in tab)
    p = [_passo("Codificar cada dígito decimal com 4 bits (pesos 8-4-2-1)", t, r,
                "No BCD não se converte o número inteiro: cada dígito decimal é codificado "
                "separadamente, com 4 bits de pesos 8, 4, 2 e 1.")]
    binario = format(int(t), "b")
    p.append(_passo("Comparar com o binário puro", t, f"BCD: {r.replace(' ', '')} ({4 * len(t)} bits) "
                    f"× binário: {binario} ({len(binario)} bits)",
                    "O BCD usa mais bits que o binário puro, porque as combinações 1010 a 1111 nunca "
                    "aparecem; em troca, a conversão para mostrar num display é direta, dígito a dígito."))
    assert de_bcd(r).resultado == int(t)
    return Conta(r, p, tab, ["dígito", "BCD"])


def de_bcd(bits) -> Conta:
    """BCD 8421 para decimal; acusa grupos inválidos (1010 a 1111)."""
    gs = _grupos(bits)
    ruins = [g for g in gs if g in BCD_INVALIDOS]
    if ruins:
        raise ValueError((f"o grupo {ruins[0]} não existe" if len(ruins) == 1 else
                          f"os grupos {', '.join(ruins)} não existem")
                         + " em BCD: os grupos só vão de 0000 (0) a 1001 (9)")
    tab = [[g, int(g, 2)] for g in gs]
    v = int("".join(str(x[1]) for x in tab))
    p = [_passo("Separar em grupos de 4 bits e ler cada um como um dígito", " ".join(gs), v,
                "Cada grupo de 4 bits é um dígito decimal, de 0000 (0) a 1001 (9).")]
    return Conta(v, p, tab, ["grupo", "dígito"])


def somar_bcd(a, b) -> Conta:
    """Soma em BCD, dígito a dígito da direita: soma binária de 4 bits mais o vai-um; se passar de 9 (ou der
    vai-um), soma 0110 (seis) e leva 1 para o dígito seguinte. tabela: uma linha por dígito, da direita:
    [A, B, vai-um que entra, soma binária (5 bits), corrige?, dígito BCD, vai-um que sai]."""
    ta, tb = _digitos_decimais(a), _digitos_decimais(b)
    n = max(len(ta), len(tb))
    ta, tb = ta.rjust(n, "0"), tb.rjust(n, "0")
    tab, vai, saida = [], 0, []
    for da, db in zip(reversed(ta), reversed(tb)):
        s = int(da) + int(db) + vai
        cor = s > 9
        r = (s + 6) & 0xF if cor else s
        tab.append([da, db, vai, format(s, "05b"), cor, format(r, "04b"), int(cor)])
        saida.append(format(r, "04b"))
        vai = int(cor)
    if vai:
        saida.append("0001")
    res = " ".join(reversed(saida))
    p = [_passo("Somar dígito a dígito, da direita, e corrigir com 0110 quando passa de 9", f"{ta} + {tb}", res,
                "Os grupos 1010 a 1111 não existem em BCD: somar seis pula esses seis códigos e gera o vai-um.")]
    assert de_bcd(res).resultado == int(ta) + int(tb)
    return Conta(res, p, tab, ["A", "B", "vai-um", "soma", "corrige", "BCD", "vai-um final"])


# ------------------------------------------------------------- Excesso-3
def para_excesso3(n) -> Conta:
    """Decimal para Excesso-3: cada dígito d vira o binário de d + 3 (4 bits)."""
    t = _digitos_decimais(n)
    tab = [[d, int(d) + 3, format(int(d) + 3, "04b")] for d in t]
    r = " ".join(x[2] for x in tab)
    p = [_passo("Somar 3 a cada dígito e escrever em 4 bits", t, r,
                "O Excesso-3 é o BCD de (dígito + 3). Vantagem: o código de 9 - d é o complemento "
                "de 1 do código de d (autocomplementar), o que simplifica a subtração decimal.")]
    assert de_excesso3(r).resultado == int(t)
    return Conta(r, p, tab, ["dígito", "dígito+3", "Excesso-3"])


def de_excesso3(bits) -> Conta:
    gs = _grupos(bits)
    for g in gs:
        if not 3 <= int(g, 2) <= 12:
            raise ValueError(f"o grupo {g} não existe em Excesso-3 (vai de 0011 a 1100)")
    tab = [[g, int(g, 2), int(g, 2) - 3] for g in gs]
    v = int("".join(str(x[2]) for x in tab))
    p = [_passo("Ler cada grupo e subtrair 3", " ".join(gs), v, "Desfaz o 'excesso' de 3 em cada dígito.")]
    return Conta(v, p, tab, ["grupo", "valor", "dígito"])


# ------------------------------------------------------------------ Gray
def bin_para_gray(bits) -> Conta:
    """Binário para Gray: o MSB é copiado; cada outro bit de Gray é o XOR do bit
    binário correspondente com o bit binário à sua esquerda."""
    b = limpar(bits)
    g = b[0]
    p = [_passo("Copiar o bit mais significativo", b, g, "O bit mais à esquerda é igual nos dois códigos.")]
    for i in range(1, len(b)):
        gi = str(int(b[i - 1]) ^ int(b[i]))
        g += gi
        p.append(_passo(f"Bit {len(b) - 1 - i} do Gray", f"b{len(b) - i} ⊕ b{len(b) - 1 - i} = {b[i - 1]} ⊕ {b[i]}",
                        gi, "XOR: dá 1 quando os dois bits vizinhos do binário são diferentes."))
    assert gray_para_bin(g).resultado == b
    assert int(g, 2) == int(b, 2) ^ (int(b, 2) >> 1)
    return Conta(g, p)


def gray_para_bin(bits) -> Conta:
    """Gray para binário: o MSB é copiado; cada outro bit binário é o XOR do bit
    de Gray correspondente com o bit BINÁRIO recém-obtido à sua esquerda."""
    g = limpar(bits)
    b = g[0]
    p = [_passo("Copiar o bit mais significativo", g, b, "O bit mais à esquerda é igual nos dois códigos.")]
    for i in range(1, len(g)):
        bi = str(int(b[i - 1]) ^ int(g[i]))
        b += bi
        p.append(_passo(f"Bit {len(g) - 1 - i} do binário", f"b{len(g) - i} ⊕ g{len(g) - 1 - i} = {b[i - 1]} ⊕ {g[i]}",
                        bi, "Na volta, o XOR é com o bit BINÁRIO já calculado à esquerda (não com o Gray)."))
    return Conta(b, p)


def sequencia_gray(n: int) -> list:
    """Os 2^n códigos Gray de n bits, em ordem; dois vizinhos (inclusive o último
    e o primeiro) diferem em exatamente um bit."""
    seq = [format(i ^ (i >> 1), f"0{n}b") for i in range(2 ** n)]
    for x, y in zip(seq, seq[1:] + seq[:1]):
        assert sum(a != b for a, b in zip(x, y)) == 1
    return seq


# ------------------------------------------------------------ ASCII/Unicode
def texto_para_codigos(texto: str) -> Conta:
    """Cada caractere: ponto de código Unicode (U+XXXX), ASCII em 7 bits (se
    houver) e os bytes UTF-8 em hexadecimal e binário."""
    tab, p = [], []
    for ch in texto:
        cp = ord(ch)
        utf8 = ch.encode("utf-8")
        asc = format(cp, "07b") if cp < 128 else "(fora do ASCII)"
        tab.append([repr(ch)[1:-1] if ch.isspace() else ch, cp, f"U+{cp:04X}", asc,
                    " ".join(f"{x:02X}" for x in utf8), " ".join(f"{x:08b}" for x in utf8)])
    nao_ascii = [c for c in texto if ord(c) >= 128]
    p.append(_passo("Procurar cada caractere na tabela", repr(texto),
                    " ".join(f"{r[1]}" for r in tab),
                    "Cada caractere tem um número (ponto de código). Os 128 primeiros (0 a 127) são o "
                    "ASCII, que cabe em 7 bits."))
    p.append(_passo("Codificar em UTF-8", repr(texto), " | ".join(r[4] for r in tab),
                    "No UTF-8, caracteres ASCII ocupam 1 byte (igual ao ASCII); os demais usam 2 a 4 bytes."
                    + (f" Aqui, {''.join(nao_ascii)!r} não é ASCII e ocupa mais de um byte." if nao_ascii else "")))
    assert b"".join(c.encode("utf-8") for c in texto).decode("utf-8") == texto
    return Conta([r[1] for r in tab], p, tab, ["caractere", "decimal", "Unicode", "ASCII (7 bits)",
                                                "UTF-8 (hex)", "UTF-8 (bits)"])


def ascii_para_texto(bits) -> Conta:
    """Grupos de 7 ou 8 bits (separados por espaço) para texto ASCII."""
    gs = str(bits).split()
    tab = []
    for g in gs:
        g = limpar(g)
        v = int(g, 2)
        if v > 127:
            raise ValueError(f"{g} = {v} não é ASCII (vai de 0 a 127)")
        tab.append([g, v, chr(v)])
    t = "".join(r[2] for r in tab)
    return Conta(t, [_passo("Ler cada grupo como número e procurar na tabela ASCII", " ".join(gs), repr(t),
                            "Cada grupo de bits é o código de um caractere.")], tab, ["bits", "decimal", "caractere"])


# ------------------------------------------------------------- paridade
def bit_paridade(bits, tipo: str = "par") -> int:
    """Bit que deixa o total de 1s par ('par') ou ímpar ('impar')."""
    t = limpar(bits)
    uns = t.count("1")
    return uns % 2 if tipo == "par" else 1 - uns % 2


def gerar_paridade(bits, tipo: str = "par") -> Conta:
    """Acrescenta o bit de paridade à esquerda da palavra."""
    tipo = "impar" if tipo.startswith("í") or tipo.startswith("i") else "par"
    t = limpar(bits)
    uns = t.count("1")
    p = bit_paridade(t, tipo)
    r = str(p) + t
    nome = "par" if tipo == "par" else "ímpar"
    passos = [
        _passo("Contar os 1s da palavra", t, f"{uns} uns", "A paridade só depende de quantos bits valem 1."),
        _passo(f"Escolher o bit de paridade ({nome})", f"{uns} uns", f"P = {p}",
               f"Na paridade {nome}, o total de 1s (contando o bit P) tem de ser {nome}: "
               f"{uns} + {p} = {uns + p}."),
        _passo("Transmitir P junto com a palavra", t, r, "O bit P vai na frente (à esquerda) da palavra."),
    ]
    assert (r.count("1") % 2 == 0) == (tipo == "par")
    return Conta(r, passos)


def verificar_paridade(bits, tipo: str = "par") -> Conta:
    """Confere uma palavra recebida (já com o bit de paridade)."""
    tipo = "impar" if tipo.startswith("í") or tipo.startswith("i") else "par"
    t = limpar(bits)
    uns = t.count("1")
    ok = (uns % 2 == 0) == (tipo == "par")
    nome = "par" if tipo == "par" else "ímpar"
    p = [_passo("Contar os 1s recebidos (incluindo P)", t, f"{uns} uns",
                f"Na paridade {nome}, o total recebido tem de ser {nome}."),
         _passo("Decidir", f"{uns} uns", "OK (nenhum erro detectado)" if ok else "ERRO detectado",
                "Um número ímpar de bits trocados muda a paridade e é detectado; mas dois bits trocados "
                "se cancelam e passam despercebidos. A paridade detecta, mas não diz QUAL bit errou.")]
    return Conta(ok, p)


# ---------------------------------------------------------- Hamming(7,4)
# posições 1..7: p1 p2 d1 p4 d2 d3 d4 (convenção clássica, posição = número do bit)
_H_COBRE = {1: (1, 3, 5, 7), 2: (2, 3, 6, 7), 4: (4, 5, 6, 7)}


def hamming74_codificar(dados) -> Conta:
    """Codifica 4 bits de dados (d1 d2 d3 d4) em 7 bits p1 p2 d1 p4 d2 d3 d4,
    com paridade par em cada grupo."""
    d = limpar(dados)
    if len(d) != 4:
        raise ValueError("Hamming(7,4) codifica exatamente 4 bits de dados")
    c = [None] * 8
    c[3], c[5], c[6], c[7] = (int(x) for x in d)
    passos = [_passo("Colocar os dados nas posições 3, 5, 6 e 7", d,
                     "p1 p2 " + d[0] + " p4 " + " ".join(d[1:]),
                     "As posições que são potência de 2 (1, 2, 4) ficam para os bits de paridade.")]
    for p, grupo in _H_COBRE.items():
        outros = [q for q in grupo if q != p]
        c[p] = sum(c[q] for q in outros) % 2
        passos.append(_passo(f"Calcular p{p} (cobre as posições {', '.join(map(str, grupo))})",
                             " ⊕ ".join(str(c[q]) for q in outros), f"p{p} = {c[p]}",
                             f"p{p} cobre as posições cujo número, em binário, tem o bit de peso {p} "
                             f"ligado; ele deixa par a quantidade de 1s do grupo."))
    r = "".join(str(c[i]) for i in range(1, 8))
    passos.append(_passo("Montar a palavra-código", d, r, "Ordem: p1 p2 d1 p4 d2 d3 d4."))
    assert hamming74_decodificar(r).resultado == d
    return Conta(r, passos)


def hamming74_decodificar(palavra) -> Conta:
    """Recalcula as 3 paridades; a síndrome (s4 s2 s1) é a posição do bit errado
    (0 = sem erro). Corrige um erro e devolve os 4 bits de dados."""
    w = limpar(palavra)
    if len(w) != 7:
        raise ValueError("a palavra de Hamming(7,4) tem 7 bits")
    c = [None] + [int(x) for x in w]
    passos, sind = [], 0
    for p, grupo in _H_COBRE.items():
        s = sum(c[q] for q in grupo) % 2
        sind += p * s
        passos.append(_passo(f"Conferir o grupo de p{p} (posições {', '.join(map(str, grupo))})",
                             " ⊕ ".join(str(c[q]) for q in grupo), f"s{p} = {s}",
                             "s = 0: o grupo tem paridade par, como foi enviado; s = 1: há erro no grupo."))
    if sind:
        c[sind] ^= 1
        corr = "".join(str(c[i]) for i in range(1, 8))
        passos.append(_passo("Ler a síndrome e corrigir", f"s4 s2 s1 = {sind:03b}",
                             f"bit {sind} invertido: {w} → {corr}",
                             f"A síndrome, lida como número binário, aponta a posição errada: {sind}. "
                             f"Inverter esse bit desfaz a troca."))
    else:
        corr = w
        passos.append(_passo("Ler a síndrome", "s4 s2 s1 = 000", "sem erro",
                             "Todos os grupos conferem: nenhum erro de um bit."))
    d = "".join(str(c[i]) for i in (3, 5, 6, 7))
    passos.append(_passo("Extrair os dados (posições 3, 5, 6, 7)", corr, d, "Os bits de paridade são descartados."))
    return Conta(d, passos, extra={"sindrome": sind, "corrigida": corr})


def desenhar_gray(n: int, destaque=None, titulo: str = ""):
    """Contagem em binário e em Gray, lado a lado; em cada linha, os bits que mudaram
    em relação à linha de cima ficam contornados em laranja (em Gray, sempre um só)."""
    from .numeros import desenhar_grade
    seq = sequencia_gray(n)
    linhas, dest = [], []
    for k in range(2 ** n):
        b = format(k, f"0{n}b")
        linhas.append([k, *b, "", *seq[k]])
        if k:
            bp, gp = format(k - 1, f"0{n}b"), seq[k - 1]
            dest += [(k, 1 + j) for j in range(n) if b[j] != bp[j]]
            dest += [(k, 2 + n + j) for j in range(n) if seq[k][j] != gp[j]]
    cab = ["decimal"] + [f"b{n - 1 - j}" for j in range(n)] + [""] + [f"g{n - 1 - j}" for j in range(n)]
    return desenhar_grade(linhas, cab, titulo or f"Binário × Gray com {n} bits (laranja = bit que mudou)",
                          destaque=dest, destaque_linhas={destaque} if destaque is not None else ())


def desenhar_paridade(palavra: str, tipo: str = "par", trocados=(), titulo: str = ""):
    """A palavra com o bit de paridade (P) e, se houver, os bits trocados pelo ruído em vermelho."""
    from .numeros import desenhar_grade
    w = limpar(palavra)
    cab = ["P"] + [f"d{len(w) - 2 - j}" for j in range(len(w) - 1)] + ["nº de 1s"]
    return desenhar_grade([list(w) + [w.count("1")]], cab, titulo, erro=[(0, j) for j in trocados])


def paridade_de_texto(texto: str, tipo: str = "par") -> Conta:
    """Paridade de cada caractere de um texto em ASCII de 7 bits, com o bit de paridade à esquerda (como na aula):
    letra, ASCII, quantidade de 1s, bit de paridade e o byte enviado (em binário e hexadecimal)."""
    tipo = "impar" if tipo.startswith("í") or tipo.startswith("i") else "par"
    linhas, passos = [], []
    for ch in str(texto):
        cp = ord(ch)
        if cp > 127:
            raise ValueError(f"'{ch}' não é ASCII (só os 128 primeiros caracteres têm 7 bits)")
        b7 = format(cp, "07b")
        r = gerar_paridade(b7, tipo).resultado
        linhas.append([ch, b7, b7.count("1"), r[0], r, f"{int(r, 2):02X}"])
        passos.append(_passo(f"Letra {ch}", f"ASCII {b7} ({b7.count('1')} uns)", f"byte {r} = {int(r, 2):02X}",
                             f"Com paridade {'par' if tipo == 'par' else 'ímpar'}, o bit da esquerda é {r[0]}: o total "
                             f"de 1s fica {r.count('1')}, {'par' if tipo == 'par' else 'ímpar'}.", regra="paridade"))
    return Conta(" ".join(l[5] for l in linhas), passos, linhas,
                 ["letra", "ASCII (7 bits)", "uns", "paridade", "byte enviado", "hex"])
