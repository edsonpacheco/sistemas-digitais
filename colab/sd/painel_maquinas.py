"""sd.painel_maquinas: o painel do nb15_maquinas (máquinas de estados, detectores e geradores, aulas 23 e 24).

    resolver_maquinas(exemplos, item, ia=True) -> ATUAL
    meu_maquinas(o_que, padrao, sobreposicao, entrada, ia=True, exemplos=None) -> ATUAL | None
    explorar_maquinas(ATUAL, simular_com, comecar_em)   a máquina do item atual com a SUA entrada e/ou outro estado inicial
    conferir_maquinas(ATUAL, resposta)    "D0 = X" (equação), "4, 7" (bordas com Z = 1) ou "S1, S2, S0" (estados)
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
O painel segue o roteiro de projeto da aula 23 (1. diagrama, 2. tabela de estados, 3. codificação, 4. mapas e
equações, 5. circuito, 6. simular); a simulação é um passo só, com a trajetória inteira. Três tipos de item: detector
de sequência, gerador de sequência e máquina dada pela tabela (catraca, semáforo). Nomes da aula: Q1, Q0, D1, D0 e
as entradas do exemplo (X, B, F, E, C).
"""
from __future__ import annotations

import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_maquinas", "meu_maquinas", "explorar_maquinas", "conferir_maquinas", "painel_maquinas",
           "ver_erro_sobreposicao", "CHAVES",
           "SECAO_CHAVE", "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Máquinas de estados: um circuito que lembra em que ponto da tarefa está"
COTIDIANO = "catraca do metrô, semáforo que espera o carro, botão do elevador, fila do caixa, procurar uma palavra letra a letra"
CHAVES = ["enunciado", "tente", "construcao", "diagrama", "tabela_estados", "moore_mealy", "codificacao", "codificacoes",
          "mapa:<nome>", "equacoes", "circuito", "simulacao", "nao_usados", "lfsr", "final"]
SECAO_CHAVE = {2: "diagrama", 3: "moore_mealy", 4: "codificacao", 5: "mapa", 6: "simulacao", 7: "construcao",
               8: "diagrama"}
CAMPOS_MEU = [
    ("o_que", "detector Moore, detector Mealy, gerador ou máquina (tabela de estados)"),
    ("padrao", "a sequência de bits a detectar ou a gerar (1011); na máquina, a tabela de estados: cada estado, as "
               "saídas de Moore entre colchetes e as setas (TRAVADA [LIBERA=0]: F -> LIBERADA, E -> TRAVADA, - -> "
               "TRAVADA; LIBERADA [LIBERA=1]: F -> LIBERADA, E -> TRAVADA, - -> LIBERADA); na Mealy, a saída na seta "
               "(S0: 1 -> S1 / Z=0, 0 -> S0 / Z=0; ...)"),
    ("sobreposicao", "marque se uma ocorrência pode aproveitar o final da anterior (só no detector)"),
    ("entrada", "o que chega, borda a borda: bits no detector (0101101101), as entradas na máquina (E F E E F); o "
                "gerador não tem entrada"),
    ("codificacao", "binária (o padrão), Gray ou one-hot: o código de cada estado, na ordem da tabela"),
    ("entrada_e_onda", "marque se a entrada é a forma de onda da aula (4 caracteres por período, borda de subida em "
                       "t = 2, 6, 10, ...), e não um valor por borda"),
]
MODOS = {"binária": "binaria", "binaria": "binaria", "gray": "gray", "one-hot": "one-hot", "onehot": "one-hot"}


NOTA_EXEMPLO = "o detector de 1011, para copiar"


def _so_bits(valor, campo, exemplo):
    """Os bits de um campo da célula ✏️, sem espaços nem vírgulas; erro em português se houver outro caractere."""
    t = re.sub(r"[\s,]", "", str(valor or ""))
    if not t or set(t) - {"0", "1"}:
        raise ErroAluno(f"No campo {campo}, use só 0 e 1 (por exemplo {exemplo}); veio '{valor}'.")
    return t


def _mapa(vs, m, x, nome):
    from .kmap import karnaugh
    fig = karnaugh(vs, m, x).figura(6)
    fig.suptitle(f"Mapa de {nome}: os grupos escolhidos", fontsize=12)
    return fig


def _tente(P, lista):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito="Este é um exercício da lista. Desenhe o diagrama e simule no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


def _montar(d):
    """A máquina (detector, gerador ou geral), os passos de construção, a entrada a simular e o projeto."""
    from .sequencial import (MaquinaGeral, detector_sequencia, gerador_sequencia, amostrar_nas_bordas, onda)
    from .sequencial import _codigos_padrao
    ff = str(d.get("ff", "D")).upper()
    cod = d.get("codificacao") or d.get("codigos")
    modo = d.get("_modo")
    try:
        if d.get("transicoes") or (d.get("estados") and not d.get("detectar")):
            G = MaquinaGeral(d)
            ent = G.sequencia_dada() or G.sequencia_padrao()
            return {"tipo": "geral", "M": G, "construcao": G.passos_construcao(), "entrada": ent,
                    "P": G.projetar(ff, modo) if modo else G.projetar(ff), "ff": ff, "padrao": None, "sobre": None,
                    "modo": modo}
    except ValueError as e:
        raise ErroAluno(f"Não consegui montar a máquina: {e}.") from None
    por_modo = lambda M: {k: int(v, 2) for k, v in _codigos_padrao(M.estados, modo).items()}
    if d.get("gerar"):
        pad = "".join(str(b) for b in onda(str(d["gerar"])))
        M, ps = gerador_sequencia(pad)
        return {"tipo": "gerador", "M": M, "construcao": ps, "entrada": None,
                "P": M.projetar(ff, por_modo(M)) if modo else M.projetar(ff), "ff": ff, "padrao": pad, "sobre": None,
                "modo": modo}
    if not d.get("detectar"):
        raise ErroAluno("Este item não diz o que a máquina faz (detectar, gerar ou a tabela de estados).")
    pad = "".join(str(b) for b in onda(str(d["detectar"])))
    tipo = str(d.get("tipo", "Moore")).lower()
    sobre = bool(d.get("sobreposicao", True))
    M, ps = detector_sequencia(pad, tipo, sobre)
    if d.get("B") and not d.get("entrada"):
        ent = "".join(map(str, amostrar_nas_bordas(d["B"])[0]))
    else:
        ent = str(d.get("entrada") or ("0" + pad + pad[1:] + "0" + pad))
    if modo:
        Pj = M.projetar(ff, por_modo(M))
    elif cod and set(cod) == set(M.estados):
        Pj = M.projetar(ff, {k: int(v, 2) for k, v in cod.items()})
    else:
        Pj = M.projetar(ff)
    return {"tipo": "detector", "M": M, "construcao": ps, "entrada": ent, "P": Pj, "ff": ff, "padrao": pad,
            "sobre": sobre, "moore": tipo == "moore", "modo": modo}


