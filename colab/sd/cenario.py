"""sd.cenario: o cenário da aula no topo do notebook, a validação das entradas e as mensagens para o aluno.

Funções públicas (L1 e L2 usam nos notebooks):
    modo_aluno()      troca o erro cru do Python por uma mensagem em português (chamada na Preparação)
    escolher(exemplos, rotulo, meu=None, meu_contexto="", formato=None) -> dict
        exemplos: a lista injetada pelo build (registro _agent/exemplos/*.json); rotulo: o escolhido na caixa;
        "Meu problema" usa o dict `meu` (campos do formulário). Mostra o contexto e devolve
        {"id", "rotulo", "contexto", "dados"} com os dados já validados. Se o exemplo tem "codigo" (posto pelo
        build: "10.3", "07.1.2", "M3.10a"), mostra antes do contexto "Você escolheu <codigo> (<origem>): a
        resolução está na seção <secao>; compare com o slide."
        formato: "expressao" (nb04-06) ou "funcao" (nb07-10); outro valor/None: só confere que dados é um dict.
    validar_expressao(texto, max_vars=6) -> Expr
    validar_funcao(dados, min_vars=2, max_vars=5) -> {"variaveis": [...], "mintermos": [...], "irrelevantes": [...]}
        aceita {"variaveis", "mintermos", "irrelevantes"} ou {"variaveis", "expressao"} ou {"variaveis", "tabela"}
    ler_lista(texto, nome) -> list[int]          "0, 1, 5" -> [0, 1, 5] (mensagem clara se houver erro)
    aposta(pergunta, apostou, certo)             compara a aposta do aluno com o resultado
    saida_do_exemplo(variaveis, pedido="", dados=None) -> str
        nome da saída: o digitado no formulário, senão o campo "saida" do exemplo, senão F; se colidir com uma
        entrada (ex.: entrada F), troca por S, Y, Z... e avisa. Nunca "F = F' + AT".
    caixa(texto, tipo="info"|"ok"|"erro"|"aviso")
    ErroAluno(ValueError)                        erro de entrada com mensagem para o aluno
Campos ACRESCENTADOS (opcionais): em "dados", "forma": "SOP" | "POS" (nb08: agrupar 1 ou 0); no exemplo,
"fixo": true (só nos provisórios do fonte: fica sempre em primeiro na caixa, como o A·B + C do nb00).
"""
from __future__ import annotations

import html as _html
import re as _re

from .expr import como_expr, variaveis as _vars_de, ErroDeSintaxe, _lista_vars, nome_saida

__all__ = ["modo_aluno", "escolher", "validar_expressao", "validar_funcao", "ler_lista", "aposta", "caixa",
           "ErroAluno", "MEU_PROBLEMA", "saida_do_exemplo", "nome_saida", "nome_em_prosa"]

MEU_PROBLEMA = "Meu problema (edite os campos abaixo)"


class ErroAluno(ValueError):
    pass


def caixa(texto, tipo="info", titulo=None):
    from .explica import mostrar_html
    cores = {"info": "#1f5fa8", "ok": "#0a7a2f", "erro": "#b00020", "aviso": "#b26b00"}
    cor = cores.get(tipo, "#1f5fa8")
    t = f"<b style='color:{cor}'>{_html.escape(titulo)}</b> " if titulo else ""
    mostrar_html(f"<div style='border-left:6px solid {cor};background:#f7f9fc;color:#1b1b1b;padding:8px 12px;margin:6px 0'>"
                 f"{t}{_html.escape(texto).replace(chr(10), '<br>')}</div>", (titulo + " " if titulo else "") + texto)


_CRU = _re.compile(r"invalid literal|could not convert|not enough values|too many values|is not in list|"
                  r"empty sequence|argument is empty|math domain|out of range|substring not found|unpack|must be|expected")


def _frase(t):
    """Primeira letra maiúscula e ponto final, sem mexer no resto (a mensagem pode começar com aspas)."""
    t = str(t).strip()
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t if not t or t[-1] in ".!?:" else t + "."


