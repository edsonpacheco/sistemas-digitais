"""sd.desenho: figuras do curso (circuitos com schemdraw; mapas de Karnaugh, tabelas e formas de onda com matplotlib).

Funções públicas:
    circuito(expr, saida="Y", complementos_disponiveis=False, titulo=None) -> schemdraw.Drawing
        desenha a expressão como está escrita (cada operador vira uma porta; entradas repetidas
        aparecem repetidas). NAND/NOR com as duas entradas iguais = inversor feito de NAND/NOR.
    layout_mapa(variaveis) -> dict   arranjo do mapa de Karnaugh (2 a 5 variáveis; 5 = dois mapas)
    celula_do_mintermo(variaveis) -> dict  mintermo -> (mapa, linha, coluna)
    mapa_karnaugh(variaveis, valores, grupos=(), destaque=(), titulo="", indices=True) -> Figure
        valores: lista/dict mintermo -> 0, 1 ou "X"
        grupos: lista de dicts {"celulas": iterável de mintermos, "rotulo": str, "cor": cor (opcional),
                                "tracejado": bool (opcional)}
        destaque: mintermos a marcar com um círculo laranja (ex.: a célula que torna um grupo essencial)
        cor_destaque: cor do círculo (padrão: CORES["mudou"], o laranja "repare aqui")
    tabela_fig(tabela, destacar=(), titulo="") -> Figure   tabela-verdade como figura
    diagrama_tempo(sinais: dict nome -> lista de 0/1, titulo="") -> Figure
    exibir(obj)   mostra uma Figure ou Drawing no notebook (no terminal, não faz nada)
    CORES: a paleta única (dict): "um" verde, "zero" cinza, "mudou" laranja, "antes" amarelo, "depois" verde-claro,
           "irrelevante" laranja-escuro, "erro" vermelho, "info" azul, "grupos" lista de cores para grupos.
    circuito_em(ax, expr, saida="Y")             desenha o circuito dentro de um eixo do matplotlib
    tabela_em(ax, tabela, destacar=(), cor_destaque=CORES["erro_fundo"])   tabela-verdade colorida num eixo
    painel_expressao(expr, saida=None, destacar=()) -> Figure  (saida=None: um nome que não é entrada)   expressão + circuito + tabela-verdade lado a lado
    texto_colorido(ax, x, y, partes, tamanho=15)  partes = [(texto, cor_de_fundo ou None), ...]
    figura_passo(titulo, antes, marcas_antes, depois, marcas_depois, nota="", circuitos=True) -> Figure
        um passo de simplificação: etiqueta do teorema, antes/depois com a parte afetada colorida e os dois
        circuitos com o número de portas (o circuito encolhendo)
Ordem das linhas/colunas do mapa: código Gray (00, 01, 11, 10), a primeira variável é o bit mais significativo.
"""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams["svg.hashsalt"] = "sd"   # ids fixos no SVG: a mesma figura gera o mesmo arquivo
from matplotlib.patches import FancyBboxPatch, Circle

from .expr import (Var, Const, Not, And, Or, Xor, Nand, Nor, como_expr, formatar, _lista_vars, nome_saida,
                   variaveis as _vars_de, nome_de)

__all__ = ["circuito", "layout_mapa", "celula_do_mintermo", "mapa_karnaugh", "tabela_fig", "diagrama_tempo",
           "exibir", "CORES", "PALETA", "gray", "circuito_em", "tabela_em", "painel_expressao",
           "texto_colorido", "figura_passo", "partes_marcadas"]

# Paleta única do material (L1 e L2 usam a mesma; a mesma cor significa a mesma coisa em todo notebook)
CORES = {
    "um": "#2e9e44",           # 1 / ativo / ligado
    "um_fundo": "#e3f6e6",     # fundo de célula que vale 1
    "zero": "#9e9e9e",         # 0 / inativo
    "mudou": "#f28e1c",        # o que mudou neste passo
    "antes": "#ffe066",        # parte afetada, antes do passo (amarelo)
    "depois": "#b2f2bb",       # resultado do passo (verde-claro)
    "irrelevante": "#d2691e",  # X (irrelevante / don't care)
    "erro": "#d62728",         # onde a resposta do aluno discorda
    "erro_fundo": "#ffe0b8",   # linha discordante: fundo laranja-claro + marca "►" (não depende de verde × vermelho)
    "ok": "#2e9e44",
    "info": "#1f5fa8",         # caixas de explicação, títulos
    "texto": "#222222",
    "grupos": ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf", "#8c564b", "#e377c2",
               "#bcbd22", "#7f7f7f"],  # um grupo (de Karnaugh, de Quine) por cor
}
PALETA = CORES  # mesmo objeto, com o nome que o L2 procura


