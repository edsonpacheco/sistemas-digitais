"""sd.painel_karnaugh: o painel do nb08_karnaugh (mapa de Karnaugh passo a passo) sobre o sd.painel genérico.

    resolver_karnaugh(exemplos, item, ia=True) -> ATUAL   a célula principal: item do slide -> painel
    meu_karnaugh(variaveis, funcao, irrelevantes, agrupar, ia=True) -> ATUAL   o mesmo painel para o problema do aluno
    conferir_karnaugh(ATUAL, resposta)                     "Confira a sua resposta" (kmap.conferir_mapa)
    painel_karnaugh(R, ...) -> (Painel, passo inicial)     monta o painel de um ResultadoKarnaugh
    CHAVES: as chaves dos passos (publicadas em notebooks_src/SECOES.md)
    SECAO_CHAVE: número da seção antiga do nb08 -> chave do passo (quando o registro não tem "passo")
"""
from __future__ import annotations

import re
from itertools import combinations

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, ler_funcao, eh_lista, rotulo_sem_codigo, passo_inicial,
                     como_fazer_o_meu, CORES_GRUPO, LARANJA_FIG, _lista, _pl)

__all__ = ["resolver_karnaugh", "meu_karnaugh", "conferir_karnaugh", "painel_karnaugh", "CHAVES", "SECAO_CHAVE",
           "TEMA", "COTIDIANO", "CAMPOS_MEU", "campos_do_item", "objetivo_padrao"]

from .cenario import nome_em_prosa as _np

TEMA = "Mapa de Karnaugh: encontrar a expressão mais simples de uma função lógica"
COTIDIANO = "interruptor, lâmpada, vizinhos de carteira"
CHAVES = ["mapa", "tente", "primos", "essenciais", "cobertura", "leitura", "final", "irrelevantes", "outra_forma"]


def _da_volta(g, vs):
    from .desenho import layout_mapa, celula_do_mintermo, _corridas
    L = layout_mapa(vs)
    cel = celula_do_mintermo(vs)
    R, C = len(L["gray_lin"]), len(L["gray_col"])
    for a in {cel[m][0] for m in g.celulas}:
        rows = [cel[m][1] for m in g.celulas if cel[m][0] == a]
        cols = [cel[m][2] for m in g.celulas if cel[m][0] == a]
        if len(_corridas(rows, R)) > 1 or len(_corridas(cols, C)) > 1:
            return True
    return False


def _n_coberturas(R):
    """Quantas escolhas diferentes de mesmo custo completam a cobertura (1 = a resposta mínima é única)."""
    if not R.faltando:
        return 1
    k, lit, n = len(R.extras), sum(g.literais for g in R.extras), 0
    for comb in combinations(R.candidatos, k):
        cob = set().union(*[g.celulas for g in comb])
        if set(R.faltando) <= cob and sum(g.literais for g in comb) == lit:
            n += 1
    return max(n, 1)


def _mapa(R, k, cores, titulo=""):
    from .desenho import mapa_karnaugh
    from .expr import formatar
    et = R.etapas[k - 1]
    grupos = [{"celulas": g.celulas, "rotulo": formatar(g.termo), "cor": cores.get(g.celulas),
               "tracejado": (k == 4 and g in R.extras)} for g in et.grupos]
    return mapa_karnaugh(R.variaveis, R.valores(), grupos=grupos, destaque=et.destaque, titulo=titulo, legenda=False,
                         cor_destaque=LARANJA_FIG)


# enquanto o registro não tiver o campo "passo", o passo inicial sai do número da seção antiga do nb08
SECAO_CHAVE = {3: "mapa", 4: "primos", 5: "essenciais", 6: "cobertura", 7: "leitura", 8: "final",
                9: "irrelevantes", 10: "outra_forma", 11: "primos", 12: "mapa", 13: "mapa"}


def _mapa_vazio(R):
    """O mapa do enunciado: a grade em código Gray com o número de cada célula, sem 0, 1 nem X."""
    from .desenho import mapa_karnaugh
    return mapa_karnaugh(R.variaveis, {m: "" for m in range(1 << len(R.variaveis))}, legenda=False,
                         titulo="o mapa, ainda vazio")


