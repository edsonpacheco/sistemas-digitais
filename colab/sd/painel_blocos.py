"""sd.painel_blocos: o painel do nb11_blocos (blocos combinacionais, aulas 14 a 17).

    resolver_blocos(exemplos, item, ia=True) -> ATUAL
    meu_blocos(bloco, entradas, selecao_ou_B, ia=True, exemplos=None) -> ATUAL | None
    conferir_blocos(ATUAL, resposta)      a resposta do aluno, conforme o bloco (saída ativa, código, Y, A>B, soma...)
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
O item escolhe o bloco: o painel só tem os passos daquele bloco. Figura padrão: o bloco desenhado (pinos verdes = 1,
cinza = 0, saída ativa e caminho interno em laranja). Termos das aulas 14 a 17: decodificador (uma saída por
combinação, mintermo, saída ativa em nível baixo, habilitação), codificador de prioridade (bit de válido), display de 7
segmentos, multiplexador (entradas de dados, seleção), demultiplexador, método direto, método do resíduo, comparador
(o primeiro bit diferente decide, cascateamento), meio somador, somador completo, vai-um em fila, atraso do vai-um,
XOR como inversor controlado, somador/subtrator, estouro (overflow).
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_blocos", "meu_blocos", "conferir_blocos", "painel_blocos", "CHAVES", "SECAO_CHAVE", "CAMPOS_MEU",
           "TEMA", "COTIDIANO"]

TEMA = "Blocos combinacionais prontos: decodificador, codificador, multiplexador, comparador e somadores"
COTIDIANO = ("painel do elevador, interfone do prédio, disjuntor geral, ambulância no cruzamento, seletor de entrada da "
             "TV, agulha da ferrovia, ordem do dicionário, recado passado de mão em mão")
CHAVES = ["enunciado", "tente", "entrada", "habilitacao", "saida", "ativo_baixo", "tabela", "saidas", "porta_ou_<F>",
          "bcd", "segmentos", "anodo", "hexa", "coluna", "irrelevantes", "mapa", "sem_x", "ativas", "prioridade", "codigo", "selecao", "caminho",
          "varrer", "direto", "pares", "residuo", "conferir", "alinhar", "bits", "cascata", "tabela_sc", "estagios",
          "atraso", "xor_m", "cin", "estouro", "final"]
SECAO_CHAVE = {2: "saida", 3: "segmentos", 4: "prioridade", 5: "caminho", 6: "residuo", 7: "saida", 8: "bits",
               9: "estagios", 10: "xor_m", 11: "porta_ou"}
BLOCOS = ["decodificador", "decodificador_ativo_0", "decodificador_funcoes", "display7", "display7_anodo",
          "display7_segmento", "codificador", "mux", "mux_gerador", "demux", "comparador", "somador",
          "somador_subtrator"]
CAMPOS_MEU = [
    ("bloco", "um de: " + ", ".join(BLOCOS)),
    ("entradas", "decodificador e decodificador_ativo_0: os bits da entrada (101); decodificador_funcoes: os "
                 "mintermos de cada função (F = 0, 3, 5; ou M = 3, 5, 6, 7; U = 0, 7); display7 e display7_anodo: o "
                 "dígito, de 0 a 15 em decimal (12) ou em hexadecimal (C ou 0xC); display7_segmento: o segmento (a a g); "
                 "codificador: I7...I0 "
                 "(00101100); mux: I0 I1 ... com I0 primeiro (01101001); mux_gerador: os mintermos (3, 5, 6, 7); "
                 "demux: o dado (0 ou 1); comparador e somadores: A em binário"),
    ("selecao_ou_B", "decodificadores: a habilitação EN (vazio = 1, ligado; 0 desliga todas as saídas); "
                     "decodificador_funcoes: quantas variáveis (vazio = o necessário); "
                     "mux e demux: a seleção (110); comparador e somadores: B em binário; mux_gerador: o número de "
                     "variáveis (3); somador_subtrator: B, M (0 soma, 1 subtrai) e, se quiser, os bits, separados "
                     "por vírgula (0101, 1 ou -3, 1, 8: aceita decimal com sinal); os outros blocos não usam"),
]


def _fig(ax):
    return ax.figure


def _tente(P, lista, o_que):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Resolva no papel: {o_que}.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


def _grade(lin, cab, titulo, **kw):
    from .numeros import desenhar_grade
    kw.setdefault("legenda", False)
    return desenhar_grade(lin, cab, titulo, **kw).figure


# ------------------------------------------------------------------------------------------ decodificador
def _decodificador(P, d, lista):
    from .blocos import decodificador, tabela_decodificador, desenhar_bloco
    n = int(d.get("n") or len(str(d.get("entrada", "000"))))
    e = str(d.get("entrada", "0" * n)).rjust(n, "0")
    ab = bool(d.get("ativo_baixo", False))
    en = int(d.get("enable", 1))
    r = decodificador(e, n, ab)
    k = r.extra["k"]
    at = 0 if ab else 1
    y = r.resultado if en else [1 - at] * (2 ** n)
    ent = [(f"A{n - 1 - i}", int(c)) for i, c in enumerate(e)] + ([("EN", en)] if "enable" in d else [])
    so_ent = desenhar_bloco(f"Decodificador {n}→{2 ** n}: as entradas", ent, [(f"Y{i}", "?") for i in range(2 ** n)],
                            nome_bloco=f"DEC {n}→{2 ** n}")
    P.passo("Ler a entrada como número", _fig(so_ent), chave="entrada", secao="2",
            feito=f"As entradas {' '.join(f'A{n - 1 - i}={c}' for i, c in enumerate(e))} formam o número {k}.",
            porque="O **decodificador** tem uma saída por combinação das entradas: ele 'aponta' para a saída de mesmo "
                   "número.",
            repare=f"A{n - 1} é o bit de maior peso.")
    _tente(P, lista, "qual saída fica ativa")
    if "enable" in d:
        P.passo("A habilitação", None, chave="habilitacao", secao="2",
                feito=f"EN = {en}: o bloco {'funciona' if en else 'fica desligado'}.",
                porque="A **habilitação** é o disjuntor geral: desligada, nenhuma saída fica ativa.",
                repare="É ela que junta dois decodificadores 2:4 num 3:8.")
    fig = desenhar_bloco(f"Decodificador {n}→{2 ** n}" + (" (saídas ativas em 0)" if ab else ""), ent,
                         [(f"Y{i}", v, en and i == k) for i, v in enumerate(y)], nome_bloco=f"DEC {n}→{2 ** n}")
    termo = " ".join(f"A{n - 1 - i}" + ("" if c == "1" else "'") for i, c in enumerate(e))
    P.passo(f"Ativar só a saída Y{k}", _fig(fig), chave="saida", secao="2",
            feito=(f"Só Y{k} ficou ativa." if en else
                   f"Com EN = 0, nenhuma saída ficou ativa: todas em {1 - at}, mesmo com a entrada {e}."),
            porque=f"Cada saída é um **mintermo**: Y{k} = {termo} só vale 1 quando as entradas são exatamente {e}.",
            repare=f"As outras {2 ** n - 1} saídas ficam inativas.")
    if ab:
        P.passo("Ativa em nível baixo", _fig(desenhar_bloco("Saídas com a bolinha: ativa = 0", ent,
                                                            [(f"Y{i}", v, en and i == k) for i, v in enumerate(y)],
                                                            nome_bloco=f"DEC {n}→{2 ** n}")),
                chave="ativo_baixo", secao="2",
                feito=(f"Aqui, ativa quer dizer 0: Y{k} = 0 e todas as outras ficam em 1." if en else
                       "Aqui, ativa quer dizer 0; com EN = 0, todas as saídas ficam em 1 (nenhuma ativa)."),
                porque="Com a **bolinha** na saída, ela age em nível baixo, como no 74138.",
                repare="A saída ativa continua sendo a de número igual à entrada.")
    cab = [f"A{n - 1 - i}" for i in range(n)] + [f"Y{i}" for i in range(2 ** n)]
    if n <= 3:
        P.passo("A tabela inteira", _grade(tabela_decodificador(n, ab), cab, "tabela-verdade do decodificador",
                                           destaque_linhas={k}), chave="tabela", secao="2",
                feito="Uma linha por combinação das entradas; em cada linha, uma só saída ativa.",
                porque="Cada coluna de saída é um mintermo.", repare="A linha da entrada deste item está em laranja.")
    P.passo("A resposta", None, chave="final", secao="2",
            resultado=(f"entrada {e} → Y{k} ativa (= {at}); saídas Y0 a Y{2 ** n - 1} = {''.join(map(str, y))}"
                       if en else f"EN = 0: nenhuma saída ativa; Y0 a Y{2 ** n - 1} = {''.join(map(str, y))}"),
            feito=f"Com a entrada {e}" + (f", a saída Y{k} fica em {at}." if en else ", o bloco está desligado."),
            porque="O programa simulou o bloco e conferiu cada saída pelo seu mintermo.",
            repare="No painel do elevador: uma lâmpada por andar.")
    if en:
        P.aposta("qual saída fica ativa?", [f"Y{i}" for i in range(2 ** n)] if n <= 3 else
                 [f"Y{j}" for j in (k - 1, k, k + 1) if 0 <= j < 2 ** n], certo=f"Y{k}", revela_em=P.indice("saida"))
    else:
        P.aposta("com EN = 0, quantas saídas ficam ativas?", ["nenhuma", "uma", "todas"], certo="nenhuma",
                 revela_em=P.indice("habilitacao"))
    return {"bloco": "decodificador", "resultado": f"Y{k}" if en else "nenhuma", "dados": d,
            "saidas": "".join(map(str, y)), "ativo_baixo": ab}


def _funcoes(P, d, lista):
    from .blocos import decodificador
    fun = d["funcoes"]
    n = int(d.get("n") or 3)
    vs = str(d.get("variaveis") or "ABCDEFGH"[:n])
    lin = []
    for k in range(2 ** n):
        lin.append(list(format(k, f"0{n}b")) + [f"Y{k}"] + [int(k in ms) for ms in fun.values()])
    cab = list(vs) + ["saída ativa"] + list(fun)
    P.passo("Uma saída por mintermo", _grade(lin, cab, "o decodificador e as funções"), chave="saidas", secao="2",
            feito=f"O decodificador {n}→{2 ** n} acende uma saída para cada combinação de {', '.join(vs)}.",
            porque="Cada saída Y_k é um **mintermo**: o decodificador gera todos de uma vez.",
            repare="Falta só juntar, para cada função, as saídas dos seus mintermos.")
    _tente(P, lista, "quais saídas cada função junta")
    for j, (nome, ms) in enumerate(fun.items()):
        for k in range(2 ** n):   # conferência: a OU das saídas reproduz a função
            y = decodificador(k, n).resultado
            assert int(any(y[i] for i in ms)) == int(k in ms)
        P.passo(f"A porta OU de {nome}", _grade(lin, cab, f"{nome} = OU de " + " + ".join(f"Y{i}" for i in ms),
                                                destaque_linhas=set(ms), destaque_colunas={len(vs) + 1 + j}),
                chave=f"porta_ou_{nome}" if j else "porta_ou", secao="11",
                feito=f"{nome} = " + " + ".join(f"Y{i}" for i in ms) + f": uma porta OU de {len(ms)} entradas.",
                porque="O decodificador já gera todos os mintermos: uma porta OU junta as saídas dos mintermos em que a "
                       "função vale 1, e a função está pronta.",
                repare="As linhas em laranja são os mintermos da função.")
    P.passo("O circuito", None, chave="final", secao="11",
            resultado="; ".join(f"{n_} = " + " + ".join(f"Y{i}" for i in ms) for n_, ms in fun.items()),
            feito=f"Um decodificador {n}→{2 ** n} e {_pl(len(fun), 'uma porta OU', f'{len(fun)} portas OU')}.",
            porque="Conferido linha a linha: cada OU vale 1 exatamente nos mintermos da função.",
            repare="Com muitas funções das mesmas entradas, um decodificador costuma sair mais barato que portas "
                   "avulsas.")
    return {"bloco": "funcoes", "resultado": "", "dados": d}


def _display(P, d, lista):
    from .blocos import display7, desenhar_7seg, tabela_7seg, mintermos_segmento, SEGMENTOS
    from .kmap import karnaugh
    import matplotlib.pyplot as plt
    out = {"bloco": "display7", "dados": d, "resultado": ""}
    if "digito" in d:
        dg = int(d["digito"])
        r = display7(dg, bool(d.get("anodo_comum", False)))
        P.passo("O dígito em 4 bits", None, chave="bcd", secao="3",
                feito=f"O dígito {dg:X} chega ao decodificador como {dg:04b} (D C B A).",
                porque="O decodificador BCD → 7 segmentos recebe o dígito em 4 bits.",
                repare="Cada um dos 7 segmentos é uma saída: uma função das 4 entradas.")
        _tente(P, lista, "quais segmentos acendem")
        acesos = [c for c, v in zip("abcdefg", SEGMENTOS[dg]) if v == "1"]
        P.passo("Os segmentos acesos", desenhar_7seg(dg, titulo=f"dígito {dg:X}").figure, chave="segmentos",
                secao="3",
                feito=f"Para desenhar o {dg:X} acendem {_lista(acesos)}.",
                porque="O **display de 7 segmentos** desenha cada dígito com os segmentos a a g.",
                repare="Anodo comum: o segmento acende com 0." if d.get("anodo_comum") else
                       "Catodo comum: o segmento acende com 1.")
        out["resultado"] = "".join(acesos)
        if d.get("anodo_comum"):
            niv = r.resultado
            P.passo("Anodo comum: aceso = 0", _grade([list(SEGMENTOS[dg]), list(niv)], list("abcdefg"),
                                                     "1ª linha: aceso; 2ª: o nível no pino",
                                                     destaque_linhas={1}), chave="anodo", secao="3",
                    feito=f"Em **anodo comum**, os pinos dos segmentos acesos vão a 0: a b c d e f g = {' '.join(niv)}.",
                    porque="No anodo comum o LED liga quando o pino vai a nível baixo: cada saída sai invertida.",
                    repare="O mesmo decodificador serve, com um inversor em cada saída.")
            out["niveis"] = niv
        if dg > 9:
            letras = {10: "A", 11: "b", 12: "C", 13: "d", 14: "E", 15: "F"}
            P.passo("10 a 15 viram letras", _grade([list(format(k, "04b")) + list(SEGMENTOS[k]) for k in range(10, 16)],
                                                   list("DCBA") + list("abcdefg"),
                                                   "10 a 15 em hexadecimal: " + " ".join(letras.values()),
                                                   destaque_linhas={dg - 10}),
                    chave="hexa", secao="3",
                    feito=f"{dg} = {dg:04b} desenha a letra {letras[dg]}; as entradas 10 a 15 viram A, b, C, d, E, F.",
                    porque="Num decodificador hexadecimal, 10 a 15 existem: essas linhas deixam de ser irrelevantes (X).",
                    repare="b e d em minúscula, para não confundir com 8 e 0.")
        else:
            P.passo("A tabela 0 a 9", _grade(tabela_7seg(9), list("DCBA") + list("abcdefg"),
                                             "BCD → 7 segmentos (1 = aceso)", destaque_linhas={dg}),
                    chave="tabela", secao="3", feito="A tabela completa do decodificador BCD → 7 segmentos.",
                    porque="Uma linha por dígito, uma coluna por segmento.", repare="A linha do dígito está em laranja.")
    seg = d.get("segmento")
    if seg and "digito" not in d:
        m, x = mintermos_segmento(seg)
        m, x = list(d.get("mintermos", m)), list(d.get("irrelevantes", x))
        fig, axs = plt.subplots(1, 10, figsize=(11, 2))
        for k in range(10):
            desenhar_7seg(k, axs[k], cor="#2e9e44" if k in m else "#bbbbbb", titulo=f"{k}: {seg}={int(k in m)}")
        P.passo(f"A coluna do segmento {seg}", fig, chave="coluna", secao="3",
                feito=f"O segmento {seg} acende nos dígitos {_lista(m)}.",
                porque="Cada segmento é uma função das 4 entradas D C B A.",
                repare="Em verde, os dígitos em que ele acende.")
        _tente(P, lista, f"a equação do segmento {seg}")
        P.passo("10 a 15 não existem em BCD", None, chave="irrelevantes", secao="3",
                feito=f"As entradas {_lista(x)} nunca chegam: são **irrelevantes** (X).",
                porque="Em BCD só existem os dígitos 0 a 9.", repare="Os X podem entrar nos grupos do mapa.")
        R = karnaugh(str(d.get("variaveis", "DCBA")), m, x)
        figm = R.figura(len(R.etapas))
        figm.suptitle(f"Mapa do segmento {seg}: os grupos escolhidos", fontsize=12)
        P.passo(f"O mapa do segmento {seg}", figm, chave="mapa", secao="3",
                resultado=f"{seg} = {R.expressao}",
                feito=f"No mapa de Karnaugh, com os X: {seg} = {R.expressao}.",
                porque="Os grupos podem usar os X; cada grupo vira um termo.",
                repare="Sem os X, a expressão seria maior.")
        out["resultado"] = str(R.expressao)
        from .expr import literais
        R0 = karnaugh(str(d.get("variaveis", "DCBA")), m, [])
        l1, l0 = literais(R.expressao), literais(R0.expressao)
        fig0 = R0.figura(len(R0.etapas))
        fig0.suptitle(f"Mapa do segmento {seg} sem os X: 10 a 15 valendo 0", fontsize=12)
        P.passo("Sem os X", fig0, chave="sem_x", secao="3",
                feito=f"Tratando 10 a 15 como 0: {seg} = {R0.expressao} ({l0} letras, contra {l1} com os X).",
                porque="Sem os **irrelevantes**, os grupos não podem crescer sobre as casas 10 a 15.",
                repare="Os X não mudam o que o display mostra de 0 a 9; só deixam o circuito menor." if l0 > l1 else
                       "Aqui os X não reduziram a expressão.")
        P.passo("Em anodo comum", None, chave="anodo", secao="3",
                resultado=f"{seg} = {R.expressao} (catodo comum); ({R.expressao})' no pino (anodo comum)",
                feito=f"Em **anodo comum**, o pino do segmento {seg} recebe o inverso: ({R.expressao})'.",
                porque="No anodo comum o segmento acende com 0: o mesmo circuito, com um inversor na saída.",
                repare="A equação do segmento não muda; muda só o nível que acende.")
    elif "digito" in d:
        P.passo("A resposta", None, chave="final", secao="3", resultado=f"dígito {int(d['digito']):X}: acendem "
                                                                         f"{_lista(list(out['resultado']))}",
                feito="Os segmentos acesos desenham o dígito.", porque="Conferido pela tabela do decodificador.",
                repare="Sete equações, ou um CI só.")
    return out


# ------------------------------------------------------------------------------------------ codificador
def _codificador(P, d, lista):
    from .blocos import codificador_prioridade, desenhar_bloco
    e = str(d["entradas"])
    ab = bool(d.get("ativo_baixo", False))
    r = codificador_prioridade(e, ab)
    N = len(e)
    at = "0" if ab else "1"
    ativas = [N - 1 - i for i, c in enumerate(e) if c == at]
    ent = [(f"I{N - 1 - i}", int(c)) for i, c in enumerate(e)]
    P.passo("As entradas ativas", _fig(desenhar_bloco("Codificador: as entradas", ent, [("Q", "?")],
                                                      nome_bloco="COD. PRIOR.")), chave="ativas", secao="4",
            feito=("Estão ativas: " + _lista([f"I{k}" for k in ativas]) + ".") if ativas else "Nenhuma entrada ativa.",
            porque="O **codificador** devolve o número da entrada ativa.",
            repare="Duas ou mais ativas ao mesmo tempo: quem ganha?")
    _tente(P, lista, "o código de saída e o bit V")
    venc = max(ativas) if ativas else None
    fig = desenhar_bloco("Codificador com prioridade", ent,
                         [(f"Q{len(r.resultado) - 1 - i}", int(c)) for i, c in enumerate(r.resultado)]
                         + [("V", r.extra["V"], True)],
                         ligacao=(N - 1 - venc, 0) if venc is not None else None, nome_bloco="COD. PRIOR.")
    P.passo("A de maior índice vence", _fig(fig), chave="prioridade", secao="4",
            feito=(f"Das ativas {_lista([f'I{k}' for k in ativas])}, venceu I{venc}." if venc is not None else
                   "Ninguém venceu: nenhuma entrada ativa."),
            porque="No **codificador de prioridade**, a entrada de maior índice vence, como a ambulância no cruzamento.",
            repare="As outras ativas são ignoradas.")
    P.passo("O código e o V", None, chave="codigo", secao="4", resultado=f"código {r.resultado}, V = {r.extra['V']}",
            feito=f"Sai o código {r.resultado}" + (f" ({venc} em binário)" if venc is not None else "")
                  + f" e V = {r.extra['V']}.",
            porque="O **bit de válido** V diz se alguma entrada está ativa.",
            repare="Sem V, 'nenhuma ativa' e 'só I0 ativa' dariam o mesmo código 0...0.")
    P.aposta("qual entrada vence?", [f"I{k}" for k in sorted(ativas)] or ["nenhuma"],
             certo=f"I{venc}" if venc is not None else "nenhuma", revela_em=P.indice("prioridade"))
    return {"bloco": "codificador", "resultado": r.resultado, "dados": d}


# ------------------------------------------------------------------------------------------ mux, demux
def _mux(P, d, lista):
    from .blocos import mux, desenhar_bloco, _lista_bits, _bits
    D = _lista_bits(d["dados"])
    k = max(1, (len(D) - 1).bit_length())
    s = _bits(d.get("sel", "0"), k)
    i = int(s, 2)
    r = mux(D, s)
    Y = str(d.get("nome_saida") or "Y")   # o nome da saída no slide do item (Z, Y...)
    ent = [(f"I{j}", v) for j, v in enumerate(D)]
    sel = [(f"S{k - 1 - j}", int(c)) for j, c in enumerate(s)]
    P.passo("A seleção como número", _fig(desenhar_bloco(f"Mux {len(D)}→1", ent, [(Y, "?")], sel,
                                                         nome_bloco=f"MUX {len(D)}→1")), chave="selecao", secao="5",
            feito=f"A seleção {s} é o número {i}.",
            porque="As entradas de **seleção** escolhem qual entrada de dados chega à saída.",
            repare="I0 é a primeira entrada de dados.")
    _tente(P, lista, f"o valor da saída {Y}")
    P.passo(f"I{i} chega à saída", _fig(desenhar_bloco(f"Mux {len(D)}→1: a seleção {s} liga I{i} a {Y}", ent,
                                                       [(Y, r.resultado, True)], sel, ligacao=(i, 0),
                                                       nome_bloco=f"MUX {len(D)}→1")), chave="caminho", secao="5",
            feito=f"A seleção {s} liga I{i} à saída: {Y} = {r.resultado}.",
            porque="O **multiplexador** é um seletor: como o seletor de entrada da TV.",
            repare="As outras entradas de dados não chegam à saída.")
    if d.get("sequencia_sel"):
        lin = [[x, f"I{int(x, 2)}", mux(D, x).resultado] for x in d["sequencia_sel"]]
        P.passo("A seleção varrendo as entradas", _grade(lin, ["seleção", "entrada escolhida", Y],
                                                          "uma entrada por vez, no mesmo fio"),
                chave="varrer", secao="5",
                feito="Variando a seleção, cada entrada passa pelo fio de saída na sua vez: "
                      + ", ".join(str(l[2]) for l in lin) + ".",
                porque="Assim vários sensores dividem um só fio até a central.",
                repare="A central sabe de quem é cada valor pela seleção do momento.")
    P.passo("A resposta", None, chave="final", secao="5", resultado=f"S = {s} → {Y} = I{i} = {r.resultado}",
            feito=f"{Y} = {r.resultado}.", porque="Simulado e conferido pela soma de mintermos da seleção.",
            repare="Mude a seleção na célula ✏️ e veja outra entrada chegar.")
    P.aposta("qual entrada chega à saída?", [f"I{j}" for j in range(len(D))], certo=f"I{i}",
             revela_em=P.indice("caminho"))
    return {"bloco": "mux", "resultado": str(r.resultado), "dados": d}


def _gerador(P, d, lista):
    from .blocos import mux_gerador, desenhar_bloco
    vs = str(d.get("variaveis") or "ABCDE"[:int(d.get("n_vars", 3))])
    n = len(vs)
    ms = [int(x) for x in d.get("mintermos", [])]
    xs = [int(x) for x in d.get("irrelevantes", [])]
    met = str(d.get("metodo", "residuo"))
    f = str(d.get("nome_saida") or "f")   # o nome da função no slide do item (M, F, R...)
    tv = [list(format(k, f"0{n}b")) + [("X" if k in xs else int(k in ms))] for k in range(2 ** n)]
    P.passo("A tabela-verdade da função", _grade(tv, list(vs) + [f], f"{f} = Σm({', '.join(map(str, ms))})",
                                                 destaque_linhas=set(ms)), chave="tabela", secao="6",
            feito=f"A função vale 1 nas linhas {_lista(ms)}.",
            porque="O mux vai reproduzir esta coluna.", repare="As linhas em laranja são os 1.")
    _tente(P, lista, "o que ligar em cada entrada de dados do mux")
    out = {"bloco": "mux_gerador", "dados": d}
    if met == "direto":
        r = mux_gerador(ms, n, list(vs), xs, metodo="direto")
        fig = desenhar_bloco(f"Mux {2 ** n}→1: método direto", [(f"I{j}", v) for j, v in enumerate(r.resultado)],
                             [(f, "")], [(v, "") for v in vs], nome_bloco=f"MUX {2 ** n}→1")
        P.passo("Uma entrada por linha", _fig(fig), chave="direto", secao="6",
                feito=f"As variáveis {', '.join(vs)} vão na seleção; cada I_i recebe o valor da linha i: "
                      f"I0…I{2 ** n - 1} = {''.join(map(str, r.resultado))}.",
                porque="No **método direto**, o mux tem uma entrada para cada linha da tabela-verdade.",
                repare=f"Um mux {2 ** n}→1, com as entradas ligadas a 0 ou a 1.")
        out["resultado"] = ", ".join(map(str, r.resultado))
    else:
        r = mux_gerador(ms, n, list(vs), xs, metodo="residuo")
        P.passo("Pares de linhas", _grade(r.tabela, r.cabecalho, f"cada I_i olha as linhas com {vs[-1]} = 0 e = 1"),
                chave="pares", secao="6",
                feito=f"{', '.join(vs[:-1])} vão na seleção; a última variável, {vs[-1]}, fica de fora.",
                porque=f"No **método do resíduo**, cada I_i vê duas linhas da tabela: {vs[-1]} = 0 e {vs[-1]} = 1.",
                repare=f"O mux fica com metade do tamanho: {2 ** (n - 1)}→1.")
        fig = desenhar_bloco(f"Mux {2 ** (n - 1)}→1: método do resíduo",
                             [(f"I{j}", v) for j, v in enumerate(r.resultado)], [(f, "")],
                             [(v, "") for v in vs[:-1]], nome_bloco=f"MUX {2 ** (n - 1)}→1")
        P.passo("Cada I_i é 0, 1, x ou x'", _fig(fig), chave="residuo", secao="6",
                feito="As entradas ficam: " + ", ".join(f"I{j} = {v}" for j, v in enumerate(r.resultado)) + ".",
                porque=f"Se {f} vale 0 nas duas linhas, I_i = 0; nas duas 1, I_i = 1; se acompanha {vs[-1]}, I_i = "
                       f"{vs[-1]}; se é o contrário, {vs[-1]}'.",
                repare=f"Um mux {2 ** (n - 1)}→1 e, no máximo, um inversor.")
        out["resultado"] = ", ".join(r.resultado)
        rd = mux_gerador(ms, n, list(vs), xs, metodo="direto")
        P.passo("E pelo método direto?", None, chave="direto", secao="6",
                corpo_html=tabela_html([f"I{j}" for j in range(2 ** n)], [list(map(str, rd.resultado))], {}),
                feito=f"No **método direto**, todas as {n} variáveis vão na seleção de um mux {2 ** n}→1 e cada I_i "
                      f"recebe 0 ou 1, a coluna da tabela: I0…I{2 ** n - 1} = {''.join(map(str, rd.resultado))}.",
                porque=f"O direto não pede inversor, mas o mux tem o dobro de entradas ({2 ** n} contra "
                       f"{2 ** (n - 1)}).",
                repare="O resíduo troca metade do mux por, no máximo, um inversor.")
    P.passo("Conferir todas as linhas", None, chave="conferir", secao="6",
            resultado="entradas: " + out["resultado"],
            feito=f"Simulamos o mux nas {2 ** n} combinações: ele reproduz a função em todas.",
            porque="Conferir antes de montar.", repare="Um mux faz qualquer função das suas variáveis de seleção.")
    return out


def _demux(P, d, lista):
    from .blocos import demux, desenhar_bloco
    s = str(d.get("sel", "0")).rjust(int(d.get("n_sel", len(str(d.get("sel", "0"))))), "0")
    dd = int(d.get("d", 1))
    r = demux(dd, s, len(s))
    i = int(s, 2)
    sel = [(f"S{len(s) - 1 - j}", int(c)) for j, c in enumerate(s)]
    P.passo("A seleção", None, chave="selecao", secao="7", feito=f"A seleção {s} é o número {i}.",
            porque="A seleção diz para qual saída o dado vai.", repare="Como a agulha da ferrovia.")
    _tente(P, lista, "em qual saída aparece o dado")
    P.passo(f"O dado vai para Y{i}", _fig(desenhar_bloco(f"Demux 1→{2 ** len(s)}", [("D", dd)],
                                                        [(f"Y{j}", v, j == i) for j, v in enumerate(r.resultado)],
                                                        sel, ligacao=(0, i), nome_bloco="DEMUX")),
            chave="saida", secao="7", resultado=f"Y{i} = {dd}; as outras saídas = 0",
            feito=f"O dado {dd} foi para Y{i}; as outras saídas ficaram em 0.",
            porque="O **demultiplexador** faz o caminho inverso do mux: um dado, várias saídas.",
            repare="É um decodificador com o dado na habilitação.")
    return {"bloco": "demux", "resultado": f"Y{i}", "dados": d}


# ------------------------------------------------------------------------------------------ comparador
def _comparador(P, d, lista):
    from .blocos import comparador, comparador_cascata, desenhar_bloco
    r = comparador(str(d["a"]), str(d["b"]))
    a, b = r.extra["a"], r.extra["b"]
    n = len(a)
    cab = [f"2^{n - 1 - i}" for i in range(n)]
    dec = next((i for i in range(n) if a[i] != b[i]), None)
    P.passo("A e B lado a lado", _grade([list(a), list(b)], cab, f"A = {a} ({int(a, 2)}) e B = {b} ({int(b, 2)})"),
            chave="alinhar", secao="8", feito=f"A = {a} e B = {b}, bit a bit, do maior peso para o menor.",
            porque="Comparamos como no dicionário: primeiro a primeira letra.", repare="Mesmo número de bits nos dois.")
    _tente(P, lista, "qual é maior e qual bit decide")
    P.passo("O primeiro bit diferente decide",
            _grade([list(a), list(b)], cab, "A (1ª linha) e B (2ª)", destaque=[(0, dec), (1, dec)] if dec is not None
                   else []), chave="bits", secao="8",
            feito=(f"Os bits são iguais até o bit {n - 1 - dec}; ali A tem {a[dec]} e B tem {b[dec]}: {r.resultado}."
                   if dec is not None else "Todos os bits são iguais: A = B."),
            porque="**O primeiro bit diferente decide**: o peso dele vale mais que todos os bits de menor peso juntos.",
            repare="A = B só quando todos os pares de bits são iguais.")
    fig = desenhar_bloco("Comparador", [(f"A{n - 1 - i}", int(c)) for i, c in enumerate(a)]
                         + [(f"B{n - 1 - i}", int(c)) for i, c in enumerate(b)],
                         [(k, v, v == 1) for k, v in r.extra["saidas"].items()], nome_bloco="COMPARADOR")
    P.passo("As saídas", _fig(fig), chave="saidas", secao="8",
            feito="Uma saída vale 1: " + r.resultado + ".", porque="O comparador tem as saídas A>B, A=B e A<B.",
            repare="As outras duas ficam em 0.")
    kb = int(d.get("bits_por_bloco", 4))
    if d.get("cascata") or n > kb:
        c = comparador_cascata(a, b, kb)
        P.passo("Blocos em cascata", None, chave="cascata", secao="8",
                corpo_html=tabela_html(c.cabecalho, c.tabela, {i: "repare" for i, l in enumerate(c.tabela)
                                                               if l[3] != "A=B"}),
                feito=f"Com comparadores de {kb} bits: os blocos mais significativos empataram; decidiu o bloco em "
                      f"laranja.",
                porque="No **cascateamento**, um bloco só usa a entrada de cascata quando os seus bits são iguais.",
                repare="Como comparar datas: ano, depois mês, depois dia.")
    P.passo("A resposta", None, chave="final", secao="8", resultado=r.resultado,
            feito=f"{int(a, 2)} e {int(b, 2)}: {r.resultado}.", porque="Conferido com os números inteiros.",
            repare="No termostato, A>B já é o alarme.")
    P.aposta("qual é a resposta?", ["A>B", "A=B", "A<B"], certo=r.resultado, revela_em=P.indice("bits"))
    return {"bloco": "comparador", "resultado": r.resultado, "dados": d}


# ------------------------------------------------------------------------------------------ somadores
def _somador(P, d, lista):
    from .blocos import ripple_carry, tabela_somador_completo, desenhar_ripple
    n = int(d.get("n") or max(len(str(d["a"])), len(str(d["b"]))))
    r = ripple_carry(str(d["a"]), str(d["b"]), int(d.get("cin", 0)), n)
    a, b = str(d["a"]).rjust(n, "0"), str(d["b"]).rjust(n, "0")
    P.passo("O somador completo", _grade(tabela_somador_completo(), ["A", "B", "Cin", "S", "Cout"],
                                         "somador completo: soma 3 bits"), chave="tabela_sc", secao="9",
            feito="O **somador completo** soma A, B e o vai-um que chega (Cin) e dá a soma S e o vai-um Cout.",
            porque="O **meio somador** só soma 2 bits; as colunas do meio precisam somar também o vai-um.",
            repare="S = A ⊕ B ⊕ Cin; Cout = AB + Cin(A ⊕ B).")
    _tente(P, lista, f"a soma {a} + {b} estágio a estágio")
    cad = [k for k, l in enumerate(r.tabela) if l[5]]
    P.passo("O vai-um em fila", desenhar_ripple(r), chave="estagios", secao="9",
            feito=f"{n} somadores completos em fila: o vai-um de cada um entra no seguinte. "
                  + (f"Houve vai-um nos estágios {_lista(cad)}." if cad else "Não houve vai-um."),
            porque="É o somador **ripple-carry**: o vai-um vai em fila, como um recado passado de mão em mão.",
            repare="Em laranja, os vai-uns que valem 1.")
    P.passo("O atraso do vai-um", desenhar_ripple(r, "a cadeia de vai-um mais longa"), chave="atraso", secao="9",
            feito=f"A cadeia mais longa de vai-um teve "
                  f"{_pl(r.extra['cadeia_maxima'], 'um estágio', str(r.extra['cadeia_maxima']) + ' estágios')}.",
            porque="Cada estágio espera o vai-um do anterior: é o **atraso do vai-um**.",
            repare="O pior caso é o vai-um atravessar todos os estágios; o **vai-um antecipado** evita a espera.")
    tot = int(r.resultado, 2) + 2 ** n * r.extra["carry_out"]
    P.passo("A soma", None, chave="final", secao="9",
            resultado=f"{a} + {b} = {r.extra['carry_out']}{r.resultado} ({int(a, 2)} + {int(b, 2)} = {tot})",
            feito=f"Soma {r.resultado} e vai-um final {r.extra['carry_out']}.",
            porque="Conferido com a soma dos números inteiros.", repare=f"Com {n} bits, o vai-um final é o {n + 1}º bit.")
    return {"bloco": "somador", "resultado": f"{r.extra['carry_out']}{r.resultado}", "dados": d}


def _somsub(P, d, lista):
    from .blocos import somador_subtrator, desenhar_ripple
    from .aritmetica import _bits_c2
    n = int(d.get("bits") or d.get("n") or 4)
    M = int(d.get("M", 1))
    a, b = d["a"], d["b"]
    r = somador_subtrator(a, b, M, n)
    ab, bb = _bits_c2(a, n), _bits_c2(b, n)
    bx = "".join(str(int(x) ^ M) for x in bb)
    cab = [f"2^{n - 1 - i}" for i in range(n)]
    P.passo("B passa pelas XOR", _grade([list(bb), [str(M)] * n, list(bx)], cab, "B, M e B ⊕ M",
                                        destaque_linhas={2} if M else set()), chave="xor_m", secao="10",
            feito=f"Com M = {M}, B = {bb} passou pelas XOR e virou {bx}.",
            porque="A **XOR é um inversor controlado**: com M = 1 ela inverte, com M = 0 deixa passar.",
            repare=f"Aqui o circuito vai {'subtrair' if M else 'somar'}.")
    _tente(P, lista, "o resultado e se houve estouro")
    P.passo("M entra como vai-um inicial", desenhar_ripple(r, f"{r.extra['operacao']}: C0 = M = {M}"), chave="cin",
            secao="10",
            feito=f"M = {M} entrou como o vai-um do primeiro estágio.",
            porque="Inverter e somar 1 é o **complemento de 2**: com M = 1, o mesmo somador faz A − B.",
            repare="Os vai-uns que valem 1 estão em laranja.")
    c = r.passos  # noqa
    ov = r.extra["overflow"]
    P.passo("Verificar o estouro", None, chave="estouro", secao="10",
            feito=("Os dois últimos vai-uns são diferentes: **estouro (overflow)**." if ov else
                   "Os dois últimos vai-uns são iguais: **sem estouro (overflow)**."),
            porque="Uma XOR entre o vai-um que entra e o que sai do bit de sinal detecta o estouro.",
            repare=(f"O certo seria {r.extra['verdadeiro']}, que não cabe em {n} bits com sinal." if ov else
                    f"O resultado {r.resultado} vale {r.extra['valor']}, que é o certo."))
    P.passo("O resultado", None, chave="final", secao="10",
            resultado=f"{r.extra['operacao']} → {r.resultado} = {r.extra['valor']}" + (" (estouro)" if ov else ""),
            feito=f"{r.extra['operacao']}: {r.resultado}, que vale {r.extra['valor']} com sinal.",
            porque="Conferido com a conta dos números inteiros e com a regra dos vai-uns.",
            repare=f"Faixa de {n} bits com sinal: {-(2 ** (n - 1))} a {2 ** (n - 1) - 1}.")
    P.aposta("vai dar estouro?", ["sim", "não"], certo="sim" if ov else "não", revela_em=P.indice("estouro"))
    return {"bloco": "somador_subtrator", "resultado": r.resultado, "estouro": ov, "dados": d}


def _qual(d):
    b = str(d.get("bloco", "")).lower()
    if b == "decodificador" and d.get("funcoes"):
        return "funcoes"
    if b in ("decodificador", "display7") and (d.get("display7") or b == "display7"):
        return "display7"
    if b == "mux" and "mintermos" in d:
        return "mux_gerador"
    if b == "somador" and "M" in d:
        return "somador_subtrator"
    return b


def _resumo(q, d):
    """Os dados do item em uma linha, com os nomes da aula (e não os nomes internos dos campos do registro)."""
    from .blocos import _lista_bits
    if q == "decodificador":
        n = int(d.get("n") or len(str(d.get("entrada", "000"))))
        t = (f"decodificador {n}→{2 ** n}" + (" com as saídas ativas em 0" if d.get("ativo_baixo") else "")
             + f"; entrada {str(d.get('entrada', '0' * n)).rjust(n, '0')}")
        return t + (f"; habilitação EN = {d['enable']}" if "enable" in d else "")
    if q == "funcoes":
        n = int(d.get("n") or 3)
        return (f"decodificador {n}→{2 ** n} e portas OU; "
                + "; ".join(f"{k} = Σm({', '.join(map(str, v))})" for k, v in d["funcoes"].items()))
    if q == "display7":
        if "digito" in d:
            return (f"display de 7 segmentos de {'anodo' if d.get('anodo_comum') else 'catodo'} comum; dígito "
                    f"{int(d['digito']):X}")
        return f"display de 7 segmentos de catodo comum; segmento {d.get('segmento')}; entradas D C B A"
    if q == "codificador":
        e = str(d["entradas"])
        return (f"codificador de prioridade; entradas I{len(e) - 1}...I0 = {e}"
                + (", ativas em 0" if d.get("ativo_baixo") else ""))
    if q == "mux":
        D = _lista_bits(d["dados"])
        return (f"mux {len(D)}→1; entradas I0 a I{len(D) - 1} = {' '.join(map(str, D))}; seleção {d.get('sel', '0')}; "
                f"saída {d.get('nome_saida') or 'Y'}")
    if q == "mux_gerador":
        vs = str(d.get("variaveis") or "ABCDE"[:int(d.get("n_vars", 3))])
        xs = d.get("irrelevantes") or []
        return (f"mux como gerador de função; {d.get('nome_saida') or 'f'}({', '.join(vs)}) = "
                f"Σm({', '.join(map(str, d.get('mintermos', [])))})"
                + (f", irrelevantes {', '.join(map(str, xs))}" if xs else "")
                + f"; método {'direto' if str(d.get('metodo', 'residuo')) == 'direto' else 'do resíduo'}")
    if q == "demux":
        s = str(d.get("sel", "0")).rjust(int(d.get("n_sel", len(str(d.get("sel", "0"))))), "0")
        return f"demux 1→{2 ** len(s)}; dado D = {int(d.get('d', 1))}; seleção {s}"
    if q == "comparador":
        return (f"comparador; A = {d['a']} e B = {d['b']}"
                + (f"; em blocos de {int(d.get('bits_por_bloco', 4))} bits" if d.get("cascata") else ""))
    if q == "somador":
        n = int(d.get("n") or max(len(str(d["a"])), len(str(d["b"]))))
        return f"somador de {n} bits; A = {d['a']} e B = {d['b']}; vai-um de entrada {int(d.get('cin', 0))}"
    if q == "somador_subtrator":
        M = int(d.get("M", 1))
        return (f"somador/subtrator de {int(d.get('bits') or d.get('n') or 4)} bits; A = {d['a']}, B = {d['b']} e "
                f"M = {M} ({'subtrai' if M else 'soma'})")
    return ", ".join(f"{k} = {v}" for k, v in d.items() if k != "bloco")


def painel_blocos(d, codigo="", titulo="", origem="", contexto="", lista=False):
    q = _qual(d)
    funcs = {"decodificador": _decodificador, "funcoes": _funcoes, "display7": _display, "codificador": _codificador,
             "mux": _mux, "mux_gerador": _gerador, "demux": _demux, "comparador": _comparador, "somador": _somador,
             "somador_subtrator": _somsub}
    if q not in funcs:
        raise ErroAluno(f"Não conheço o bloco '{d.get('bloco')}'. Use um de: {', '.join(BLOCOS)}.")
    try:
        resumo = _resumo(q, d)
    except (KeyError, ValueError, TypeError):      # dado faltando: a função do bloco dirá qual, em português
        resumo = ", ".join(f"{k} = {v}" for k, v in d.items() if k not in ("bloco",))
    P = Painel(codigo, titulo, origem, contexto, resumo + ".")
    R = funcs[q](P, d, lista)
    R["tipo"] = q
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base or p["chave"].startswith(base + "_")), None)
        if ch:
            out[n] = ch
    if 6 not in out:
        out[6] = next((p["chave"] for p in P.passos if p["chave"] in ("residuo", "direto")), None)
    if 2 not in out:
        out[2] = next((p["chave"] for p in P.passos if p["chave"].startswith("porta_ou")), None)
    out = {k: v for k, v in out.items() if v}
    if 3 in out or any(p["chave"] == "mapa" for p in P.passos):
        out[3] = next((p["chave"] for p in P.passos if p["chave"] in ("mapa", "segmentos")), out.get(3))
    return out


def objetivo_padrao(R):
    return {"decodificador": "descobrir qual saída do decodificador fica ativa.",
            "funcoes": "montar as funções com um decodificador e portas OU.",
            "display7": "descobrir os segmentos acesos (ou a equação de um segmento).",
            "codificador": "descobrir o código de saída e o bit V do codificador de prioridade.",
            "mux": "descobrir qual entrada de dados chega à saída do mux.",
            "mux_gerador": "fazer a função com um multiplexador.",
            "demux": "descobrir para qual saída o dado vai.",
            "comparador": "descobrir qual número é maior e qual bit decide.",
            "somador": "somar no ripple-carry e ver o vai-um andar em fila.",
            "somador_subtrator": "fazer a conta no somador/subtrator e verificar o estouro."}[R["tipo"]]


def _campos(R):
    d = R["dados"]
    t = R["tipo"]
    if t == "decodificador":
        return [("bloco", "decodificador_ativo_0" if d.get("ativo_baixo") else "decodificador"),
                ("entradas", str(d.get("entrada", ""))), ("selecao_ou_B", str(d.get("enable", "")))]
    if t == "funcoes":
        return [("bloco", "decodificador_funcoes"),
                ("entradas", "; ".join(f"{k} = {', '.join(map(str, v))}" for k, v in d["funcoes"].items())),
                ("selecao_ou_B", str(d.get("n", 3)))]
    if t == "display7" and d.get("segmento") and "digito" not in d:
        return [("bloco", "display7_segmento"), ("entradas", d["segmento"]), ("selecao_ou_B", "")]
    if t == "display7":
        return [("bloco", "display7_anodo" if d.get("anodo_comum") else "display7"),
                ("entradas", str(d.get("digito", 5))), ("selecao_ou_B", "")]
    if t == "codificador":
        return [("bloco", "codificador"), ("entradas", d["entradas"]), ("selecao_ou_B", "")]
    if t == "mux":
        return [("bloco", "mux"), ("entradas", "".join(map(str, d["dados"]))), ("selecao_ou_B", str(d.get("sel", "")))]
    if t == "mux_gerador":
        return [("bloco", "mux_gerador"), ("entradas", ", ".join(map(str, d["mintermos"]))),
                ("selecao_ou_B", str(len(str(d.get("variaveis") or "ABCDE"[:int(d.get("n_vars", 3))]))))]
    if t == "demux":
        return [("bloco", "demux"), ("entradas", str(d.get("d", 1))), ("selecao_ou_B", str(d.get("sel", "")))]
    if t == "comparador":
        return [("bloco", "comparador"), ("entradas", d["a"]), ("selecao_ou_B", d["b"])]
    if t == "somador_subtrator":
        return [("bloco", "somador_subtrator"), ("entradas", str(d["a"])), ("selecao_ou_B", f"{d['b']}, {d.get('M', 1)}")]
    if t == "somador":
        return [("bloco", "somador"), ("entradas", str(d["a"])), ("selecao_ou_B", str(d["b"]))]
    return [("bloco", "decodificador"), ("entradas", "101"), ("selecao_ou_B", "")]


def resolver_blocos(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"bloco": "mux", "entradas": "01101001", "selecao_ou_B": "110"},
                         nota_exemplo="um mux 8→1, para copiar")
        return {"meu_pendente": True, "exemplos": exemplos}
    P, R = painel_blocos(ex["dados"], ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                         ex.get("contexto", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def _bin(valor, campo, exemplo):
    """Os bits de um campo da célula ✏️ (sem espaços); erro em português, com o nome do campo, se não forem 0 e 1."""
    t = str(valor or "").replace(" ", "")
    if not t:
        raise ErroAluno(f"Preencha o campo {campo} (por exemplo {exemplo}).")
    if set(t) - {"0", "1"}:
        raise ErroAluno(f"No campo {campo}, use só 0 e 1 (por exemplo {exemplo}); veio '{valor}'.")
    return t


def _dados_meu(bloco, e, s):
    b = str(bloco).strip().lower()
    e, s = str(e or "").strip(), str(s or "").strip()
    if b in ("decodificador", "decodificador_ativo_0"):
        if not e or set(e) - {"0", "1"}:
            raise ErroAluno("Para o decodificador, escreva os bits da entrada (ex.: 101).")
        if len(e) > 4:
            raise ErroAluno(f"Aqui o decodificador vai até 4 entradas (16 saídas); vieram {len(e)} bits.")
        d = {"bloco": "decodificador", "n": len(e), "entrada": e, "ativo_baixo": b.endswith("_0")}
        if s:
            if s not in ("0", "1"):
                raise ErroAluno("A habilitação EN vale 0 (desligado) ou 1 (ligado); deixe vazio para EN = 1.")
            d["enable"] = int(s)
        return d
    if b == "decodificador_funcoes":
        return _ler_funcoes(e, s)
    if b in ("display7", "display7_anodo"):
        return {"bloco": "display7", "digito": ler_digito(e), "anodo_comum": b.endswith("anodo")}
    if b == "display7_segmento":
        seg = e.strip().lower()
        if seg not in list("abcdefg"):
            raise ErroAluno("Para a equação de um segmento, escreva a letra dele, de a a g.")
        return {"bloco": "display7", "display7": True, "segmento": seg, "variaveis": "DCBA"}
    if b == "codificador":
        e = _bin(e, "entradas", "00101100")
        if not 2 <= len(e) <= 16:
            raise ErroAluno(f"O codificador daqui tem de 2 a 16 entradas (I7...I0 são 8 bits); vieram {len(e)}.")
        return {"bloco": b, "entradas": e}
    if b == "mux":
        e = _bin(e, "entradas", "01101001")
        if len(e) not in (2, 4, 8, 16):
            raise ErroAluno(f"Um mux tem 2, 4, 8 ou 16 entradas de dados (I0 primeiro); vieram {len(e)}.")
        k = len(e).bit_length() - 1
        if not s:
            raise ErroAluno(f"Para o mux, escreva a seleção no campo selecao_ou_B: com {len(e)} entradas de dados são "
                            f"{_pl(k, 'um bit', f'{k} bits')} (por exemplo {'10'[:k] if k <= 2 else '110'.ljust(k, '0')}).")
        s = _bin(s, "selecao_ou_B", "110")
        if len(s) > k:
            raise ErroAluno(f"Com {len(e)} entradas de dados a seleção tem {_pl(k, 'um bit', f'{k} bits')}; veio '{s}'.")
        return {"bloco": b, "dados": e, "sel": s.rjust(k, "0")}
    if b == "mux_gerador":
        n = int(s) if s.isdigit() else 3
        if not 2 <= n <= 5:
            raise ErroAluno("O mux como gerador de função aceita de 2 a 5 variáveis (campo selecao_ou_B).")
        try:
            ms = sorted({int(x) for x in re.split(r"[;,\s]+", e) if x.strip()})
        except ValueError:
            raise ErroAluno("No mux_gerador, escreva em entradas os mintermos, separados por vírgula (por exemplo "
                            "3, 5, 6, 7).") from None
        if not ms or ms[-1] >= 2 ** n or ms[0] < 0:
            raise ErroAluno(f"Com {n} variáveis os mintermos vão de 0 a {2 ** n - 1}; confira o campo entradas.")
        return {"bloco": b, "variaveis": "ABCDE"[:n], "metodo": "residuo", "mintermos": ms}
    if b == "demux":
        if e not in ("0", "1"):
            raise ErroAluno("No demux, o campo entradas é o dado: 0 ou 1.")
        if not s:
            raise ErroAluno("Para o demux, escreva a seleção no campo selecao_ou_B (por exemplo 10: são 4 saídas).")
        s = _bin(s, "selecao_ou_B", "10")
        if len(s) > 4:
            raise ErroAluno(f"Aqui o demux vai até 4 bits de seleção (16 saídas); vieram {len(s)}.")
        return {"bloco": b, "d": int(e), "sel": s}
    if b in ("comparador", "somador"):
        a_, b_ = _bin(e, "entradas", "1011"), _bin(s, "selecao_ou_B", "1001")
        if max(len(a_), len(b_)) > 16:
            raise ErroAluno("Aqui A e B têm até 16 bits.")
        return {"bloco": b, "a": a_, "b": b_, "cin": 0} if b == "somador" else {"bloco": b, "a": a_, "b": b_}
    if b == "somador_subtrator":
        como = ("No somador_subtrator: entradas = A; selecao_ou_B = B, M e, se quiser, os bits, separados por vírgula "
                "(por exemplo 0101 e 0011, 1; ou 7 e -3, 1, 8). A e B em binário ou em decimal com sinal; M = 0 soma, "
                "M = 1 subtrai.")
        partes = [x.strip() for x in s.split(",") if x.strip()]
        if not partes:
            raise ErroAluno(como)
        eh_bin = lambda x: len(x) > 1 and set(x) <= {"0", "1"}
        try:
            va = e if eh_bin(e) else int(e)
            vb = partes[0] if eh_bin(partes[0]) else int(partes[0])
            M = int(partes[1]) if len(partes) > 1 else 1
            bits = int(partes[2]) if len(partes) > 2 else (max(len(e), len(partes[0])) if eh_bin(e) else 4)
        except ValueError:
            raise ErroAluno(como) from None
        if M not in (0, 1) or not 2 <= bits <= 16:
            raise ErroAluno(como + " Os bits vão de 2 a 16.")
        return {"bloco": b, "a": va, "b": vb, "M": M, "bits": bits}
    raise ErroAluno(f"Não conheço o bloco '{bloco}'. Use um de: {', '.join(BLOCOS)}.")


def ler_digito(e):
    """O dígito do display: decimal de 0 a 15 (12 = doze, como na aula 14), hexadecimal com letra (C, b) ou com
    prefixo (0xC), ou os 4 bits D C B A (1100)."""
    t = str(e).strip().replace(" ", "")
    tl = t.lower()
    try:
        if tl.startswith("0x"):
            v = int(tl[2:], 16)
        elif len(t) == 4 and set(t) <= {"0", "1"}:
            v = int(t, 2)
        elif t.isdigit():
            v = int(t)
        elif len(t) == 1 and tl in "abcdef":
            v = int(tl, 16)
        else:
            raise ValueError
    except ValueError:
        raise ErroAluno(f"Não li '{e}' como dígito: use 0 a 15 em decimal (12), uma letra de A a F (C) ou 0xC.") from None
    if not 0 <= v <= 15:
        raise ErroAluno(f"O display mostra de 0 a 15 (0 a F); {v} não cabe em 4 bits.")
    return v


def _ler_funcoes(e, s):
    """'F = 0, 3, 5' ou 'M = 3, 5, 6, 7; U = 0, 7' (ou só '0, 3, 5', que vira F)."""
    fun = {}
    for k, parte in enumerate(x for x in re.split(r"[;\n]", e) if x.strip()):
        nome, _, lista = parte.rpartition("=")
        nome = nome.strip() or ("F" if k == 0 else f"F{k + 1}")
        try:
            fun[nome] = sorted({int(x) for x in re.split(r"[,\s]+", lista.strip()) if x})
        except ValueError:
            raise ErroAluno("Escreva os mintermos de cada função assim: F = 0, 3, 5 (várias: M = 3, 5; U = 0, 7).") \
                from None
    if not fun or not all(fun.values()):
        raise ErroAluno("Escreva os mintermos de cada função assim: F = 0, 3, 5.")
    maior = max(max(v) for v in fun.values())
    n = int(s) if s.isdigit() else max(2, maior.bit_length())
    if maior >= 2 ** n:
        raise ErroAluno(f"Com {n} variáveis os mintermos vão de 0 a {2 ** n - 1}; {maior} não cabe.")
    return {"bloco": "decodificador", "n": n, "variaveis": "ABCDE"[:n], "funcoes": fun}


def meu_blocos(bloco="mux", entradas="", selecao_ou_B="", ia=True, exemplos=None):
    if not str(entradas or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, {"bloco": "mux", "entradas": "01101001", "selecao_ou_B": "110"},
                         motivo="Preencha pelo menos o campo entradas.", nota_exemplo="um mux 8→1, para copiar")
        return None
    try:
        d = _dados_meu(bloco, entradas, selecao_ou_B)
    except ErroAluno:
        raise
    except (ValueError, KeyError) as e:
        raise ErroAluno(f"Não consegui ler os campos para o bloco {bloco}: {str(e).strip(chr(39)).rstrip('.')}. "
                        f"Confira os campos entradas e selecao_ou_B.") from None
    try:
        P, R = painel_blocos(d, "✏️", "Seu problema", "os dados que você digitou",
                             "Li os seus campos como: " + _resumo(_qual(d), d) + ".")
    except ErroAluno:
        raise
    except (ValueError, KeyError) as e:
        raise ErroAluno(f"Não deu para montar o bloco {bloco} com esses dados: {str(e).strip(chr(39)).rstrip('.')}. "
                        f"Confira os campos entradas e selecao_ou_B.") from None
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_blocos(atual, resposta):
    from .cenario import caixa
    from .numeros import conferir_bits, veredito
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    t = R["tipo"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    formato = {"decodificador": "a saída ativa (Y5), «nenhuma» (com EN = 0) ou as saídas Y0 a Y7 em bits (11111011)",
               "codificador": "o código (101)",
               "mux": f"o valor da saída {R.get('dados', {}).get('nome_saida') or 'Y'} (0 ou 1)",
               "mux_gerador": "as entradas I0, I1, ... separadas por vírgula (C, C', 0, 1)",
               "demux": "a saída que recebe o dado (Y2)", "comparador": "A>B, A=B ou A<B",
               "somador": "o vai-um final seguido da soma (10010)", "somador_subtrator": "os bits do resultado",
               "display7": "os segmentos acesos (acdfg) ou a equação do segmento",
               "funcoes": "(este item se confere pelo painel)"}[t]
    r = str(resposta or "").strip()
    if not r:
        caixa(f"Resolva o item {qual} no papel e digite {formato} no campo minha_resposta; depois aperte ▶.",
              "info", "Como usar:")
        return None
    g = str(R.get("resultado", ""))
    if t == "decodificador" and set(r.replace(" ", "")) <= {"0", "1"} and len(r.replace(" ", "")) > 1:
        ok = r.replace(" ", "") == R["saidas"]
        return veredito(ok, f"As saídas Y0 a Y{len(R['saidas']) - 1} são {R['saidas']}."
                        + ("" if ok else " Escreva da Y0 para a última; ativa em 0 quando há a bolinha."))
    if t == "decodificador" and r.lower().startswith("nenhum"):
        r = "nenhuma"
    if t in ("decodificador", "demux", "comparador", "mux"):
        ok = r.replace(" ", "").upper() == g.replace(" ", "").upper()
        return veredito(ok, f"A resposta é {g}." + ("" if ok else " Volte ao passo em que a resposta aparece em laranja."))
    if t == "mux_gerador":
        norm = lambda x: x.strip().replace("’", "'").replace(" ", "").upper()   # c' e C ' valem C'
        rr = [norm(x) for x in r.split(",")]
        gg = [norm(x) for x in g.split(",")]
        if len(rr) != len(gg):
            return veredito(False, f"Este mux tem {len(gg)} entradas de dados (I0 a I{len(gg) - 1}); você escreveu "
                                   f"{len(rr)}. Escreva uma por entrada, separadas por vírgula, começando por I0.")
        dif = [i for i in range(len(gg)) if i >= len(rr) or rr[i] != gg[i]]
        return veredito(not dif and len(rr) == len(gg),
                        "As entradas conferem." if not dif else f"Difere em {', '.join(f'I{i}' for i in dif)}. Certo: {g}.")
    if t == "display7" and set(r.lower()) <= set("abcdefg"):
        ok = set(r.lower()) == set(g)
        return veredito(ok, f"Acendem {', '.join(sorted(g))}.")
    if t == "display7":
        from .tabela import conferir
        m, x = None, None
        from .blocos import mintermos_segmento
        d = R["dados"]
        m, x = mintermos_segmento(d.get("segmento", "a"))
        return conferir(r.split("=")[-1], list(d.get("mintermos", m)), variaveis=str(d.get("variaveis", "DCBA")),
                        irrelevantes=list(d.get("irrelevantes", x)))
    return conferir_bits(r, g, "o resultado")