def _mensagem(exc):
    if isinstance(exc, (ErroAluno, ErroDeSintaxe)):
        return str(exc)
    if isinstance(exc, KeyError):
        return _frase(str(exc.args[0]) if exc.args else str(exc))
    if isinstance(exc, ValueError):
        t = str(exc)
        if _CRU.search(t) or not t.strip():
            # mensagem do próprio Python (em inglês): o aluno não tem como agir sobre ela
            return ("Um dos campos tem um valor que o programa não conseguiu ler (por exemplo, letras onde devia "
                    "haver um número, ou um campo vazio). Confira o que você digitou em cada campo.")
        return _frase(t)
    if isinstance(exc, NameError):
        return ("O programa ainda não foi carregado nesta sessão. Aperte o ▶ da célula «Resolução passo a passo» "
                "(a primeira do notebook) e depois o desta célula de novo.")
    if isinstance(exc, (ModuleNotFoundError, ImportError)):
        return ("A biblioteca do curso não foi carregada. Aperte o ▶ da célula «Resolução passo a passo» (a primeira "
                "do notebook) e depois o desta célula de novo.")
    if isinstance(exc, AssertionError):
        return ("O programa conferiu a própria conta e encontrou uma inconsistência. Isso não é culpa sua: anote o "
                "exemplo e avise o professor.")
    return (f"Algo deu errado ({type(exc).__name__}). Tente: Ambiente de execução → Reiniciar sessão e depois "
            f"Executar tudo. Se continuar, avise o professor.")


def modo_aluno():
    """Instala o tratamento de erros amigável (só tem efeito dentro do notebook)."""
    try:
        from IPython import get_ipython
        ip = get_ipython()
        if ip is None:
            return False

        def tratar(shell, etype, evalue, tb, tb_offset=None):
            caixa(_mensagem(evalue) + "\n\nCorrija o campo indicado e rode a célula de novo.", "erro",
                  "Ops, não deu para continuar:")
            return None
        ip.set_custom_exc((Exception,), tratar)
        return True
    except Exception:
        return False


def ler_lista(texto, nome="mintermos"):
    if texto is None:
        return []
    if isinstance(texto, (list, tuple, set)):
        itens = list(texto)
    else:
        t = str(texto).replace(";", ",").replace(" ", ",")
        itens = [x for x in t.split(",") if x.strip()]
    out = []
    for x in itens:
        try:
            out.append(int(str(x).strip()))
        except ValueError:
            raise ErroAluno(f"Em {nome}, '{x}' não é um número inteiro. Escreva os números separados por vírgula, "
                            f"por exemplo: 0, 1, 5") from None
    return out


def validar_expressao(texto, max_vars=6):
    if texto is None or not str(texto).strip():
        raise ErroAluno("A expressão está vazia. Digite algo como A'B + AB (A' lê-se \"A barra\": o contrário de A).")
    try:
        e = como_expr(str(texto))
    except ErroDeSintaxe as x:
        raise ErroAluno(f"Não consegui ler a expressão. {x}\nUse letras (uma por variável), ' para o complemento, "
                        f"+ para OU, · ou * (ou nada) para E, ^ para OU-exclusivo, e parênteses.") from None
    vs = _vars_de(e)
    if len(vs) > max_vars:
        raise ErroAluno(f"A expressão tem {len(vs)} variáveis ({', '.join(vs)}); aqui o limite é {max_vars}. "
                        f"Lembre que cada letra é uma variável: AB é A·B, não uma variável chamada AB.")
    return e