def _avisos(R, sim):
    """Números das bordas em que o padrão fecha (contadas a partir de 1), como na aula: a Mealy dá Z = 1
    enquanto o último bit está no fio, antes da borda que o lê; a Moore, no estado em que entra nessa borda.
    Contar a Moore pelo período em que Z já está alto daria uma borda a mais e perderia a última."""
    M = R["M"]
    if M.tipo == "moore":
        return [o["t"] + 1 for o in sim if M.saidas[o["proximo"]] == 1]
    return [o["t"] + 1 for o in sim if o["z"] == 1]


def _frase_avisos(R, uns):
    """'Z = 1 depois das bordas 4, 7 e 10' (Moore) ou 'Z = 1 nas bordas 3 e 5' (Mealy): a contagem da aula."""
    if not uns:
        return "Z não vale 1 em nenhuma borda"
    if R["M"].tipo == "moore":
        return ("Z = 1 depois da borda " if len(uns) == 1 else "Z = 1 depois das bordas ") + _lista(uns)
    return ("Z = 1 na borda " if len(uns) == 1 else "Z = 1 nas bordas ") + _lista(uns)


def erro_sobreposicao(padrao, entrada, tipo="moore"):
    """As linhas da tabela do slide "As setas de volta: onde se erra": borda, X, Z certo e Z com tudo para S0."""
    from .sequencial import detector_sequencia, detector_ingenuo
    certa, _ = detector_sequencia(padrao, tipo, True)
    ing = detector_ingenuo(padrao, tipo)
    R = {"M": certa}
    zc, zi = set(_avisos(R, certa.simular(entrada))), set(_avisos({"M": ing}, ing.simular(entrada)))
    return sorted(zc), sorted(zi)


def ver_erro_sobreposicao():
    """A célula "Veja o erro comum acontecer": o detector certo contra o que manda todo bit que não avança para S0,
    primeiro com os números do slide da aula 24 (101) e depois com o 1011."""
    from .explica import mostrar_html
    casos = [("101", "1010110100101", "moore", "o detector de 101 do slide «As setas de volta: onde se erra»"),
             ("1011", "101011", "mealy", "o detector de 1011 (Mealy)")]
    html, texto = [], []
    for pad, ent, tipo, nome in casos:
        zc, zi = erro_sobreposicao(pad, ent, tipo)
        perdidas = [b for b in zc if b not in zi]
        n = len(ent)
        lin = [["X"] + list(ent),
               ["Z certo"] + [int(b in zc) for b in range(1, n + 1)],
               ["Z com tudo para S0 (a «ingênua»)"]
               + [("perdeu" if b in perdidas else int(b in zi)) for b in range(1, n + 1)]]
        frase = (f"A máquina errada perde {_pl(len(perdidas), 'a ocorrência da borda', 'as ocorrências das bordas')} "
                 f"{_lista(perdidas)}." if perdidas else "Nesta entrada as duas dão o mesmo Z.")
        html.append(f"<p><b>{nome[0].upper() + nome[1:]}</b>, entrada {ent}. {frase}</p>"
                    + tabela_html(["borda"] + [str(b) for b in range(1, n + 1)], lin, {2: "repare"}))
        texto.append(f"{nome}, entrada {ent}: bordas com Z = 1 na máquina certa: {_lista(zc)}; na que manda tudo "
                     f"para S0 (a «ingênua»): {_lista(zi) or 'nenhuma'}. {frase}")
    html.append("<p>Por quê: um bit que não avança pode deixar um pedaço útil. A pergunta certa é: qual é o maior "
                "final do que já chegou que ainda é começo do padrão?</p>")
    mostrar_html("<div style=\"font:15px/1.45 system-ui,Arial,sans-serif;color:#1b1b1b;background:#fff;"
                 "padding:6px 10px;max-width:1000px\">" + "".join(html) + "</div>", "\n".join(texto))
    return None


def _sim(R):
    M, ent = R["M"], R["entrada"]
    return M.simular(ent, None if ent else 2 * len(M.estados))


