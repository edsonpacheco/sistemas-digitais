"""sd.painel_nand_nor: o painel do nb06_nand_nor (circuitos só com NAND ou só com NOR).

    resolver_nand_nor(exemplos, item, ia=True) -> ATUAL      o item diz a porta em dados["porta"] (padrão NAND)
    meu_nand_nor(expressao, porta="NAND", ia=True, exemplos=None) -> ATUAL | None
    conferir_nand_nor(ATUAL, resposta)                          mesma função? só a porta pedida?
    CHAVES, SECAO_CHAVE, CAMPOS_MEU
Os termos são os da aula 08: porta universal, NAND, NOR, inversor (entradas ligadas juntas), dupla negação (T5),
De Morgan (T12), dois níveis, NAND-NAND, NOR-NOR, bolinha, CI 7400 / 7402.
"""
from __future__ import annotations

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_expressao, tabela_html, _pl, pede_a_expressao)

__all__ = ["resolver_nand_nor", "meu_nand_nor", "conferir_nand_nor", "painel_nand_nor", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Portas universais: montar qualquer circuito só com portas NAND ou só com portas NOR"
COTIDIANO = "uma caixa de peças de um tipo só, um interruptor duplo, uma tomada com adaptador"
CHAVES = ["universal", "tente", "dois_niveis", "porta_a_porta", "cis", "erro"]
SECAO_CHAVE = {3: "universal", 4: "dois_niveis", 5: "dois_niveis", 6: "porta_a_porta", 7: "cis", 8: "universal",
               9: "dois_niveis", 10: "erro"}
CAMPOS_MEU = [
    ("expressao", "a expressão, com uma letra por variável: A' (A barra), AB (E), A+B (OU); ex.: PT + AM'"),
    ("porta", "NAND ou NOR: a porta com que montar o circuito"),
]


def painel_nand_nor(E, porta, codigo="", titulo="", origem="", contexto="", lista=False, saida="F"):
    from .expr import formatar, variaveis, mintermos, portas, Not, And, Or
    from .quine import minimo_sop, minimo_pos
    from .universais import universal, nand_nand, nor_nor, so_nand, so_nor, estimar_cis
    from .desenho import circuito, tabela_fig
    from .tabela import tabela_verdade, equivalentes
    f = formatar
    vs = variaveis(E)
    m = mintermos(E, vs)
    SOP, POS = minimo_sop(vs, m), minimo_pos(vs, m)
    outra = "NOR" if porta == "NAND" else "NAND"
    alvo = "OR" if porta == "NAND" else "AND"
    dados = f"{saida} = {f(E)}; montar só com portas **{porta}**."
    P = Painel(codigo, titulo, origem, contexto, dados)
    # 1. universalidade
    us = {k: universal(k, porta) for k in ("NOT", "AND", "OR")}
    P.passo(f"{porta} e {outra} sozinhas fazem tudo", [circuito(us[k].resultado, saida=k) for k in ("NOT", "AND", "OR")],
            chave="universal", secao="3",
            feito=f"Só com {porta} fizemos o NÃO ({us['NOT'].portas_depois['total']} porta), o E "
                  f"({us['AND'].portas_depois['total']}) e o OU ({us['OR'].portas_depois['total']}).",
            porque="Quem faz NÃO, E e OU faz qualquer circuito: por isso NAND e NOR são **portas universais**.",
            repare=(f"O inversor é uma {porta} com as duas entradas ligadas juntas. "
                    + ("O OU é uma NAND com as entradas invertidas (De Morgan, T12)." if porta == "NAND" else
                       "O E é uma NOR com as entradas invertidas (De Morgan, T12).")),
            alt=f"Circuitos de NOT, AND e OR feitos só com {porta}")
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito=f"Este é um exercício da lista. Monte no papel o circuito só com {porta} e conte as portas.",
                porque="Quem tenta antes de ver a resposta descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua expressão só com " + porta + ", use a célula **Confira a sua resposta**. A "
                       "resolução aparece quando você tocar no botão.")
        P.travar_apos("tente")
    # 2. dois níveis
    if porta == "NAND":
        conv, base, nome_base = nand_nand(SOP), SOP, "soma de produtos"
    else:
        conv, base, nome_base = nor_nor(POS), POS, "produto de somas"
    pb, pc = portas(base), portas(conv.resultado)
    cis = estimar_cis(pc)
    P.passo(f"{nome_base.capitalize()} para {porta}-{porta}", [circuito(base, saida=saida),
                                                              circuito(conv.resultado, saida=saida)],
            chave="dois_niveis", secao="4" if porta == "NAND" else "5",
            resultado=f"{saida} = {f(conv.resultado)}",
            feito=f"Partimos da {nome_base} mínima, `{f(base)}` ({pb['total']} portas), negamos duas vezes (T5) e "
                  f"aplicamos De Morgan (T12) na negação de dentro: cada porta virou {porta}.",
            porque=f"Negar duas vezes não muda nada; De Morgan troca a operação. O desenho é o mesmo de dois níveis, "
                   f"só que com {porta} no lugar de cada porta.",
            repare=f"As bolinhas aparecem aos pares e se cancelam. Total: {pc['total']} {_pl(pc['total'], 'porta', 'portas')} "
                   f"{porta}, {cis['total']} {_pl(cis['total'], 'CI', 'CIs')} ({cis['descricao']}).",
            alt=f"Circuito em dois níveis e o mesmo circuito só com {porta}")
    # 3. porta a porta
    c6 = so_nand(E) if porta == "NAND" else so_nor(E)
    p6 = c6.portas_depois
    P.passo(f"Um circuito qualquer para só {porta}", [circuito(E, saida=saida), circuito(c6.resultado, saida=saida)],
            chave="porta_a_porta", secao="6",
            feito=f"A expressão como foi digitada, `{f(E)}`, foi convertida porta por porta: {p6['total']} "
                  f"{_pl(p6['total'], 'porta', 'portas')} {porta}.",
            porque=f"Cada porta vira a equivalente em {porta}; onde aparecem dois inversores seguidos, eles se "
                   f"cancelam (T5, involução).",
            repare="Se sobrar uma bolinha sozinha, ela vira um inversor feito da mesma porta (entradas ligadas).",
            detalhe="\n".join(f"{k}. {p['acao']}: `{p['antes']}` → `{p['depois']}` ({p['porque']})"
                              for k, p in enumerate(c6.passos, 1)),
            alt=f"O circuito original e o circuito só com {porta}")
    # 4. CIs
    mont = {"AND-OR (soma de produtos)": SOP, "OR-AND (produto de somas)": POS,
            "NAND-NAND": nand_nand(SOP).resultado, "NOR-NOR": nor_nor(POS).resultado,
            f"só {porta}, porta a porta": c6.resultado}
    linhas, dest, cand = [], {}, []
    for i, (nome, ex) in enumerate(mont.items()):
        p = portas(ex)
        ci = estimar_cis(p)
        so = all(k.startswith(porta) for k in p if k not in ("total", "entradas"))
        if so:
            cand.append(((ci["total"], p["total"]), nome))
            dest[i] = "ok"
        linhas.append([nome, f"<code>{f(ex)}</code>", str(p["total"]), str(ci["total"]), ci["descricao"]])
    melhor = min(cand) if cand else None
    P.passo("Quantas portas e quantos CIs?", tabela_html(["montagem", "expressão", "portas", "CIs", "quais CIs"],
                                                         linhas, dest, f"Em verde, as montagens só com {porta}."),
            chave="cis", secao="7",
            resultado=(f"Só com {porta}: {melhor[1]}, {melhor[0][0]} {_pl(melhor[0][0], 'CI', 'CIs')}" if melhor else ""),
            feito="A mesma função foi montada de cinco jeitos; a tabela conta portas e CIs (chips) da série 74.",
            porque=f"Um CI {'7400' if porta == 'NAND' else '7402'} traz 4 portas {porta}: o que decide na bancada é "
                   f"quantos CIs, e de quantos tipos.",
            repare="A montagem com menos portas nem sempre é a com menos CIs: uma porta sobrando no chip não custa nada.",
            alt="Tabela comparando as montagens")
    # 5. erro comum: trocar só a porta de saída
    if porta == "NAND":
        partes = list(SOP.filhos) if isinstance(SOP, Or) else [SOP]
        ingenua, certa = Not(And(*partes)), SOP
    else:
        partes = list(POS.filhos) if isinstance(POS, And) else [POS]
        ingenua, certa = Not(Or(*partes)), POS
    if len(partes) >= 2:
        t = tabela_verdade({"certo": certa, "trocado": ingenua}, vs)
        dif = [i for i, _, s_ in t.linhas if s_[0] != s_[1]]
        P.passo("Erro comum: trocar a porta e esquecer as bolinhas", tabela_fig(t, destacar=dif,
                                                                               titulo="certo × porta trocada"),
                chave="erro", secao="10",
                feito=f"Trocamos só a porta de saída por {porta}, sem as bolinhas aos pares: `{f(ingenua)}`.",
                porque=f"A {porta} é a porta com a saída invertida: sem o par de inversões, a função muda.",
                repare=f"As linhas marcadas com ► ({len(dif)} de {len(t.linhas)}) são onde o circuito trocado erra.",
                alt="Tabela comparando o circuito certo com o trocado")
    certo_ap = us["OR" if porta == "NAND" else "AND"].portas_depois["total"]
    P.aposta(f"quantas portas {porta} são precisas para fazer uma porta {alvo} de duas entradas?",
             ["1", "2", "3", "4", "5", "6 ou mais"], certo=certo_ap, revela_em=P.indice("universal"))
    return P


