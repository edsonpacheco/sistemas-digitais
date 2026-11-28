"""sd.painel_simplifica: o painel do nb05_simplificador (simplificação algébrica, um teorema por passo).

    resolver_simplifica(exemplos, item, ia=True) -> ATUAL
    meu_simplifica(expressao, objetivo="soma de produtos", ia=True, exemplos=None) -> ATUAL | None
    conferir_simplifica(ATUAL, resposta)
    CHAVES ("inicio", "tente", "t1", "t2", ..., "minimo", "resposta"), SECAO_CHAVE, CAMPOS_MEU
Os termos são os das aulas 07.1 e 07.2: teorema (T1 a T13, mesma numeração da folha de consulta), literal (letra
escrita), soma de produtos, circuito, porta, tabela-verdade, mínimo.
"""
from __future__ import annotations

from .painel import (passo_enunciado, Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu,
                     exemplo_meu_expressao, _pl)

__all__ = ["resolver_simplifica", "meu_simplifica", "conferir_simplifica", "painel_simplifica", "CHAVES",
           "SECAO_CHAVE", "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Simplificação algébrica: escrever a mesma função lógica com menos letras, um teorema de cada vez"
COTIDIANO = "dizer a mesma frase com menos palavras, uma receita resumida, um atalho no caminho"
CHAVES = ["inicio", "tente", "t1", "t2", "t3", "...", "minimo", "resposta"]
SECAO_CHAVE = {4: "inicio", 5: "minimo", 6: "inicio", 7: "inicio", 8: "resposta", 9: "inicio"}
CAMPOS_MEU = [
    ("expressao", "a expressão, com uma letra por variável: A' (A barra), AB ou A·B (E), A+B (OU), A^B (OU-exclusivo) "
                  "e parênteses; ex.: A'B + AB + AB'"),
    ("objetivo", "soma de produtos (como na aula) ou o menor número de letras (pode ficar com parênteses)"),
]


def _forma(objetivo):
    return "livre" if str(objetivo or "").strip().lower().startswith("o menor") else "sop"


def _fig_enunciado(E0):
    """O enunciado de um exercício de simplificação: só o circuito da expressão (sem a tabela-verdade)."""
    from .desenho import circuito
    try:
        return circuito(E0)
    except Exception:
        return None


def painel_simplifica(S, codigo="", titulo="", origem="", contexto="", lista=False, resposta=None):
    from .expr import formatar, literais, portas
    from .desenho import painel_expressao, tabela_fig
    from .simplifica import TEOREMAS
    from .tabela import tabela_verdade, equivalentes
    f = formatar
    E0 = S.entrada
    dados = f"a expressão {f(E0)}, com {literais(E0)} {_pl(literais(E0), 'letra', 'letras')} (literais)."
    P = Painel(codigo, titulo, origem, contexto, dados)
    if lista:   # passo 1 = só o enunciado; nada do que o exercício pede antes de "Veja a resolução"
        passo_enunciado(P, _fig_enunciado(E0), tente="Este é um exercício da lista. Simplifique no papel, escrevendo o teorema de cada passo.")
    p0 = portas(E0)
    P.passo("A expressão de partida", painel_expressao(E0), chave="inicio", secao="4",
            feito=f"Esta é a expressão digitada: **{f(E0)}**. Ela tem {literais(E0)} "
                  f"{_pl(literais(E0), 'letra', 'letras')} e o circuito dela usa {p0['total']} "
                  f"{_pl(p0['total'], 'porta', 'portas')}.",
            porque="Simplificar é escrever a **mesma função** (a mesma tabela-verdade) com menos letras: menos letras, "
                   "circuito menor.",
            repare="Cada passo a seguir aplica **um** teorema da tabela T1 a T13 e é conferido pela tabela-verdade "
                   "antes de aparecer.",
            alt=f"Circuito e tabela-verdade de {f(E0)}")
    from .desenho import circuito, partes_marcadas, CORES
    import html as _hh

    def colorido(e, marcas, cor):
        return "".join(f"<span style=\"background:{cor};border-radius:4px;padding:0 3px\">{_hh.escape(t)}</span>" if m
                       else _hh.escape(t) for t, m in partes_marcadas(e, marcas))

    for k, p in enumerate(S.passos, 1):
        t = TEOREMAS[p.tid]
        la, ld = literais(p.antes), literais(p.depois)
        topo = ("<div style=\"font:18px/1.6 'DejaVu Sans Mono',Consolas,monospace;color:#1b1b1b\">"
                f"<div><span style=\"font:13px system-ui,Arial;color:#5d6673;display:inline-block;width:58px\">antes</span>"
                f"{colorido(p.antes, p.marcas_antes, CORES['antes'])}</div>"
                f"<div><span style=\"font:13px system-ui,Arial;color:#5d6673;display:inline-block;width:58px\">depois</span>"
                f"{colorido(p.depois, p.marcas_depois, CORES['depois'])}</div></div>")
        figs = None
        if la <= 16:
            try:
                figs = [circuito(p.antes, saida="antes"), circuito(p.depois, saida="depois")]
            except Exception:
                figs = None
        pa_, pd_ = portas(p.antes)["total"], portas(p.depois)["total"]
        P.passo(f"{t['num']} · {t['nome']}", figs, chave=f"t{k}", secao="4", topo_html=topo,
                feito=f"Aplicamos o **{t['num']}**, {t['nome']}: `{t['forma']}`.",
                porque=(f"Na expressão, {p.nota}." if p.nota else "O teorema vale para qualquer valor das letras.")
                       + " A tabela-verdade confere: antes e depois valem o mesmo em todas as linhas.",
                repare=(f"A parte em amarelo virou a parte em verde. Letras: {la} → {ld}; portas: {pa_} → {pd_} "
                        f"(os dois circuitos desenhados: antes e depois)."
                        + (" Este passo aumenta a expressão: ele prepara o próximo." if ld > la else "")),
                alt=f"Passo {k}: {f(p.antes)} vira {f(p.depois)}")
    tab = tabela_verdade({"partida": E0, "final": S.final, "mínima": S.minimo})
    lf = literais(S.final)
    P.passo("Chegou ao mínimo?", tabela_fig(tab, titulo="partida, final e mínima: a mesma coluna"), chave="minimo",
            secao="5", resultado=f"{f(S.final)}  ({lf} {_pl(lf, 'letra', 'letras')})",
            feito=(f"Depois de {len(S.passos)} {_pl(len(S.passos), 'passo', 'passos')}, a expressão ficou com {lf} "
                   f"{_pl(lf, 'letra', 'letras')}." if S.passos else
                   "Nenhum teorema diminuiu a expressão: ela já estava na forma mais simples que a busca encontrou."),
            porque=("O programa comparou com o método exato (Quine-McCluskey), que garante o mínimo: "
                    + ("a simplificação **chegou ao mínimo**." if S.chegou_ao_minimo else
                       f"o mínimo tem {literais(S.minimo)} letras, {f(S.minimo)}. Aplicar teoremas um a um nem sempre "
                       "mostra o caminho todo.")),
            repare="As três colunas da tabela são iguais: partida, final e mínima são a mesma função.",
            detalhe=S.conclusao(), alt="Tabela-verdade da partida, da final e da mínima")
    if resposta:
        try:
            from .expr import como_expr
            r = como_expr(resposta)
            igual = equivalentes(r, E0)
            tr = tabela_verdade({"partida": E0, "resposta": r})
            P.passo("Compare com a resposta proposta", tabela_fig(tr, destacar=[i for i in range(len(tr.linhas))
                                                                               if tr.linhas[i][2][0] != tr.linhas[i][2][1]],
                                                                 titulo="a partida e a resposta proposta"),
                    chave="resposta", secao="8",
                    feito=f"A resposta proposta é **{f(r)}**.",
                    porque=("As duas colunas são iguais em todas as linhas: é a mesma função." if igual else
                            "As colunas discordam nas linhas marcadas com ►: não é a mesma função."),
                    repare="Duas expressões são a mesma função quando a tabela-verdade das duas é igual linha a linha.",
                    alt="Tabela comparando a partida com a resposta proposta")
        except Exception:
            pass
    P.aposta("com quantas letras (literais) a expressão termina?", ["1", "2", "3", "4", "5", "6 ou mais"],
             certo=lf, revela_em=P.indice("minimo"))
    return P


def objetivo_padrao(S):
    alvo = "uma soma de produtos" if S.forma == "sop" else "a forma com menos letras"
    return (f"simplificar a expressão até {alvo}, aplicando um teorema por vez (T1 a T13), e conferir que a função "
            f"não mudou.")


def resolver_simplifica(exemplos, item, ia=True):
    from .cenario import validar_expressao
    from .simplifica import simplificar, simplificar_por_roteiro
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, objetivo="soma de produtos (como na aula)"))
        return {"meu_pendente": True}
    E0 = validar_expressao(ex["dados"].get("expressao"))
    roteiro = ex["dados"].get("roteiro")   # o caminho do slide, quando a aula segue outro igualmente certo
    S = simplificar_por_roteiro(E0, roteiro) if roteiro else simplificar(E0, forma="sop")
    P = painel_simplifica(S, ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""),
                          lista=eh_lista(ex), resposta=ex["dados"].get("resposta"))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(S)
    P.meu_campos = [("expressao", str(ex["dados"].get("expressao"))), ("objetivo", "soma de produtos (como na aula)")]
    abrir(P, ex, SECAO_CHAVE, ia, TEMA, COTIDIANO)
    return {"S": S, "E": E0, "exemplo": ex, "painel": P}


def meu_simplifica(expressao="", objetivo="soma de produtos (como na aula)", ia=True, exemplos=None):
    from .cenario import validar_expressao
    from .simplifica import simplificar
    if not str(expressao or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, exemplo_meu_expressao(exemplos, objetivo="soma de produtos (como na aula)"),
                         motivo="O campo expressao está vazio.")
        return None
    E0 = validar_expressao(expressao)
    S = simplificar(E0, forma=_forma(objetivo))
    P = painel_simplifica(S, "✏️", "Seu problema", "a expressão que você digitou")
    P.objetivo = objetivo_padrao(S)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"S": S, "E": E0, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_simplifica(atual, resposta):
    from .cenario import caixa
    from .tabela import conferir
    if not atual or "E" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    if not str(resposta or "").strip():
        caixa(f"Simplifique o {qual} no papel, digite o resultado no campo minha_resposta (por exemplo: A + B) e "
              f"aperte ▶. O programa diz se é a mesma função, se ainda dá para simplificar e, se errar, em que linha "
              f"da tabela.", "info", "Como usar:")
        return None
    return conferir(resposta, atual["E"], minimo=True)
