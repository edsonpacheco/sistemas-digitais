"""Circuitos sequenciais: latches, flip-flops, registradores de deslocamento,
contadores assíncronos e síncronos (projeto), máquinas de estados (Moore e
Mealy), detectores e geradores de sequência, e diagramas de tempo.

Convenções
- Uma forma de onda é uma lista de 0/1, uma amostra por instante (t = 0, 1, 2, ...).
  `onda("0011010")` converte texto em lista. `None` marca valor indeterminado.
- Flip-flop disparado por borda: na borda do relógio vale o valor que a entrada
  tinha no instante IMEDIATAMENTE ANTERIOR à borda (respeita o tempo de preparação).
- Nomes dos bits de estado: uma letra por flip-flop, do mais significativo para o
  menos (ex.: C B A num contador de 3 bits, com A o bit de peso 1), porque o
  parser de expressões usa variáveis de uma letra.

Toda simulação e todo projeto são conferidos antes de serem devolvidos
(AssertionError se algo não bater).
"""
from __future__ import annotations

from .numeros import Conta, _passo

# =============================================================== formas de onda


def _n(n, um, varios):
    """'1 bit' / '3 bits': o número com a palavra no singular ou no plural."""
    return f"{n} {um if n == 1 else varios}"


def onda(x) -> list:
    """'0011010' (ou lista) -> [0,0,1,1,0,1,0]. Ignora espaços, '_' e '|'."""
    if isinstance(x, str):
        t = x.replace(" ", "").replace("_", "").replace("|", "")
        if any(c not in "01" for c in t):
            raise ValueError(f"forma de onda '{x}': use só 0 e 1")
        return [int(c) for c in t]
    return [None if v is None else int(v) for v in x]


def relogio(ciclos: int, meio_periodo: int = 1, comeca_em: int = 0) -> list:
    """Onda quadrada: `ciclos` períodos, cada nível dura `meio_periodo` amostras."""
    a, b = comeca_em, 1 - comeca_em
    return ([a] * meio_periodo + [b] * meio_periodo) * ciclos


def bordas(clk, tipo: str = "subida") -> list:
    """Índices t em que ocorre a borda: subida (0→1) ou descida (1→0)."""
    c = onda(clk)
    if tipo == "subida":
        return [t for t in range(1, len(c)) if c[t - 1] == 0 and c[t] == 1]
    if tipo == "descida":
        return [t for t in range(1, len(c)) if c[t - 1] == 1 and c[t] == 0]
    raise ValueError("borda deve ser 'subida' ou 'descida'")


def _igualar(sinais: dict) -> int:
    n = max(len(v) for v in sinais.values())
    for k, v in sinais.items():
        if len(v) < n:   # completa repetindo o último valor
            sinais[k] = v + [v[-1] if v else 0] * (n - len(v))
    return n


