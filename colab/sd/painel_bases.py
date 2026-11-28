"""sd.painel_bases: o painel do nb01_bases (sistemas de numeração, aula 02).

    resolver_bases(exemplos, item, ia=True) -> ATUAL
    meu_bases(numero, de, para, ia=True, exemplos=None) -> ATUAL | None
    conferir_bases(ATUAL, resposta)        a conversão do aluno (para a 1ª base, ou "16: 2D,6")
    CHAVES, SECAO_CHAVE, CAMPOS_MEU, TEMA, COTIDIANO
Um passo não é cada divisão: a escada inteira de divisões cabe numa figura. Cada base de destino tem os seus passos
(chaves com o sufixo da base: divisoes_2, agrupar_16...). Termos da aula 02: notação posicional, peso, base,
divisões sucessivas, resto, multiplicações sucessivas, parte inteira, parte fracionária, grupos de 3 e de 4 bits.
"""
from __future__ import annotations

from fractions import Fraction

from .painel import (Painel, apresentar, abrir, escolher, eh_lista, rotulo_sem_codigo, como_fazer_o_meu, tabela_html,
                     _lista, _pl)
from .cenario import ErroAluno

__all__ = ["resolver_bases", "meu_bases", "conferir_bases", "painel_bases", "CHAVES", "SECAO_CHAVE", "CAMPOS_MEU",
           "TEMA", "COTIDIANO"]

TEMA = "Sistemas de numeração: escrever o mesmo número em outra base (binário, octal, decimal, hexadecimal)"
COTIDIANO = "hodômetro do carro, notas de 32, 16, 8, 4, 2 e 1 reais, formar duplas numa fila, número de telefone lido em blocos, pizza cortada ao meio"
# chaves-base (cada base de destino acrescenta o sufixo _<base>)
CHAVES = ["enunciado", "tente", "pesos", "soma", "caminho", "divisoes", "fracao", "juntar", "agrupar", "expandir",
          "conferir", "final"]
SECAO_CHAVE = {2: "pesos", 3: "divisoes", 4: "fracao", 5: "agrupar", 6: "caminho"}
CAMPOS_MEU = [
    ("numero", "o número, na base de origem; vírgula ou ponto na parte fracionária (ex.: 45,375 ou 2F ou 101101)"),
    ("de", "a base de origem: 2, 8, 10 ou 16 (ou outra base de 2 a 16)"),
    ("para", "as bases de destino, separadas por vírgula (ex.: 2, 8, 16)"),
]
NOME = {2: "binário", 8: "octal", 10: "decimal", 16: "hexadecimal"}
TETO_PASSOS = 12


def _nb(b):
    return NOME.get(b, f"base {b}")


def _v(t):
    """Número para o aluno: vírgula decimal."""
    return str(t).replace(".", ",")


def _fig_bits(numero, base, titulo="", destaque=()):
    from .numeros import desenhar_bits
    return desenhar_bits(numero, base, titulo, destaque).figure


def _fig_varias(linhas):
    """Uma linha de caixinhas por base: [(numero, base, titulo)]."""
    import matplotlib.pyplot as plt
    from .numeros import desenhar_bits
    n = max(len(str(x[0])) for x in linhas)
    fig, axs = plt.subplots(len(linhas), 1, figsize=(min(15, 0.95 * n + 1.6), 1.9 * len(linhas)))
    axs = axs if len(linhas) > 1 else [axs]
    for ax, (num, b, tit) in zip(axs, linhas):
        desenhar_bits(num, b, tit, ax=ax)
    fig.tight_layout()
    return fig


def _ler(numero, de, para):
    """Valida e normaliza: devolve (texto normalizado, base de origem, [bases de destino], valor exato)."""
    from .numeros import normalizar, para_decimal
    try:
        de = int(str(de).strip())
    except ValueError:
        raise ErroAluno(f"A base de origem '{de}' não é um número. Use 2, 8, 10 ou 16.") from None
    if isinstance(para, (list, tuple)):
        bs = [int(b) for b in para]
    else:
        try:
            bs = [int(b) for b in str(para).replace(";", ",").replace(" ", ",").split(",") if b.strip()]
        except ValueError:
            raise ErroAluno("Escreva as bases de destino como números separados por vírgula, por exemplo: 2, 16.") from None
    if not bs:
        raise ErroAluno("Diga para qual base converter (campo para), por exemplo: 2, 16.")
    for b in [de] + bs:
        if not 2 <= b <= 16:
            raise ErroAluno(f"A base {b} não serve: use bases de 2 a 16.")
    try:
        t = normalizar(numero, de)
    except ValueError as e:
        m = str(e)
        raise ErroAluno("No campo numero, " + m + ".") from None
    if t.startswith("-"):
        raise ErroAluno("Aqui o número não leva sinal: escreva só o valor (por exemplo, 45 em vez de -45). Os números "
                        "negativos em binário são assunto do notebook nb02_aritmetica (complemento de 2).")
    bs = [b for b in bs if b != de] or bs
    return t, de, bs, para_decimal(t, de).resultado