def painel_maquinas(d, codigo="", titulo="", origem="", contexto="", secao="", lista=False):
    from .sequencial import (detector_sequencia, desenhar_trajetoria, ondas_maquina, ondas_geral, diagrama_causa,
                             diagrama_tempo, amostrar_nas_bordas, ocorrencias, nome_ff, renomear_expr, lfsr,
                             _codigos_padrao)
    from .numeros import desenhar_grade
    import matplotlib.pyplot as plt
    R = _montar(d)
    M, Pj, tipo = R["M"], R["P"], R["tipo"]
    NOMES, VQ, EQ = Pj.extra["nomes"], Pj.extra["nomes_estado"], Pj.extra["eq_texto"]
    sec = int(re.match(r"\s*(\d+)", str(secao or "0")).group(1)) if re.match(r"\s*\d", str(secao or "")) else 0
    if tipo == "detector":
        dados = (f"detector de {R['padrao']} ({'Moore' if R['moore'] else 'Mealy'}, "
                 f"{'com' if R['sobre'] else 'sem'} sobreposição); entrada {R['entrada']}; flip-flops {R['ff']}.")
    elif tipo == "gerador":
        dados = f"gerador de {R['padrao']}, repetido sem parar; flip-flops {R['ff']}."
    else:
        dados = (f"máquina de {'Moore' if M.tipo == 'moore' else 'Mealy'} com os estados {_lista(M.estados)}; "
                 f"entradas {_lista(M.nomes_ent)}; sequência de entradas: {' '.join(map(str, R['entrada']))}.")
    P = Painel(codigo, titulo, origem, contexto, dados)
    # enunciado
    if tipo == "detector":
        if d.get("B") and not d.get("entrada"):
            bits, clk, eds = amostrar_nas_bordas(d["B"])
            fig = diagrama_tempo({"CLK": clk, "B": d["B"]}, eds, "a entrada B; em cada borda vale o valor de antes").figure
            ext = f" Na escala da aula ({d.get('unidade', '1 caractere = 1/4 do período')}), os bits lidos nas bordas são {R['entrada']}."
        else:
            fig = diagrama_tempo({"X": R["entrada"]}, None, "os bits que chegam pelo fio, um por borda do clock").figure
            ext = ""
        P.passo("O problema", fig, chave="enunciado",
                feito=f"Bits chegam por um fio, um a cada borda do clock; a máquina deve avisar (Z = 1) quando aparecer "
                      f"{R['padrao']}." + ext,
                porque="Para reconhecer uma sequência, o circuito precisa lembrar o que já chegou: é uma **máquina de "
                       "estados**.",
                repare=f"{'Com' if R['sobre'] else 'Sem'} **sobreposição**: "
                       + ("uma ocorrência pode aproveitar o final da anterior." if R["sobre"] else
                          "depois de encontrar o padrão, a máquina recomeça do zero."))
    elif tipo == "gerador":
        P.passo("O problema", desenhar_grade([list(R["padrao"])], None, "o padrão a repetir", legenda=False).figure,
                chave="enunciado", feito=f"A saída Z deve repetir {R['padrao']} sem parar, um bit por borda do clock.",
                porque="Sem entrada, a máquina só anda de estado em estado, um a cada borda do clock.",
                repare=f"O padrão tem {len(R['padrao'])} bits: a máquina precisa de {len(R['padrao'])} estados.")
    else:
        P.passo("O problema", None, chave="enunciado",
                corpo_html=tabela_html(["borda"] + [str(k + 1) for k in range(len(R["entrada"]))],
                                       [["entrada"] + [str(e) for e in R["entrada"]]]),
                feito=f"A máquina tem {len(M.estados)} estados ({_lista(M.estados)}) e as entradas "
                      f"{_lista(M.nomes_ent)}; a tabela mostra a sequência de entradas a simular.",
                porque="O que a máquina faz depende do estado em que está **e** do que chega.",
                repare="Como a catraca: o mesmo empurrão faz coisas diferentes conforme ela está travada ou liberada.")
    _tente(P, lista)
    if tipo == "detector":
        k = len(R["padrao"])
        lin = [[f"S{i}", R["padrao"][:i] or "(nada)"] for i in range(len(M.estados))]
        P.passo("O estado é quanto do padrão já vi", None, chave="construcao", secao="7",
                corpo_html=tabela_html(["estado", "já recebi"], lin, {len(lin) - 1: "ok"} if R["moore"] else {}),
                feito=f"S{{i}} quer dizer 'os últimos i bits são os i primeiros de {R['padrao']}'.".replace("{i}", "i"),
                porque="Com o bit certo, avançamos; com o bit errado, vamos para o maior começo do padrão que ainda casa "
                       "com o que chegou (nem sempre S0).",
                repare=(f"Na Moore há um estado a mais, S{k}: 'encontrei' (Z = 1)." if R["moore"] else
                        "Na Mealy o 'encontrei' fica na seta que completa o padrão."))
    P.passo("Etapa 1: o diagrama de estados", M.desenhar().figure, chave="diagrama", secao="2",
            alt="O diagrama de estados",
            feito="Uma bolinha por **estado** e uma **seta** por transição, com a entrada que a provoca.",
            porque=f"Na **máquina de {'Moore' if M.tipo == 'moore' else 'Mealy'}**, a saída fica "
                   + ("no estado." if M.tipo == "moore" else "na seta (entrada/saída)."),
            repare=f"A seta solta aponta o estado inicial, {M.inicial}.")
    P.passo("Etapa 2: a tabela de estados", None, chave="tabela_estados", secao="2",
            corpo_html=tabela_html(M.cabecalho(), M.tabela()),
            feito="A mesma informação em linhas: estado atual e entrada → próximo estado e saída.",
            porque="A **tabela de estados** é o diagrama escrito para o projeto.",
            repare=("Combinações que nunca acontecem (por exemplo, duas entradas em 1 ao mesmo tempo) ficam X."
                    if tipo == "geral" else "Confira cada linha no diagrama do passo anterior."))
    if tipo == "detector" and (sec == 3 or d.get("comparar_com")):
        mo, _ = detector_sequencia(R["padrao"], "moore", R["sobre"])
        me, _ = detector_sequencia(R["padrao"], "mealy", R["sobre"])
        fig, axs = plt.subplots(2, 1, figsize=(10, 6.5))
        mo.desenhar(ax=axs[0], titulo=f"Moore: {len(mo.estados)} estados")
        me.desenhar(ax=axs[1], titulo=f"Mealy: {len(me.estados)} estados")
        fig.tight_layout()
        so, mk, _ = ondas_maquina(mo, None, R["entrada"])
        se, _, _ = ondas_maquina(me, None, R["entrada"])
        ax = diagrama_causa({"CLK": so["CLK"], "X": se["X"], "Z (Moore)": so["Z"], "Z (Mealy)": se["Z"]}, mk,
                            ["Z (Moore)", "Z (Mealy)"], "quando cada uma avisa")
        P.passo("Moore × Mealy", [fig, ax.figure], chave="moore_mealy", secao="3",
                feito=f"A Mealy usa {len(me.estados)} estados e a Moore, {len(mo.estados)}; na mesma entrada, a Mealy "
                      f"avisa antes da borda que lê o último bit, e a Moore logo depois dela.",
                porque="Na Moore a saída é do estado e só muda na borda; na Mealy ela depende da entrada e aparece assim "
                       "que o bit chega.",
                repare="Moore dá saída estável; Mealy responde antes.")
    cod = Pj.extra["codigos"]
    k = len(VQ)
    lin = [[s] + list(format(c, f"0{k}b")) for s, c in cod.items()] + \
          [["(não usado)"] + list(format(c, f"0{k}b")) for c in Pj.extra["livres"]]
    P.passo("Etapa 3: codificar os estados", desenhar_grade(lin, ["estado"] + VQ, "cada estado e o seu código",
                                                            destaque_linhas=set(range(len(cod), len(lin))),
                                                            legenda=False).figure,
            chave="codificacao", secao="4",
            feito="Cada estado ganhou um código: " + ", ".join(f"{s} = {format(c, f'0{k}b')}" for s, c in cod.items())
                  + ".",
            porque=f"Os flip-flops só guardam bits: {len(M.estados)} estados pedem {k} flip-flops ({', '.join(VQ)}).",
            repare=(f"Os códigos {_lista([format(c, f'0{k}b') for c in Pj.extra['livres']])} não são usados: viram X."
                    if Pj.extra["livres"] else "Todos os códigos são usados."))
    if sec == 4:
        lin2 = []
        for modo in ("binaria", "gray", "one-hot"):
            if tipo == "geral":
                p2 = M.projetar(R["ff"], modo)
            else:
                p2 = M.projetar(R["ff"], {s: int(v, 2) for s, v in _codigos_padrao(M.estados, modo).items()})
            c2 = p2.extra["custo"]
            lin2.append([modo, len(p2.extra["variaveis"]), c2[0], c2[1]])
        best = min(range(3), key=lambda i: (lin2[i][3], lin2[i][1]))
        P.passo("Binária, Gray ou one-hot", None, chave="codificacoes", secao="4",
                corpo_html=tabela_html(["codificação", "flip-flops", "equações com lógica", "letras"], lin2, {best: "ok"}),
                feito="A mesma máquina com três **codificações**.",
                porque="**Gray**: cada seta muda um bit; **one-hot**: um flip-flop por estado, lógica mais simples.",
                repare="Com poucos flip-flops (CIs), binária ou Gray; com flip-flops de sobra (FPGA), one-hot.")
    nomes_eq = list(Pj.extra["mapas"])
    saidas_eq = [nm for nm in nomes_eq if nm in Pj.extra.get("saidas", [])]
    if len(saidas_eq) > 2:       # muitas saídas (semáforo): os mapas delas num passo só
        nomes_eq = [nm for nm in nomes_eq if nm not in saidas_eq]
    for j, nm in enumerate(nomes_eq, 1):
        m, x, vs = Pj.extra["mapas"][nm]
        ne = nome_ff(nm, NOMES)
        fig = _mapa([NOMES.get(v, v) for v in vs], m, x, ne) if 2 <= len(vs) <= 5 else None
        P.passo(f"Etapa 4: o mapa de {ne} ({j} de {len(nomes_eq)})", fig, chave=f"mapa:{ne}", secao="5",
                feito=f"O mapa de {ne} usa {', '.join(NOMES.get(v, v) for v in vs)}: 1 em {_lista(m) or '(nenhum)'}"
                      + (f", X em {_lista(x)}." if x else "."),
                porque=("Com flip-flop D, a entrada é o próximo valor do bit; os X vêm das combinações que não acontecem."
                        if nm not in Pj.extra.get("saidas", ["Z"]) else
                        ("Lógica de saída de Moore: só os bits do estado." if M.tipo == "moore" else
                         "Lógica de saída de Mealy: os bits do estado e as entradas.")),
                repare=f"{ne} = {EQ.get(ne, '')}.")
    if len(saidas_eq) > 2:
        figs = [_mapa([NOMES.get(v, v) for v in Pj.extra["mapas"][nm][2]], Pj.extra["mapas"][nm][0],
                      Pj.extra["mapas"][nm][1], nm) for nm in saidas_eq if 2 <= len(Pj.extra["mapas"][nm][2]) <= 5]
        P.passo("Etapa 4: os mapas das saídas", figs or None, chave="mapa:saidas", secao="5",
                feito=f"Cada saída ({_lista(saidas_eq)}) tem o seu mapa, só com os bits do estado.",
                porque="Lógica de saída de Moore: depende só do estado. Saída com cores (verde, amarelo...) vira uma "
                       "saída de 0 ou 1 por cor.",
                repare="; ".join(f"{nm} = {EQ.get(nm, '')}" for nm in saidas_eq) + ".")
    P.passo("Etapa 4: as equações", None, chave="equacoes", secao="5",
            corpo_html=tabela_html(["equação", ""], [[k2, f"<code>{v}</code>"] for k2, v in EQ.items()]),
            feito="**Lógica de próximo estado** e **lógica de saída**: " + "; ".join(f"{a} = {b}" for a, b in EQ.items())
                  + ".",
            porque="É o modelo geral: memória (os flip-flops) e duas lógicas.",
            repare=("Na Moore a saída só usa " + ", ".join(VQ) + "." if M.tipo == "moore" else
                    "Na Mealy a saída usa também as entradas."))
    figs = []
    try:
        from .desenho import circuito
        for k2, v in Pj.resultado.items():
            ne = nome_ff(k2, NOMES)
            if v is not None and len(EQ.get(ne, "")) > 3:
                figs.append(circuito(renomear_expr(v, NOMES), saida=ne))
    except Exception:
        figs = []
    P.passo("Etapa 5: o circuito", figs or None, chave="circuito", secao="6",
            feito=f"{k} flip-flops {R['ff']} com o mesmo clock, a lógica de próximo estado na entrada deles e a lógica "
                  f"de saída depois deles." + ("" if figs else " Aqui as equações são fios diretos: quase não há portas."),
            porque="O circuito é a tabela de estados em portas.", repare="Cada equação vira um pequeno circuito.")
    sim = _sim(R)
    tr = desenhar_trajetoria(M, R["entrada"], None if R["entrada"] else 2 * len(M.estados), max_quadros=8)
    if tipo == "geral":
        sinais, mk, _ = ondas_geral(M, Pj, R["entrada"])
        ax = diagrama_causa(sinais, mk, VQ + Pj.extra["saidas"], "relógio, entradas, flip-flops e saídas")
    else:
        sinais, mk, _ = ondas_maquina(M, Pj, R["entrada"], None if R["entrada"] else 2 * len(M.estados))
        ax = diagrama_causa(sinais, mk, VQ + ["Z"], "relógio, entrada, flip-flops e saída")
    if tipo == "detector":
        fins = ocorrencias(R["entrada"], R["padrao"], R["sobre"])
        uns = _avisos(R, sim)
        rep = (f"Busca direta: {R['padrao']} termina nos bits {_lista([i + 1 for i in fins]) or '(nenhum)'}; "
               + ("a Mealy avisa enquanto esse bit está no fio, antes da borda que o lê." if not R["moore"] else
                  "a Moore avisa logo depois da borda que lê esse bit, e o aviso dura um período."))
        feito = f"A máquina percorreu a entrada; {_frase_avisos(R, uns)}."
    elif tipo == "gerador":
        z = "".join(str(o["z"]) for o in sim)
        feito, rep = f"A saída foi {z}: o padrão repetido.", "O último estado volta ao primeiro."
        uns = []
    else:
        feito = "Estados, borda a borda: " + " → ".join([str(sim[0]["estado"])] + [str(o["proximo"]) for o in sim]) + "."
        rep, uns = "Em cada quadro, em laranja, o estado atual e a seta tomada.", []
    P.passo("Etapa 6: simular", [tr, ax.figure], chave="simulacao", secao="6",
            feito=feito, porque="Simulamos o **circuito** (as equações) e conferimos com a tabela de estados.",
            repare=rep)
    livres = Pj.extra["livres"]
    if livres:
        circ = Pj.extra["circuito"]
        inv = {c: s for s, c in cod.items()}
        if tipo == "geral":
            vets = [tuple((x >> (M.m - 1 - j)) & 1 for j in range(M.m)) for x in range(2 ** M.m)]
        elif M.tem_entrada:
            vets = [0, 1]
        else:
            vets = [0]
        lin3 = []
        for c in livres:
            dest = []
            for v in vets:
                c1 = circ(c, v)[0]
                dest.append(inv.get(c1, format(c1, f"0{k}b") + " (não usado)"))
            lin3.append([format(c, f"0{k}b")] + [str(x) for x in dest])
        cab3 = ["código livre"] + ([f"entrada {''.join(map(str, v)) if isinstance(v, tuple) else v}" for v in vets]
                                   if len(vets) > 1 else ["vai para"])
        P.passo("E os códigos não usados?", None, chave="nao_usados", secao="6",
                corpo_html=tabela_html(cab3, lin3),
                feito="Se o circuito acordar num código não usado, a tabela mostra para onde ele vai.",
                porque="Ao ligar, os flip-flops podem começar em qualquer código.",
                repare="Se algum ficar preso, mande-o para o estado inicial.")
    if isinstance(d.get("lfsr"), dict):
        lf = d["lfsr"]
        r = lfsr(int(lf.get("bits", 3)), lf.get("realimentacao", "Q1 xor Q2"), str(lf.get("inicial", "100")))
        P.passo("O terceiro jeito: o LFSR", desenhar_grade([[t] + e for t, e in enumerate(r.extra["estados"])],
                                                           ["borda"] + r.extra["nomes"], "o registrador borda a borda",
                                                           destaque=[(t, 1) for t in range(1, len(r.extra["estados"]))]
                                                           ).figure,
                chave="lfsr", secao="8",
                feito=f"Q0 recebe {lf.get('realimentacao')} e os bits andam; a saída Q{int(lf.get('bits', 3)) - 1} é "
                      f"{r.resultado}.",
                porque=f"O **LFSR** gera a sequência com só {lf.get('bits', 3)} flip-flops, sem lógica de saída.",
                repare=f"Período {r.extra['periodo']}: passa por todos os estados, menos o 000.")
    if tipo == "detector":
        res = _frase_avisos(R, uns)
    elif tipo == "gerador":
        res = f"saída {''.join(str(o['z']) for o in sim)}"
    else:
        res = f"termina em {sim[-1]['proximo']}"
    P.passo("A máquina projetada", None, chave="final", secao="6", resultado=res + " · " + "; ".join(
        f"{a} = {b}" for a, b in EQ.items()),
            feito=f"{len(M.estados)} estados, {k} flip-flops {R['ff']} e as equações da etapa 4.",
            porque="Conferido pela simulação do circuito contra a tabela de estados.",
            repare="Mude a entrada ou o estado inicial na célula 🔍 Explore este item.")
    if tipo == "detector":
        P.aposta("quantas vezes a máquina vai avisar (Z = 1)?", ["0", "1", "2", "3", "4 ou mais"],
                 certo=str(len(uns)) if len(uns) < 4 else "4 ou mais", revela_em=P.indice("simulacao"))
    elif tipo == "geral":
        P.aposta("em que estado a máquina termina?", [str(s) for s in M.estados], certo=str(sim[-1]["proximo"]),
                 revela_em=P.indice("simulacao"))
    else:
        P.aposta("quantos flip-flops?", ["1", "2", "3", "4", "6"], certo=str(k), revela_em=P.indice("codificacao"))
    R["sim"] = sim
    R["dados"] = dict(d)
    return P, R


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base or p["chave"].startswith(base + ":")), None)
        if ch:
            out[n] = ch
    if any(p["chave"] == "lfsr" for p in P.passos):
        out[8] = "lfsr"
    return out


