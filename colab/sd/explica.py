"""sd.explica: explicação de cada etapa, determinística (sempre) e pelo Gemini do Colab (se der).

Contrato:
    explicar(titulo, passos, contexto="", usar_ia=None) -> None
        passos: lista de dicts com ao menos {"acao", "antes", "depois", "porque"}.
        1) Mostra SEMPRE a explicação determinística montada dos passos (é ela que vale).
        2) Depois tenta o Gemini grátis do Colab (módulo google.colab.ai) com um pedido para NARRAR os
           passos, em português, para iniciante, sem calcular nada novo. Qualquer falha (fora do Colab,
           sem login, cota, demora, erro) cai em silêncio para só a determinística, sem travar.
        Não devolve nada (para não repetir o texto no fim da célula); o texto sai de texto_deterministico().
    texto_deterministico(titulo, passos, contexto="") -> str   (Markdown)
    perguntar_ia(prompt) -> str | None                          (None se o Gemini não estiver disponível)
    configurar(usar_ia=None, modelo=None, tempo_max=None)        liga/desliga a IA para o notebook todo
    ia_disponivel() -> bool
    mostrar_md(texto), mostrar_html(html)                        saída bonita no notebook, texto no terminal

API do Colab usada (conferida no código-fonte de googlecolab/colabtools, google/colab/ai.py, em 2026-11-26):
    from google.colab import ai        # ImportError fora do Colab
    ai.generate_text(prompt, model_name=<padrão do Colab>, stream=False) -> str
    ai.list_models() -> list[str]
"""
from __future__ import annotations

import concurrent.futures as _cf

__all__ = ["explicar", "texto_deterministico", "perguntar_ia", "configurar", "ia_disponivel",
           "mostrar_md", "mostrar_html", "AVISO_IA"]

AVISO_IA = "explicação gerada por IA: pode errar; o passo a passo acima é o que vale"

_CFG = {"usar_ia": True, "modelo": None, "tempo_max": 60.0}
_ESTADO = {"falhou": False, "motivo": None}
_CACHE: dict = {}


def configurar(usar_ia=None, modelo=None, tempo_max=None):
    """Ex.: configurar(usar_ia=False) desliga o Gemini (só a explicação do programa)."""
    if usar_ia is not None:
        _CFG["usar_ia"] = bool(usar_ia)
        if usar_ia:
            _ESTADO["falhou"] = False
    if modelo is not None:
        _CFG["modelo"] = modelo
    if tempo_max is not None:
        _CFG["tempo_max"] = float(tempo_max)
    return dict(_CFG)


def _no_notebook() -> bool:
    try:
        from IPython import get_ipython
        ip = get_ipython()
        return ip is not None and ip.__class__.__name__ != "TerminalInteractiveShell"
    except Exception:
        return False


def mostrar_md(texto: str):
    if _DESTINO["f"] is not None:
        from .painel import _md
        _DESTINO["f"](_md(texto))
        return
    if _no_notebook():
        from IPython.display import display, Markdown
        display(Markdown(texto))
    else:
        print(texto)


_DESTINO = {"f": None}   # quando a caixa de itens (sd.painel.seletor) refaz o painel, o HTML vai para a saída dela


def mostrar_html(html: str, texto_alternativo: str | None = None):
    if _DESTINO["f"] is not None:
        _DESTINO["f"](html)
        return
    if _no_notebook():
        from IPython.display import display, HTML
        display(HTML(html))
    else:
        print(texto_alternativo if texto_alternativo is not None else html)


def texto_deterministico(titulo, passos, contexto="") -> str:
    linhas = [f"**{titulo}**", ""]
    if contexto:
        linhas += [contexto, ""]
    for k, p in enumerate(passos, 1):
        acao = p.get("acao", "")
        antes = p.get("antes", "")
        depois = p.get("depois", "")
        porque = p.get("porque", "")
        regra = p.get("regra", "")
        notar = p.get("notar", "")
        s = f"{k}. **{acao}**"
        if antes or depois:
            if antes and depois and antes != depois:
                s += f": `{antes}` → `{depois}`"
            else:
                s += f": `{depois or antes}`"
        if regra and regra not in porque:
            s += f". *Regra:* {regra}"
        if porque:
            s += f". *Por quê:* {porque}"
        if notar:
            s += f". *Repare:* {notar}"
        linhas.append(s)
    return "\n".join(linhas)