def exibir(obj):
    try:
        from IPython import get_ipython
        from IPython.display import display
        if get_ipython() is not None:
            display(obj)
    except Exception:
        pass


def _fig(w, h):
    fig = plt.figure(figsize=(w, h))
    plt.close(fig)  # o notebook mostra quando a figura é devolvida/exibida (evita figura repetida)
    return fig


# ----------------------------------------------------------------------------------------------
# Mapa de Karnaugh
# ----------------------------------------------------------------------------------------------
def gray(k):
    """Código Gray de k bits como lista de textos: gray(2) = ['00', '01', '11', '10']."""
    if k == 0:
        return [""]
    g = gray(k - 1)
    return ["0" + x for x in g] + ["1" + x for x in reversed(g)]


def layout_mapa(variaveis):
    vs = _lista_vars(variaveis)
    n = len(vs)
    if n == 2:
        mapa, lin, col = [], vs[:1], vs[1:]
    elif n == 3:
        mapa, lin, col = [], vs[:1], vs[1:]
    elif n == 4:
        mapa, lin, col = [], vs[:2], vs[2:]
    elif n == 5:
        mapa, lin, col = vs[:1], vs[1:3], vs[3:]
    else:
        raise ValueError("o mapa de Karnaugh aqui vai de 2 a 5 variáveis (5 = dois mapas de 4)")
    return {"variaveis": vs, "mapa": mapa, "linhas": lin, "colunas": col,
            "gray_mapa": gray(len(mapa)), "gray_lin": gray(len(lin)), "gray_col": gray(len(col))}


def celula_do_mintermo(variaveis):
    L = layout_mapa(variaveis)
    out = {}
    for a, gm in enumerate(L["gray_mapa"]):
        for r, gl in enumerate(L["gray_lin"]):
            for c, gc in enumerate(L["gray_col"]):
                out[int(gm + gl + gc, 2)] = (a, r, c)
    return out


def _corridas(pos, tamanho):
    """Divide posições (0..tamanho-1) em corridas contíguas, sem dar a volta."""
    pos = sorted(set(pos))
    runs, cur = [], [pos[0]]
    for p in pos[1:]:
        if p == cur[-1] + 1:
            cur.append(p)
        else:
            runs.append(cur)
            cur = [p]
    runs.append(cur)
    return runs


def _juntar(vs):
    """Rótulo das linhas/colunas do mapa: "AB", ou "T3 T2" quando os nomes de exibição têm mais de uma letra."""
    nomes = [nome_de(v) for v in vs]
    return (" " if any(len(n) > 1 for n in nomes) else "").join(nomes)


