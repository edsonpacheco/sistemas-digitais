"""sd.painel_niveis: o painel dos níveis lógicos da aula 01 (o "fio comprido"): o 1 e o 0 são faixas de tensão, a
saída garante um pior caso, o ruído come uma parte e a margem diz se o bit chega garantido.

    resolver_niveis(exemplos, item, ia=True) -> ATUAL
    meu_niveis(saida_garante, entrada_le, ruido, nivel="1", ia=True) -> ATUAL | None
    conferir_niveis(ATUAL, resposta)   "garantido" / "não garantido", ou a tensão que chega (ex.: 1,9)
    eh_item_niveis(exemplos, item)     True se o item escolhido é deste painel (dados com "ruido")
Dados do registro: {"nivel": "1", "saida_garante": 2.4, "entrada_le": 2.0, "entrada_0": 0.8, "ruido": 0.5,
"outra_saida": 2.7}. nivel "1": a saída garante PELO MENOS saida_garante, a entrada lê 1 A PARTIR de entrada_le, e o
ruído baixa a tensão; nivel "0": a saída garante NO MÁXIMO saida_garante, a entrada lê 0 ATÉ entrada_le, e o ruído
sobe a tensão. Os termos são os da aula 01: nível alto (1) e baixo (0), faixa, indefinido, pior caso, ruído, margem.
"""
from __future__ import annotations

import re

from .painel import Painel, apresentar, abrir, escolher, rotulo_sem_codigo, LARANJA_FIG

__all__ = ["resolver_niveis", "meu_niveis", "conferir_niveis", "eh_item_niveis", "contas_niveis", "TEMA", "COTIDIANO",
           "CHAVES", "SECAO_CHAVE"]

TEMA = "Níveis lógicos: o 1 e o 0 são faixas de tensão, e o ruído come a margem"
COTIDIANO = "nível da caixa d'água, régua com faixas coloridas, volume do rádio"
CHAVES = ["faixas", "pior", "ruido", "margem", "outra"]
SECAO_CHAVE = {}
_EPS = 1e-9


def _v(x):
    """2.4 -> '2,4' (vírgula decimal, como nos slides)."""
    t = f"{float(x):.2f}"
    if t.endswith("0"):   # uma casa pelo menos, como nos slides: 2,0 V, 2,4 V, 0,55 V
        t = t[:-1]
    return t.replace(".", ",")


def _num(texto, campo):
    from .cenario import ErroAluno
    t = str(texto if texto is not None else "").strip().replace(",", ".").replace("V", "").replace("v", "").strip()
    try:
        return float(t)
    except ValueError:
        raise ErroAluno(f"No campo {campo}, escreva uma tensão em volts, com vírgula ou ponto (por exemplo 2,4); "
                        f"veio '{texto}'.") from None


def contas_niveis(nivel, saida, entrada, ruido):
    """As contas do slide: a tensão que chega, a margem e se o bit chega garantido."""
    if str(nivel) == "0":
        chega, margem = saida + ruido, entrada - saida
        ok = chega <= entrada + _EPS
    else:
        chega, margem = saida - ruido, saida - entrada
        ok = chega >= entrada - _EPS
    return {"chega": round(chega, 3), "margem": round(margem, 3), "garantido": ok}