def painel_bases(numero, de, para, codigo="", titulo="", origem="", contexto="", lista=False, casas=8):
    from .numeros import (converter, para_decimal, de_decimal, agrupar, expandir, desenhar_divisoes,
                          desenhar_agrupamento, _fmt_frac)
    t, de, bs, valor = _ler(numero, de, para)
    resultados = {b: converter(t, de, b, casas).resultado for b in bs}
    dados = (f"o número {_v(t)} na base {de} ({_nb(de)}); escrever " + _pl(len(bs), "na base ", "nas bases ")
             + _lista([f"{b} ({_nb(b)})" for b in bs]) + ".")
    P = Painel(codigo, titulo, origem, contexto, dados)
    # 1. enunciado
    P.passo("O número e as bases", _fig_bits(t, de, f"({_v(t)}) na base {de}: cada caixinha tem um peso"),
            chave="enunciado", secao="", alt=f"O número {t} em caixinhas, com o peso de cada posição",
            feito=f"O número **{_v(t)}** está na base {de}: cada caixinha é um dígito, e embaixo está o **peso** da "
                  f"sua posição.",
            porque="Na **notação posicional**, o mesmo dígito vale mais quanto mais à esquerda ele está, como no "
                   "hodômetro.",
            repare="Vamos escrever o mesmo número " + _pl(len(bs), f"na base {bs[0]}.", "nas bases " + _lista(bs) + "."))
    if lista:
        P.passo("Tente antes de ver", None, chave="tente", narrar=False,
                feito="Este é um exercício da lista. Faça a conversão no papel antes de ver a resolução.",
                porque="Quem tenta antes de ver descobre o que já sabe e o que ainda falta.",
                repare="Para testar a sua resposta, use a célula **Confira a sua resposta**, logo abaixo. A resolução "
                       "aparece quando você tocar no botão.")
        P.travar_apos("tente")
    # pesos e soma (origem diferente de 10)
    if de != 10:
        pd = para_decimal(t, de)
        maior = max(pd.tabela, key=lambda l: Fraction(l[4]) if "≈" not in str(l[4]) else 0)
        P.passo("Notação posicional: o peso de cada dígito", _fig_bits(t, de, f"({_v(t)}) na base {de}"),
                chave="pesos", secao="2", alt="O número em caixinhas com os pesos",
                feito=f"Cada dígito foi escrito com o **peso** da sua posição: {de}^0 = 1 logo à esquerda da vírgula, "
                      f"{de}^1, {de}^2... para a esquerda.",
                porque=f"Na base {de}, cada posição vale {de} vezes a posição da direita.",
                repare=f"Quem mais contribui é o dígito {maior[0]} na posição {maior[2]}: vale {_v(maior[4])}.")
        cab = ["dígito", "valor", "posição", "peso", "dígito × peso"]
        lin = [[r[0], r[1], r[2], _v(r[3]), _v(r[4])] for r in pd.tabela]
        P.passo("Somar dígito × peso", None, chave="soma", secao="2",
                corpo_html=tabela_html(cab, lin, {i: "repare" for i, r in enumerate(pd.tabela) if r[0] != "0"},
                                       "Em laranja, as posições que contribuem (dígito diferente de 0)."),
                resultado=f"({_v(t)})₍{de}₎ = ({_v(_fmt_frac(valor))})₁₀",
                feito=f"Multiplicamos cada dígito pelo seu peso e somamos: {' + '.join(_v(r[4]) for r in pd.tabela)} "
                      f"= **{_v(_fmt_frac(valor))}**.",
                porque="O valor do número é a soma das contribuições de todas as posições.",
                repare="Dígito 0 não contribui: só as posições com dígito diferente de 0 entram na soma.")
    # cada base de destino
    for nb_, b in enumerate(bs):
        res = resultados[b]
        resumir = len(P.passos) >= TETO_PASSOS - 2 and nb_ >= 2
        if b == 10:
            continue          # o valor em decimal já saiu dos passos "pesos" e "soma"
        if resumir:
            P.passo(f"Para {_nb(b)}: o resultado", _fig_bits(res, b, f"({_v(res)}) na base {b}"),
                    chave=f"conferir_{b}", secao="6",
                    feito=f"Pelo mesmo método, ({_v(t)})₍{de}₎ = **({_v(res)})₍{b}₎**.",
                    porque="Os passos são os mesmos das bases acima; para vê-los, peça só esta base na célula ✏️.",
                    repare="Quanto maior a base, menos dígitos.")
            continue
        grupos = {de, b} <= {2, 8, 16} and 2 in (de, b)
        if grupos and de == 2:
            k = 3 if b == 8 else 4
            ag = agrupar(t, b)
            P.passo(f"Para {_nb(b)}: grupos de {k} bits", desenhar_agrupamento(t, b), chave=f"agrupar_{b}",
                    secao="5", alt=f"Os bits separados em grupos de {k}",
                    feito=f"Separamos os bits em grupos de {k} a partir da vírgula e trocamos cada grupo pelo seu dígito: "
                          f"**{_v(ag.resultado)}**.",
                    porque=f"{b} = 2^{k}: cada dígito {_nb(b)} vale exatamente {k} bits, então não é preciso dividir "
                           f"nada.",
                    repare="Os zeros acrescentados nas pontas não mudam o valor." + (" Os dígitos de 10 a 15 viram as "
                                                                                     "letras A a F." if b == 16 else ""))
        elif grupos and b == 2:
            k = 3 if de == 8 else 4
            ex = expandir(t, de)
            P.passo(f"Para binário: cada dígito vira {k} bits", desenhar_agrupamento(ex.resultado, de),
                    chave=f"expandir_{b}", secao="5", alt=f"Cada dígito virou {k} bits",
                    feito=f"Cada dígito virou os seus {k} bits: **{_v(ex.resultado)}**.",
                    porque=f"{de} = 2^{k}: cada dígito {_nb(de)} vale exatamente {k} bits.",
                    repare=f"Dentro do grupo os zeros à esquerda contam: 2 é {format(2, f'0{k}b')}, não 10.")
        else:
            via = "binário" if {de, b} <= {8, 16} else "decimal"
            if de != 10 or via == "binário":
                P.passo(f"Para {_nb(b)}: escolher o caminho", None, chave=f"caminho_{b}" if nb_ else "caminho",
                        secao="6",
                        feito=f"Não há atalho direto da base {de} para a base {b}: passamos pelo **{via}**.",
                        porque="Entre 2, 8 e 16 o caminho é por grupos de bits; entre outras bases, pelo decimal.",
                        repare="São duas conversões seguidas; cada uma tem o seu passo.")
            if via == "binário":
                ex = expandir(t, de)
                ag = agrupar(ex.resultado, b)
                k1, k2 = (3 if de == 8 else 4), (3 if b == 8 else 4)
                P.passo(f"Para {_nb(b)}: {k1} bits por dígito, depois grupos de {k2}",
                        [desenhar_agrupamento(ex.resultado, de), desenhar_agrupamento(ex.resultado, b)],
                        chave=f"agrupar_{b}", secao="5", alt="O binário agrupado das duas maneiras",
                        feito=f"({_v(t)})₍{de}₎ virou o binário {_v(ex.resultado)}, que regrupado dá **{_v(ag.resultado)}**.",
                        porque=f"Cada dígito {_nb(de)} vale {k1} bits; cada dígito {_nb(b)}, {k2} bits.",
                        repare="O binário do meio é o mesmo: só a forma de agrupar muda.")
            else:
                d = de_decimal(valor, b, casas)
                n_int = abs(valor.numerator) // valor.denominator
                temfrac = valor != n_int
                if not (n_int == 0 and temfrac):    # parte inteira 0: não há divisão a fazer
                    P.passo(f"Para {_nb(b)}: divisões sucessivas por {b}", desenhar_divisoes(d, "", "divisoes"),
                            chave=f"divisoes_{b}", secao="3", alt=f"A escada de divisões de {n_int} por {b}",
                            feito=f"Dividimos {n_int} por {b} até o quociente chegar a 0, anotando cada **resto**: "
                                  f"{_pl(len(d.tabela), 'uma divisão', f'{len(d.tabela)} divisões')}.",
                            porque=f"Cada **resto** é o que sobra depois de formar grupos de {b}: é o dígito daquela posição. "
                                   f"É o método das **divisões sucessivas**.",
                            repare="O **primeiro** resto é o dígito de **menor** peso: leia os restos de **baixo para cima**."
                                   + (" Restos de 10 a 15 viram as letras A a F." if b > 10 else ""))
                if temfrac:
                    ext = d.extra
                    nota = ("" if ext.get("exato") else f" A fração não termina na base {b}: paramos em {casas} casas, "
                            f"então o resultado é aproximado.")
                    P.passo(f"Para {_nb(b)}: multiplicações sucessivas", desenhar_divisoes(d, "", "multiplicacoes"),
                            chave=f"fracao_{b}", secao="4", alt="As multiplicações sucessivas da parte fracionária",
                            feito=f"Multiplicamos a parte fracionária por {b}; a parte inteira de cada produto é o próximo "
                                  f"dígito." + nota,
                            porque=f"Depois da vírgula os pesos são 1/{b}, 1/{b}², ...: multiplicar por {b} traz o "
                                   f"próximo dígito para a frente da vírgula. São as **multiplicações sucessivas**.",
                            repare="Aqui a leitura é de **cima para baixo**, ao contrário das divisões.")
                    P.passo(f"Para {_nb(b)}: juntar as partes", _fig_bits(res, b, f"({_v(res)}) na base {b}"),
                            chave=f"juntar_{b}", secao="4",
                            feito=f"Parte inteira e parte fracionária juntas: **{_v(res)}**.",
                            porque="A vírgula separa as duas partes também na base nova.",
                            repare="À direita da vírgula os pesos são frações da base.")
        # conferência (volta ao decimal)
        if not resumir:
            volta = para_decimal(res, b).resultado
            exato = volta == valor
            P.passo(f"Para {_nb(b)}: conferir voltando ao decimal", _fig_bits(res, b, f"({_v(res)}) na base {b}"),
                    chave=f"conferir_{b}", secao="2",
                    feito=f"Lemos {_v(res)} pela notação posicional e voltamos a {_v(_fmt_frac(volta))}.",
                    porque="Toda conversão tem de valer o mesmo número: a volta ao decimal confere a conta.",
                    repare=("Deu exatamente o número de partida." if exato else
                            "A fração foi cortada: a volta dá um valor próximo, não igual."))
    # final
    linhas = [(t, de, f"origem: ({_v(t)}) na base {de}")] + [(resultados[b], b, f"({_v(resultados[b])}) na base {b}")
                                                            for b in bs]
    res_txt = f"({_v(t)})₍{de}₎ = " + " = ".join(f"({_v(resultados[b])})₍{b}₎" for b in bs)
    P.passo("As roupas do número", _fig_varias(linhas), chave="final", secao="6", resultado=res_txt,
            alt="O número em cada base, em caixinhas",
            feito="O mesmo número, escrito em " + _lista([_nb(de)] + [_nb(b) for b in bs]) + ".",
            porque="Mudar de base é trocar a 'roupa' do número, não o seu valor.",
            repare=("Quanto maior a base, menos dígitos: 8 bits viram 2 dígitos hexadecimais." if 16 in [de] + bs
                    else "Quanto maior a base, menos dígitos para escrever o mesmo número."))
    b1 = next((b for b in bs if b != 10), bs[0])
    nd = len(resultados[b1].lstrip("-").split(".")[0])
    P.aposta(f"quantos dígitos terá a parte inteira na base {b1}?", ["1", "2", "3", "4", "5", "6", "7", "8 ou mais"],
             certo=str(nd) if nd < 8 else "8 ou mais", revela_em=P.indice("final"))
    return P, {"t": t, "de": de, "bs": bs, "resultados": resultados, "valor": valor}


