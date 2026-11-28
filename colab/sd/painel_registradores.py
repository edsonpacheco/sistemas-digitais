"""sd.painel_registradores: o painel do nb13_registradores (registradores e contadores assíncronos, aulas 20 e 21).

    resolver_registradores(exemplos, item, ia=True) -> ATUAL
    meu_registradores(tipo, bits, dados, ia=True, exemplos=None) -> ATUAL | None
    conferir_registradores(ATUAL, resposta)   a palavra final (Q0 Q1 Q2 Q3) ou a contagem depois de cada pulso
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
Um passo por borda (registrador) ou por pulso (contador), até 8; o resto num passo resumido. Os itens de atraso de
propagação têm um passo próprio, com o zoom da borda (escala de tempo fina). Termos das aulas 20 e 21: registrador (um
clock para todos), LOAD, registrador de deslocamento, entrada série, carga paralela (SH/LD'), anel, Johnson, contador
assíncrono (divisores em fila), módulo N (zerar ao chegar em N), estados falsos, atraso (tpd).
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_registradores", "meu_registradores", "conferir_registradores", "painel_registradores", "CHAVES",
           "SECAO_CHAVE", "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Registradores e contadores assíncronos: flip-flops em fila"
COTIDIANO = "fila do pão, foto de grupo, rodízio de tarefas da república, hodômetro do carro, fila de dominós, relógio que vira de 59 para 00"
CHAVES = ["inicio", "tente", "borda_<k>", "bordas_resto", "leitura", "final", "fila", "pulso_<k>", "pulsos_resto",
          "reset", "atraso", "frequencias", "cascata"]
SECAO_CHAVE = {2: "borda_1", 3: "borda_1", 4: "fila", 5: "reset", 6: "atraso"}
TIPOS = ["SIPO", "SISO", "PISO", "PIPO", "74194", "anel", "Johnson", "contador assíncrono",
         "contador assíncrono decrescente"]
TETO_PULSOS = 256
CAMPOS_MEU = [
    ("tipo", "um de: " + ", ".join(TIPOS)),
    ("bits", "quantos flip-flops (ex.: 4)"),
    ("dados", "SIPO e SISO: os bits da entrada série, o primeiro que entra à esquerda (1011); PISO e PIPO: a palavra "
              "a carregar, P3...P0 (1101); em todos, se quiser, o estado inicial (1011; inicial = 1000), no PISO "
              "quantos deslocamentos depois da carga (1101; deslocamentos = 3; vazio = um por bit) e no PIPO as "
              "palavras e o LOAD de cada borda (1011, 0110; load = 10); 74194: os modos S1 S0 de cada borda (01, 01, 10, 11, 00) e, se quiser, "
              "inicial, SR, SL e carga (modos = 01, 01, 10, 11, 00; inicial = 1011; SR = 01001; SL = 00101; carga = "
              "0110); anel e Johnson: o estado inicial Q0...Q3 (1000); contador: o módulo N (10; vazio = conta até "
              "2^bits) e, se quiser, pulsos, inicial, tpd e clock (N = 10; pulsos = 37; inicial = 7; tpd = 10 ns; "
              "clock = 8 MHz)"),
]
TETO = 8


def _tente(P, lista, o_que):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Faça {o_que} no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


# ------------------------------------------------------------------------------------------ registradores
def _registrador(P, d, lista, sim):
    from .sequencial import desenhar_registro, ondas_registro, diagrama_causa
    tipo = str(d.get("tipo", "")).upper()
    est, nomes = sim["estados"], sim["nomes"]
    n = len(nomes)
    sentido = "QA para QD" if tipo == "UNIVERSAL" else "Q0 → Q1 → ..."
    P.passo("O registrador antes da 1ª borda", desenhar_registro(sim, 0, 0).figure, chave="inicio",
            feito=f"O registrador começa em {' '.join(nomes)} = {' '.join(map(str, est[0]))}.",
            porque="Os flip-flops do **registrador** têm o mesmo clock: mudam todos na mesma borda.",
            repare=(f"A entrada série entra em {nomes[0]} e os bits andam {sentido}." if tipo in ("SIPO", "SISO") else
                    "Em cada borda o controle diz o que acontece: carregar, deslocar ou manter."))
    _tente(P, lista, "a tabela borda a borda")
    k_max = len(est) - 1
    for k in range(1, min(k_max, TETO) + 1):
        ps = sim["passos"][k - 1]
        P.passo(f"Borda {k}", desenhar_registro(sim, k, k).figure, chave=f"borda_{k}", secao="2" if tipo in
                ("SIPO", "SISO") else "3",
                feito=f"{ps['antes']} → **{ps['depois']}**. {ps['porque']}".replace("[", "").replace("]", ""),
                porque=("É o **registrador de deslocamento**: como a fila do pão, cada bit passa para o lugar seguinte."
                        if tipo in ("SIPO", "SISO") else
                        "**Carga paralela**: todos os bits entram na mesma borda; deslocando, saem um por vez."
                        if tipo in ("PISO", "PIPO") else "O modo escolhe, em cada flip-flop, de onde vem o próximo bit."),
                repare="Em laranja, o que entrou nesta borda.")
    if k_max > TETO:
        P.passo(f"Bordas {TETO + 1} a {k_max}", desenhar_registro(sim).figure, chave="bordas_resto",
                secao="2" if tipo in ("SIPO", "SISO") else "3",
                feito=f"As bordas {TETO + 1} a {k_max} seguem a mesma regra: veja a tabela completa.",
                porque="Cada borda repete o mesmo movimento.", repare="Confira linha a linha.")
    # leitura
    if tipo in ("SIPO", "SISO") and not (d.get("realimentacao") or d.get("realimenta")):
        si = sim["entradas"].get("SI", [])
        ult = est[-1]
        P.passo("Ler o resultado", desenhar_registro(sim, len(est) - 1).figure, chave="leitura", secao="2",
                resultado=f"{' '.join(nomes)} = {' '.join(map(str, ult))} (Q3 Q2 Q1 Q0 = {''.join(map(str, ult[::-1]))})"
                if n == 4 else f"{' '.join(nomes)} = {' '.join(map(str, ult))}",
                feito=f"Depois de {len(si)} bordas, {nomes[-1]} tem o 1º bit que entrou e {nomes[0]} tem o último.",
                porque="**Série → paralelo**: os bits chegaram por um fio e agora podem ser lidos juntos (SIPO).",
                repare=f"Num SISO, cada bit sai por {nomes[-1]} {n} bordas depois de entrar: uma fila de {n} lugares.")
    elif tipo == "PISO":
        sai = [e[-1] for e in est[1:]]
        P.passo("O que saiu em série", desenhar_registro(sim).figure, chave="leitura", secao="3",
                resultado=f"saída série ({nomes[-1]}), borda a borda: {''.join(map(str, sai))}",
                feito=f"Pela saída série ({nomes[-1]}) saíram, em ordem: {', '.join(map(str, sai))}.",
                porque="**Paralelo → série**: carregar de uma vez e depois deslocar.",
                repare=f"A palavra P{n - 1}...P0 sai do bit da esquerda para o da direita, uma borda por bit.")
    elif d.get("realimentacao") or d.get("realimenta"):
        distintos = []
        for e in est:
            if e not in distintos:
                distintos.append(e)
        P.passo("O ciclo de estados", desenhar_registro(sim).figure, chave="leitura", secao="2",
                resultado=f"{len(distintos)} estados: " + ", ".join("".join(map(str, e)) for e in distintos),
                feito=f"O registrador passou por {len(distintos)} estados diferentes e voltou ao primeiro.",
                porque="Com a saída ligada de volta, o registrador gira sozinho: **anel** (n estados) ou **Johnson** "
                       "(2n estados).",
                repare="Cada estado é uma etapa: no anel, um 1 só dá a volta.")
    sinais, marcas = ondas_registro(sim)
    ax = diagrama_causa(sinais, marcas, nomes, sim["titulo"])
    P.passo("O registrador no diagrama de tempo", ax.figure, chave="final", secao="2" if tipo in ("SIPO", "SISO") else "3",
            resultado=f"palavra final: {' '.join(nomes)} = {' '.join(map(str, est[-1]))}",
            feito="O mesmo resultado no diagrama de tempo: cada saída muda nas bordas do clock.",
            porque="Todos os flip-flops mudam juntos, na mesma borda.",
            repare="As setas laranja ligam cada borda às mudanças que ela causou.")
    P.aposta(f"o que haverá em {' '.join(nomes)} no fim?", sorted({"".join(map(str, est[-1])),
                                                                   "".join(map(str, est[-1][::-1])),
                                                                   "0" * n, "1" * n}),
             certo="".join(map(str, est[-1])), revela_em=P.indice("final"))
    return {"tipo": "registrador", "resultado": "".join(map(str, est[-1])), "nomes": nomes, "estados": est}


# ------------------------------------------------------------------------------------------ contadores
def _faixa(ax, t0, t1):
    from .numeros import PALETA
    ax.axvspan(t0, t1, color=PALETA["fundo_mudou"], alpha=0.8, lw=0, zorder=0)
    return ax


def _contador(P, d, lista, sim):
    from .sequencial import diagrama_causa, diagrama_tempo
    r = sim["conta"]
    nb = int(d.get("bits", 4))
    s = r.extra["sinais"]
    marc = r.extra["marcas"]
    qs = [k for k in s if k.startswith("Q")]
    N = r.extra["N"]
    dec = bool(d.get("decrescente")) or str(d.get("sentido", "")).startswith("decr")
    P.passo("Divisores em fila", None, chave="fila", secao="4",
            corpo_html=tabela_html(["flip-flop", "o clock dele vem de", "ele inverte quando"],
                                   [[f"FF{i} (Q{i})", "o clock" if i == 0 else (f"Q{i - 1}'" if dec else f"Q{i - 1}"),
                                     "o clock desce" if i == 0 else f"Q{i - 1} {'sobe' if dec else 'desce'}"]
                                    for i in range(nb)]),
            feito=f"{nb} flip-flops T com T = 1: o FF0 recebe o clock; cada um dos outros recebe a saída do anterior.",
            porque="Cada flip-flop T divide a frequência por 2: **divisores em fila** contam em binário.",
            repare=("Contando para baixo, cada FF recebe Q' do anterior." if dec else
                    "É o **contador assíncrono**: cada flip-flop espera o anterior."))
    _tente(P, lista, "a contagem depois de cada pulso")
    T = len(s["CLK"])
    for k in range(1, min(len(r.resultado), TETO) + 1):
        t0 = marc[k - 1]
        t1 = marc[k] if k < len(marc) else T
        if len(marc) > 12:     # contagem longa: uma janela em volta do pulso, para a figura não ficar ilegível
            a0 = marc[max(0, k - 3)] - 1
            a1 = marc[min(len(marc) - 1, k + 2)] + 1
            jan = {q: v[a0:a1] for q, v in s.items()}
            mj = [m - a0 for m in marc if a0 <= m < a1]
            ax = _faixa(diagrama_causa(jan, mj, qs, f"pulso {k} em destaque (janela)"), t0 - a0, t1 - a0)
        else:
            ax = _faixa(diagrama_causa(s, marc, qs, f"pulso {k} em destaque"), t0, t1)
        ps = r.passos[k - 1]
        P.passo(f"Pulso {k}", ax.figure, chave=f"pulso_{k}", secao="4",
                feito=f"Na descida {k} do clock: {ps['depois']}.",
                porque="Cada flip-flop T, com T = 1, inverte quando a sua entrada de clock desce.",
                repare=(ps["porque"].split(". ", 1)[1] if ". " in ps["porque"] else "A faixa laranja é este pulso."))
    if len(r.resultado) > TETO:
        P.passo(f"Pulsos {TETO + 1} a {len(r.resultado)}", None, chave="pulsos_resto", secao="4",
                corpo_html=tabela_html(r.cabecalho, r.tabela if len(r.tabela) <= 40 else
                                       r.tabela[:32] + [["..."] + [""] * (len(r.cabecalho) - 1)] + r.tabela[-4:]),
                feito=f"Os pulsos {TETO + 1} a {len(r.resultado)} seguem a mesma regra: a contagem volta a 0 a cada "
                      f"{N} pulsos.",
                porque="O contador repete o ciclo.", repare="A tabela tem a contagem depois de cada pulso.")
    if N < 2 ** nb and not isinstance(d.get("cascata"), dict):
        alvo = next((k for k, txt in r.extra["transientes"] if format(N, f"0{nb}b") in txt), None) or N
        t0 = marc[alvo - 1] if alvo - 1 < len(marc) else marc[-1]
        zoom = {k: v[max(0, t0 - 2):t0 + 12] for k, v in s.items()}
        ax = diagrama_tempo(zoom, [2], f"o pulso {alvo}: chega a {N} e zera")
        porta = str(d.get("reset", "NAND")).upper()
        uns = [f"Q{i}" for i in range(nb) if (N >> i) & 1]
        P.passo("Zerar ao chegar em N", ax.figure, chave="reset", secao="5",
                feito=f"A contagem chegou a {N} = {N:0{nb}b}; a {porta} de {_lista(uns)} ativou o CLR' e zerou todos.",
                porque=f"**Módulo {N}**: zerar ao chegar em {N}. O estado {N} dura só um instante (estado falso).",
                repare=f"Por isso a {porta} olha o {N}, não o {N - 1}: o {N - 1} precisa ficar visível um pulso inteiro.")
    if sim.get("frequencias"):
        P.passo("Cada flip-flop divide por 2", None, chave="frequencias", secao="4",
                corpo_html=tabela_html(["saída", "frequência"], sim["frequencias"]),
                feito="Cada saída tem metade da frequência da anterior.",
                porque="Cada flip-flop T divide por 2.", repare="Para chegar a 1 Hz a partir de 32 768 Hz são precisos "
                                                                 "15 flip-flops em fila (2^15 = 32 768).")
    if int(d.get("tpd", d.get("atraso_tpd", 1 if d.get("tpd_ns") else 0)) or 0):
        tr = r.extra["transientes"]
        k, txt = max(tr, key=lambda x: x[1].count("→")) if tr else (1, "")
        t0 = marc[k - 1]
        zoom = {q: v[max(0, t0 - 2):t0 + 2 * (nb + 3)] for q, v in s.items()}
        ax = diagrama_causa(zoom, [2], qs, f"zoom no pulso {k}: os flip-flops mudam um depois do outro")
        tns = d.get("tpd_ns")
        P.passo("O atraso se acumula", ax.figure, chave="atraso", secao="6",
                feito=f"No pulso {k} a contagem passou por {txt}.",
                porque="Cada flip-flop só muda depois do anterior (atraso tpd): os atrasos se somam."
                       + (f" Com {tns} ns por flip-flop, os {txt.count('→')} flip-flops que mudam levam "
                          f"{txt.count('→')} × {tns} = {txt.count('→') * float(tns):g} ns (n · tpd)." if tns else ""),
                repare="Quem ler a contagem nesse meio tempo vê **estados falsos**.")
    if isinstance(d.get("cascata"), dict):
        c = sim["cascata"]
        mostra = c[:9] + ([["...", "", "", ""]] + c[-3:] if len(c) > 12 else c[9:])
        P.passo("Dois contadores em cascata", None, chave="cascata", secao="5",
                corpo_html=tabela_html(["pulso", "dezenas", "unidades", "leitura"], mostra,
                                       {i: "repare" for i, l in enumerate(mostra) if str(l[2]) == "0"}),
                feito="O contador das unidades conta de 0 a 9; o das dezenas recebe como clock a saída Q3 das unidades.",
                porque="Q3 desce exatamente quando as unidades voltam de 9 para 0: as dezenas avançam uma vez a cada 10.",
                repare=f"Depois de {len(c)} pulsos a leitura é {c[-1][3]}.")
    final = r.resultado[-1] if not isinstance(d.get("cascata"), dict) else int(sim["cascata"][-1][3])
    if len(marc) > 24:          # contagem longa: o diagrama mostra os 24 primeiros pulsos
        corte = marc[23] + 1
        ax = diagrama_causa({q: v[:corte] for q, v in s.items()}, marc[:24], qs, sim["titulo"] + " (24 primeiros pulsos)")
    else:
        ax = diagrama_causa(s, marc, qs, sim["titulo"])
    P.passo("A contagem no diagrama de tempo", ax.figure, chave="final", secao="4",
            resultado=f"depois de {len(r.resultado)} pulsos: {final}",
            feito="Contagem depois de cada pulso: " + ", ".join(map(str, r.resultado[:16]))
                  + (" ..." if len(r.resultado) > 16 else "") + ".",
            porque="O programa conferiu: depois de k pulsos, a contagem é (início + k) módulo N.",
            repare=f"A saída Q{nb - 1} tem a menor frequência: ela divide o clock por {2 ** nb if N == 2 ** nb else N}.")
    P.aposta(f"depois de {len(r.resultado)} pulsos, qual é a contagem?", sorted({str(final), str((final + 1) % N),
                                                                                 str((final - 1) % N), "0"}),
             certo=str(final), revela_em=P.indice("final"))
    return {"tipo": "contador", "resultado": final, "contagem": r.resultado}


def _freq(f):
    f = float(f)
    return f"{f / 1e6:g} MHz" if f >= 1e6 else f"{f / 1e3:g} kHz" if f >= 1e3 else f"{f:g} Hz"


def _resumo(d, sim):
    """Os dados do item em uma linha, com os nomes da aula (e não os campos internos do registro)."""
    t = str(d.get("tipo", "")).upper()
    tit = str(sim["titulo"]).replace(", tpd = 1", "")
    bits = lambda v: "".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)
    if t == "CONT_ASSINC":
        p = [tit, _pl(int(d.get("pulsos", 0) or len(sim["conta"].resultado)), "um pulso de clock",
                      f"{int(d.get('pulsos', 0) or len(sim['conta'].resultado))} pulsos de clock")]
        if int(d.get("inicial", 0) or 0):
            p.append(f"começa em {int(d['inicial'])}")
        if d.get("tpd_ns"):
            p.append(f"atraso de {d['tpd_ns']:g} ns por flip-flop")
        if d.get("f_clock_hz") or d.get("freq_hz"):
            p.append(f"clock de {_freq(d.get('f_clock_hz') or d.get('freq_hz'))}")
        if isinstance(d.get("cascata"), dict):
            p.append(f"em cascata com um contador de módulo {d['cascata'].get('modulo')}")
        return "; ".join(p)
    if d.get("realimentacao") or d.get("realimenta"):
        return f"{tit}; começa em {d.get('inicial', '')}"
    if t in ("SIPO", "SISO"):
        return (f"{tit}; entrada série {d.get('entrada_serie', '')} (o bit da esquerda entra primeiro); começa em "
                f"{d.get('inicial', '0' * int(d.get('bits', 4)))}")
    if t == "PISO":
        k = max(0, len(d.get("sh_ld", [])) - 1)
        return f"{tit}; uma borda de carga e {_pl(k, 'um deslocamento', f'{k} deslocamentos')}"
    if t == "PIPO":
        return (f"{tit}; palavras nas entradas, borda a borda: {', '.join(map(str, d.get('entradas', [])))}; LOAD = "
                f"{bits(d.get('load', []))}; começa em {d.get('inicial', '')}")
    if t == "UNIVERSAL":
        return (f"{tit}; começa em {d.get('inicial', '0000')}; modos S1 S0, borda a borda: {', '.join(d.get('modos', []))}"
                + "".join(f"; {k} = {bits(d[k])}" for k in ("SR", "SL") if d.get(k))
                + (f"; carga {d['carga']}" if d.get("carga") else ""))
    return tit


def _inteiro(texto, campo, exemplo, minimo, maximo):
    try:
        v = int(str(texto).strip())
    except ValueError:
        raise ErroAluno(f"Em {campo}, escreva um número inteiro (por exemplo {exemplo}); veio '{texto}'.") from None
    if not minimo <= v <= maximo:
        raise ErroAluno(f"Em {campo}, o número vai de {minimo} a {maximo}; veio {v}.")
    return v


def painel_registradores(d, codigo="", titulo="", origem="", contexto="", lista=False):
    from .sequencial import simular_registro
    try:
        sim = simular_registro(d)
    except (ValueError, KeyError) as e:
        raise ErroAluno(f"Não consegui simular este registrador: {str(e).strip(chr(39)).rstrip('.')}. Confira os "
                        f"bits (só 0 e 1) e o tamanho de cada palavra.") from None
    try:
        resumo = _resumo(d, sim)
    except (KeyError, ValueError, TypeError):
        resumo = str(sim["titulo"])
    P = Painel(codigo, titulo, origem, contexto, resumo + ".")
    R = _contador(P, d, lista, sim) if "conta" in sim else _registrador(P, d, lista, sim)
    R["dados"] = dict(d)
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base), None)
        if ch:
            out[n] = ch
    if any(p["chave"] == "cascata" for p in P.passos):
        out[5] = "cascata"
    return out


def objetivo_padrao(R):
    return ("seguir o registrador borda a borda e ler o resultado." if R["tipo"] == "registrador" else
            "seguir a contagem pulso a pulso, com o reset e os estados falsos.")


def _campos(R):
    d = R["dados"]
    t = str(d.get("tipo", "")).upper()
    if t in ("SIPO", "SISO") and (d.get("realimentacao") or d.get("realimenta")):
        tp = "Johnson" if "barr" in str(d.get("realimentacao", "")) or str(d.get("realimenta", "")).startswith("j") else "anel"
        return [("tipo", tp), ("bits", str(d.get("bits", 4))),
                ("dados", str(d.get("inicial", "")) + (f"; pulsos = {d['pulsos']}" if d.get("pulsos") else ""))]
    nb = int(d.get("bits", 4))
    ini = str(d.get("inicial", "0" * nb))
    so_ini = f"; inicial = {ini}" if ini.strip("0") else ""
    if t in ("SIPO", "SISO"):
        return [("tipo", t), ("bits", str(nb)), ("dados", str(d.get("entrada_serie", "")) + so_ini)]
    if t == "PISO":
        k = max(0, len(d.get("sh_ld", [])) - 1)
        return [("tipo", t), ("bits", str(nb)),
                ("dados", str(d.get("carga", "")) + (f"; deslocamentos = {k}" if k != nb else ""))]
    if t == "PIPO":
        return [("tipo", t), ("bits", str(nb)),
                ("dados", ", ".join(map(str, d.get("entradas", [])))
                 + f"; load = {''.join(map(str, d.get('load', [])))}" + so_ini)]
    if t == "UNIVERSAL":
        txt = f"modos = {', '.join(d['modos'])}; inicial = {d.get('inicial', '0000')}"
        for k in ("SR", "SL"):
            if d.get(k):
                txt += f"; {k} = {''.join(map(str, d[k]))}"
        if d.get("carga"):
            txt += f"; carga = {d['carga']}"
        return [("tipo", "74194"), ("bits", str(d.get("bits", 4))), ("dados", txt)]
    if t == "CONT_ASSINC":
        nb = int(d.get("bits", 4))
        N = int(d.get("modulo") or 2 ** nb)
        dec = bool(d.get("decrescente")) or str(d.get("sentido", "")).startswith("decr")
        partes = [f"N = {N}", f"pulsos = {int(d.get('pulsos', 2 * N))}"]
        if d.get("inicial"):
            partes.append(f"inicial = {int(d['inicial'])}")
        if d.get("tpd_ns"):
            partes.append(f"tpd = {d['tpd_ns']:g} ns" if isinstance(d["tpd_ns"], float) else f"tpd = {d['tpd_ns']} ns")
        f = d.get("f_clock_hz") or d.get("freq_hz")
        if f:
            f = float(f)
            partes.append(f"clock = {f / 1e6:g} MHz" if f >= 1e6 else f"clock = {f / 1e3:g} kHz" if f >= 1e3 else
                          f"clock = {f:g} Hz")
        return [("tipo", "contador assíncrono" + (" decrescente" if dec else "")), ("bits", str(nb)),
                ("dados", "; ".join(partes))]
    return [("tipo", "SIPO"), ("bits", "4"), ("dados", "1011")]


def resolver_registradores(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"tipo": "SIPO", "bits": "4", "dados": "1011"},
                         nota_exemplo="o SIPO que recebe 1011, para copiar")
        return {"meu_pendente": True, "exemplos": exemplos}
    P, R = painel_registradores(ex["dados"], ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                                ex.get("contexto", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def _chaves(texto):
    """'a = 1; b = 2, 3' -> ({'a': '1', 'b': '2, 3'}, posicionais). Separa por ';'; sem '=', é posicional."""
    kv, pos = {}, []
    for parte in [x.strip() for x in re.split(r";", str(texto or "")) if x.strip()]:
        if "=" in parte:
            k, _, v = parte.partition("=")
            kv[k.strip().lower()] = v.strip()
        else:
            pos.append(parte)
    return kv, pos


def _bits_lista(v, nome):
    t = re.sub(r"[\s,]", "", str(v))
    if not t or set(t) - {"0", "1"}:
        raise ErroAluno(f"{nome}: escreva só 0 e 1 (ex.: 01001).")
    return [int(c) for c in t]


def _dados_194(n, texto):
    kv, pos = _chaves(texto)
    modos_txt = kv.get("modos") or (pos[0] if pos else "")
    modos = re.findall(r"[01]{2}", modos_txt.replace(" ", ",")) if modos_txt else []
    if not modos:
        raise ErroAluno("No 74194, escreva os modos S1 S0 de cada borda: 01, 01, 10, 11, 00 (00 mantém, 01 desloca "
                        "de QA para QD com SR, 10 desloca de QD para QA com SL, 11 carrega).")
    k = len(modos)
    ini = kv.get("inicial", "0" * n).replace(" ", "")
    car = kv.get("carga", "0" * n).replace(" ", "")
    if len(ini) != n or len(car) != n or set(ini + car) - {"0", "1"}:
        raise ErroAluno(f"inicial e carga têm {n} bits, na ordem QA QB QC QD (ex.: 1011).")
    sr = _bits_lista(kv["sr"], "SR") if "sr" in kv else [0] * k
    sl = _bits_lista(kv["sl"], "SL") if "sl" in kv else [0] * k
    sr, sl = (sr + [sr[-1]] * k)[:k], (sl + [sl[-1]] * k)[:k]
    return {"tipo": "universal", "bits": n, "inicial": ini, "modos": modos, "SR": sr, "SL": sl, "carga": car}


def _dados_contador(n, texto, dec):
    kv, pos = _chaves(texto.replace(",", ";"))
    num = lambda x: float(re.sub(r"[^\d.]", "", x) or 0)
    bruto = str(kv.get("n", kv.get("modulo", pos[0] if pos else "")))
    if bruto.strip() and not re.search(r"\d", bruto):
        raise ErroAluno(f"No contador, o campo dados é o módulo N, um número (por exemplo 10); veio '{bruto}'. Vazio = "
                        f"conta até 2^bits.")
    N = int(num(bruto) or 2 ** n)
    if not 2 <= N <= 2 ** n:
        raise ErroAluno(f"Com {n} flip-flops o módulo N vai de 2 a {2 ** n}.")
    pulsos = int(num(kv["pulsos"])) if "pulsos" in kv else (int(num(pos[1])) if len(pos) > 1 else min(2 * N, 32))
    if not 1 <= pulsos <= TETO_PULSOS:
        raise ErroAluno(f"Os pulsos vão de 1 a {TETO_PULSOS}.")
    d = {"tipo": "cont_assinc", "bits": n, "modulo": N, "pulsos": pulsos, "tpd": 1, "decrescente": dec}
    if "inicial" in kv:
        ini = int(num(kv["inicial"]))
        if not 0 <= ini < N:
            raise ErroAluno(f"O estado inicial vai de 0 a {N - 1}.")
        d["inicial"] = ini
    if "tpd" in kv and num(kv["tpd"]):
        d["tpd_ns"] = num(kv["tpd"])
    if "clock" in kv and num(kv["clock"]):
        mult = {"k": 1e3, "m": 1e6, "g": 1e9}.get(kv["clock"].lower().replace(" ", "").rstrip("hz")[-1:], 1)
        d["f_clock_hz"] = num(kv["clock"]) * mult
    return d


def _dados_meu(tipo, bits, dados):
    t = str(tipo).strip()
    n = _inteiro(str(bits).strip() or "4", "bits", "4", 2, 8)
    if t == "74194":
        return _dados_194(n, dados)
    if t.startswith("contador"):
        return _dados_contador(n, str(dados or ""), "decrescente" in t)
    kv, pos = _chaves(dados)
    v = (pos[0] if pos else "").replace(" ", "")
    ini = kv.get("inicial", "").replace(" ", "")
    if ini and (len(ini) != n or set(ini) - {"0", "1"}):
        raise ErroAluno(f"O estado inicial tem {n} bits, na ordem Q0...Q{n - 1} (ex.: {'1' + '0' * (n - 1)}).")
    if t in ("SIPO", "SISO", "PISO") and (not v or set(v) - {"0", "1"}):
        raise ErroAluno(f"No campo dados do {t}, escreva os bits só com 0 e 1 (por exemplo 1011); veio "
                        f"'{pos[0] if pos else ''}'.")
    if t in ("SIPO", "SISO"):
        return {"tipo": t, "bits": n, "inicial": ini or "0" * n, "entrada_serie": v}
    if t == "PISO":
        if len(v) > n:
            raise ErroAluno(f"A palavra a carregar tem {len(v)} bits, mas o registrador tem {n} flip-flops: aumente o "
                            f"campo bits ou encurte a palavra.")
        k = _inteiro(kv.get("deslocamentos", n), "deslocamentos", "3", 0, 32)
        return {"tipo": t, "bits": n, "carga": v.rjust(n, "0"), "sh_ld": [0] + [1] * k, "entrada_serie": "0" * (k + 1)}
    if t == "PIPO":
        palavras = [x for x in re.split(r"[,\s]+", (pos[0] if pos else "")) if x]
        if any(set(x) - {"0", "1"} or len(x) > n for x in palavras):
            raise ErroAluno(f"No PIPO, cada palavra tem até {n} bits, só com 0 e 1 (por exemplo 1011, 0110).")
        load = _bits_lista(kv["load"], "load") if "load" in kv else [1] + [0] * max(1, len(palavras) - 1)
        palavras = [x.rjust(n, "0") for x in palavras] or ["0" * n]
        m = max(len(load), len(palavras))
        palavras += ["0" * n] * (m - len(palavras))
        load += [0] * (m - len(load))
        return {"tipo": t, "bits": n, "inicial": ini or "0" * n, "load": load, "entradas": palavras}
    if t in ("anel", "Johnson"):
        d = {"tipo": "SIPO", "bits": n, "inicial": (v or ("1" + "0" * (n - 1) if t == "anel" else "0" * n)).ljust(n, "0"),
             "realimenta": t.lower()}
        if set(d["inicial"]) - {"0", "1"} or len(d["inicial"]) != n:
            raise ErroAluno(f"No {t}, o estado inicial tem {n} bits, na ordem Q0...Q{n - 1} (por exemplo "
                            f"{'1' + '0' * (n - 1)}).")
        if "pulsos" in kv:
            d["pulsos"] = _inteiro(kv["pulsos"], "pulsos", "8", 1, 64)
        return d
    raise ErroAluno(f"Não conheço o tipo '{tipo}'. Use um de: {', '.join(TIPOS)}.")


def meu_registradores(tipo="SIPO", bits="4", dados="", ia=True, exemplos=None):
    if not str(dados or "").strip() and not str(tipo).startswith(("contador", "anel", "Johnson")):
        if str(tipo).strip() == "74194":
            como_fazer_o_meu(CAMPOS_MEU, {"tipo": "74194", "bits": "4",
                                          "dados": "modos = 01, 01, 10, 11, 00; inicial = 1011; SR = 01001; "
                                                   "SL = 00101; carga = 0110"},
                             motivo="Preencha o campo dados com os modos de cada borda.")
            return None
        como_fazer_o_meu(CAMPOS_MEU, {"tipo": "SIPO", "bits": "4", "dados": "1011"},
                         motivo="Preencha o campo dados.")
        return None
    try:
        d = _dados_meu(tipo, bits, dados)
    except ErroAluno:
        raise
    except ValueError as e:
        raise ErroAluno(f"Não consegui ler os campos: {str(e).rstrip('.')}. Confira bits e dados.") from None
    P, R = painel_registradores(d, "✏️", "Seu problema", "os dados que você digitou",
                                f"Li: {tipo} com {bits} flip-flops" + (f", dados {dados}." if dados else "."))
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_registradores(atual, resposta):
    from .cenario import caixa
    from .numeros import conferir_bits, veredito
    from .sequencial import conferir_sequencia
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    r = str(resposta or "").strip()
    if not r:
        caixa(f"Para o item {qual}, digite a palavra final na ordem {' '.join(R.get('nomes', ['Q0', 'Q1', 'Q2', 'Q3']))} "
              f"(ex.: 1101), o estado depois de cada borda (0100, 0010, 0001), a saída série borda a borda (1, 1, 0, "
              f"1) ou, num contador, a contagem depois de cada pulso (1, 2, 3, 0). Depois aperte ▶.",
              "info", "Como usar:")
        return None
    if R["tipo"] == "registrador":
        toks = [x for x in re.split(r"[,;\s]+", r) if x]
        if len(toks) > 1:
            n = len(R["resultado"])
            if all(len(x) == 1 for x in toks):       # um bit por borda: a saída série (a última da fila)
                return conferir_sequencia([int(x) for x in toks], [int(e[-1]) for e in R["estados"][1:]],
                                          f"a saída série ({R['nomes'][-1]}) borda a borda")
            if all(len(x) == n for x in toks):       # o estado depois de cada borda
                return conferir_sequencia(toks, ["".join(map(str, e)) for e in R["estados"][1:]],
                                          f"a tabela borda a borda ({' '.join(R['nomes'])})")
            return veredito(False, f"Escreva o estado depois de cada borda com {n} bits ({', '.join(['0100'] * 2)}...) "
                                   "ou um bit por borda para a saída série (1, 1, 0, 1).")
        return conferir_bits(r.replace(" ", ""), R["resultado"], "a palavra final")
    if "," in r:
        return conferir_sequencia(r, R["contagem"], "a contagem")
    return veredito(r == str(R["resultado"]), f"A contagem final é {R['resultado']}.")