def _passo_alternativas(P, R, cores):
    """Quando há mais de uma cobertura mínima: um mapa por resposta (até 3), todas com o mesmo custo."""
    from .quine import coberturas_minimas
    from .expr import formatar, Or, Const
    from .desenho import mapa_karnaugh
    por_cubo = {g.cubo: g for g in R.primos}
    sols = coberturas_minimas([g.cubo for g in R.primos], R.alvo, [g.cubo for g in R.essenciais])
    if len(sols) < 2:
        return
    figs, marcas = [], []
    for k, sol in enumerate(sols[:3], 1):
        gs = [por_cubo[c] for c in sol]
        ts = [g.termo for g in gs]
        e = Const(0) if not ts else (ts[0] if len(ts) == 1 else Or(*ts))
        grupos = [{"celulas": g.celulas, "rotulo": formatar(g.termo), "cor": cores.get(g.celulas)} for g in gs]
        figs.append(mapa_karnaugh(R.variaveis, R.valores(), grupos=grupos, legenda=False,
                                  titulo=f"resposta {k}: {R.saida} = {formatar(e)}"))
        marcas.append((CORES_GRUPO[(k - 1) % len(CORES_GRUPO)], f"{R.saida} = {formatar(e)}", f"resposta {k}", ""))
    n = len(sols)
    P.passo("Outras coberturas igualmente boas", figs, chave="alternativas", secao="6",
            feito=f"Esta função tem **{n}** respostas mínimas"
                  + (" (mostramos 3)" if n > 3 else "") + f", todas com {R.custo[0]} termos e {R.custo[1]} letras.",
            marcas=marcas,
            porque="Depois dos essenciais, mais de uma escolha de grupos cobre as células que faltavam com o mesmo "
                   "custo: nenhuma é melhor que a outra.",
            repare="Qualquer uma delas está certa; a célula **Confira a sua resposta** aceita todas.",
            alt="Mapas com as respostas mínimas de mesmo custo")