def _tabela_secao(P):
    """SECAO_CHAVE com o sufixo da base que existe neste painel (divisoes -> divisoes_2)."""
    out = {}
    for n, base in SECAO_CHAVE.items():
        out[n] = next((p["chave"] for p in P.passos if p["chave"] == base or p["chave"].startswith(base + "_")), None)
    return {k: v for k, v in out.items() if v}


def objetivo_padrao(R):
    return (f"escrever ({_v(R['t'])})₍{R['de']}₎ " + _pl(len(R["bs"]), "na base ", "nas bases ") + _lista(R["bs"])
            + " e conferir voltando ao decimal.")


def _campos(R):
    return [("numero", _v(R["t"])), ("de", str(R["de"])), ("para", ", ".join(map(str, R["bs"])))]


def _exemplo_meu(exemplos):
    for e in exemplos or []:
        d = e.get("dados") or {}
        if "numero" in d:
            return {"numero": _v(d["numero"]), "de": d.get("de", 10),
                    "para": ", ".join(map(str, d.get("para", [2])))}
    return {"numero": "45,375", "de": 10, "para": "2, 16"}


def resolver_bases(exemplos, item, ia=True):
    ex = escolher(exemplos, item)
    if ex.get("meu"):
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos))
        return {"meu_pendente": True, "exemplos": exemplos}
    d = ex["dados"]
    P, R = painel_bases(d["numero"], d.get("de", 10), d.get("para", [2]), ex.get("codigo", ""), rotulo_sem_codigo(ex),
                        ex.get("origem", ""), ex.get("contexto", ""), lista=eh_lista(ex))
    P.enunciado, P.objetivo = ex.get("enunciado", ""), ex.get("objetivo") or objetivo_padrao(R)
    P.meu_campos = _campos(R)
    abrir(P, ex, _tabela_secao(P), ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": ex, "painel": P, "exemplos": exemplos}


def meu_bases(numero="", de="10", para="", ia=True, exemplos=None):
    if not str(numero or "").strip() or not str(para or "").strip():
        como_fazer_o_meu(CAMPOS_MEU, _exemplo_meu(exemplos),
                         motivo="Preencha pelo menos numero e para.")
        return None
    t, de_, bs, _valor = _ler(numero, de, para)
    P, R = painel_bases(numero, de, para, "✏️", "Seu problema", "os dados que você digitou",
                        f"Li o campo numero como {_v(t)} na base {de_} ({_nb(de_)}); vou escrever "
                        + _pl(len(bs), "na base ", "nas bases ") + _lista(bs) + ".")
    P.objetivo = objetivo_padrao(R)
    apresentar(P, 1, ia, TEMA, COTIDIANO)
    return {"R": R, "exemplo": {"id": "meu", "codigo": "", "rotulo": "Seu problema"}, "painel": P}


def conferir_bases(atual, resposta):
    from .cenario import caixa
    from .numeros import conferir_conversao
    if not atual or "R" not in atual:
        caixa("Primeiro escolha um item na caixa da célula «Resolução passo a passo» (ou resolva o seu problema na "
              "célula ✏️) e aperte ▶; depois confira aqui.", "info", "Como usar:")
        return None
    R = atual["R"]
    _cod = atual.get("exemplo", {}).get("codigo")
    qual = f"item {_cod}" if _cod else "seu problema"
    b = next((x for x in R["bs"] if x != 10), R["bs"][0])
    r = str(resposta or "").strip()
    if not r:
        caixa(f"Faça a conversão do {qual} no papel, digite o resultado na base {b} no campo minha_resposta "
              f"(por exemplo: 101101) e aperte ▶. Para outra base do item, escreva a base antes: "
              f"{R['bs'][-1]}: ... . O programa diz se está certa e, se não, qual dígito difere.", "info", "Como usar:")
        return None
    if ":" in r:
        pre, r = r.split(":", 1)
        try:
            b = int(pre.strip())
        except ValueError:
            raise ErroAluno("Antes dos dois-pontos vai a base (ex.: 16: 2D,6).") from None
    from .numeros import normalizar
    try:
        normalizar(r.strip(), b)
    except ValueError as e:
        outras = [x for x in R["bs"] if x != b]
        raise ErroAluno(f"Li a sua resposta como um número na base {b}, mas {e}."
                        + (f" Se ela é para a base {outras[0]}, escreva a base antes: {outras[0]}: {r.strip()}"
                           if outras else "")) from None
    caixa(f"Conferindo a sua resposta para o {qual}: ({_v(R['t'])})₍{R['de']}₎ na base {b}.", "info")
    return conferir_conversao(r.strip(), R["t"], R["de"], b)
