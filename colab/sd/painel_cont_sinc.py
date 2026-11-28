"""sd.painel_cont_sinc: o painel do nb14_cont_sinc (projeto de contador síncrono, aula 22).

    resolver_cont_sinc(exemplos, item, ia=True) -> ATUAL
    meu_cont_sinc(sequencia, flip_flop, nao_usados, destinos, ia=True, exemplos=None) -> ATUAL | None
    conferir_cont_sinc(ATUAL, resposta)   uma equação com os nomes da aula ("J1 = Q0") ou várias, separadas por ";"
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
O painel segue o roteiro do projeto em 7 etapas da aula (1. sequência, 2. transição, 3. excitação, 4. mapas,
5. equações, 6. circuito, 7. conferir), com um mapa de Karnaugh por passo. Nomes da aula em tudo: Q2, Q1, Q0 (Q0 é o
bit de peso 1), D1, J2, K0, T1..., Q1' para o complemento. Termos: contador síncrono (o mesmo clock para todos),
estado, próximo estado, tabela de transição, tabela de excitação, X (irrelevante), estados não usados, travamento.
"""
from __future__ import annotations

import math
import re

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_cont_sinc", "meu_cont_sinc", "conferir_cont_sinc", "painel_cont_sinc", "CHAVES", "SECAO_CHAVE",
           "CAMPOS_MEU", "TEMA", "COTIDIANO"]

TEMA = "Projeto de contador síncrono: da sequência que eu quero até as portas de cada flip-flop"
COTIDIANO = "a banda e o maestro, o placar que vira, o dado eletrônico, o manual de montagem, o semáforo"
CHAVES = ["sequencia", "tente", "transicao", "excitacao", "mapa:<entrada>", "equacoes", "circuito", "simulacao",
          "nao_usados", "comecar", "comparar_ff", "controle", "equacoes_dadas", "final"]
SECAO_CHAVE = {2: "sequencia", 3: "transicao", 4: "excitacao", 5: "mapa", 6: "equacoes", 7: "simulacao",
               8: "nao_usados", 9: "comparar_ff", 10: "controle"}
CAMPOS_MEU = [
    ("sequencia", "os estados em decimal, separados por vírgula (0, 1, 3, 2), ou em binário (000, 001, 011)"),
    ("flip_flop", "D, T, JK ou SR"),
    ("nao_usados", "o que fazer com os estados fora da sequência: tanto faz (X) ou voltar ao início"),
    ("destinos", "opcional: para onde vai cada estado não usado, escolhido por você (1→3, 3→1); os outros seguem a "
                 "opção de nao_usados"),
    ("comecar_em", "o estado em que o contador liga, em decimal (5) ou em binário (101); vazio = o 1º da sequência"),
]


def _ciclo(seq, n, titulo):
    import matplotlib.pyplot as plt
    from .sequencial import MaquinaEstados
    m = MaquinaEstados("moore", seq, {(s, None): seq[(i + 1) % len(seq)] for i, s in enumerate(seq)},
                       {s: "" for s in seq}, seq[0], rotulos={s: f"{s}\n{format(s, f'0{n}b')}" for s in seq})
    R = max(1.6, 0.5 * len(seq))
    pos = {s: (R * math.cos(math.pi / 2 - 2 * math.pi * i / len(seq)),
               R * math.sin(math.pi / 2 - 2 * math.pi * i / len(seq))) for i, s in enumerate(seq)}
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    m.desenhar(ax=ax, posicoes=pos, titulo=titulo)
    return fig


def _mapa(vs, m, x, nome):
    """O mapa de Karnaugh final (grupos escolhidos), com o título do passo do painel."""
    from .kmap import karnaugh
    fig = karnaugh(vs, m, x).figura(6)
    fig.suptitle(f"Mapa de {nome}: os grupos escolhidos", fontsize=12)
    return fig


def _tente(P, lista):
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito="Este é um exercício da lista. Siga as 7 etapas no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar uma equação sua, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")