def objetivo_padrao(R):
    return {"detector": f"projetar o detector de {R.get('padrao')} e conferir em quais bordas ele avisa (Z = 1).",
            "gerador": f"projetar o gerador de {R.get('padrao')}.",
            "geral": "desenhar o diagrama, codificar os estados, tirar as equações e simular a máquina."}[R["tipo"]]


def _modo_de(R):
    """O nome da codificação usada (binária, Gray ou one-hot), comparando com as três na ordem dos estados."""
    from .sequencial import _codigos_padrao
    M, cod = R["M"], R["P"].extra["codigos"]
    for nome, modo in (("binária", "binaria"), ("Gray", "gray"), ("one-hot", "one-hot")):
        if {s: int(v, 2) for s, v in _codigos_padrao(M.estados, modo).items()} == {s: int(c) for s, c in cod.items()}:
            return nome
    return "binária"


def _par(txt):
    k, _, v = txt.partition("=")
    v = v.strip()
    return k.strip(), (int(v) if v in ("0", "1") else v)


def ler_maquina(texto):
    """A tabela de estados digitada na ✏️ -> dados do registro (o formato de MaquinaGeral).
    'TRAVADA [LIBERA=0]: F -> LIBERADA, E -> TRAVADA; LIBERADA [LIBERA=1]: ...' (Moore) ou
    'S0: 1 -> S1 / Z=0, 0 -> S0 / Z=0; ...' (Mealy). Blocos opcionais: 'entradas = B, T' e 'inicial = S0'."""
    blocos = [b.strip() for b in re.split(r"[;\n]", str(texto or "")) if b.strip()]
    estados, tr, sm, sy, extra = [], {}, {}, {}, {}
    for b in blocos:
        m = re.match(r"^(entradas|inicial)\s*=\s*(.+)$", b, re.I)
        if m:
            extra[m.group(1).lower()] = m.group(2).strip()
            continue
        m = re.match(r"^([^\s:\[\]]+)\s*(?:\[([^\]]*)\])?\s*:\s*(.+)$", b)
        if not m:
            raise ErroAluno(f"Não entendi '{b}'. Escreva cada estado assim: NOME [SAIDA=1]: entrada -> PRÓXIMO, "
                            f"outra -> PRÓXIMO (separe os estados por ';').")
        nome, sa, resto = m.group(1), m.group(2), m.group(3)
        estados.append(nome)
        if sa:
            sm[nome] = dict(_par(x) for x in re.split(r"[,\s]+", sa.strip()) if "=" in x)
        tr[nome] = {}
        for t in [x.strip() for x in resto.split(",") if x.strip()]:
            m2 = re.match(r"^(.+?)\s*(?:->|→)\s*([^\s/]+)\s*(?:/\s*(.+))?$", t)
            if not m2:
                raise ErroAluno(f"Não entendi a seta '{t}' do estado {nome}: escreva entrada -> PRÓXIMO (ex.: F -> "
                                f"LIBERADA; '-' é nenhuma entrada em 1, 'senao' é o resto).")
            cond, dest, out = m2.group(1).strip(), m2.group(2).strip(), m2.group(3)
            tr[nome][cond] = dest
            if out:
                sy.setdefault(nome, {})[cond] = dict(_par(x) for x in re.split(r"[\s&]+", out.strip()) if "=" in x)
    if not estados:
        raise ErroAluno("Escreva a tabela de estados no campo padrao (veja o exemplo no texto da célula).")
    d = {"tipo": "Mealy" if sy else "Moore", "estados": estados, "inicial": extra.get("inicial", estados[0]),
         "transicoes": tr, "saidas": sy or sm}
    if extra.get("entradas"):
        d["entradas"] = [x for x in re.split(r"[,\s]+", extra["entradas"]) if x]
    return d