def diagrama_tempo(sinais: dict, marcas=None, titulo: str = "", ax=None, rotulos_marcas=None,
                   largura: float = None):
    """Desenha um diagrama de tempo (matplotlib): um sinal por linha, em degraus.
    `sinais` = {"CLK": [...], "D": [...], "Q": [...]}; `marcas` = instantes a destacar
    (por exemplo, as bordas ativas), desenhados como linhas tracejadas numeradas.
    Trechos None (indeterminados) aparecem hachurados."""
    import matplotlib.pyplot as plt
    sinais = {k: onda(v) for k, v in sinais.items()}
    n = _igualar(sinais)
    nomes = list(sinais)
    if ax is None:
        _, ax = plt.subplots(figsize=(largura or max(6, 0.45 * n + 1.5), 0.75 * len(nomes) + 0.6))
    # cores das linhas (o laranja fica reservado para "o que mudou")
    cores = ["#1f77b4", "#2ca02c", "#9467bd", "#8c564b", "#17becf", "#e377c2", "#332288", "#7f7f7f"]
    for i, nome in enumerate(nomes):
        base = (len(nomes) - 1 - i) * 1.5
        v = sinais[nome]
        xs, ys = [], []
        for t, val in enumerate(v):
            if val is None:
                ax.fill_between([t, t + 1], base, base + 1, color="#bbbbbb", hatch="///", alpha=0.6, lw=0)
                xs.append(None)
                ys.append(None)
                continue
            xs += [t, t + 1]
            ys += [base + val, base + val]
        # desenha os trechos contínuos (sem os None)
        seg_x, seg_y = [], []
        for x, y in zip(xs, ys):
            if x is None:
                if seg_x:
                    ax.plot(seg_x, seg_y, color=cores[i % len(cores)], lw=2)
                seg_x, seg_y = [], []
            else:
                seg_x.append(x)
                seg_y.append(y)
        if seg_x:
            ax.plot(seg_x, seg_y, color=cores[i % len(cores)], lw=2)
        ax.text(-0.3, base + 0.5, nome, ha="right", va="center", fontsize=10, fontweight="bold")
    for j, t in enumerate(marcas or []):
        ax.axvline(t, color="#888888", ls="--", lw=0.8)
        rot = rotulos_marcas[j] if rotulos_marcas else str(j + 1)
        ax.text(t, len(nomes) * 1.5 - 0.35, rot, ha="center", va="bottom", fontsize=8, color="#555555")
    ax.set_xlim(-0.2, n + 0.2)
    ax.set_ylim(-0.3, len(nomes) * 1.5 + 0.1)
    ax.set_yticks([])
    ax.set_xticks(range(0, n + 1, max(1, n // 20)))
    ax.set_xlabel("tempo (t)")
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    if titulo:
        ax.set_title(titulo, fontsize=11)
    return ax


# ======================================================================= latches


def latch_sr(S, R, tipo: str = "NOR", q0=0) -> Conta:
    """Latch SR sensível a nível.
    tipo="NOR":  entradas ativas em 1. S=1 liga (Q=1), R=1 desliga (Q=0), S=R=0 mantém,
                 S=R=1 é PROIBIDO (Q = Q' = 0).
    tipo="NAND": entradas S' e R' ativas em 0 (passe as ondas de S' e R').
                 S'=0 liga, R'=0 desliga, S'=R'=1 mantém, S'=R'=0 é PROIBIDO (Q = Q' = 1).
    Ao sair da condição proibida com as duas entradas mudando juntas, o estado
    final é imprevisível (corrida): fica None até um novo comando de liga/desliga."""
    S, R = onda(S), onda(R)
    n = max(len(S), len(R))
    S += [S[-1]] * (n - len(S))
    R += [R[-1]] * (n - len(R))
    ativo = 1 if tipo.upper() == "NOR" else 0
    nS, nR = ("S", "R") if ativo else ("S'", "R'")
    q, Q, Qn, passos = q0, [], [], []
    proibido_antes = False
    for t in range(n):
        s_on, r_on = S[t] == ativo, R[t] == ativo
        ant = q
        if s_on and r_on:
            q, qn = (0, 0) if ativo else (1, 1)
            acao, porque = "PROIBIDO", (f"As duas entradas ativas ao mesmo tempo forçam Q e Q' para o mesmo valor "
                                         f"({q}), o que contradiz Q' ser o complemento de Q.")
            proibido_antes = True
        else:
            if s_on:
                q, acao, porque = 1, "liga (set)", f"{nS} ativa: Q vai para 1."
            elif r_on:
                q, acao, porque = 0, "desliga (reset)", f"{nR} ativa: Q vai para 0."
            else:
                if proibido_antes:
                    q, acao, porque = None, "indeterminado", ("As duas entradas saíram juntas da condição proibida: "
                                                               "as portas 'disputam' e o estado final é imprevisível.")
                else:
                    acao, porque = "mantém", "Nenhuma entrada ativa: o latch guarda o valor anterior (memória)."
            qn = None if q is None else 1 - q
            proibido_antes = False
        Q.append(q)
        Qn.append(qn)
        if t == 0 or (S[t], R[t]) != (S[t - 1], R[t - 1]):
            passos.append(_passo(f"t = {t}: {nS}={S[t]}, {nR}={R[t]}", f"Q = {ant}", f"Q = {q} ({acao})", porque))
    # conferência contra a tabela característica
    for t in range(n):
        if Q[t] is not None and not (S[t] == ativo and R[t] == ativo):
            prev = q0 if t == 0 else Q[t - 1]
            esperado = 1 if S[t] == ativo else 0 if R[t] == ativo else prev
            assert Q[t] == esperado
    return Conta({"Q": Q, "Q'": Qn}, passos, extra={"entradas": {nS: S, nR: R}})


def latch_d(D, EN, q0=0) -> Conta:
    """Latch D (transparente): com EN=1, Q segue D; com EN=0, Q guarda o último valor."""
    D, EN = onda(D), onda(EN)
    n = max(len(D), len(EN))
    D += [D[-1]] * (n - len(D))
    EN += [EN[-1]] * (n - len(EN))
    q, Q, passos = q0, [], []
    for t in range(n):
        ant = q
        if EN[t]:
            q = D[t]
        Q.append(q)
        if t == 0 or (D[t], EN[t]) != (D[t - 1], EN[t - 1]):
            passos.append(_passo(f"t = {t}: EN={EN[t]}, D={D[t]}", f"Q = {ant}", f"Q = {q}",
                                 "EN=1: o latch está transparente, Q copia D enquanto EN durar." if EN[t] else
                                 "EN=0: o latch está fechado, Q guarda o valor que tinha quando EN caiu."))
    for t in range(n):
        assert Q[t] == (D[t] if EN[t] else (q0 if t == 0 else Q[t - 1]))
    return Conta({"Q": Q, "Q'": [1 - v for v in Q]}, passos, extra={"entradas": {"EN": EN, "D": D}})


# =================================================================== flip-flops
ENTRADAS_FF = {"SR": ("S", "R"), "D": ("D",), "JK": ("J", "K"), "T": ("T",)}


def proximo_estado(tipo: str, q: int, **e) -> int | None:
    """Tabela característica: Q(t+1) em função de Q(t) e das entradas.
    Devolve None para a combinação proibida do SR (S=R=1)."""
    tipo = tipo.upper()
    if tipo == "D":
        return e["D"]
    if tipo == "T":
        return q ^ e["T"]
    if tipo == "JK":
        J, K = e["J"], e["K"]
        return (J & (1 - q)) | ((1 - K) & q)       # Q+ = JQ' + K'Q
    if tipo == "SR":
        S, R = e["S"], e["R"]
        if S and R:
            return None
        return S | ((1 - R) & q)                    # Q+ = S + R'Q
    raise ValueError("tipo de flip-flop: 'SR', 'D', 'JK' ou 'T'")


TABELA_CARACTERISTICA = {
    "SR": [((0, 0), "Q (mantém)"), ((0, 1), "0 (reset)"), ((1, 0), "1 (set)"), ((1, 1), "proibido")],
    "D": [((0,), "0"), ((1,), "1")],
    "JK": [((0, 0), "Q (mantém)"), ((0, 1), "0 (reset)"), ((1, 0), "1 (set)"), ((1, 1), "Q' (inverte)")],
    "T": [((0,), "Q (mantém)"), ((1,), "Q' (inverte)")],
}
EQUACAO_CARACTERISTICA = {"SR": "Q+ = S + R'Q  (com S·R = 0)", "D": "Q+ = D", "JK": "Q+ = JQ' + K'Q",
                          "T": "Q+ = T ⊕ Q"}

# Tabela de excitação: para ir de Q a Q+, que entradas usar ('X' = tanto faz)
EXCITACAO = {
    "D": {(0, 0): {"D": 0}, (0, 1): {"D": 1}, (1, 0): {"D": 0}, (1, 1): {"D": 1}},
    "T": {(0, 0): {"T": 0}, (0, 1): {"T": 1}, (1, 0): {"T": 1}, (1, 1): {"T": 0}},
    "JK": {(0, 0): {"J": 0, "K": "X"}, (0, 1): {"J": 1, "K": "X"},
           (1, 0): {"J": "X", "K": 1}, (1, 1): {"J": "X", "K": 0}},
    "SR": {(0, 0): {"S": 0, "R": "X"}, (0, 1): {"S": 1, "R": 0},
           (1, 0): {"S": 0, "R": 1}, (1, 1): {"S": "X", "R": 0}},
}


def _confere_excitacao():
    """Cada linha da tabela de excitação, com qualquer escolha dos X, leva Q a Q+."""
    from itertools import product
    for tipo, tab in EXCITACAO.items():
        for (q, q1), ent in tab.items():
            nomes = list(ent)
            opcoes = [(0, 1) if ent[k] == "X" else (ent[k],) for k in nomes]
            for vals in product(*opcoes):
                assert proximo_estado(tipo, q, **dict(zip(nomes, vals))) == q1, (tipo, q, q1, vals)


_confere_excitacao()


def _descreve(tipo, q, e, q1):
    if tipo == "D":
        return f"D={e['D']}: Q copia D"
    if tipo == "T":
        return "T=1: inverte" if e["T"] else "T=0: mantém"
    a, b = ENTRADAS_FF[tipo]
    x, y = e[a], e[b]
    if x and y:
        return "J=K=1: inverte" if tipo == "JK" else "S=R=1: PROIBIDO"
    if x:
        return f"{a}=1: liga (Q=1)"
    if y:
        return f"{b}=1: desliga (Q=0)"
    return "entradas em 0: mantém"


def _prox(tipo, q, e):
    """Próximo estado aceitando Q indeterminado (None): só é definido se os dois
    valores possíveis de Q levam ao mesmo Q+."""
    if q is None:
        a, b = proximo_estado(tipo, 0, **e), proximo_estado(tipo, 1, **e)
        return a if a == b else None
    return proximo_estado(tipo, q, **e)


def flipflop(tipo: str, clk, borda: str = "subida", q0=0, pre=None, clr=None, **entradas) -> Conta:
    """Simula um flip-flop SR, D, JK ou T disparado por borda.

    `clk` e as entradas síncronas (S,R / D / J,K / T) são formas de onda.
    `pre` e `clr` (opcionais) são entradas ASSÍNCRONAS ativas em nível baixo:
    PRE'=0 força Q=1 e CLR'=0 força Q=0 imediatamente, sem esperar o relógio."""
    tipo = tipo.upper()
    if tipo not in ENTRADAS_FF:
        raise ValueError("tipo de flip-flop: 'SR', 'D', 'JK' ou 'T'")
    falta = [k for k in ENTRADAS_FF[tipo] if k not in entradas]
    if falta:
        raise ValueError(f"o flip-flop {tipo} precisa {'da entrada' if len(falta) == 1 else 'das entradas'} {', '.join(falta)}")
    sinais = {"CLK": onda(clk)}
    for k in ENTRADAS_FF[tipo]:
        sinais[k] = onda(entradas[k])
    if pre is not None:
        sinais["PRE'"] = onda(pre)
    if clr is not None:
        sinais["CLR'"] = onda(clr)
    n = _igualar(sinais)
    clk = sinais["CLK"]
    eds = set(bordas(clk, borda))
    q, Q, passos, marcas = q0, [], [], []
    for t in range(n):
        ant = q
        p_on = "PRE'" in sinais and sinais["PRE'"][t] == 0
        c_on = "CLR'" in sinais and sinais["CLR'"][t] == 0
        if p_on or c_on:
            if p_on and c_on:
                q = None
                why = "PRE' e CLR' ativas juntas: condição proibida."
            else:
                q = 1 if p_on else 0
                why = (f"{'PRE' if p_on else 'CLR'}' = 0 é assíncrona: força Q = {q} na hora, "
                       f"ignorando o relógio e as outras entradas.")
            if t == 0 or ant != q or t in eds:
                passos.append(_passo(f"t = {t}: entrada assíncrona", f"Q = {ant}", f"Q = {q}", why))
        elif t in eds:
            e = {k: sinais[k][t - 1] for k in ENTRADAS_FF[tipo]}
            q1 = _prox(tipo, q, e)
            marcas.append(t)
            txt = ", ".join(f"{k}={v}" for k, v in e.items())
            passos.append(_passo(f"Borda {len(marcas)} (t = {t}): {txt}", f"Q = {ant}", f"Q = {q1}",
                                 _descreve(tipo, ant, e, q1) + ". Vale o valor das entradas logo ANTES da borda; "
                                 "entre bordas, Q não muda, mesmo que as entradas mudem."))
            q = q1
        Q.append(q)
    # conferência independente: reaplica a tabela característica só nas bordas
    qq = q0
    for t in range(n):
        p_on = "PRE'" in sinais and sinais["PRE'"][t] == 0
        c_on = "CLR'" in sinais and sinais["CLR'"][t] == 0
        if p_on and not c_on:
            qq = 1
        elif c_on and not p_on:
            qq = 0
        elif p_on and c_on:
            qq = None
        elif t in eds:
            qq = _prox(tipo, qq, {k: sinais[k][t - 1] for k in ENTRADAS_FF[tipo]})
        assert qq == Q[t], f"conferência falhou em t={t}"
    sinais["Q"] = Q
    return Conta({"Q": Q, "Q'": [None if v is None else 1 - v for v in Q]}, passos,
                 extra={"sinais": sinais, "bordas": marcas})


# ============================================================== registradores


def _ondas_por_pulso(estados, nomes, extras=None):
    """Converte uma lista de estados (um por pulso) em formas de onda: cada pulso
    ocupa 2 amostras (CLK=0, CLK=1) e o estado muda na borda de subida."""
    n = len(estados) - 1
    sinais = {"CLK": relogio(n, 1) + [0]}
    for j, nome in enumerate(nomes):
        w = [estados[0][j]]
        for k in range(1, n + 1):
            w += [estados[k - 1][j], estados[k][j]]
        sinais[nome] = w
    for nome, vals in (extras or {}).items():   # entradas: valor antes da borda k
        w = []
        for k in range(n):
            w += [vals[k], vals[k]]
        w.append(vals[-1] if vals else 0)
        sinais = {**{kk: vv for kk, vv in sinais.items() if kk == "CLK"}, nome: w,
                  **{kk: vv for kk, vv in sinais.items() if kk != "CLK"}}
    marcas = [2 * k + 1 for k in range(n)]
    return sinais, marcas


def deslocamento(entrada_serial, n: int = 4, q0=None, modo: str = "SIPO") -> Conta:
    """Registrador de deslocamento de n flip-flops D (FF0 ... FF_{n-1}, da esquerda
    para a direita). A cada borda, FF0 recebe a entrada serial e cada FF_i recebe
    o que estava em FF_{i-1}. A saída serial é Q_{n-1}.

    modo="SISO": interessa a saída serial (os dados saem n pulsos depois);
    modo="SIPO": interessa ler Q0...Q_{n-1} juntos depois de n pulsos."""
    s = onda(entrada_serial)
    q = list(q0) if q0 is not None else [0] * n
    q = onda(q) if isinstance(q0, str) else q
    estados, passos = [q[:]], []
    for k, b in enumerate(s):
        novo = [b] + q[:-1]
        passos.append(_passo(f"Pulso {k + 1}: entrada serial = {b}", "".join(map(str, q)), "".join(map(str, novo)),
                             f"FF0 recebe {b}; os outros bits andam uma posição para a direita; "
                             f"o bit {q[-1]} que estava em FF{n - 1} sai pela saída serial."))
        q = novo
        estados.append(q[:])
    saida = [e[-1] for e in estados]
    # conferência: depois de k pulsos, FF_i guarda a entrada do pulso k-i
    for k in range(len(s) + 1):
        for i in range(n):
            esperado = s[k - 1 - i] if k - 1 - i >= 0 else (estados[0][i - k] if i - k >= 0 else None)
            assert estados[k][i] == esperado
    nomes = [f"Q{i}" for i in range(n)]
    sinais, marcas = _ondas_por_pulso(estados, nomes, {"SER": s})
    if modo.upper() == "SIPO" and len(s) >= n:
        passos.append(_passo(f"Leitura paralela após {n} pulsos", "".join(map(str, s[:n])),
                             "".join(map(str, estados[n])),
                             f"Depois de {n} pulsos os {n} primeiros bits estão todos dentro do registrador, "
                             f"o primeiro que entrou em FF{n - 1}: a conversão série → paralelo está pronta."))
    if modo.upper() == "SISO":
        passos.append(_passo("Saída serial", "".join(map(str, s)), "".join(map(str, saida[1:])),
                             f"Cada bit aparece na saída Q{n - 1} {n} pulsos depois de entrar: o registrador "
                             f"é uma linha de atraso de {n} períodos de relógio."))
    return Conta(estados, passos, [[k, "".join(map(str, e)), e[-1]] for k, e in enumerate(estados)],
                 ["pulso", "Q0...Q" + str(n - 1), "saída serial"], {"sinais": sinais, "marcas": marcas})


def carga_paralela(dados, n_desloca: int = None, entrada_serial: int = 0, modo: str = "PISO") -> Conta:
    """PIPO/PISO: no 1º pulso (CARGA=1) os n bits de `dados` entram todos juntos
    (Q0...Q_{n-1} = dados). Em PISO, os pulsos seguintes (CARGA=0) deslocam para a
    direita e os bits saem um a um por Q_{n-1}."""
    d = onda(dados)
    n = len(d)
    if modo.upper() == "PIPO":
        n_desloca = 0
    n_desloca = n if n_desloca is None else n_desloca
    q = [0] * n
    estados, passos, carga = [q[:]], [], [1] + [0] * n_desloca
    q = d[:]
    estados.append(q[:])
    passos.append(_passo("Pulso 1 com CARGA = 1", "".join(map(str, estados[0])), "".join(map(str, q)),
                         "Com CARGA=1, cada FF_i recebe o bit paralelo D_i: todos os bits entram no mesmo pulso."))
    saida = []
    for k in range(n_desloca):
        saida.append(q[-1])
        novo = [entrada_serial] + q[:-1]
        passos.append(_passo(f"Pulso {k + 2} com CARGA = 0", "".join(map(str, q)), "".join(map(str, novo)),
                             f"Com CARGA=0 o registrador desloca: sai o bit {q[-1]} por Q{n - 1}."))
        q = novo
        estados.append(q[:])
    if n_desloca:
        assert saida == d[::-1][:n_desloca]
        passos.append(_passo("Bits que saíram em série", "".join(map(str, d)), "".join(map(str, saida)),
                             f"Saem primeiro os bits mais à direita (o que estava em FF{n - 1}): conversão "
                             f"paralelo → série."))
    sinais, marcas = _ondas_por_pulso(estados, [f"Q{i}" for i in range(n)], {"CARGA": carga})
    return Conta(estados, passos, [[k, "".join(map(str, e))] for k, e in enumerate(estados)],
                 ["pulso", "Q0...Q" + str(n - 1)], {"sinais": sinais, "marcas": marcas, "saida_serial": saida})


# ========================================================= contador assíncrono


def contador_assincrono(n_bits: int, pulsos: int, modulo: int | None = None, tpd: int = 0,
                        meio_periodo: int = 10, decrescente: bool = False, inicial: int = 0) -> Conta:
    """Contador assíncrono (ripple) com n flip-flops T (T=1: alternam a cada borda de DESCIDA).
    FF0 recebe o relógio; FF_i recebe a saída Q_{i-1} (Q'_{i-1} se `decrescente`).

    `modulo` = N < 2^n (só para contagem crescente): uma porta NAND detecta o estado N
    e zera todos os FFs pela entrada assíncrona CLR'; o estado N aparece por um instante
    (um pulso espúrio, 'glitch').
    `tpd` = atraso de propagação de cada FF e da porta de reset, em unidades de tempo
    (0 = ideal). O relógio tem meio período `meio_periodo` unidades e começa em 1."""
    if modulo and int(modulo) == 2 ** n_bits:      # módulo 2^n: o contador volta a 0 sozinho, sem reset
        modulo = None
    N = modulo or 2 ** n_bits
    if not 2 <= N <= 2 ** n_bits:
        raise ValueError(f"o módulo deve ficar entre 2 e {2 ** n_bits}")
    if modulo and decrescente:
        raise ValueError("o reset por módulo N está implementado só para a contagem crescente")
    if tpd * (n_bits + 2) >= meio_periodo:
        raise ValueError("atraso grande demais para este relógio: aumente meio_periodo")
    clk = ([1] * meio_periodo + [0] * meio_periodo) * pulsos + [1] * meio_periodo
    T = len(clk)
    if not 0 <= int(inicial) < N:
        raise ValueError(f"o estado inicial tem de ficar entre 0 e {N - 1}")
    q = [(int(inicial) >> i) & 1 for i in range(n_bits)]   # q[0] = bit de peso 1
    val = lambda: sum(b << i for i, b in enumerate(q))
    agenda = {}                                        # instante -> eventos
    hist = [[] for _ in range(n_bits)]
    clr_hist, trilha = [], [(0, int(inicial))]         # trilha: (instante, estado) a cada mudança
    for t in range(T):
        if t > 0 and clk[t - 1] == 1 and clk[t] == 0:
            agenda.setdefault(t + tpd, []).append(("T", 0))
        while agenda.get(t):
            eventos = agenda.pop(t)
            mud = []
            if any(e[0] == "CLR" for e in eventos):
                mud = [(i, 1, 0) for i in range(n_bits) if q[i]]
                q = [0] * n_bits
            else:
                for _, i in eventos:
                    mud.append((i, q[i], 1 - q[i]))
                    q[i] ^= 1
            if mud:
                trilha.append((t, val()))
            for i, old, new in mud:
                desce = (old, new) == ((0, 1) if decrescente else (1, 0))
                if i + 1 < n_bits and desce and not any(e[0] == "CLR" for e in eventos):
                    agenda.setdefault(t + tpd, []).append(("T", i + 1))
            if modulo and val() == N:
                agenda.setdefault(t + tpd, []).append(("CLR", None))
        clr_hist.append(0 if (modulo and val() == N) else 1)
        for i in range(n_bits):
            hist[i].append(q[i])
    descidas = [t for t in range(1, T) if clk[t - 1] == 1 and clk[t] == 0]
    estaveis, passos, transientes = [], [], []
    for k, t in enumerate(descidas):
        fim = descidas[k + 1] if k + 1 < len(descidas) else T
        antes = [v for tt, v in trilha if tt < t][-1]
        caminho = [antes] + [v for tt, v in trilha if t <= tt < fim]
        estavel = caminho[-1]
        estaveis.append(estavel)
        txt = " → ".join(format(v, f"0{n_bits}b") for v in caminho)
        if len(caminho) > 2:
            transientes.append((k + 1, txt))
        porque = "Cada FF inverte quando a sua entrada de relógio desce."
        if tpd and len(caminho) > 2:
            porque += (" Os FFs mudam um depois do outro (cada um espera o anterior, com atraso tpd), "
                       "então o contador passa por estados intermediários falsos antes de chegar ao certo.")
        if modulo and N in caminho[1:]:
            porque += (f" O estado {N} = {N:0{n_bits}b} foi detectado pela NAND, que ativou CLR' e zerou o "
                       f"contador: esse estado dura só um instante (glitch).")
        passos.append(_passo(f"Borda de descida {k + 1} (t = {t})", format(antes, f"0{n_bits}b"),
                             f"{txt}   (estável: {estavel})", porque))
    # conferência: após k bordas o estado estável é k mod N (ou -k mod 2^n, decrescente)
    for k, v in enumerate(estaveis, start=1):
        esperado = (int(inicial) - k) % (2 ** n_bits) if decrescente else (int(inicial) + k) % N
        assert v == esperado, f"contagem errada após {k} pulsos: {v} (esperado {esperado})"
    sinais = {"CLK": clk}
    for i in range(n_bits):
        sinais[f"Q{i}"] = hist[i]
    if modulo:
        sinais["CLR'"] = clr_hist
    return Conta(estaveis, passos, [[k + 1, v, format(v, f"0{n_bits}b")] for k, v in enumerate(estaveis)],
                 ["pulso", "contagem", "Q" + str(n_bits - 1) + "...Q0"],
                 {"sinais": sinais, "marcas": descidas, "transientes": transientes, "N": N})


# ================================================================ conferências


def conferir_onda(resposta, gabarito, nome: str = "Q", marcas=None, mostrar: bool = True):
    """O aluno digita a forma de onda que espera (ex.: '0011100'); diz onde difere.
    `marcas` (instantes das bordas) permite dizer em qual borda está o erro."""
    from .numeros import veredito, resposta_vazia
    if resposta_vazia(resposta, mostrar):
        return None
    try:
        r = onda(resposta)
    except ValueError as e:
        return veredito(False, f"Não consegui ler a sua forma de onda: {e}.", mostrar)
    g = list(gabarito)
    if len(r) < len(g):
        return veredito(False, f"A sua onda {nome} tem {len(r)} amostras; precisa de {len(g)} "
                               f"(uma por instante, t = 0 a {len(g) - 1}).", mostrar)
    r = r[:len(g)]
    dif = [t for t in range(len(g)) if g[t] is not None and r[t] != g[t]]
    if not dif:
        return veredito(True, f"A forma de onda de {nome} está correta em todos os {len(g)} instantes.", mostrar)
    t0 = dif[0]
    msg = (f"A sua onda de {nome} difere em {_n(len(dif), 'instante', 'instantes')}; o primeiro é t = {t0}: você pôs {r[t0]}, "
           f"o certo é {g[t0]}.")
    if marcas:
        antes = [k + 1 for k, m in enumerate(marcas) if m <= t0]
        if antes:
            msg += (f" O erro começa depois da borda {antes[-1]} (t = {marcas[antes[-1] - 1]}): refaça essa borda "
                    f"olhando as entradas logo ANTES dela.")
        else:
            msg += " O erro está antes da primeira borda: confira o valor inicial e as entradas assíncronas."
    msg += " Certo: " + "".join("?" if v is None else str(v) for v in g) + "."
    return veredito(False, msg, mostrar)


def conferir_sequencia(resposta, gabarito, rotulo: str = "a sequência de estados", mostrar: bool = True):
    """Compara duas sequências (de estados, contagens ou saídas); diz o primeiro ponto em que diferem."""
    from .numeros import veredito, resposta_vazia
    if resposta_vazia(resposta, mostrar):
        return None
    try:
        r = _lista_estados(resposta) if not isinstance(resposta, list) else list(resposta)
    except ValueError:
        return veredito(False, "Não consegui ler a sua sequência: escreva os números separados por vírgula, "
                               "como 0, 1, 3, 2.", mostrar)
    g = list(gabarito)
    if r[:len(g)] == g and len(r) >= len(g):
        return veredito(True, f"{rotulo.capitalize()} está correta: {', '.join(map(str, g))}.", mostrar)
    k = next((i for i in range(min(len(r), len(g))) if r[i] != g[i]), min(len(r), len(g)))
    if k >= len(r):
        msg = f"Faltaram valores: a sua resposta para em {len(r)}; o certo tem {len(g)}."
    else:
        msg = f"A {k + 1}ª posição difere: você pôs {r[k]}, o certo é {g[k]}."
    return veredito(False, f"{msg} Certo: {', '.join(map(str, g))}.", mostrar)


def contador_com_clear(detecta: int, bits: int = 4, sincrono: bool = True, pulsos: int | None = None) -> list:
    """Contador binário crescente de `bits` bits que começa em 0, com a porta de clear (zerar) ligada no estado
    `detecta`. Devolve os valores que ficam visíveis, um por período, depois de cada borda.
    sincrono=True (como no 74163): o clear só age na borda seguinte; o valor detectado fica um período inteiro.
    sincrono=False (como no 74161): o clear zera na hora; o valor detectado aparece só por um instante e não conta.
    pulsos: quantas bordas simular (padrão: o bastante para dois ciclos)."""
    topo = 1 << int(bits)
    if not 0 <= int(detecta) < topo:
        raise ValueError(f"com {bits} bits o contador vai de 0 a {topo - 1}; não chega a {detecta}")
    n = int(pulsos) if pulsos else 2 * topo
    q, vistos = 0, [0]
    for _ in range(n):
        if sincrono:
            q = 0 if q == detecta else (q + 1) % topo
        else:
            q = (q + 1) % topo
            if q == detecta:
                q = 0
        vistos.append(q)
    return vistos


def conferir_excitacao(tipo: str, q: int, q1: int, mostrar: bool = True, **resposta):
    """O aluno diz que entradas levam o FF de q a q1 (ex.: J=1, K='X'); confere linha a linha."""
    from .numeros import veredito, resposta_vazia
    tipo = tipo.upper()
    g = EXCITACAO[tipo][(int(q), int(q1))]
    erros = []
    for k, v in g.items():
        rv = resposta.get(k)
        rv = "X" if isinstance(rv, str) and rv.upper() == "X" else rv
        if rv is None:
            erros.append(f"faltou a entrada {k}")
        elif rv != v:
            if v == "X":
                # um valor fixo no lugar do X também funciona, mas desperdiça o irrelevante
                if proximo_estado(tipo, int(q), **{**{kk: (0 if vv == "X" else vv) for kk, vv in g.items()}, k: int(rv)}) == q1:
                    erros.append(f"{k}={rv} funciona, mas o certo é {k}=X: qualquer valor serve, e o X ajuda a "
                                 f"simplificar o mapa")
                    continue
            erros.append(f"{k}={rv} não leva Q de {q} a {q1} (o certo é {k}={v})")
    if not erros:
        return veredito(True, f"Para ir de Q={q} a Q+={q1} no flip-flop {tipo}: "
                              + ", ".join(f"{k}={v}" for k, v in g.items()) + ".", mostrar)
    return veredito(False, "; ".join(erros) + f". Regra (tabela de excitação do {tipo}): "
                    + ", ".join(f"{k}={v}" for k, v in g.items()) + ".", mostrar)


# ===================================================== minimização (núcleo L1)


def _minimizar(variaveis, mintermos, irrelevantes=()):
    """Soma de produtos mínima pelo núcleo (kmap para até 4 variáveis, senão
    Quine-McCluskey). Devolve um sd.expr.Expr."""
    vs = list(variaveis)
    if 2 <= len(vs) <= 5:
        try:
            from .kmap import minimizar
            return minimizar(vs, sorted(mintermos), sorted(irrelevantes))
        except ImportError:
            pass
    from . import quine
    return quine.minimo_sop(vs, sorted(mintermos), sorted(irrelevantes))


def _avaliar(e, valores):
    from .expr import avaliar
    return avaliar(e, valores)


def _lista_estados(x):
    if isinstance(x, str):
        partes = x.replace(";", ",").replace("→", ",").replace("->", ",").replace(" ", ",").split(",")
        partes = [p for p in partes if p]
        if all(set(p) <= {"0", "1"} for p in partes) and len({len(p) for p in partes}) == 1 and len(partes[0]) > 1:
            return [int(p, 2) for p in partes]
        return [int(p) for p in partes]
    return [int(v, 2) if isinstance(v, str) else int(v) for v in x]


LETRAS = "ABCDEFGH"

# ========================================================== contador síncrono


# =============================================== nomes da aula (só na exibição)
# O motor usa uma letra por variável (A, B, C... para os bits do estado); o aluno vê os nomes da aula:
# Q1, Q0 (Q2...) para os bits do estado (Q com um bit só), D1, J1, K0, T2... para as entradas dos flip-flops,
# e as entradas com os nomes do exemplo (X, U, B, F, E...). A tradução é por símbolo (nó da expressão ou
# varredura por nome inteiro), nunca por troca de caractere solto.


def nomes_da_aula(letras_estado, entradas=None) -> dict:
    """{letra interna: nome da aula}. entradas = {letra interna: nome do exemplo}."""
    n = len(letras_estado)
    m = {L: ("Q" if n == 1 else f"Q{n - 1 - j}") for j, L in enumerate(letras_estado)}
    for L, nome in (entradas or {}).items():
        m[L] = nome
    return m


def nome_ff(nome_interno: str, nomes: dict) -> str:
    """'JA' -> 'J1' (A é Q1); com um bit só, 'DQ' -> 'D'. Outros nomes (saídas) passam iguais."""
    if len(nome_interno) >= 2 and nome_interno[:-1] in ("D", "T", "J", "K", "S", "R") and nome_interno[-1] in nomes:
        q = nomes[nome_interno[-1]]
        return nome_interno[:-1] + (q[1:] if q.startswith("Q") else q)
    return nome_interno


def texto_expr(e, nomes: dict) -> str:
    """A expressão com os nomes da aula, como no slide: Q1 Q0' + Q2 X (fatores separados por espaço)."""
    from .expr import Var, Const, Not, And, Or, Xor, como_expr
    e = como_expr(e)

    def rec(n, pai):
        if isinstance(n, Var):
            return nomes.get(n.nome, n.nome)
        if isinstance(n, Const):
            return str(n.valor)
        if isinstance(n, Not):
            x = n.filhos[0] if n.filhos else n.x
            return rec(x, "not") + "'" if isinstance(x, Var) else "(" + rec(x, None) + ")'"
        if isinstance(n, And):
            t = " ".join(rec(f, "and") for f in n.filhos)
            return t
        if isinstance(n, Or):
            t = " + ".join(rec(f, "or") for f in n.filhos)
            return "(" + t + ")" if pai in ("and", "not", "xor") else t
        if isinstance(n, Xor):
            t = " ⊕ ".join(rec(f, "xor") for f in n.filhos)
            return "(" + t + ")" if pai in ("and", "not") else t
        return str(n)
    return rec(e, None)


def renomear_expr(e, nomes: dict):
    """A mesma expressão com as variáveis renomeadas para os nomes da aula (para desenhar mapas e circuitos)."""
    from .expr import Var, Const, Not, como_expr, _refazer
    e = como_expr(e)
    if isinstance(e, Var):
        return Var(nomes.get(e.nome, e.nome))
    if isinstance(e, Const):
        return e
    if isinstance(e, Not):
        return Not(renomear_expr(e.x, nomes))
    return _refazer(e, [renomear_expr(f, nomes) for f in e.filhos])


def traduzir_resposta(texto: str, nomes: dict) -> str:
    """Texto do aluno com os nomes da aula (Q1 Q0' + U) -> letras internas (A B' + U), varrendo por nome
    inteiro (o mais longo primeiro; 'Q1' não casa dentro de 'Q10')."""
    inv = sorted(((v, k) for k, v in nomes.items()), key=lambda x: -len(x[0]))
    out, i, t = [], 0, str(texto)
    while i < len(t):
        for nome, letra in inv:
            if t.startswith(nome, i) and not (nome[-1].isdigit() and i + len(nome) < len(t)
                                              and t[i + len(nome)].isdigit()):
                out.append(letra)
                i += len(nome)
                break
        else:
            out.append(t[i])
            i += 1
    return "".join(out)


def nomes_ff_internos(texto: str, nomes: dict, internos) -> str:
    """'D1' (nome da aula de uma entrada de flip-flop) -> 'DA' (interno); aceita também o interno."""
    t = str(texto).strip().upper().replace(" ", "")
    for nm in internos:
        if t in (nm.upper(), nome_ff(nm, nomes).upper()):
            return nm
    return t


def conferir_equacao(resposta: str, variaveis, mintermos, irrelevantes, nomes: dict, nome: str = "a equação",
                     mostrar: bool = True):
    """'Confira' de uma equação digitada com os nomes da aula: mesma função (fora dos X)? É mínima?
    Diz a primeira linha (com os nomes da aula) em que a resposta erra."""
    from .numeros import veredito, resposta_vazia
    from .expr import parse, avaliar, literais
    if resposta_vazia(resposta, mostrar):
        return None
    try:
        r = parse(traduzir_resposta(resposta.split("=")[-1], nomes))
    except Exception:
        return veredito(False, f"Não consegui ler '{resposta}'. Escreva com os nomes da aula, por exemplo "
                               f"Q1 Q0' + {nomes.get(variaveis[-1], variaveis[-1])}.", mostrar)
    vs = list(variaveis)
    n = len(vs)
    m, x = set(mintermos), set(irrelevantes)
    erradas = []
    for i in range(2 ** n):
        if i in x:
            continue
        val = {v: (i >> (n - 1 - k)) & 1 for k, v in enumerate(vs)}
        try:
            z = avaliar(r, val)
        except KeyError as e:
            return veredito(False, f"A resposta usa um nome que não existe aqui ({e}). Os nomes são "
                                   f"{', '.join(nomes.get(v, v) for v in vs)}.", mostrar)
        if z != int(i in m):
            erradas.append((i, val, z))
    if erradas:
        i, val, z = erradas[0]
        linha = ", ".join(f"{nomes.get(v, v)} = {b}" for v, b in val.items())
        return veredito(False, f"{nome}: a sua resposta erra em {_n(len(erradas), 'linha', 'linhas')} da tabela; por exemplo, com "
                               f"{linha} ela dá {z}, e o certo é {1 - z}. Refaça o mapa olhando essa célula.", mostrar)
    minimo = _minimizar(vs, sorted(m), sorted(x))
    if literais(r) > literais(minimo):
        return veredito(True, f"{nome}: a sua resposta está CERTA (mesma função), mas não é a mínima: tem "
                              f"{literais(r)} letras; a mínima tem {literais(minimo)}: {texto_expr(minimo, nomes)}. "
                              f"Procure grupos maiores (e use os X).", mostrar)
    return veredito(True, f"{nome}: certa e mínima ({texto_expr(r, nomes)}).", mostrar)


def projetar_contador(sequencia, tipo_ff: str = "JK", n_bits: int | None = None,
                      nao_usados: str = "irrelevante") -> Conta:
    """Projeto de contador síncrono para uma sequência qualquer de estados.

    sequencia: "0,1,3,7,6,4" (decimal), "000,001,011" (binário) ou lista.
    tipo_ff:   "JK", "D", "T" ou "SR".
    nao_usados: "irrelevante" (estados fora da sequência viram X nos mapas: circuito
                menor, mas é preciso conferir para onde eles vão) ou "inicio"
                (forçados a ir para o primeiro estado da sequência: circuito seguro).

    Etapas (em extra["etapas"], cada uma uma lista de passos para explicar()):
    "flipflops", "transicao", "excitacao", "equacoes", "simulacao", "nao_usados".
    O circuito obtido é SIMULADO a partir de cada estado e tem de reproduzir a sequência."""
    tipo = tipo_ff.upper()
    if tipo not in ENTRADAS_FF:
        raise ValueError("tipo_ff: 'JK', 'D', 'T' ou 'SR'")
    seq = _lista_estados(sequencia)
    if len(seq) < 2:
        raise ValueError("a sequência precisa de pelo menos 2 estados")
    if len(set(seq)) != len(seq):
        rep = sorted({s for s in seq if seq.count(s) > 1})
        raise ValueError(f"o estado {rep[0]} aparece mais de uma vez: um contador com só os flip-flops dos bits "
                         f"de saída não pode ter dois próximos diferentes para o mesmo estado")
    if min(seq) < 0:
        raise ValueError("estados são números não negativos")
    nmin = max(1, max(seq).bit_length())
    n = n_bits or nmin
    if n < nmin:
        raise ValueError(f"o estado {max(seq)} precisa de {nmin} bits")
    vs = list(LETRAS[:n])
    fmt = lambda v: format(v, f"0{n}b")
    nomes = nomes_da_aula(vs)
    vq = [nomes[L] for L in vs]                 # Q2, Q1, Q0 (nomes da aula)
    prox = {seq[i]: seq[(i + 1) % len(seq)] for i in range(len(seq))}
    todos = list(range(2 ** n))
    livres = [s for s in todos if s not in prox]
    etapas = {}
    # 1. flip-flops
    etapas["flipflops"] = [_passo(
        "Contar os flip-flops", f"maior estado = {max(seq)}", f"{n} flip-flops: {', '.join(vq)}",
        f"Cada flip-flop guarda um bit do estado. {max(seq)} = {fmt(max(seq))} precisa de {_n(nmin, 'bit', 'bits')}; "
        f"com {n} flip-flops existem {2 ** n} estados, e a sequência usa {len(seq)}.",
        regra="quantos flip-flops",
        notar=(f"{'sobra' if len(livres) == 1 else 'sobram'} {_n(len(livres), 'estado não usado', 'estados não usados')}: {', '.join(map(str, livres))}." if livres
               else "todos os estados são usados."))]
    # 2. tabela de transição
    trans, p_tr = [], []
    for s in todos:
        if s in prox:
            nx = prox[s]
            trans.append([s, fmt(s), fmt(nx), nx])
            p_tr.append(_passo(f"Estado {s}", fmt(s), fmt(nx), f"Pela sequência pedida, depois de {s} vem {nx}.",
                               regra="tabela de transição"))
        elif isinstance(nao_usados, dict) and s in nao_usados:
            nx = int(nao_usados[s])
            if not 0 <= nx < 2 ** n:
                raise ValueError(f"o destino {nx} do estado {s} não existe com {n} bits")
            trans.append([s, fmt(s), fmt(nx), f"{nx} (escolhido)"])
            p_tr.append(_passo(f"Estado {s} (não usado)", fmt(s), fmt(nx),
                               f"Não faz parte da sequência; você escolheu mandá-lo para {nx}.",
                               regra="estados não usados"))
        elif nao_usados == "inicio":
            nx = seq[0]
            trans.append([s, fmt(s), fmt(nx), f"{nx} (forçado)"])
            p_tr.append(_passo(f"Estado {s} (não usado)", fmt(s), fmt(nx),
                               f"Não faz parte da sequência; decidimos mandá-lo para o início ({seq[0]}), para o "
                               f"contador nunca ficar preso fora da contagem.", regra="estados não usados"))
        else:
            trans.append([s, fmt(s), "X" * n, "X"])
            p_tr.append(_passo(f"Estado {s} (não usado)", fmt(s), "X" * n,
                               "Não faz parte da sequência: o próximo estado fica irrelevante (X), o que dá mais "
                               "liberdade aos mapas. Depois conferimos para onde ele vai de verdade.",
                               regra="estados não usados"))
    etapas["transicao"] = p_tr
    # 3. tabela de excitação
    entradas = [(L, e) for L in vs for e in ENTRADAS_FF[tipo]]
    nomes_ent = [f"{e}{L}" for L, e in entradas]
    exc, p_ex = [], []
    col = {nm: {} for nm in nomes_ent}
    for linha in trans:
        s = linha[0]
        if linha[2] == "X" * n:
            for nm in nomes_ent:
                col[nm][s] = "X"
            exc.append([s, fmt(s), "X" * n] + ["X"] * len(nomes_ent))
            continue
        nx = int(linha[2], 2)
        vals, desc = [], []
        for i, L in enumerate(vs):
            q, q1 = int(fmt(s)[i]), int(fmt(nx)[i])
            ex = EXCITACAO[tipo][(q, q1)]
            for e in ENTRADAS_FF[tipo]:
                col[f"{e}{L}"][s] = ex[e]
                vals.append(ex[e])
            desc.append(f"{nomes[L]}: {q}→{q1} pede " + ", ".join(f"{nome_ff(e + L, nomes)}={ex[e]}"
                                                                for e in ENTRADAS_FF[tipo]))
        exc.append([s, fmt(s), fmt(nx)] + vals)
        p_ex.append(_passo(f"Linha do estado {s}", f"{fmt(s)} → {fmt(nx)}", "; ".join(desc),
                           f"Para cada flip-flop, olhamos a mudança do seu bit (Q → Q+) e consultamos a tabela de "
                           f"excitação do {tipo}.", regra="tabela de excitação"))
    etapas["excitacao"] = p_ex
    # 4. mapas e equações
    eqs, mapas, p_eq = {}, {}, []
    for nm in nomes_ent:
        m = [s for s in todos if col[nm][s] == 1]
        x = [s for s in todos if col[nm][s] == "X"]
        e = _minimizar(vs, m, x)
        eqs[nm] = e
        mapas[nm] = (m, x)
        p_eq.append(_passo(f"Mapa de {nome_ff(nm, nomes)}", f"Σm({', '.join(map(str, m)) or '-'})"
                           + (f" + X({', '.join(map(str, x))})" if x else ""),
                           f"{nome_ff(nm, nomes)} = {texto_expr(e, nomes)}",
                           "No mapa de Karnaugh de cada entrada, os 1s são os mintermos e os X (da tabela de "
                           "excitação e dos estados não usados) podem entrar nos grupos se ajudarem.",
                           regra="mapa de Karnaugh"))
    etapas["equacoes"] = p_eq
    # 5. simulação do circuito obtido
    def passo_circuito(s):
        bits = fmt(s)
        val = {L: int(b) for L, b in zip(vs, bits)}
        ent = {nm: _avaliar(eqs[nm], val) for nm in nomes_ent}
        nb, proib = "", False
        for i, L in enumerate(vs):
            q1 = proximo_estado(tipo, int(bits[i]), **{e: ent[f"{e}{L}"] for e in ENTRADAS_FF[tipo]})
            if q1 is None:
                proib, q1 = True, int(bits[i])
            nb += str(q1)
        return int(nb, 2), ent, proib
    sim, p_si = [], []
    for s in seq:
        nx, ent, proib = passo_circuito(s)
        assert not proib, f"S=R=1 no estado {s}"
        assert nx == prox[s], f"o circuito projetado vai de {s} para {nx}, mas a sequência pede {prox[s]}"
        sim.append([s, fmt(s), " ".join(f"{nome_ff(k, nomes)}={v}" for k, v in ent.items()), fmt(nx), nx])
        p_si.append(_passo(f"Do estado {s}", fmt(s), f"{fmt(nx)} = {nx}",
                           "Calculamos as entradas pelas equações e aplicamos a tabela característica de cada "
                           f"flip-flop: {', '.join(f'{nome_ff(k, nomes)}={v}' for k, v in ent.items())}. "
                           f"Confere com a sequência.",
                           regra="tabela característica"))
    etapas["simulacao"] = p_si
    # 6. estados não usados
    destino, p_nu, trava = {}, [], []
    for u in livres:
        cam, s = [u], u
        while s not in prox and len(cam) <= 2 ** n:
            s, _, proib = passo_circuito(s)
            if proib:
                cam.append("S=R=1!")
                break
            if s in cam:
                cam.append(s)
                break
            cam.append(s)
        destino[u] = passo_circuito(u)[0]
        entra = cam[-1] in prox if isinstance(cam[-1], int) else False
        if not entra:
            trava.append(u)
        p_nu.append(_passo(f"Estado não usado {u}", fmt(u), " → ".join(map(str, cam)),
                           (f"Entra na sequência depois de {_n(len(cam) - 1, 'pulso', 'pulsos')}: o contador se recupera sozinho."
                            if entra else "NÃO entra na sequência: o contador fica preso num laço fora da contagem "
                            "(travamento). Corrija mandando esse estado para o início (nao_usados='inicio')."),
                           regra="auto-inicialização" if entra else "travamento"))
    if not livres:
        p_nu.append(_passo("Estados não usados", "-", "nenhum", "Todos os estados fazem parte da sequência."))
    etapas["nao_usados"] = p_nu
    # formas de onda a partir do primeiro estado
    estados = [seq[0]]
    for _ in range(len(seq) + 1):
        estados.append(passo_circuito(estados[-1])[0])
    assert estados[:len(seq) + 1] == seq + [seq[0]]
    bits_est = [[int(b) for b in fmt(s)] for s in estados]
    sinais, marcas = _ondas_por_pulso(bits_est, vq)
    passos = sum(etapas.values(), [])
    return Conta(eqs, passos, trans, ["estado", "atual", "próximo", "(decimal)"],
                 {"n": n, "variaveis": vs, "tipo": tipo, "sequencia": seq, "transicao": trans,
                  "nomes": nomes, "nomes_estado": vq, "entradas_aula": [nome_ff(e, nomes) for e in nomes_ent],
                  "eq_texto": {nome_ff(k, nomes): texto_expr(v, nomes) for k, v in eqs.items()},
                  "excitacao": exc, "cab_excitacao": ["estado", "atual", "próximo"] + nomes_ent,
                  "mapas": mapas, "entradas": nomes_ent, "simulacao": sim, "nao_usados": livres,
                  "destino_nao_usados": destino, "trava": trava, "etapas": etapas,
                  "estados_simulados": estados, "sinais": sinais, "marcas": marcas,
                  "custo": _custo(eqs)})


def _custo(eqs):
    """(número de entradas não constantes, total de literais) das equações."""
    from .expr import literais, Const
    ativos = sum(1 for e in eqs.values() if not isinstance(e, Const))
    return ativos, sum(literais(e) for e in eqs.values())


def simular_contador(eqs: dict, tipo_ff: str, n: int, inicio: int = 0, pulsos: int = 8):
    """Simula o contador descrito pelas equações (dict 'JA' -> expressão) e devolve
    a lista de estados. Aceita expressões em texto (o aluno pode digitar as suas)."""
    from .expr import como_expr
    tipo = tipo_ff.upper()
    vs = list(LETRAS[:n])
    eqs = {k: como_expr(v) for k, v in eqs.items()}
    s, out = inicio, [inicio]
    for _ in range(pulsos):
        bits = format(s, f"0{n}b")
        val = {L: int(b) for L, b in zip(vs, bits)}
        nb = ""
        for i, L in enumerate(vs):
            e = {x: _avaliar(eqs[f"{x}{L}"], val) for x in ENTRADAS_FF[tipo]}
            q1 = proximo_estado(tipo, int(bits[i]), **e)
            nb += str(int(bits[i]) if q1 is None else q1)
        s = int(nb, 2)
        out.append(s)
    return out


# ============================================================ máquinas de estados


class MaquinaEstados:
    """Máquina de estados finita com UMA entrada binária X (ou nenhuma) e UMA saída Z.

    tipo = "moore": a saída depende só do estado:      saidas = {estado: z}
    tipo = "mealy": a saída depende do estado e de X:  saidas = {(estado, x): z}
    transicoes = {(estado, x): próximo}  (x = None se a máquina não tem entrada)."""

    def __init__(self, tipo, estados, transicoes, saidas, inicial=None, descricao="", rotulos=None):
        self.tipo = tipo.lower()
        if self.tipo not in ("moore", "mealy"):
            raise ValueError("tipo deve ser 'moore' ou 'mealy'")
        self.estados = list(estados)
        self.transicoes = dict(transicoes)
        self.saidas = dict(saidas)
        self.inicial = inicial if inicial is not None else self.estados[0]
        self.descricao = descricao
        self.rotulos = rotulos or {}
        self.tem_entrada = any(x is not None for (_, x) in self.transicoes)
        self.xs = (0, 1) if self.tem_entrada else (None,)
        for s in self.estados:
            for x in self.xs:
                if (s, x) not in self.transicoes:
                    raise ValueError(f"falta a transição do estado {s} com X={x}")
                if self.tipo == "mealy" and (s, x) not in self.saidas:
                    raise ValueError(f"falta a saída do estado {s} com X={x}")
            if self.tipo == "moore" and s not in self.saidas:
                raise ValueError(f"falta a saída do estado {s}")

    # ---------------------------------------------------------------- tabela
    def saida(self, s, x=None):
        return self.saidas[s] if self.tipo == "moore" else self.saidas[(s, x)]

    def tabela(self):
        """Linhas da tabela de estados: estado, próximo (X=0, X=1) e saída(s)."""
        linhas = []
        for s in self.estados:
            if not self.tem_entrada:
                linhas.append([s, self.transicoes[(s, None)], self.saidas[s]])
            elif self.tipo == "moore":
                linhas.append([s, self.transicoes[(s, 0)], self.transicoes[(s, 1)], self.saidas[s]])
            else:
                linhas.append([s, self.transicoes[(s, 0)], self.transicoes[(s, 1)],
                               self.saidas[(s, 0)], self.saidas[(s, 1)]])
        return linhas

    def cabecalho(self):
        if not self.tem_entrada:
            return ["estado", "próximo", "Z"]
        if self.tipo == "moore":
            return ["estado", "próximo (X=0)", "próximo (X=1)", "Z"]
        return ["estado", "próximo (X=0)", "próximo (X=1)", "Z (X=0)", "Z (X=1)"]

    # ------------------------------------------------------------- simulação
    def simular(self, entradas=None, pulsos=None):
        """Simulação pela tabela (sem circuito). Uma linha por pulso de relógio:
        {"t", "estado", "x", "z", "proximo"}. Moore: z = saída do estado atual;
        Mealy: z = saída da transição (estado atual, x)."""
        xs = onda(entradas) if entradas is not None else [None] * (pulsos or len(self.estados))
        s, out = self.inicial, []
        for t, x in enumerate(xs):
            nx = self.transicoes[(s, x)]
            out.append({"t": t, "estado": s, "x": x, "z": self.saida(s, x), "proximo": nx})
            s = nx
        return out

    # ---------------------------------------------------------------- projeto
    def projetar(self, tipo_ff: str = "D", codigos: dict | None = None) -> Conta:
        """Codifica os estados (binário na ordem da lista, ou `codigos` = {estado: inteiro}),
        monta as tabelas de próximo estado e de saída, minimiza as equações e confere o
        circuito simulando todas as combinações de estado e entrada."""
        tipo = tipo_ff.upper()
        k = max(1, (len(self.estados) - 1).bit_length())
        cod = dict(codigos) if codigos else {s: i for i, s in enumerate(self.estados)}
        if len(set(cod.values())) != len(self.estados):
            raise ValueError("dois estados com o mesmo código")
        k = max(k, max(cod.values()).bit_length())
        vs = list(LETRAS[:k])
        nomes = nomes_da_aula(vs, {"X": "X"})
        vq = [nomes[L] for L in vs]
        fmt = lambda v: format(v, f"0{k}b")
        livres = [c for c in range(2 ** k) if c not in cod.values()]
        etapas = {}
        etapas["codificacao"] = [_passo(
            "Codificar os estados", ", ".join(map(str, self.estados)),
            ", ".join(f"{s}={fmt(cod[s])}" for s in self.estados),
            f"{len(self.estados)} estados precisam de {_n(k, 'flip-flop', 'flip-flops')} ({', '.join(vq)}), pois 2^{k} = {2 ** k} "
            f"≥ {len(self.estados)}. Cada estado recebe um código binário.", regra="codificação",
            notar=(f"os códigos {', '.join(fmt(c) for c in livres)} não são usados e viram irrelevantes (X)."
                   if livres else "todos os códigos são usados."))]
        # variáveis dos mapas: bits do estado (+ X)
        mv = vs + (["X"] if self.tem_entrada else [])
        nv = len(mv)
        idx = lambda c, x: (c << 1 | x) if self.tem_entrada else c
        ent_ff = [f"{e}{L}" for L in vs for e in ENTRADAS_FF[tipo]]
        col = {nm: {} for nm in ent_ff + ["Z"]}
        linhas, p_tab = [], []
        inv = {c: s for s, c in cod.items()}
        for c in range(2 ** k):
            for x in self.xs:
                i = idx(c, x or 0)
                if c in livres:
                    for nm in col:
                        col[nm][i] = "X"
                    continue
                s = inv[c]
                nx = self.transicoes[(s, x)]
                c1 = cod[nx]
                z = self.saida(s, x)
                col["Z"][i] = z
                vals = []
                for j, L in enumerate(vs):
                    ex = EXCITACAO[tipo][(int(fmt(c)[j]), int(fmt(c1)[j]))]
                    for e in ENTRADAS_FF[tipo]:
                        col[f"{e}{L}"][i] = ex[e]
                        vals.append(ex[e])
                linhas.append([s, fmt(c)] + ([x] if self.tem_entrada else []) + [nx, fmt(c1)] + vals + [z])
                p_tab.append(_passo(
                    f"{s} ({fmt(c)})" + (f" com X={x}" if self.tem_entrada else ""), fmt(c), f"{fmt(c1)} ({nx}), Z={z}",
                    f"Pela tabela de estados, {s}" + (f" com X={x}" if self.tem_entrada else "") +
                    f" vai para {nx}; as entradas dos flip-flops saem da tabela de excitação do {tipo}: "
                    + ", ".join(f"{nome_ff(a, nomes)}={b}" for a, b in zip(ent_ff, vals)) + ".",
                    regra="tabela de transição"))
        etapas["tabela"] = p_tab
        eqs, mapas, p_eq = {}, {}, []
        for nm in ent_ff + ["Z"]:
            if nm == "Z" and self.tipo == "moore" and self.tem_entrada:
                # a saída de Moore não depende de X: mapa só com os bits do estado
                m = [c for c in range(2 ** k) if c not in livres and col["Z"][idx(c, 0)] == 1]
                x = livres
                e = _minimizar(vs, m, x)
                mapas[nm] = (m, x, vs)
            else:
                m = [i for i in range(2 ** nv) if col[nm].get(i) == 1]
                x = [i for i in range(2 ** nv) if col[nm].get(i) == "X"]
                e = _minimizar(mv, m, x)
                mapas[nm] = (m, x, mv)
            eqs[nm] = e
            porque = ("Lógica de próximo estado: mapa de Karnaugh da entrada do flip-flop." if nm != "Z" else
                      ("Lógica de saída de Moore: depende só do estado (dos bits " + ", ".join(vq) + ")."
                       if self.tipo == "moore" else "Lógica de saída de Mealy: depende do estado e da entrada X."))
            p_eq.append(_passo(f"Equação de {nome_ff(nm, nomes)}", f"Σm({', '.join(map(str, m)) or '-'})"
                               + (f" + X({', '.join(map(str, x))})" if x else ""),
                               f"{nome_ff(nm, nomes)} = {texto_expr(e, nomes)}", porque,
                               regra="mapa de Karnaugh"))
        etapas["equacoes"] = p_eq
        # conferência: o circuito reproduz a máquina em todas as combinações
        def circuito(c, x):
            val = {L: int(b) for L, b in zip(vs, fmt(c))}
            if self.tem_entrada:
                val["X"] = x
            nb = ""
            for j, L in enumerate(vs):
                e = {a: _avaliar(eqs[f"{a}{L}"], val) for a in ENTRADAS_FF[tipo]}
                q1 = proximo_estado(tipo, int(fmt(c)[j]), **e)
                nb += str(int(fmt(c)[j]) if q1 is None else q1)
            return int(nb, 2), _avaliar(eqs["Z"], val)
        p_si = []
        for s in self.estados:
            for x in self.xs:
                c1, z = circuito(cod[s], x)
                assert c1 == cod[self.transicoes[(s, x)]] and z == self.saida(s, x), \
                    f"circuito diverge da tabela em {s}, X={x}"
        p_si.append(_passo("Conferir o circuito", f"{len(self.estados) * len(self.xs)} combinações de estado e entrada",
                           "todas conferem com a tabela de estados",
                           "Simulamos as equações a partir de cada estado (e cada valor de X) e comparamos "
                           "com a tabela de estados.", regra="conferir antes de montar"))
        p_nu = []
        for c in livres:
            dest = {x: circuito(c, x)[0] for x in self.xs}
            txt = ", ".join((f"X={x} → " if self.tem_entrada else "→ ") +
                            (f"{inv[d]} ({fmt(d)})" if d in inv else f"{fmt(d)} (não usado)") for x, d in dest.items())
            p_nu.append(_passo(f"Código não usado {fmt(c)}", fmt(c), txt,
                               "Se o circuito ligar nesse código (ruído, energização), é para lá que ele vai.",
                               regra="estados não usados"))
        etapas["simulacao"] = p_si + p_nu
        cab = ["estado", "código"] + (["X"] if self.tem_entrada else []) + ["próximo", "código+"] + \
            [nome_ff(a, nomes) for a in ent_ff] + ["Z"]
        return Conta(eqs, sum(etapas.values(), []), linhas, cab,
                     {"codigos": cod, "variaveis": vs, "variaveis_mapa": mv, "mapas": mapas, "etapas": etapas,
                      "nomes": nomes, "nomes_estado": vq, "saidas": ["Z"],
                      "eq_texto": {nome_ff(a, nomes): texto_expr(v, nomes) for a, v in eqs.items()},
                      "circuito": circuito, "tipo_ff": tipo, "livres": livres, "custo": _custo(eqs)})

    def simular_circuito(self, projeto: Conta, entradas=None, pulsos=None):
        """Simula o CIRCUITO projetado (equações) e confere com a simulação pela tabela."""
        cod, circ = projeto.extra["codigos"], projeto.extra["circuito"]
        inv = {c: s for s, c in cod.items()}
        xs = onda(entradas) if entradas is not None else [None] * (pulsos or len(self.estados))
        c, out = cod[self.inicial], []
        for t, x in enumerate(xs):
            c1, z = circ(c, x if x is not None else 0)
            out.append({"t": t, "estado": inv[c], "x": x, "z": z, "proximo": inv[c1]})
            c = c1
        ref = self.simular(entradas, pulsos)
        assert [(o["estado"], o["z"]) for o in out] == [(o["estado"], o["z"]) for o in ref]
        return out

    # ---------------------------------------------------------------- desenho
    def desenhar(self, ax=None, posicoes=None, titulo=None, atual=None, aresta=None, cores_estados=None,
                 compacto=False):
        """Diagrama de estados (matplotlib). Moore: 'estado/Z' no círculo e X na seta.
        Mealy: 'X/Z' na seta. Estados em linha (bom para detectores) ou em círculo."""
        import math
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, FancyArrowPatch
        n = len(self.estados)
        if posicoes is None:
            if n <= 6:
                posicoes = {s: (2.2 * i, 0.0) for i, s in enumerate(self.estados)}
            else:
                R = 0.55 * n
                posicoes = {s: (R * math.cos(math.pi / 2 - 2 * math.pi * i / n),
                                R * math.sin(math.pi / 2 - 2 * math.pi * i / n)) for i, s in enumerate(self.estados)}
        if ax is None:
            xs_ = [p[0] for p in posicoes.values()]
            ys_ = [p[1] for p in posicoes.values()]
            w = max(xs_) - min(xs_) + 2.5
            h = max(ys_) - min(ys_) + 3.5
            _, ax = plt.subplots(figsize=(min(12, 1.0 * w + 1), min(8, 0.9 * h + 1)))
        from .numeros import PALETA
        r = 0.42
        for s, (x, y) in posicoes.items():
            fc = (cores_estados or {}).get(s, "#eef4fb")
            if s == atual:
                fc = PALETA["mudou"]
            ax.add_patch(Circle((x, y), r, fc=fc, ec="#1f4e79", lw=2.6 if s == atual else 1.6))
            if s == self.inicial:
                ax.annotate("", xy=(x - r, y), xytext=(x - r - 0.6, y),
                            arrowprops=dict(arrowstyle="-|>", color="#1f4e79", lw=1.4))
            txt = str(self.rotulos.get(s, s))
            zt = str(self.saidas[s]) if self.tipo == "moore" else ""
            if zt != "" and len(zt) <= 3:
                txt += f"\n{zt}"
            elif zt:   # saída longa (ex.: AV=verde LAT=vermelho): embaixo do círculo
                ax.text(x, y - r - 0.12, zt.replace(" ", "\n"), ha="center", va="top", fontsize=6.5,
                        color="#1f4e79")
            larg = max(len(l) for l in txt.split("\n"))
            fs = (8 if compacto else 10) if larg <= 4 else (6 if compacto else 7) if larg <= 8 else 5.5
            ax.text(x, y, txt, ha="center", va="center", fontsize=fs, fontweight="bold")
        # agrupa rótulos por par (origem, destino)
        arestas = {}
        quente = None
        if aresta is not None and aresta in self.transicoes:
            quente = (aresta[0], self.transicoes[aresta])
        for (s, x), d in self.transicoes.items():
            lab = "" if x is None else str(x)
            if self.tipo == "mealy":
                lab = f"{x}/{self.saidas[(s, x)]}" if x is not None else f"/{self.saidas[(s, x)]}"
            arestas.setdefault((s, d), []).append(lab)
        ordem = {s: i for i, s in enumerate(self.estados)}
        linha = all(abs(p[1]) < 1e-9 for p in posicoes.values())
        prof = 0.0
        for (s, d), labs in arestas.items():
            lab = ", ".join(l for l in labs if l)
            (x1, y1), (x2, y2) = posicoes[s], posicoes[d]
            cor_a, lw_a = (PALETA["mudou"], 2.8) if quente == (s, d) else ("#444444", 1.2)
            if s == d:
                ax.add_patch(FancyArrowPatch((x1 - 0.25, y1 + r * 0.9), (x1 + 0.25, y1 + r * 0.9),
                                             connectionstyle="arc3,rad=-1.6", arrowstyle="-|>",
                                             mutation_scale=12, color=cor_a, lw=lw_a))
                ax.text(x1, y1 + r + 0.62, lab, ha="center", va="bottom", fontsize=9, color="#b00020")
                continue
            dist = abs(ordem[d] - ordem[s])
            volta = (d, s) in arestas
            if linha:
                rad = 0.0 if (dist == 1 and not volta) else (0.25 if dist == 1 else 0.18 + 0.12 * dist)
            else:
                rad = 0.2 if volta else 0.08
            ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={-rad}",
                                         arrowstyle="-|>", mutation_scale=13, color=cor_a, lw=lw_a,
                                         shrinkA=r * 72 * 0.55, shrinkB=r * 72 * 0.55))
            # posição do rótulo: ponto médio deslocado na direção da curvatura
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            dx, dy = x2 - x1, y2 - y1
            L = math.hypot(dx, dy) or 1
            nx_, ny_ = -dy / L, dx / L
            off = rad * L / 2 + (0.18 if rad else 0.16)
            prof = max(prof, off + 0.35)
            ax.text(mx + nx_ * off, my + ny_ * off, lab, ha="center", va="center", fontsize=9, color="#b00020",
                    bbox=dict(fc="white", ec="none", pad=0.5))
        xs_ = [p[0] for p in posicoes.values()]
        ys_ = [p[1] for p in posicoes.values()]
        ax.set_xlim(min(xs_) - 1.3, max(xs_) + 0.9)
        ax.set_ylim(min(ys_) - max(1.0, prof), max(ys_) + max(1.5, prof))
        ax.set_aspect("equal")
        ax.axis("off")
        if hasattr(self, "nomes_ent"):
            leg = (f"{'Moore' if self.tipo == 'moore' else 'Mealy'}: na seta, a condição das entradas "
                   f"({', '.join(self.nomes_ent)})" + ("; embaixo do estado, as saídas" if self.tipo == "moore" else ""))
        else:
            leg = ("Moore: dentro do círculo, estado e saída Z; na seta, a entrada X" if self.tipo == "moore"
                   else "Mealy: na seta, entrada X / saída Z")
        ax.set_title(titulo or leg, fontsize=9 if compacto else 10)
        return ax


# =========================================================== detector e gerador


def _sufixo_prefixo(s: str, padrao: str, limite: int) -> int:
    """Maior L <= limite tal que os L últimos símbolos de s são os L primeiros do padrão."""
    for L in range(min(limite, len(s)), 0, -1):
        if s[-L:] == padrao[:L]:
            return L
    return 0


def ocorrencias(cadeia, padrao: str, sobreposicao: bool = True) -> list:
    """Índices (do último bit) onde o padrão termina na cadeia, por busca direta."""
    c = "".join(map(str, onda(cadeia)))
    p = str(padrao)
    fins, prox_ini = [], 0
    for i in range(len(p) - 1, len(c)):
        ini = i - len(p) + 1
        if c[ini:i + 1] == p and (sobreposicao or ini >= prox_ini):
            fins.append(i)
            prox_ini = i + 1
    return fins


def detector_sequencia(padrao: str, tipo: str = "moore", sobreposicao: bool = True):
    """Constrói a máquina que detecta `padrao` (ex.: "1011") numa entrada serial X.

    Estado S_i = "os últimos i bits recebidos são os i primeiros do padrão".
    Com bit certo, avança para S_{i+1}; com bit errado, volta para o MAIOR começo do
    padrão que ainda casa com o final do que chegou (não necessariamente S0).
    Moore: S_k (padrão completo) tem Z=1, e a detecção aparece logo depois da borda que lê o último bit.
    Mealy: Z=1 na transição que completa o padrão, no mesmo pulso do último bit.
    Sem sobreposição, depois de detectar recomeça do zero.
    Devolve (maquina, passos)."""
    p = "".join(str(b) for b in onda(padrao))
    k = len(p)
    if k < 1:
        raise ValueError("o padrão precisa de pelo menos 1 bit")
    tipo = tipo.lower()
    nomes = [f"S{i}" for i in range(k + 1 if tipo == "moore" else k)]
    trans, saidas, passos = {}, {}, []
    for i in range(len(nomes)):
        recebido = p[:i]
        for b in "01":
            if tipo == "moore" and i == k:
                base = recebido + b if sobreposicao else b
                j = _sufixo_prefixo(base, p, k)
                if sobreposicao:
                    porque = (f"Padrão completo; chegou {b}. Com sobreposição, os bits finais '{base}' ainda podem "
                              f"ser começo de outro '{p}': o maior começo que casa tem {_n(j, 'bit', 'bits')}.")
                else:
                    porque = f"Padrão completo; sem sobreposição recomeçamos do zero com o bit {b}."
            else:
                s = recebido + b
                if s == p and tipo == "moore":
                    j = k
                    porque = (f"Chegou o último bit: '{s}' é o padrão completo. Vamos para S{k}, o estado cuja "
                              f"saída é Z=1 (na máquina de Moore a saída é do estado, então Z sobe logo depois desta borda).")
                elif s == p:   # Mealy completando
                    if sobreposicao:
                        j = _sufixo_prefixo(p, p, k - 1)
                        porque = (f"Completou '{p}': Z=1 nesta transição. Com sobreposição, o final de '{p}' "
                                  f"que ainda é começo do padrão tem {_n(j, 'bit', 'bits')}.")
                    else:
                        j = 0
                        porque = f"Completou '{p}': Z=1; sem sobreposição, recomeçamos do zero."
                else:
                    j = _sufixo_prefixo(s, p, k)
                    if j == i + 1:
                        porque = f"Esperávamos {p[i]} e chegou {b}: o padrão avança ('{s}')."
                    else:
                        porque = (f"Esperávamos {p[i]} e chegou {b}: '{s}' não continua o padrão. O maior final de "
                                  f"'{s}' que é começo de '{p}' tem {_n(j, 'bit', 'bits')} ('{p[:j]}'), então vamos para S{j}.")
            if tipo == "mealy" and j >= k:
                j = _sufixo_prefixo(p, p, k - 1)
            trans[(nomes[i], int(b))] = f"S{j}"
            if tipo == "mealy":
                saidas[(nomes[i], int(b))] = int(recebido + b == p)
            passos.append(_passo(f"De S{i} ('{recebido}') com X={b}", f"S{i}", f"S{j}" +
                                 (f", Z={saidas[(nomes[i], int(b))]}" if tipo == "mealy" else ""), porque,
                                 regra="sobreposição" if (i == k or recebido + b == p) else "detector de sequência"))
        if tipo == "moore":
            saidas[nomes[i]] = int(i == k)
    m = MaquinaEstados(tipo, nomes, trans, saidas, "S0",
                       descricao=f"detector de '{p}' ({tipo}, {'com' if sobreposicao else 'sem'} sobreposição)")
    # conferência contra a busca direta, em todas as cadeias de até 10 bits
    from itertools import product
    for L in range(1, 11):
        for bits in product("01", repeat=L):
            cad = "".join(bits)
            _confere_detector(m, cad, p, tipo, sobreposicao)
    return m, passos


def detector_ingenuo(padrao: str, tipo: str = "moore"):
    """O erro comum da aula 24: o detector com sobreposição desenhado mandando para S0 TODO bit que não avança
    (em vez de ir para o maior começo do padrão que ainda casa). Serve só para mostrar o erro: perde ocorrências."""
    certa, _ = detector_sequencia(padrao, tipo, True)
    p = "".join(str(b) for b in onda(padrao))
    trans = {}
    for (s, x), dest in certa.transicoes.items():
        i = int(s[1:])
        avanca = i < len(p) and x == int(p[i])
        trans[(s, x)] = dest if avanca else "S0"
    return MaquinaEstados(certa.tipo, certa.estados, trans, certa.saidas, "S0",
                          descricao=f"detector de '{p}' com todo bit que não avança voltando a S0 (erro comum)")


def _confere_detector(m, cadeia, p, tipo, sobreposicao):
    sim = m.simular(cadeia)
    fins = set(ocorrencias(cadeia, p, sobreposicao))
    if tipo == "mealy":
        assert [o["z"] for o in sim] == [int(i in fins) for i in range(len(cadeia))], cadeia
    else:
        # Moore: a detecção do bit i aparece no estado seguinte (pulso i+1)
        zs = [o["z"] for o in sim][1:] + [m.saidas[sim[-1]["proximo"]]]
        assert zs == [int(i in fins) for i in range(len(cadeia))], cadeia


def gerador_sequencia(padrao: str):
    """Máquina de Moore sem entrada que repete `padrao` (ex.: "1101") na saída Z:
    um estado por bit, G0 → G1 → ... → G0, e Z = o bit daquela posição."""
    p = "".join(str(b) for b in onda(padrao))
    nomes = [f"G{i}" for i in range(len(p))]
    trans = {(nomes[i], None): nomes[(i + 1) % len(p)] for i in range(len(p))}
    saidas = {nomes[i]: int(p[i]) for i in range(len(p))}
    m = MaquinaEstados("moore", nomes, trans, saidas, "G0", descricao=f"gerador de '{p}'")
    passos = [_passo(f"Estado G{i}", f"posição {i} do padrão", f"Z = {p[i]}, próximo G{(i + 1) % len(p)}",
                     "Cada estado é uma posição do padrão; a saída de Moore é o bit dessa posição e o relógio "
                     "avança para a posição seguinte (a última volta para a primeira).", regra="gerador de sequência")
              for i in range(len(p))]
    sim = m.simular(pulsos=3 * len(p))
    assert "".join(str(o["z"]) for o in sim) == p * 3
    return m, passos


# ===================================================================== visual


def diagrama_causa(sinais: dict, marcas, efeito="Q", titulo: str = "", rotulos_marcas=None, ax=None):
    """Diagrama de tempo com as bordas marcadas e setas de causa e efeito: em cada borda
    em que `efeito` (ex.: "Q") muda, uma seta laranja desce das entradas até a mudança,
    e a mudança fica pintada de laranja."""
    from matplotlib.patches import FancyArrowPatch
    from .numeros import PALETA
    sinais = {k: onda(v) for k, v in sinais.items()}
    _igualar(sinais)
    ax = diagrama_tempo(sinais, marcas, titulo, ax=ax, rotulos_marcas=rotulos_marcas)
    nomes = list(sinais)
    efeitos = [efeito] if isinstance(efeito, str) else list(efeito)
    base = {nm: (len(nomes) - 1 - i) * 1.5 for i, nm in enumerate(nomes)}
    for ef in efeitos:
        if ef not in sinais:
            continue
        v = sinais[ef]
        orig = [nm for nm in nomes if nm not in efeitos and nm not in ("Q'",)]
        topo = base[orig[0]] if orig else base[ef] + 1.5
        for t in marcas:
            if 0 < t < len(v) and v[t] is not None and v[t - 1] is not None and v[t] != v[t - 1]:
                ax.plot([t, t], [base[ef], base[ef] + 1], color=PALETA["mudou"], lw=3.2, zorder=4)
                ax.add_patch(FancyArrowPatch((t + 0.12, topo + 0.1), (t + 0.12, base[ef] + 1.05),
                                             arrowstyle="-|>", mutation_scale=11, color=PALETA["mudou"],
                                             lw=1.1, alpha=0.75, zorder=4))
    ax.text(0, -0.9, "linhas tracejadas = bordas ativas (numeradas); laranja = mudança causada pela borda",
            fontsize=8, color="#555555")
    ax.set_ylim(-1.1, ax.get_ylim()[1])
    return ax


def desenhar_conferencia_onda(resposta, gabarito, nome="Q", marcas=None, titulo=""):
    """A sua onda e a certa, uma sobre a outra; os instantes em que diferem ficam em laranja hachurado
    e a primeira borda em que a diferença aparece fica marcada."""
    import matplotlib.pyplot as plt
    from .numeros import PALETA
    r, g = onda(resposta)[:len(gabarito)], list(gabarito)
    r += [None] * (len(g) - len(r))
    ax = diagrama_tempo({f"{nome} (a sua)": r, f"{nome} (certa)": g}, marcas, titulo or "Confira: a sua onda × a certa")
    dif = [t for t in range(len(g)) if g[t] is not None and r[t] != g[t]]
    for t in dif:   # onde difere: faixa laranja hachurada (não depende de verde × vermelho)
        ax.axvspan(t, t + 1, facecolor=PALETA["fundo_mudou"], edgecolor=PALETA["mudou"], hatch="//", alpha=0.9,
                   lw=0, zorder=0)
    if dif and marcas:
        antes = [m for m in marcas if m <= dif[0]]
        if antes:
            ax.axvline(antes[-1], color=PALETA["mudou"], lw=2.4, ls="--")
            ax.text(antes[-1], 3.05, f"refaça a borda {marcas.index(antes[-1]) + 1}", color="#8a3d00",
                    fontsize=9, ha="center", fontweight="bold")
    return ax


def conferir_onda_visual(resposta, gabarito, nome="Q", marcas=None):
    """conferir_onda com a figura: o veredito em texto e a comparação desenhada."""
    from .numeros import resposta_vazia, mostrar_figura
    c = conferir_onda(resposta, gabarito, nome, marcas)
    if c is not None and not resposta_vazia(resposta, mostrar=False):
        try:
            onda(resposta)
            desenhar_conferencia_onda(resposta, gabarito, nome, marcas)
            mostrar_figura()
        except ValueError:
            pass
    return c


def desenhar_maquina(m: "MaquinaEstados", atual=None, aresta=None, ax=None, titulo=None, cores_estados=None):
    """Diagrama de estados com o estado `atual` pintado de laranja e a transição
    `aresta` = (estado, x) destacada."""
    return m.desenhar(ax=ax, titulo=titulo, atual=atual, aresta=aresta, cores_estados=cores_estados)


def desenhar_trajetoria(m: "MaquinaEstados", entradas=None, pulsos=None, max_quadros: int = 8):
    """Um quadro por borda do relógio (contadas a partir de 1, como na aula): o estado atual e a transição tomada
    destacados. No título: a entrada lida na borda e o estado em que a máquina entra; na Moore com entrada, o Z
    desse estado de chegada (é o Z "depois da borda" da aula); na Mealy, o Z que vale antes da borda, com o bit
    ainda no fio; sem entrada (gerador), o Z do estado de onde se sai."""
    import matplotlib.pyplot as plt
    sim = m.simular(entradas, pulsos)[:max_quadros]
    nq = len(sim)
    col = min(2, nq)
    lin = -(-nq // col)
    n = len(m.estados)
    w = 2.2 * n * 0.62 + 1 if n <= 6 else 6
    fig, axs = plt.subplots(lin, col, figsize=(min(15, col * w), lin * (3.0 if n <= 6 else 5.0)))
    axs = [axs] if nq == 1 else list(getattr(axs, "flat", axs))
    for k, o in enumerate(sim):
        x = o["x"]
        if hasattr(m, "nomes_ent"):     # máquina dada pela tabela: a condição e as saídas por nome
            tit = f"borda {k + 1}: entrada {o.get('entrada', x)} ({x}) → {o['proximo']}"
        elif x is None:                 # gerador: não há entrada; Z é a saída do estado atual
            tit = f"borda {k + 1}: Z={o['z']} → {o['proximo']}"
        elif m.tipo == "moore":         # o aviso da Moore é o Z do estado em que ela entra nesta borda
            tit = f"borda {k + 1}: X={x} → {o['proximo']} (Z={m.saidas[o['proximo']]})"
        else:
            tit = f"borda {k + 1}: X={x}, Z={o['z']} → {o['proximo']}"
        m.desenhar(ax=axs[k], titulo=tit, atual=o["estado"], aresta=(o["estado"], x), compacto=True)
    for a in axs[nq:]:
        a.axis("off")
    fig.tight_layout()
    return fig


def maquina_do_contador(projeto: Conta) -> "MaquinaEstados":
    """A máquina (sem entrada) que o contador projetado realmente é: todos os 2^n estados,
    com os não usados levados para onde o circuito os manda."""
    n, seq = projeto.extra["n"], projeto.extra["sequencia"]
    eqs, tipo = projeto.resultado, projeto.extra["tipo"]
    estados = list(seq) + [s for s in range(2 ** n) if s not in seq]
    trans = {}
    for s in estados:
        trans[(s, None)] = simular_contador({k: str(v) for k, v in eqs.items()}, tipo, n, s, 1)[1]
    return MaquinaEstados("moore", estados, trans, {s: "" for s in estados}, seq[0],
                          rotulos={s: f"{s}\n{format(s, f'0{n}b')}" for s in estados})


def desenhar_contador(projeto: Conta, titulo: str = ""):
    """Diagrama de estados do contador projetado: a sequência pedida em círculo (azul) e
    os estados não usados (cinza; laranja se travam fora da contagem) com as setas reais."""
    import math
    import matplotlib.pyplot as plt
    from .numeros import PALETA
    m = maquina_do_contador(projeto)
    seq, livres, trava = projeto.extra["sequencia"], projeto.extra["nao_usados"], set(projeto.extra["trava"])
    R = max(1.6, 0.5 * len(seq))
    pos = {s: (R * math.cos(math.pi / 2 - 2 * math.pi * i / len(seq)), R * math.sin(math.pi / 2 - 2 * math.pi * i / len(seq)))
           for i, s in enumerate(seq)}
    for i, u in enumerate(livres):
        ang = math.pi / 2 - 2 * math.pi * (i + 0.5) / max(1, len(livres))
        pos[u] = ((R + 1.9) * math.cos(ang), (R + 1.9) * math.sin(ang))
    cores = {s: "#eef4fb" for s in seq}
    cores.update({u: ("#ffd8a8" if u in trava else "#eeeeee") for u in livres})
    fig, ax = plt.subplots(figsize=(7, 7))
    m.desenhar(ax=ax, posicoes=pos, titulo=titulo or "O contador projetado: sequência (azul), não usados (cinza; "
               "laranja = trava)", cores_estados=cores)
    return fig


# ====================================================== exemplo do registro


def normalizar_ff(dados: dict) -> dict:
    """Põe um exemplo de flip-flop no formato 'uma amostra por instante, com relógio':
    - "CLK" dentro de "entradas" vira o campo "clock";
    - sem relógio (FF disparado por borda), as ondas trazem UM VALOR POR BORDA: o relógio é gerado (0 e depois 1
      em cada período, borda de subida no fim do período) e cada valor é esticado por um período inteiro (a
      entrada muda longe da borda e vale durante toda ela; uma assíncrona como CLR vale o período todo).
    Devolve uma cópia, com "por_borda": True quando houve a conversão."""
    d = dict(dados)
    ent = dict(d.get("entradas", {}))
    if "CLK" in ent and not d.get("clock") and not d.get("clk"):
        d["clock"] = ent.pop("CLK")
    d["entradas"] = ent
    tu = str(d.get("tipo", "")).upper()
    if tu in ENTRADAS_FF and not d.get("clock") and not d.get("clk"):
        ondas = {k: onda(v) for k, v in ent.items()}
        n = max((len(v) for v in ondas.values()), default=0)
        if n == 0:
            raise ValueError("o flip-flop precisa das ondas das entradas")
        estica = lambda v: [x for x in (v + [v[-1]] * (n - len(v))) for _ in (0, 1)]
        d["entradas"] = {k: "".join(map(str, estica(v))) for k, v in ondas.items()}
        desce = str(d.get("borda", "subida")).lower().startswith("desc")
        d["clock"] = ("10" if desce else "01") * n
        d["borda"] = "descida" if desce else "subida"
        d["por_borda"] = True
        d.setdefault("unidade", "cada valor das entradas vale durante um período do relógio; a borda de "
                                + ("descida" if desce else "subida")
                                + " fica no fim do período (o valor já está parado quando ela chega)")
    return d


def simular_dados(dados: dict):
    """Simula o exemplo do registro (_agent/exemplos) no formato do nb12:
    {"tipo": "SR_NOR"|"SR_NAND"|"D_latch"|"SR"|"D"|"JK"|"T", "entradas": {...}}
    e os campos opcionais aceitos: "clock" (ou "clk"), "borda" ("subida"|"descida"),
    "Q0" (ou "q0"), "PRE"/"CLR" (dentro de "entradas" ou fora, ativas em 0), "cascata" (n FFs T em
    cascata, cada um com o relógio na saída do anterior: divisor por 2^n).
    Devolve (sinais, marcas, passos, titulo, efeitos)."""
    dados = normalizar_ff(dados)
    tipo = str(dados.get("tipo", "")).strip()
    ent = {k: v for k, v in dict(dados.get("entradas", {})).items()}
    q0 = int(dados.get("Q0", dados.get("q0", 0)) or 0)
    clk = dados.get("clock", dados.get("clk"))
    borda = dados.get("borda", "subida")
    pre = ent.pop("PRE", ent.pop("PRE'", dados.get("PRE", dados.get("pre"))))
    clr = ent.pop("CLR", ent.pop("CLR'", dados.get("CLR", dados.get("clr"))))
    # "ativas_em_0": quais entradas assíncronas agem com 0 (padrão: as duas). Uma que age com 1 é invertida
    # aqui, porque o simulador usa a convenção PRE'/CLR' (ativas em 0).
    ativas0 = [str(x).upper().rstrip("'") for x in dados.get("ativas_em_0", ["PRE", "CLR"])]
    if pre is not None and "PRE" not in ativas0:
        pre = [1 - b for b in onda(pre)]
    if clr is not None and "CLR" not in ativas0:
        clr = [1 - b for b in onda(clr)]
    tu = tipo.upper()
    if tu in ("SR_NOR", "SR_NAND"):
        nS, nR = ("S", "R") if tu == "SR_NOR" else ("S'", "R'")
        S = ent.get(nS, ent.get("S"))
        R = ent.get(nR, ent.get("R"))
        if S is None or R is None:
            raise ValueError(f"o latch {tipo} precisa das ondas {nS} e {nR}")
        r = latch_sr(S, R, "NOR" if tu == "SR_NOR" else "NAND", q0)
        return ({nS: onda(S), nR: onda(R), "Q": r.resultado["Q"], "Q'": r.resultado["Q'"]}, [], r.passos,
                f"Latch SR ({'NOR' if tu == 'SR_NOR' else 'NAND'})", ["Q"])
    if tu in ("D_LATCH", "LATCH_D"):
        r = latch_d(ent["D"], ent.get("EN", clk), q0)
        return ({"EN": onda(ent.get("EN", clk)), "D": onda(ent["D"]), "Q": r.resultado["Q"]}, [], r.passos,
                "Latch D", ["Q"])
    if tu in ENTRADAS_FF:
        if clk is None:
            raise ValueError("o flip-flop precisa da onda do relógio (campo 'clock')")
        nomes = ENTRADAS_FF[tu]
        e = {k: ent[k] for k in nomes if k in ent}
        r = flipflop(tu, clk, borda=borda, q0=q0, pre=pre, clr=clr, **e)
        sinais = dict(r.extra["sinais"])
        passos, efeitos = list(r.passos), ["Q"]
        eds = bordas(clk, borda)          # todas as bordas (também as em que uma assíncrona estava ativa)
        qb = [r.resultado["Q"][t] for t in eds]
        muda = [k + 1 for k, t in enumerate(eds)
                if any(len(onda(v)) > t and onda(v)[t] != onda(v)[t - 1] for v in e.values())]
        if muda:
            passos.append(_passo("Atenção: entrada mudando junto com a borda", f"{'borda' if len(muda) == 1 else 'bordas'} {', '.join(map(str, muda))}",
                                 "vale o valor de antes da borda",
                                 "Nessas bordas a entrada muda no mesmo instante em que o relógio sobe. Pela regra da "
                                 "aula, o flip-flop usa o valor que a entrada tinha logo ANTES da borda (ela precisa "
                                 "estar parada um pouco antes: tempo de preparação). Num circuito real, mudar junto "
                                 "com a borda deixa o resultado incerto; por isso as entradas devem mudar longe dela.",
                                 regra="tempo de preparação"))
        if dados.get("por_borda"):
            passos.append(_passo("Q depois de cada borda", f"{len(eds)} bordas",
                                 ", ".join("?" if v is None else str(v) for v in qb),
                                 "As entradas foram dadas com um valor por borda; esta é a resposta borda a borda.",
                                 regra="disparo por borda"))
        else:
            passos.insert(0, _passo("Onde estão as bordas", "relógio " + "".join(map(str, onda(clk))),
                                    "bordas de " + borda + " nos intervalos " + ", ".join(str(t + 1) for t in eds),
                                    f"Borda de {borda}: o instante em que o relógio passa de "
                                    + ("0 para 1" if borda == "subida" else "1 para 0") +
                                    " (contando os intervalos a partir de 1). Só nelas o flip-flop olha as entradas.",
                                    regra="disparo por borda"))
        n_cas = int(dados.get("cascata", 1) or 1)
        if n_cas > 1 and tu == "T":
            sinais["Q1"] = sinais.pop("Q")
            efeitos = ["Q1"]
            ant = sinais["Q1"]
            for k in range(2, n_cas + 1):
                rk = flipflop("T", [0 if v is None else v for v in ant], borda=borda, q0=q0, T=[1] * len(ant))
                sinais[f"Q{k}"] = rk.resultado["Q"]
                efeitos.append(f"Q{k}")
                passos += [dict(p, acao=f"FF{k}: " + p["acao"]) for p in rk.passos]
                ant = rk.resultado["Q"]
        return sinais, r.extra["bordas"], passos, f"Flip-flop {tu} (borda de {borda})", efeitos
    raise ValueError(f"tipo '{tipo}' desconhecido: use SR_NOR, SR_NAND, D_latch, SR, D, JK ou T")


def _bits_lista(x, n=None):
    if isinstance(x, str):
        v = [int(c) for c in x.replace(" ", "") if c in "01"]
    elif isinstance(x, int) and n:
        v = [int(c) for c in format(x, f"0{n}b")]
    else:
        v = [int(c) for c in x]
    return v


def simular_registro(dados: dict):
    """Simula o exemplo do registro no formato do nb13. Tipos aceitos:
      SIPO/SISO: {"bits", "inicial" (Q0...Qn-1), "entrada_serie"} ou {"realimentacao": "Q3" | "Q2 barrado"}
                 (anel e Johnson; "pulsos" opcional)
      PISO:      {"bits", "carga" (P_{n-1}...P0, como na folha de dados), "sh_ld" (0 = carrega, 1 = desloca),
                  "entrada_serie"}
      PIPO:      {"bits", "inicial", "load" (lista 0/1 por borda), "entradas" (palavra em cada borda)}
      universal: (74HC194) {"inicial" (QA QB QC QD), "modos" ("00" mantém, "01" desloca de QA para QD com SR,
                  "10" desloca de QD para QA com SL, "11" carrega), "SR", "SL", "carga"}
      cont_assinc: {"bits", "modulo", "pulsos", "tpd", "decrescente"}
    Devolve um dict com "estados" (lista de listas, um por borda, começando no inicial), "nomes" (dos FFs),
    "entradas" (sinal por borda, para o diagrama), "passos", "titulo", "novos" (índice do FF que recebeu
    o bit novo em cada borda, ou None)."""
    tipo = str(dados.get("tipo", "")).upper()
    if tipo in ("CONT_ASSINC", "CONTADOR_ASSINCRONO", "ASSINCRONO"):
        nb = int(dados.get("bits", 4))
        N = dados.get("modulo")
        tpd_ns = dados.get("tpd_ns")
        tpd = int(dados.get("tpd", dados.get("atraso_tpd", 1 if tpd_ns else 0)) or 0)
        dec = bool(dados.get("decrescente", False)) or str(dados.get("sentido", "")).startswith("decr")
        pulsos = int(dados.get("pulsos", 2 * int(N or 2 ** nb)))
        mp = int(dados.get("meio_periodo", max(10, tpd * (nb + 3)) if tpd else 2))
        r = contador_assincrono(nb, pulsos, N, tpd, mp, dec, int(dados.get("inicial", 0) or 0))
        tit = (f"Contador assíncrono {'decrescente' if dec else 'crescente'} de {nb} bits" +
               (f", módulo {N}" if N else "") + (f", tpd = {tpd}" if tpd else ""))
        out = {"conta": r, "titulo": tit, "passos": r.passos}
        if N and int(N) < 2 ** nb:
            porta = str(dados.get("reset", "NAND")).upper()
            uns = [f"Q{i}" for i in range(nb) if (int(N) >> i) & 1]
            out["passos"] = [_passo(f"A porta de reset ({porta})", f"N = {N} = {int(N):0{nb}b}", f"{porta}({', '.join(uns)})",
                                    f"A porta {porta} recebe as saídas que valem 1 no estado {N} ({', '.join(uns)}); "
                                    + ("a sua saída vai a 0 exatamente quando a contagem chega a N e aciona o CLR' "
                                       "(ativo em 0) de todos os FFs." if porta == "NAND" else
                                       "a sua saída vai a 1 quando a contagem chega a N; ela aciona um CLR ativo em 1 "
                                       "(ou passa por um inversor antes do CLR')."), regra="reset assíncrono")] + out["passos"]
        if tpd_ns:
            t = float(tpd_ns)
            pior = max((txt.count("→") for _, txt in r.extra["transientes"]), default=nb)
            out["passos"] = out["passos"] + [_passo(
                "Tempo até a contagem ficar certa", f"tpd = {t:g} ns por FF",
                f"pior caso: {pior} FFs em cadeia × {t:g} ns = {pior * t:g} ns",
                "No contador assíncrono cada FF só muda depois do anterior: os atrasos se somam. Enquanto isso, a "
                "contagem mostra estados falsos.", regra="atraso de propagação")]
            out["tpd_ns"] = t
        if dados.get("f_clock_hz") or dados.get("freq_hz"):
            f = float(dados.get("f_clock_hz") or dados.get("freq_hz"))
            out["frequencias"] = [[f"Q{i}", f"{f / 2 ** (i + 1):,.0f} Hz".replace(",", ".")] for i in range(nb)]
        cas = dados.get("cascata")
        if isinstance(cas, dict):
            N1 = int(N or 2 ** nb)
            N2 = int(cas.get("modulo") or 2 ** int(cas.get("bits", 4)))
            u = [(k % N1) for k in range(1, pulsos + 1)]
            dz = [((k // N1) % N2) for k in range(1, pulsos + 1)]
            out["cascata"] = [[k, dz[k - 1], u[k - 1], f"{dz[k - 1]}{u[k - 1]}"] for k in range(1, pulsos + 1)]
            out["passos"] = r.passos[-2:] + [_passo(
                "Cascata", f"unidades: módulo {N1}; dezenas: módulo {N2}",
                f"depois de {pulsos} pulsos: {dz[-1]}{u[-1]}",
                f"O 2º contador recebe como relógio a saída {cas.get('clock', 'Q3')} do 1º: ela desce exatamente quando "
                f"as unidades voltam de {N1 - 1} para 0, então as dezenas avançam uma vez a cada {N1} pulsos.",
                regra="cascateamento")]
        return out
    n = int(dados.get("bits", len(str(dados.get("inicial", "0000")))))
    ini = _bits_lista(dados.get("inicial", "0" * n))
    estados, passos, novos, ent = [ini[:]], [], [None], {}
    q = ini[:]
    if tipo in ("SIPO", "SISO"):
        realim = dados.get("realimentacao")
        modo_r = str(dados.get("realimenta", "")).lower()
        if not realim and modo_r:      # "anel" ou "johnson"
            realim = f"Q{n - 1}" + (" barrado" if modo_r.startswith("johnson") else "")
        if realim:
            txt = str(realim).replace(" ", "").upper()
            neg = "BARRADO" in txt or txt.endswith("'")
            k = int("".join(c for c in txt.replace("BARRADO", "") if c.isdigit()))
            pulsos = int(dados.get("pulsos", 2 * n if neg else n))
            si = []
            for p in range(pulsos):
                b = (1 - q[k]) if neg else q[k]
                si.append(b)
                novo = [b] + q[:-1]
                passos.append(_passo(f"Borda {p + 1}", "".join(map(str, q)), "".join(map(str, novo)),
                                     f"A entrada série é {'o complemento de ' if neg else ''}Q{k} = {b}: ele entra em Q0 "
                                     f"e os outros bits andam uma posição (Q0 → Q1 → ...).",
                                     regra="contador Johnson" if neg else "contador em anel"))
                q = novo
                estados.append(q[:])
                novos.append(0)
            ent["SI"] = si
            tit = ("Contador Johnson" if neg else "Contador em anel") + f" ({n} FFs, realimentação {realim})"
        else:
            si = _bits_lista(dados.get("entrada_serie", ""))
            r = deslocamento(si, n, ini, tipo)
            estados, passos = r.resultado, r.passos
            novos += [0] * len(si)
            ent["SI"] = si
            tit = f"Registrador {tipo} de {n} bits"
        nomes = [f"Q{i}" for i in range(n)]
    elif tipo == "PISO":
        P = _bits_lista(dados.get("carga", "0" * n))[::-1]          # P0 primeiro
        shld = list(dados.get("sh_ld", [0] + [1] * n))
        si = _bits_lista(dados.get("entrada_serie", "0" * len(shld)))
        saida = []
        for p, c in enumerate(shld):
            b = si[p] if p < len(si) else 0
            if int(c) == 0:
                novo = P[:]
                porque = ("SH/LD' = 0: carga paralela; cada Q_i recebe P_i, todos na mesma borda.")
                novos.append("todos")
            else:
                novo = [b] + q[:-1]
                porque = f"SH/LD' = 1: desloca; entra {b} em Q0 e o bit de Q{n - 1} sai pela saída série."
                novos.append(0)
            q = novo
            saida.append(q[-1])
            estados.append(q[:])
            passos.append(_passo(f"Borda {p + 1} (SH/LD' = {c})", "".join(map(str, estados[-2])), "".join(map(str, q)),
                                 porque + f" Saída série Q{n - 1} = {q[-1]}.", regra="carga paralela" if int(c) == 0
                                 else "deslocamento"))
        ent["SH/LD'"] = [int(c) for c in shld]
        nomes = [f"Q{i}" for i in range(n)]
        tit = f"PISO de {n} bits: carga de {dados.get('carga')} (P{n - 1}...P0) e deslocamento"
    elif tipo == "PIPO":
        loads = [int(x) for x in dados.get("load", [])]
        palavras = [_bits_lista(x) for x in dados.get("entradas", [])]
        for p, (ld, E) in enumerate(zip(loads, palavras)):
            novo = E[:] if ld else q[:]
            passos.append(_passo(f"Borda {p + 1}: LOAD = {ld}, entrada = {''.join(map(str, E))}", "".join(map(str, q)),
                                 "".join(map(str, novo)), "LOAD = 1: a palavra da entrada é carregada na borda." if ld
                                 else "LOAD = 0: o registrador mantém a palavra (a entrada é ignorada).",
                                 regra="carga paralela"))
            q = novo
            estados.append(q[:])
            novos.append("todos" if ld else None)
        ent["LOAD"] = loads
        nomes = [f"Q{i}" for i in range(n)]
        tit = f"Registrador PIPO de {n} bits com LOAD"
    elif tipo == "UNIVERSAL":
        modos = [str(m) for m in dados.get("modos", [])]
        SR = list(dados.get("SR", [0] * len(modos)))
        SL = list(dados.get("SL", [0] * len(modos)))
        P = _bits_lista(dados.get("carga", "0" * n))
        for p, m in enumerate(modos):
            sr, sl = int(SR[p]) if p < len(SR) else 0, int(SL[p]) if p < len(SL) else 0
            if m == "00":
                novo, porque, nv = q[:], "Modo 00: mantém.", None
            elif m == "01":
                novo, porque, nv = [sr] + q[:-1], f"Modo 01: desloca de QA para QD; SR = {sr} entra em QA.", 0
            elif m == "10":
                novo, porque, nv = q[1:] + [sl], f"Modo 10: desloca de QD para QA; SL = {sl} entra em QD.", n - 1
            else:
                novo, porque, nv = P[:], f"Modo 11: carga paralela de {''.join(map(str, P))}.", "todos"
            passos.append(_passo(f"Borda {p + 1}: modo S1S0 = {m}", "".join(map(str, q)), "".join(map(str, novo)),
                                 porque, regra="registrador universal"))
            q = novo
            estados.append(q[:])
            novos.append(nv)
        nomes = ["QA", "QB", "QC", "QD"][:n] if n <= 4 else [f"Q{i}" for i in range(n)]
        tit = "Registrador universal (74HC194)"
    else:
        raise ValueError(f"tipo de registrador '{dados.get('tipo')}' desconhecido: use SIPO, SISO, PISO, PIPO, "
                         f"universal ou cont_assinc")
    return {"estados": estados, "nomes": nomes, "entradas": ent, "passos": passos, "titulo": tit, "novos": novos}


def desenhar_registro(sim: dict, linha=None, ate=None):
    """Os FFs como caixinhas, uma linha por borda: o bit novo (ou a carga) em laranja.
    linha: a linha (borda) contornada em laranja; ate: mostra só as linhas até essa (as outras ficam vazias, para a
    figura manter o mesmo tamanho de um passo para o outro)."""
    from .numeros import desenhar_grade
    linhas, dest = [], []
    ent_nomes = list(sim["entradas"])
    for k, e in enumerate(sim["estados"]):
        extra = [sim["entradas"][nm][k - 1] if k and k - 1 < len(sim["entradas"][nm]) else "" for nm in ent_nomes]
        if ate is not None and k > ate:
            linhas.append([("início" if k == 0 else f"borda {k}")] + [""] * (len(extra) + len(e)))
            continue
        linhas.append([("início" if k == 0 else f"borda {k}")] + extra + e)
        nv = sim["novos"][k]
        off = 1 + len(ent_nomes)
        if nv == "todos":
            dest += [(k, off + j) for j in range(len(e))]
        elif nv is not None:
            dest.append((k, off + nv))
    return desenhar_grade(linhas, [""] + ent_nomes + sim["nomes"], sim["titulo"] + " (laranja = o que entrou nesta borda)",
                          destaque=dest, destaque_linhas={linha} if linha is not None else ())


def ondas_registro(sim: dict):
    """Formas de onda (CLK, entradas e saídas) de uma simulação de registrador."""
    est = sim["estados"]
    return _ondas_por_pulso(est, sim["nomes"], {k: v for k, v in sim["entradas"].items()})


def ondas_maquina(m: "MaquinaEstados", projeto: Conta = None, entradas=None, pulsos=None):
    """Formas de onda de uma máquina: CLK, X (se houver), os bits de estado (se houver projeto) e Z.
    Cada pulso ocupa 2 amostras (CLK = 0 e depois 1); o estado muda na borda de subida;
    na máquina de Mealy, Z acompanha X dentro do pulso."""
    sim = m.simular_circuito(projeto, entradas, pulsos) if projeto is not None else m.simular(entradas, pulsos)
    cod = projeto.extra["codigos"] if projeto is not None else None
    vs = projeto.extra["variaveis"] if projeto is not None else []
    nq = projeto.extra.get("nomes", {}) if projeto is not None else {}
    vs_nome = {v: nq.get(v, v) for v in vs}
    sinais = {"CLK": [], **({"X": []} if m.tem_entrada else {}), **{vs_nome[v]: [] for v in vs}, "Z": []}
    for o in sim:
        for fase in (0, 1):
            sinais["CLK"].append(fase)
            if m.tem_entrada:
                sinais["X"].append(o["x"])
            # na fase 1 (depois da borda) o estado já é o próximo
            est = o["estado"] if fase == 0 else o["proximo"]
            for j, v in enumerate(vs):
                sinais[vs_nome[v]].append(int(format(cod[est], f"0{len(vs)}b")[j]))
            if m.tipo == "moore":
                sinais["Z"].append(m.saidas[est])
            else:
                sinais["Z"].append(o["z"] if fase == 0 else None)
    # Mealy: na fase 1 o Z já depende do próximo estado e da PRÓXIMA entrada
    if m.tipo == "mealy":
        for k in range(len(sim)):
            prox_z = sim[k + 1]["z"] if k + 1 < len(sim) else sim[k]["z"]
            sinais["Z"][2 * k + 1] = prox_z
            if m.tem_entrada and k + 1 < len(sim):
                sinais["X"][2 * k + 1] = sim[k + 1]["x"]
    marcas = [2 * k + 1 for k in range(len(sim))]
    return sinais, marcas, sim


# ============================================== máquina de estados geral (aula 23)
_SENAO = {"senao", "senão", "else", "outros", "outro", "*", "resto"}


def _codigos_padrao(estados, modo="binaria"):
    """{estado: 'bits'} na codificação binária, Gray ou one-hot (na ordem da lista)."""
    n = len(estados)
    if modo == "one-hot":
        return {s: "".join("1" if j == n - 1 - i else "0" for j in range(n)) for i, s in enumerate(estados)}
    k = max(1, (n - 1).bit_length())
    if modo == "gray":
        return {s: format(i ^ (i >> 1), f"0{k}b") for i, s in enumerate(estados)}
    return {s: format(i, f"0{k}b") for i, s in enumerate(estados)}


def _letras_livres(n, proibidas, preferidas="ABCDEFGHIJKLMNOPRSUVWY"):
    out = [c for c in preferidas if c not in proibidas][:n]
    if len(out) < n:
        raise ValueError("variáveis demais para nomear com uma letra")
    return out


def projetar_geral(estados, codigos, entradas, proximo, saidas, moore=True, tipo_ff="D", letras_estado=None,
                   titulo="", nomes_entradas=None):
    """Projeto de uma máquina de estados qualquer (Moore ou Mealy, várias entradas e saídas binárias).

    estados: nomes; codigos: {estado: 'bits'} (mesmo tamanho); entradas: letras das entradas (ordem dos bits do
    vetor v); proximo(estado, v) -> estado ou None (combinação que não acontece: X); saidas: {nome: f(estado, v) ->
    0/1/None}. Variáveis dos mapas: os bits do estado (letras_estado, do mais significativo) e depois as entradas.
    O circuito obtido é simulado em todas as combinações e tem de reproduzir a tabela (AssertionError se não)."""
    tipo = tipo_ff.upper()
    k = len(next(iter(codigos.values())))
    if any(len(c) != k for c in codigos.values()) or len(set(codigos.values())) != len(codigos):
        raise ValueError("os códigos dos estados têm de ter o mesmo número de bits e ser todos diferentes")
    vs = list(letras_estado or _letras_livres(k, set(entradas)))
    nomes = nomes_da_aula(vs, nomes_entradas or {e: e for e in entradas})
    vq = [nomes[L] for L in vs]
    m = len(entradas)
    mv = vs + list(entradas)
    inv = {int(c, 2): s for s, c in codigos.items()}
    livres = [c for c in range(2 ** k) if c not in inv]
    vetores = [tuple((x >> (m - 1 - j)) & 1 for j in range(m)) for x in range(2 ** m)]
    ent_ff = [f"{e}{L}" for L in vs for e in ENTRADAS_FF[tipo]]
    col = {nm: {} for nm in ent_ff}
    colz = {nm: {} for nm in saidas}
    linhas, p_tab = [], []
    for c in range(2 ** k):
        for v in vetores:
            i = (c << m) | int("".join(map(str, v)) or "0", 2)
            if c not in inv:
                for nm in col:
                    col[nm][i] = "X"
                for nm in colz:
                    colz[nm][i] = "X"
                continue
            s = inv[c]
            nx = proximo(s, v)
            zs = {nm: f(s, v) for nm, f in saidas.items()}
            for nm in colz:
                colz[nm][i] = "X" if zs[nm] is None else int(zs[nm])
            if nx is None:
                for nm in col:
                    col[nm][i] = "X"
                linhas.append([s, codigos[s]] + list(v) + ["X", "X" * k] + ["X"] * len(ent_ff) +
                              ["X" if zs[nm] is None else zs[nm] for nm in saidas])
                continue
            c1 = codigos[nx]
            vals = []
            for j, L in enumerate(vs):
                ex = EXCITACAO[tipo][(int(codigos[s][j]), int(c1[j]))]
                for e in ENTRADAS_FF[tipo]:
                    col[f"{e}{L}"][i] = ex[e]
                    vals.append(ex[e])
            linhas.append([s, codigos[s]] + list(v) + [nx, c1] + vals + ["X" if zs[nm] is None else zs[nm]
                                                                          for nm in saidas])
    eqs, mapas, p_eq = {}, {}, []
    for nm in ent_ff:
        mm = [i for i, x in col[nm].items() if x == 1]
        xx = [i for i, x in col[nm].items() if x == "X"]
        eqs[nm] = _minimizar(mv, mm, xx)
        mapas[nm] = (mm, xx, mv)
        p_eq.append(_passo(f"Equação de {nome_ff(nm, nomes)}", f"Σm({', '.join(map(str, mm)) or '-'})" +
                           (f" + X({', '.join(map(str, xx))})" if xx else ""),
                           f"{nome_ff(nm, nomes)} = {texto_expr(eqs[nm], nomes)}",
                           "Lógica de próximo estado: mapa de Karnaugh da entrada do flip-flop, com os bits do estado "
                           "e as entradas como variáveis; combinações que não acontecem e códigos não usados são X.",
                           regra="mapa de Karnaugh"))
    for nm in saidas:
        if moore:      # só os bits do estado
            mm = sorted({i >> m for i, x in colz[nm].items() if x == 1})
            xx = sorted({i >> m for i, x in colz[nm].items() if x == "X"} - set(mm))
            eqs[nm] = _minimizar(vs, mm, xx) if len(vs) >= 1 else None
            mapas[nm] = (mm, xx, vs)
            porque = "Lógica de saída de Moore: depende só do estado."
        else:
            mm = [i for i, x in colz[nm].items() if x == 1]
            xx = [i for i, x in colz[nm].items() if x == "X"]
            eqs[nm] = _minimizar(mv, mm, xx)
            mapas[nm] = (mm, xx, mv)
            porque = "Lógica de saída de Mealy: depende do estado e das entradas."
        p_eq.append(_passo(f"Equação de {nm}", f"Σm({', '.join(map(str, mm)) or '-'})",
                           f"{nm} = {texto_expr(eqs[nm], nomes)}", porque,
                           regra="mapa de Karnaugh"))

    def circuito(c, v):
        val = {L: int(b) for L, b in zip(vs, format(c, f"0{k}b"))}
        val.update({e: int(b) for e, b in zip(entradas, v)})
        nb = ""
        for j, L in enumerate(vs):
            ee = {a: _avaliar(eqs[f"{a}{L}"], val) for a in ENTRADAS_FF[tipo]}
            q = int(format(c, f"0{k}b")[j])
            q1 = proximo_estado(tipo, q, **ee)
            nb += str(q if q1 is None else q1)
        return int(nb, 2), {nm: _avaliar(eqs[nm], val) for nm in saidas}
    for s, cs in codigos.items():
        for v in vetores:
            nx = proximo(s, v)
            c1, zs = circuito(int(cs, 2), v)
            if nx is not None:
                assert c1 == int(codigos[nx], 2), f"circuito diverge em {s}, {v}"
            for nm, f in saidas.items():
                z = f(s, v)
                if z is not None:
                    assert zs[nm] == int(z), f"saída {nm} diverge em {s}, {v}"
    p_cod = [_passo("Codificar os estados", ", ".join(map(str, estados)), ", ".join(f"{s}={codigos[s]}" for s in estados),
                    f"{len(estados)} estados com {_n(k, 'flip-flop', 'flip-flops')} ({', '.join(vq)}). Cada estado recebe um código.",
                    regra="codificação",
                    notar=(f"os códigos {', '.join(format(c, f'0{k}b') for c in livres)} não são usados: viram X."
                           if livres else "todos os códigos são usados."))]
    p_si = [_passo("Conferir o circuito", f"{len(estados)} estados × {len(vetores)} combinações das entradas",
                   "todas as combinações especificadas conferem com a tabela",
                   "Simulamos as equações a partir de cada estado e de cada combinação das entradas.",
                   regra="conferir antes de montar")]
    cab = ["estado", "código"] + [nomes.get(e, e) for e in entradas] + ["próximo", "código+"] + \
        [nome_ff(a, nomes) for a in ent_ff] + list(saidas)
    return Conta(eqs, p_cod + p_eq + p_si, linhas, cab,
                 {"codigos": {s: int(c, 2) for s, c in codigos.items()}, "codigos_bits": dict(codigos),
                  "variaveis": vs, "variaveis_mapa": mv, "entradas": list(entradas), "mapas": mapas,
                  "etapas": {"codificacao": p_cod, "equacoes": p_eq, "simulacao": p_si}, "circuito": circuito,
                  "tipo_ff": tipo, "livres": livres, "custo": _custo({a: b for a, b in eqs.items() if b is not None}),
                  "saidas": list(saidas), "titulo": titulo, "nomes": nomes, "nomes_estado": vq,
                  "eq_texto": {nome_ff(a, nomes): texto_expr(v, nomes) for a, v in eqs.items() if v is not None}})


class MaquinaGeral(MaquinaEstados):
    """Máquina de estados descrita como na aula 23 (registro _agent/exemplos):
      {"tipo": "Moore"|"Mealy", "estados": [...], "inicial": ..., "entradas": ["F", "E"] (nomes das entradas
       binárias; opcional), "transicoes": {estado: {condição: próximo}}, "saidas": Moore {estado: {nome: valor}},
       Mealy {estado: {condição: {nome: valor}}}, "codificacao" (ou "codigos"): {estado: "bits"},
       "sequencia" (ou "entrada" como lista): as entradas a simular}.
    Condição: o nome de uma entrada ("F": F = 1), um produto de entradas ("BT", "B'T"), um vetor de bits ("10",
    "1" com uma entrada só), "-" (todas em 0) ou "senao" (as combinações restantes). Duas condições que valem ao
    mesmo tempo com destinos diferentes indicam uma combinação que não acontece (vira irrelevante, X).
    Saídas não binárias (ex.: AV = "verde") viram uma saída binária por valor (AV_verde)."""

    def __init__(self, dados: dict):
        self.dados = dict(dados)
        self.tipo = str(dados.get("tipo", "Moore")).lower()
        self.estados = list(dados["estados"]) if dados.get("estados") else list(dados.get("transicoes", {}))
        if not self.estados:
            raise ValueError("a máquina precisa da lista de estados")
        tr = dados.get("transicoes")
        if not tr:
            raise ValueError("este exemplo não traz as transições (campo 'transicoes'): sem elas não há máquina "
                             "para desenhar nem simular. Escolha outro exemplo ou complete o campo em 'Meu problema'")
        self.inicial = dados.get("inicial") or self.estados[0]
        chaves = {c for s in tr for c in tr[s]}
        nomes = dados.get("entradas")
        if not isinstance(nomes, list) or not all(isinstance(x, str) for x in nomes):
            nomes = sorted(c for c in chaves if c not in _SENAO and c != "-" and not set(c) <= {"0", "1"})
            if not nomes:
                nomes = ["X"]
        self.nomes_ent = list(nomes)
        self.eventos = all((c in self.nomes_ent) or c == "-" or c.lower() in _SENAO for c in chaves) and \
            len(self.nomes_ent) > 1
        # letras de uma só letra para as equações
        self.letra = {}
        usadas = set()
        for nm in self.nomes_ent:
            cand = [nm] if len(nm) == 1 and nm.isalpha() else [nm[0].upper()] + list("XYWVUTSRP")
            L = next(c for c in cand if c not in usadas)
            self.letra[nm] = L
            usadas.add(L)
        self.m = len(self.nomes_ent)
        self.regras = {s: [(c, self._condicao(c), d) for c, d in tr.get(s, {}).items()] for s in self.estados}
        falta = [s for s in self.estados if s not in tr]
        if falta:
            raise ValueError(f"faltam as transições {'do estado' if len(falta) == 1 else 'dos estados'} {', '.join(falta)}")
        destinos = {d for s in tr for d in tr[s].values()}
        if not destinos <= set(self.estados):
            raise ValueError(f"transição para estado que não existe: {', '.join(sorted(destinos - set(self.estados)))}")
        self._saidas_brutas = dados.get("saidas") or {}
        self._binarias = self._montar_saidas()
        # versão para desenho (MaquinaEstados): uma seta por condição
        self.transicoes = {(s, c if c.lower() not in _SENAO else "outros"): d for s in self.estados
                           for c, _, d in self.regras[s]}
        self.tem_entrada = True
        self.xs = tuple(sorted({x for (_, x) in self.transicoes}))
        self.rotulos = {s: s.replace("_", "\n") for s in self.estados}
        if self.tipo == "moore":
            self.saidas = {s: self._texto_saida(self._saidas_brutas.get(s, {})) for s in self.estados}
        else:
            self.saidas = {(s, x): self._texto_saida(self._saida_mealy(s, x)) for (s, x) in self.transicoes}
        self.descricao = dados.get("descricao") or f"máquina de {'Moore' if self.tipo == 'moore' else 'Mealy'} " \
                                                    f"com {len(self.estados)} estados"
        self.colisoes = []

    # --------------------------------------------------------------- entradas
    def _condicao(self, c):
        c = str(c)
        if c.lower() in _SENAO:
            return "senao"
        if c == "-":
            return {nm: 0 for nm in self.nomes_ent}
        if c in self.nomes_ent:
            return {c: 1}
        if set(c) <= {"0", "1"} and len(c) == self.m:
            return {nm: int(b) for nm, b in zip(self.nomes_ent, c)}
        out, i = {}, 0
        nomes = sorted(self.nomes_ent, key=len, reverse=True)
        while i < len(c):
            if c[i] in " ·.*&":
                i += 1
                continue
            nm = next((n for n in nomes if c.startswith(n, i)), None)
            if nm is None:
                raise ValueError(f"não entendi a condição '{c}': use nomes de entradas ({', '.join(self.nomes_ent)}), "
                                 f"produtos como BT ou B'T, bits como 10, '-' ou 'senao'")
            i += len(nm)
            neg = i < len(c) and c[i] == "'"
            if neg:
                i += 1
            out[nm] = 0 if neg else 1
        return out

    def vetor(self, evento):
        """Converte um item da sequência de entradas num vetor de bits (na ordem de nomes_ent)."""
        if isinstance(evento, dict):
            return tuple(int(evento.get(nm, 0)) for nm in self.nomes_ent)
        e = str(evento).strip()
        if e == "-":
            return tuple(0 for _ in self.nomes_ent)
        if e in self.nomes_ent:
            return tuple(int(nm == e) for nm in self.nomes_ent)
        if set(e) <= {"0", "1"} and len(e) == self.m:
            return tuple(int(b) for b in e)
        cond = self._condicao(e)
        if cond == "senao":
            raise ValueError("'senao' não é uma entrada; escreva os valores das entradas")
        return tuple(int(cond.get(nm, 0)) for nm in self.nomes_ent)

    def _regra(self, s, v):
        """(condição, próximo) para o estado s e o vetor v; próximo None se não especificado ou impossível."""
        val = dict(zip(self.nomes_ent, v))
        casam = [(c, d) for c, cond, d in self.regras[s] if cond != "senao" and all(val[k] == x for k, x in cond.items())]
        dest = {d for _, d in casam}
        if len(dest) > 1:
            return None, None
        if casam:
            return casam[0]
        senao = [(c, d) for c, cond, d in self.regras[s] if cond == "senao"]
        return senao[0] if senao else (None, None)

    def proximo(self, s, v):
        return self._regra(s, v)[1]

    # ----------------------------------------------------------------- saídas
    @staticmethod
    def _texto_saida(d):
        if isinstance(d, dict):
            return " ".join(f"{k}={v}" for k, v in d.items())
        return "" if d is None else str(d)

    def _saida_mealy(self, s, x):
        d = self._saidas_brutas.get(s, {})
        if isinstance(d, dict):
            v = d.get(x, d.get("senao", {}))
            return v if isinstance(v, dict) else ({"Z": v} if v != {} else {})
        return {}

    def _montar_saidas(self):
        """{nome binário: f(estado, v) -> 0/1/None}."""
        valores = {}
        if self.tipo == "moore":
            for s in self.estados:
                for nm, v in dict(self._saidas_brutas.get(s, {})).items():
                    valores.setdefault(nm, set()).add(v)
        else:
            for s in self.estados:
                for c, d in dict(self._saidas_brutas.get(s, {})).items():
                    for nm, v in (d.items() if isinstance(d, dict) else [("Z", d)]):
                        valores.setdefault(nm, set()).add(v)
        out = {}
        for nm, vals in valores.items():
            binaria = vals <= {0, 1, "0", "1"}
            alvos = [None] if binaria else sorted(map(str, vals))
            for alvo in alvos:
                nome = nm if binaria else f"{nm}_{alvo}"

                def f(s, v, nm=nm, alvo=alvo):
                    if self.tipo == "moore":
                        bruto = dict(self._saidas_brutas.get(s, {})).get(nm)
                    else:
                        c, _ = self._regra(s, v)
                        if c is None:
                            return None
                        bruto = self._saida_mealy(s, c if c.lower() not in _SENAO else "senao").get(nm)
                    if bruto is None:
                        return None
                    return int(bruto) if alvo is None else int(str(bruto) == alvo)
                out[nome] = f
        return out

    # --------------------------------------------------------------- tabela
    def tabela(self):
        linhas = []
        for s in self.estados:
            for c, _, d in self.regras[s]:
                lin = [s, c if c.lower() not in _SENAO else "outros", d]
                if self.tipo == "moore":
                    lin.append(self.saidas[s])
                else:
                    lin.append(self.saidas.get((s, lin[1]), ""))
                linhas.append(lin)
        return linhas

    def cabecalho(self):
        return ["estado", "condição (entradas)", "próximo", "saídas" if self.tipo == "moore" else "saídas (na seta)"]

    # -------------------------------------------------------------- simulação
    def sequencia_padrao(self, pulsos=None):
        """Sem sequência no exemplo: percorre o ciclo tomando a primeira condição que muda de estado."""
        seq, s = [], self.inicial
        for _ in range(pulsos or 2 * len(self.estados)):
            reg = next(((c, d) for c, cond, d in self.regras[s] if d != s and cond != "senao"),
                       next(((c, d) for c, cond, d in self.regras[s] if cond != "senao"), None))
            if reg is None:
                break
            seq.append(reg[0])
            s = reg[1]
        return seq

    def simular(self, entradas=None, pulsos=None):
        seq = list(entradas) if entradas is not None else self.sequencia_padrao(pulsos)
        s, out = self.inicial, []
        for t, e in enumerate(seq):
            v = self.vetor(e)
            c, nx = self._regra(s, v)
            if nx is None:
                raise ValueError(f"no pulso {t + 1}, o estado {s} não tem transição definida para a entrada {e}")
            lab = c if c.lower() not in _SENAO else "outros"
            z = self.saidas[s] if self.tipo == "moore" else self.saidas.get((s, lab), "")
            out.append({"t": t, "estado": s, "x": lab, "entrada": e, "vetor": v, "z": z, "proximo": nx})
            s = nx
        return out

    def passos_construcao(self):
        """Um passo por seta do diagrama (a regra da tabela de estados)."""
        out = []
        for s in self.estados:
            for c, cond, d in self.regras[s]:
                quando = ("em qualquer outra combinação das entradas" if cond == "senao" else
                          "com todas as entradas em 0" if c == "-" else
                          "com " + ", ".join(f"{k} = {v}" for k, v in cond.items()))
                out.append(_passo(f"De {s}, condição '{c}'", s, d,
                                  f"{quando.capitalize()}, a máquina vai de {s} para {d}" +
                                  (f"; saída {self.saidas[s]} (Moore: a saída é do estado)." if self.tipo == "moore"
                                   and self.saidas.get(s) else "."), regra="diagrama de estados"))
        return out

    def sequencia_dada(self):
        seq = self.dados.get("sequencia", self.dados.get("entrada"))
        return list(seq) if isinstance(seq, (list, tuple)) else (list(str(seq)) if seq and self.m == 1 else None)

    # ----------------------------------------------------------------- projeto
    def projetar(self, tipo_ff: str = "D", codigos=None) -> Conta:
        """codigos: None (os do exemplo, ou binária), 'binaria', 'gray', 'one-hot' ou {estado: 'bits'}."""
        if codigos is None:
            codigos = self.dados.get("codificacao") or self.dados.get("codigos") or "binaria"
        if isinstance(codigos, str):
            codigos = _codigos_padrao(self.estados, codigos)
        codigos = {s: str(c) for s, c in codigos.items()}
        if set(codigos) != set(self.estados):
            raise ValueError("a codificação tem de dar um código para cada estado")
        letras_ent = [self.letra[nm] for nm in self.nomes_ent]
        k = len(next(iter(codigos.values())))
        # uma saída chamada RC (ou DA, TB...) se confundiria com a entrada R do flip-flop C: evita essas letras
        presas = {nm[-1] for nm in self._binarias if len(nm) == 2 and nm[0] in "DTJKSR"}
        vs = ["Q"] if k == 1 and "Q" not in letras_ent and "Q" not in presas else \
            _letras_livres(k, set(letras_ent) | presas)
        prox = lambda s, v: self.proximo(s, v)
        p = projetar_geral(self.estados, codigos, letras_ent, prox, self._binarias, self.tipo == "moore", tipo_ff, vs,
                           self.descricao, {L: nm for nm, L in self.letra.items()})
        p.extra["legenda"] = ("Bits do estado: " + ", ".join(p.extra["nomes_estado"]) +
                              (" (Q1 é o de maior peso)." if k > 1 else ".") +
                              " Entradas: " + ", ".join(self.nomes_ent) + ".")
        p.extra["vetores_impossiveis"] = [(s, v) for s in self.estados
                                          for v in [tuple((x >> (self.m - 1 - j)) & 1 for j in range(self.m))
                                                    for x in range(2 ** self.m)] if self.proximo(s, v) is None]
        return p

    def simular_circuito(self, projeto: Conta, entradas=None, pulsos=None):
        cod, circ = projeto.extra["codigos"], projeto.extra["circuito"]
        inv = {c: s for s, c in cod.items()}
        ref = self.simular(entradas, pulsos)
        c, out = cod[self.inicial], []
        for o in ref:
            c1, zs = circ(c, o["vetor"])
            assert inv[c] == o["estado"] and inv.get(c1) == o["proximo"], "circuito diverge da tabela"
            out.append(dict(o, saidas_bin=zs))
            c = c1
        return out


def ondas_geral(g: MaquinaGeral, projeto: Conta, entradas=None, pulsos=None):
    """Formas de onda de uma máquina geral: CLK, cada entrada, os bits do estado e cada saída binária."""
    sim = g.simular_circuito(projeto, entradas, pulsos)
    cod, vs = projeto.extra["codigos_bits"], projeto.extra["nomes_estado"]
    sinais = {"CLK": []}
    for nm in g.nomes_ent:
        sinais[nm] = []
    for v in vs:
        sinais[v] = []
    for nm in projeto.extra["saidas"]:
        sinais[nm] = []
    for o in sim:
        for fase in (0, 1):
            sinais["CLK"].append(fase)
            for j, nm in enumerate(g.nomes_ent):
                sinais[nm].append(o["vetor"][j])
            est = o["estado"] if fase == 0 else o["proximo"]
            for j, v in enumerate(vs):
                sinais[v].append(int(cod[est][j]))
            for nm, f in g._binarias.items():
                z = f(est, o["vetor"]) if g.tipo == "moore" else f(o["estado"], o["vetor"])
                sinais[nm].append(z)
    return sinais, [2 * k + 1 for k in range(len(sim))], sim


def amostrar_nas_bordas(onda_txt, clock=None, periodo: int = 4, subida_em: int = 2):
    """Valor de uma forma de onda logo antes de cada borda de subida do relógio. Sem `clock`, usa a escala da aula:
    período de `periodo` caracteres, borda de subida em t = subida_em, subida_em + periodo, ..."""
    w = onda(onda_txt)
    if clock is None:
        clock = ([0] * subida_em + [1] * (periodo - subida_em)) * (-(-len(w) // periodo))
        clock = clock[:len(w)]
    eds = bordas(clock, "subida")
    return [w[t - 1] for t in eds if 0 < t <= len(w)], onda(clock), eds


def lfsr(bits: int, realimentacao: str, inicial: str, pulsos: int | None = None) -> Conta:
    """Registrador de deslocamento com realimentação por XOR (LFSR): a cada borda Q0 recebe a XOR das saídas
    indicadas (ex.: "Q1 xor Q2") e os outros bits andam Q0 → Q1 → ...; a saída é o último bit."""
    import re as _re
    idx = [int(x) for x in _re.findall(r"Q(\d+)", str(realimentacao))]
    if not idx or max(idx) >= bits:
        raise ValueError(f"realimentação '{realimentacao}': use saídas de Q0 a Q{bits - 1}, como 'Q1 xor Q2'")
    q = _bits_lista(inicial)
    if len(q) != bits:
        raise ValueError(f"o estado inicial precisa de {bits} bits")
    ini = q[:]
    estados, saida, passos = [q[:]], [], []
    n = pulsos or 2 ** bits
    for p in range(n):
        saida.append(q[-1])
        fb = 0
        for i in idx:
            fb ^= q[i]
        novo = [fb] + q[:-1]
        passos.append(_passo(f"Borda {p + 1}", "".join(map(str, q)), "".join(map(str, novo)),
                             f"Q0 recebe {' ⊕ '.join(f'Q{i}' for i in idx)} = {' ⊕ '.join(str(q[i]) for i in idx)} = {fb}; "
                             f"os outros bits andam uma posição; a saída Q{bits - 1} era {q[-1]}.",
                             regra="registrador com realimentação"))
        q = novo
        estados.append(q[:])
    periodo = next((k for k in range(1, len(estados)) if estados[k] == ini), None)
    return Conta("".join(map(str, saida)), passos,
                 [[k, "".join(map(str, e))] for k, e in enumerate(estados)], ["borda", "Q0...Q" + str(bits - 1)],
                 {"estados": estados, "periodo": periodo, "nomes": [f"Q{i}" for i in range(bits)]})


def projetar_contador_controle(sequencias: dict, tipo_ff: str = "D", nome: str = "U") -> Conta:
    """Contador síncrono com uma entrada de controle (ex.: U = 1 sobe, U = 0 desce):
    sequencias = {"1": [0, 1, 2, 3], "0": [0, 3, 2, 1]}. Os estados fora das sequências viram X."""
    seqs = {int(k): _lista_estados(v) for k, v in sequencias.items()}
    if set(seqs) != {0, 1}:
        raise ValueError("dê uma sequência para cada valor da entrada de controle (0 e 1)")
    todos = sorted(set(seqs[0]) | set(seqs[1]))
    n = max(1, max(todos).bit_length())
    prox = {u: {seqs[u][i]: seqs[u][(i + 1) % len(seqs[u])] for i in range(len(seqs[u]))} for u in (0, 1)}
    estados = list(range(2 ** n))
    usados = [s for s in estados if s in prox[0] or s in prox[1]]
    cod = {s: format(s, f"0{n}b") for s in usados}
    p = projetar_geral(usados, cod, [nome], lambda s, v: prox[v[0]].get(s), {}, True, tipo_ff,
                       list(LETRAS[:n]) if nome not in LETRAS[:n] else None, f"contador com controle {nome}")
    p.extra["sequencias"] = seqs
    p.extra["n"] = n
    sim = {}
    for u in (0, 1):
        s, out = seqs[u][0], [seqs[u][0]]
        for _ in range(len(seqs[u])):
            c1, _ = p.extra["circuito"](s, (u,))
            s = c1
            out.append(s)
        assert out == seqs[u] + [seqs[u][0]]
        sim[u] = out
    p.extra["simulado"] = sim
    return p