def _porta(d):
    from .cenario import ErroAluno
    p = str(d.get("porta") or "NAND").strip().upper()
    if p not in ("NAND", "NOR"):
        raise ErroAluno(f"A porta '{p}' não serve aqui: use NAND ou NOR.")
    return p


def objetivo_padrao(porta):
    return f"montar a mesma função só com portas {porta}, conferir pela tabela-verdade e contar portas e CIs."


def resolver_nand_nor(exemplos, item, ia=True):
    from .cenario import validar_expressao, saida_do_exemplo
    from .expr import variaveis
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, porta="NAND"))
        return {"meu_pendente": True}
    E = validar_expressao(ex["dados"].get("expressao"))
    porta = _porta(ex["dados"])
    s = saida_do_exemplo(variaveis(E), "", ex["dados"], (ex.get("enunciado"), ex.get("contexto")))
    P = painel_nand_nor(E, porta, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""),
                        ex.get("contexto", ""), lista=eh_lista(ex), saida=s)
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(porta)
    if pede_a_expressao(ex):   # o item pede a expressão: o quadro "O que vamos fazer" não a entrega (Fable 3)
        P.dados = f"entradas {', '.join(variaveis(E))}; a saída é {s}; montar só com portas **{porta}**."
    P.meu_campos = [("expressao", str(ex["dados"].get("expressao"))), ("porta", porta)]
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"E": E, "porta": porta, "exemplo": ex, "painel": P}


