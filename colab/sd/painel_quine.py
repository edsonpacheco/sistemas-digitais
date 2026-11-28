"""sd.painel_quine: o painel do nb09_quine (Quine-McCluskey passo a passo) sobre o sd.painel genérico.

    resolver_quine(exemplos, item, ia=True) -> ATUAL     a célula principal: item do slide -> painel
    meu_quine(variaveis, funcao, irrelevantes, ia=True, exemplos=None) -> ATUAL | None
    conferir_quine(ATUAL, resposta)                       "Confira a sua resposta" (tabela.conferir, exige o mínimo)
    CHAVES, SECAO_CHAVE, CAMPOS_MEU
Os termos são os da aula 12: binário, grupos pelo número de uns, combinar, par, quadra, traço, implicante primo,
tabela de cobertura, essencial, completar a cobertura.
"""
from __future__ import annotations

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, ler_funcao, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_funcao, tabela_html, etiqueta, CORES_GRUPO, LARANJA_FIG, LARANJA, AZUL, _lista, _pl)

__all__ = ["resolver_quine", "meu_quine", "conferir_quine", "painel_quine", "CHAVES", "SECAO_CHAVE", "CAMPOS_MEU",
           "TEMA", "COTIDIANO"]

TEMA = "Método de Quine-McCluskey: encontrar a expressão mais simples por tabelas, sem desenhar o mapa"
COTIDIANO = "o jogo dos sete erros, linhas de ônibus que passam pelo mesmo ponto, uma lista de chamada"
from .cenario import nome_em_prosa as _np

CHAVES = ["grupos", "tente", "combinar", "primos", "cobertura", "escolha", "final"]
SECAO_CHAVE = {3: "grupos", 4: "combinar", 5: "primos", 6: "cobertura", 7: "escolha", 8: "final", 9: "grupos",
               10: "final", 11: "combinar"}
CAMPOS_MEU = [
    ("variaveis", "as letras das entradas, uma por variável, sem espaço (ex.: ABCD; até 6 letras)"),
    ("funcao", "os mintermos, as linhas em que a saída vale 1 (0, 2, 5); ou uma expressão (A'B + C); ou a coluna de "
               "saída da tabela-verdade (0110..., com X nas linhas que nunca acontecem)"),
    ("irrelevantes", "as linhas que nunca acontecem (X), separadas por vírgula; vazio se não houver"),
]


def _mins(c):
    from .quine import _mins_do_cubo
    return _mins_do_cubo(c)


def _colunas_html(Q, ate=None):
    """As colunas de combinação: o termo em binário, os mintermos que ele junta, ✓ (combinou) ou 'primo'."""
    partes = []
    for k, col in enumerate(Q.colunas[:ate] if ate else Q.colunas):
        if not any(col):
            continue
        linhas, dest = [], {}
        for grupo in col:
            for j, lin in enumerate(grupo):
                marca = "✓" if lin["usado"] else etiqueta("primo", AZUL)
                if not lin["usado"]:
                    dest[len(linhas)] = "info"
                linhas.append([str(lin["nuns"]) if j == 0 else "", ", ".join(map(str, lin["mintermos"])),
                               f"<code>{lin['cubo']}</code>", marca])
        nome = {0: "Coluna 1: um termo por linha", 1: "Coluna 2: pares", 2: "Coluna 3: quadras",
                3: "Coluna 4: grupos de 8"}.get(k, f"Coluna {k + 1}")
        partes.append(f"<div style=\"margin-bottom:10px\"><b>{nome}</b>"
                      + tabela_html(["uns", "mintermos", "".join(Q.variaveis), ""], linhas, dest) + "</div>")
    return "".join(partes)


def _cobertura_html(Q, escolhidos=None):
    """Tabela de cobertura: linha = primo, coluna = mintermo. ⊗ = só este primo cobre a coluna."""
    from .quine import cubo_cobre
    from .expr import formatar
    ms = Q.mintermos
    linhas, dest = [], {}
    for i, c in enumerate(Q.primos):
        cel = []
        for m in ms:
            if cubo_cobre(c, m):
                unico = sum(cubo_cobre(o, m) for o in Q.primos) == 1
                cel.append("<b style=\"color:#b35c00\">⊗</b>" if unico else "×")
            else:
                cel.append("")
        tag = ""
        if c in Q.essenciais:
            tag, dest[i] = etiqueta("essencial", LARANJA), "repare"
        elif escolhidos and c in escolhidos:
            tag, dest[i] = etiqueta("escolhido", AZUL), "info"
        linhas.append([f"<code>{c}</code>", formatar(Q.termo(c)), tag] + cel)
    return tabela_html(["primo", "termo", ""] + [str(m) for m in ms], linhas, dest,
                       "Linhas: os implicantes primos. Colunas: os mintermos (os irrelevantes não entram). "
                       "×: o primo cobre o mintermo. ⊗: só este primo cobre a coluna.")