def painel_karnaugh(R, codigo="", titulo="", origem="", contexto="", secao="", lista=False, aviso="", passo=None):
    """Monta o painel de um ResultadoKarnaugh. Devolve (Painel, número do passo inicial).
    passo: chave ou número do passo em que o painel abre (campo "passo" do registro); sem ele, usa a seção."""
    from .expr import formatar
    from .kmap import karnaugh
    from .desenho import circuito
    vs, sop = R.variaveis, R.forma == "SOP"
    alvo = "1" if sop else "0"
    f = formatar
    cores = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(R.primos)}
    cel = lambda g: "células " + ", ".join(map(str, sorted(g.celulas)))
    dados = (f"entradas {', '.join(vs)}; a saída {_np(R.saida)} vale 1 nas linhas {_lista(R.mintermos) or '(nenhuma)'}"
             + (f"; linhas que nunca acontecem (X): {_lista(R.irrelevantes)}" if R.irrelevantes else "")
             + f". Vamos agrupar os {alvo}.")
    P = Painel(codigo, titulo, origem, contexto, dados, aviso)
    P.rodape_extra = "Cada grupo tem a mesma cor em todos os passos."
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, _mapa_vazio(R), tente="Este é um exercício da lista. Preencha no papel o mapa vazio do passo 1, desenhe os grupos e "
                      "escreva a expressão.")
    alt = lambda k: (f"Mapa de Karnaugh de {''.join(vs)}. Passo {k}. " + "; ".join(
        f"grupo {f(g.termo)} nas {cel(g)}" for g in R.etapas[k - 1].grupos))

    # 1. preencher
    P.passo("Preencher o mapa", _mapa(R, 1, cores), secao="3", chave="mapa", alt=alt(1), detalhe=R.etapas[0].texto,
            feito=f"Cada linha da tabela-verdade virou uma célula do mapa. As linhas {_lista(R.mintermos)} receberam **1**"
                  + (f", as linhas {_lista(R.irrelevantes)} receberam **X**" if R.irrelevantes else "")
                  + " e o resto recebeu **0**.",
            porque="As linhas e as colunas estão na ordem 00, 01, **11**, 10 (código Gray). Assim, duas células "
                   "vizinhas diferem em uma única variável, e é isso que permite juntar vizinhos.",
            repare="O número pequeno no canto de cada célula é o número da linha da tabela. A primeira e a última "
                   "coluna também são vizinhas: o mapa dá a volta.")
    # 2. primos
    voltas = [g for g in R.primos if _da_volta(g, vs)]
    P.passo("Encontrar os implicantes primos", _mapa(R, 2, cores), secao="4", chave="primos", alt=alt(2),
            detalhe=R.etapas[1].texto,
            feito=f"Cada grupo de {alvo} cresceu até não dar mais. "
                  + _pl(len(R.primos), "Sobrou **1** grupo que não cabe dentro de um grupo maior: é o **implicante "
                                       "primo**.",
                        f"Sobraram **{len(R.primos)}** grupos que não cabem dentro de um grupo maior: são os "
                        f"**implicantes primos**."),
            marcas=[(cores[g.celulas], f(g.termo), cel(g), "") for g in R.primos],
            porque=f"Um grupo é um retângulo de 1, 2, 4, 8 ou 16 células só com {alvo}" + (" e X" if R.irrelevantes else "")
                   + ". Quanto maior o grupo, menos letras tem o termo.",
            repare=(f"O grupo {_lista([f(g.termo) for g in voltas])} dá a volta pela borda do mapa."
                    if len(voltas) == 1 else
                    f"Os grupos {_lista([f(g.termo) for g in voltas])} dão a volta pela borda do mapa." if voltas else
                    "Nenhum grupo tem 3, 5 ou 6 células: só valem 1, 2, 4, 8 ou 16."))
    # 3. essenciais
    nao = [g for g in R.primos if g not in R.essenciais]
    if R.essenciais:
        feito = (_pl(len(R.essenciais), "**1** grupo é **essencial**.",
                     f"**{len(R.essenciais)}** grupos são **essenciais**.")
                 + " Cada célula com círculo laranja está em um grupo só.")
        marcas = [(cores[g.celulas], f(g.termo),
                   "só ele cobre a célula " + _lista(R.motivo_essencial[g]), "essencial") for g in R.essenciais]
        rep = ((f"Por enquanto {_pl(len(nao), 'ficou', 'ficaram')} de fora: {_lista([f(g.termo) for g in nao])}. "
                + _pl(len(nao), "Cada célula dele também está em outro grupo.",
                      "Cada célula deles também está em outro grupo.")) if nao
               else "Aqui todos os primos são essenciais.")
    else:
        feito = "**Nenhum** grupo é essencial: toda célula está em dois grupos ou mais."
        marcas = []
        rep = "Quando isso acontece, a escolha toda fica para o próximo passo."
    P.passo("Marcar os essenciais", _mapa(R, 3, cores), secao="5", chave="essenciais", alt=alt(3), detalhe=R.etapas[2].texto,
            feito=feito, marcas=marcas, repare=rep,
            porque="Se uma célula só cabe em um grupo, esse grupo tem de entrar na resposta; sem ele a célula ficaria "
                   "de fora.")
    # 4. cobertura
    if not R.faltando:
        feito = f"Os essenciais já cobrem todos os {alvo}. Não é preciso acrescentar nenhum grupo."
        marcas = []
        porque = "Outro grupo só repetiria células já cobertas: seria um termo a mais, sem necessidade."
        rep = (f"{_lista([f(g.termo) for g in nao])} "
               + _pl(len(nao), "ficou de fora da resposta: é redundante.", "ficaram de fora da resposta: são redundantes.")
               if nao else "Todos os grupos encontrados entram na resposta.")
    else:
        feito = ("Depois dos essenciais ainda "
                 + _pl(len(R.faltando), f"faltava a célula {_lista(R.faltando)}.",
                       f"faltavam as células {_lista(R.faltando)}.")
                 + _pl(len(R.extras), " Entrou o grupo de borda **tracejada**.",
                       " Entraram os grupos de borda **tracejada**."))
        marcas = [(cores[g.celulas], f(g.termo), cel(g), "acrescentado") for g in R.extras]
        porque = "Escolhemos o menor número de grupos que cobre o que faltou; no empate, os grupos maiores."
        nc = _n_coberturas(R)
        rep = (f"Existem {nc} escolhas de mesmo custo: a resposta mínima **não é única**. Se a sua for diferente e "
               f"tiver o mesmo número de termos e de letras, também está certa (use Confira a sua resposta)."
               if nc > 1 else "Com esta escolha, todos os " + alvo + " estão cobertos com o menor número de grupos.")
    P.passo("Completar a cobertura mínima", _mapa(R, 4, cores), secao="6", chave="cobertura", alt=alt(4),
            detalhe=R.etapas[3].texto, feito=feito, marcas=marcas, porque=porque, repare=rep)
    # 5. leitura
    P.passo("Ler cada grupo como termo", _mapa(R, 5, cores), secao="7", chave="leitura", alt=alt(5),
            detalhe=R.etapas[4].texto,
            feito="Cada grupo escolhido virou um termo:",
            marcas=[(cores[g.celulas], f(g.termo), f"código do grupo {g.cubo}", "") for g in R.escolhidos],
            porque=("No grupo, a variável que **muda** de valor sai. A que **fica igual** entra: sem barra se fica 1, "
                    "com barra (') se fica 0." if sop else
                    "Agrupando zeros, cada grupo vira uma **soma**: a variável que fica 0 entra sem barra, a que "
                    "fica 1 entra com barra (')."),
            repare="No código do grupo, o traço (-) marca a variável que saiu. Grupo de 2 células perde 1 variável; "
                   "de 4 perde 2; de 8 perde 3.")
    # 6. final
    try:
        circ = circuito(R.expressao, saida=R.saida)
    except Exception:
        circ = None
    P.passo("A expressão final, conferida", [_mapa(R, 6, cores), circ] if circ is not None else _mapa(R, 6, cores),
            secao="8", chave="final", alt=f"Mapa final e circuito de {R.saida} = {f(R.expressao)}",
            detalhe=R.etapas[5].texto,
            resultado=f"{R.saida} = {f(R.expressao)}",
            feito=("Somamos os termos" if sop else "Multiplicamos as somas") + f": {R.custo[0]} {_pl(R.custo[0], 'termo', 'termos')}, "
                  f"{R.custo[1]} {_pl(R.custo[1], 'letra', 'letras')} no total. Junto do mapa, o circuito que a expressão desenha.",
            porque=f"O programa conferiu linha por linha da tabela-verdade: a expressão vale o mesmo que a função dada "
                   f"nas {R.linhas_conferidas} linhas especificadas.",
            repare="Cada grupo do mapa virou uma porta do circuito. Menos grupos e grupos maiores = circuito menor.")
    # 6b. (só quando a resposta mínima não é única) as outras coberturas de mesmo custo
    _passo_alternativas(P, R, cores)
    # 7. (só quando há X) com e sem os irrelevantes
    if R.irrelevantes:
        sem = karnaugh(vs, R.mintermos, [], forma=R.forma, saida=R.saida)
        cs = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(sem.primos)}
        P.passo("E se os X valessem 0?", [_mapa(sem, 6, cs, "sem usar os X"), _mapa(R, 6, cores, "usando os X")],
                secao="9", chave="irrelevantes", alt="Dois mapas: sem usar os X e usando os X",
                feito=f"O mesmo problema duas vezes. Sem usar os X: `{sem.saida} = {f(sem.expressao)}` "
                      f"({sem.custo[1]} letras). Usando os X: `{R.saida} = {f(R.expressao)}` ({R.custo[1]} letras).",
                porque="Nas linhas X a entrada nunca acontece, então a saída pode valer o que deixar o grupo maior.",
                repare="Um X só entra num grupo se ajudar a crescer o grupo. Grupo só de X não serve para nada.")
    # 8. (só nos itens de produto de somas) a outra forma
    if not sop or str(secao).strip().startswith("10"):
        O = karnaugh(vs, R.mintermos, R.irrelevantes, forma="SOP" if not sop else "POS", saida=R.saida)
        co = {g.celulas: CORES_GRUPO[i % len(CORES_GRUPO)] for i, g in enumerate(O.primos)}
        P.passo("Compare: agrupando os " + ("1" if not sop else "0"),
                _mapa(O, 6, co, "agrupando os " + ("1" if not sop else "0")), secao="10", chave="outra_forma",
                alt="O mapa da outra forma",
                feito=f"A mesma função na outra forma: `{O.saida} = {f(O.expressao)}` ({O.custo[1]} letras). "
                      f"Nesta resolução: `{R.saida} = {f(R.expressao)}` ({R.custo[1]} letras).",
                porque="Agrupar os 1 dá uma soma de produtos; agrupar os 0 dá um produto de somas. As duas são a mesma "
                       "função (conferido por tabela-verdade).",
                repare="No projeto, escolha a forma que dá o circuito menor.")
    P.aposta("quantos grupos (termos) a resposta mais simples vai ter?", ["1", "2", "3", "4", "5", "6 ou mais"],
             certo=len(R.escolhidos), revela_em=P.indice("final"))
    # passo em que o painel abre: o campo "passo" do registro; sem ele, a seção antiga; lista abre sempre no 1
    origem_lista = "Lista" if lista else ""
    return P, passo_inicial(P, {"passo": passo, "secao": secao, "origem": origem_lista}, SECAO_CHAVE)