def texto_maquina(d):
    """O inverso de ler_maquina: a tabela de estados do item no formato da ✏️."""
    mealy = str(d.get("tipo", "Moore")).lower() == "mealy"
    sa = d.get("saidas") or {}
    blocos = []
    if d.get("entradas"):
        blocos.append("entradas = " + ", ".join(d["entradas"]))
    est = list(d.get("estados") or d["transicoes"])
    if d.get("inicial") and d["inicial"] != est[0]:
        blocos.append(f"inicial = {d['inicial']}")
    for s_ in est:
        cab = s_
        if not mealy and sa.get(s_):
            cab += " [" + ", ".join(f"{k}={v}" for k, v in sa[s_].items()) + "]"
        setas = []
        for c, dest in d["transicoes"][s_].items():
            o = (sa.get(s_) or {}).get(c) if mealy else None
            setas.append(f"{c} -> {dest}" + (" / " + " ".join(f"{k}={v}" for k, v in o.items()) if o else ""))
        blocos.append(f"{cab}: " + ", ".join(setas))
    return "; ".join(blocos)


def _campos(R):
    cod = _modo_de(R)
    d = R.get("dados", {})
    if R["tipo"] == "detector":
        onda_b = bool(d.get("B") and not d.get("entrada"))
        return [("o_que", "detector " + ("Moore" if R["moore"] else "Mealy")), ("padrao", R["padrao"]),
                ("sobreposicao", str(R["sobre"])), ("entrada", d["B"] if onda_b else R["entrada"]),
                ("codificacao", cod), ("entrada_e_onda", str(onda_b))]
    if R["tipo"] == "gerador":
        return [("o_que", "gerador"), ("padrao", R["padrao"]), ("sobreposicao", "False"), ("entrada", ""),
                ("codificacao", cod), ("entrada_e_onda", "False")]
    return [("o_que", "máquina (tabela de estados)"), ("padrao", texto_maquina(d)), ("sobreposicao", "False"),
            ("entrada", " ".join(map(str, R["entrada"]))), ("codificacao", cod), ("entrada_e_onda", "False")]