def _figura(nivel, saida, entrada, entrada_0, ruido, chega, ok, etapa, outra=None):
    """A régua de tensão de 0 a 5 V com as faixas da entrada; o ponto da saída e a seta do ruído conforme a etapa."""
    import matplotlib.pyplot as plt
    from .numeros import PALETA
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    vih = entrada if str(nivel) != "0" else None
    vil = entrada if str(nivel) == "0" else entrada_0
    alto = vih if vih is not None else 2.0
    ax.axhspan(alto, 5.0, xmin=0.0, xmax=0.19, color=PALETA["um"], alpha=0.25)
    ax.text(0.095, (alto + 5.0) / 2, "lê 1", ha="center", va="center", fontsize=10, transform=ax.get_yaxis_transform())
    if vil is not None:
        ax.axhspan(vil, alto, xmin=0.0, xmax=0.19, color=PALETA["erro"], alpha=0.12)
        ax.text(0.095, (vil + alto) / 2, "indefinido", ha="center", va="center", fontsize=9,
                transform=ax.get_yaxis_transform())
        ax.axhspan(0, vil, xmin=0.0, xmax=0.19, color="#bdbdbd", alpha=0.35)
        ax.text(0.095, vil / 2, "lê 0", ha="center", va="center", fontsize=10, transform=ax.get_yaxis_transform())
    else:
        ax.axhspan(0, alto, xmin=0.0, xmax=0.19, color=PALETA["erro"], alpha=0.12)
        ax.text(0.095, alto / 2, "não é 1\ngarantido", ha="center", va="center", fontsize=9,
                transform=ax.get_yaxis_transform())
    ax.axhline(entrada, color="#555555", lw=1, ls="--")
    baixo = str(nivel) != "0"   # o texto da linha fica do lado oposto ao dos pontos
    ax.text(1.08, entrada + (-0.06 if baixo else 0.06), f"lê {'1 a partir de' if baixo else '0 até'} {_v(entrada)} V",
            ha="left", va="top" if baixo else "bottom", fontsize=7.5, color="#555555")

    def ponto(x, v, cor, rot, destaque):
        ax.plot([x], [v], "o", color=cor, ms=8, zorder=5)
        if destaque:
            ax.plot([x], [v], "o", mfc="none", mec=LARANJA_FIG, ms=15, mew=2, zorder=6)
        ax.text(x + 0.12, v, rot, va="center", fontsize=9)

    if etapa >= 2:
        ponto(2.3, saida, "#1f5fa8", f"{_v(saida)} V: o que a saída garante", etapa == 2)
    if etapa >= 3:
        cor = PALETA["um"] if ok else PALETA["erro"]
        ax.annotate("", xy=(2.3, chega), xytext=(2.3, saida),
                    arrowprops=dict(arrowstyle="-|>", color=LARANJA_FIG, lw=2.2))
        ponto(2.3, chega, cor, f"{_v(chega)} V: o que chega ({'+' if str(nivel) == '0' else '−'}{_v(ruido)} V)",
              etapa == 3)
    if etapa >= 4:
        lo, hi = sorted((saida, entrada))
        ax.plot([2.05, 2.05], [lo, hi], color=LARANJA_FIG, lw=5, solid_capstyle="butt", zorder=4)
        ax.text(1.97, (lo + hi) / 2, f"margem\n{_v(abs(saida - entrada))} V", ha="right", va="center", fontsize=8,
                color="#8a3d00")
    if outra is not None:
        c2 = contas_niveis(nivel, outra, entrada, ruido)
        cor2 = PALETA["um"] if c2["garantido"] else PALETA["erro"]
        ax.annotate("", xy=(4.4, c2["chega"]), xytext=(4.4, outra),
                    arrowprops=dict(arrowstyle="-|>", color=LARANJA_FIG, lw=2.2))
        ax.plot([4.4], [outra], "o", color="#1f5fa8", ms=8, zorder=5)
        ax.plot([4.4], [c2["chega"]], "o", color=cor2, ms=8, zorder=5)
        ax.plot([4.4], [c2["chega"]], "o", mfc="none", mec=LARANJA_FIG, ms=15, mew=2, zorder=6)
        ax.text(4.52, outra, f"{_v(outra)} V", va="center", fontsize=9)
        ax.text(4.52, c2["chega"], f"{_v(c2['chega'])} V", va="center", fontsize=9)
    ax.set_xlim(0, 5.4)
    ax.set_ylim(0, 5.2)
    ax.set_xticks([])
    ax.set_ylabel("tensão (V)")
    for lado in ("top", "right", "bottom"):
        ax.spines[lado].set_visible(False)
    fig.tight_layout()
    return fig


