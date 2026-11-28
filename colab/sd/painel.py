"""sd.painel: a resolução de UM item num painel único, com um passo por vez (contrato: _agent/fable_ux/CONTRATO_PAINEL.md).

Ideia: a célula roda UMA vez no Colab e devolve um cartão HTML completo, com todos os passos já calculados e
desenhados. Trocar de passo (botões "Passo anterior" / "Próximo passo", ou as bolinhas numeradas) acontece no
navegador, sem voltar ao Colab: é instantâneo, funciona no celular e continua funcionando se a sessão cair.
Sem JavaScript (visualizador do GitHub, impressão) o cartão mostra todos os passos empilhados.

Contrato completo (para migrar os outros notebooks): _agent/fable_ux/CONTRATO_PAINEL.md. Resumo:
    P = Painel(codigo="10.1", titulo="O segmento e", origem="Aula 10, exemplo principal", contexto="...", dados="...")
    P.passo("Preencher o mapa", figura=fig, chave="mapa", secao="3", feito="...", porque="...", repare="...",
            detalhe="texto longo (Markdown)", marcas=[(cor, "B'D'", "células 0, 2, 8, 10", "etiqueta")])
    P.passo_capturado("Título", lambda: R.mostrar_etapa(2), chave="primos")   # aproveita uma chamada que JÁ existe
    P.aposta("Quantos grupos?", ["1", "2", "3", "4", "5", "6 ou mais"], certo="4")
    P.travar_apos("tente")     # itens de lista: os passos seguintes só aparecem no botão "Veja a resolução"
    apresentar(P, inicio="cobertura", ia=True, tema="Mapa de Karnaugh")
        mostra o painel NA HORA, sem pedir nada à IA. Cada passo com texto ganha o botão "🤔 Não entendeu? IA,
        explique de outro jeito": o clique faz UM pedido ao Gemini, só daquele passo, e a explicação abre numa caixa
        logo abaixo dele. Cada clique traz um jeito novo (ANGULOS_IA) e leva as explicações anteriores com a ordem de
        não repeti-las. Teto de 25 s por pedido; cache por (item, passo, tentativa); falha vira uma frase gentil.
        O botão fala com o Python por google.colab.kernel.invokeFunction -> callback "sd_ia_passo" (ia_passo).

Genérico (todo notebook migrado usa):
    escolher(exemplos, item) -> exemplo         aceita "10.3", "10.3 · Exercício resolvido 1", "m4.5"
    ler_funcao(variaveis, funcao, irrelevantes) -> (dados, como_li)   mintermos, expressão ou coluna da tabela
    eh_lista(ex) -> bool ; rotulo_sem_codigo(ex) -> str
    passo_inicial(P, ex, tabela_secao=None) -> int   campo "passo" do registro (chave ou número); sem ele, o número
        da seção antiga ("6. ...") pela tabela_secao {6: "cobertura", ...}; item de lista abre sempre no 1
    abrir(P, ex, tabela_secao=None, ia=True, tema="", cotidiano=None) -> P
        passo inicial + aviso "O slide aponta para o passo k" + apresentar(); é o fim de todo resolver_<nb>
    apresentar(P, inicio=1, ia=True, tema="", cotidiano=None)   ia: mostrar o botão da IA em cada passo;
        cotidiano: os exemplos do dia a dia do pedido à IA, trocados por assunto ("interruptor, lâmpada, ...")
    explicar_passo(pid_ou_P, k, tentativa) -> {"ok", "html", "tentativa"}   o que o clique no botão devolve
O que é de cada notebook (resolver_<nb>, meu_<nb>, conferir_<nb>) mora em sd/painel_<assunto>.py
(nb08: sd/painel_karnaugh.py).

Regras de cor (as da régua): verde = 1, cinza = 0, laranja = repare aqui (o que mudou ou onde olhar neste passo).
Os grupos usam uma paleta sem verde, sem vermelho e sem laranja, e cada grupo mantém a MESMA cor do passo 2 ao
último; o termo do grupo aparece escrito ao lado da cor (a cor nunca é a única pista). O cartão fixa fundo e texto:
não depende do tema claro ou escuro do Colab.
"""
from __future__ import annotations

import base64
import concurrent.futures as _cf
import hashlib
import html as _h
import io
import json
import os
import re

__all__ = ["Painel", "apresentar", "pedido_passo", "explicar_passo", "ia_passo", "escolher", "ler_funcao", "eh_lista", "pede_a_expressao", "rotulo_sem_codigo",
           "passo_inicial", "abrir", "guarda", "MEU_OPCAO", "eh_meu", "como_fazer_o_meu", "exemplo_meu_funcao",
           "exemplo_meu_expressao", "tabela_html", "etiqueta", "passo_enunciado", "html_indice", "seletor", "AJUDA_SELETOR", "LINHA_SALVA", "MEU_GRUPO",
           "html_ampulheta", "ampulheta",
           "grupo_padrao", "CORES_GRUPO", "LARANJA_FIG", "AZUL", "LARANJA", "VERDE", "LILAS",
           "TETO_IA", "AVISO_IA", "COTIDIANO_PADRAO", "ANGULOS_IA", "ROTULO_BOTAO_IA", "MSG_IA"]

# azul, roxo, ciano, índigo, oliva, vinho, cinza-escuro, preto: nenhuma é verde (= 1), vermelha ou laranja (= repare)
CORES_GRUPO = ["#0072B2", "#AA4499", "#33BBEE", "#332288", "#997700", "#882255", "#555555", "#000000"]
AZUL, LARANJA, VERDE, LILAS = "#1f5fa8", "#b35c00", "#1e7d32", "#5b3fa8"
LARANJA_FIG = "#f28e1c"     # o laranja da régua (desenho.CORES["mudou"]), para os destaques dentro das figuras