def validar_funcao(dados, min_vars=2, max_vars=5):
    if not isinstance(dados, dict):
        raise ErroAluno("Os dados do exemplo deveriam ser um conjunto de campos (variaveis, mintermos...).")
    vtxt = dados.get("variaveis")
    if not vtxt:
        if dados.get("expressao"):
            vs = _vars_de(validar_expressao(dados["expressao"], max_vars))
        else:
            raise ErroAluno("Falta o campo variaveis (por exemplo: ABC).")
    else:
        vs = _lista_vars(str(vtxt).replace(" ", "") if "," not in str(vtxt) else vtxt)
    for v in vs:
        if len(v) != 1 or not v.isalpha():
            raise ErroAluno(f"Cada variável é UMA letra; '{v}' não serve. Escreva, por exemplo, ABCD.")
    if len(set(vs)) != len(vs):
        raise ErroAluno(f"Há variável repetida em {''.join(vs)}.")
    if not min_vars <= len(vs) <= max_vars:
        raise ErroAluno(f"Use de {min_vars} a {max_vars} variáveis (você deu {len(vs)}: {''.join(vs)}).")
    N = 1 << len(vs)
    tab = dados.get("tabela")
    mins = dados.get("mintermos")
    expr = dados.get("expressao")
    if tab not in (None, "", []):
        col = [c for c in tab if str(c).strip() not in ("", ",")] if not isinstance(tab, str) else \
            [c for c in tab if not c.isspace() and c != ","]
        if len(col) != N:
            raise ErroAluno(f"Com {len(vs)} variáveis a tabela tem {N} linhas, então a coluna de saída precisa de "
                            f"{N} valores (0, 1 ou X); vieram {len(col)}.")
        m, d = [], []
        for i, c in enumerate(col):
            c = str(c).upper()
            if c == "1":
                m.append(i)
            elif c in ("X", "-"):
                d.append(i)
            elif c != "0":
                raise ErroAluno(f"Na tabela, use só 0, 1 ou X (linha {i} tem '{c}').")
        return {"variaveis": vs, "mintermos": m, "irrelevantes": d}
    if mins not in (None, "", []) or (mins == [] and not expr):
        m = ler_lista(mins, "mintermos")
        d = ler_lista(dados.get("irrelevantes"), "irrelevantes")
        for x in m + d:
            if not 0 <= x < N:
                raise ErroAluno(f"Com {len(vs)} variáveis as linhas vão de 0 a {N - 1}; o número {x} não existe.")
        rep = sorted(set(m) & set(d))
        if rep:
            raise ErroAluno((f"A linha {rep[0]} aparece" if len(rep) == 1 else
                             f"As linhas {', '.join(map(str, rep))} aparecem")
                            + " como mintermo e como irrelevante ao mesmo tempo: cada linha é uma coisa ou outra.")
        return {"variaveis": vs, "mintermos": sorted(set(m)), "irrelevantes": sorted(set(d))}
    if expr:
        e = validar_expressao(expr, max_vars)
        fora = [v for v in _vars_de(e) if v not in vs]
        if fora:
            raise ErroAluno(f"A expressão usa {', '.join(fora)}, que não está em variaveis = {''.join(vs)}.")
        from .expr import mintermos as _mins
        d = ler_lista(dados.get("irrelevantes"), "irrelevantes")
        m = _mins(e, vs)
        return {"variaveis": vs, "mintermos": m, "irrelevantes": sorted(set(d) - set(m)), "expressao": str(expr)}
    raise ErroAluno("Informe os mintermos, ou uma expressão, ou a coluna da tabela-verdade.")