def _mapa_primos(Q, cubos, cores, titulo=""):
    """O mapa de Karnaugh da mesma função com os grupos dados (só até 5 variáveis)."""
    if len(Q.variaveis) > 5 or len(Q.variaveis) < 2:
        return None
    from .desenho import mapa_karnaugh
    from .expr import formatar
    val = {m: (1 if m in Q.mintermos else ("X" if m in Q.irrelevantes else 0)) for m in range(1 << len(Q.variaveis))}
    grupos = [{"celulas": set(_mins(c)), "rotulo": formatar(Q.termo(c)), "cor": cores[c]} for c in cubos]
    return mapa_karnaugh(Q.variaveis, val, grupos=grupos, titulo=titulo, legenda=False, cor_destaque=LARANJA_FIG)


def objetivo_padrao(Q):
    return (f"encontrar a expressão mais simples de {_np(Q.saida)} pelas tabelas de Quine-McCluskey (sem desenhar o mapa) "
            f"e conferir que ela vale o mesmo que a tabela-verdade.")


def campos_do_item(Q):
    return [("variaveis", "".join(Q.variaveis)), ("funcao", ", ".join(map(str, Q.mintermos))),
            ("irrelevantes", ", ".join(map(str, Q.irrelevantes)))]


def painel_quine(Q, codigo="", titulo="", origem="", contexto="", lista=False):
    from .expr import formatar
    from .desenho import circuito
    f = formatar
    vs = Q.variaveis
    cores = {c: CORES_GRUPO[i % len(CORES_GRUPO)] for i, c in enumerate(Q.primos)}
    dados = (f"entradas {', '.join(vs)}; a saída {_np(Q.saida)} vale 1 nas linhas {_lista(Q.mintermos) or '(nenhuma)'}"
             + (f"; linhas que nunca acontecem (X): {_lista(Q.irrelevantes)}" if Q.irrelevantes else "") + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    P.rodape_extra = "Cada primo tem a mesma cor no mapa e nos quadros."
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, None, tente="Este é um exercício da lista. Com os dados do enunciado, combine os pares, encontre os primos e "
                      "monte a tabela de cobertura no papel.")
    n1 = len(Q.mintermos) + len(Q.irrelevantes)
    P.passo("Binário e grupos pelo número de uns", _colunas_html(Q, ate=1), chave="grupos", secao="3",
            feito=f"Cada um dos {n1} {_pl(n1, 'número', 'números')} (mintermos"
                  + (" e irrelevantes" if Q.irrelevantes else "") + ") foi escrito em binário e posto no grupo do seu "
                  "número de uns.",
            porque="Só dois termos que diferem em **um** bit podem combinar, e isso só acontece entre grupos vizinhos "
                   "(um 1 a mais).",
            repare=("As linhas X entram nas tabelas: elas ajudam a combinar, mas não precisam ser cobertas."
                    if Q.irrelevantes else "O grupo diz quantos uns o número tem: 0101 está no grupo 2."),
            alt="Tabela com os mintermos em binário, separados pelo número de uns")
    npares = sum(len(g) for g in Q.colunas[1]) if len(Q.colunas) > 1 else 0
    nquad = sum(len(g) for g in Q.colunas[2]) if len(Q.colunas) > 2 else 0
    P.passo("Combinar os vizinhos, coluna a coluna", _colunas_html(Q), chave="combinar", secao="4",
            feito=f"Comparamos cada termo com os do grupo de baixo. Saíram **{npares}** {_pl(npares, 'par', 'pares')}"
                  + (f" e **{nquad}** {_pl(nquad, 'quadra', 'quadras')}" if nquad else "") + ".",
            porque="Dois termos que diferem em um bit só combinam: o bit que muda vira um **traço** (-). É o **T11, "
                   "adjacência**: xy + xy' = x.",
            repare="Quem combinou ganhou ✓. Termo sem ✓ não combina com mais ninguém: é um **implicante primo** "
                   "(marcado em azul).",
            alt="As colunas de combinação, com os termos que combinaram e os primos")
    mapa = _mapa_primos(Q, Q.primos, cores, "os primos no mapa")
    P.passo("Os implicantes primos", mapa if mapa is not None else
            "<p>" + ", ".join(f"<code>{c}</code> = {f(Q.termo(c))}" for c in Q.primos) + "</p>",
            chave="primos", secao="5",
            feito=_pl(len(Q.primos), "Sobrou **1** implicante primo (o termo sem ✓).",
                      f"Sobraram **{len(Q.primos)}** implicantes primos (os termos sem ✓)."),
            marcas=[(cores[c], f(Q.termo(c)), f"código {c}", "") for c in Q.primos],
            porque="Um implicante primo não pode crescer mais: combiná-lo com outro termo mudaria a função.",
            repare=("No mapa, cada primo é um grupo que não cabe dentro de um grupo maior: são os mesmos grupos do mapa de Karnaugh."
                    if mapa is not None else "Com 6 variáveis o mapa não cabe; as tabelas dão o mesmo resultado."),
            alt="Mapa de Karnaugh com os implicantes primos")
    if Q.essenciais:
        feito = (_pl(len(Q.essenciais), "**1** primo é **essencial**: ", f"**{len(Q.essenciais)}** primos são "
                 "**essenciais**: ") + _lista([f(Q.termo(c)) for c in Q.essenciais]) + ".")
        rep = "; ".join(f"a coluna {Q.motivo_essencial[c]} só tem × na linha de {f(Q.termo(c))}" for c in Q.essenciais)
        rep = rep[0].upper() + rep[1:] + "."
    else:
        feito = "**Nenhum** primo é essencial: toda coluna tem dois × ou mais."
        rep = "Quando isso acontece, a escolha toda fica para o próximo passo."
    P.passo("Tabela de cobertura e essenciais", _cobertura_html(Q), chave="cobertura", secao="6",
            feito=feito, repare=rep,
            marcas=[(cores[c], f(Q.termo(c)), "só ele cobre a coluna " + str(Q.motivo_essencial[c]), "essencial")
                    for c in Q.essenciais],
            porque="O × marca que o primo da linha cobre o mintermo da coluna. Uma coluna com um × só (⊗) só é "
                   "coberta por aquele primo: ele é **essencial** e entra com certeza.",
            alt="Tabela de cobertura com os essenciais marcados")
    resto = [c for c in Q.escolhidos if c not in Q.essenciais]
    from .quine import cubo_cobre
    cobertas = {m for m in Q.mintermos if any(cubo_cobre(c, m) for c in Q.essenciais)}
    faltam = [m for m in Q.mintermos if m not in cobertas]
    if resto:
        feito = (f"Depois dos essenciais ainda {_pl(len(faltam), 'faltava a coluna', 'faltavam as colunas')} "
                 f"{_lista(faltam)}. Entrou: " + _lista([f(Q.termo(c)) for c in resto]) + ".")
        porque = ("Entre as escolhas que cobrem o que faltou, ficamos com a de menos termos e, no empate, a de menos "
                  "letras. O programa testa todas as escolhas (método de Petrick).")
        rep = "Se houver outra escolha de mesmo custo, ela também está certa: use Confira a sua resposta."
    else:
        feito = "Os essenciais já cobrem todas as colunas: não é preciso escolher mais nenhum primo."
        porque = "Outro primo só repetiria colunas já cobertas: seria um termo a mais, sem necessidade."
        sobra = [c for c in Q.primos if c not in Q.escolhidos]
        rep = (_lista([f(Q.termo(c)) for c in sobra]) + _pl(len(sobra), " ficou de fora: é redundante.",
                                                           " ficaram de fora: são redundantes.")
               if sobra else "Todos os primos entram na resposta.")
    P.passo("Completar a cobertura", _cobertura_html(Q, Q.escolhidos), chave="escolha", secao="7",
            feito=feito, porque=porque, repare=rep,
            marcas=[(cores[c], f(Q.termo(c)), "cobre " + _lista([m for m in faltam if cubo_cobre(c, m)]), "escolhido")
                    for c in resto],
            alt="Tabela de cobertura com os primos escolhidos")
    try:
        circ = circuito(Q.expressao, saida=Q.saida)
    except Exception:
        circ = None
    mapa_f = _mapa_primos(Q, Q.escolhidos, cores, "a mesma resposta no mapa")
    figs = [x for x in (mapa_f, circ) if x is not None]
    P.passo("A expressão final, conferida", figs or None, chave="final", secao="8",
            resultado=f"{Q.saida} = {f(Q.expressao)}",
            feito=f"Somamos os primos escolhidos: {Q.custo[0]} {_pl(Q.custo[0], 'termo', 'termos')}, {Q.custo[1]} "
                  f"{_pl(Q.custo[1], 'letra', 'letras')} no total.",
            porque="O programa conferiu linha por linha da tabela-verdade: a expressão vale o mesmo que a função dada"
                   + (" (nas linhas X ela vale o que for mais simples)." if Q.irrelevantes else "."),
            repare="O mapa de Karnaugh chega aos mesmos grupos: os dois métodos procuram vizinhos que diferem em um bit.",
            alt=f"Mapa e circuito de {Q.saida} = {f(Q.expressao)}")
    from .quine import coberturas_minimas
    from .expr import Or, Const
    sols = coberturas_minimas(Q.primos, Q.mintermos, Q.essenciais)
    if len(sols) > 1:
        figs_a, marcas_a = [], []
        for k, sol in enumerate(sols[:3], 1):
            ts = [Q.termo(c) for c in sol]
            e = Const(0) if not ts else (ts[0] if len(ts) == 1 else Or(*ts))
            mp = _mapa_primos(Q, sol, cores, f"resposta {k}: {Q.saida} = {f(e)}")
            if mp is not None:
                figs_a.append(mp)
            marcas_a.append((CORES_GRUPO[(k - 1) % len(CORES_GRUPO)], f"{Q.saida} = {f(e)}", f"resposta {k}", ""))
        P.passo("Outras coberturas igualmente boas", figs_a or None, chave="alternativas", secao="7",
                feito=f"Esta função tem **{len(sols)}** respostas mínimas" + (" (mostramos 3)" if len(sols) > 3 else "")
                      + f", todas com {Q.custo[0]} termos e {Q.custo[1]} letras.",
                marcas=marcas_a,
                porque="Na tabela de cobertura, mais de uma escolha de primos cobre as colunas que faltavam com o mesmo "
                       "custo (o método de Petrick encontra todas).",
                repare="Qualquer uma delas está certa; a célula **Confira a sua resposta** aceita todas.",
                alt="Mapas com as respostas mínimas de mesmo custo")
    opc = ["1", "2", "3", "4", "5", "6 ou mais"]
    P.aposta("quantos implicantes primos esta função tem?", opc, certo=len(Q.primos), revela_em=P.indice("primos"))
    return P