def mapa_karnaugh(variaveis, valores, grupos=(), destaque=(), titulo="", indices=True, legenda=True, cor_destaque=None):
    vs = _lista_vars(variaveis)
    L = layout_mapa(vs)
    cel = celula_do_mintermo(vs)
    if isinstance(valores, dict):
        val = {int(k): v for k, v in valores.items()}
    else:
        val = {i: v for i, v in enumerate(valores)}
    nm = len(L["gray_mapa"])
    R, C = len(L["gray_lin"]), len(L["gray_col"])
    largura = 2.2 + 1.0 * C
    extra = 2.4 if legenda and grupos else 0.0
    W = largura * nm + 0.3 * (nm - 1) + extra
    fig = _fig(W, 1.9 + 0.95 * R)
    axs = fig.subplots(1, nm, squeeze=False)[0]
    if extra:
        fig.subplots_adjust(left=0.02, right=1 - extra / W, top=0.86, bottom=0.03, wspace=0.08)
    for a, ax in enumerate(axs):
        ax.set_xlim(-1.25, C + 0.35)
        ax.set_ylim(R + 0.35, -1.25)
        ax.set_aspect("equal")
        ax.axis("off")
        # grade
        for r in range(R + 1):
            ax.plot([0, C], [r, r], color="#333", lw=1.2)
        for c in range(C + 1):
            ax.plot([c, c], [0, R], color="#333", lw=1.2)
        # cabeçalhos em Gray
        for c, g in enumerate(L["gray_col"]):
            ax.text(c + 0.5, -0.22, g, ha="center", va="bottom", fontsize=11, family="monospace")
        for r, g in enumerate(L["gray_lin"]):
            ax.text(-0.15, r + 0.5, g, ha="right", va="center", fontsize=11, family="monospace")
        ax.plot([-0.95, 0], [-0.95, 0], color="#333", lw=1)
        ax.text(-0.62, -0.18, _juntar(L["linhas"]), ha="center", va="center", fontsize=11, fontweight="bold",
                color="#444")
        ax.text(-0.18, -0.72, _juntar(L["colunas"]), ha="center", va="center", fontsize=11, fontweight="bold",
                color="#444")
        if nm > 1:
            ax.set_title(f"{nome_de(L['mapa'][0])} = {L['gray_mapa'][a]}", fontsize=12)
        # valores
        for m, (aa, r, c) in cel.items():
            if aa != a:
                continue
            v = val.get(m, 0)
            if v not in ("", None):   # "" ou None: célula em branco (o enunciado de um exercício, sem resposta)
                v = "X" if v not in (0, 1) else v
                cor = {1: CORES["um"], 0: CORES["zero"], "X": CORES["irrelevante"]}[v]
                ax.text(c + 0.5, r + 0.52, str(v), ha="center", va="center", fontsize=17,
                        fontweight="bold" if v == 1 else "normal", color=cor)
            if indices:
                ax.text(c + 0.93, r + 0.9, str(m), ha="right", va="bottom", fontsize=7.5, color="#777")
            if m in destaque:
                # destaque = "repare aqui": laranja com forma (círculo), nunca vermelho sobre o 1 verde
                ax.add_patch(Circle((c + 0.5, r + 0.52), 0.3, fill=False, ec=cor_destaque or CORES["mudou"], lw=3.0,
                                    zorder=5))
    # grupos
    for k, g in enumerate(grupos):
        cor = g.get("cor") or CORES["grupos"][k % len(CORES["grupos"])]
        folga = 0.07 + 0.045 * (k % 4)
        cels = [cel[m] for m in g["celulas"]]
        for a in sorted({x[0] for x in cels}):
            ax = axs[a]
            rows = [r for (aa, r, c) in cels if aa == a]
            cols = [c for (aa, r, c) in cels if aa == a]
            rr, cc = _corridas(rows, R), _corridas(cols, C)
            for run_r in rr:
                for run_c in cc:
                    y0, y1 = run_r[0] + folga, run_r[-1] + 1 - folga
                    x0, x1 = run_c[0] + folga, run_c[-1] + 1 - folga
                    # pedaço que dá a volta: estica para fora da borda
                    if len(rr) > 1:
                        if run_r[0] == 0:
                            y0 = -0.16
                        if run_r[-1] == R - 1:
                            y1 = R + 0.16
                    if len(cc) > 1:
                        if run_c[0] == 0:
                            x0 = -0.16
                        if run_c[-1] == C - 1:
                            x1 = C + 0.16
                    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                                boxstyle="round,pad=0,rounding_size=0.25",
                                                fill=True, fc=matplotlib.colors.to_rgba(cor, 0.10),
                                                ec=cor, lw=2.6, ls="--" if g.get("tracejado") else "-",
                                                zorder=4, clip_on=False))
    if legenda and grupos:
        txt = [(g.get("rotulo", ""), g.get("cor") or CORES["grupos"][k % len(CORES["grupos"])]) for k, g in enumerate(grupos)]
        y = 0.86
        x = 1 - extra / W + 0.15 / W
        fig.text(x, 0.95, "grupos:", ha="left", va="top", fontsize=10, color="#444")
        for t, cor in txt:
            if t:
                fig.text(x, y, "▬ " + t, ha="left", va="top", fontsize=11, color=cor, fontweight="bold")
                y -= 0.075
    if titulo:
        fig.suptitle(titulo, fontsize=12)
    if not extra:
        fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------------------------
# Tabela e formas de onda
# ----------------------------------------------------------------------------------------------
def tabela_fig(tabela, destacar=(), titulo=""):
    cab = ["linha"] + tabela.variaveis + tabela.nomes
    linhas = [[str(i)] + [str(b) for b in ent] + [str(s) for s in sai] for i, ent, sai in tabela.linhas]
    fig = _fig(0.6 * len(cab) + 0.6, 0.3 * (len(linhas) + 1) + (0.4 if titulo else 0.1))
    ax = fig.add_subplot(111)
    tabela_em(ax, tabela, destacar=destacar)
    if titulo:
        ax.set_title(titulo)
    return fig