def escolher(exemplos, rotulo, meu=None, meu_contexto="", formato=None, max_vars=5):
    exemplos = list(exemplos or [])
    if rotulo == MEU_PROBLEMA or rotulo.startswith("Meu problema"):
        ex = {"id": "meu", "rotulo": MEU_PROBLEMA, "contexto": meu_contexto or "O seu problema.",
              "dados": dict(meu or {})}
    else:
        achados = [e for e in exemplos if e.get("rotulo") == rotulo]
        if not achados:
            raise ErroAluno(f"Não encontrei o exemplo '{rotulo}'. Escolha de novo na caixa e rode a célula.")
        ex = dict(achados[0])
    dados = ex.get("dados")
    if ex["id"] == "meu" and isinstance(dados, dict) and dados.get("entrada"):
        # o formulário tem os três campos; vale só o escolhido em "entrada"
        escolhido = dados["entrada"]
        dados = {k: v for k, v in dados.items()
                 if k not in ("mintermos", "irrelevantes", "expressao", "tabela") or k == escolhido
                 or (k == "irrelevantes" and escolhido in ("mintermos", "expressao"))}
    if not isinstance(dados, dict):
        raise ErroAluno(f"O exemplo '{ex.get('rotulo')}' veio sem dados válidos (avise o professor).")
    try:
        if formato == "expressao":
            texto = dados.get("expressao")
            e = validar_expressao(texto)
            dados = dict(dados, expressao=str(texto), _expr=e)
        elif formato == "funcao":
            dados = dict(dados, **validar_funcao(dados, max_vars=max_vars))
    except ErroAluno as x:
        if ex["id"] == "meu":
            raise
        raise ErroAluno(f"O exemplo '{ex.get('rotulo')}' está malformado: {x} (avise o professor; enquanto isso, "
                        f"escolha outro exemplo).") from None
    ex["dados"] = dados
    if ex.get("codigo"):
        lista = str(ex.get("origem", "")).startswith("Lista")
        onde = f": a resolução está na seção «{ex['secao']}» deste notebook" if ex.get("secao") else ""
        caixa(f"Você escolheu {ex['codigo']} ({ex.get('origem', '')}){onde}; compare com "
              f"{'a sua resolução da lista' if lista else 'o slide'}.", "ok", "Item escolhido:")
    caixa(ex.get("contexto", ""), "info", f"{ex.get('rotulo', '')}:")
    return ex


def aposta(pergunta, apostou, certo):
    """Mostra a aposta ao lado do resultado. apostou vazio/None: só mostra o resultado."""
    if apostou in (None, "", -1):
        caixa(f"{pergunta} Resultado: {certo}. (Da próxima vez, aposte antes de rodar!)", "info", "Aposta:")
        return
    ok = str(apostou).strip().replace(" ", "").upper() == str(certo).strip().replace(" ", "").upper()
    if ok:
        caixa(f"{pergunta} Você apostou {apostou} e acertou: {certo}.", "ok", "Aposta:")
    else:
        caixa(f"{pergunta} Você apostou {apostou}; o resultado é {certo}. Olhe o passo a passo para ver onde a "
              f"intuição e a conta se separaram.", "aviso", "Aposta:")


def nome_em_prosa(nome):
    """O nome da saída dentro de uma frase: uma letra minúscula sozinha (o segmento e) vai em itálico, para não ser
    lida como a conjunção ("a saída e vale 1"). Nas equações (e = B'D' + ...) o nome vai puro."""
    nome = str(nome)
    return f"*{nome}*" if len(nome) == 1 and nome.islower() else nome


def saida_do_exemplo(vs, pedido="", dados=None, textos=()):
    """textos: o enunciado e o contexto do item. Sem campo "saida", procura neles "Y = ..." com uma letra que não é
    entrada (ex.: "o alarme toca quando...: Y = PT + AM'"), para o painel usar o mesmo nome do slide."""
    pref = str(pedido or "").strip() or str((dados or {}).get("saida") or "").strip()
    if not pref:
        import re as _re
        usados = {str(v) for v in (vs or [])}
        for t in textos or ():
            # maiúscula ou minúscula: os segmentos do display são a, b, ..., g, e as aulas 05 e 06 usam y e z
            for m in _re.finditer(r"(?<![A-Za-z'(])([A-Za-z])\s*=\s*(?=[A-Z(Σ∑])", str(t or "")):
                if m.group(1) not in usados:
                    pref = m.group(1)
                    break
            if pref:
                break
    nome = nome_saida(vs, pref or None)
    if pref and nome != pref:
        caixa(f"'{pref}' já é o nome de uma entrada; para não confundir, a saída vai se chamar {nome}.", "aviso")
    return nome