def ia_disponivel() -> bool:
    if not _CFG["usar_ia"] or _ESTADO["falhou"]:
        return False
    try:
        from google.colab import ai  # noqa: F401
        return True
    except Exception as e:  # fora do Colab: ImportError
        _ESTADO["falhou"] = True
        _ESTADO["motivo"] = f"{type(e).__name__}: {e}"
        return False


def perguntar_ia(prompt: str):
    """Manda o prompt ao Gemini do Colab. Devolve o texto ou None (em qualquer falha)."""
    if not ia_disponivel():
        return None
    if prompt in _CACHE:
        return _CACHE[prompt]
    try:
        from google.colab import ai

        def chamar():
            if _CFG["modelo"]:
                return ai.generate_text(prompt, model_name=_CFG["modelo"])
            return ai.generate_text(prompt)
        ex = _cf.ThreadPoolExecutor(max_workers=1)
        fut = ex.submit(chamar)
        try:
            r = fut.result(timeout=_CFG["tempo_max"])
        finally:
            ex.shutdown(wait=False)
        if not isinstance(r, str):  # por segurança, se vier um gerador
            r = "".join(x for x in r if x)
        r = r.strip()
        if not r:
            return None
        _CACHE[prompt] = r
        return r
    except Exception as e:
        _ESTADO["motivo"] = f"{type(e).__name__}: {e}"
        # erro de cota/login tende a se repetir: desliga para o resto da sessão
        _ESTADO["falhou"] = True
        return None


def _prompt(titulo, passos, contexto):
    desc = []
    for k, p in enumerate(passos, 1):
        desc.append(f"Passo {k}: {p.get('acao', '')}. Antes: {p.get('antes', '')}. Depois: {p.get('depois', '')}. "
                    f"Justificativa: {p.get('porque', '')}.")
    return (
        "Você é monitor de Sistemas Digitais para alunos do primeiro ano de Engenharia Elétrica, que sabem pouca "
        "matemática formal. Abaixo estão os passos que um programa JÁ EXECUTOU e CONFERIU por tabela-verdade. "
        "Sua tarefa: NARRAR esses passos em português do Brasil, em linguagem simples, um parágrafo curto por passo, "
        "dizendo o que foi feito e por que funciona, com um exemplo concreto quando ajudar. Regras: não calcule nada "
        "novo; não mude nenhum resultado; não pule nem acrescente passos; se algo parecer estranho, diga apenas que o "
        "aluno deve conferir no passo a passo do programa. Use no máximo 200 palavras. Não use travessão.\n\n"
        f"Tema: {titulo}\n" + (f"Contexto: {contexto}\n" if contexto else "") + "\n".join(desc)
    )


def explicar(titulo, passos, contexto="", usar_ia=None) -> None:
    """Mostra a explicação determinística e, se possível, a narração do Gemini. Nunca trava."""
    passos = list(passos or [])
    texto = texto_deterministico(titulo, passos, contexto)
    mostrar_md(texto)
    usar = _CFG["usar_ia"] if usar_ia is None else usar_ia
    if not usar or not passos:
        return None
    if not ia_disponivel():
        if not _ESTADO.get("avisou"):          # o aviso aparece uma vez por sessão, não a cada passo
            _ESTADO["avisou"] = True
            mostrar_md("*(Explicação por IA indisponível aqui: ela só funciona no Google Colab, com a conta Google "
                       "conectada. O passo a passo acima já é a explicação completa.)*")
        return None
    r = perguntar_ia(_prompt(titulo, passos, contexto))
    if r:
        mostrar_md(f"---\n**Gemini** (*{AVISO_IA}*):\n\n{r}")
    elif not _ESTADO.get("avisou"):
        _ESTADO["avisou"] = True
        mostrar_md("*(O Gemini não respondeu agora (cota, login ou rede); nesta sessão seguimos só com o passo a "
                   "passo do programa, que já é a explicação completa.)*")
    return None