def painel_niveis(d, codigo="", titulo="", origem="", contexto=""):
    nivel = "0" if str(d.get("nivel", "1")) == "0" else "1"
    saida, entrada, ruido = float(d["saida_garante"]), float(d["entrada_le"]), float(d["ruido"])
    e0 = d.get("entrada_0")
    e0 = float(e0) if e0 not in (None, "") else None
    C = contas_niveis(nivel, saida, entrada, ruido)
    um = nivel == "1"
    dados = (f"bit {nivel}; a saída garante {'pelo menos' if um else 'no máximo'} {_v(saida)} V; a entrada lê {nivel} "
             f"{'a partir de' if um else 'até'} {_v(entrada)} V; o fio pode {'perder' if um else 'ganhar'} até "
             f"{_v(ruido)} V de ruído.")
    P = Painel(codigo, titulo, origem, contexto, dados)
    fig = lambda k, outra=None: _figura(nivel, saida, entrada, e0, ruido, C["chega"], C["garantido"], k, outra)
    P.passo("As faixas da entrada", fig(1), chave="faixas",
            feito=(f"A entrada lê 1 a partir de {_v(entrada)} V" + (f" e 0 até {_v(e0)} V; no meio, a leitura não é "
                   f"garantida." if e0 is not None and um else ".") if um else
                   f"A entrada lê 0 até {_v(entrada)} V; acima disso, o 0 não é garantido."),
            porque="O 1 e o 0 não são um valor só: são faixas de tensão, e é isso que deixa o circuito tolerar "
                   "pequenas variações.",
            repare="A faixa do meio (indefinido) é a que o projeto tem de evitar.",
            alt="Régua de tensão com as faixas da entrada")
    P.passo("O pior caso da saída", fig(2), chave="pior",
            feito=f"A saída garante {'pelo menos' if um else 'no máximo'} {_v(saida)} V no {nivel}: a conta parte "
                  f"desse valor.",
            porque="Garantia se calcula com o pior valor que o componente promete, nunca com o valor típico "
                   "(nem com a tensão da fonte).",
            repare="O ponto azul é o pior caso: a saída pode dar mais (no 1) ou menos (no 0), mas o projeto só conta "
                   "com ele.",
            alt="O ponto do pior caso da saída na régua")
    lado = ("acima" if um else "abaixo") if C["garantido"] else ("abaixo" if um else "acima")
    faixa = (f"{lado} de {_v(entrada)} V, e a entrada lê {nivel}" if C["garantido"] else
             f"{lado} de {_v(entrada)} V, numa faixa em que a leitura não é garantida")
    P.passo("Descontar o ruído", fig(3), chave="ruido",
            feito=(f"{_v(saida)} − {_v(ruido)} = {_v(C['chega'])} V" if um else
                   f"{_v(saida)} + {_v(ruido)} = {_v(C['chega'])} V") + f": {faixa}.",
            porque=f"No pior caso, o ruído {'baixa' if um else 'sobe'} a tensão do fio em até "
                   f"{_v(ruido)} V.",
            repare="A seta laranja é o ruído; o ponto onde ela termina é o que a entrada recebe.",
            resultado=f"chega {_v(C['chega'])} V", alt="A seta do ruído na régua")
    P.passo("A margem contra o ruído", fig(4), chave="margem",
            feito=f"A margem é a sobra entre o que a saída garante e o que a entrada exige: {_v(C['margem'])} V, "
                  f"contra {_v(ruido)} V de ruído.",
            porque=("Ruído maior que a margem: o bit pode chegar errado." if not C["garantido"] else
                    "Ruído menor que a margem (ou igual): o bit chega garantido."),
            repare="Compare as duas barras: a margem (laranja) e a seta do ruído. Quem decide é a comparação, não a "
                   "tensão da fonte.",
            resultado="Garantido" if C["garantido"] else "Não garantido", alt="A margem marcada na régua")
    outra = d.get("outra_saida")
    if outra not in (None, ""):
        outra = float(outra)
        C2 = contas_niveis(nivel, outra, entrada, ruido)
        P.passo(f"E com uma saída de {_v(outra)} V?", fig(4, outra), chave="outra",
                feito=(f"{_v(outra)} − {_v(ruido)} = {_v(C2['chega'])} V" if um else
                       f"{_v(outra)} + {_v(ruido)} = {_v(C2['chega'])} V")
                      + f"; a margem passa a {_v(C2['margem'])} V.",
                porque=("Margem maior que o ruído: o bit chega garantido." if C2["garantido"] else
                        "A margem ainda é menor que o ruído: continua sem garantia."),
                repare="É a mesma conta, com outro pior caso: escolher uma família com margem maior é uma das saídas "
                       "do projeto.",
                resultado="Garantido" if C2["garantido"] else "Não garantido", alt="A segunda saída na régua")
    P.aposta(f"o bit {nivel} chega garantido?", ["sim", "não"], certo="sim" if C["garantido"] else "não",
             revela_em=P.indice("margem"))
    return P, C