def resolver_maquinas(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"o_que": "detector Moore", "padrao": "1011", "sobreposicao": "True",
                                      "entrada": "0101101101"}, nota_exemplo=NOTA_EXEMPLO)
        return {"meu_pendente": True, "exemplos": exemplos}
    P, R = painel_maquinas(ex["dados"], ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                           ex.get("contexto", ""), secao=ex.get("secao", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def meu_maquinas(o_que="detector Moore", padrao="", sobreposicao=True, entrada="", codificacao="binária",
                 entrada_e_onda=False, ia=True, exemplos=None):
    if not str(padrao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, {"o_que": "detector Moore", "padrao": "1011", "sobreposicao": "True",
                                      "entrada": "0101101101"}, motivo="Escreva o padrão no campo padrao.",
                         nota_exemplo=NOTA_EXEMPLO)
        return None
    q = str(o_que).lower()
    ent = str(entrada or "").strip()
    modo = MODOS.get(str(codificacao or "binária").strip().lower(), "binaria")
    from .sequencial import amostrar_nas_bordas
    if q.startswith("gerador"):
        padrao = _so_bits(padrao, "padrao", "1100")
        d = {"gerar": padrao}
        como = f"Li: gerador de {padrao}"
    elif q.startswith("máquina") or q.startswith("maquina"):
        d = ler_maquina(padrao)
        if ent:
            if entrada_e_onda:
                from .sequencial import MaquinaGeral
                try:
                    m_ent = MaquinaGeral(d).m
                except ValueError as e:
                    raise ErroAluno(f"Não consegui montar a máquina: {e}.") from None
                if m_ent > 1:
                    raise ErroAluno("A forma de onda serve para máquinas de uma entrada só; com várias, escreva as "
                                    "entradas de cada borda (E F E E F).")
                d["sequencia"] = [str(b) for b in amostrar_nas_bordas(ent)[0]]
            else:
                toks = [x for x in re.split(r"[\s,]+", ent) if x]
                d["sequencia"] = list(toks[0]) if len(toks) == 1 and set(toks[0]) <= {"0", "1"} else toks
        como = f"Li a tabela de estados com {_pl(len(d['estados']), 'um estado', str(len(d['estados'])) + ' estados')}"
    else:
        padrao = _so_bits(padrao, "padrao", "1011")
        if ent:
            ent = _so_bits(ent, "entrada", "0101101101")
        d = {"tipo": "Mealy" if "mealy" in q else "Moore", "detectar": padrao, "sobreposicao": bool(sobreposicao)}
        if ent:
            d["B" if entrada_e_onda else "entrada"] = ent
        como = f"Li: {o_que} de {padrao}" + (f", entrada {ent}" if ent else "")
    d["_modo"] = modo
    como += (", entrada lida nas bordas da forma de onda" if entrada_e_onda and ent and not q.startswith("gerador")
             else "") + f"; codificação {codificacao}."
    try:
        P, R = painel_maquinas(d, "✏️", "Seu problema", "os dados que você digitou", como)
    except ErroAluno:
        raise
    except ValueError as e:
        raise ErroAluno(f"Não consegui simular com esses dados: {str(e).rstrip('.')}. Confira os campos padrao e "
                        f"entrada.") from None
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def explorar_maquinas(atual, simular_com="", comecar_em="", codificacao="a do item", ia=False):
    """A célula 🔍: a máquina do item atual com outra sequência de entradas e/ou outro estado inicial; com outra
    codificação, o painel inteiro é refeito (mapas, equações e circuito) e passa a ser o item conferido."""
    from .cenario import caixa
    from .sequencial import desenhar_trajetoria
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo»; depois explore aqui.", "info",
              "Como usar:")
        return None
    R = atual["R"]
    M, Pj = R["M"], R["P"]
    ent_txt, ini_txt = str(simular_com or "").strip(), str(comecar_em or "").strip()
    modo = MODOS.get(str(codificacao or "").strip().lower())
    if modo:
        d = dict(R.get("dados", {}))
        d["_modo"] = modo
        if ent_txt:
            toks = [x for x in re.split(r"[\s,;]+", ent_txt) if x]
            if R["tipo"] == "geral":
                d["sequencia"] = list(toks[0]) if len(toks) == 1 and set(toks[0]) <= {"0", "1"} else toks
            else:
                d["entrada"] = _so_bits("".join(toks), "simular_com", "0101101") if R["tipo"] == "detector" \
                    else "".join(toks)
                d.pop("B", None)
        if ini_txt and R["tipo"] == "geral":
            d["inicial"] = next((s for s in M.estados if str(s).upper() == ini_txt.upper()), d.get("inicial"))
        ex = atual.get("exemplo", {})
        P2, R2 = painel_maquinas(d, "🔍", f"{ex.get('rotulo', 'O item')} em {codificacao}", ex.get("origem", ""),
                                 ex.get("contexto", ""), secao=ex.get("secao", ""))
        P2.objetivo = f"refazer o projeto com a codificação {codificacao} e comparar as equações."
        apresentar(P2, 1, ia, TEMA, COTIDIANO)
        return {"R": R2, "exemplo": {**ex, "codigo": f"{ex.get('codigo', '')} em {codificacao}".strip()},
                "painel": P2, "exemplos": atual.get("exemplos")}
    if not ent_txt and not ini_txt:
        caixa("Escreva em simular_com a sua sequência de entradas (por exemplo 0101101 no detector, ou E F E E F na "
              "catraca) e/ou em comecar_em o estado em que a máquina começa (o nome, como S2 ou LIBERADA, ou o código, "
              "como 10). Depois aperte ▶.", "info", "Como usar:")
        return None
    inicial = M.inicial
    if ini_txt:
        cod = Pj.extra["codigos"]
        alvo = next((s for s in M.estados if str(s).upper() == ini_txt.upper()), None)
        if alvo is None and set(ini_txt) <= {"0", "1"}:
            inv = {c: s for s, c in cod.items()}
            alvo = inv.get(int(ini_txt, 2))
            if alvo is None:
                c1 = Pj.extra["circuito"](int(ini_txt, 2), (0,) * getattr(M, "m", 1) if hasattr(M, "m") else 0)[0]
                caixa(f"O código {ini_txt} não é um estado da máquina (código não usado). Pelo circuito, na primeira borda "
                      f"ele vai para {inv.get(c1, format(c1, 'b'))}.", "aviso")
                return None
        if alvo is None:
            raise ErroAluno(f"Não conheço o estado '{ini_txt}'. Os estados são {', '.join(map(str, M.estados))}.")
        inicial = alvo
    if ent_txt:
        if R["tipo"] == "geral":
            ent = [x for x in re.split(r"[\s,;]+", ent_txt) if x]
        elif R["tipo"] == "detector":
            ent = _so_bits(ent_txt, "simular_com", "0101101")
        else:
            ent = ent_txt.replace(" ", "")
    else:
        ent = R["entrada"]
    antigo = M.inicial
    try:
        M.inicial = inicial
        sim = M.simular(ent, None if ent else 2 * len(M.estados))
        fig = desenhar_trajetoria(M, ent, None if ent else 2 * len(M.estados), max_quadros=8)
    finally:
        M.inicial = antigo
    P = Painel("🔍", "Explore este item", "a máquina do item escolhido", "",
               f"começa em {inicial}; entradas {' '.join(map(str, ent)) if ent else '(nenhuma)'}.")
    if R["tipo"] == "detector":
        uns = _avisos(R, sim)
        res = _frase_avisos(R, uns)
    else:
        res = "estados: " + " → ".join([str(sim[0]["estado"])] + [str(o["proximo"]) for o in sim])
    P.passo("A simulação com os seus dados", fig, chave="simulacao", resultado=res,
            feito=f"A mesma máquina, começando em {inicial}" + (", com a sua sequência de entradas." if ent_txt else "."),
            porque="O diagrama não muda: muda só o caminho que a entrada faz nele.",
            repare="Em cada quadro, em laranja, o estado atual e a seta tomada.")
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return sim


def conferir_maquinas(atual, resposta):
    from .cenario import caixa
    from .sequencial import conferir_equacao, nomes_ff_internos, nome_ff, conferir_sequencia
    from .numeros import veredito
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    Pj, M = R["P"], R["M"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    r = str(resposta or "").strip()
    if not r:
        caixa(f"Para o item {qual}, digite uma equação com os nomes da aula (D0 = X), ou as bordas em que o padrão fecha e Z = 1 (4, 7), "
              f"ou a sequência de estados depois de cada borda (S1, S2, S0). Depois aperte ▶.", "info", "Como usar:")
        return None
    sim = R["sim"]
    if "=" in r:
        nome, eq = r.split("=", 1)
        NOMES = Pj.extra["nomes"]
        nm = nomes_ff_internos(nome, NOMES, list(Pj.extra["mapas"]))
        if nm not in Pj.extra["mapas"]:
            nm = next((k for k in Pj.extra["mapas"] if k.upper() == nome.strip().upper()), nm)
        if nm not in Pj.extra["mapas"]:
            raise ErroAluno("As equações deste item são " + ", ".join(nome_ff(k, NOMES) for k in Pj.extra["mapas"]) + ".")
        m, x, vs = Pj.extra["mapas"][nm]
        return conferir_equacao(eq, vs, m, x, NOMES, nome_ff(nm, NOMES))
    itens = [t for t in re.split(r"[\s,;]+", r) if t]
    if all(t.isdigit() for t in itens) and R["tipo"] == "detector":
        certo = _avisos(R, sim)
        resp = sorted(int(t) for t in itens)
        falt, sobra = sorted(set(certo) - set(resp)), sorted(set(resp) - set(certo))
        return veredito(not falt and not sobra,
                        _frase_avisos(R, certo) + "." if not falt and not sobra else
                        (f"Faltaram as bordas {_lista(falt)}. " if falt else "") +
                        (f"Sobraram as bordas {_lista(sobra)}. " if sobra else "") +
                        f"Certo: {_frase_avisos(R, certo)}. Conte a borda que lê o último bit do padrão (na Moore, "
                        f"Z sobe logo depois dela) e veja se há sobreposição.")
    return conferir_sequencia([t.upper() for t in itens], [str(o["proximo"]).upper() for o in sim],
                              "a sequência de estados")