# a célula "✏️ Resolva o seu problema" do nb08: os campos e o formato de cada um
CAMPOS_MEU = [
    ("variaveis", "as letras das entradas, uma por variável, sem espaço (ex.: ABCD)"),
    ("funcao", "os mintermos, as linhas em que a saída vale 1 (0, 2, 5); ou uma expressão (A'B + C); ou a coluna de "
               "saída da tabela-verdade (0110..., com X nas linhas que nunca acontecem)"),
    ("irrelevantes", "as linhas que nunca acontecem (X), separadas por vírgula; vazio se não houver"),
    ("agrupar", "os 1 (soma de produtos) ou os 0 (produto de somas)"),
]


def objetivo_padrao(R):
    if R.forma == "SOP":
        return (f"encontrar a expressão mais simples de {_np(R.saida)} como soma de produtos, agrupando os 1 no mapa de "
                f"Karnaugh, e conferir que ela vale o mesmo que a tabela.")
    return (f"encontrar a expressão mais simples de {_np(R.saida)} como produto de somas, agrupando os 0 no mapa de "
            f"Karnaugh, e conferir que ela vale o mesmo que a tabela.")


def campos_do_item(R):
    """O item atual no formato da célula ✏️ (para o quadro "Quer tentar com outros números?")."""
    return [("variaveis", "".join(R.variaveis)), ("funcao", ", ".join(map(str, R.mintermos))),
            ("irrelevantes", ", ".join(map(str, R.irrelevantes))),
            ("agrupar", "os 1 (soma de produtos)" if R.forma == "SOP" else "os 0 (produto de somas)")]