def painel_cont_sinc(seq, ff="JK", nao_usados="irrelevante", codigo="", titulo="", origem="", contexto="",
                     lista=False, comparar=False, controle=None, bits=None, comecar_em=None):
    from .sequencial import (projetar_contador, desenhar_contador, diagrama_causa, EXCITACAO, ENTRADAS_FF,
                             projetar_contador_controle, nome_ff, renomear_expr)
    from .numeros import desenhar_grade
    from .kmap import karnaugh
    ff = str(ff).upper()
    try:
        Pj = projetar_contador(seq, ff, bits, nao_usados)
    except ValueError as e:
        raise ErroAluno(str(e).capitalize() + ".") from None
    seq = Pj.extra["sequencia"]
    n, VQ, NOMES, EQ = Pj.extra["n"], Pj.extra["nomes_estado"], Pj.extra["nomes"], Pj.extra["eq_texto"]
    FFN = lambda nm: nome_ff(nm, NOMES)
    livres = Pj.extra["nao_usados"]
    dados = (f"sequência {', '.join(map(str, seq))}; flip-flops {ff}; estados não usados: "
             + ("escolhidos à mão" if isinstance(nao_usados, dict) else
                "voltam ao início" if nao_usados == "inicio" else "tanto faz (X)") + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    # Etapa 1
    P.passo("Etapa 1: a sequência e quantos flip-flops", _ciclo(seq, n, "A sequência pedida: um passo por borda"),
            chave="sequencia", secao="2", alt="O ciclo de estados da sequência",
            feito=f"A sequência tem {len(seq)} estados; o maior, {max(seq)} = {format(max(seq), f'0{n}b')}, precisa de "
                  f"{n} bits: {n} flip-flops ({', '.join(VQ)}).",
            porque=f"Cada flip-flop guarda um bit do **estado**; {n} flip-flops dão 2^{n} = {2 ** n} estados.",
            repare=(f"Sobram {_pl(len(livres), 'um estado não usado', f'{len(livres)} estados não usados')}: "
                    f"{_lista(livres)}." if livres else "Todos os estados são usados."))
    _tente(P, lista)
    # Etapa 2
    lin = [[r[0]] + list(r[1]) + list(r[2]) for r in Pj.extra["transicao"]]
    P.passo("Etapa 2: a tabela de transição",
            desenhar_grade(lin, ["estado"] + VQ + [v + "+" for v in VQ],
                           f"estado atual ({' '.join(VQ)}) → próximo ({' '.join(v + '+' for v in VQ)})",
                           destaque_linhas={i for i, l in enumerate(lin) if l[0] in livres}).figure,
            chave="transicao", secao="3",
            feito="Para cada estado escrevemos o **próximo estado**, lendo a sequência; depois do último vem o primeiro.",
            porque="É a **tabela de transição**: o que o contador deve fazer em cada borda do clock.",
            repare=("As linhas em laranja são os estados não usados: o próximo deles "
                    + ("ficou X (tanto faz)." if nao_usados == "irrelevante" else "foi escolhido.")) if livres else
                   "Não há estados não usados.")
    # Etapa 3
    tab_ff = tabela_html(["Q", "Q+"] + list(ENTRADAS_FF[ff]),
                         [[q, q1, *e.values()] for (q, q1), e in EXCITACAO[ff].items()], {},
                         f"A tabela de excitação do flip-flop {ff}.")
    exc = [[r[0]] + list(r[1]) + list(r[2]) + [str(x) for x in r[3:]] for r in Pj.extra["excitacao"]]
    cab = ["estado"] + VQ + [v + "+" for v in VQ] + Pj.extra["entradas_aula"]
    P.passo("Etapa 3: a tabela de excitação",
            desenhar_grade(exc, cab, "cada coluna de entrada vai virar um mapa",
                           destaque_colunas=set(range(1 + 2 * n, len(cab)))).figure,
            chave="excitacao", secao="4", corpo_html=tab_ff,
            feito="Para cada flip-flop olhamos o seu bit ir de Q a Q+ e escrevemos a entrada que faz isso.",
            porque=f"A **tabela de excitação** do {ff} responde: para ir de Q a Q+, o que pôr na entrada?",
            repare=("No JK sobram muitos X: eles ajudam a simplificar os mapas." if ff == "JK" else
                    "No D, a entrada é o próprio valor seguinte do bit: a coluna D repete a coluna Q+." if ff == "D" else
                    "No T, a entrada é 1 quando o bit muda." if ff == "T" else "No SR também aparecem X."))
    # Etapa 4: um mapa por passo
    entradas = Pj.extra["entradas"]
    for j, nm in enumerate(entradas, 1):
        m, x = Pj.extra["mapas"][nm]
        fig = _mapa(VQ, m, x, FFN(nm)) if n >= 2 else None
        P.passo(f"Etapa 4: o mapa de {FFN(nm)} ({j} de {len(entradas)})", fig, chave=f"mapa:{FFN(nm)}", secao="5",
                alt=f"Mapa de Karnaugh de {FFN(nm)}",
                feito=f"A coluna {FFN(nm)} da tabela de excitação virou este mapa: 1 em "
                      f"{_lista(m) or '(nenhum)'}" + (f", X em {_lista(x)}." if x else "."),
                porque="Os grupos podem usar os X; cada grupo vira um termo da equação.",
                repare=f"{FFN(nm)} = {EQ[FFN(nm)]}.")
    # Etapa 5
    const = [k for k, v in EQ.items() if v in ("0", "1")]
    P.passo("Etapa 5: as equações", None, chave="equacoes", secao="6",
            corpo_html=tabela_html(["entrada", "equação"], [[k, f"<code>{v}</code>"] for k, v in EQ.items()],
                                   {i: "repare" for i, k in enumerate(EQ) if k in const}),
            feito="As equações das entradas: " + "; ".join(f"{k} = {v}" for k, v in EQ.items()) + ".",
            porque="Cada equação liga as saídas dos flip-flops (" + ", ".join(VQ) + ") às entradas deles.",
            repare=(f"{_lista(const)} {'é constante' if len(const) == 1 else 'são constantes'} (0 ou 1): não precisa de "
                    f"porta nenhuma." if const else f"Custo: {Pj.extra['custo'][1]} letras no total."))
    # Etapa 6
    figs = []
    try:
        from .desenho import circuito
        for k, v in Pj.resultado.items():
            if len(EQ[FFN(k)]) > 3:
                figs.append(circuito(renomear_expr(v, NOMES), saida=FFN(k)))
    except Exception:
        figs = []
    P.passo("Etapa 6: o circuito", figs or None, chave="circuito", secao="6",
            feito="Os flip-flops recebem o **mesmo clock**; as portas das equações ficam na entrada de cada um."
                  + ("" if figs else " Aqui todas as entradas são fios diretos ou constantes: não há portas."),
            porque="No **contador síncrono** todos mudam juntos, como a banda que segue o maestro.",
            repare="Não há estados falsos entre uma contagem e outra, ao contrário do assíncrono.")
    # Etapa 7: simulação
    ax = diagrama_causa(Pj.extra["sinais"], Pj.extra["marcas"], VQ, "todas as saídas mudam na mesma borda")
    sim = Pj.extra["simulacao"]
    P.passo("Etapa 7: conferir pela simulação", ax.figure, chave="simulacao", secao="7",
            corpo_html=tabela_html(["estado", "bits", "entradas calculadas", "próximo (bits)", "próximo"], sim),
            feito=f"A partir de {seq[0]}, calculamos as entradas pelas equações em cada borda: deu "
                  + ", ".join(map(str, Pj.extra["estados_simulados"][:len(seq) + 1])) + ".",
            porque="Conferir pela simulação antes de montar.",
            repare="Todas as saídas mudam na mesma borda (setas laranja).")
    trava = Pj.extra["trava"]
    P.passo("Etapa 7: e os estados não usados?", desenhar_contador(Pj), chave="nao_usados", secao="8",
            feito=("Não há estados não usados." if not livres else
                   f"De {_lista(trava)} o contador fica preso fora da contagem." if trava else
                   "Cada estado não usado entra na sequência depois de algumas bordas."),
            porque="Ao ligar o aparelho, os flip-flops podem acordar em qualquer estado.",
            repare=("Isso é o **travamento**: mande esses estados para o início (ou escolha os destinos na célula ✏️)."
                    if trava else "O contador é **auto-inicializável**." if livres else "Com todos os estados usados, "
                                                                                    "não há o que conferir aqui."))
    if comecar_em is not None and comecar_em != seq[0]:
        _ligar_em(P, Pj, int(comecar_em), seq, n, ff)
    if comparar:
        lin = []
        for f2 in ("JK", "D", "T"):
            p2 = projetar_contador(seq, f2, bits, nao_usados)
            c = p2.extra["custo"]
            lin.append([f2, c[0], c[1], "; ".join(f"{k} = {v}" for k, v in p2.extra["eq_texto"].items()),
                        "trava" if p2.extra["trava"] else "ok"])
        melhor = min(lin, key=lambda l: (l[2], l[1]))
        P.passo("D, T ou JK: quanto custa cada um", None, chave="comparar_ff", secao="9",
                corpo_html=tabela_html(["flip-flop", "entradas com lógica", "letras", "equações", "não usados"], lin,
                                       {lin.index(melhor): "ok"}),
                feito="O mesmo contador com os três tipos de flip-flop.",
                porque="D tem uma entrada só e nenhum X; JK tem duas e muitos X; T é bom quando os bits mudam pouco.",
                repare=f"Aqui, o de menos letras é o {melhor[0]}.")
    if controle:
        pu = projetar_contador_controle(controle, ff)
        nu = pu.extra["nomes"]
        figs = []
        for nm, (mm, xx, vv) in pu.extra["mapas"].items():
            figs.append(_mapa([nu.get(v, v) for v in vv], mm, xx, nome_ff(nm, nu)))
        P.passo("Subir ou descer: a entrada U", figs, chave="controle", secao="10",
                corpo_html=tabela_html(["entrada", "equação"], [[k, f"<code>{v}</code>"]
                                                                for k, v in pu.extra["eq_texto"].items()]),
                feito=f"Com U = 1 o contador sobe ({', '.join(map(str, pu.extra['simulado'][1]))}); com U = 0, desce "
                      f"({', '.join(map(str, pu.extra['simulado'][0]))}).",
                porque="U entra como mais uma variável dos mapas.",
                repare="; ".join(f"{k} = {v}" for k, v in pu.extra["eq_texto"].items()) + ".")
    P.passo("O contador projetado", None, chave="final", secao="6",
            resultado="; ".join(f"{k} = {v}" for k, v in EQ.items()),
            feito=f"{n} flip-flops {ff} e as equações acima reproduzem a sequência {', '.join(map(str, seq))}.",
            porque="Conferido pela simulação, borda a borda.",
            repare=("Atenção ao travamento dos estados " + _lista(trava) + "." if trava else
                    "Nenhum estado fica preso fora da contagem."))
    if livres:
        P.aposta("algum estado não usado vai ficar preso fora da contagem?", ["sim", "não"],
                 certo="sim" if trava else "não", revela_em=P.indice("nao_usados"))
    else:       # sem estados não usados: uma aposta que o aluno resolve olhando a sequência (antes era "quantos
        # flip-flops?", revelada no próprio passo 1, com a resposta escrita ao lado dos botões)
        muda = sum(1 for i, s in enumerate(seq) if (s ^ seq[(i + 1) % len(seq)]) & 1)
        ops = sorted({0, len(seq) // 4, len(seq) // 2, len(seq), muda})
        P.aposta(f"num ciclo completo ({len(seq)} bordas), em quantas delas o bit {VQ[-1]}, o da direita, muda?",
                 [str(o) for o in ops], certo=str(muda), revela_em=P.indice("transicao"))
    return P, {"Pj": Pj, "seq": seq, "ff": ff, "n": n, "nomes": NOMES, "nao_usados": nao_usados}


def painel_equacoes(eqs, ff, inicial="0", codigo="", titulo="", origem="", contexto="", lista=False, pulsos=None):
    """Itens que dão as equações (lista M8.4): simular e mostrar a sequência que elas produzem."""
    from .sequencial import simular_contador, nomes_da_aula, traduzir_resposta, LETRAS, nome_ff, ENTRADAS_FF
    from .numeros import desenhar_grade
    ff = str(ff).upper()
    idx = [int(m) for k in eqs for m in re.findall(r"(\d+)", k)]
    n = max(idx) + 1 if idx else 1
    vs = list(LETRAS[:n])
    nomes = nomes_da_aula(vs)
    internos = {}
    for k, v in eqs.items():
        nm = next((e + L for L in vs for e in ENTRADAS_FF[ff] if nome_ff(e + L, nomes).upper() == str(k).upper()), None)
        if nm is None:
            raise ErroAluno(f"Não reconheci a entrada '{k}': com {n} flip-flops {ff} as entradas são "
                            + ", ".join(nome_ff(e + L, nomes) for L in vs for e in ENTRADAS_FF[ff]) + ".")
        internos[nm] = traduzir_resposta(str(v), nomes)
    ini = int(str(inicial), 2) if set(str(inicial)) <= {"0", "1"} and len(str(inicial)) > 1 else int(inicial)
    k = pulsos or 2 ** n + 1
    est = simular_contador(internos, ff, n, ini, k)
    ciclo = est[est.index(est[-1]):] if est.count(est[-1]) > 1 else est
    vq = [nomes[L] for L in vs]
    P = Painel(codigo, titulo, origem, contexto,
               "equações " + "; ".join(f"{a} = {b}" for a, b in eqs.items()) + f"; começa em {format(ini, f'0{n}b')}.")
    P.passo("As equações dadas", None, chave="equacoes_dadas", secao="7",
            corpo_html=tabela_html(["entrada", "equação"], [[a, f"<code>{b}</code>"] for a, b in eqs.items()]),
            feito=f"{n} flip-flops {ff}, com as equações da tabela, começando em {vq and ' '.join(vq)} = "
                  f"{format(ini, f'0{n}b')}.",
            porque="Para saber o que o circuito faz, simulamos: em cada borda, calculamos as entradas pelas equações.",
            repare="Com flip-flops D, o próximo valor de cada bit é a própria equação.")
    _tente(P, lista)
    lin = []
    for t in range(min(len(est) - 1, 8)):
        lin.append([t + 1] + list(format(est[t], f"0{n}b")) + list(format(est[t + 1], f"0{n}b")))
    P.passo("Simular borda a borda", desenhar_grade(lin, ["borda"] + vq + [v + "+" for v in vq],
                                                    "estado atual → próximo, pelas equações").figure,
            chave="simulacao", secao="7",
            feito="Em cada borda, as equações deram o próximo estado: "
                  + " → ".join(format(s, f"0{n}b") for s in est[:9]) + ".",
            porque="Conferir pela simulação é a etapa 7 do roteiro.",
            repare="Quando um estado se repete, o contador entrou num ciclo.")
    P.passo("A sequência que as equações produzem", None, chave="final", secao="7",
            resultado="sequência: " + ", ".join(map(str, est[:len(set(est)) + 1])),
            feito="Em decimal: " + ", ".join(map(str, est[:len(set(est)) + 1])) + ".",
            porque="O contador repete o ciclo para sempre.",
            repare=f"O ciclo tem {len(set(est))} estados.")
    return P, {"seq": est, "ff": ff, "n": n, "nomes": nomes, "equacoes": internos}


def _ligar_em(P, Pj, k, seq, n, ff):
    """Etapa 7 a partir de um estado escolhido: o contador liga em k e anda pelas equações projetadas."""
    from .sequencial import simular_contador, diagrama_causa, _ondas_por_pulso
    if not 0 <= k < 2 ** n:
        raise ErroAluno(f"Com {n} flip-flops os estados vão de 0 a {2 ** n - 1}; {k} não existe.")
    est = simular_contador({a: str(b) for a, b in Pj.resultado.items()}, ff, n, k, len(seq) + 2 ** n)
    entra = next((i for i, e in enumerate(est) if e in seq), None)
    mostra = est[:(entra + len(seq) + 1) if entra is not None else 2 ** n + 1]
    vq = Pj.extra["nomes_estado"]
    sinais, marcas = _ondas_por_pulso([[int(b) for b in format(e, f"0{n}b")] for e in mostra], vq)
    ax = diagrama_causa(sinais, marcas, vq, f"o contador liga em {k} ({k:0{n}b})")
    caminho = " → ".join(map(str, mostra))
    P.passo(f"Ligando em {k}", ax.figure, chave="comecar", secao="8",
            feito=(f"Ligado em {k}, o contador segue as equações: {caminho}." +
                   ("" if entra is None else " Já começa dentro da contagem." if entra == 0 else
                    f" Entra na sequência depois de {_pl(entra, 'uma borda', f'{entra} bordas')}.")),
            porque="Ao ligar, os flip-flops podem acordar em qualquer estado; quem decide para onde ele vai são as "
                   "equações, inclusive nas linhas que eram X.",
            repare=("Ele nunca chega à sequência: é o **travamento**." if entra is None else
                    "Depois de entrar, repete a sequência pedida."))


def _tabela_secao(P):
    out = {}
    for n, base in SECAO_CHAVE.items():
        ch = next((p["chave"] for p in P.passos if p["chave"] == base or p["chave"].startswith(base + ":")), None)
        if ch:
            out[n] = ch
    return out


def objetivo_padrao(R):
    if "Pj" not in R:
        return "descobrir que sequência o contador das equações dadas produz."
    return (f"projetar um contador síncrono com flip-flops {R['ff']} que passe por "
            f"{', '.join(map(str, R['seq']))} e conferir pela simulação.")


def _campos(R):
    nu = R.get("nao_usados")
    dest = ", ".join(f"{a}→{b}" for a, b in nu.items()) if isinstance(nu, dict) else ""
    return [("sequencia", ", ".join(map(str, R["seq"]))), ("flip_flop", R["ff"]),
            ("nao_usados", "voltar ao início" if nu == "inicio" else "tanto faz (X)"),
            ("destinos", dest), ("comecar_em", "")]


def resolver_cont_sinc(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, {"sequencia": "0, 1, 3, 7, 6, 4", "flip_flop": "JK",
                                      "nao_usados": "tanto faz (X)", "destinos": ""},
                         nota_exemplo="uma sequência de 6 estados, para copiar")
        return {"meu_pendente": True, "exemplos": exemplos}
    d = ex["dados"]
    sec = str(ex.get("secao", ""))
    args = (ex.get("codigo", ""), rotulo_sem_codigo(ex), ex.get("origem", ""), ex.get("contexto", ""))
    if d.get("equacoes"):
        P, R = painel_equacoes(d["equacoes"], d.get("ff", "D"), d.get("inicial", "0"), *args, lista=eh_lista(ex))
    else:
        P, R = painel_cont_sinc(d["sequencia"], d.get("ff", "JK"), d.get("nao_usados", "irrelevante"), *args,
                                lista=eh_lista(ex), comparar=sec.strip().startswith("9"),
                                controle=d.get("entrada_U"), bits=d.get("bits"))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def _ler_destinos(texto):
    out = {}
    for parte in re.split(r"[;,]", str(texto or "")):
        if not parte.strip():
            continue
        m = re.match(r"^\s*(\d+)\s*(?:→|->|>|=)\s*(\d+)\s*$", parte)
        if not m:
            raise ErroAluno(f"Não entendi '{parte.strip()}' em destinos: escreva estado→destino, por exemplo 1→3, 3→1.")
        out[int(m.group(1))] = int(m.group(2))
    return out


def meu_cont_sinc(sequencia="", flip_flop="JK", nao_usados="tanto faz (X)", destinos="", comecar_em="", ia=True,
                  exemplos=None):
    if not str(sequencia or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, {"sequencia": "0, 1, 3, 7, 6, 4", "flip_flop": "JK",
                                      "nao_usados": "tanto faz (X)", "destinos": ""},
                         motivo="Escreva a sequência no campo sequencia.",
                         nota_exemplo="uma sequência de 6 estados, para copiar")
        return None
    modo = "inicio" if "início" in str(nao_usados) or "inicio" in str(nao_usados) else "irrelevante"
    from .sequencial import _lista_estados
    try:
        seq_lida = _lista_estados(str(sequencia))
    except ValueError:
        raise ErroAluno(f"Não li a sequência '{sequencia}': escreva os estados em decimal, separados por vírgula "
                        f"(0, 1, 3, 2), ou todos em binário com o mesmo número de bits (000, 001, 011).") from None
    if seq_lida and (max(seq_lida) > 31 or min(seq_lida) < 0):
        raise ErroAluno(f"Aqui o contador tem até 5 flip-flops: os estados vão de 0 a 31; veio {max(seq_lida)}.")
    dest = _ler_destinos(destinos)
    if dest and seq_lida:
        n_ff = max(1, max(seq_lida).bit_length())
        fora = [k for k in list(dest) + list(dest.values()) if not 0 <= k < 2 ** n_ff]
        usados = [k for k in dest if k in seq_lida]
        if fora:
            raise ErroAluno(f"Em destinos, com {n_ff} flip-flops os estados vão de 0 a {2 ** n_ff - 1}; "
                            f"{_lista(sorted(set(fora)))} não {_pl(len(set(fora)), 'existe', 'existem')}.")
        if usados:
            raise ErroAluno(f"Em destinos, só os estados não usados podem ser escolhidos; {_lista(usados)} "
                            f"{_pl(len(usados), 'já está', 'já estão')} na sequência.")
    nu = dest if dest else modo
    if dest and modo == "inicio":
        from .sequencial import _lista_estados
        seq = _lista_estados(sequencia)
        n = max(1, max(seq).bit_length())
        nu = {**{s: seq[0] for s in range(2 ** n) if s not in seq}, **dest}
    como = (f"Li a sequência {sequencia} com flip-flops {flip_flop}"
            + (f"; destinos escolhidos: {', '.join(f'{a}→{b}' for a, b in dest.items())}." if dest else "."))
    ce = str(comecar_em or "").strip()
    if ce:
        try:
            ce = int(ce, 2) if len(ce) > 1 and set(ce) <= {"0", "1"} else int(ce)
        except ValueError:
            raise ErroAluno("Em comecar_em, escreva o estado em decimal (5) ou em binário (101).") from None
        como += f" O contador liga em {ce}."
    P, R = painel_cont_sinc(sequencia, flip_flop, nu, "✏️", "Seu problema", "os dados que você digitou", como,
                            comecar_em=ce if ce != "" else None)
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_cont_sinc(atual, resposta):
    from .cenario import caixa
    from .sequencial import conferir_equacao, nomes_ff_internos, traduzir_resposta, simular_contador, conferir_sequencia
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    qual = atual.get("exemplo", {}).get("codigo") or "o seu problema"
    r = str(resposta or "").strip()
    if not r:
        caixa(f"Digite uma equação do item {qual} com os nomes da aula (por exemplo J1 = Q0) e aperte ▶; ou todas, "
              f"separadas por ponto e vírgula, para simular o seu contador.", "info", "Como usar:")
        return None
    if "Pj" not in R:
        return conferir_sequencia(r, R["seq"][:len(set(R["seq"])) + 1], "a sequência")
    Pj, nomes = R["Pj"], R["nomes"]
    partes = [p for p in r.split(";") if "=" in p]
    if len(partes) <= 1:
        nome, eq = (r.split("=", 1) + [""])[:2] if "=" in r else ("", r)
        nm = nomes_ff_internos(nome, nomes, Pj.extra["entradas"])
        if nm not in Pj.extra["mapas"]:
            raise ErroAluno("Escreva o nome da entrada antes do sinal de igual, como na aula: "
                            + ", ".join(Pj.extra["entradas_aula"]) + ".")
        m, x = Pj.extra["mapas"][nm]
        return conferir_equacao(eq, Pj.extra["variaveis"], m, x, nomes, Pj.extra["entradas_aula"][Pj.extra["entradas"].index(nm)])
    eqs = {}
    for p in partes:
        k, v = p.split("=", 1)
        eqs[nomes_ff_internos(k, nomes, Pj.extra["entradas"])] = traduzir_resposta(v.strip(), nomes)
    falta = [Pj.extra["entradas_aula"][i] for i, e in enumerate(Pj.extra["entradas"]) if e not in eqs]
    if falta:
        raise ErroAluno(f"Faltam as equações de {', '.join(falta)}.")
    seq = R["seq"]
    sim = simular_contador(eqs, R["ff"], R["n"], seq[0], len(seq))
    return conferir_sequencia(sim, seq + [seq[0]], "a sequência que as suas equações produzem")