def tabela_em(ax, tabela, destacar=(), cor_destaque=None, fonte=10):
    """Tabela-verdade colorida: 1 em verde, 0 em cinza, X em laranja; linhas em `destacar` com fundo laranja-claro e "►"."""
    cor_destaque = cor_destaque or CORES["erro_fundo"]
    cab = ["linha"] + [nome_de(v) for v in tabela.variaveis] + list(tabela.nomes)
    linhas = [[str(i)] + [str(b) for b in ent] + [str(s) for s in sai] for i, ent, sai in tabela.linhas]
    ax.axis("off")
    t = ax.table(cellText=linhas, colLabels=cab, loc="center", cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(fonte)
    nv = len(tabela.variaveis)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#bbb")
        if r == 0:
            cell.set_text_props(fontweight="bold")
            cell.set_facecolor("#e8eef7")
            if c > nv:
                cell.set_facecolor("#d9e2f0")
            continue
        v = linhas[r - 1][c]
        if c == 0:
            cell.get_text().set_color("#888")
        elif v == "1":
            cell.get_text().set_color(CORES["um"])
            cell.get_text().set_fontweight("bold")
            if c > nv:
                cell.set_facecolor(CORES["um_fundo"])
        elif v == "0":
            cell.get_text().set_color(CORES["zero"])
        else:
            cell.get_text().set_color(CORES["irrelevante"])
            cell.get_text().set_fontweight("bold")
        if r - 1 in destacar:
            cell.set_facecolor(cor_destaque)
            if c == 0:  # a marca de forma: a linha destacada não depende só da cor
                cell.get_text().set_text("► " + linhas[r - 1][0])
                cell.get_text().set_color(CORES["mudou"])
                cell.get_text().set_fontweight("bold")
    return t


def diagrama_tempo(sinais: dict, titulo=""):
    """Formas de onda: sinais = {"A": [0,1,1,0], "B": [...], "Y": [...]} (um valor por intervalo)."""
    nomes = list(sinais)
    n = max(len(v) for v in sinais.values())
    fig = _fig(1.0 + 0.55 * n, 0.75 * len(nomes) + 0.6)
    ax = fig.add_subplot(111)
    for k, nome in enumerate(nomes):
        v = list(sinais[nome])
        base = (len(nomes) - 1 - k) * 1.5
        xs, ys = [], []
        for t, b in enumerate(v):
            xs += [t, t + 1]
            ys += [base + 0.9 * b, base + 0.9 * b]
        ax.plot(xs, ys, lw=2, color=CORES["grupos"][k % len(CORES["grupos"])])
        ax.text(-0.3, base + 0.45, nome, ha="right", va="center", fontsize=12, fontweight="bold")
    for t in range(n + 1):
        ax.axvline(t, color="#ddd", lw=0.8, zorder=0)
    ax.set_xlim(-1.2, n + 0.2)
    ax.set_yticks([])
    ax.set_xticks([t + 0.5 for t in range(n)])
    ax.set_xticklabels([str(t) for t in range(n)])
    ax.set_xlabel("intervalo de tempo")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    if titulo:
        ax.set_title(titulo)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------------------------
# Circuito (schemdraw)
# ----------------------------------------------------------------------------------------------
def _inversor_de(n):
    """NAND(x, x) ou NOR(x, x): inversor feito com NAND/NOR."""
    return isinstance(n, (Nand, Nor)) and len(n.filhos) >= 2 and all(f == n.filhos[0] for f in n.filhos)


def circuito(expr, saida=None, complementos_disponiveis=False, titulo=None):
    """Desenha o circuito da expressão (como está escrita). Devolve um schemdraw.Drawing.
    saida: nome do fio de saída; se for None ou colidir com uma entrada, usa um nome livre (F, S, Y...)."""
    import schemdraw
    import schemdraw.logic as logic
    import schemdraw.elements as elm

    e = como_expr(expr)
    saida = nome_saida(_vars_de(e), saida)
    ESP, DX = 1.15, 3.1

    def folha(n):
        return isinstance(n, (Var, Const)) or (complementos_disponiveis and isinstance(n, Not)
                                                and isinstance(n.x, Var))

    def filhos_desenho(n):
        if folha(n):
            return []
        if _inversor_de(n):
            return [n.filhos[0]]
        return list(n.filhos)

    def prof(n):
        fs = filhos_desenho(n)
        return 0 if not fs else 1 + max(prof(f) for f in fs)

    P = prof(e)
    slot = [0]
    pos = {}

    def arranjar(n, nivel):
        fs = filhos_desenho(n)
        if not fs:
            y = -slot[0] * ESP
            slot[0] += 1
            pos[id(n)] = (None, y, nivel)
            return y
        ys = [arranjar(f, nivel + 1) for f in fs]
        y = (ys[0] + ys[-1]) / 2
        pos[id(n)] = (-(nivel) * DX, y, nivel)
        return y

    if folha(e):
        arranjar(e, 0)
    else:
        arranjar(e, 0)
    x_folha = -(P) * DX - 1.0

    d = schemdraw.Drawing(show=False)
    d.config(fontsize=13)
    if titulo:
        d.add(elm.Label().at((x_folha, ESP)).label(titulo, loc="center", halign="left"))

    def porta(n):
        if isinstance(n, Not):
            return logic.Not()
        if _inversor_de(n):
            return (logic.Nand if isinstance(n, Nand) else logic.Nor)(inputs=2)
        k = len(n.filhos)
        cls = {And: logic.And, Or: logic.Or, Xor: logic.Xor, Nand: logic.Nand, Nor: logic.Nor}[type(n)]
        return cls(inputs=k)

    def desenhar(n):
        """Desenha n e devolve o ponto da sua saída."""
        x, y, nivel = pos[id(n)]
        if x is None:  # entrada
            nome = formatar(n)
            d.add(elm.Dot(open=True).at((x_folha, y)).label(nome, loc="left"))
            return (x_folha, y)
        fs = filhos_desenho(n)
        if isinstance(n, Not):
            g = d.add(logic.Not().at((x - 1.6, y)).to((x, y)))
            saida_g, entradas = g.end, [g.start]
        else:
            g = d.add(porta(n).anchor("out").at((x, y)))
            saida_g = g.out
            entradas = [getattr(g, f"in{k + 1}") for k in range(2 if _inversor_de(n) else len(n.filhos))]
        if _inversor_de(n):
            p = desenhar(fs[0])
            xj = entradas[0][0] - 0.45
            d.add(elm.Line().at(p).to((xj, p[1])))
            d.add(elm.Dot().at((xj, p[1])))
            for q in entradas:
                d.add(elm.Line().at((xj, p[1])).to((xj, q[1])))
                d.add(elm.Line().at((xj, q[1])).to(q))
            return saida_g
        nfs = len(fs)
        for k, (f, q) in enumerate(zip(fs, entradas)):
            p = desenhar(f)
            if abs(p[1] - q[1]) < 1e-6:
                d.add(elm.Line().at(p).to(q))
            else:
                # degrau vertical em x diferente para cada entrada (os fios não se sobrepõem)
                dist = min(k, nfs - 1 - k)
                xj = q[0] - 0.35 - 0.3 * dist
                d.add(elm.Line().at(p).to((xj, p[1])))
                d.add(elm.Line().at((xj, p[1])).to((xj, q[1])))
                d.add(elm.Line().at((xj, q[1])).to(q))
        return saida_g

    out = desenhar(e)
    d.add(elm.Line().at(out).right(0.8).label(saida, loc="right"))
    return d


# ----------------------------------------------------------------------------------------------
# Painéis visuais (expressão + circuito + tabela; passo de simplificação)
# ----------------------------------------------------------------------------------------------
def circuito_em(ax, expr, saida=None, complementos_disponiveis=False):
    d = circuito(expr, saida=saida, complementos_disponiveis=complementos_disponiveis)
    d.draw(show=False, canvas=ax)
    ax.set_aspect("equal")
    ax.axis("off")
    return ax


def painel_expressao(expr, saida=None, destacar=(), titulo=None):
    """A expressão, o circuito e a tabela-verdade lado a lado (os 1 em verde)."""
    from .tabela import tabela_verdade
    e = como_expr(expr)
    saida = nome_saida(_vars_de(e), saida)
    tab = tabela_verdade({saida: e})
    n = len(tab.variaveis)
    alt = max(3.0, 0.32 * (2 ** n + 2))
    fig = _fig(11, alt)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.6, 1])
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    circuito_em(ax1, e, saida=saida)
    ax1.set_title("o circuito", fontsize=11, color=CORES["info"])
    tabela_em(ax2, tab, destacar=destacar, cor_destaque="#fff3b0")
    ax2.set_title("a tabela-verdade (1 em verde)", fontsize=11, color=CORES["info"])
    fig.suptitle(titulo or f"{saida} = {formatar(e)}", fontsize=15, fontweight="bold")
    return fig