def resolver_quine(exemplos, item, ia=True):
    from .cenario import validar_funcao, saida_do_exemplo
    from .quine import quine_mccluskey
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos))
        return {"meu_pendente": True}
    d = dict(ex["dados"], **validar_funcao(ex["dados"], max_vars=6))
    Q = quine_mccluskey(d["variaveis"], d["mintermos"], d["irrelevantes"],
                        saida=saida_do_exemplo(d["variaveis"], "", d, (ex.get("enunciado"), ex.get("contexto"))))
    P = painel_quine(Q, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""),
                     lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(Q)
    P.meu_campos = campos_do_item(Q)
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"Q": Q, "exemplo": ex, "painel": P}


def meu_quine(variaveis="", funcao="", irrelevantes="", ia=True, exemplos=None):
    from .quine import quine_mccluskey
    if not str(variaveis or "").strip() and not str(funcao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_funcao(exemplos),
                         motivo="Os campos estão vazios: preencha pelo menos variaveis e funcao.")
        return None
    d, como = ler_funcao(variaveis, funcao, irrelevantes, max_vars=6)
    Q = quine_mccluskey(d["variaveis"], d["mintermos"], d["irrelevantes"])
    P = painel_quine(Q, "✏️", "Seu problema", "os dados que você digitou", f"Li o campo funcao como {como}.")
    P.objetivo = objetivo_padrao(Q)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"Q": Q, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_quine(atual, resposta):
    from .cenario import caixa
    from .tabela import conferir
    if not atual or "Q" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    Q = atual["Q"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    if not str(resposta or "").strip():
        caixa(f"Resolva o {qual} no papel, digite a sua expressão no campo minha_resposta (por exemplo: "
              f"A'B + C) e aperte ▶. O programa diz se está certa, se é mínima e, se não estiver, onde difere.",
              "info", "Como usar:")
        return None
    return conferir(resposta, Q.mintermos, variaveis=Q.variaveis, irrelevantes=Q.irrelevantes, minimo=True)
