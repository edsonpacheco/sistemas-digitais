"""sd.painel_codigos: o painel do nb03_codigos (códigos, aula 04).

    resolver_codigos(exemplos, item, ia=True) -> ATUAL
    meu_codigos(valor, codigo, ia=True, exemplos=None) -> ATUAL | None
    conferir_codigos(ATUAL, resposta)        a codificação do aluno (bits, bytes ou o bit de paridade)
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
Seis adaptadores pequenos, um por código: BCD, Excesso-3, Gray (ida e volta), ASCII/UTF-8, paridade (gerar ou
verificar) e Hamming(7,4) (codificar ou corrigir). Termos da aula 04: BCD (cada dígito decimal em 4 bits, pesos 8 4 2
1), Excesso-3, código Gray (um bit muda por vez), ASCII, Unicode, UTF-8, bit de paridade, síndrome.
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_codigos", "meu_codigos", "conferir_codigos", "painel_codigos", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Códigos: o mesmo número ou texto escrito como bits combinados entre quem envia e quem recebe"
COTIDIANO = "placar do estádio, régua lida entre dois traços, código Morse, dígito verificador do boleto, painel do elevador"
CHAVES = ["enunciado", "tente", "digito_<k>", "digitos", "comparar", "somar3", "autocomplemento", "copiar", "xor",
          "volta", "contagem", "tabela", "utf8", "contar", "escolher_p", "enviar", "um_erro", "dois_erros", "recebido",
          "grupos", "grupo_<k>", "posicoes", "p1", "p2", "p4", "ruido", "sindrome", "corrigir", "final"]
SECAO_CHAVE = {2: "digito_1", 3: "somar3", 4: "xor", 5: "tabela", 6: "escolher_p", 7: "sindrome"}
CODIGOS = {"bcd": "BCD 8421", "bcd_ler": "BCD → decimal (ler)", "bcd_soma": "soma em BCD (com a correção de seis)",
           "excesso3": "Excesso-3", "gray": "binário → Gray", "gray_volta": "Gray → binário",
           "ascii": "ASCII / UTF-8", "paridade_par": "paridade par (gerar)", "paridade_impar": "paridade ímpar (gerar)",
           "verificar_par": "paridade par (verificar a palavra recebida)",
           "verificar_impar": "paridade ímpar (verificar a palavra recebida)", "hamming74": "Hamming(7,4): codificar",
           "hamming_corrigir": "Hamming(7,4): corrigir a palavra recebida"}
CAMPOS_MEU = [
    ("valor", "o número (359), os bits (1011) ou o texto (UFPR), conforme o código; na verificação e na correção, a "
              "palavra que CHEGOU (com o bit que você trocou); para ler BCD, os bits (0111 0100 1000); para somar em "
              "BCD, a conta em decimal (58 + 27)"),
    ("codigo", "um de: " + ", ".join(CODIGOS)),
]
TETO = 4


def _g(linhas, cab, titulo="", **kw):
    from .numeros import desenhar_grade
    kw.setdefault("legenda", False)
    return desenhar_grade(linhas, cab, titulo, **kw).figure


def _tente(P, lista, o_que):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Faça {o_que} no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


# ------------------------------------------------------------------------------------------------ BCD
def _bcd(P, v, lista):
    from .codigos import para_bcd
    t = "".join(c for c in str(v) if c.isdigit())
    if not t:
        raise ErroAluno("Para BCD, escreva um número decimal (só dígitos de 0 a 9).")
    r = para_bcd(t)
    lin = [[d, *b] for d, b in r.tabela]
    cab = ["dígito", "8", "4", "2", "1"]
    P.passo("Separar os dígitos", _g([[d] for d in t], ["dígito"], f"{t}: um visor por dígito"), chave="digitos",
            feito=f"O número {t} tem {_pl(len(t), 'um dígito', f'{len(t)} dígitos')}: {_lista(list(t))}.",
            porque="No **BCD** não se converte o número inteiro: cada dígito decimal é codificado sozinho.",
            repare="Como no placar do estádio: cada dígito no seu visor.")
    _tente(P, lista, "a codificação em BCD")
    for k, (d, b) in enumerate(r.tabela[:TETO], 1):
        P.passo(f"O dígito {d} em 4 bits", _g(lin, cab, f"{t} em BCD", destaque_linhas={k - 1}), chave=f"digito_{k}",
                secao="2",
                feito=f"O dígito {d} virou **{b}** ({' + '.join(p for p, x in zip(('8', '4', '2', '1'), b) if x == '1') or '0'}).",
                porque="Cada dígito decimal vira os seus 4 bits, com pesos 8, 4, 2 e 1.",
                repare="As combinações 1010 a 1111 nunca aparecem em BCD.")
    if len(r.tabela) > TETO:
        P.passo("Os outros dígitos", _g(lin, cab, f"{t} em BCD", destaque_linhas=set(range(TETO, len(lin)))),
                chave="digitos_resto", secao="2", feito="Os dígitos restantes, do mesmo jeito.",
                porque="Cada dígito decimal vira os seus 4 bits.", repare="Um grupo de 4 bits por dígito.")
    binario = format(int(t), "b")
    bcd = r.resultado.replace(" ", "")
    P.passo("BCD × binário", _g([list(bcd), list(binario.rjust(len(bcd)))], None, "BCD (1ª linha) e binário puro",
                                destaque=[(0, j) for j in range(len(bcd) - len(binario))]),
            chave="comparar", secao="2",
            feito=f"BCD: {r.resultado} ({len(bcd)} bits); binário puro: {binario} ({len(binario)} bits).",
            porque="O BCD gasta mais bits, em troca de ligar cada dígito direto ao seu visor.",
            repare="Em laranja, os bits a mais que o BCD usa.")
    P.passo("O número em BCD", None, chave="final", secao="2", resultado=f"{t} em BCD = {r.resultado}",
            feito=f"{t} em BCD é {r.resultado}.", porque="Um grupo de 4 bits para cada dígito decimal.",
            repare="Para ler, separe em grupos de 4 a partir da direita.")
    P.aposta(f"quantos bits tem {t} em BCD?", [str(4 * len(t) - 4), str(4 * len(t)), str(4 * len(t) + 4)],
             certo=str(4 * len(t)), revela_em=P.indice("final"))
    return {"codigo": "bcd", "valor": t, "resultado": bcd}


def _bcd_ler(P, v, lista):
    """BCD → decimal: grupos de 4 a partir da direita; 1010 a 1111 não existem em BCD (marcados, sem erro)."""
    from .codigos import BCD_INVALIDOS
    b = "".join(c for c in str(v) if c in "01")
    if not b or set(str(v).replace(" ", "")) - {"0", "1"}:
        raise ErroAluno("Para ler BCD, escreva só bits, em grupos de 4 (ex.: 0111 0100 1000).")
    b = b.rjust(-(-len(b) // 4) * 4, "0")
    gs = [b[i:i + 4] for i in range(0, len(b), 4)]
    ruins = [k for k, g in enumerate(gs) if g in BCD_INVALIDOS]
    lin = [[g, *g, "não existe" if g in BCD_INVALIDOS else str(int(g, 2))] for g in gs]
    cab = ["grupo", "8", "4", "2", "1", "dígito"]
    P.passo("Separar em grupos de 4", _g([list(g) for g in gs], ["8", "4", "2", "1"], f"{' '.join(gs)}: um grupo por dígito"),
            chave="grupos", secao="2",
            feito=f"Separamos {_pl(len(gs), 'um grupo', f'{len(gs)} grupos')} de 4 bits, a partir da direita: "
                  f"{' '.join(gs)}.",
            porque="No **BCD**, cada grupo de 4 bits é um dígito decimal sozinho, com pesos 8, 4, 2 e 1.",
            repare="Se faltar bit no grupo da esquerda, completa-se com zeros.")
    _tente(P, lista, "a leitura do BCD")
    P.passo("Ler cada grupo", _g(lin, cab, "cada grupo vira um dígito",
                                 erro=[(k, 5) for k in ruins] if ruins else (), destaque_linhas=set()),
            chave="digito_1", secao="2",
            feito="Cada grupo lido com os pesos 8, 4, 2, 1: " + ", ".join(
                f"{g} → {'não existe' if g in BCD_INVALIDOS else int(g, 2)}" for g in gs) + ".",
            porque="Um grupo vale de 0000 (0) a 1001 (9); 1010 a 1111 **não existem** em BCD.",
            repare=(f"{_pl(len(ruins), 'O grupo marcado não é', 'Os grupos marcados não são')} BCD válido: a palavra "
                    f"não é um BCD." if ruins else "Todos os grupos vão de 0000 a 1001: a palavra é um BCD válido."))
    if ruins:
        P.passo("Não é BCD", None, chave="final", secao="2", resultado=f"{' '.join(gs)}: não é BCD válido",
                feito=f"{_lista([gs[k] for k in ruins])} passa{'m' if len(ruins) > 1 else ''} de 1001: "
                      f"esta palavra não é um BCD.",
                porque="Em BCD só existem os dez grupos de 0 a 9; os outros seis nunca aparecem.",
                repare="Lida como binário puro, a mesma palavra valeria " + str(int(b, 2)) + ".")
        return {"codigo": "bcd_ler", "valor": " ".join(gs), "resultado": "NAO", "valido": False}
    dec = "".join(str(int(g, 2)) for g in gs).lstrip("0") or "0"
    P.passo("O número em decimal", None, chave="final", secao="2", resultado=f"{' '.join(gs)} em BCD = {dec}",
            feito=f"Juntando os dígitos: **{dec}**.",
            porque="Cada grupo é um dígito, na mesma ordem: o da esquerda é o mais significativo.",
            repare=f"Lida como binário puro, a mesma palavra valeria {int(b, 2)}: BCD não é o binário do número.")
    P.aposta(f"{' '.join(gs)} é um BCD válido?", ["sim", "não"], certo="sim", revela_em=P.indice("digito_1"))
    return {"codigo": "bcd_ler", "valor": " ".join(gs), "resultado": dec, "valido": True}


def _bcd_soma(P, v, lista):
    """Soma em BCD com a correção de seis (aula 04, «A soma pede correção»)."""
    from .codigos import somar_bcd
    m = re.match(r"^\s*(\d+)\s*\+\s*(\d+)\s*$", str(v))
    if not m:
        raise ErroAluno("Para somar em BCD, escreva a conta em decimal: 58 + 27.")
    a, b = m.group(1), m.group(2)
    r = somar_bcd(a, b)
    n = len(r.tabela)
    A, B = a.rjust(n, "0"), b.rjust(n, "0")
    P.passo("Os dois números em BCD", _g([[d, *format(int(d), "04b")] for d in A] + [[d, *format(int(d), "04b")]
                                                                                   for d in B],
                                         ["dígito", "8", "4", "2", "1"], f"{a} e {b} em BCD"),
            chave="digitos", secao="2",
            feito=f"{a} = {' '.join(format(int(d), '04b') for d in A)} e {b} = {' '.join(format(int(d), '04b') for d in B)}.",
            porque="Em **BCD** cada dígito decimal tem o seu grupo de 4 bits; a soma também é feita grupo a grupo.",
            repare="Os grupos somam-se da direita para a esquerda, como os dígitos na conta armada.")
    _tente(P, lista, "a soma em BCD")
    cab = ["A", "B", "vai-um", "soma", "corrige?", "BCD", "vai-um"]
    lin = [[x[0], x[1], str(x[2]), x[3], "+ 0110" if x[4] else "não", x[5], str(x[6])] for x in r.tabela]
    for k, (da, db, vai, soma, cor, bcd, sai) in enumerate(r.tabela[:TETO], 1):
        pos = ["unidades", "dezenas", "centenas", "milhares"][k - 1]
        P.passo(f"Grupo das {pos}", _g(lin, cab, "a soma, um grupo por linha (da direita)", destaque_linhas={k - 1}),
                chave=f"grupo_{k}", secao="2",
                feito=f"{da} + {db}" + (f" + {vai} (vai-um)" if vai else "") + f" = {int(soma, 2)} = {soma}. "
                      + (f"Passou de 9: somamos 0110 e fica **{bcd}**, com vai-um 1." if cor else
                         f"Não passou de 9: o grupo fica **{bcd}**."),
                porque=("Os grupos 1010 a 1111 **não existem** em BCD; somar 6 (0110) pula esses seis códigos e "
                        "manda o vai-um para o grupo seguinte." if cor else
                        "Até 9 o resultado já é um dígito BCD válido."),
                repare="Este grupo pediu a correção de seis." if cor else "Sem correção neste grupo.")
    s = int(a) + int(b)
    P.passo("O resultado em BCD", None, chave="final", secao="2", resultado=f"{a} + {b} = {r.resultado} = {s}",
            feito=f"{a} + {b} em BCD = **{r.resultado}**, que é {s}.",
            porque="Por que seis: em 4 bits há 16 combinações e o BCD usa só 10; a correção pula as 6 que sobram.",
            repare=f"Sem a correção, a soma binária de {a} + {b} daria grupos que não são BCD.")
    corr = sum(1 for x in r.tabela if x[4])
    P.aposta("quantos grupos pedem a correção de seis?", [str(k) for k in range(0, n + 1)], certo=str(corr),
             revela_em=P.indice("grupo_1"))
    return {"codigo": "bcd_soma", "valor": f"{a} + {b}", "resultado": r.resultado.replace(" ", "")}


def _excesso3(P, v, lista):
    from .codigos import para_excesso3
    t = "".join(c for c in str(v) if c.isdigit())
    if not t:
        raise ErroAluno("Para Excesso-3, escreva um número decimal (só dígitos de 0 a 9).")
    r = para_excesso3(t)
    lin = [[d, m, *b] for d, m, b in r.tabela]
    cab = ["dígito", "+3", "b3", "b2", "b1", "b0"]
    P.passo("O número", _g([[d] for d in t], ["dígito"], f"{t}"), chave="enunciado",
            feito=f"Vamos escrever {t} em Excesso-3, dígito a dígito.",
            porque="O **Excesso-3** é o BCD de (dígito + 3).", repare="Cada dígito vira 4 bits.")
    _tente(P, lista, "a codificação em Excesso-3")
    P.passo("Somar 3 a cada dígito", _g(lin, cab, f"{t} em Excesso-3", destaque_colunas={1}), chave="somar3",
            secao="3",
            feito="Cada dígito virou o binário de dígito + 3: " + "; ".join(f"{d} + 3 = {m} → {b}" for d, m, b in r.tabela)
                  + ".",
            porque="É o **Excesso-3**: o 'excesso' de 3 em cada dígito.", repare="0 vira 0011 e 9 vira 1100.")
    P.passo("9 − d é o inverso", _g([[d, "".join(__import__("sd.codigos", fromlist=["x"]).para_excesso3(d).resultado),
                                      9 - d, __import__("sd.codigos", fromlist=["x"]).para_excesso3(9 - d).resultado]
                                     for d in range(10)], ["d", "Excesso-3 de d", "9 − d", "Excesso-3 de 9 − d"],
                                    "cada par é o inverso bit a bit",
                                    destaque_linhas={int(t[0])}),
            chave="autocomplemento", secao="3",
            feito="O código de 9 − d é o código de d com todos os bits invertidos.",
            porque="Por isso o Excesso-3 é **autocomplementar**: simplificava a subtração decimal.",
            repare=f"A linha do dígito {t[0]} está em laranja.")
    P.passo("O número em Excesso-3", None, chave="final", secao="3", resultado=f"{t} em Excesso-3 = {r.resultado}",
            feito=f"{t} em Excesso-3 é {r.resultado}.", porque="Cada dígito d vira o binário de d + 3.",
            repare="Para voltar, leia cada grupo e subtraia 3.")
    return {"codigo": "excesso3", "valor": t, "resultado": r.resultado.replace(" ", "")}


def _gray(P, v, lista, volta=False):
    from .codigos import bin_para_gray, gray_para_bin, desenhar_gray
    from .aritmetica import limpar
    try:
        b = limpar(v)
    except ValueError:
        raise ErroAluno("Para o código Gray, escreva os bits (só 0 e 1).") from None
    n = len(b)
    if volta:
        g, b = b, gray_para_bin(b).resultado
    else:
        g = bin_para_gray(b).resultado
    cab = [f"bit {n - 1 - j}" for j in range(n)]
    P.passo("O número", _g([list(g if volta else b)], cab, ("Gray " if volta else "binário ") + (g if volta else b)),
            chave="enunciado",
            feito=(f"Vamos levar o Gray {g} de volta ao binário." if volta else
                   f"Vamos escrever o binário {b} ({int(b, 2)}) no código Gray."),
            porque="No **código Gray**, de um número para o seguinte muda **um bit só**.",
            repare="O primeiro bit é o mesmo nos dois códigos.")
    _tente(P, lista, "a conversão")
    if not volta:
        P.passo("Copiar o primeiro bit", _g([list(b), [b[0]] + [""] * (n - 1)], cab, "binário e Gray",
                                            destaque=[(1, 0)]), chave="copiar", secao="4",
                feito=f"O primeiro bit do Gray é o primeiro bit do binário: {b[0]}.",
                porque="O bit de maior peso é igual nos dois códigos.", repare="Os outros saem de comparações.")
        P.passo("Comparar bits vizinhos", _g([list(b), list(g)], cab, "binário (1ª linha) e Gray (2ª)",
                                             destaque=[(1, j) for j in range(1, n)]), chave="xor", secao="4",
                feito="Cada bit do Gray compara dois bits **vizinhos** do binário: "
                      + "; ".join(f"{b[j - 1]} e {b[j]} → {g[j]}" for j in range(1, n)) + ".",
                porque="Iguais dá 0, diferentes dá 1 (é a porta XOR).",
                repare=f"Resultado: Gray {g}.")
    P.passo("Gray → binário", _g([list(g), list(b)], cab, "Gray (1ª linha) e binário (2ª)",
                                 destaque=[(1, j) for j in range(n)]), chave="volta", secao="4",
            feito="Na volta, cada bit binário compara o bit Gray com o bit **binário** já calculado à esquerda: "
                  + "; ".join(f"{b[j - 1]} e {g[j]} → {b[j]}" for j in range(1, n)) + ".",
            porque="É a mesma comparação, desfeita da esquerda para a direita.",
            repare="Erro comum: comparar com o bit Gray vizinho em vez do binário.")
    if n <= 4:
        P.passo("Contar em Gray", desenhar_gray(n, destaque=int(b, 2)).figure, chave="contagem", secao="4",
                feito=f"Contamos de 0 a {2 ** n - 1} em binário e em Gray; a linha do nosso número está em laranja.",
                porque="Num sensor de posição, um bit mudando por vez evita ler um valor falso no meio da troca.",
                repare="Em laranja, os bits que mudam em cada linha: no Gray, sempre um só.")
    P.passo("O resultado", None, chave="final", secao="4",
            resultado=(f"Gray {g} = binário {b}" if volta else f"binário {b} = Gray {g}"),
            feito=(f"O Gray {g} vale {int(b, 2)} ({b} em binário)." if volta else f"{b} em Gray é {g}."),
            porque="Conferido pela volta: Gray → binário devolve o número de partida.",
            repare="Vizinhos na contagem diferem em um bit só.")
    return {"codigo": "gray_volta" if volta else "gray", "valor": g if volta else b, "resultado": b if volta else g}


def _ascii(P, v, lista):
    from .codigos import texto_para_codigos
    t = str(v)
    if not t:
        raise ErroAluno("Escreva um texto no campo valor.")
    r = texto_para_codigos(t)
    nao = [l[0] for l in r.tabela if l[1] > 127]
    lin = [[l[0], l[1], l[2], l[3]] for l in r.tabela]
    P.passo("O texto", None, chave="enunciado",
            feito=f"O texto '{t}' tem {_pl(len(t), 'um caractere', f'{len(t)} caracteres')}.",
            porque="Cada caractere vira um número; o número vira bits.", repare="Maiúscula e minúscula são diferentes.")
    _tente(P, lista, "a codificação")
    P.passo("Procurar cada caractere na tabela", None, chave="tabela", secao="5",
            corpo_html=tabela_html(["caractere", "número", "Unicode", "ASCII (7 bits)"], lin,
                                   {i: "repare" for i, l in enumerate(r.tabela) if l[1] > 127}),
            feito="Cada caractere virou um número: " + ", ".join(f"{l[0]} = {l[1]}" for l in r.tabela) + ".",
            porque="O **ASCII** dá um número de 0 a 127 a cada letra, dígito e sinal: cabe em 7 bits.",
            repare=(f"{_lista(nao)} {_pl(len(nao), 'tem', 'têm')} número acima de 127 (em laranja): não "
                    f"{_pl(len(nao), 'está', 'estão')} no ASCII; o número é o do Unicode." if nao else
                    "'A' é 65 e 'a' é 97: diferem no bit de peso 32."))
    nb = len(t.encode("utf-8"))
    P.passo("Os bytes do UTF-8", None, chave="utf8", secao="5",
            corpo_html=tabela_html(["caractere", "UTF-8 (hex)", "UTF-8 (bits)"], [[l[0], l[4], l[5]] for l in r.tabela],
                                   {i: "repare" for i, l in enumerate(r.tabela) if l[1] > 127}),
            feito=f"Em **UTF-8**, '{t}' ocupa {nb} {_pl(nb, 'byte', 'bytes')}"
                  + (f"; {_lista(nao)} {_pl(len(nao), 'ocupa', 'ocupam')} mais de um." if nao else "."),
            porque="O **Unicode** numera todos os alfabetos; o UTF-8 guarda os caracteres ASCII em 1 byte e os outros "
                   "em 2 a 4.",
            repare=(f"{_pl(len(t), '1 caractere', f'{len(t)} caracteres')} e {_pl(nb, '1 byte', f'{nb} bytes')}: "
                    + ("os caracteres que não estão no ASCII (letras com acento, ç) gastam mais de 1 byte." if nb > len(t) else
                       "sem acento, cada caractere cabe em 1 byte.")))
    hexs = " ".join(l[4] for l in r.tabela)
    P.passo("O texto em bytes", None, chave="final", secao="5", resultado=f"'{t}' = {hexs}",
            feito=f"Em hexadecimal: {hexs}.", porque="Cada byte é escrito com 2 dígitos hexadecimais.",
            repare="O caractere '7' (55) é diferente do número 7.")
    return {"codigo": "ascii", "valor": t, "resultado": hexs.replace(" ", "")}


def _paridade(P, v, lista, tipo="par", verificar=False):
    from .codigos import gerar_paridade, verificar_paridade, paridade_de_texto
    from .aritmetica import limpar
    nome = "par" if tipo == "par" else "ímpar"
    s = str(v).replace(" ", "")
    texto = not set(s) <= {"0", "1"}
    if texto and verificar:
        raise ErroAluno("Para verificar, escreva a palavra de bits que chegou (com o bit de paridade).")
    if texto:
        pt = paridade_de_texto(s, tipo)
        P.passo("O texto em ASCII", None, chave="enunciado",
                corpo_html=tabela_html(["letra", "ASCII (7 bits)", "uns"], [[l[0], l[1], l[2]] for l in pt.tabela]),
                feito=f"Cada letra de '{s}' virou o seu ASCII de 7 bits.",
                porque=f"Vamos acrescentar o **bit de paridade** {nome} à esquerda de cada letra.",
                repare="Conte os 1 de cada linha.")
        _tente(P, lista, "a paridade de cada letra")
        P.passo("Escolher o bit de paridade de cada letra", None, chave="escolher_p", secao="6",
                corpo_html=tabela_html(["letra", "ASCII", "uns", "P", "byte enviado", "hex"],
                                       [[l[0], l[1], l[2], f"<b>{l[3]}</b>", l[4], l[5]] for l in pt.tabela]),
                feito="O bit P de cada letra: " + ", ".join(f"{l[0]} → {l[3]}" for l in pt.tabela) + ".",
                porque=f"Na paridade {nome}, o total de 1, contando P, tem de ser {nome}.",
                repare="P vai à esquerda do byte (pode ir no fim, se combinado).")
        P.passo("Os bytes enviados", None, chave="final", secao="6", resultado=f"'{s}' → {pt.resultado}",
                feito=f"Bytes enviados: {pt.resultado}.", porque="Cada byte é P seguido dos 7 bits do ASCII.",
                repare="Se um bit trocar no caminho, a contagem daquele byte deixa de bater.")
        return {"codigo": f"paridade_{tipo}", "valor": s, "resultado": pt.resultado.replace(" ", ""), "texto": True}
    w = limpar(s)
    cab = lambda m: ["P"] + [f"d{m - 2 - j}" for j in range(m - 1)]
    if len(w) < 2:
        raise ErroAluno("Escreva uma palavra com pelo menos 2 bits (por exemplo, 1000011): com um bit só não há o que "
                        "contar.")
    if verificar:
        r = verificar_paridade(w, tipo)
        P.passo("A palavra recebida", _g([list(w)], cab(len(w)), f"recebido: {w}"), chave="recebido", secao="6",
                feito=f"Chegou a palavra {w}, com {w.count('1')} bits 1.",
                porque=f"Combinamos paridade {nome}: o total de 1 recebido tem de ser {nome}.",
                repare="O bit P é o da esquerda.")
        _tente(P, lista, "a verificação")
        P.passo("Decidir", None, chave="final", secao="6",
                resultado="sem erro detectado" if r.resultado else "ERRO detectado",
                feito=f"{w.count('1')} uns: {'bate' if r.resultado else 'não bate'} com a paridade {nome}.",
                porque="Um número ímpar de bits trocados muda a paridade e é detectado.",
                repare="A paridade avisa que houve erro, mas não diz **qual** bit.")
        return {"codigo": f"verificar_{tipo}", "valor": w, "resultado": "1" if r.resultado else "0", "ok": r.resultado}
    g = gerar_paridade(w, tipo).resultado
    m = len(g)
    P.passo("Contar os 1", _g([[""] + list(w)], cab(m), f"a palavra {w}", destaque=[(0, j + 1) for j, c in enumerate(w)
                                                                                   if c == "1"]),
            chave="contar", secao="6", feito=f"A palavra {w} tem {w.count('1')} bits 1.",
            porque="A paridade só depende de quantos bits valem 1.", repare="Os 1 estão em laranja.")
    _tente(P, lista, "o bit de paridade")
    P.passo("Escolher o bit de paridade", _g([list(g)], cab(m), f"enviado: {g}", destaque=[(0, 0)]),
            chave="escolher_p", secao="6",
            feito=f"O **bit de paridade** é {g[0]}: o total de 1 fica {g.count('1')}, {nome}.",
            porque=f"Na paridade {nome}, o total de 1, contando P, tem de ser {nome}.",
            repare="P vai à esquerda da palavra.")
    um = g[:2] + ("1" if g[2] == "0" else "0") + g[3:]
    dois = um[:4] + ("1" if um[4] == "0" else "0") + um[5:] if m > 4 else um
    P.passo("Um bit trocado no caminho", _g([list(g), list(um)], cab(m), "enviado e recebido", erro=[(1, 2)]),
            chave="um_erro", secao="6",
            feito=f"O 3º bit trocou: chegaram {um.count('1')} uns, que não é {nome}. O receptor percebe o erro.",
            porque="Qualquer número **ímpar** de bits trocados muda a paridade.",
            repare="A paridade avisa que errou, mas não diz **qual** bit.")
    if m > 4:
        P.passo("Dois bits trocados", _g([list(g), list(dois)], cab(m), "enviado e recebido", erro=[(1, 2), (1, 4)]),
                chave="dois_erros", secao="6",
                feito=f"Dois bits trocaram e a contagem voltou a ser {nome}: o erro passa.",
                porque="Os dois erros se compensam.",
                repare="A paridade serve quando os erros são raros e chegam um de cada vez.")
    P.passo("O que se envia", None, chave="final", secao="6", resultado=f"enviado: {g} (P = {g[0]})",
            feito=f"Envia-se {g}.", porque=f"Paridade {nome} com P à esquerda.",
            repare="Para corrigir, e não só detectar, é preciso mais bits (Hamming).")
    P.aposta("o bit de paridade é 0 ou 1?", ["0", "1"], certo=g[0], revela_em=P.indice("escolher_p"))
    return {"codigo": f"paridade_{tipo}", "valor": w, "resultado": g}


def _hamming(P, v, lista, erro=0, corrigir=False):
    from .codigos import hamming74_codificar, hamming74_decodificar
    from .aritmetica import limpar
    try:
        w = limpar(v)
    except ValueError:
        raise ErroAluno("Para o Hamming(7,4), escreva só bits (0 e 1): 4 bits de dados para codificar (ex.: 1011) ou "
                        "os 7 bits que chegaram para corrigir (ex.: 0110111).") from None
    cab = ["p1", "p2", "d1", "p4", "d2", "d3", "d4"]
    if corrigir:
        if len(w) != 7:
            raise ErroAluno(f"Para corrigir, escreva a palavra de 7 bits que chegou (vieram {len(w)}).")
        rec = w
    else:
        if len(w) != 4:
            raise ErroAluno(f"O Hamming(7,4) codifica exatamente 4 bits de dados (vieram {len(w)}). Para corrigir uma "
                            f"palavra de 7 bits que chegou, escolha hamming_corrigir no campo codigo.")
        c = hamming74_codificar(w).resultado
        P.passo("Os dados nas posições 3, 5, 6 e 7", _g([["", "", w[0], "", w[1], w[2], w[3]]], cab, f"dados {w}",
                                                         destaque=[(0, 0), (0, 1), (0, 3)]),
                chave="posicoes", secao="7",
                feito=f"Os 4 bits de dados {w} foram para as posições 3, 5, 6 e 7.",
                porque="As posições 1, 2 e 4 (potências de 2) ficam para as paridades.",
                repare="As posições de paridade estão em laranja.")
        _tente(P, lista, "a palavra de 7 bits")
        grupos = {1: (1, 3, 5, 7), 2: (2, 3, 6, 7), 4: (4, 5, 6, 7)}
        for p, gr in grupos.items():
            P.passo(f"Calcular p{p}", _g([list(c)], cab, f"p{p} cobre as posições {_lista(list(gr))}",
                                         destaque=[(0, q - 1) for q in gr]), chave=f"p{p}", secao="7",
                    feito=f"p{p} cobre as posições {_lista(list(gr))} e deixa par o número de 1 do grupo: p{p} = {c[p - 1]}.",
                    porque="Cada paridade cuida de um grupo diferente de posições.",
                    repare="Cada posição de dados está em pelo menos dois grupos.")
        rec = c
        if erro:
            i = int(erro) - 1
            rec = c[:i] + ("1" if c[i] == "0" else "0") + c[i + 1:]
            P.passo("O bit trocado no caminho", _g([list(c), list(rec)], cab, "enviado e recebido", erro=[(1, i)]),
                    chave="ruido", secao="7", feito=f"O ruído trocou o bit da posição {erro}: chegou {rec}.",
                    porque="O receptor não sabe disso: ele só tem a palavra que chegou.",
                    repare="Vamos ver se ele descobre qual bit trocou.")
    d = hamming74_decodificar(rec)
    s = d.extra["sindrome"]
    P.passo("Ler a síndrome", _g([list(rec)], cab, f"recebido: {rec}", destaque=[(0, s - 1)] if s else []),
            chave="sindrome", secao="7",
            feito=f"Refizemos as três paridades: s4 s2 s1 = {s:03b} = {s}.",
            porque="A **síndrome**, lida como número, é a posição do bit errado (0 = sem erro).",
            repare=(f"Ela aponta a posição {s}." if s else "Nenhum grupo falhou: a palavra chegou certa."))
    P.passo("Corrigir e tirar os dados", _g([list(rec), list(d.extra["corrigida"])], cab, "recebido e corrigido",
                                            destaque=[(1, s - 1)] if s else []), chave="corrigir", secao="7",
            resultado=f"dados = {d.resultado}" + (f" (bit {s} corrigido)" if s else ""),
            feito=(f"Invertemos o bit da posição {s}: {d.extra['corrigida']}; os dados (posições 3, 5, 6, 7) são "
                   f"{d.resultado}."
                   if s else f"Os dados (posições 3, 5, 6, 7) são {d.resultado}."),
            porque=("Só existem 0 e 1: se o bit apontado pela síndrome está errado, o certo é o contrário dele. "
                    "Inverter esse bit desfaz a troca." if s else
                    "Com a síndrome 0 não há o que corrigir: os dados são os bits das posições 3, 5, 6 e 7."),
            repare="Com 3 bits a mais, o receptor corrige um erro sozinho, sem pedir de novo.")
    return {"codigo": "hamming_corrigir" if corrigir else "hamming74", "valor": w,
            "resultado": d.resultado if corrigir else rec if not erro else hamming74_codificar(w).resultado}


def painel_codigos(valor, codigo, codigo_item="", titulo="", origem="", contexto="", lista=False, erro=0):
    cod = str(codigo or "").strip().lower().replace("-", "_").replace(" ", "")
    if cod not in CODIGOS:
        raise ErroAluno(f"Não conheço o código '{codigo}'. Use um de: {', '.join(CODIGOS)}.")
    if cod == "bcd" and "+" in str(valor):
        cod = "bcd_soma"
    P = Painel(codigo_item, titulo, origem, contexto, f"valor {valor}; código: {CODIGOS[cod]}.")
    if cod == "bcd":
        R = _bcd(P, valor, lista)
    elif cod == "bcd_ler":
        R = _bcd_ler(P, valor, lista)
    elif cod == "bcd_soma":
        R = _bcd_soma(P, valor, lista)
    elif cod == "excesso3":
        R = _excesso3(P, valor, lista)
    elif cod in ("gray", "gray_volta"):
        R = _gray(P, valor, lista, cod == "gray_volta")
    elif cod == "ascii":
        R = _ascii(P, valor, lista)
    elif cod.startswith("paridade"):
        R = _paridade(P, valor, lista, cod.split("_")[1])
    elif cod.startswith("verificar"):
        R = _paridade(P, valor, lista, cod.split("_")[1], verificar=True)
    elif cod == "hamming74":
        R = _hamming(P, valor, lista, erro)
    else:
        R = _hamming(P, valor, lista, corrigir=True)
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        pref = base.split("_")[0]
        ch = next((p["chave"] for p in P.passos if p["chave"] == base), None) or \
            next((p["chave"] for p in P.passos if p["chave"].startswith(pref)), None)
        if ch:
            out[n] = ch
    return out


def objetivo_padrao(R):
    return f"escrever {R['valor']} no código pedido ({CODIGOS.get(R['codigo'], R['codigo'])}), passo a passo."


def resolver_codigos(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"valor": "359", "codigo": "bcd"})
        return {"meu_pendente": True, "exemplos": exemplos}
    d = ex["dados"]
    P, R = painel_codigos(d.get("valor", ""), d.get("codigo", "bcd"), ex.get("codigo", ""), rotulo_sem_codigo(ex),
                          ex.get("origem", ""), ex.get("contexto", ""), lista=eh_lista(ex),
                          erro=int(d.get("erro_na_posicao", 0) or 0))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = [("valor", str(R["valor"])), ("codigo", R["codigo"])]
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def meu_codigos(valor="", codigo="bcd", ia=True, exemplos=None):
    if not str(valor or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, {"valor": "359", "codigo": "bcd"}, motivo="Escreva o valor no campo valor.")
        return None
    P, R = painel_codigos(valor, codigo, "✏️", "Seu problema", "os dados que você digitou",
                          f"Li '{valor}' para o código {CODIGOS.get(str(codigo).lower(), codigo)}.")
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_codigos(atual, resposta):
    from .cenario import caixa
    from .numeros import conferir_bits, veredito
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    r = str(resposta or "").strip().upper().replace(" ", "")
    if not r:
        ex = {"bcd": "0011 0101 1001", "bcd_ler": "748 (ou «não», se a palavra não for BCD)",
              "bcd_soma": "1000 0101", "excesso3": "0101 1010", "gray": "1011", "gray_volta": "1101",
              "ascii": "41 6E 61 (em hexadecimal)", "hamming74": "0110011", "hamming_corrigir": "1011",
              "verificar_par": "«sem erro» ou «erro»", "verificar_impar": "«sem erro» ou «erro»"}.get(
            R["codigo"], "o bit P (0 ou 1) ou a palavra enviada")
        caixa(f"Faça a codificação do {qual} no papel, digite no campo minha_resposta (por exemplo: {ex}) e "
              f"aperte ▶.", "info", "Como usar:")
        return None
    caixa(f"Conferindo a sua resposta para o {qual}.", "info")
    g = str(R["resultado"]).upper()
    if R["codigo"] == "bcd_ler":
        if not R["valido"]:
            ok = r in ("NAO", "NÃO", "INVALIDO", "INVÁLIDO", "NAOEBCD", "NÃOÉBCD")
            return veredito(ok, "Esta palavra não é BCD: tem grupo de 1010 a 1111." if ok else
                            f"Não: {R['valor']} tem grupo acima de 1001, então não é BCD (responda «não»).")
        dado = r.lstrip("0") or "0"
        if not dado.isdigit():
            return veredito(False, f"A resposta deste item é um número decimal (ou «não», se a palavra não for BCD); "
                                   f"li «{resposta}».")
        return veredito(dado == g, f"{R['valor']} em BCD é o número {g}." if dado == g else
                        f"{dado} não confere. Separe {R['valor']} em grupos de 4 bits e leia cada grupo como um "
                        f"dígito (pesos 8, 4, 2, 1); não leia a palavra inteira como um binário só.")
    if R["codigo"].startswith("paridade") and len(r) == 1 and not R.get("texto"):
        return veredito(r == g[0], f"O bit de paridade é {g[0]}." + ("" if r == g[0] else " Conte os 1 da palavra e "
                                                                       "complete para a paridade combinada."))
    if R["codigo"].startswith("verificar"):
        if r in ("OK", "SEMERRO", "CERTO", "1"):
            ok = True
        elif r in ("ERRO", "COMERRO", "ERRADO", "0"):
            ok = False
        else:
            caixa("Responda «sem erro» ou «erro»: a palavra que chegou bate ou não com a paridade combinada?", "aviso",
                  "Como usar:")
            return None
        return veredito(ok == R["ok"], "A palavra chegou " + ("sem erro detectado: a contagem de 1 bate com a "
                        "paridade combinada." if R["ok"] else "com erro: a contagem de 1 não bate com a paridade "
                        "combinada."))
    return conferir_bits(r, g, "a codificação")
