"""sd.painel_latches: o painel do nb12_latches_ff (latches e flip-flops, aulas 18 e 19).

    resolver_latches(exemplos, item, ia=True) -> ATUAL
    meu_latches(tipo, entrada_1, entrada_2, clock, ia=True, exemplos=None) -> ATUAL | None
    conferir_latches(ATUAL, resposta)    a onda de Q ("0011100") ou, nos itens por borda, Q depois de cada borda ("1, 0")
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
Um passo por TRECHO do diagrama de tempo: antes da 1ª borda, cada borda (até 8) e o final, com a figura inteira e uma
faixa laranja no trecho do passo. Nos latches (sem clock), um passo por instante em que as entradas mudam. Termos
das aulas 18 e 19: latch SR (set, reset, mantém, condição proibida), latch D (transparência), clock, borda de subida
e de descida, flip-flop D, JK, T e SR, tabela característica, entradas assíncronas PRE e CLR, tempo de preparação.
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_latches", "meu_latches", "conferir_latches", "painel_latches", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Latches e flip-flops: o circuito que lembra um bit"
COTIDIANO = ("botão de partida de um motor, chamada da enfermaria, foto ao vivo do celular, eclusa do canal, botão do "
             "controle remoto, botão de desligar na tomada")
CHAVES = ["enunciado", "tente", "inicio", "borda_<k>", "assincrona_<k>", "bordas_resto", "mudanca_<k>", "mudancas_resto",
          "comparar", "caracteristica", "excitacao", "final"]
SECAO_CHAVE = {2: "mudanca_1", 3: "mudanca_1", 4: "mudanca_1", 5: "borda_1", 6: "borda_1", 7: "assincrona_1"}
TIPOS = ["SR_NOR", "SR_NAND", "D_latch", "D", "JK", "T", "SR"]
CAMPOS_MEU = [
    ("tipo", "um de: latch SR NOR (SR_NOR), latch SR NAND (SR_NAND), latch D (D_latch), flip-flop D, JK, T ou SR"),
    ("entrada_1", "a 1ª entrada: S (SR), S' (SR_NAND), D (D_latch e D), J (JK) ou T (T), como 0 e 1 (0011010)"),
    ("entrada_2", "a 2ª entrada: R, R', EN (D_latch) ou K; vazio nos flip-flops D e T"),
    ("clock", "a onda do relógio (0101010101); VAZIO para dar as entradas com um valor por borda (J = 0011 são 4 "
              "bordas)"),
    ("borda", "subida (o padrão) ou descida (a bolinha no clock); os latches não têm borda"),
    ("PRE_CLR", "as entradas assíncronas, ativas em 0 como na aula 19: PRE = 1110111, CLR = 1111011 (ou só uma "
                "delas); vazio = sem PRE e CLR"),
]
TETO = 8


def _faixa(ax, t0, t1, rotulo=None):
    from .numeros import PALETA
    ax.axvspan(t0, t1, color=PALETA["fundo_mudou"], alpha=0.85, lw=0, zorder=0)
    return ax


def _tente(P, lista, o_que):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Desenhe {o_que} no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


def _fig_ff(sinais, marcas, efeitos, titulo, t0=None, t1=None):
    from .sequencial import diagrama_causa
    ax = diagrama_causa(sinais, marcas, efeitos, titulo)
    if t0 is not None:
        _faixa(ax, t0, t1)
    return ax.figure


def _fig_latch(sinais, titulo, t0=None, t1=None):
    from .sequencial import diagrama_tempo
    ax = diagrama_tempo(sinais, None, titulo)
    if t0 is not None:
        _faixa(ax, t0, t1)
    return ax.figure


def _porque_borda(tu, e):
    """Por que Q fez o que fez nesta borda: a linha da tabela característica que valeu, com os verbos da aula 19
    (mantém, liga, desliga, inverte)."""
    if tu == "D":
        return f"No **flip-flop D**, Q copia na borda o D lido logo antes dela, como uma foto: D valia {e.get('D')}."
    if tu == "T":
        return ("T = 1 manda **inverter**: é assim que o flip-flop T divide a frequência por 2." if e.get("T") else
                "T = 0 manda **manter**: o flip-flop T só inverte com T = 1.")
    a, b = ("J", "K") if tu == "JK" else ("S", "R")
    x, y = e.get(a), e.get(b)
    if x and y:
        return ("J = K = 1 manda **inverter**: no JK, a combinação proibida do SR ganhou uma função útil." if tu == "JK"
                else "S = R = 1 na borda é a combinação proibida do SR: não se usa.")
    if x:
        return f"{a} = 1 e {b} = 0 é o comando de **ligar** (set): Q vai a 1, valesse o que valesse."
    if y:
        return f"{a} = 0 e {b} = 1 é o comando de **desligar** (reset): Q vai a 0, valesse o que valesse."
    return f"{a} = {b} = 0 não dá comando nenhum: o flip-flop **mantém** o que tinha."


def _so_bits(valor, campo, exemplo="0011010"):
    t = str(valor or "").replace(" ", "")
    if set(t) - {"0", "1"}:
        raise ErroAluno(f"No campo {campo}, use só 0 e 1 (por exemplo {exemplo}); veio '{valor}'.")
    return t


def _flipflop(P, d, lista, sinais, marcas, titulo, efeitos):
    from .sequencial import ENTRADAS_FF, bordas, onda, _descreve, TABELA_CARACTERISTICA, EQUACAO_CARACTERISTICA
    tu = str(d.get("tipo", "")).upper()
    borda = d.get("borda", "subida")
    clk = onda(sinais["CLK"])
    eds = bordas(clk, borda)
    ef = efeitos[-1]
    Q = sinais[ef]
    T = len(clk)
    ent = [k for k in ENTRADAS_FF.get(tu, ()) if k in sinais]
    asinc = [k for k in ("PRE'", "CLR'") if k in sinais]
    por_borda = bool(d.get("por_borda"))
    P.passo("As entradas e o clock", _fig_latch({k: v for k, v in sinais.items() if k not in efeitos and k != "Q'"},
                                                "as entradas e o clock (bordas numeradas)"),
            chave="enunciado",
            feito=f"O clock tem {_pl(len(eds), 'uma borda', f'{len(eds)} bordas')} de {borda}; as entradas são "
                  f"{_lista(ent + asinc)}." + (" Cada valor das entradas vale durante um período inteiro." if por_borda
                                               else ""),
            porque=f"O **clock** marca o ritmo: o flip-flop só olha as entradas na **borda de {borda}**.",
            repare="As linhas tracejadas numeradas são as bordas ativas.")
    _tente(P, lista, f"a onda de {ef}")
    q0 = Q[0]
    if eds:
        P.passo("Antes da 1ª borda", _fig_ff(sinais, eds, efeitos, titulo, 0, eds[0]), chave="inicio", secao="5",
                feito=f"Antes da primeira borda, {ef} vale {q0}.",
                porque="Entre bordas o flip-flop **mantém**: as entradas podem mudar à vontade.",
                repare="A faixa laranja é o trecho deste passo.")
    acont = []   # trechos com assíncrona ativa
    for nm in asinc:
        w = onda(sinais[nm])
        t = 0
        while t < T:
            if w[t] == 0:
                t0 = t
                while t < T and w[t] == 0:
                    t += 1
                acont.append((t0, t, nm))
            t += 1
    for k, t in enumerate(eds[:TETO], 1):
        if any(a <= t < b for a, b, _ in acont):
            continue
        e = {x: onda(sinais[x])[t - 1] for x in ENTRADAS_FF[tu] if x in sinais}
        q, q1 = Q[t - 1], Q[t]
        desc = _descreve(tu, q, e, q1)
        txt = ", ".join(f"{a} = {b}" for a, b in e.items())
        P.passo(f"Borda {k}", _fig_ff(sinais, eds, efeitos, titulo, t - 0.5, t + 0.5), chave=f"borda_{k}",
                secao="6" if tu in ("JK", "T", "SR") else "5",
                feito=f"Na borda {k} (t = {t}), logo antes dela, {txt}: {desc}. "
                      + (f"{ef} continuou em **{q1}**." if q == q1 else f"{ef} passou de {q} a **{q1}**."),
                porque=_porque_borda(tu, e),
                repare="Vale o valor de antes da borda (**tempo de preparação**); entre bordas, Q não muda.")
    if len(eds) > TETO:
        P.passo(f"Bordas {TETO + 1} a {len(eds)}", _fig_ff(sinais, eds, efeitos, titulo, eds[TETO] - 0.5, T),
                chave="bordas_resto", secao="6" if tu in ("JK", "T", "SR") else "5",
                feito="As bordas seguintes seguem a mesma regra.", porque="Cada borda olha as entradas de antes dela.",
                repare="Confira cada borda na faixa laranja.")
    for j, (a, b, nm) in enumerate(acont[:4], 1):
        P.passo(f"{nm[:-1]} agiu", _fig_ff(sinais, eds, efeitos, titulo, a, b), chave=f"assincrona_{j}", secao="7",
                feito=f"{nm} ficou em 0 de t = {a} a t = {b - 1}: {ef} foi para {'1' if nm.startswith('PRE') else '0'} "
                      f"na hora.",
                porque="**Entradas assíncronas** (PRE, CLR) não dependem do clock e passam por cima das outras.",
                repare="Uma borda que cai com a assíncrona ativa é ignorada.")
    if tu in ("JK", "T", "SR", "D"):
        lin = [[*e, r] for e, r in TABELA_CARACTERISTICA[tu]]
        if str(d.get("_secao", "")).startswith("6") or por_borda:
            P.passo("A tabela característica", None, chave="caracteristica", secao="6",
                    corpo_html=tabela_html(list(ENTRADAS_FF[tu]) + ["Q+"], lin),
                    feito=f"A regra do {tu} em tabela: {EQUACAO_CARACTERISTICA[tu]}.",
                    porque="A **tabela característica** diz para onde Q vai com cada combinação das entradas.",
                    repare="A **tabela de excitação** responde a pergunta ao contrário: que entradas levam Q a Q+.")
            from .sequencial import EXCITACAO
            ex = EXCITACAO[tu]
            vistas = {(Q[t - 1], Q[t]) for t in eds if t > 0 and None not in (Q[t - 1], Q[t])}
            ordem = [(0, 0), (0, 1), (1, 0), (1, 1)]
            nx = sum(str(v) == "X" for r in ex.values() for v in r.values())
            P.passo("A tabela de excitação", None, chave="excitacao", secao="6",
                    corpo_html=tabela_html(["Q", "Q+"] + list(ENTRADAS_FF[tu]),
                                           [[q, q1] + [ex[(q, q1)][k] for k in ENTRADAS_FF[tu]] for q, q1 in ordem],
                                           {i: "repare" for i, par in enumerate(ordem) if par in vistas}),
                    feito=f"A pergunta ao contrário: para Q ir de um valor a outro, que entradas o {tu} precisa. "
                          f"X = **irrelevante** (tanto faz 0 ou 1).",
                    porque="É a tabela que se usa para projetar (contadores e máquinas de estados).",
                    repare=f"O {tu} tem {('nenhum X' if not nx else _pl(nx, 'um X', f'{nx} X'))}"
                           + ("; as linhas em laranja são as mudanças que aconteceram neste item." if vistas else "."))
    qb = [Q[t] for t in eds]
    res = f"{ef} depois de cada borda: " + ", ".join("?" if v is None else str(v) for v in qb)
    P.passo("O resultado", _fig_ff(sinais, eds, efeitos, titulo), chave="final", secao="6" if tu in ("JK", "T", "SR")
            else "5", resultado=res,
            feito=f"A onda de {ef}: " + "".join("?" if v is None else str(v) for v in Q) + ".",
            porque="O programa simulou e conferiu cada borda pela tabela característica.",
            repare="As setas laranja ligam cada borda às mudanças que ela causou.")
    P.aposta(f"quantas vezes {ef} vai mudar?", ["0", "1", "2", "3", "4", "5 ou mais"],
             certo=str(min(5, sum(1 for i in range(1, T) if Q[i] != Q[i - 1] and None not in (Q[i], Q[i - 1]))))
             .replace("5", "5 ou mais"), revela_em=P.indice("final"))
    return {"tipo": "ff", "Q": Q, "bordas": eds, "por_borda": por_borda, "nome": ef}


def _latch(P, d, lista, sinais, titulo):
    from .sequencial import onda
    tu = str(d.get("tipo", "")).upper()
    Q = sinais["Q"]
    ent = [k for k in sinais if k not in ("Q", "Q'")]
    ws = {k: onda(sinais[k]) for k in ent}
    T = len(Q)
    P.passo("As entradas", _fig_latch({k: sinais[k] for k in ent}, "as entradas ao longo do tempo"), chave="enunciado",
            feito=f"As entradas {_lista(ent)} mudam ao longo do tempo; Q começa em {Q[0]}.",
            porque="O latch não tem clock: ele responde às entradas o tempo todo.",
            repare="O tempo corre da esquerda para a direita.")
    _tente(P, lista, "a onda de Q")
    instantes = [0] + [t for t in range(1, T) if any(ws[k][t] != ws[k][t - 1] for k in ent)]
    sec = "2" if tu == "SR_NOR" else "3" if tu == "SR_NAND" else "4"
    for j, t in enumerate(instantes[:TETO], 1):
        t1 = instantes[j] if j < len(instantes) else T
        v = {k: ws[k][t] for k in ent}
        ant = Q[t - 1] if t else Q[0]
        qn = Q[t]
        if tu == "D_LATCH":
            acao = "copia D (transparente)" if v.get("EN") else "guarda o último valor"
            porque = ("Com EN = 1 o latch é **transparente**: Q acompanha D o tempo todo." if v.get("EN") else
                      "Com EN = 0, Q congela o valor que tinha quando EN caiu.")
        else:
            at = 1 if tu == "SR_NOR" else 0
            s, r = list(v.values())[0], list(v.values())[1]
            if s == at and r == at:
                acao, porque = "condição proibida", ("As duas entradas ativas juntas deixam Q e Q' iguais: é a "
                                                     "**condição proibida**.")
            elif s == at:
                acao, porque = "liga (set)", "**Set** liga: Q vai para 1."
            elif r == at:
                acao, porque = "desliga (reset)", "**Reset** desliga: Q vai para 0."
            else:
                acao, porque = ("indeterminado" if qn is None else "mantém"), (
                    "As duas entradas saíram juntas da condição proibida: o resultado é imprevisível (hachurado)."
                    if qn is None else "Nenhuma entrada ativa: o latch **mantém** o valor (é a memória).")
        P.passo(f"t = {t}", _fig_latch(sinais, titulo, t, t1), chave=f"mudanca_{j}", secao=sec,
                feito=", ".join(f"{a} = {b}" for a, b in v.items()) + f": Q {acao}; Q = {'?' if qn is None else qn}.",
                porque=porque,
                repare=("Entradas ativas em 0 (S' e R'): age quem vale 0." if tu == "SR_NAND" else
                        "A faixa laranja é o trecho deste passo."))
    if len(instantes) > TETO:
        P.passo("O resto do tempo", _fig_latch(sinais, titulo, instantes[TETO], T), chave="mudancas_resto", secao=sec,
                feito="Os instantes seguintes seguem a mesma regra.", porque="O latch responde às entradas o tempo todo.",
                repare="Confira na faixa laranja.")
    P.passo("O resultado", _fig_latch(sinais, titulo), chave="final", secao=sec,
            resultado="Q = " + "".join("?" if x is None else str(x) for x in Q),
            feito="A onda de Q: " + "".join("?" if x is None else str(x) for x in Q) + ".",
            porque="O programa simulou instante a instante e conferiu pela regra do latch.",
            repare="O hachurado (se houver) é o estado imprevisível depois da condição proibida.")
    return {"tipo": "latch", "Q": Q, "bordas": [], "por_borda": False, "nome": "Q"}


def _comparar(P, d, sinais):
    """Latch D × flip-flop D com as mesmas entradas (seção 5)."""
    from .sequencial import latch_d, flipflop, diagrama_tempo, onda, bordas
    D = onda(sinais["D"])
    clk = onda(sinais.get("CLK", sinais.get("EN")))
    ql = latch_d(D, clk).resultado["Q"]
    qf = flipflop("D", clk, D=D).resultado["Q"]
    mud = lambda v: sum(1 for a, b in zip(v, v[1:]) if a != b)
    ax = diagrama_tempo({"CLK (= EN)": clk, "D": D, "Q (latch)": ql, "Q (flip-flop)": qf}, bordas(clk),
                        "as mesmas entradas no latch e no flip-flop")
    for t in range(len(clk)):
        if ql[t] != qf[t]:
            _faixa(ax, t, t + 1)
    P.passo("Latch × flip-flop", ax.figure, chave="comparar", secao="5",
            feito=f"Com as mesmas entradas, o latch mudou {mud(ql)} vezes e o flip-flop, {mud(qf)}.",
            porque="O latch olha D enquanto o clock (EN) vale 1; o flip-flop, só na borda.",
            repare="Em laranja, os instantes em que os dois diferem.")


def painel_latches(d, codigo="", titulo="", origem="", contexto="", secao="", lista=False):
    from .sequencial import simular_dados, normalizar_ff
    d = normalizar_ff(dict(d))
    d["_secao"] = str(secao or "")
    try:
        sinais, marcas, passos, tit, efeitos = simular_dados(d)
    except (ValueError, KeyError) as e:
        raise ErroAluno(f"Não consegui simular: {e}") from None
    tu = str(d.get("tipo", "")).upper()
    resumo = "; ".join(f"{k} = {v}" for k, v in dict(d.get("entradas", {})).items())
    P = Painel(codigo, titulo, origem, contexto, f"{tit}: {resumo}" + (f"; clock {d['clock']}" if d.get("clock") else "")
               + ".")
    if "CLK" in sinais:
        R = _flipflop(P, d, lista, sinais, marcas, tit, efeitos)
    else:
        R = _latch(P, d, lista, sinais, tit)
    if str(secao).strip().startswith("5") and tu in ("D", "D_LATCH") and "D" in sinais:
        _comparar(P, d, sinais)
        # o passo de comparação vem antes do resultado
        _cmp = P.passos.pop()
        P.passos.insert(len(P.passos) - 1, _cmp)
    R["dados"] = {k: v for k, v in d.items() if k != "_secao"}
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base), None)
        if ch:
            out[n] = ch
    if not any(p["chave"].startswith("borda_") for p in P.passos) and any(p["chave"] == "comparar" for p in P.passos):
        out[5] = "comparar"        # latch D com EN = clock (latch × flip-flop): abre na comparação
    return out


def objetivo_padrao(R):
    return ("desenhar a onda de Q borda a borda." if R["tipo"] == "ff" else "desenhar a onda de Q instante a instante.")


def _campos(R):
    d = R["dados"]
    e = dict(d.get("entradas", {}))
    tipo = str(d.get("tipo", ""))
    clock = "" if d.get("por_borda") else str(d.get("clock", ""))
    if d.get("por_borda"):     # volta ao formato "um valor por borda"
        e = {k: "".join(str(x)[::2]) for k, x in e.items()}
    asc = {k: e.pop(k) for k in ("PRE", "CLR") if k in e}
    for k in ("PRE", "CLR"):
        if k in d and k not in asc:
            asc[k] = str(d[k])
    # entrada_1 e entrada_2 na ordem dos campos da célula ✏️ (S, R / D, EN / J, K), não na ordem do registro
    ordem = {"SR_NOR": ("S", "R"), "SR_NAND": ("S'", "R'"), "D_LATCH": ("D", "EN"), "SR": ("S", "R"), "JK": ("J", "K")}
    nomes = [k for k in ordem.get(tipo.upper(), ()) if k in e]
    vals = [e[k] for k in nomes] + [v for k, v in e.items() if k not in nomes]
    return [("tipo", tipo), ("entrada_1", str(vals[0]) if vals else ""),
            ("entrada_2", str(vals[1]) if len(vals) > 1 else ""), ("clock", clock),
            ("borda", str(d.get("borda", "subida"))), ("PRE_CLR", ", ".join(f"{k} = {v}" for k, v in asc.items()))]


def resolver_latches(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"tipo": "JK", "entrada_1": "0011", "entrada_2": "0101", "clock": ""},
                         nota_exemplo="um JK com um valor por borda, para copiar")
        return {"meu_pendente": True, "exemplos": exemplos}
    P, R = painel_latches(ex["dados"], ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                          ex.get("contexto", ""), secao=ex.get("secao", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    if ex.get("dados", {}).get("unidade"):
        P.aviso = (P.aviso + " " if P.aviso else "") + f"Escala de tempo: {ex['dados']['unidade']}"
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def _ler_assincronas(txt):
    """'PRE = 1110111, CLR = 1111011', 'CLR = 11011' ou '1110111, 1111011' (PRE e depois CLR); ativas em 0."""
    out = {}
    partes = [x.strip() for x in re.split(r"[,;]", str(txt or "")) if x.strip()]
    for k, p in enumerate(partes):
        nome, _, v = p.rpartition("=")
        nome = (nome.strip().upper().replace("'", "").replace("’", "") or ("PRE", "CLR")[min(k, 1)])
        v = v.strip().replace(" ", "")
        if nome not in ("PRE", "CLR") or not v or set(v) - {"0", "1"}:
            raise ErroAluno("Escreva PRE e CLR como ondas de 0 e 1, ativas em 0: PRE = 1110111, CLR = 1111011 "
                            "(ou só CLR = 11011).")
        out[nome] = v
    return out


def meu_latches(tipo="JK", entrada_1="", entrada_2="", clock="", borda="subida", PRE_CLR="", ia=True,
                exemplos=None):
    if not str(entrada_1 or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, {"tipo": "JK", "entrada_1": "0011", "entrada_2": "0101", "clock": ""},
                         motivo="Preencha pelo menos entrada_1.",
                         nota_exemplo="um JK com um valor por borda, para copiar")
        return None
    t = str(tipo).strip()
    nomes = {"SR_NOR": ("S", "R"), "SR_NAND": ("S'", "R'"), "D_latch": ("D", "EN"), "SR": ("S", "R"), "D": ("D",),
             "JK": ("J", "K"), "T": ("T",)}
    if t not in nomes:
        raise ErroAluno(f"Não conheço o tipo '{tipo}'. Use um de: {', '.join(nomes)}.")
    vals = [_so_bits(entrada_1, "entrada_1"), _so_bits(entrada_2, "entrada_2")]
    ent = {k: v for k, v in zip(nomes[t], vals) if v}
    if len(ent) < len(nomes[t]):
        raise ErroAluno(f"O {t} precisa das entradas {', '.join(nomes[t])}: preencha entrada_2.")
    d = {"tipo": t, "entradas": ent}
    clock = _so_bits(clock, "clock", "0101010101")
    alvo = len(clock) if clock else max(len(v) for v in ent.values())
    ent = {k: (v * alvo if len(v) == 1 else v) for k, v in ent.items()}    # um valor só = constante o tempo todo
    d["entradas"] = ent
    tam = {**{f"{k} (campo entrada_{i})": len(v) for i, (k, v) in enumerate(ent.items(), 1)},
           **({"o clock": len(clock)} if clock else {})}
    if len(set(tam.values())) > 1:
        raise ErroAluno("As ondas precisam ter o mesmo número de valores, um por instante: "
                        + ", ".join(f"{k} tem {v}" for k, v in tam.items()) + ".")
    if clock:
        d["clock"] = clock
    eh_ff = t in ("D", "JK", "T", "SR")
    desce = str(borda or "subida").lower().startswith("desc")
    asc = _ler_assincronas(PRE_CLR)
    if asc and not eh_ff:
        raise ErroAluno("PRE e CLR são entradas dos flip-flops (D, JK, T, SR); o latch não tem.")
    if eh_ff:
        d["borda"] = "descida" if desce else "subida"
        if asc:
            d["entradas"].update(asc)
            d["ativas_em_0"] = list(asc)
            if "Q0" not in d:
                d["Q0"] = 0
    P, R = painel_latches(d, "✏️", "Seu problema", "os dados que você digitou",
                          "Li " + ", ".join(f"{k} = {v}" for k, v in d["entradas"].items())
                          + (f" e o clock {clock}" if clock else
                             (" como um valor por borda (o notebook gera o clock)" if eh_ff else ""))
                          + ((", com a borda de descida (a bolinha no clock)" if desce else ", na borda de subida")
                             if eh_ff else "")
                          + ("; PRE e CLR ativos em 0, sem esperar a borda." if asc else "."))
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_latches(atual, resposta):
    from .cenario import caixa
    from .sequencial import conferir_onda_visual, conferir_sequencia
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    r = str(resposta or "").strip()
    if not r:
        ex = "1, 1, 0, 0, 1 (Q depois de cada borda)" if R["por_borda"] else "0011100 (a onda de Q, um valor por instante)"
        caixa(f"Desenhe a onda de {R['nome']} do item {qual} no papel e digite aqui: {ex}. Depois aperte ▶.", "info",
              "Como usar:")
        return None
    if R["por_borda"] or "," in r:
        toks = [x for x in re.split(r"[\s,;]+", r) if x]
        if any(x not in ("0", "1") for x in toks):
            raise ErroAluno(f"Escreva {R['nome']} depois de cada borda só com 0 e 1, separados por vírgula (por "
                            f"exemplo 1, 1, 0, 0, 1).")
        return conferir_sequencia([int(x) for x in toks],
                                  [R["Q"][t] for t in R["bordas"]], f"{R['nome']} depois de cada borda")
    return conferir_onda_visual(r, R["Q"], R["nome"], R["bordas"] or None)