def partes_marcadas(expr, marcas):
    """Divide a expressão escrita em pedaços (texto, marcado?)."""
    s = formatar(expr, marcas, abre="\x01", fecha="\x02")
    partes, cur, dentro = [], "", False
    for ch in s:
        if ch == "\x01":
            if cur:
                partes.append((cur, dentro))
            cur, dentro = "", True
        elif ch == "\x02":
            if cur:
                partes.append((cur, dentro))
            cur, dentro = "", False
        else:
            cur += ch
    if cur:
        partes.append((cur, dentro))
    return partes


def texto_colorido(ax, x, y, partes, tamanho=15, ha="left"):
    """Escreve pedaços de texto lado a lado; cada pedaço pode ter cor de fundo (None = sem fundo)."""
    fig = ax.figure
    try:
        rend = fig.canvas.get_renderer()
    except Exception:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        rend = FigureCanvasAgg(fig).get_renderer()
    objs = []
    xx = x
    for txt, fundo in partes:
        kw = dict(fontsize=tamanho, family="DejaVu Sans Mono", va="center", ha="left", transform=ax.transAxes)
        if fundo:
            kw["bbox"] = dict(boxstyle="round,pad=0.15", fc=fundo, ec="none")
        t = ax.text(xx, y, txt, **kw)
        bb = t.get_window_extent(renderer=rend).transformed(ax.transAxes.inverted())
        xx += bb.width
        objs.append(t)
    if ha == "center":
        larg = xx - x
        for t in objs:
            px, py = t.get_position()
            t.set_position((px - larg / 2, py))
    return xx


