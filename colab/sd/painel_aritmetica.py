"""sd.painel_aritmetica: o painel do nb02_aritmetica (aritmética binária, aulas 03 e 17).

    resolver_aritmetica(exemplos, item, ia=True) -> ATUAL
    meu_aritmetica(conta, bits, com_sinal, ia=True, exemplos=None) -> ATUAL | None
    conferir_aritmetica(ATUAL, resposta)    os bits do resultado (e, se quiser, "estouro" / "sem estouro")
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
A conta armada é uma figura só; cada passo marca em laranja as colunas daquele passo. Um passo por coluna só onde
acontece algo (vai-um ou empresta-um); as colunas sem nada viram um passo. Termos das aulas 03 e 17: conta armada,
coluna, vai-um, empresta-um, complemento de 2 (inverter e somar 1), bit de sinal, faixa de n bits, subtrair é somar
o oposto, estouro ("estouro (overflow)" no primeiro uso), vai-um final não é estouro, deslocar e somar.
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_aritmetica", "meu_aritmetica", "conferir_aritmetica", "painel_aritmetica", "CHAVES",
           "SECAO_CHAVE", "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Aritmética binária: somar e subtrair como na conta armada, com números negativos em complemento de 2"
COTIDIANO = "conta armada do caderno, hodômetro andando para trás, termômetro de rua, copo que transborda"
CHAVES = ["enunciado", "tente", "armar", "coluna_<k>", "colunas", "vai_um_final", "representar", "complemento",
          "somar", "descartar", "estouro", "inverter", "somar1", "faixa", "pesos", "parciais", "final"]
SECAO_CHAVE = {2: "coluna", 3: "coluna", 4: "complemento", 5: "faixa", 6: "somar", 7: "estouro", 8: "parciais"}
CAMPOS_MEU = [
    ("conta", "a conta, com os números em binário (1011 + 0111) ou em decimal (45 - 20; aceita negativos: 5 - 12); "
              "use + para somar, - para subtrair, x para multiplicar; um número só, com sinal, pede a representação: "
              "-0101 (o oposto de 0101, em complemento de 2), -21 (escrever -21 com os bits pedidos) ou 10110100 (que "
              "número é este padrão de bits?)"),
    ("bits", "quantos bits a conta usa (ex.: 8); vazio = o necessário"),
    ("com_sinal", "marque para ler os números com sinal, em complemento de 2"),
]
TETO_COLUNAS = 6


def _grade(tab, cab, titulo, cols=(), vai=True, erro=()):
    from .numeros import desenhar_grade
    return desenhar_grade(tab, cab, titulo, linhas_vai_um={0} if vai else set(), destaque_colunas=set(cols),
                          erro=erro).figure


def _m(x):
    """Número com sinal para o aluno: o sinal de menos de verdade (−5), como nos slides, e não o hífen (-5)."""
    return str(x).replace("-", "−")


def _col(n, k):
    """Índice da coluna de peso 2^k na tabela da conta armada (rótulo, "fora", 2^(n-1) ... 2^0)."""
    return 2 + (n - 1 - k)


def _bits(x, n=None):
    from .aritmetica import limpar
    t = limpar(x)
    return t.rjust(n, "0") if n and len(t) < n else t


def _tipo(d, secao=""):
    """'mult', 'comp', 'faixa', 'c2', 'soma' ou 'sub'."""
    m = re.match(r"\s*(\d+)\.", str(secao or ""))
    sec = int(m.group(1)) if m else 0
    op = str(d.get("operacao", "soma")).lower()
    if op.startswith("mult") or sec == 8:
        return "mult"
    if d.get("ler") is not None:
        return "ler"
    if d.get("complemento_de") or sec == 4:
        return "comp"
    if sec == 5 or d.get("valor") is not None:
        return "faixa"
    if d.get("sinal"):
        return "c2"
    return "sub" if op.startswith("sub") else "soma"


# ------------------------------------------------------------------------------------------- os painéis
def _cabeca(codigo, titulo, origem, contexto, dados, lista):
    P = Painel(codigo, titulo, origem, contexto, dados)
    return P


def _tente(P, lista, o_que):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Faça {o_que} no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


def _armar(P, a, b, n, op_txt, secao):
    from .numeros import desenhar_grade
    cab = [f"2^{k}" for k in range(n - 1, -1, -1)]
    fig = desenhar_grade([list(a), list(b)], cab, f"A {op_txt} B, alinhados pela direita", legenda=False).figure
    P.passo("Armar a conta", fig, chave="armar", secao=secao, alt=f"A = {a} e B = {b}, um embaixo do outro",
            feito=f"Escrevemos A = {a} e B = {b} um embaixo do outro, alinhados pela direita, com {n} bits.",
            porque="Como na **conta armada** do caderno, fazemos coluna a coluna, do menor peso para o maior.",
            repare="Zeros à esquerda não mudam o valor.")


def painel_soma(a, b, n, P, lista, secao="2"):
    """Soma sem sinal, coluna a coluna."""
    from .aritmetica import somar
    a, b = _bits(a, n), _bits(b, n)
    n = max(len(a), len(b))
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    r = somar(a, b)
    c = r.extra["vai_um"]
    _armar(P, a, b, n, "+", secao)
    _tente(P, lista, "a soma")
    tab, cab = r.tabela, r.cabecalho
    ativas = [k for k in range(n) if c[k] or c[k + 1]]
    quietas = [k for k in range(n) if k not in ativas]
    for k in ativas[:TETO_COLUNAS]:
        x, y = int(a[n - 1 - k]), int(b[n - 1 - k])
        tot = x + y + c[k]
        P.passo(f"Coluna de peso 2^{k}", _grade(tab, cab, "A conta armada", [_col(n, k)]), chave=f"coluna_{k}",
                secao=secao, alt=f"A conta armada com a coluna de peso 2^{k} destacada",
                feito=f"Na coluna de peso 2^{k}: {x} + {y} + vai-um {c[k]} = {tot} = ({c[k + 1]}{tot % 2})₂: escreve "
                      f"**{tot % 2}**, vai **{c[k + 1]}**.",
                porque=("Em binário 1 + 1 = 10: o bit da coluna é o resto e o 1 é o **vai-um** para a coluna "
                        "seguinte." if tot >= 2 else "A soma da coluna cabe em um bit: não sai vai-um."),
                repare="O vai-um aparece em cima da coluna que o recebe (em laranja).")
    resto = ativas[TETO_COLUNAS:] + quietas
    if resto:
        P.passo(_pl(len(quietas), "A coluna sem vai-um", "As colunas sem vai-um") if not ativas[TETO_COLUNAS:]
                else "As outras colunas", _grade(tab, cab, "A conta armada", [_col(n, k) for k in resto]),
                chave="colunas", secao=secao,
                feito="Nas colunas destacadas não entra nem sai vai-um: cada uma é só 0 + 0 = 0 ou 0 + 1 = 1.",
                porque="Sem vai-um, cada coluna se resolve sozinha.", repare="O resultado dessas colunas é o bit de A ou de B.")
    if c[n]:
        P.passo("O vai-um que sobra", _grade(tab, cab, "A conta armada", [1]), chave="vai_um_final", secao=secao,
                feito=f"Sobrou vai-um na última coluna: o resultado precisou de {n + 1} bits.",
                porque="Sem sinal, o vai-um final é um bit a mais do número.",
                repare=f"Num circuito de {n} bits, ele sai pelo fio do vai-um: o resultado não cabe em {n} bits.")
    va, vb, vr = int(a, 2), int(b, 2), int(r.resultado, 2)
    P.passo("O resultado", _grade(tab, cab, "A conta armada", []), chave="final", secao=secao,
            resultado=f"{a} + {b} = {r.resultado} ({va} + {vb} = {vr})",
            feito=f"A soma é {r.resultado}. Em decimal: {va} + {vb} = {vr}.",
            porque="O programa conferiu a conta com a soma dos números inteiros.",
            repare=_pl(sum(c[1:]), "Saiu vai-um de 1 coluna.", f"Saiu vai-um de {sum(c[1:])} colunas."))
    P.aposta("quantas colunas vão mandar vai-um para a próxima?", ["0", "1", "2", "3", "4", "5 ou mais"],
             certo=str(min(sum(c[1:]), 5)) if sum(c[1:]) < 5 else "5 ou mais", revela_em=P.indice("final"))
    return {"tipo": "soma", "a": a, "b": b, "n": n, "resultado": r.resultado}


def painel_sub(a, b, n, P, lista, secao="3"):
    from .aritmetica import subtrair
    a, b = _bits(a, n), _bits(b, n)
    n = max(len(a), len(b))
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    r = subtrair(a, b)
    emp = r.extra["empresta"]
    _armar(P, a, b, n, "−", secao)
    _tente(P, lista, "a subtração")
    tab, cab = r.tabela, r.cabecalho
    ativas = [k for k in range(n) if emp[k] or emp[k + 1]]
    for k in ativas[:TETO_COLUNAS]:
        x, y, e = int(a[n - 1 - k]), int(b[n - 1 - k]), emp[k]
        pede = emp[k + 1]
        P.passo(f"Coluna de peso 2^{k}", _grade(tab, cab, "A subtração armada", [_col(n, k)]), chave=f"coluna_{k}",
                secao=secao,
                feito=(f"{x} − {y} − {e} não dá: pedimos emprestado 1 da coluna seguinte, que aqui vale 2: "
                       f"{x} + 2 − {y} − {e} = **{x + 2 - y - e}**." if pede else
                       f"{x} − {y} − {e} = **{x - y - e}**, sem pedir emprestado."),
                porque="É o **empresta-um**, como no decimal: a coluna da esquerda fica devendo 1.",
                repare="O que cada coluna ficou devendo aparece em cima dela (em laranja).")
    outras = [k for k in range(n) if k not in ativas[:TETO_COLUNAS]]
    if outras:
        P.passo("As outras colunas", _grade(tab, cab, "A subtração armada", [_col(n, k) for k in outras]),
                chave="colunas", secao=secao, feito="Nas colunas destacadas não houve empresta-um.",
                porque="Cada uma se resolve sozinha: 1 − 0 = 1, 1 − 1 = 0, 0 − 0 = 0.", repare="Confira coluna a coluna.")
    va, vb = int(a, 2), int(b, 2)
    neg = r.extra["negativo"]
    P.passo("O resultado", _grade(tab, cab, "A subtração armada", [1] if neg else []), chave="final", secao=secao,
            resultado=f"{a} − {b} = {r.resultado} ({va} − {vb} = {_m(va - vb)})",
            feito=(f"Sobrou um empresta-um: B era maior que A. Os {n} bits {r.resultado} são o complemento de 2 de "
                   f"{vb - va}: valem {_m(va - vb)} lidos com sinal." if neg else
                   f"A diferença é {r.resultado}: {va} − {vb} = {_m(va - vb)}."),
            porque="O programa conferiu a conta com a subtração dos números inteiros.",
            repare="Quando B > A, a subtração direta já entrega o número negativo em complemento de 2." if neg else
                   "Sem empresta-um no fim: o resultado é positivo.")
    P.aposta("vai sobrar empresta-um no fim?", ["sim", "não"], certo="sim" if neg else "não",
             revela_em=P.indice("final"))
    return {"tipo": "sub", "a": a, "b": b, "n": n, "resultado": r.resultado}


def painel_c2(a, b, n, sub, P, lista, secao="6"):
    from .aritmetica import somar_c2, subtrair_c2, interpretar, inverter, faixa, complemento2
    from .numeros import desenhar_grade
    a, b = _bits(a, n), _bits(b, n)
    va, vb = interpretar(a, "c2").resultado, interpretar(b, "c2").resultado
    lo, hi = faixa(n, "c2")
    cab = [f"2^{k}" for k in range(n - 1, -1, -1)]
    P.passo("Escrever A e B com n bits", desenhar_grade([list(a), list(b)], cab, f"A = {_m(va)} e B = {_m(vb)} em "
                                                        f"complemento de 2", destaque_colunas={0}, legenda=False).figure,
            chave="representar", secao="5",
            feito=f"A = {_m(va)} e B = {_m(vb)} ficaram {a} e {b} com {n} bits.",
            porque=f"Em **complemento de 2** com {n} bits cabem os números de {_m(lo)} a {hi}; o bit da esquerda é o "
                   f"**bit de sinal** e pesa −2^{n - 1}.",
            repare="Negativo começa com 1; positivo, com 0 (coluna em laranja).")
    _tente(P, lista, "a conta")
    if sub:
        inv, c2 = inverter(b), complemento2(b).resultado
        P.passo("−B: inverter e somar 1", desenhar_grade([list(b), list(inv), list(c2)], cab,
                                                         "B, B invertido e B invertido + 1", destaque_linhas={1},
                                                         legenda=False).figure,
                chave="complemento", secao="4",
                feito=f"Invertemos todos os bits de B e somamos 1: {b} → {inv} → {c2}, que vale {_m(-vb)}.",
                porque="**Subtrair é somar o oposto**: −B é 'inverter e somar 1'. O circuito inverte B e põe o 1 como "
                       "vai-um inicial.",
                repare="Atalho para conferir: da direita, copie até o primeiro 1 e inverta o resto.")
    r = (subtrair_c2 if sub else somar_c2)(a, b, n)
    c = r.extra["vai_um"]
    tab, cabc = r.tabela, r.cabecalho
    P.passo("Somar coluna a coluna", _grade(tab, cabc, "A + B invertido + 1" if sub else "A + B", []), chave="somar",
            secao=secao,
            feito="Somamos coluna a coluna, como sempre, inclusive o bit de sinal" + (", com o 1 de −B entrando como "
                  "vai-um inicial." if sub else "."),
            porque="Em complemento de 2 o **mesmo somador** serve para positivos e negativos.",
            repare="Os vai-uns estão em laranja, em cima das colunas.")
    P.passo("Descartar o vai-um final", _grade(tab, cabc, "O vai-um que sai do bit de sinal", [1]), chave="descartar",
            secao=secao,
            feito=f"O vai-um que saiu do bit de sinal ({c[n]}) foi descartado: o resultado é {r.resultado}.",
            porque=f"Trabalhamos com {n} bits; o resultado é só o que cabe neles.",
            repare="**Vai-um final não é estouro**: ele pode valer 1 com o resultado certo.")
    ov = r.extra["overflow"]
    P.passo("Verificar o estouro", _grade(tab, cabc, "Os vai-uns do bit de sinal", [1, 2]), chave="estouro", secao="7",
            feito=(f"Entra {c[n - 1]} e sai {c[n]} do bit de sinal: diferentes, **estouro (overflow)**: o certo seria "
                   f"{_m(r.extra['verdadeiro'])}, que não cabe em {n} bits." if ov else
                   f"Entra {c[n - 1]} e sai {c[n]} do bit de sinal: iguais, **sem estouro (overflow)**."),
            porque="Regra dos vai-uns: dá o mesmo que a regra dos sinais (duas parcelas de mesmo sinal com resultado de "
                   "sinal trocado).",
            repare=(f"Com estouro, os bits obtidos valem {_m(r.extra['valor'])}: um número errado." if ov else
                    f"O resultado {r.resultado} vale {_m(r.extra['valor'])}, que é o certo."))
    op = "−" if sub else "+"
    P.passo("O resultado", _grade(tab, cabc, "A conta completa", []), chave="final", secao=secao,
            resultado=f"{_m(va)} {op} {vb if vb >= 0 else f'({_m(vb)})'} → {r.resultado} = {_m(r.extra['valor'])}"
                      + (" (estouro)" if ov else ""),
            feito=f"A conta deu {r.resultado}, que lido com sinal vale {_m(r.extra['valor'])}"
                  + (f"; o certo seria {_m(r.extra['verdadeiro'])}." if ov else "."),
            porque="O programa conferiu com a conta dos números inteiros e com as duas regras de estouro.",
            repare=f"A faixa de {n} bits vai de {_m(lo)} a {hi}.")
    P.aposta("a conta vai dar estouro?", ["sim", "não"], certo="sim" if ov else "não", revela_em=P.indice("estouro"))
    return {"tipo": "c2", "a": a, "b": b, "n": n, "resultado": r.resultado, "estouro": ov}


def painel_comp(x, n, P, lista, secao="4"):
    """Complemento de 2 de x (o número −x)."""
    from .aritmetica import inverter, complemento2, interpretar, somar
    from .numeros import desenhar_grade
    x = _bits(x, n)
    n = len(x)
    inv, c2 = inverter(x), complemento2(x).resultado
    vx = int(x, 2)
    cab = [f"2^{k}" for k in range(n - 1, -1, -1)]
    P.passo("O número", desenhar_grade([list(x)], cab, f"{x} = {vx}", legenda=False).figure, chave="enunciado",
            feito=f"Queremos escrever −{vx} com {n} bits, a partir de {vx} = {x}.",
            porque="O circuito só tem 0 e 1: o sinal tem de virar bits também.",
            repare="O bit da esquerda vai dizer o sinal.")
    _tente(P, lista, "o complemento de 2")
    P.passo("Inverter todos os bits", desenhar_grade([list(x), list(inv)], cab, "x e x invertido",
                                                     destaque_linhas={1}, legenda=False).figure,
            chave="inverter", secao=secao, feito=f"Cada 0 virou 1 e cada 1 virou 0: {x} → {inv}.",
            porque="Isto é o **complemento de 1**.", repare="É o que uma porta NOT faz em cada bit.")
    P.passo("Somar 1", desenhar_grade([list(x), list(inv), list(c2)], cab, "x, invertido e invertido + 1",
                                      destaque_linhas={2}, legenda=False).figure,
            chave="complemento", secao=secao,
            feito=f"Somamos 1: {inv} + 1 = **{c2}**.",
            porque="**Complemento de 2** é inverter e somar 1; o vai-um que passar de n bits é descartado.",
            repare="Atalho para conferir: da direita, copie até o primeiro 1 (inclusive) e inverta o resto.")
    s = somar(x, c2).resultado
    P.passo("Conferir: x + (−x) = 0", desenhar_grade([list(x), list(c2), list(s[-n:])], cab, "x + complemento de 2",
                                                    destaque_linhas={2}, legenda=False).figure,
            chave="final", secao=secao, resultado=f"−{vx} com {n} bits = {c2}",
            feito=f"{x} + {c2} = {s}; jogando fora o bit que passou de {n} bits, sobra {s[-n:]}.",
            porque="Somar um número com o seu oposto tem de dar zero: é isso que faz o complemento de 2 funcionar.",
            repare=f"Lido com sinal, {c2} vale {_m(interpretar(c2, 'c2').resultado)}.")
    P.aposta(f"−{vx} em {n} bits começa com qual bit?", ["0", "1"], certo=c2[0], revela_em=P.indice("complemento"))
    return {"tipo": "comp", "x": x, "n": n, "resultado": c2}


def painel_faixa(valor, n, P, lista, secao="5"):
    from .aritmetica import representar, faixa
    from .numeros import desenhar_grade
    lo, hi = faixa(n, "c2")
    if not lo <= valor <= hi:
        raise ErroAluno(f"{_m(valor)} não cabe em {n} bits com sinal: a faixa vai de {_m(lo)} a {hi}. Use mais bits.")
    r = representar(valor, n, "c2")
    if lista:
        P.passo("O número e os bits", None, chave="enunciado",
                feito=f"Queremos escrever {_m(valor)} com {n} bits, com sinal.",
                porque="Com sinal, o bit da esquerda diz se o número é negativo.",
                repare="Primeiro confira se o número cabe nos bits.")
    P.passo("A faixa de n bits", None, chave="faixa", secao=secao,
            corpo_html=tabela_html(["bits", "sem sinal", "complemento de 2"],
                                   [[k, f"0 a {2 ** k - 1}", f"−{2 ** (k - 1)} a {2 ** (k - 1) - 1}"]
                                    for k in sorted({4, 8, n})], {sorted({4, 8, n}).index(n): "repare"}),
            feito=f"Com {n} bits em **complemento de 2** cabem os números de {_m(lo)} a {hi}.",
            porque=f"Com n bits há 2^n padrões; metade fica para os negativos: de −2^{n - 1} a 2^{n - 1} − 1.",
            repare=f"{_m(valor)} {'cabe' if lo <= valor <= hi else 'não cabe'} em {n} bits.")
    _tente(P, lista, "a representação")
    cab = [f"2^{k}" for k in range(n - 1, -1, -1)]
    P.passo("Escrever o número", desenhar_grade([list(r.resultado)], cab, f"{_m(valor)} com {n} bits",
                                                destaque_colunas={0}, legenda=False).figure,
            chave="final", secao=secao, resultado=f"{_m(valor)} com {n} bits = {r.resultado}",
            feito=(f"O módulo, {abs(valor)}, em binário, depois inverter e somar 1: **{r.resultado}**." if valor < 0 else
                   f"{valor} positivo: o próprio binário, com bit de sinal 0: **{r.resultado}**."),
            porque="Positivo: o binário comum. Negativo: o **complemento de 2** do módulo.",
            repare="O bit de sinal está em laranja.")
    return {"tipo": "faixa", "valor": valor, "n": n, "resultado": r.resultado}


def painel_ler(x, com_sinal, P, lista, secao="5"):
    """Que número é este padrão de bits? Com sinal, o bit da esquerda pesa −2^(n−1)."""
    from .aritmetica import inverter, complemento2
    from .numeros import desenhar_grade
    x = str(x)
    n = len(x)
    cab = [f"2^{k}" for k in range(n - 1, -1, -1)]
    pesos = [(-(2 ** (n - 1)) if (com_sinal and i == 0) else 2 ** (n - 1 - i)) for i in range(n)]
    v = sum(p for p, b in zip(pesos, x) if b == "1")
    P.passo("O padrão de bits", desenhar_grade([list(x)], cab, f"{x}, {n} bits", destaque_colunas={0},
                                               legenda=False).figure, chave="enunciado",
            feito=f"Que número é {x}, lido {'com sinal (complemento de 2)' if com_sinal else 'sem sinal'}?",
            porque="Os mesmos bits valem números diferentes conforme a leitura: com sinal ou sem sinal.",
            repare=f"O bit da esquerda, em laranja, é {x[0]}" + (": é o bit de sinal." if com_sinal else "."))
    _tente(P, lista, "a leitura")
    termos = [f"{p}" for p, b in zip(pesos, x) if b == "1"] or ["0"]
    P.passo("Somar os pesos", None, chave="pesos", secao=secao,
            corpo_html=tabela_html(["bit"] + [f"{'−' if (com_sinal and i == 0) else ''}2^{n - 1 - i}"
                                              for i in range(n)],
                                   [["valor"] + list(x), ["peso"] + [str(p) for p in pesos]], {0: "repare"}),
            feito=f"Somamos os pesos dos bits 1: {' + '.join(termos).replace('-', '−')} = **{str(v).replace('-', '−')}**.",
            porque=("Em **complemento de 2**, o bit de sinal pesa −2^(n−1); os outros pesam o mesmo que sem sinal."
                    if com_sinal else "Sem sinal, cada bit pesa uma potência de 2, como na mudança de base."),
            repare=("Bit de sinal 1: o número é negativo." if com_sinal and x[0] == "1" else
                    "Bit da esquerda 0: o número é positivo nas duas leituras." if x[0] == "0" else
                    f"Com sinal, este mesmo padrão valeria {_m(v - 2 ** n)}."))
    if com_sinal and x[0] == "1":
        c2 = complemento2(x).resultado
        P.passo("Conferir pelo oposto", desenhar_grade([list(x), list(inverter(x)), list(c2)], cab,
                                                       "x, invertido e invertido + 1", destaque_linhas={2},
                                                       legenda=False).figure,
                chave="complemento", secao="4. Complemento de 1 e complemento de 2",
                feito=f"Invertendo e somando 1: {x} → {c2} = {int(c2, 2)}. Então {x} é −{int(c2, 2)}.",
                porque="O complemento de 2 de um negativo dá o seu módulo.",
                repare="Os dois caminhos têm de dar o mesmo número.")
    P.passo("O número", None, chave="final", secao=secao, resultado=f"{x} = {_m(v)}",
            feito=f"{x} lido {'com sinal' if com_sinal else 'sem sinal'} vale **{str(v).replace('-', '−')}**.",
            porque=f"Com {n} bits, a faixa vai de −{2 ** (n - 1)} a {2 ** (n - 1) - 1} com sinal e de 0 a "
                   f"{2 ** n - 1} sem sinal.",
            repare=(f"Sem sinal, o mesmo padrão valeria {int(x, 2)}." if com_sinal else
                    f"Com sinal, o mesmo padrão valeria {_m(v - 2 ** n if x[0] == '1' else v)}."))
    if com_sinal:
        P.aposta(f"{x}, lido com sinal, é positivo ou negativo?", ["positivo", "negativo"],
                 certo="negativo" if x[0] == "1" else "positivo", revela_em=P.indice("pesos"))
    return {"tipo": "ler", "x": x, "n": n, "valor": v, "com_sinal": bool(com_sinal), "resultado": str(v)}


def painel_mult(a, b, P, lista, secao="8"):
    from .aritmetica import multiplicar, limpar
    from .numeros import desenhar_grade
    a, b = limpar(a).lstrip("0") or "0", limpar(b).lstrip("0") or "0"
    r = multiplicar(a, b)
    pp = r.extra["parciais"]
    w = max(len(x) for x in pp + [r.resultado])
    lin = [list(a.rjust(w))] + [list(x.rjust(w)) for x in pp] + [list(r.resultado.rjust(w))]
    P.passo("Os dois números", desenhar_grade([list(a.rjust(w)), list(b.rjust(w))], None, f"A = {a} e B = {b}",
                                              legenda=False).figure, chave="enunciado",
            feito=f"Vamos multiplicar A = {a} ({int(a, 2)}) por B = {b} ({int(b, 2)}).",
            porque="Multiplicar por um bit é fácil: por 1 copia, por 0 dá zero.",
            repare=f"B tem {len(b)} bits: serão {len(b)} linhas de produto parcial.")
    _tente(P, lista, "a multiplicação")
    P.passo("Produtos parciais", desenhar_grade(lin, None, f"{a} × {b}: uma linha por bit de B",
                                                destaque_linhas=set(range(1, len(pp) + 1)), legenda=False).figure,
            chave="parciais", secao=secao,
            feito=f"Para cada bit 1 de B = {b} copiamos A = {a} deslocado; para cada 0, uma linha de zeros.",
            porque="**Deslocar** uma casa para a esquerda multiplica por 2: cada linha é A vezes um peso de B.",
            repare="As linhas em laranja são os produtos parciais.")
    va, vb = int(a, 2), int(b, 2)
    P.passo("Somar as linhas", desenhar_grade(lin, None, "a soma dos produtos parciais",
                                              destaque_linhas={len(lin) - 1}, legenda=False).figure,
            chave="final", secao=secao, resultado=f"{a} × {b} = {r.resultado} ({va} × {vb} = {va * vb})",
            feito=f"Somamos os produtos parciais: {r.resultado}.",
            porque="Como na multiplicação armada do caderno: deslocar e somar.",
            repare=f"O produto tem {len(r.resultado)} bits: n bits × m bits dá até n + m bits.")
    P.aposta("quantos bits terá o produto?", [str(k) for k in range(max(1, len(a) + len(b) - 3), len(a) + len(b) + 1)],
             certo=str(len(r.resultado)), revela_em=P.indice("final"))
    return {"tipo": "mult", "a": a, "b": b, "resultado": r.resultado}


def painel_aritmetica(d, codigo="", titulo="", origem="", contexto="", secao="", lista=False):
    from .aritmetica import limpar, interpretar
    tipo = _tipo(d, secao)
    a, b = str(d.get("a", "0")), str(d.get("b", "0"))
    n = int(d.get("bits") or max(len(limpar(a)), len(limpar(b))))
    if tipo == "mult":
        dados = f"multiplicar {limpar(a)} por {limpar(b)} (sem sinal)."
    elif tipo == "comp":
        x = d.get("complemento_de") or b
        dados = f"escrever o oposto de {limpar(x)} ({int(limpar(x), 2)}) com {n} bits, em complemento de 2."
    elif tipo == "ler":
        dados = f"ler {d['ler']} ({len(str(d['ler']))} bits) " + ("com sinal (complemento de 2)." if d.get("sinal")
                                                                   else "sem sinal.")
    elif tipo == "faixa":
        v = int(d["valor"]) if d.get("valor") is not None else \
            interpretar(_bits(a, n), "c2").resultado - interpretar(_bits(b, n), "c2").resultado
        dados = f"escrever {_m(v)} com {n} bits, em complemento de 2."
    else:
        op = "−" if tipo in ("sub",) or str(d.get("operacao", "")).startswith("sub") else "+"
        dados = (f"A = {_bits(a, n)}, B = {_bits(b, n)}, {n} bits, "
                 + ("com sinal (complemento de 2)" if tipo == "c2" else "sem sinal") + f"; calcular A {op} B.")
    P = Painel(codigo, titulo, origem, contexto, dados)
    if tipo == "mult":
        R = painel_mult(a, b, P, lista)
    elif tipo == "comp":
        R = painel_comp(d.get("complemento_de") or b, n, P, lista)
    elif tipo == "ler":
        R = painel_ler(str(d["ler"]), bool(d.get("sinal")), P, lista)
    elif tipo == "faixa":
        R = painel_faixa(v, n, P, lista)
    elif tipo == "c2":
        R = painel_c2(a, b, n, str(d.get("operacao", "")).startswith("sub"), P, lista)
    elif tipo == "sub":
        R = painel_sub(a, b, n, P, lista)
    else:
        R = painel_soma(a, b, n, P, lista)
    R["dados"] = dict(d)
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base or p["chave"].startswith(base + "_")), None)
        if ch:
            out[n] = ch
    return out


def objetivo_padrao(R):
    t = R["tipo"]
    return {"soma": "somar os dois números coluna a coluna, com o vai-um, e conferir em decimal.",
            "sub": "subtrair coluna a coluna, com o empresta-um, e conferir em decimal.",
            "c2": "fazer a conta em complemento de 2 e verificar se houve estouro.",
            "comp": "escrever o oposto do número em complemento de 2 (inverter e somar 1).",
            "faixa": "escrever o número com sinal no número de bits pedido.",
            "ler": "descobrir que número o padrão de bits representa, somando os pesos.",
            "mult": "multiplicar deslocando e somando os produtos parciais."}[t]


def _campos(R):
    d = R["dados"]
    t = R["tipo"]
    if t == "mult":
        return [("conta", f"{R['a']} x {R['b']}"), ("bits", ""), ("com_sinal", "False")]
    if t == "comp":
        return [("conta", f"-{R['x']}"), ("bits", str(R["n"])), ("com_sinal", "True")]
    if t == "faixa":
        return [("conta", str(R["valor"])), ("bits", str(R["n"])), ("com_sinal", "True")]
    if t == "ler":
        return [("conta", R["x"]), ("bits", ""), ("com_sinal", str(R["com_sinal"]))]
    op = "-" if str(d.get("operacao", "")).startswith("sub") else "+"
    return [("conta", f"{R['a']} {op} {R['b']}"), ("bits", str(R.get("n", ""))), ("com_sinal", str(t == "c2"))]


def _exemplo_meu(exemplos):
    return {"conta": "1011 + 0111", "bits": "5", "com_sinal": "False"}


def resolver_aritmetica(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos))
        return {"meu_pendente": True, "exemplos": exemplos}
    P, R = painel_aritmetica(ex["dados"], ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                             ex.get("contexto", ""), secao=ex.get("secao", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def _ler_bits(bits):
    """O campo bits: vazio -> "" (o programa escolhe); senão um inteiro de 2 a 32, com mensagem em português."""
    b = str(bits or "").strip()
    if not b:
        return ""
    try:
        n = int(b)
    except ValueError:
        raise ErroAluno(f"No campo bits, '{b}' não é um número inteiro. Escreva quantos bits a conta usa (por "
                        f"exemplo, 8) ou deixe o campo vazio.") from None
    if not 2 <= n <= 32:
        raise ErroAluno(f"No campo bits, use um número de 2 a 32 (veio {n}), ou deixe o campo vazio para o programa "
                        f"usar o necessário.")
    return str(n)


def _cabe(n, *palavras):
    """Os números em binário têm de caber nos bits pedidos (senão o painel mostraria uma conta que não é a pedida)."""
    maior = max(len(p.lstrip("-")) for p in palavras)
    if n and n < maior:
        raise ErroAluno(f"No campo bits você pediu {n}, mas um dos números tem {maior} bits. Use bits = {maior} ou "
                        f"mais, ou deixe o campo vazio.")


def _ler_conta(conta, bits, com_sinal):
    """'1011 + 0111', '45 - 20', '5 - 12', '111 x 11' -> dados no formato do registro, e como li."""
    from .aritmetica import representar
    bits = _ler_bits(bits)
    t = str(conta or "").strip().replace("−", "-").replace("×", "x").replace("*", "x")
    eh_bin = lambda v: set(v.lstrip("-")) <= {"0", "1"} and len(v.lstrip("-")) > 1
    so = re.match(r"^\s*(-?)\s*(\w+)\s*$", t)
    if so:                       # um número só: escrever com sinal (o oposto de um binário = complemento de 2)
        neg, v = so.group(1) == "-", so.group(2)
        if eh_bin(v) and neg:
            n = int(bits) if str(bits or "").strip() else len(v)
            _cabe(n, v)
            return ({"complemento_de": v, "bits": n, "sinal": True, "operacao": "subtracao"},
                    f"Li -{v} como o oposto do binário {v}: o complemento de 2 com {n} bits.")
        if eh_bin(v):
            if str(bits or "").strip() and int(bits) != len(v):
                _cabe(int(bits), v)
                v = v.rjust(int(bits), "0")
            return ({"ler": v, "sinal": bool(com_sinal)},
                    f"Li {v} como um padrão de bits só: que número ele é, "
                    + ("com sinal (complemento de 2)." if com_sinal else "sem sinal."))
        try:
            val = int(v, 2) if eh_bin(v) else int(v)
        except ValueError:
            raise ErroAluno("Escreva um número em binário (0101) ou em decimal (-21).") from None
        val = -val if neg else val
        n = int(bits) if str(bits or "").strip() else max(2, abs(val).bit_length() + 1)
        return ({"valor": val, "bits": n, "sinal": True}, f"Li {_m(val)}: vou escrevê-lo com {n} bits, com sinal.")
    m = re.match(r"^\s*(-?\w+)\s*([+\-x])\s*(-?\w+)\s*$", t)
    if not m:
        raise ErroAluno("Escreva a conta como 'número operação número', por exemplo 1011 + 0111, 45 - 20 ou 111 x 11.")
    x, op, y = m.groups()
    if op == "x" and (x.startswith("-") or y.startswith("-")):
        raise ErroAluno("Aqui a multiplicação é sem sinal: escreva os dois números sem o sinal de menos (por exemplo, "
                        "111 x 11 ou 7 x 3).")
    binario = all(set(v.lstrip("-")) <= {"0", "1"} for v in (x, y)) and max(len(x.lstrip("-")), len(y.lstrip("-"))) > 1
    sinal = bool(com_sinal) or any(v.startswith("-") for v in (x, y)) or (not binario and op == "-")
    n = int(bits) if str(bits or "").strip() else None
    if op == "x":
        if not binario:
            try:
                x, y = format(int(x), "b"), format(int(y), "b")
            except ValueError:
                raise ErroAluno("Use números em binário (só 0 e 1) ou em decimal.") from None
        return {"a": x, "b": y, "operacao": "multiplicacao", "sinal": False}, "Li a conta como uma multiplicação sem sinal."
    if binario:
        if any(v.startswith("-") for v in (x, y)):
            raise ErroAluno("Em binário, escreva os bits sem o sinal de menos e marque com_sinal: o negativo já vem "
                            "em complemento de 2 (por exemplo, 1011 é −5 com 4 bits). Ou escreva a conta em decimal: "
                            "5 - 12.")
        _cabe(n, x, y)
        n = n or max(len(x), len(y)) + (0 if sinal else 1)
        como = f"Li os números em binário, com {n} bits, " + ("com sinal (complemento de 2)." if sinal else "sem sinal.")
        return {"a": x, "b": y, "bits": n, "operacao": "soma" if op == "+" else "subtracao", "sinal": sinal}, como
    try:
        vx, vy = int(x), int(y)
    except ValueError:
        raise ErroAluno("Use números em binário (só 0 e 1) ou em decimal.") from None
    if not sinal:
        need = max(vx.bit_length(), vy.bit_length(), 2)
        if n and n < need:
            raise ErroAluno(f"No campo bits você pediu {n}, mas {max(vx, vy)} precisa de {need} bits. Use bits = "
                            f"{need} ou mais, ou deixe o campo vazio.")
        n = n or max(vx.bit_length(), vy.bit_length(), (vx + vy).bit_length() if op == "+" else 1, 2)
        return ({"a": format(vx, f"0{n}b"), "b": format(vy, f"0{n}b"), "bits": n, "operacao": "soma", "sinal": False},
                f"Li os números em decimal, sem sinal, com {n} bits.")
    need = max(abs(vx), abs(vy), abs(vx + vy) if op == "+" else abs(vx - vy)).bit_length() + 1
    n = n or need
    a = representar(vx, n, "c2").resultado
    b = representar(vy, n, "c2").resultado
    return ({"a": a, "b": b, "bits": n, "operacao": "soma" if op == "+" else "subtracao", "sinal": True},
            f"Li {_m(vx)} e {_m(vy)} em decimal, com sinal: {n} bits em complemento de 2 ({a} e {b}).")


def meu_aritmetica(conta="", bits="", com_sinal=False, ia=True, exemplos=None):
    if not str(conta or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos), motivo="Escreva a conta no campo conta.")
        return None
    try:
        d, como = _ler_conta(conta, bits, com_sinal)
        P, R = painel_aritmetica(d, "✏️", "Seu problema", "os dados que você digitou", como)
    except ErroAluno:
        raise
    except ValueError as e:
        from .cenario import _mensagem
        raise ErroAluno(_mensagem(e)) from None
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_aritmetica(atual, resposta):
    from .cenario import caixa
    from .numeros import conferir_bits, veredito
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    r = str(resposta or "").strip()
    if not r:
        extra = " Se quiser, escreva depois dos bits se houve estouro: 10010110 estouro." if R["tipo"] == "c2" else ""
        caixa(f"Faça a conta do {qual} no papel, digite os bits do resultado no campo minha_resposta (por "
              f"exemplo: 10010) e aperte ▶." + extra, "info", "Como usar:")
        return None
    palavras = r.lower().replace(",", " ").split()
    if R["tipo"] == "ler":
        m = re.search(r"[-−]?\s*\d+", r)
        if not m:
            caixa("Digite o número em decimal, com o sinal se for negativo (ex.: -76).", "info", "Como usar:")
            return None
        dado = int(m.group(0).replace("−", "-").replace(" ", ""))
        caixa(f"Conferindo a sua resposta para o {qual}.", "info")
        ok = dado == R["valor"]
        menos = lambda k: str(k).replace("-", "−")
        veredito(ok, f"{R['x']} lido {'com' if R['com_sinal'] else 'sem'} sinal vale {menos(R['valor'])}." if ok else
                 (f"{menos(dado)} seria a leitura " + ("sem sinal" if R["com_sinal"] else "com sinal")
                  + f"; o item pede a leitura {'com' if R['com_sinal'] else 'sem'} sinal, e os pesos dão outro número."
                  if dado in (int(R["x"], 2), int(R["x"], 2) - 2 ** R["n"]) else
                  "Some de novo os pesos dos bits 1" + (": o bit de sinal pesa negativo." if R["com_sinal"] else ".")))
        return ok
    bits = next((p for p in palavras if set(p) <= {"0", "1"}), "")
    fala_estouro = R["tipo"] == "c2" and any("estouro" in p for p in palavras)
    if not bits and not fala_estouro:
        caixa(f"Não encontrei os bits do resultado em «{r}». Digite só 0 e 1 (por exemplo: 10010)"
              + (" e, se quiser, a palavra estouro ou sem estouro depois dos bits." if R["tipo"] == "c2" else "."),
              "aviso", "Como usar:")
        return None
    caixa(f"Conferindo a sua resposta para o {qual}.", "info")
    out = conferir_bits(bits, R["resultado"], "o resultado") if bits else None
    if fala_estouro:
        disse = not any(p in ("sem", "não", "nao") for p in palavras)
        veredito(disse == R["estouro"], ("Houve estouro: " if R["estouro"] else "Não houve estouro: ")
                 + "no bit de sinal, o vai-um que entra é " + ("diferente do" if R["estouro"] else "igual ao")
                 + " que sai.")
    return out