def eh_item_niveis(exemplos, item):
    """O item escolhido é um item de níveis de tensão (dados com "ruido")? Item desconhecido: False (o outro painel
    explica o erro)."""
    try:
        ex = escolher(exemplos, item)
    except Exception:
        return False
    return isinstance(ex.get("dados"), dict) and "ruido" in ex["dados"]


def resolver_niveis(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    d = dict(ex["dados"])
    for campo in ("saida_garante", "entrada_le", "ruido"):
        d[campo] = _num(d.get(campo), campo)
    P, C = painel_niveis(d, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or (
        "descobrir se o bit chega garantido comparando o ruído com a margem")
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"niveis": d, "contas": C, "exemplo": ex, "painel": P}


def meu_niveis(saida_garante="", entrada_le="", ruido="", nivel="1", ia=True, exemplos=None):
    from .cenario import ErroAluno
    if not any(str(x or "").strip() for x in (saida_garante, entrada_le, ruido)):
        from .cenario import caixa
        caixa("Preencha saida_garante (a pior tensão que a saída garante, por exemplo 2,4), entrada_le (a tensão a "
              "partir da qual a entrada lê 1, por exemplo 2,0) e ruido (por exemplo 0,5), e aperte ▶.", "info",
              "Como usar:")
        return None
    d = {"nivel": "0" if str(nivel).strip() == "0" else "1", "saida_garante": _num(saida_garante, "saida_garante"),
         "entrada_le": _num(entrada_le, "entrada_le"), "ruido": _num(ruido, "ruido")}
    if not 0 <= d["ruido"] <= 5 or not 0 <= d["saida_garante"] <= 5 or not 0 <= d["entrada_le"] <= 5:
        raise ErroAluno("Use tensões entre 0 e 5 V (a régua da aula vai de 0 a 5 V).")
    P, C = painel_niveis(d, "✏️", "Seu problema", "os dados que você digitou")
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"niveis": d, "contas": C, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_niveis(atual, resposta):
    """Aceita "garantido" / "não garantido" (ou sim / não) ou a tensão que chega na entrada (1,9)."""
    from .numeros import veredito
    from .cenario import caixa
    if not atual or "contas" not in atual:
        caixa("Primeiro escolha um item de níveis de tensão na caixa e aperte ▶; depois confira aqui.", "info",
              "Como usar:")
        return None
    C, d = atual["contas"], atual["niveis"]
    t = str(resposta or "").strip().lower()
    if not t:
        caixa("Digite a tensão que chega na entrada (por exemplo 1,9) ou a sua conclusão (garantido ou não "
              "garantido) e aperte ▶.", "info", "Como usar:")
        return None
    num = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*v?\s*", t)
    if num:
        v = float(num.group(1).replace(",", "."))
        if abs(v - C["chega"]) < 0.005:
            return veredito(True, f"Chegam {_v(C['chega'])} V na entrada.")
        dica = (f" Parece que você partiu de 5 V: a conta parte do pior caso que a saída garante, {_v(d['saida_garante'])} V."
                if abs(v - (5 - d["ruido"])) < 0.005 else "")
        return veredito(False, f"Chegam {_v(C['chega'])} V (você pôs {_v(v)} V).{dica}")
    nao = bool(re.search(r"\bn[aã]o\b|\bnao\b", t))
    sim = not nao and bool(re.search(r"garantid|\bsim\b|chega", t))
    if not (nao or sim):
        caixa("Não entendi: digite garantido, não garantido ou a tensão que chega (por exemplo 1,9).", "info",
              "Como usar:")
        return None
    if sim == C["garantido"]:
        return veredito(True, f"{'Garantido' if C['garantido'] else 'Não garantido'}. A margem é "
                              f"{_v(C['margem'])} V e o ruído, {_v(d['ruido'])} V.")
    return veredito(False, f"O certo é {'garantido' if C['garantido'] else 'não garantido'}. Compare a margem "
                           f"({_v(C['margem'])} V) com o ruído ({_v(d['ruido'])} V).")