def figura_passo(titulo, antes, marcas_antes, depois, marcas_depois, nota="", circuitos=True):
    from .expr import portas as _portas, literais as _lit
    antes, depois = como_expr(antes), como_expr(depois)
    grandes = _lit(antes) > 14
    com_circ = circuitos and not grandes
    fig = _fig(11, 5.6 if com_circ else 2.3)
    if com_circ:
        gs = fig.add_gridspec(2, 2, height_ratios=[1, 2.4])
        axt = fig.add_subplot(gs[0, :])
    else:
        axt = fig.add_subplot(111)
    axt.axis("off")
    axt.text(0.0, 0.92, titulo, fontsize=13, fontweight="bold", color="white", va="center", transform=axt.transAxes,
             bbox=dict(boxstyle="round,pad=0.35", fc=CORES["info"], ec="none"))
    axt.text(0.0, 0.55, "antes:", fontsize=12, va="center", color="#555", transform=axt.transAxes)
    texto_colorido(axt, 0.09, 0.55, [(t, CORES["antes"] if m else None) for t, m in partes_marcadas(antes, marcas_antes)])
    axt.text(0.0, 0.2, "depois:", fontsize=12, va="center", color="#555", transform=axt.transAxes)
    texto_colorido(axt, 0.09, 0.2, [(t, CORES["depois"] if m else None) for t, m in partes_marcadas(depois, marcas_depois)])
    if nota:
        axt.text(1.0, 0.92, nota, fontsize=10, color="#555", ha="right", va="center", transform=axt.transAxes)
    if com_circ:
        pa, pd = _portas(antes), _portas(depois)
        a1, a2 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
        for ax, e, p, nome in ((a1, antes, pa, "antes"), (a2, depois, pd, "depois")):
            if isinstance(e, (Var, Const)):
                ax.axis("off")
                ax.text(0.5, 0.5, f"só um fio: {formatar(e)}\n(nenhuma porta)", ha="center", va="center",
                        fontsize=12, transform=ax.transAxes)
            else:
                circuito_em(ax, e, saida=nome_saida(sorted(set(_vars_de(antes)) | set(_vars_de(depois)))))
            ax.set_title(f"circuito {nome}: {p['total']} {'porta' if p['total'] == 1 else 'portas'}, {_lit(e)} "
                         f"{'literal' if _lit(e) == 1 else 'literais'}", fontsize=11,
                         color=CORES["mudou"] if nome == "depois" and pd["total"] < pa["total"] else "#444")
    return fig