# --------------------------------------------------------------------------------------------- texto
def _fmt(t):
    """Texto curto: escapa HTML e aceita **negrito**, *itálico* e `código`."""
    t = _h.escape(str(t or ""), quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def _md(texto):
    """Markdown mínimo (parágrafos, listas com '- ' ou '1. ', negrito, itálico, código). Não depende de pacote."""
    blocos, lista, tipo = [], [], None

    def fecha():
        nonlocal lista, tipo
        if lista:
            blocos.append(f"<{tipo}>" + "".join(f"<li>{x}</li>" for x in lista) + f"</{tipo}>")
        lista, tipo = [], None
    par = []

    def fecha_par():
        nonlocal par
        if par:
            blocos.append("<p>" + " ".join(par) + "</p>")
        par = []
    for ln in str(texto or "").splitlines():
        s = ln.strip()
        m = re.match(r"^(?:[-•]\s+|(\d+)\.\s+)(.*)$", s)
        if m:
            fecha_par()
            t = "ol" if m.group(1) else "ul"
            if tipo and tipo != t:
                fecha()
            tipo = t
            lista.append(_fmt(m.group(2)))
        elif not s:
            fecha()
            fecha_par()
        elif s.startswith("#"):
            fecha()
            fecha_par()
            blocos.append("<p><b>" + _fmt(s.lstrip("# ")) + "</b></p>")
        elif s == "---":
            fecha()
            fecha_par()
        else:
            fecha()
            par.append(_fmt(s))
    fecha()
    fecha_par()
    return "".join(blocos)


def _img(obj, alt="", dpi=110):
    """Figure do matplotlib, Drawing do schemdraw, bytes PNG ou HTML pronto -> HTML de uma imagem embutida."""
    if obj is None:
        return ""
    alt = _h.escape(alt or "figura do passo", quote=True)
    if isinstance(obj, str):
        return obj
    if isinstance(obj, bytes):
        b64 = base64.b64encode(obj).decode()
        return f"<img alt=\"{alt}\" src=\"data:image/png;base64,{b64}\">"
    if hasattr(obj, "savefig"):
        buf = io.BytesIO()
        obj.savefig(buf, format="png", dpi=dpi, facecolor="white")
        b64 = base64.b64encode(buf.getvalue()).decode()
        return f"<img alt=\"{alt}\" src=\"data:image/png;base64,{b64}\">"
    if hasattr(obj, "get_imagedata"):
        svg = obj.get_imagedata("svg")
        svg = svg.decode() if isinstance(svg, bytes) else svg
        svg = re.sub(r"<dc:date>[^<]*</dc:date>", "", svg)   # sem carimbo de hora: o .ipynb fica igual a cada build
        b64 = base64.b64encode(svg.encode()).decode()
        return f"<img class=\"sdp-svg\" alt=\"{alt}\" src=\"data:image/svg+xml;base64,{b64}\">"
    return _h.escape(repr(obj))


def _fecha_figuras():
    """Depois de virar imagem embutida, a figura não precisa ficar aberta (evita aviso de memória no notebook)."""
    try:
        import matplotlib.pyplot as plt
        plt.close("all")
    except Exception:
        pass


def _chip(cor, termo, resto="", etiqueta=""):
    e = f"<em>{_h.escape(etiqueta)}</em>" if etiqueta else ""
    r = f" <span>{_h.escape(resto)}</span>" if resto else ""
    return (f"<span class=\"sdp-chip\" style=\"border-color:{cor}\"><i style=\"background:{cor}\"></i>"
            f"<b>{_h.escape(termo)}</b>{r}{e}</span>")


# --------------------------------------------------------------------------------------------- o painel
class Painel:
    def __init__(self, codigo="", titulo="", origem="", contexto="", dados="", aviso="", enunciado="", objetivo=""):
        self.codigo, self.titulo, self.origem = str(codigo or ""), str(titulo or ""), str(origem or "")
        self.contexto, self.dados, self.aviso = str(contexto or ""), str(dados or ""), str(aviso or "")
        self.enunciado, self.objetivo = str(enunciado or ""), str(objetivo or "")
        self.meu_campos = []      # [(campo, valor)]: o item atual no formato da célula "Resolva o seu problema"
        self.meu_celula = "✏️ Resolva o seu problema"
        self.passos = []
        self._aposta = None
        self.trava = 0            # nº de passos visíveis antes do botão "Veja a resolução" (0 = sem trava)
        self.ia_botao = False     # True: cada passo com texto ganha o botão "IA, explique de outro jeito"
        self.rodape_extra = ""    # frase a mais no rodapé (nb08: "Cada grupo tem a mesma cor em todos os passos.")

    def passo(self, titulo, figura=None, feito="", porque="", repare="", detalhe="", secao="", marcas=(), alt="",
              resultado="", corpo_html="", chave="", narrar=True, topo_html=""):
        """Um passo. narrar=False: o passo não ganha o botão da IA (enunciado, «Tente antes de ver»)."""
        figs = figura if isinstance(figura, (list, tuple)) else [figura]
        fig_html = "".join(f"<div class=\"sdp-umafig\">{_img(f, alt or titulo)}</div>" for f in figs if f is not None)
        _fecha_figuras()
        self.passos.append({"titulo": str(titulo), "fig": fig_html, "feito": feito, "porque": porque,
                            "repare": repare, "detalhe": detalhe, "secao": str(secao or ""), "marcas": list(marcas),
                            "resultado": resultado, "corpo": corpo_html, "chave": str(chave or ""),
                            "topo": topo_html,
                            "narrar": bool(narrar)})
        return self

    def passo_capturado(self, titulo, func, secao="", feito="", porque="", repare="", chave="", narrar=True):
        """Roda `func` (uma chamada que já existe: R.mostrar_etapa(2), BL.mostrar_dados(D)...) e guarda tudo o que
        ela mostraria (figuras, HTML, Markdown) como o conteúdo deste passo. É o caminho curto da migração."""
        from IPython.utils.capture import capture_output
        figs, textos = [], []
        with capture_output() as cap:
            func()
        for o in cap.outputs:
            d = getattr(o, "data", {}) or {}
            if "image/png" in d:
                dado = d["image/png"]
                figs.append(base64.b64decode(dado) if isinstance(dado, str) else dado)
            elif "image/svg+xml" in d:
                b64 = base64.b64encode(d["image/svg+xml"].encode()).decode()
                figs.append(f"<img class=\"sdp-svg\" alt=\"{_h.escape(titulo, quote=True)}\" "
                            f"src=\"data:image/svg+xml;base64,{b64}\">")
            elif "text/html" in d:
                textos.append(d["text/html"])
            elif "text/markdown" in d:
                textos.append(_md(d["text/markdown"]))
            elif "text/plain" in d:
                textos.append("<pre>" + _h.escape(d["text/plain"]) + "</pre>")
        if cap.stdout.strip():
            textos.append("<pre>" + _h.escape(cap.stdout) + "</pre>")
        return self.passo(titulo, figura=figs, feito=feito, porque=porque, repare=repare, secao=secao,
                          corpo_html="".join(textos), chave=chave, narrar=narrar)

    def aposta(self, pergunta, opcoes, certo, revela_em=None):
        self._aposta = {"pergunta": pergunta, "opcoes": [str(o) for o in opcoes], "certo": str(certo),
                        "revela_em": revela_em}
        return self

    def indice(self, passo, padrao=1):
        """Número (1..n) de um passo dado pela chave ("cobertura"), pelo número (4, "4") ou None."""
        if passo in (None, ""):
            return padrao
        for k, p in enumerate(self.passos, 1):
            if p["chave"] and p["chave"] == str(passo):
                return k
        try:
            return max(1, min(len(self.passos), int(passo)))
        except (TypeError, ValueError):
            return padrao

    def travar_apos(self, passo):
        """Itens de lista: os passos depois deste ficam escondidos até o clique em "Veja a resolução"."""
        self.trava = self.indice(passo, 0)
        return self

    # ----------------------------------------------------------------------------------------- HTML
    def _id(self):
        base = json.dumps([self.codigo, self.titulo, self.dados, [p["titulo"] for p in self.passos]],
                          ensure_ascii=False)
        return "sdp" + hashlib.md5(base.encode()).hexdigest()[:8]

    def html(self, inicio=1):
        pid = self._id()
        n = len(self.passos)
        trava = self.trava if 0 < self.trava < n else 0
        inicio = self.indice(inicio)
        if trava:
            inicio = min(inicio, trava)
        ap = self._aposta
        revela = (ap.get("revela_em") or n) if ap else 0
        S = [f"<div class=\"sdp\" id=\"{pid}\" data-inicio=\"{inicio}\" data-trava=\"{trava}\">",
             f"<style>{_css(pid)}</style>"]
        # cabeçalho: o mesmo código do slide, grande
        S.append("<div class=\"sdp-cab\">")
        if self.codigo:
            S.append(f"<span class=\"sdp-cod\">{_h.escape(self.codigo)}</span>")
        S.append(f"<span class=\"sdp-tit\">{_fmt(self.titulo)}</span>")
        if self.origem:
            S.append(f"<div class=\"sdp-ori\">{_fmt(self.origem)}</div>")
        # "O que vamos fazer": o problema (enunciado inteiro; na falta, o contexto), os dados, o objetivo e o roteiro
        S.append("<div class=\"sdp-oque\"><div class=\"sdp-oque-t\">O que vamos fazer</div>")
        problema = self.enunciado or self.contexto
        if problema:
            S.append(f"<p class=\"sdp-ctx\"><b>O problema:</b> {_fmt(problema)}</p>")
        if self.dados:
            S.append(f"<p class=\"sdp-dados\"><b>Dados:</b> {_fmt(self.dados)}</p>")
        if self.objetivo:
            S.append(f"<p class=\"sdp-obj\"><b>O objetivo:</b> {_fmt(self.objetivo)}</p>")
        if n > 1:
            ini = " class=\"sdp-ini\""
            S.append("<div class=\"sdp-rot\"><b>O roteiro:</b> <ol>" + "".join(
                f"<li data-k=\"{k}\"{ini if k == inicio else ''}>{_fmt(p['titulo'])}</li>"
                for k, p in enumerate(self.passos, 1)) + "</ol></div>")
        S.append("</div>")
        if self.aviso:
            S.append(f"<div class=\"sdp-aviso\">{_fmt(self.aviso)}</div>")
        S.append("</div>")
        # navegação (fica sempre no mesmo lugar: o dedo não precisa procurar o botão)
        S.append("<div class=\"sdp-nav\" role=\"navigation\" aria-label=\"Passos da resolução\">"
                 "<button type=\"button\" class=\"sdp-ant\">&#9664; Passo anterior</button>"
                 "<button type=\"button\" class=\"sdp-prox\">Próximo passo &#9654;</button></div>")
        S.append("<div class=\"sdp-pilulas\">")
        for k, p in enumerate(self.passos, 1):
            S.append(f"<button type=\"button\" data-k=\"{k}\" title=\"{_h.escape(p['titulo'], quote=True)}\" "
                     f"aria-label=\"Passo {k}: {_h.escape(p['titulo'], quote=True)}\">{k}</button>")
        S.append("<label class=\"sdp-tudo\"><input type=\"checkbox\" class=\"sdp-chk\"> ver todos os passos</label>"
                 "</div>")
        for k, p in enumerate(self.passos, 1):
            tr = " sdp-tr" if trava and k > trava else ""
            S.append(f"<section class=\"sdp-passo{tr}\" data-k=\"{k}\">")
            sec = f"<span class=\"sdp-sec\">seção {_h.escape(p['secao'])} do roteiro da aula</span>" if p["secao"] else ""
            S.append(f"<h3><span class=\"sdp-num\">Passo {k} de {n}</span> {_fmt(p['titulo'])} {sec}</h3>")
            if p["resultado"]:
                S.append(f"<div class=\"sdp-res\">{_fmt(p['resultado'])}</div>")
            if p.get("topo"):
                S.append(f"<div class=\"sdp-topo\">{p['topo']}</div>")
            S.append("<div class=\"sdp-corpo\">")
            if p["fig"]:
                S.append(f"<div class=\"sdp-fig\">{p['fig']}</div>")
            S.append("<div class=\"sdp-txt\">")
            if p["feito"]:
                S.append(f"<p><span class=\"sdp-r sdp-feito\">O que foi feito</span> {_fmt(p['feito'])}</p>")
            if p["marcas"]:
                S.append("<div class=\"sdp-marcas\">" + "".join(_chip(*m) for m in p["marcas"]) + "</div>")
            if p["porque"]:
                S.append(f"<p><span class=\"sdp-r sdp-porque\">Por quê</span> {_fmt(p['porque'])}</p>")
            if p["repare"]:
                S.append(f"<p class=\"sdp-repare\"><span class=\"sdp-r\">Repare</span> {_fmt(p['repare'])}</p>")
            if p["corpo"]:
                S.append(f"<div class=\"sdp-livre\">{p['corpo']}</div>")
            if trava and k == trava:
                S.append("<div class=\"sdp-revela-cx\"><button type=\"button\" class=\"sdp-revela\">Veja a resolução "
                         "&#9654;</button></div>")
            if ap and k == 1:
                S.append(f"<div class=\"sdp-aposta\"><b>Antes de avançar, aposte:</b> {_fmt(ap['pergunta'])}<div>"
                         + "".join(f"<button type=\"button\" data-v=\"{_h.escape(o, quote=True)}\">{_h.escape(o)}"
                                   f"</button>" for o in ap["opcoes"])
                         + "</div><div class=\"sdp-aposta-msg\" aria-live=\"polite\"></div></div>")
            if ap and k == revela:
                S.append(f"<div class=\"sdp-aposta-res\" data-certo=\"{_h.escape(ap['certo'], quote=True)}\" "
                         f"aria-live=\"polite\"></div>")
            if p["detalhe"]:
                S.append(f"<details><summary>Ler a explicação completa deste passo</summary>{_md(p['detalhe'])}"
                         f"</details>")
            S.append("</div></div>")
            if self.ia_botao and _tem_texto(p):   # o botão da IA: só com JavaScript (sem ele, não teria o que fazer)
                S.append(f"<div class=\"sdp-ia\" data-k=\"{k}\"><button type=\"button\" class=\"sdp-ia-btn\" "
                         f"data-k=\"{k}\" aria-expanded=\"false\">{_h.escape(ROTULO_BOTAO_IA)}</button>"
                         "<div class=\"sdp-ia-cx\" aria-live=\"polite\" hidden></div></div>")
            S.append("</section>")
        if self.meu_campos:
            linha = " · ".join(f"{c} = {v}" for c, v in self.meu_campos)
            S.append("<div class=\"sdp-outros\"><b>Quer tentar com outros números?</b> Estes são os dados deste item "
                     f"no formato da célula <b>{_h.escape(self.meu_celula)}</b>, logo abaixo:"
                     f"<pre class=\"sdp-copia\">{_h.escape(linha)}</pre>"
                     "Copie os valores para os campos de lá, troque um número e aperte ▶.</div>")
        S.append("<div class=\"sdp-rodape\">Cores: <b style=\"color:#1e7d32\">verde = 1</b>, "
                 "<b style=\"color:#666\">cinza = 0</b>, <b style=\"color:#b35c00\">laranja = repare aqui</b>. "
                 + (_h.escape(self.rodape_extra) + " " if self.rodape_extra else "")
                 + "Tudo aqui foi calculado e conferido pelo programa.</div>")
        S.append(f"<script>{_js(pid)}</script></div>")
        return "".join(S)

    def pagina(self, inicio=1, escuro=False):
        """Página inteira (para abrir no navegador, sem Colab: o botão da IA responde com MSG_IA["fora"])."""
        fundo, cor = ("#1e1e1e", "#e3e3e3") if escuro else ("#f2f4f7", "#1b1b1b")
        return ("<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                f"<title>{_h.escape(self.codigo)} · {_h.escape(self.titulo)}</title></head>"
                f"<body style=\"margin:8px;background:{fundo};color:{cor}\">{self.html(inicio)}</body></html>")

    def texto(self):
        """Versão só texto (terminal, leitor de tela sem HTML)."""
        L = [f"{self.codigo} · {self.titulo}".strip(" ·"), self.enunciado or self.contexto, self.dados,
             ("Objetivo: " + self.objetivo) if self.objetivo else "", ""]
        for k, p in enumerate(self.passos, 1):
            L.append(f"Passo {k}: {p['titulo']}")
            for rot, c in (("O que foi feito", "feito"), ("Por quê", "porque"), ("Repare", "repare"),
                           ("Resultado", "resultado")):
                if p[c]:
                    L.append(f"  {rot}: {p[c]}")
        return "\n".join(x for x in L if x is not None)

    def mostrar(self, inicio=1):
        from .explica import mostrar_html
        mostrar_html(self.html(inicio), self.texto())
        return self


def _css(pid):
    r = "#" + pid
    return (
        f"{r}{{font:16px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#1b1b1b;"
        f"background:#fff;border:1px solid #cfd6e0;border-radius:14px;max-width:1000px;margin:6px 0;overflow:hidden;"
        f"text-align:left;color-scheme:light;box-shadow:0 1px 3px rgba(20,30,50,.12)}}"
        f"{r} *{{box-sizing:border-box}}"
        f"{r} .sdp-cab{{background:#eef3fa;padding:14px 16px;border-bottom:1px solid #cfd6e0}}"
        f"{r} .sdp-cod{{display:inline-block;background:{AZUL};color:#fff;font-weight:700;border-radius:8px;"
        f"padding:2px 12px;margin-right:8px;font-size:20px}}"
        f"{r} .sdp-tit{{font-weight:700;font-size:18px;color:#1b1b1b}}"
        f"{r} .sdp-ori{{color:#4a5564;font-size:14px;margin-top:2px}}"
        f"{r} .sdp-ctx{{margin-top:6px}}"
        f"{r} .sdp-oque{{margin-top:8px;background:#fff;border:1px solid #cfd6e0;border-radius:10px;padding:8px 12px}}"
        f"{r} .sdp-oque p{{margin:4px 0}}"
        f"{r} .sdp-oque-t{{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.03em;color:{AZUL}}}"
        f"{r} .sdp-rot ol{{display:inline;margin:0;padding:0;list-style:none;counter-reset:rot}}"
        f"{r} .sdp-rot li{{display:inline;counter-increment:rot}}"
        f"{r} .sdp-rot li::before{{content:counter(rot) ' ';font-weight:700;color:{AZUL}}}"
        f"{r} .sdp-rot li:not(:last-child)::after{{content:' \\2192  ';color:#5d6673}}"
        f"{r} .sdp-rot li.sdp-ini,{r} .sdp-rot li.sdp-on{{background:#fff4e5;border-bottom:3px solid {LARANJA};"
        f"font-weight:700}}"
        f"{r}.sdp-trava .sdp-rot,{r}.sdp-trava .sdp-outros,{r}.sdp-trava .sdp-dados{{display:none}}"
        f"{r} .sdp-outros{{margin:0;padding:10px 16px;border-top:1px solid #e3e8ef;background:#fbfcfe;font-size:15px}}"
        f"{r} .sdp-copia{{user-select:all;-webkit-user-select:all;background:#eef1f5;border-radius:6px;padding:6px 8px;"
        f"margin:6px 0;font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere;color:#1b1b1b}}"
        f"{r} .sdp-dados{{margin-top:6px;font-size:15px}}"
        f"{r} .sdp-aviso{{margin-top:8px;border-left:6px solid {LARANJA};background:#fff4e5;padding:6px 10px;"
        f"border-radius:0 6px 6px 0}}"
        f"{r} .sdp-nav{{display:none;gap:10px;padding:12px 16px 4px}}"
        f"{r} button{{font-family:inherit}}"
        f"{r} .sdp-nav button{{flex:1;min-height:48px;font-size:16px;font-weight:700;border-radius:10px;border:0;"
        f"background:{AZUL};color:#fff;cursor:pointer}}"
        f"{r} .sdp-nav button:disabled{{background:#dde2ea;color:#5d6673;cursor:default}}"
        f"{r} .sdp-pilulas{{display:none;flex-wrap:wrap;gap:8px;align-items:center;padding:6px 16px 10px;"
        f"border-bottom:1px solid #e3e8ef}}"
        f"{r} .sdp-pilulas button{{min-width:44px;height:44px;border-radius:22px;border:2px solid {AZUL};"
        f"background:#fff;color:{AZUL};font-weight:700;font-size:16px;cursor:pointer}}"
        f"{r} .sdp-pilulas button.sdp-on{{background:{AZUL};color:#fff}}"
        f"{r} .sdp-pilulas button:disabled{{border-color:#c3ccd8;color:#9aa3af;cursor:default}}"
        f"{r} .sdp-tudo{{margin-left:auto;font-size:14px;color:#4a5564;min-height:44px;display:flex;"
        f"align-items:center;gap:6px}}"
        f"{r}.sdp-js .sdp-nav,{r}.sdp-js .sdp-pilulas{{display:flex}}"
        f"{r} .sdp-passo{{padding:12px 16px 14px;border-bottom:1px solid #e3e8ef}}"
        f"{r}.sdp-js .sdp-passo{{display:none}}"
        f"{r}.sdp-js .sdp-passo.sdp-on,{r}.sdp-js.sdp-todos .sdp-passo{{display:block}}"
        f"{r}.sdp-trava .sdp-passo.sdp-tr{{display:none !important}}"
        f"{r} .sdp-revela-cx{{display:none;margin:4px 0 10px}}"
        f"{r}.sdp-trava .sdp-revela-cx{{display:block}}"
        f"{r} .sdp-revela{{width:100%;min-height:52px;font-size:17px;font-weight:700;border-radius:10px;border:0;"
        f"background:{VERDE};color:#fff;cursor:pointer}}"
        f"{r} h3{{font-size:18px;margin:4px 0 10px;line-height:1.3;color:#1b1b1b;font-weight:700}}"
        f"{r} .sdp-num{{display:inline-block;background:#1b1b1b;color:#fff;border-radius:6px;padding:1px 8px;"
        f"font-size:14px;font-weight:700;margin-right:4px;vertical-align:2px}}"
        f"{r} .sdp-sec{{font-size:12px;font-weight:400;color:#5d6673;white-space:nowrap}}"
        f"{r} .sdp-corpo{{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-start}}"
        f"{r} .sdp-fig{{flex:1 1 300px;max-width:520px;display:flex;flex-wrap:wrap;gap:6px;justify-content:center}}"
        f"{r} .sdp-umafig{{flex:1 1 220px;text-align:center}}"
        f"{r} .sdp-fig img{{max-width:100%;height:auto;background:#fff;border-radius:6px}}"
        f"{r} .sdp-fig img.sdp-svg{{width:100%;max-width:440px}}"
        f"{r} .sdp-txt{{flex:1 1 300px;min-width:0}}"
        f"{r} .sdp-txt p{{margin:0 0 10px}}"
        f"{r} .sdp-r{{display:inline-block;font-size:12px;font-weight:700;text-transform:uppercase;"
        f"letter-spacing:.03em;color:#fff;background:{AZUL};border-radius:4px;padding:1px 6px;margin-right:4px}}"
        f"{r} .sdp-repare{{border-left:6px solid {LARANJA};background:#fff4e5;padding:6px 10px;border-radius:0 6px 6px 0}}"
        f"{r} .sdp-repare .sdp-r{{background:{LARANJA}}}"
        f"{r} .sdp-res{{font-size:19px;font-weight:700;border:2px solid {VERDE};background:#edf8ee;color:#12381a;"
        f"border-radius:8px;padding:8px 12px;margin:0 0 10px;overflow-wrap:anywhere}}"
        f"{r} .sdp-marcas{{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}}"
        f"{r} .sdp-topo{{margin:0 0 10px;overflow-x:auto}}"
        f"{r} .sdp-chip{{display:inline-flex;align-items:center;gap:6px;border:2px solid;border-radius:8px;"
        f"padding:2px 8px;font-size:15px;background:#fff;color:#1b1b1b}}"
        f"{r} .sdp-chip i{{width:14px;height:14px;border-radius:3px;display:inline-block}}"
        f"{r} .sdp-chip span{{color:#4a5564;font-size:13px}}"
        f"{r} .sdp-chip em{{font-style:normal;font-size:12px;font-weight:700;background:{LARANJA};color:#fff;"
        f"border-radius:4px;padding:0 5px}}"
        f"{r} code{{background:#eef1f5;border-radius:4px;padding:0 4px;font-size:15px;color:#1b1b1b}}"
        f"{r} details{{margin:6px 0;border:1px solid #d5dbe3;border-radius:8px;padding:6px 10px;font-size:15px;"
        f"background:#fff;color:#1b1b1b}}"
        f"{r} summary{{cursor:pointer;color:{AZUL};font-weight:700;min-height:32px}}"
        f"{r} .sdp-aposta{{display:none;border:2px dashed {AZUL};border-radius:10px;padding:8px 10px;margin:6px 0 10px}}"
        f"{r}.sdp-js .sdp-aposta{{display:block}}"
        f"{r} .sdp-aposta button{{min-width:48px;min-height:44px;margin:6px 6px 0 0;border-radius:8px;"
        f"border:2px solid {AZUL};background:#fff;color:{AZUL};font-size:16px;font-weight:700;cursor:pointer}}"
        f"{r} .sdp-aposta button.sdp-on{{background:{AZUL};color:#fff}}"
        f"{r} .sdp-aposta-msg{{font-size:14px;color:#4a5564;margin-top:6px}}"
        f"{r} .sdp-aposta-res:empty{{display:none}}"
        f"{r} .sdp-aposta-res{{border-left:6px solid {AZUL};background:#eaf1fa;padding:6px 10px;margin:0 0 10px;"
        f"border-radius:0 6px 6px 0}}"
        # o botão da IA e a caixa que abre logo abaixo do passo (lilás, com o aviso embaixo)
        f"{r} .sdp-ia{{display:none;margin:12px 0 0}}"
        f"{r}.sdp-js .sdp-ia{{display:block}}"
        f"{r} .sdp-ia-btn{{min-height:44px;padding:8px 16px;font-size:16px;font-weight:700;border-radius:22px;"
        f"border:2px solid {LILAS};background:#f3effb;color:{LILAS};cursor:pointer;max-width:100%;text-align:left}}"
        f"{r} .sdp-ia-btn:hover{{background:{LILAS};color:#fff}}"
        f"{r} .sdp-ia-btn:disabled{{border-color:#c9bfe3;background:#f6f3fb;color:#6d6580;cursor:progress}}"
        f"{r} .sdp-ia-cx{{border-left:6px solid {LILAS};background:#f3effb;padding:8px 12px;margin:8px 0 0;"
        f"border-radius:0 8px 8px 0}}"
        f"{r} .sdp-ia-cx[hidden]{{display:none}}"
        f"{r} .sdp-ia-cx details{{background:transparent;border:0;border-bottom:1px solid #ddd3f0;border-radius:0;"
        f"padding:4px 0;margin:0}}"
        f"{r} .sdp-ia-cx summary{{color:{LILAS};font-size:14px}}"
        f"{r} .sdp-ia-cx details:not([open]) summary{{color:#6d6580;font-weight:400}}"
        f"{r} .sdp-ia-txt p{{margin:6px 0}}"
        f"{r} .sdp-ia-msg{{color:#4a5564;font-style:italic}}"
        f"{r} .sdp-ia-esp{{color:#4a5564;font-size:14px;font-style:italic}}"
        f"{r} .sdp-ia-esp::before{{content:'\\23F3';display:inline-block;margin-right:6px;font-style:normal;"
        f"animation:sdpgira2 1.6s ease-in-out infinite}}"
        f"@keyframes sdpgira2{{0%{{transform:rotate(0)}}45%{{transform:rotate(180deg)}}100%{{transform:rotate(180deg)}}}}"
        f"@media (prefers-reduced-motion:reduce){{{r} .sdp-ia-esp::before{{animation:none}}}}"
        f"{r} .sdp-ia-av{{font-size:12px;color:#5d6673;margin-top:6px}}"
        f"{r} .sdp-rodape{{font-size:13px;color:#4a5564;padding:8px 16px;background:#f6f8fb}}"
        f"{r} .sdp-livre{{font-size:15px;overflow-x:auto}}"
        f"{r} pre{{white-space:pre-wrap;font-size:14px}}"
        f"@media (max-width:520px){{{r} .sdp-nav button{{font-size:15px}}{r} .sdp-tudo{{margin-left:0;flex-basis:100%}}"
        f"{r} .sdp-rot ol{{display:block;padding-left:4px}}{r} .sdp-rot li{{display:block}}"
        f"{r} .sdp-rot li:not(:last-child)::after{{content:''}}"
        f"{r} .sdp-passo,{r} .sdp-cab,{r} .sdp-nav,{r} .sdp-pilulas{{padding-left:12px;padding-right:12px}}}}"
    )


def _js(pid):
    # Sem dependências. Só o botão da IA fala com o Colab (google.colab.kernel.invokeFunction); o resto só mostra e
    # esconde, e continua funcionando se a sessão cair.
    return (
        "(function(){var R=document.getElementById('%s');if(!R)return;R.classList.add('sdp-js');"
        "var ps=R.querySelectorAll('.sdp-passo'),n=ps.length,k=parseInt(R.getAttribute('data-inicio')||'1',10)-1,"
        "pl=R.querySelectorAll('.sdp-pilulas button'),ant=R.querySelector('.sdp-ant'),prox=R.querySelector('.sdp-prox'),"
        "chk=R.querySelector('.sdp-chk'),lim=parseInt(R.getAttribute('data-trava')||'0',10)||n,j;"
        "if(lim<n){R.classList.add('sdp-trava');}"
        "function alt(){try{if(window.google&&google.colab&&google.colab.output&&google.colab.output.resizeIframeToContent)"
        "{google.colab.output.resizeIframeToContent();}}catch(e){}}"
        "var rl=R.querySelectorAll('.sdp-rot li');"
        "function ir(i){k=Math.max(0,Math.min(lim-1,i));for(var j=0;j<rl.length;j++){rl[j].classList.remove('sdp-ini');"
        "rl[j].classList.toggle('sdp-on',j===k);}for(var j=0;j<n;j++){ps[j].classList.toggle('sdp-on',j===k);"
        "pl[j].classList.toggle('sdp-on',j===k);pl[j].disabled=(j>=lim);if(j===k){pl[j].setAttribute('aria-current','step');}"
        "else{pl[j].removeAttribute('aria-current');}}ant.disabled=(k===0);prox.disabled=(k===lim-1);"
        "prox.innerHTML=(k===n-1)?'Fim: este \\u00e9 o \\u00faltimo passo':((k===lim-1)?'Toque em \\u201cVeja a "
        "resolu\\u00e7\\u00e3o\\u201d':'Pr\\u00f3ximo passo &#9654;');alt();}"
        "ant.addEventListener('click',function(){ir(k-1);});prox.addEventListener('click',function(){ir(k+1);});"
        "for(j=0;j<n;j++){(function(j){pl[j].addEventListener('click',function(){ir(j);});})(j);}"
        "chk.addEventListener('change',function(){R.classList.toggle('sdp-todos',chk.checked);alt();});"
        "var rv=R.querySelector('.sdp-revela');if(rv){rv.addEventListener('click',function(){lim=n;"
        "R.classList.remove('sdp-trava');ir(k+1);});}"
        "R.setAttribute('tabindex','0');R.addEventListener('keydown',function(e){var t=(e.target.tagName||'');"
        "if(t==='INPUT'||t==='TEXTAREA')return;if(e.key==='ArrowRight'){ir(k+1);}else if(e.key==='ArrowLeft'){ir(k-1);}});"
        # aposta: tudo no navegador
        "var ap=R.querySelector('.sdp-aposta'),res=R.querySelector('.sdp-aposta-res');if(ap&&res){"
        "var bs=ap.querySelectorAll('button'),msg=ap.querySelector('.sdp-aposta-msg'),certo=res.getAttribute('data-certo');"
        "for(var b=0;b<bs.length;b++){(function(bt){bt.addEventListener('click',function(){"
        "for(var c=0;c<bs.length;c++){bs[c].classList.remove('sdp-on');}bt.classList.add('sdp-on');"
        "var v=bt.getAttribute('data-v');msg.textContent='Aposta registrada: '+v+'. Agora siga os passos; "
        "a resposta aparece no fim.';var ok=(v===certo)||(v.indexOf(' ou mais')>0&&parseInt(certo,10)>=parseInt(v,10));"
        "res.innerHTML=ok?'<b>Aposta:</b> voc\\u00ea apostou '+v+' e acertou.':'<b>Aposta:</b> voc\\u00ea apostou '+v+"
        "'; o resultado \\u00e9 '+certo+'. Volte aos passos e veja onde a intui\\u00e7\\u00e3o e a conta se separaram.';"
        "alt();});})(bs[b]);}}"
        "%s"
        "ir(k);})();" % (pid, _js_ia())
    )


# --------------------------------------------------------------------------------------------- IA sob demanda
# Abrir um item NÃO pede nada à IA. Cada passo com texto tem o botão ROTULO_BOTAO_IA; o clique chama, pelo
# JavaScript do cartão, google.colab.kernel.invokeFunction("sd_ia_passo", [pid, k, tentativa]) -> ia_passo(), que
# faz UM pedido ao Gemini só daquele passo e devolve o HTML da explicação. Fora do Colab (GitHub, pytest, varredura,
# saída salva) o botão aparece, e a resposta é a frase MSG_IA["fora"].
ROTULO_BOTAO_IA = "🤔 Não entendeu? IA, explique de outro jeito"
AVISO_IA = "A IA pode errar; o passo calculado pelo programa é o que vale."
TETO_IA = 25.0      # segundos por pedido
PAUSA_IA = 60.0     # depois de duas falhas seguidas, o clique responde na hora com MSG_IA["falha"] por 60 s
NOME_CALLBACK_IA = "sd_ia_passo"
COTIDIANO_PADRAO = "interruptor, lâmpada, vizinhos de carteira"

# Um jeito diferente a cada clique: (nome curto, que aparece no título da explicação; instrução ao modelo).
ANGULOS_IA = [
    ("com uma comparação do dia a dia",
     "Explique com UMA comparação do dia a dia ({cotidiano}, ou outra situação bem concreta). Mostre como a situação "
     "funciona igual a este passo e depois volte ao passo, com as palavras dele."),
    ("em câmera lenta",
     "Explique o passo em câmera lenta: divida o que foi feito em pedacinhos bem pequenos, na ordem em que acontecem, "
     "e diga o que se olha em cada pedacinho e por quê."),
    ("com outros números",
     "Mostre o mesmo raciocínio num exemplo menor e mais fácil, com outros números ou outras letras. Avise com todas "
     "as letras que é OUTRO exemplo, faça nele o mesmo tipo de passo e diga no fim onde ele se parece com este passo."),
    ("o erro mais comum aqui",
     "Conte qual é o engano que um calouro mais costuma cometer neste passo, por que ele parece certo e como perceber "
     "que está errado. Termine com o jeito certo, que é o que o programa fez."),
]

MSG_IA = {
    "fora": "A explicação por IA só funciona dentro do Google Colab, com a sua conta Google conectada. O passo "
            "calculado acima já está completo.",
    "falha": "A IA não respondeu agora (pode ser o limite de uso do Colab ou a internet). Tente de novo daqui a "
             "pouco; o passo calculado acima já está completo.",
    "sessao": "Não consegui falar com o Colab: a sessão pode ter reiniciado. Aperte ▶ na célula «Resolução passo a "
              "passo» e tente de novo; o passo calculado acima já está completo.",
    "demora": "A IA está demorando demais. Tente de novo daqui a pouco; o passo calculado acima já está completo.",
}

_IA = {"falsa": None, "cache": {}, "falhas": 0, "pausa_ate": 0.0, "motivo": "", "chamadas": 0}
_PAINEIS = {}       # pid -> o que o pedido usa (só texto, sem figura); os 80 últimos painéis mostrados
_MAX_PAINEIS = 80


def _limpo(t):
    return re.sub(r"[*`]", "", str(t or "")).strip()


def _tem_texto(p):
    """O passo tem o que explicar? (a IA só lê os textos curtos; passo do enunciado e "Tente antes" ficam sem botão)"""
    return bool(p.get("narrar", True)) and any(p.get(c) for c in ("feito", "porque", "repare", "resultado"))


def _leve(P, tema="", cotidiano=None):
    """O que o pedido de um passo usa: o problema e os textos curtos de cada passo (nada de figura)."""
    if isinstance(P, dict):
        return P
    return {"codigo": P.codigo, "titulo": P.titulo, "enunciado": P.enunciado, "contexto": P.contexto,
            "dados": P.dados, "tema": str(tema or ""), "cotidiano": cotidiano or COTIDIANO_PADRAO,
            "passos": [{c: p.get(c) for c in ("titulo", "feito", "porque", "repare", "resultado", "marcas", "narrar")}
                       for p in P.passos]}


def _guardar(P, tema="", cotidiano=None):
    pid = P._id()
    _PAINEIS.pop(pid, None)
    _PAINEIS[pid] = _leve(P, tema, cotidiano)
    while len(_PAINEIS) > _MAX_PAINEIS:
        _PAINEIS.pop(next(iter(_PAINEIS)))
    return pid


def angulo_ia(tentativa):
    """(nome curto, instrução) do jeito da tentativa t: 1 comparação, 2 câmera lenta, 3 outros números, 4 o erro
    comum; da 5ª em diante recomeça a volta, pedindo comparação, exemplo e palavras diferentes das anteriores."""
    t = max(1, int(tentativa))
    nome, instr = ANGULOS_IA[(t - 1) % len(ANGULOS_IA)]
    volta = (t - 1) // len(ANGULOS_IA)
    if volta:
        instr += (f" É a {volta + 1}ª vez que este jeito aparece para este passo: use uma comparação, um exemplo e "
                  "palavras diferentes de todas as explicações já dadas.")
    return nome, instr


def pedido_passo(P, k, tentativa=1, anteriores=(), tema="", cotidiano=None):
    """O texto do pedido de UM passo: o problema (o enunciado, como no quadro "O que vamos fazer"; nunca o contexto
    quando há enunciado, porque o contexto do registro às vezes traz a resposta), o passo k, o jeito da tentativa e
    as explicações já dadas, com a ordem de não repeti-las. Os outros passos não vão (não adianta o resto)."""
    d = _leve(P, tema, cotidiano)
    cot = cotidiano or d.get("cotidiano") or COTIDIANO_PADRAO
    p = d["passos"][int(k) - 1]
    n = len(d["passos"])
    nome, instr = angulo_ia(tentativa)
    regra_numeros = ("4. Não mude nenhum resultado deste problema, não acrescente nem pule passos e não adiante os "
                     "passos seguintes. Copie as expressões e os números deste problema exatamente como estão.")
    if nome == "com outros números":
        regra_numeros += (" Neste jeito você pode usar outros números, mas só no exemplo menor, separado, e avisando "
                          "que é outro exemplo; faça nele uma conta bem curta.")
    L = [
        "Você vai explicar UM passo de uma resolução para um aluno do primeiro período de Engenharia Elétrica. É a "
        "primeira disciplina técnica dele e ele nunca viu álgebra booleana.",
        "Um programa JÁ FEZ e JÁ CONFERIU o passo abaixo. O aluno leu e apertou o botão \"Não entendeu? IA, explique "
        "de outro jeito\". Explique este passo de novo, em português do Brasil, como um colega mais velho explicaria.",
        f"Jeito desta vez (tentativa {int(tentativa)}): {instr.format(cotidiano=cot)}",
        "Regras:",
        "1. Frases curtas. No máximo 100 palavras.",
        f"2. Quando ajudar, use exemplos do dia a dia ({cot}).",
        "3. Use só os termos técnicos que aparecem no problema e no passo abaixo. Não introduza nenhum termo novo.",
        regra_numeros,
        "5. Não use travessão. Não use títulos, listas nem negrito.",
        "6. Escreva só a explicação: sem saudação, sem repetir o enunciado e sem dizer que é uma IA.",
    ]
    ants = [a for a in anteriores if a]
    if ants:
        L.append("7. O aluno já leu as explicações abaixo e ainda não entendeu. Não repita nenhuma delas: nem a "
                 "comparação, nem o exemplo, nem as frases. Ache outro caminho.")
        for i, a in enumerate(ants, 1):
            L.append(f"Explicação já dada {i}: {_limpo(a)}")
    L += [
        "",
        f"Assunto: {_limpo(d.get('tema')) or _limpo(d.get('titulo'))}",
        f"Problema: {_limpo(d.get('enunciado') or d.get('contexto'))}",
    ] + ([f"Dados: {_limpo(d.get('dados'))}"] if _limpo(d.get("dados")) else []) + [
        "",
        f"Passo {int(k)} de {n}: {_limpo(p.get('titulo'))}",
    ]
    for rot, c in (("Resultado", "resultado"), ("O que foi feito", "feito"), ("Por quê", "porque"),
                   ("Repare", "repare")):
        if p.get(c):
            L.append(f"{rot}: {_limpo(p[c])}")
    if p.get("marcas"):
        L.append("Itens: " + "; ".join(" ".join(str(x) for x in m[1:] if x) for m in p["marcas"]))
    return "\n".join(L).strip()


def _ia_possivel():
    if _IA["falsa"] is not None:
        return True
    try:
        from google.colab import ai  # noqa: F401
        return True
    except Exception:
        _IA["motivo"] = "fora do Colab"
        return False


def _chamar_ia(pedido):
    """Uma chamada, com teto de tempo. Devolve o texto ou None; nunca levanta erro."""
    import time

    def chamar():
        if _IA["falsa"] is not None:
            return _IA["falsa"](pedido)
        from google.colab import ai
        return ai.generate_text(pedido)
    _IA["chamadas"] += 1
    ex = _cf.ThreadPoolExecutor(max_workers=1)
    try:
        r = ex.submit(chamar).result(timeout=TETO_IA)
        if r is not None and not isinstance(r, str):
            r = "".join(x for x in r if x)
        r = (r or "").strip()
        if r:
            _IA["falhas"] = 0
            return r
        raise ValueError("resposta vazia")
    except Exception as e:  # cota, rede, login, demora
        _IA["falhas"] += 1
        _IA["motivo"] = type(e).__name__
        if _IA["falhas"] >= 2:      # duas seguidas: um minuto sem insistir (o clique responde na hora)
            _IA["pausa_ate"], _IA["falhas"] = time.monotonic() + PAUSA_IA, 0
        return None
    finally:
        ex.shutdown(wait=False)


def _msg(chave, t=1):
    return {"ok": False, "html": f"<p class=\"sdp-ia-msg\">{_h.escape(MSG_IA[chave])}</p>", "tentativa": int(t)}


def explicar_passo(alvo, k, tentativa=1, tema="", cotidiano=None):
    """O que o clique no botão do passo k devolve: {"ok": bool, "html": str, "tentativa": t}. alvo: o pid do cartão
    (o que o JavaScript manda) ou o próprio Painel. Cache por (item, passo, tentativa): repetir o clique depois de
    trocar de item e voltar devolve, na mesma ordem, as explicações já recebidas, sem novo pedido."""
    import time
    try:
        k, t = int(k), max(1, int(tentativa))
    except (TypeError, ValueError):
        return _msg("falha")
    if isinstance(alvo, Painel):
        pid = alvo._id()
        d = _PAINEIS.get(pid) or _leve(alvo, tema, cotidiano)
    else:
        pid = str(alvo or "")
        d = _PAINEIS.get(pid)
    if d is None:
        return _msg("sessao", t)
    if not (1 <= k <= len(d["passos"])) or not _tem_texto(d["passos"][k - 1]):
        return _msg("falha", t)
    chave = (pid, k, t)
    r = _IA["cache"].get(chave)
    if r is None:
        if not _ia_possivel():
            return _msg("fora", t)
        if time.monotonic() < _IA["pausa_ate"]:
            return _msg("falha", t)
        anteriores = [_IA["cache"][(pid, k, j)] for j in range(1, t) if (pid, k, j) in _IA["cache"]]
        r = _chamar_ia(pedido_passo(d, k, t, anteriores))
        if not r:
            return _msg("falha", t)
        r = r.replace("—", ", ").replace(" – ", ", ")
        _IA["cache"][chave] = r
    return {"ok": True, "html": _md(r), "tentativa": t}


def ia_passo(pid, k, tentativa=1):
    """O callback que o botão chama no Colab (registrado como "sd_ia_passo"). Nunca levanta erro."""
    try:
        res = explicar_passo(pid, k, tentativa)
    except Exception:
        res = _msg("falha")
    try:
        from IPython.display import JSON
        return JSON(res)
    except Exception:
        return res


def _registrar_ia():
    """Liga o nome "sd_ia_passo" a ia_passo (a cada painel mostrado: vale também depois de rodar a célula de novo,
    quando o preparo recarrega o pacote). Fora do Colab não faz nada."""
    try:
        from google.colab import output
        output.register_callback(NOME_CALLBACK_IA, ia_passo)
        return True
    except Exception:
        return False


def _js_ia():
    """O JavaScript do botão (nomes com prefixo ia: o _js já usa msg, b, i... no mesmo escopo): um clique = um pedido, com o número da tentativa; a explicação nova entra em cima, as
    anteriores ficam recolhidas logo abaixo, e o aviso fica no pé da caixa."""
    dados = json.dumps({"nomes": [a[0] for a in ANGULOS_IA], "msg": MSG_IA, "av": AVISO_IA, "cb": NOME_CALLBACK_IA},
                       ensure_ascii=True).replace("</", "<\\/")
    return (
        "var IA=" + dados + ";var iaCont={};"
        "function iaEsc(t){var e=document.createElement('div');e.textContent=t;return e.innerHTML;}"
        "function iaMsg(c){return '<p class=\"sdp-ia-msg\">'+iaEsc(IA.msg[c])+'</p>';}"
        "var iaBts=R.querySelectorAll('.sdp-ia-btn');"
        "for(var ib=0;ib<iaBts.length;ib++){(function(bt){var rot=bt.innerHTML;bt.addEventListener('click',function(){"
        "if(bt.disabled)return;var k=bt.getAttribute('data-k'),cx=bt.parentNode.querySelector('.sdp-ia-cx');"
        "var t=(iaCont[k]||0)+1,nome=IA.nomes[(t-1)%IA.nomes.length];"
        "var fs=cx.querySelectorAll('.sdp-ia-falha');for(var i=0;i<fs.length;i++){cx.removeChild(fs[i]);}"
        "var ab=cx.querySelectorAll('details');for(var i=0;i<ab.length;i++){ab[i].open=false;}"
        "var nova=document.createElement('details');nova.className='sdp-ia-uma';nova.open=true;"
        "nova.innerHTML='<summary>Explica\\u00e7\\u00e3o '+t+' da IA: '+iaEsc(nome)+'</summary><div class=\"sdp-ia-txt\">"
        "<span class=\"sdp-ia-esp\">A IA est\\u00e1 escrevendo outra explica\\u00e7\\u00e3o\\u2026</span></div>';"
        "cx.insertBefore(nova,cx.firstChild);"
        "if(!cx.querySelector('.sdp-ia-av')){var av=document.createElement('div');av.className='sdp-ia-av';"
        "av.textContent=IA.av;cx.appendChild(av);}"
        "cx.hidden=false;bt.setAttribute('aria-expanded','true');bt.disabled=true;"
        "bt.innerHTML='\\u23F3 A IA est\\u00e1 pensando\\u2026';alt();var feito=false;"
        "function fim(h,ok){if(feito)return;feito=true;nova.querySelector('.sdp-ia-txt').innerHTML=h;"
        "if(ok){iaCont[k]=t;}else{nova.classList.add('sdp-ia-falha');nova.querySelector('summary').textContent='Sem resposta da IA desta vez';}bt.disabled=false;bt.innerHTML=rot;alt();}"
        "var G=window.google&&google.colab&&google.colab.kernel;"
        "if(!G||!G.invokeFunction){fim(iaMsg('fora'),false);return;}"
        "var vence=setTimeout(function(){fim(iaMsg('demora'),false);},40000);"
        "try{G.invokeFunction(IA.cb,[R.id,parseInt(k,10),t],{}).then(function(r){clearTimeout(vence);"
        "var d=r&&r.data&&r.data['application/json'];if(d&&d.html){fim(d.html,!!d.ok);}else{fim(iaMsg('sessao'),false);}"
        "},function(){clearTimeout(vence);fim(iaMsg('sessao'),false);});}"
        "catch(e){clearTimeout(vence);fim(iaMsg('sessao'),false);}"
        "});})(iaBts[ib]);}"
    )


def apresentar(P, inicio=1, ia=True, tema="", cotidiano=None):
    """Mostra o painel na hora. NÃO pede nada à IA: com ia=True, cada passo com texto ganha o botão
    ROTULO_BOTAO_IA, e o pedido (de um passo só) sai quando o aluno clica."""
    P.ia_botao = bool(ia)
    if P.ia_botao:
        _guardar(P, tema, cotidiano)
        _registrar_ia()
    P.mostrar(inicio)
    return P


# --------------------------------------------------------------------------------------------- pequenos textos
def _lista(xs):
    xs = [str(x) for x in xs]
    if len(xs) <= 1:
        return "".join(xs)
    return ", ".join(xs[:-1]) + " e " + xs[-1]


def _pl(n, um, varios):
    return um if n == 1 else varios



# --------------------------------------------------------------------------------------------- escolha e leitura
def _norm_codigo(t):
    t = str(t or "").split("·")[0].strip().upper().replace(",", ".").replace(" ", "")
    return t


MEU_OPCAO = "✏️ Quero resolver o meu problema"


def eh_meu(item):
    t = str(item or "").strip()
    return t.startswith("✏") or "meu problema" in t.lower()


def escolher(exemplos, item):
    """O item pode vir da caixa ("10.3 · Exercício resolvido 1...") ou digitado ("10.3", "m4.5").
    A última opção da caixa (MEU_OPCAO) devolve {"meu": True}: o notebook mostra como usar a célula ✏️."""
    from .cenario import ErroAluno
    if eh_meu(item):
        return {"meu": True, "id": "meu", "codigo": "", "rotulo": MEU_OPCAO}
    exemplos = list(exemplos or [])
    for e in exemplos:
        if e.get("rotulo") == item:
            return dict(e)
    c = _norm_codigo(item)
    for e in exemplos:
        if _norm_codigo(e.get("codigo")) == c and c:
            return dict(e)
    codigos = ", ".join(str(e.get("codigo")) for e in exemplos if e.get("codigo"))
    raise ErroAluno(f"Não encontrei o item '{item}' neste notebook. Escolha na caixa ou digite só o código que está "
                    f"no slide (por exemplo 10.3). Os códigos daqui são: {codigos}.")


def ler_funcao(variaveis, funcao, irrelevantes="", max_vars=5):
    """Um campo só para a função. Reconhece: mintermos ('0, 2, 5' ou 'Σm(0, 2, 5) + d(6, 7)'), a coluna de saída
    da tabela-verdade ('0110', com X nos irrelevantes) ou uma expressão ("A'B + C"). Devolve (dados, como_li)."""
    from .cenario import validar_funcao, ErroAluno
    vs = str(variaveis or "").replace(" ", "").replace(",", "")
    t = str(funcao or "").strip()
    if not t:
        raise ErroAluno("O campo funcao está vazio. Escreva os mintermos (0, 2, 5), uma expressão (A'B + C) ou a "
                        "coluna de saída da tabela-verdade (0110...).")
    irr = str(irrelevantes or "")
    m = re.match(r"^\s*(?:[Σ∑]\s*m|m)\s*\(([\d\s,;]*)\)\s*(?:\+\s*d\s*\(([\d\s,;]*)\))?\s*$", t, re.I)
    if m:
        t = m.group(1)
        if m.group(2):
            irr = (irr + "," + m.group(2)).strip(",")
    sem = re.sub(r"[\s]", "", t)
    N = 1 << len(vs) if vs else 0
    parece_coluna = bool(re.fullmatch(r"[01xX\-]+", sem)) and (len(sem) >= 4 or bool(re.search(r"[xX\-]", sem)))
    if parece_coluna and N >= 4 and len(sem) != N:
        raise ErroAluno(f"Li o campo funcao como a coluna de saída da tabela-verdade ({sem}), mas com {len(vs)} "
                        f"variáveis a tabela tem {N} linhas e vieram {len(sem)} valores. Se a ideia era dar os "
                        f"mintermos, separe os números com vírgula: 0, 2, 5.")
    if parece_coluna and len(sem) == N and N >= 4:
        d = validar_funcao({"variaveis": vs, "tabela": sem}, max_vars=max_vars)
        como = f"a coluna de saída da tabela-verdade ({sem})"
    elif re.fullmatch(r"[\d\s,;]+", t):
        d = validar_funcao({"variaveis": vs, "mintermos": t, "irrelevantes": irr}, max_vars=max_vars)
        como = "a lista das linhas em que a saída vale 1 (mintermos)"
    else:
        d = validar_funcao({"variaveis": vs, "expressao": t, "irrelevantes": irr}, max_vars=max_vars)
        como = f"uma expressão ({t})"
    return d, como




# o enunciado pede a própria expressão (do circuito, da frase ou da linha): então a linha "Dados" do quadro "O que
# vamos fazer" não pode mostrá-la, senão o quadro entrega a resposta antes da resolução (Fable 3)
_PEDE_EXPRESSAO = re.compile(r"escreva (?:a|uma) (?:expressão|regra)|escreva a expressão|escreva a regra|"
                             r"escreva a saída de cada porta|escreva o mintermo|expressão de cada frase|"
                             r"qual das duas ligações|do circuito à expressão", re.I)


def pede_a_expressao(ex):
    """True se o item pede que o aluno ESCREVA a expressão (o dado do registro é a resposta)."""
    ex = ex or {}
    return bool(_PEDE_EXPRESSAO.search(" ".join(str(ex.get(k) or "") for k in ("enunciado", "rotulo"))))


def eh_lista(ex):
    return str((ex or {}).get("origem", "")).startswith("Lista") or str((ex or {}).get("codigo", "")).upper().startswith("M")


def rotulo_sem_codigo(ex):
    r = str((ex or {}).get("rotulo", ""))
    return re.sub(r"^\s*\S+\s*·\s*", "", r) if (ex or {}).get("codigo") else r


def passo_inicial(P, ex, tabela_secao=None):
    """Onde o painel abre: item de lista no 1; senão o campo "passo" (chave ou número) do registro; senão o número
    da seção antiga pela tabela_secao; senão o 1. Chave desconhecida cai na seção e depois no 1."""
    ex = ex or {}
    if eh_lista(ex) and P.trava:
        return 1
    passo = ex.get("passo")
    if passo not in (None, ""):
        k = P.indice(passo, 0)
        if k:
            return k
    m = re.match(r"\s*(\d+)\.", str(ex.get("secao") or ""))
    if m and tabela_secao:
        chave = tabela_secao.get(int(m.group(1)))
        if chave:
            return P.indice(chave, 1)
    return 1


def abrir(P, ex, tabela_secao=None, ia=True, tema="", cotidiano=None):
    """Fim de todo resolver_<nb>: escolhe o passo inicial, avisa se não é o 1 e mostra (com a IA, se ligada)."""
    inicio = passo_inicial(P, ex, tabela_secao)
    if inicio > 1:
        aviso = (f"O slide aponta para o passo {inicio}: o painel abriu nele. Use **Passo anterior** para ver como "
                 f"se chegou até aqui.")
        P.aviso = (P.aviso + " " + aviso).strip() if P.aviso else aviso
    return apresentar(P, inicio, ia, tema, cotidiano)


def _ns():
    """O espaço de nomes do aluno (onde ficam ATUAL, EXEMPLOS...)."""
    try:
        from IPython import get_ipython
        ip = get_ipython()
        if ip is not None:
            return ip.user_ns
    except Exception:
        pass
    import __main__
    return vars(__main__)


def guarda(nome="ATUAL"):
    """True se a célula principal já rodou; senão explica o que fazer (as células de baixo começam com isto)."""
    if nome in _ns():
        return True
    print("Aperte primeiro o ▶ da célula «Resolução passo a passo» (a primeira deste notebook) e depois este.")
    return False


def como_fazer_o_meu(campos, exemplo=None, celula="✏️ Resolva o seu problema", motivo="",
                     nota_exemplo="o primeiro item da aula"):
    """O cartão "como resolver o seu problema": a célula a usar, o formato de cada campo e um exemplo preenchido.
    campos: [(campo, formato)]; exemplo: {campo: valor} (o primeiro item da aula, no formato dos campos; quando o
    exemplo é outro, diga qual em nota_exemplo)."""
    from .explica import mostrar_html
    pid = "sdpmeu" + hashlib.md5(json.dumps([campos, exemplo], ensure_ascii=False).encode()).hexdigest()[:6]
    linhas = "".join(f"<tr><td><code>{_h.escape(c)}</code></td><td>{_fmt(f)}</td></tr>" for c, f in campos)
    ex = ""
    if exemplo:
        ex = (f"<p><b>Exemplo preenchido</b> ({_h.escape(nota_exemplo)}):</p><pre class=\"sdp-copia\">"
              + _h.escape(" · ".join(f"{c} = {v}" for c, v in exemplo.items())) + "</pre>")
    html = (f"<div class=\"sdp\" id=\"{pid}\"><style>{_css(pid)}</style><div class=\"sdp-cab\">"
            f"<span class=\"sdp-cod\">✏️</span><span class=\"sdp-tit\">O seu problema</span>"
            + (f"<div class=\"sdp-aviso\">{_fmt(motivo)}</div>" if motivo else "")
            + "</div><div class=\"sdp-passo\" style=\"display:block\">"
            f"<p>Use a célula <b>{_h.escape(celula)}</b>, logo abaixo: preencha os campos e aperte <b>▶</b>. "
            "Aparece o mesmo painel, passo a passo, para os seus dados.</p>"
            "<table style=\"border-collapse:collapse\"><tr><th style=\"text-align:left\">campo</th>"
            "<th style=\"text-align:left\">o que escrever</th></tr>" + linhas + "</table>" + ex + "</div></div>")
    texto = (f"Use a célula {celula}, logo abaixo: preencha os campos e aperte ▶.\n"
             + "\n".join(f"  {c}: {f}" for c, f in campos)
             + (("\nExemplo: " + " · ".join(f"{c} = {v}" for c, v in exemplo.items())) if exemplo else ""))
    mostrar_html(html, texto)


def exemplo_meu_funcao(exemplos, **extra):
    """O primeiro item da aula no formato dos campos variaveis / funcao / irrelevantes (para o cartão ✏️)."""
    from .cenario import validar_funcao
    for e in exemplos or []:
        try:
            d = validar_funcao(e["dados"], max_vars=6)
            return dict({"variaveis": "".join(d["variaveis"]), "funcao": ", ".join(map(str, d["mintermos"])),
                         "irrelevantes": ", ".join(map(str, d["irrelevantes"]))}, **extra)
        except Exception:
            continue
    return dict({"variaveis": "ABC", "funcao": "0, 2, 4, 5, 6", "irrelevantes": ""}, **extra)


def exemplo_meu_expressao(exemplos, **extra):
    """O primeiro item da aula no formato do campo expressao (para o cartão ✏️)."""
    for e in exemplos or []:
        x = (e.get("dados") or {}).get("expressao")
        if x:
            return dict({"expressao": x}, **extra)
    return dict({"expressao": "A'B + AB'"}, **extra)


def tabela_html(cab, linhas, destaques=None, legenda=""):
    """Tabela HTML no estilo do painel (rola de lado no celular). destaques: {índice da linha: 'repare'|'ok'|'info'}."""
    destaques = destaques or {}
    cores = {"repare": ("#fff4e5", LARANJA), "ok": ("#edf8ee", VERDE), "info": ("#eaf1fa", AZUL)}
    th = "".join(f"<th style=\"padding:3px 8px;border-bottom:2px solid #cfd6e0;text-align:center\">{c}</th>" for c in cab)
    tr = []
    for i, lin in enumerate(linhas):
        fundo, borda = cores.get(destaques.get(i), ("", ""))
        est = f"background:{fundo};box-shadow:inset 5px 0 0 {borda};" if fundo else ""
        tr.append(f"<tr style=\"{est}\">" + "".join(f"<td style=\"padding:3px 8px;text-align:center;"
                                                     f"border-bottom:1px solid #e3e8ef\">{c}</td>" for c in lin) + "</tr>")
    leg = f"<div style=\"font-size:13px;color:#4a5564;margin-top:4px\">{legenda}</div>" if legenda else ""
    return ("<div style=\"overflow-x:auto;max-width:100%\"><table style=\"border-collapse:collapse;font-size:15px;"
            "background:#fff;color:#1b1b1b\"><tr>" + th + "</tr>" + "".join(tr) + "</table>" + leg + "</div>")


def etiqueta(texto, cor=None):
    """Pequena etiqueta colorida para usar dentro de tabelas HTML ('primo', 'essencial'...)."""
    cor = cor or AZUL
    return (f"<span style=\"background:{cor};color:#fff;border-radius:4px;padding:0 6px;font-size:12px;"
            f"font-weight:700\">{_h.escape(texto)}</span>")


# --------------------------------------------------------------------------------------------- a caixa de itens
AJUDA_SELETOR = ("Escolha outro item na lista, ou digite o código do slide no campo ao lado (ex.: <b>10.3</b>) e tecle "
                 "Enter: o painel troca sozinho, sem apertar ▶. Se a sessão cair (o Colab desconecta depois de um tempo parado), o "
                 "cartão continua navegável, mas para trocar de item aperte ▶ de novo.")
_ULTIMO = {}
MEU_GRUPO = "✏️ Meu problema"


def grupo_padrao(e):
    """O grupo do item (1º nível da caixa). O build põe e["grupo"] ("Aula 10 · Mapa de Karnaugh"); sem ele, sai do
    código: "Aula 10" ou "Lista do módulo M4"."""
    if e.get("grupo"):
        return str(e["grupo"])
    c = str(e.get("codigo") or "")
    m = re.match(r"^(M\d+)\.", c)
    if m:
        return f"Lista do módulo {m.group(1)}"
    return f"Aula {c.rsplit('.', 1)[0]}" if c else "Itens"
LINHA_SALVA = ("Este é o primeiro item, já resolvido. <b>Aperte ▶ uma vez</b> nesta célula para aparecer a caixa e "
               "escolher outro item (depois disso, trocar de item é instantâneo).")


def seletor(exemplos, item, resolver, ia=True, _widgets=None, _display=None):
    """A caixa de itens DENTRO da saída da célula (ipywidgets): trocar o item refaz o painel na hora, sem ▶.

    resolver(exemplos, item, ia) é o resolver_<nb> do notebook. Devolve o ATUAL do item inicial; a cada troca, o
    ATUAL do espaço de nomes do aluno é atualizado (as células "Confira" e "Para ir além" passam a valer para ele).
    O painel NÃO fica dentro de um widget: fica numa saída comum com display_id, que o callback atualiza
    (update_display_data); o botão da IA de cada passo responde dentro do próprio cartão. Sem widgets (build que grava a saída, varredura,
    fora do notebook): mostra só o painel do item inicial; na saída gravada, com a linha "Aperte ▶ uma vez..."."""
    from .explica import mostrar_html, _DESTINO
    from .cenario import caixa, _mensagem
    if _widgets is None:
        if os.environ.get("SD_SAIDA_SALVA"):
            mostrar_html(f"<div style=\"font:15px/1.45 system-ui,Arial,sans-serif;color:#1b1b1b;background:#eaf1fa;"
                         f"border-left:6px solid {AZUL};padding:6px 10px;margin:4px 0;max-width:1000px\">{LINHA_SALVA}"
                         "</div>", "Aperte ▶ uma vez para escolher outro item.")
            return resolver(exemplos, item, ia)
        if os.environ.get("SD_SEM_WIDGET"):
            return resolver(exemplos, item, ia)
        try:
            from IPython import get_ipython
            if get_ipython() is None:
                return resolver(exemplos, item, ia)
            import ipywidgets as W
        except Exception:
            return resolver(exemplos, item, ia)
    else:
        W = _widgets
    from IPython.display import HTML
    if _display is None:
        from IPython.display import display
    else:
        display = _display
    exemplos = list(exemplos or [])
    rot = [str(e.get("rotulo")) for e in exemplos]
    grupo_de = {str(e.get("rotulo")): grupo_padrao(e) for e in exemplos}
    grupos = []
    for r_ in rot:
        if grupo_de[r_] not in grupos:
            grupos.append(grupo_de[r_])
    dois_niveis = len(grupos) > 1
    try:
        ini_ex = escolher(exemplos, item)
        inicial = str(ini_ex.get("rotulo")) if not ini_ex.get("meu") else (rot[0] if rot else MEU_OPCAO)
    except Exception:
        inicial = rot[0] if rot else MEU_OPCAO
    if inicial not in rot and rot:
        inicial = rot[0]

    def itens_do(g):
        return [r_ for r_ in rot if grupo_de[r_] == g] + ([] if dois_niveis else [MEU_OPCAO])

    estado = {"ultimo": inicial, "silencio": False}
    g0 = grupo_de.get(inicial, grupos[0] if grupos else "")
    gx = W.Dropdown(options=grupos + [MEU_GRUPO], value=g0, description="Aula ou lista:",
                    layout=W.Layout(width="100%", max_width="640px"))
    cx = W.Dropdown(options=itens_do(g0), value=inicial, description="Item:",
                    layout=W.Layout(width="100%", max_width="640px"))
    cod = W.Text(value="", placeholder="ou digite o código (ex.: 10.4)", continuous_update=False,
                 layout=W.Layout(width="16em"))
    aviso = W.HTML("")
    ajuda = W.HTML(f"<div style=\"font-size:13px;color:#4a5564;max-width:640px\">{AJUDA_SELETOR}</div>")
    linha_cod = W.HBox([cod, aviso], layout=W.Layout(flex_flow="row wrap", align_items="center"))
    try:   # botão discreto: mostra/esconde o índice de todos os itens
        ver = W.ToggleButton(value=False, description="Ver todos os itens", tooltip="mostra o índice dos itens",
                             layout=W.Layout(width="auto"))
        indice = W.HTML(value="")

        def alterna(mud):
            indice.value = html_indice(exemplos, com_instrucao=False) if mud.get("new") else ""
        ver.observe(alterna, names="value")
        extra = [ver, indice]
    except Exception:
        ver, indice, extra = None, None, []
    display(W.VBox(([gx] if dois_niveis else []) + [cx, linha_cod, ajuda] + extra))
    saida = display(HTML(""), display_id=True)    # a área do cartão: uma saída comum, atualizada no lugar
    saida2 = display(HTML(""), display_id=True)   # o que vem depois do cartão (2º painel, aviso): não o redesenha
    partes, extras = [], []

    def destino(html):
        if not partes:
            partes.append(html)
            if saida is not None:
                saida.update(HTML(html))
        else:
            extras.append(html)
            if saida2 is not None:
                saida2.update(HTML("".join(extras)))

    def rodar(valor):
        res, erro = None, None
        partes.clear()
        extras.clear()
        if saida2 is not None:
            saida2.update(HTML(""))
        if saida is not None:   # a ampulheta aparece NA HORA, antes de calcular
            qual = "do seu problema" if valor == MEU_OPCAO else f"do {_norm_codigo(valor) or valor}"
            saida.update(HTML(html_ampulheta(f"Montando o passo a passo {qual}…")))
        _DESTINO["f"] = destino
        try:
            res = resolver(exemplos, valor, ia)
        except Exception as e:
            erro = e
        finally:
            _DESTINO["f"] = None
        return res, erro

    def mostrar(valor):
        """Mostra o painel do item (uma atualização da saída por ação do aluno)."""
        if not valor or valor == estado["ultimo"]:
            return
        estado["ultimo"] = valor
        controles = [c for c in (gx, cx, cod) if c is not None]
        antes = [getattr(c, "disabled", False) for c in controles]
        for c in controles:          # nada de duas trocas ao mesmo tempo
            c.disabled = True
        try:
            res, erro = rodar(valor)
        finally:
            for c, d in zip(controles, antes):
                c.disabled = d
        if erro is not None:
            _DESTINO["f"] = destino
            try:
                caixa(_mensagem(erro) + "\n\nEscolha outro item na caixa ou digite um código que está no slide.",
                      "erro", "Ops, não deu para continuar:")
            finally:
                _DESTINO["f"] = None
            return
        if res is not None:
            _ns()["ATUAL"] = res

    def trocou(mud):            # nível 2: o item
        if estado["silencio"]:
            return
        mostrar(str(mud.get("new") or "").strip())

    def trocou_grupo(mud):      # nível 1: a aula ou a lista
        if estado["silencio"]:
            return
        g = mud.get("new")
        estado["silencio"] = True
        try:
            if g == MEU_GRUPO:
                cx.options, cx.disabled = [], True
            else:
                novos = itens_do(g)
                cx.options, cx.disabled = novos, False
                cx.value = novos[0] if novos else None
        finally:
            estado["silencio"] = False
        mostrar(MEU_OPCAO if g == MEU_GRUPO else (cx.value or ""))

    def digitou(mud):           # o código digitado posiciona os dois níveis
        texto = str(mud.get("new") or "").strip()
        if not texto:
            return
        try:
            ex = escolher(exemplos, texto)
            alvo = MEU_OPCAO if ex.get("meu") else str(ex.get("rotulo"))
        except Exception:
            alvo = None
        estado["silencio"] = True
        try:
            cod.value = ""
            if alvo is None or (alvo != MEU_OPCAO and alvo not in rot):
                aviso.value = (f"<span style=\"color:#b35c00;font-size:13px\">não encontrei o código "
                               f"<b>{_h.escape(texto)}</b> neste notebook</span>")
                return
            aviso.value = ""
            if alvo == MEU_OPCAO:
                if dois_niveis:
                    gx.value = MEU_GRUPO
                    cx.options, cx.disabled = [], True
                else:
                    cx.value = MEU_OPCAO
            else:
                g = grupo_de[alvo]
                if dois_niveis and gx.value != g:
                    gx.value = g
                if list(cx.options) != itens_do(g):
                    cx.options = itens_do(g)
                cx.disabled = False
                cx.value = alvo
        finally:
            estado["silencio"] = False
        if alvo is not None:
            mostrar(alvo)

    cx.observe(trocou, names="value")
    gx.observe(trocou_grupo, names="value")
    cod.observe(digitou, names="value")
    _ULTIMO.update(ver=ver, indice=indice)
    _ULTIMO.update(caixa=cx, grupo=gx if dois_niveis else None, codigo=cod, aviso=aviso, saida=saida, trocou=trocou,
                   partes=partes, extras=extras)   # para ensaios fora do Colab
    estado["ultimo"] = inicial
    res, erro = rodar(inicial)
    if erro is not None:
        raise erro
    return res



# --------------------------------------------------------------------------------------------- ampulheta
def html_ampulheta(texto):
    """Aviso discreto, no estilo do cartão, com uma ampulheta que gira (parada com prefers-reduced-motion)."""
    return ("<div style=\"font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#33404f;"
            f"background:#eef3fa;border-left:6px solid {AZUL};border-radius:0 8px 8px 0;padding:8px 12px;margin:6px 0;"
            "max-width:640px\"><style>@keyframes sdpgira{0%{transform:rotate(0)}45%{transform:rotate(180deg)}"
            "100%{transform:rotate(180deg)}}.sdpamp{display:inline-block;margin-right:8px;"
            "animation:sdpgira 1.6s ease-in-out infinite}@media (prefers-reduced-motion:reduce){.sdpamp{animation:none}}"
            f"</style><span class=\"sdpamp\" aria-hidden=\"true\">⏳</span>{_h.escape(texto)}</div>")


class ampulheta:
    """with painel.ampulheta("Conferindo a sua resposta…"): ...  mostra a ampulheta enquanto o bloco calcula e a apaga
    no fim (também em erro). Fora do notebook, ou na saída gravada pelo build, não mostra nada."""

    def __init__(self, texto):
        self.texto, self.h = texto, None

    def __enter__(self):
        if os.environ.get("SD_SAIDA_SALVA"):
            return self
        try:
            from IPython import get_ipython
            from IPython.display import display, HTML
            if get_ipython() is not None:
                self.h = display(HTML(html_ampulheta(self.texto)), display_id=True)
        except Exception:
            self.h = None
        return self

    def __exit__(self, *a):
        if self.h is not None:
            try:
                from IPython.display import HTML
                self.h.update(HTML(""))
            except Exception:
                pass
        return False



def passo_enunciado(P, figura=None, alt="", tente="", secao=""):
    """Itens de lista: passo 1 = SÓ o enunciado (os dados que o exercício dá, nada do que ele pede); passo 2 = "Tente
    antes de ver"; o resto fica atrás de "Veja a resolução". Chame logo depois de criar o Painel."""
    P.passo("O enunciado", figura, chave="enunciado", secao=secao, narrar=False, alt=alt or "O enunciado do exercício",
            feito="O problema está no quadro **O que vamos fazer**, logo acima: é dele que você parte.",
            porque="É tudo o que o exercício dá. O resto você resolve no papel.",
            repare="Nada da resolução aparece antes do botão **Veja a resolução**.")
    P.passo("Tente antes de ver", None, chave="tente", narrar=False,
            feito=tente or "Este é um exercício da lista. Resolva no papel antes de ver a resolução.",
            porque="Quem tenta antes de ver a resposta descobre o que já sabe e o que ainda falta.",
            repare="Para testar a sua resposta, use a célula **Confira a sua resposta**. A resolução aparece quando "
                   "você tocar no botão.")
    P.travar_apos("tente")
    return P



# --------------------------------------------------------------------------------------------- índice dos itens
def html_indice(exemplos, celula_meu="✏️ Resolva o seu problema", com_instrucao=True):
    """O índice de todos os itens do notebook, agrupados como na caixa (Aula NN · título; Lista do módulo MX; ✏️).
    É a saída gravada no .ipynb publicado (gerada pelo build, sem executar nada) e o que o botão "Ver todos os
    itens" mostra. Duas colunas no computador, uma no celular; sem figura."""
    exemplos = list(exemplos or [])
    grupos, ordem = {}, []
    for e in exemplos:
        g = grupo_padrao(e)
        if g not in grupos:
            grupos[g] = []
            ordem.append(g)
        grupos[g].append(str(e.get("rotulo", "")))
    primeiros = [grupos[g][0].split("·")[0].strip() for g in ordem if not g.startswith("Lista")]
    primeiros = [p for p in primeiros if p][:4]
    pid = "sdpi" + hashlib.md5("|".join(ordem).encode()).hexdigest()[:6]
    css = (f"#{pid}{{font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#1b1b1b;"
           f"background:#fff;border:1px solid #cfd6e0;border-radius:14px;max-width:1000px;margin:6px 0;"
           f"overflow:hidden;color-scheme:light}}"
           f"#{pid} .sdpi-topo{{background:#eef3fa;padding:12px 16px;border-bottom:1px solid #cfd6e0}}"
           f"#{pid} .sdpi-cols{{columns:2 340px;column-gap:28px;padding:10px 16px 12px}}"
           f"#{pid} .sdpi-g{{break-inside:avoid;margin:0 0 10px}}"
           f"#{pid} .sdpi-t{{font-weight:700;color:{AZUL};font-size:14px;margin:6px 0 2px}}"
           f"#{pid} .sdpi-g div{{font-size:14px;padding:1px 0}}"
           f"#{pid} .sdpi-g code{{font-weight:700;color:#1b1b1b;background:#eef1f5;border-radius:4px;padding:0 4px;"
           f"margin-right:4px}}")
    S = [f"<div class=\"sdpi\" id=\"{pid}\"><style>{css}</style>"]
    if com_instrucao:
        ex = (" (por exemplo, " + ", ".join(primeiros) + ")") if primeiros else ""
        S.append(f"<div class=\"sdpi-topo\"><b>Aperte ▶ uma vez nesta célula</b> e escolha nas listas o código que "
                 f"está no slide{ex}. Estes são todos os itens deste notebook:</div>")
    S.append("<div class=\"sdpi-cols\">")
    for g in ordem:
        linhas = []
        for r in grupos[g]:
            cod, _, resto = r.partition("·")
            if resto:
                linhas.append(f"<div><code>{_h.escape(cod.strip())}</code>{_h.escape(resto.strip())}</div>")
            else:
                linhas.append(f"<div>{_h.escape(r)}</div>")
        S.append(f"<div class=\"sdpi-g\"><div class=\"sdpi-t\">{_h.escape(g)}</div>{''.join(linhas)}</div>")
    S.append(f"<div class=\"sdpi-g\"><div class=\"sdpi-t\">{_h.escape(MEU_GRUPO)}</div><div>Para resolver um problema seu, use a "
             f"célula <b>{_h.escape(celula_meu)}</b>, logo abaixo: preencha os campos e aperte ▶.</div></div>")
    S.append("</div></div>")
    return "".join(S)