def meu_nand_nor(expressao="", porta="NAND", ia=True, exemplos=None):
    from .cenario import validar_expressao, saida_do_exemplo
    from .expr import variaveis
    if not str(expressao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, porta="NAND"), motivo="O campo expressao está vazio.")
        return None
    E = validar_expressao(expressao)
    p = _porta({"porta": porta})
    P = painel_nand_nor(E, p, "✏️", "Seu problema", "a expressão que você digitou",
                        saida=saida_do_exemplo(variaveis(E), ""))
    P.objetivo = objetivo_padrao(p)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"E": E, "porta": p, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_nand_nor(atual, resposta):
    from .cenario import caixa
    from .universais import conferir_so_nand
    if not atual or "E" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    p = atual["porta"]
    if not str(resposta or "").strip():
        ex = "((AB)'(CD)')'" if p == "NAND" else "((A + B)' + (C + D)')'"
        caixa(f"Converta a expressão para só {p} no papel e digite. Escreva cada {p} como "
              + ("produto barrado: NAND(A, B) = (AB)'; inversor = (AA)'." if p == "NAND" else
                 "soma barrada: NOR(A, B) = (A + B)'; inversor = (A + A)'.")
              + f" Exemplo de formato: {ex}. O programa confere a função e o tipo de porta.", "info", "Como usar:")
        return None
    return conferir_so_nand(resposta, atual["E"], tipo=p)