def _exemplo_meu(exemplos):
    for e in exemplos or []:
        try:
            from .cenario import validar_funcao
            d = validar_funcao(e["dados"])
            return {"variaveis": "".join(d["variaveis"]), "funcao": ", ".join(map(str, d["mintermos"])),
                    "irrelevantes": ", ".join(map(str, d["irrelevantes"])), "agrupar": "os 1 (soma de produtos)"}
        except Exception:
            continue
    return {"variaveis": "ABC", "funcao": "0, 2, 4, 5, 6", "irrelevantes": "", "agrupar": "os 1 (soma de produtos)"}


def resolver_karnaugh(exemplos, item, ia=True):
    """A célula principal do nb08: o item do slide -> o painel. Devolve o que as outras células usam (ATUAL)."""
    from .cenario import validar_funcao, saida_do_exemplo
    from .kmap import karnaugh
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos))
        return {"meu_pendente": True, "exemplos": exemplos}
    d = dict(ex["dados"], **validar_funcao(ex["dados"]))
    forma = str(d.get("forma", "SOP")).upper()
    secao = str(ex.get("secao", ""))
    if secao.strip().startswith("10") or str(ex.get("passo", "")) == "outra_forma":
        forma = "POS"
    R = karnaugh(d["variaveis"], d["mintermos"], d["irrelevantes"], forma=forma,
                 saida=saida_do_exemplo(d["variaveis"], "", d, (ex.get("enunciado"), ex.get("contexto"))))
    P, _ = painel_karnaugh(R, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""),
                           secao=secao, lista=eh_lista(ex), passo=ex.get("passo"))
    P.enunciado = ex.get("enunciado", "")
    P.objetivo = ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = campos_do_item(R)
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def meu_karnaugh(variaveis="", funcao="", irrelevantes="", agrupar="os 1", ia=True, exemplos=None):
    """A célula ✏️: com os campos vazios, mostra como preencher; senão, o MESMO painel para os dados do aluno."""
    from .kmap import karnaugh
    if not str(variaveis or "").strip() and not str(funcao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos),
                         motivo="Os campos estão vazios: preencha pelo menos variaveis e funcao.")
        return None
    d, como = ler_funcao(variaveis, funcao, irrelevantes)
    forma = "POS" if str(agrupar).strip().lower().startswith("os 0") else "SOP"
    R = karnaugh(d["variaveis"], d["mintermos"], d["irrelevantes"], forma=forma)
    P, _ = painel_karnaugh(R, "✏️", "Seu problema", "os dados que você digitou", f"Li o campo funcao como {como}.")
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_karnaugh(atual, resposta):
    from .cenario import caixa
    from .kmap import conferir_mapa
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    ex = atual.get("exemplo", {})
    qual = f"item {ex['codigo']}" if ex.get("codigo") else "seu problema"
    if not str(resposta or "").strip():
        caixa(f"Resolva o {qual} no papel, digite a sua expressão no campo minha_resposta (por exemplo: "
              f"A'B + C) e aperte ▶ nesta célula. O programa diz se está certa e, se não estiver, mostra onde.",
              "info", "Como usar:")
        return None
    caixa(f"Conferindo a sua resposta para o {qual} (a saída {R.saida} vale 1 nas linhas {_lista(R.mintermos)}).", "info")
    return conferir_mapa(resposta, R.variaveis, R.mintermos, R.irrelevantes, forma=R.forma)
