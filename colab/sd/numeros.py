"""Sistemas de numeração: conversão entre bases, passo a passo.

Toda função devolve um objeto `Conta` com o resultado, a lista de `passos`
(no formato do contrato: dicts com "acao", "antes", "depois", "porque") e,
quando faz sentido, uma `tabela` (lista de linhas) para mostrar a conta armada.

Toda conversão é conferida pelo próprio código (ida e volta) antes de ser
devolvida; se a conferência falhar, levanta AssertionError.

Exemplo:
    >>> from sd.numeros import converter
    >>> r = converter("45.375", 10, 2)
    >>> r.resultado
    '101101.011'
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

DIGITOS = "0123456789ABCDEF"
NOME_BASE = {2: "binário", 8: "octal", 10: "decimal", 16: "hexadecimal"}
BITS_POR_DIGITO = {8: 3, 16: 4}


@dataclass
class Conta:
    """Resultado de uma conta passo a passo."""
    resultado: object
    passos: list = field(default_factory=list)
    tabela: list = field(default_factory=list)      # linhas da conta armada
    cabecalho: list = field(default_factory=list)   # nomes das colunas da tabela
    extra: dict = field(default_factory=dict)

    def mostrar_tabela(self, titulo: str = ""):
        """Mostra a tabela da conta armada: HTML no notebook, texto alinhado no terminal."""
        if not self.tabela:
            return
        mostrar_tabela(self.tabela, self.cabecalho, titulo)

    def texto_tabela(self):
        if not self.tabela:
            return
        linhas = [list(map(str, self.cabecalho))] if self.cabecalho else []
        linhas += [[str(c) for c in l] for l in self.tabela]
        larg = [max(len(l[i]) for l in linhas if i < len(l)) for i in range(max(map(len, linhas)))]
        for k, l in enumerate(linhas):
            print("  ".join(c.rjust(larg[i]) for i, c in enumerate(l)))
            if k == 0 and self.cabecalho:
                print("  ".join("-" * w for w in larg))


def mostrar_tabela(linhas, cabecalho=None, titulo: str = ""):
    """Tabela em HTML (notebook) ou texto (terminal)."""
    linhas = [[("" if c is None else c) for c in l] for l in linhas]
    try:
        from .explica import _no_notebook, mostrar_html
        if _no_notebook():
            h = "<table style='border-collapse:collapse;font-family:monospace;font-size:14px'>"
            if titulo:
                h += f"<caption style='text-align:left;font-weight:bold;padding:4px'>{titulo}</caption>"
            if cabecalho:
                h += "<tr>" + "".join(f"<th style='border:1px solid #bbb;padding:3px 8px;background:#eef'>{c}</th>"
                                      for c in cabecalho) + "</tr>"
            for l in linhas:
                h += "<tr>" + "".join(f"<td style='border:1px solid #ddd;padding:3px 8px;text-align:center'>{c}</td>"
                                      for c in l) + "</tr>"
            mostrar_html(h + "</table>")
            return
    except ImportError:
        pass
    if titulo:
        print(titulo)
    tab = [list(map(str, cabecalho))] if cabecalho else []
    tab += [[str(c) for c in l] for l in linhas]
    larg = [max(len(l[i]) for l in tab if i < len(l)) for i in range(max(map(len, tab)))]
    for k, l in enumerate(tab):
        print("  ".join(c.rjust(larg[i]) for i, c in enumerate(l)))
        if k == 0 and cabecalho:
            print("  ".join("-" * w for w in larg))


class amigavel:
    """Bloco protegido para o aluno: nenhum erro cru do Python aparece.

        with amigavel():
            ...   # se os dados estiverem errados, aparece uma mensagem em português
    """
    def __init__(self, o_que: str = "os dados"):
        self.o_que = o_que

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, tb):
        if tipo is None:
            return False
        if issubclass(tipo, (KeyboardInterrupt, SystemExit)):
            return False
        if issubclass(tipo, (ValueError, KeyError, IndexError, TypeError)):
            msg = (f"Confira {self.o_que}: {valor}. Corrija o campo e rode a célula de novo."
                   if issubclass(tipo, ValueError) else
                   f"Confira {self.o_que}: algum campo está vazio ou num formato inesperado ({valor}). "
                   f"Compare com o exemplo já preenchido e rode de novo.")
        elif issubclass(tipo, AssertionError):
            msg = ("A conferência interna do programa não fechou para estes dados. Isso é um defeito do notebook, "
                   "não seu: anote os dados e avise o professor.")
        else:
            msg = (f"Algo inesperado aconteceu ({tipo.__name__}). Rode de novo as células de cima, em ordem; se "
                   f"continuar, anote os dados e avise o professor.")
        try:   # a mesma caixa do núcleo (sd.cenario), que a varredura do build reconhece como erro
            from .cenario import caixa
            caixa(msg, "erro", "Ops, não deu para continuar:")
        except Exception:
            print(f"Ops, não deu para continuar: {msg}")
        return True


def cenario(escolha: str, exemplos: list, meu: dict | None = None, notebook: str = "") -> dict:
    """Carrega o exemplo escolhido na caixa (registro _agent/exemplos) e mostra o contexto.
    'Meu problema' usa os campos do formulário `meu` (já preenchidos). Devolve os dados."""
    meu = dict(meu or {})
    try:   # o mecanismo do núcleo (mesma caixa e mesma validação dos notebooks do L1)
        from .cenario import escolher
        ctx = meu.pop("contexto", "")
        return dict(escolher(exemplos, escolha, meu, ctx)["dados"])
    except ImportError:
        pass
    exs = [e for e in exemplos if not notebook or e.get("notebook") in (None, notebook)]
    if escolha.startswith("Meu problema"):
        dados = dict(meu or {})
        ctx = dados.pop("contexto", "") or "O seu problema: mude os campos do formulário e rode de novo."
        rot = "Meu problema"
    else:
        e = next((e for e in exs if e["rotulo"] == escolha), exs[0] if exs else None)
        if e is None:
            raise ValueError("não há exemplos cadastrados para este notebook")
        dados, ctx, rot = dict(e["dados"]), e.get("contexto", ""), e["rotulo"]
        secao = e.get("secao")
        if secao:
            ctx += f"\n\n*Na aula, este exemplo é trabalhado na seção \"{secao}\" deste notebook.*"
    try:
        from .explica import mostrar_md
        mostrar_md(f"### {rot}\n\n{ctx}\n\n**Dados carregados:** " +
                   ", ".join(f"`{k}` = `{v}`" for k, v in dados.items()))
    except ImportError:
        print(rot, ctx, dados)
    return dados


def _passo(acao, antes, depois, porque, regra=None, notar=None, **extra):
    """Um passo no formato do contrato de sd.explica. `regra` (o nome usado na aula)
    e `notar` (o que o aluno deve observar) entram no texto do "porquê"."""
    txt = porque
    if regra:
        txt = f"[{regra}] {txt}"
    if notar:
        txt = f"{txt} Note: {notar}"
    d = {"acao": acao, "antes": str(antes), "depois": str(depois), "porque": txt}
    if regra:
        d["regra"] = regra
    if notar:
        d["notar"] = notar
    d.update(extra)
    return d


def nome_base(base: int) -> str:
    return NOME_BASE.get(base, f"base {base}")


# ----------------------------------------------------------------- validação
def normalizar(texto, base: int) -> str:
    """Limpa e valida um número escrito na base dada. Aceita '_' e espaços como
    separadores visuais, prefixos 0b/0o/0x e vírgula como separador decimal."""
    if not 2 <= base <= 16:
        raise ValueError("a base tem de estar entre 2 e 16")
    t = str(texto).strip().upper().replace("_", "").replace(" ", "").replace(",", ".")
    for pref, b in (("0B", 2), ("0O", 8), ("0X", 16)):
        if t.startswith(pref) and base == b:
            t = t[2:]
    neg = t.startswith("-")
    if neg:
        t = t[1:]
    if t.count(".") > 1 or t in ("", "."):
        raise ValueError(f"'{texto}' não é um número válido")
    validos = DIGITOS[:base]
    for c in t:
        if c != "." and c not in validos:
            raise ValueError(
                f"o dígito '{c}' não existe na base {base} (dígitos válidos: {', '.join(validos)})")
    if t.startswith("."):
        t = "0" + t
    if t.endswith("."):
        t = t[:-1]
    return ("-" if neg else "") + t


def _fmt_frac(v: Fraction) -> str:
    """Escreve uma fração em decimal exato quando possível (denominador 2^a 5^b)."""
    if v.denominator == 1:
        return str(v.numerator)
    d = v.denominator
    a = b = 0
    while d % 2 == 0:
        d //= 2; a += 1
    while d % 5 == 0:
        d //= 5; b += 1
    if d == 1:
        casas = max(a, b)
        inteiro = abs(v.numerator) * 10 ** casas // v.denominator
        s = str(inteiro).rjust(casas + 1, "0")
        s = s[:-casas] + "." + s[-casas:]
        return ("-" if v < 0 else "") + s.rstrip("0").rstrip(".")
    return f"{float(v):.10g} (≈)"


# ------------------------------------------------------- base b para decimal
def para_decimal(texto, base: int) -> Conta:
    """Converte da base `base` para decimal pela soma de pesos (notação posicional).

    Cada dígito é multiplicado pelo peso da sua posição: base^posição, com a
    posição 0 logo à esquerda da vírgula e posições negativas à direita.
    O resultado é uma Fraction (exata)."""
    t = normalizar(texto, base)
    neg = t.startswith("-")
    t = t.lstrip("-")
    inteira, _, frac = t.partition(".")
    termos, tabela, total = [], [], Fraction(0)
    for i, c in enumerate(inteira):
        pos = len(inteira) - 1 - i
        v = DIGITOS.index(c)
        peso = Fraction(base) ** pos
        total += v * peso
        termos.append(f"{v}×{base}^{pos}")
        tabela.append([c, v, f"{base}^{pos}", _fmt_frac(peso), _fmt_frac(v * peso)])
    for i, c in enumerate(frac):
        pos = -(i + 1)
        v = DIGITOS.index(c)
        peso = Fraction(1, base ** (i + 1))
        total += v * peso
        termos.append(f"{v}×{base}^{pos}")
        tabela.append([c, v, f"{base}^{pos}", _fmt_frac(peso), _fmt_frac(v * peso)])
    if neg:
        total = -total
    passos = [
        _passo("Escrever o número como soma de pesos", f"({t}) na base {base}",
               " + ".join(termos),
               f"Na notação posicional, cada posição vale uma potência da base {base}: "
               f"a posição 0 fica logo à esquerda da vírgula; à direita as potências são negativas.",
               regra="notação posicional"),
        _passo("Somar os produtos dígito × peso", " + ".join(r[4] for r in tabela),
               _fmt_frac(total),
               "O valor do número é a soma das contribuições de todas as posições.",
               notar="dígito 0 não contribui; só as posições com dígito diferente de 0 somam."),
    ]
    # conferência independente: int() do Python para a parte inteira
    if inteira:
        assert int(inteira, base) == (abs(total).numerator // abs(total).denominator)
    return Conta(total, passos, tabela, ["dígito", "valor", "posição", "peso", "dígito×peso"],
                 {"texto": t, "base": base, "negativo": neg})


# ------------------------------------------------------- decimal para base b
def _divisoes(n: int, base: int):
    linhas = []
    if n == 0:
        return [[0, base, 0, 0]], "0"
    while n > 0:
        q, r = divmod(n, base)
        linhas.append([n, base, q, DIGITOS[r]])
        n = q
    return linhas, "".join(r[3] for r in reversed(linhas))


def _multiplicacoes(f: Fraction, base: int, casas: int):
    linhas, digs, vistos, periodo_ini = [], [], {}, None
    while f != 0 and len(digs) < casas:
        if f in vistos:
            if periodo_ini is None:
                periodo_ini = vistos[f]
        else:
            vistos[f] = len(digs)
        p = f * base
        d = p.numerator // p.denominator
        linhas.append([_fmt_frac(f), base, _fmt_frac(p), DIGITOS[d]])
        digs.append(DIGITOS[d])
        f = p - d
    if periodo_ini is None and f != 0 and f in vistos:
        periodo_ini = vistos[f]
    exato = f == 0
    return linhas, "".join(digs), exato, periodo_ini


def de_decimal(valor, base: int, casas: int = 8) -> Conta:
    """Converte um número decimal para a base `base`.

    Parte inteira: divisões sucessivas pela base; os restos, lidos de baixo
    para cima, são os dígitos. Parte fracionária: multiplicações sucessivas pela
    base; as partes inteiras dos produtos, lidas de cima para baixo, são os dígitos.
    `casas` limita a parte fracionária (nem toda fração decimal termina na base nova)."""
    if isinstance(valor, Fraction):
        v = valor
    else:
        v = Fraction(normalizar(valor, 10))
    neg = v < 0
    v = abs(v)
    n = v.numerator // v.denominator
    f = v - n
    lin_d, s_int = _divisoes(n, base)
    passos = [_passo(
        "Parte inteira: divisões sucessivas", n, s_int,
        f"Dividimos {n} por {base} repetidamente, anotando o resto de cada divisão, até o "
        f"quociente chegar a 0. Os restos lidos de baixo para cima (o último resto é o dígito "
        f"mais significativo) formam o número na base {base}.",
        regra="divisões sucessivas",
        notar="o PRIMEIRO resto é o dígito de MENOR peso; por isso a leitura é de baixo para cima.",
        tabela=lin_d)]
    s = s_int
    lin_m, exato, periodo = [], True, None
    if f:
        lin_m, s_frac, exato, periodo = _multiplicacoes(f, base, casas)
        nota = ""
        if not exato:
            nota = (f" A fração não termina na base {base}" +
                    (f" (é periódica: os dígitos se repetem a partir da casa {periodo + 1})"
                     if periodo is not None else "") +
                    f"; paramos em {len(s_frac)} casas, então o resultado é aproximado.")
        passos.append(_passo(
            "Parte fracionária: multiplicações sucessivas", _fmt_frac(f), "0." + s_frac,
            f"Multiplicamos a fração por {base}; a parte inteira do produto é o próximo dígito "
            f"(lido de cima para baixo) e continuamos só com a parte fracionária, até ela zerar." + nota,
            regra="multiplicações sucessivas",
            notar="aqui a leitura é de CIMA para baixo, ao contrário das divisões.",
            tabela=lin_m))
        s = s_int + "." + s_frac
    if neg:
        s = "-" + s
    passos.append(_passo("Juntar as partes", f"({_fmt_frac(Fraction(-1 if neg else 1) * v)})₁₀",
                         f"({s})₍{base}₎", "A vírgula separa a parte inteira da fracionária "
                         "também na base nova."))
    # conferência: volta para decimal
    volta = para_decimal(s, base).resultado
    if exato:
        assert volta == (-v if neg else v), "conferência falhou"
    else:
        assert abs(abs(volta) - v) < Fraction(1, base ** len(lin_m)), "conferência falhou"
    return Conta(s, passos, lin_d, ["dividendo", "÷", "quociente", "resto"],
                 {"multiplicacoes": lin_m, "exato": exato, "periodo": periodo})


# ------------------------------------------------- agrupamento 2 <-> 8 / 16
def agrupar(bits: str, base: int) -> Conta:
    """Binário para octal (grupos de 3) ou hexadecimal (grupos de 4).

    Os grupos são formados a partir da vírgula: para a esquerda na parte
    inteira e para a direita na parte fracionária, completando com zeros."""
    k = BITS_POR_DIGITO[base]
    t = normalizar(bits, 2)
    neg = t.startswith("-")
    t = t.lstrip("-")
    inteira, _, frac = t.partition(".")
    pi = inteira.rjust(-(-len(inteira) // k) * k, "0")
    pf = frac.ljust(-(-len(frac) // k) * k, "0") if frac else ""
    gi = [pi[i:i + k] for i in range(0, len(pi), k)]
    gf = [pf[i:i + k] for i in range(0, len(pf), k)]
    tabela = [[g, DIGITOS[int(g, 2)]] for g in gi]
    if gf:
        tabela.append([".", "."])
        tabela += [[g, DIGITOS[int(g, 2)]] for g in gf]
    di = "".join(DIGITOS[int(g, 2)] for g in gi).lstrip("0") or "0"
    df = "".join(DIGITOS[int(g, 2)] for g in gf).rstrip("0")
    s = di + ("." + df if df else "")
    if neg:
        s = "-" + s
    passos = [
        _passo(f"Separar os bits em grupos de {k} a partir da vírgula", t,
               " ".join(gi) + (" . " + " ".join(gf) if gf else ""),
               f"Como {base} = 2^{k}, cada dígito {nome_base(base)} corresponde a exatamente {k} bits. "
               f"Completamos com zeros à esquerda da parte inteira e à direita da fracionária "
               f"(zeros nessas pontas não mudam o valor).", regra="agrupamento de bits"),
        _passo(f"Trocar cada grupo pelo dígito {nome_base(base)}",
               " ".join(gi) + (" . " + " ".join(gf) if gf else ""), s,
               f"Cada grupo de {k} bits vale de 0 a {base - 1}, que é um único dígito na base {base}.",
               notar="nenhuma divisão foi necessária: é só uma tabela de consulta."),
    ]
    assert para_decimal(s, base).resultado == para_decimal(t if not neg else "-" + t, 2).resultado
    return Conta(s, passos, tabela, ["grupo", "dígito"])


def expandir(texto, base: int) -> Conta:
    """Octal (3 bits por dígito) ou hexadecimal (4 bits por dígito) para binário."""
    k = BITS_POR_DIGITO[base]
    t = normalizar(texto, base)
    neg = t.startswith("-")
    t = t.lstrip("-")
    inteira, _, frac = t.partition(".")
    tabela = [[c, format(DIGITOS.index(c), f"0{k}b")] for c in inteira]
    if frac:
        tabela.append([".", "."])
        tabela += [[c, format(DIGITOS.index(c), f"0{k}b")] for c in frac]
    bi = "".join(format(DIGITOS.index(c), f"0{k}b") for c in inteira).lstrip("0") or "0"
    bf = "".join(format(DIGITOS.index(c), f"0{k}b") for c in frac).rstrip("0")
    s = bi + ("." + bf if bf else "")
    if neg:
        s = "-" + s
    passos = [
        _passo(f"Trocar cada dígito {nome_base(base)} pelos seus {k} bits", t,
               " ".join(r[1] for r in tabela),
               f"Como {base} = 2^{k}, cada dígito vira exatamente {k} bits (com zeros à esquerda "
               f"dentro do grupo, para manter as posições).", regra="agrupamento de bits"),
        _passo("Remover zeros sem valor nas pontas", " ".join(r[1] for r in tabela), s,
               "Zeros à esquerda da parte inteira e à direita da parte fracionária não mudam o valor."),
    ]
    assert para_decimal(s, 2).resultado == para_decimal(("-" if neg else "") + t, base).resultado
    return Conta(s, passos, tabela, ["dígito", "bits"])


# --------------------------------------------------------- conversão geral
def converter(texto, base_origem: int, base_destino: int, casas: int = 8) -> Conta:
    """Converte `texto` da base de origem para a de destino, escolhendo o caminho
    mais curto: agrupamento entre 2, 8 e 16; senão, passando pelo decimal.

    O objeto devolvido tem `resultado` (str), `passos` e `extra["etapas"]`
    (as Contas intermediárias, cada uma com sua tabela)."""
    t = normalizar(texto, base_origem)
    bo, bd = base_origem, base_destino
    etapas = []
    if bo == bd:
        c = Conta(t, [_passo("Nada a converter", t, t, "As bases de origem e destino são iguais.")])
        etapas = [c]
    elif bo == 2 and bd in (8, 16):
        etapas = [agrupar(t, bd)]
    elif bo in (8, 16) and bd == 2:
        etapas = [expandir(t, bo)]
    elif bo in (8, 16) and bd in (8, 16):
        e1 = expandir(t, bo)
        etapas = [e1, agrupar(e1.resultado, bd)]
    elif bo == 10:
        etapas = [de_decimal(t, bd, casas)]
    elif bd == 10:
        e = para_decimal(t, bo)
        e.resultado = _fmt_frac(e.resultado)
        etapas = [e]
    else:
        e1 = para_decimal(t, bo)
        etapas = [e1, de_decimal(e1.resultado, bd, casas)]
        e1 = Conta(_fmt_frac(e1.resultado), e1.passos, e1.tabela, e1.cabecalho)
        etapas[0] = e1
    passos = []
    if len(etapas) == 2:
        meio = "binário" if bo in (8, 16) and bd in (8, 16) else "decimal"
        passos.append(_passo("Escolher o caminho", f"base {bo}", f"base {bd}",
                             f"Não há atalho direto entre a base {bo} e a base {bd}; passamos pelo {meio}."))
    elif {bo, bd} <= {2, 8, 16} and bo != bd:
        passos.append(_passo("Escolher o caminho", f"base {bo}", f"base {bd}",
                             "8 e 16 são potências de 2, então a conversão é direta, por grupos de bits, "
                             "sem fazer nenhuma divisão."))
    for e in etapas:
        passos += e.passos
    res = etapas[-1].resultado
    return Conta(res, passos, etapas[-1].tabela, etapas[-1].cabecalho, {"etapas": etapas})


# ------------------------------------------------- "Confira a sua resposta"
class _Conf:
    def __init__(self, certo, mensagem):
        self.certo, self.mensagem, self.linhas_erradas = bool(certo), mensagem, []

    def __bool__(self):
        return self.certo

    def __repr__(self):
        return ("CERTO: " if self.certo else "AINDA NÃO: ") + self.mensagem


def veredito(certo: bool, mensagem: str, mostrar: bool = True):
    """Monta e mostra o veredito no mesmo padrão visual do núcleo (sd.tabela.conferir)."""
    try:
        from .tabela import Conferencia
        c = Conferencia(certo, mensagem)
    except Exception:   # núcleo ausente: objeto equivalente
        c = _Conf(certo, mensagem)
    if mostrar:
        titulo = "✔ Certo" if certo else "✘ Ainda não"
        try:
            from .explica import mostrar_html
            cor = "#0a7a2f" if certo else "#b00020"
            mostrar_html(f"<div style='border-left:5px solid {cor};padding:6px 10px;background:#fafafa'>"
                         f"<b style='color:{cor}'>{titulo}.</b> {mensagem}</div>", f"{titulo}. {mensagem}")
        except Exception:
            print(f"{titulo}. {mensagem}")
    return c


def resposta_vazia(resposta, mostrar: bool = True) -> bool:
    """True (e um lembrete gentil) se o aluno ainda não digitou a resposta."""
    vazio = resposta is None or (isinstance(resposta, str) and not resposta.strip()) or resposta == []
    if vazio and mostrar:
        msg = "Digite a SUA resposta no campo do formulário e rode esta célula de novo."
        try:
            from .explica import mostrar_html
            mostrar_html(f"<div style='border-left:5px solid #1f4e79;padding:6px 10px;background:#f2f6fb'>"
                         f"<b>✎</b> {msg}</div>", f"✎ {msg}")
        except Exception:
            print(f"✎ {msg}")
    return vazio


def conferir_bits(resposta, gabarito, rotulo: str = "o resultado", mostrar: bool = True, dica: str = ""):
    """Compara duas strings de bits (ou dígitos) alinhadas pela direita e diz em
    quais posições (pesos 2^k) a resposta difere."""
    if resposta_vazia(resposta, mostrar):
        return None
    r = str(resposta).replace(" ", "").replace("_", "").upper()
    g = str(gabarito).replace(" ", "").replace("_", "").upper()
    if r == g:
        return veredito(True, f"A sua resposta ({rotulo}) {g} está correta.", mostrar)
    n = max(len(r), len(g))
    rr, gg = r.rjust(n, "·"), g.rjust(n, "·")
    dif = [n - 1 - i for i in range(n) if rr[i] != gg[i]]
    if len(r) != len(g):
        msg = (f"A sua resposta tem {len(r)} posições, mas o correto ({rotulo}) tem {len(g)}: {g}. "
               f"Confira se faltou ou sobrou algum bit (zeros à esquerda contam quando o número de bits é fixo).")
    else:
        pos = ", ".join(f"peso 2^{k}" for k in dif[:6])
        msg = (f"A sua resposta {r} e o correto ({rotulo}), {g}, diferem em "
               + ("1 posição" if len(dif) == 1 else f"{len(dif)} posições") + f": {pos}. "
               + ("Refaça o passo dessa coluna." if len(dif) == 1 else "Refaça o passo dessas colunas."))
    if dica:
        msg += " " + dica
    c = veredito(False, msg, mostrar)
    if mostrar and len(r) == len(g) and len(g) <= 40:
        try:
            desenhar_grade([list(r), list(g)], [f"2^{n - 1 - i}" for i in range(n)],
                           "A sua resposta (1ª linha) × a certa (2ª linha)",
                           erro=[(0, n - 1 - k) for k in dif] + [(1, n - 1 - k) for k in dif])
            mostrar_figura()
        except Exception:
            pass
    return c


def _virg(t) -> str:
    """Número mostrado ao aluno: vírgula decimal, como nos slides."""
    return str(t).replace(".", ",")


def conferir_conversao(resposta, texto, base_origem: int, base_destino: int, casas: int = 8, mostrar: bool = True):
    """O aluno digita a conversão que fez; o notebook diz se está certa e, se não,
    em qual dígito (com o seu peso) ela difere, e reconhece erros clássicos."""
    if resposta_vazia(resposta, mostrar):
        return None
    g = converter(texto, base_origem, base_destino, casas).resultado
    try:
        r = normalizar(resposta, base_destino)
    except ValueError as e:
        return veredito(False, f"Não consegui ler a sua resposta: {e}.", mostrar)
    if r == g:
        return veredito(True, f"({_virg(texto)})₍{base_origem}₎ = ({_virg(g)})₍{base_destino}₎.", mostrar)
    gi, _, gf = g.lstrip("-").partition(".")
    ri, _, rf = r.lstrip("-").partition(".")
    gi, ri = gi.lstrip("0") or "0", ri.lstrip("0") or "0"
    if (gi, gf) == (ri, rf.rstrip("0")):
        return veredito(True, f"({_virg(texto)})₍{base_origem}₎ = ({_virg(g)})₍{base_destino}₎ (zeros nas pontas não "
                              f"mudam o valor).", mostrar)
    msgs = []
    if ri == gi[::-1] and gi != ri:
        msgs.append("A parte inteira está ao contrário: os restos das divisões sucessivas são lidos de BAIXO "
                    "para CIMA (o primeiro resto é o dígito de menor peso e fica na ponta direita).")
    else:
        n = max(len(ri), len(gi))
        a, b = ri.rjust(n, "0"), gi.rjust(n, "0")
        dif = [n - 1 - i for i in range(n) if a[i] != b[i]]
        if dif:
            msgs.append("Parte inteira: difere " + ("no dígito" if len(dif) == 1 else "nos dígitos") + " de peso "
                        + ", ".join(f"{base_destino}^{k}" for k in dif[:6]) + ".")
    if rf != gf:
        n = max(len(rf), len(gf))
        a, b = rf.ljust(n, "0"), gf.ljust(n, "0")
        dif = [-(i + 1) for i in range(n) if a[i] != b[i]]
        if dif:
            msgs.append("Parte fracionária: difere " + ("no dígito" if len(dif) == 1 else "nos dígitos") + " de peso " +
                        ", ".join(f"{base_destino}^{k}" for k in dif[:6]) +
                        " (lembre: nas multiplicações sucessivas a leitura é de cima para baixo).")
    try:
        vr = para_decimal(r, base_destino).resultado
        msgs.append(f"A sua resposta vale {_virg(_fmt_frac(vr))} em decimal; o número dado vale "
                    f"{_virg(_fmt_frac(para_decimal(texto, base_origem).resultado))}.")
    except Exception:
        pass
    c = veredito(False, f"A sua resposta {_virg(r)} não confere; o correto é {_virg(g)}. " + " ".join(msgs), mostrar)
    if mostrar:
        try:
            plt = _plt()
            fig, axs = plt.subplots(2, 1, figsize=(min(16, 1.0 * max(len(r), len(g)) + 1.5), 3.6))
            pr = {p for p in range(-8, 40)}
            def _digs(x):
                xi, _, xf = x.lstrip("-").partition(".")
                return {len(xi) - 1 - i: ch for i, ch in enumerate(xi)} | {-(i + 1): ch for i, ch in enumerate(xf)}
            dr, dg = _digs(r), _digs(g)
            difs = [p for p in pr if dr.get(p, "0") != dg.get(p, "0")]
            desenhar_bits(r, base_destino, "A sua resposta (contorno laranja = dígito diferente)", difs, ax=axs[0])
            desenhar_bits(g, base_destino, "A resposta certa", difs, ax=axs[1])
            fig.tight_layout()
            mostrar_figura(fig)
        except Exception:
            pass
    return c


# ================================================================ visual (L2)
# Paleta semântica única (a mesma cor significa a mesma coisa em todo o material).
# Se o núcleo exportar sd.desenho.PALETA (dict com "um", "zero", "mudou", "erro"), ela é usada.
PALETA = {"um": "#2ca02c", "zero": "#d9d9d9", "mudou": "#ff7f0e", "erro": "#d62728", "texto": "#222222",
          "neutro": "#ffffff", "cabecalho": "#e8eef8", "fundo_mudou": "#fff1e0"}
try:   # pragma: no cover
    from .desenho import PALETA as _P   # noqa
    PALETA.update({k: v for k, v in _P.items() if k in PALETA})
except Exception:
    pass


def _plt():
    import matplotlib.pyplot as plt
    return plt


def mostrar_figura(fig=None):
    """Mostra a figura no notebook (ou não faz nada no terminal) e libera a memória."""
    plt = _plt()
    try:
        from IPython import get_ipython
        if get_ipython() is not None:
            plt.show()
            return
    except Exception:
        pass
    plt.close(fig or "all")


def desenhar_grade(linhas, cabecalho=None, titulo="", destaque=(), destaque_linhas=(), destaque_colunas=(),
                   linhas_vai_um=(), erro=(), largura_celula=0.62, ax=None, legenda=True):
    """Tabela desenhada: '1' em verde, '0' em cinza, outras células em branco.
    destaque = células (i, j) contornadas em laranja (o que mudou); erro = células (i, j) com contorno laranja tracejado e ✗;
    linhas_vai_um = linhas cujos 1s aparecem como números laranja pequenos (vai-um/empresta-um)."""
    plt = _plt()
    from matplotlib.patches import Rectangle
    L = [[("" if c is None else str(c)) for c in l] for l in linhas]
    nc = max(len(l) for l in L + ([list(cabecalho)] if cabecalho else []))
    nl = len(L) + (1 if cabecalho else 0)
    larg = [max([len(str(cabecalho[j])) if cabecalho and j < len(cabecalho) else 1] +
                [len(l[j]) for l in L if j < len(l)]) for j in range(nc)]
    ws = [max(largura_celula, 0.13 * w + 0.25) for w in larg]
    xs = [sum(ws[:j]) for j in range(nc)]
    W, H = sum(ws), nl * 0.5
    if ax is None:
        _, ax = plt.subplots(figsize=(min(16, W + 0.6), H + (0.55 if titulo else 0.2) + (0.35 if legenda else 0)))
    y0 = H
    if cabecalho:
        for j, c in enumerate(cabecalho):
            ax.add_patch(Rectangle((xs[j], H - 0.5), ws[j], 0.5, fc=PALETA["cabecalho"], ec="#999999", lw=0.6))
            ax.text(xs[j] + ws[j] / 2, H - 0.25, str(c), ha="center", va="center", fontsize=9, fontweight="bold")
        y0 = H - 0.5
    D, E = set(map(tuple, destaque)), set(map(tuple, erro))
    for i, l in enumerate(L):
        y = y0 - 0.5 * (i + 1)
        for j in range(nc):
            v = l[j] if j < len(l) else ""
            vai = i in linhas_vai_um
            if vai:
                fc, cor_txt, peso = PALETA["neutro"], PALETA["mudou"], "bold"
            elif v == "1":
                fc, cor_txt, peso = PALETA["um"], "white", "bold"
            elif v == "0":
                fc, cor_txt, peso = PALETA["zero"], PALETA["texto"], "normal"
            else:
                fc, cor_txt, peso = PALETA["neutro"], PALETA["texto"], "normal"
            if i in destaque_linhas or j in destaque_colunas:
                if v not in ("0", "1") or vai:
                    fc = PALETA["fundo_mudou"]
            ax.add_patch(Rectangle((xs[j], y), ws[j], 0.5, fc=fc, ec="#bbbbbb", lw=0.5))
            if (i, j) in D:
                ax.add_patch(Rectangle((xs[j] + 0.03, y + 0.03), ws[j] - 0.06, 0.44, fc="none",
                                       ec=PALETA["mudou"], lw=2.4))
            if (i, j) in E:   # erro: contorno laranja TRACEJADO e um ✗ (não depende de verde × vermelho)
                ax.add_patch(Rectangle((xs[j] + 0.03, y + 0.03), ws[j] - 0.06, 0.44, fc="none",
                                       ec=PALETA["mudou"], lw=3.0, ls=(0, (3, 2))))
                ax.text(xs[j] + ws[j] - 0.06, y + 0.42, "✗", ha="right", va="top", fontsize=8,
                        color="#8a3d00", fontweight="bold")
            if vai and v in ("0",):
                v = ""
            ax.text(xs[j] + ws[j] / 2, y + 0.25, v, ha="center", va="center", fontsize=10 if not vai else 9,
                    color=cor_txt, fontweight=peso, family="monospace")
        if i in destaque_linhas:
            ax.add_patch(Rectangle((0, y), W, 0.5, fc="none", ec=PALETA["mudou"], lw=2.2))
    for j in destaque_colunas:
        ax.add_patch(Rectangle((xs[j], y0 - 0.5 * len(L)), ws[j], 0.5 * len(L), fc="none", ec=PALETA["mudou"], lw=2.2))
    ax.set_xlim(-0.05, W + 0.05)
    ax.set_ylim(-0.05 - (0.35 if legenda else 0), H + 0.05)
    ax.set_aspect("equal")
    ax.axis("off")
    if legenda:
        txt = "verde = 1   cinza = 0" + ("   laranja = o que mudou / vai-um" if (D or destaque_linhas or
                                                                          destaque_colunas or linhas_vai_um) else "")
        if E:
            txt += "   tracejado laranja com ✗ = onde está o erro"
        ax.text(0, -0.2, txt, fontsize=8, color="#555555", va="center")
    if titulo:
        ax.set_title(titulo, fontsize=11, loc="left")
    return ax


def desenhar_bits(numero, base: int = 2, titulo: str = "", destaque=(), ax=None):
    """O número em caixinhas, uma por dígito, com o peso de cada posição embaixo
    (base^k e o valor do peso). Em binário, 1 = verde e 0 = cinza."""
    plt = _plt()
    from matplotlib.patches import Rectangle
    t = normalizar(numero, base).lstrip("-")
    inteira, _, frac = t.partition(".")
    pos = [(c, len(inteira) - 1 - i) for i, c in enumerate(inteira)] + [(c, -(i + 1)) for i, c in enumerate(frac)]
    n = len(pos) + (0.4 if frac else 0)
    if ax is None:
        _, ax = plt.subplots(figsize=(min(16, 0.95 * n + 0.8), 1.9))
    x = 0
    for k, (c, p) in enumerate(pos):
        if p == -1:
            ax.text(x + 0.1, 0.05, ",", fontsize=20, ha="center", va="bottom")
            x += 0.4
        if base == 2:
            fc, tc = (PALETA["um"], "white") if c == "1" else (PALETA["zero"], PALETA["texto"])
        else:
            fc, tc = "#eef4fb", PALETA["texto"]
        ax.add_patch(Rectangle((x, 0), 0.85, 0.85, fc=fc, ec="#666666", lw=0.8))
        if p in destaque or k in destaque:
            ax.add_patch(Rectangle((x - 0.04, -0.04), 0.93, 0.93, fc="none", ec=PALETA["mudou"], lw=2.5))
        ax.text(x + 0.425, 0.425, c, ha="center", va="center", fontsize=15, color=tc, fontweight="bold",
                family="monospace")
        ax.text(x + 0.425, -0.22, f"{base}^{p}", ha="center", va="center", fontsize=8, color="#444444")
        ax.text(x + 0.425, -0.5, _fmt_frac(Fraction(base) ** p), ha="center", va="center", fontsize=8,
                color="#1f4e79")
        x += 1
    ax.text(-0.1, -0.22, "posição", ha="right", va="center", fontsize=8, color="#444444")
    ax.text(-0.1, -0.5, "peso", ha="right", va="center", fontsize=8, color="#1f4e79")
    ax.set_xlim(-1.1, x + 0.1)
    ax.set_ylim(-0.75, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")
    if titulo:
        ax.set_title(titulo, fontsize=11, loc="left")
    return ax


def desenhar_divisoes(conta: Conta, titulo: str = "", parte: str = "ambas"):
    """Divisões sucessivas desenhadas (restos em laranja, seta de baixo para cima) e,
    se houver, as multiplicações sucessivas (dígitos em laranja, seta de cima para baixo)."""
    plt = _plt()
    from matplotlib.patches import FancyArrowPatch, Rectangle
    div = conta.tabela if conta.cabecalho and conta.cabecalho[0] == "dividendo" else []
    mul = conta.extra.get("multiplicacoes", [])
    if mul and div == [[0, div[0][1], 0, 0]] if div else False:
        div = []          # só parte fracionária: não desenha "0 ÷ b"
    if parte == "divisoes":
        mul = []
    elif parte == "multiplicacoes":
        div = []
    paineis = [p for p in (div, mul) if p]
    fig, axs = plt.subplots(1, len(paineis), figsize=(5.2 * len(paineis), 0.55 * max(len(p) for p in paineis) + 1.4))
    axs = axs if len(paineis) > 1 else [axs]
    for ax, p in zip(axs, paineis):
        eh_div = p is div
        n = len(p)
        for i, row in enumerate(p):
            y = n - i
            if eh_div:
                txt = f"{row[0]} ÷ {row[1]} = {row[2]}   resto"
            else:
                txt = f"{row[0]} × {row[1]} = {row[2]}   dígito"
            ax.text(0, y, txt, ha="left", va="center", fontsize=11, family="monospace")
            ax.add_patch(Rectangle((5.0, y - 0.32), 0.64, 0.64, fc=PALETA["fundo_mudou"], ec=PALETA["mudou"], lw=2))
            ax.text(5.32, y, str(row[3]), ha="center", va="center", fontsize=13, fontweight="bold",
                    color=PALETA["mudou"])
        a, b = ((5.95, 0.6), (5.95, n + 0.4)) if eh_div else ((5.95, n + 0.4), (5.95, 0.6))
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, color=PALETA["mudou"], lw=2.2))
        ax.text(6.15, (n + 1) / 2, "leia de\nBAIXO para\nCIMA" if eh_div else "leia de\nCIMA para\nBAIXO",
                ha="left", va="center", fontsize=9, color=PALETA["mudou"], fontweight="bold")
        res = "".join(str(r[3]) for r in (reversed(p) if eh_div else p))
        ax.text(0, -0.1, ("parte inteira: " if eh_div else "parte fracionária: 0,") + res, ha="left", va="center",
                fontsize=12, fontweight="bold", color="#1f4e79")
        ax.set_xlim(-0.2, 7.6)
        ax.set_ylim(-0.6, n + 0.8)
        ax.axis("off")
        ax.set_title("Divisões sucessivas" if eh_div else "Multiplicações sucessivas", fontsize=11, loc="left")
    if titulo:
        fig.suptitle(titulo, fontsize=12, x=0.02, ha="left")
    fig.tight_layout()
    return fig


def desenhar_agrupamento(bits, base: int, titulo: str = ""):
    """Bits separados em grupos de 3 (octal) ou 4 (hexadecimal), cada grupo numa cor,
    com o dígito correspondente embaixo."""
    plt = _plt()
    from matplotlib.patches import Rectangle
    k = BITS_POR_DIGITO[base]
    t = normalizar(bits, 2).lstrip("-")
    inteira, _, frac = t.partition(".")
    pi = inteira.rjust(-(-len(inteira) // k) * k, "0")
    pf = frac.ljust(-(-len(frac) // k) * k, "0") if frac else ""
    grupos = [pi[i:i + k] for i in range(0, len(pi), k)] + (["."] if pf else []) + \
             [pf[i:i + k] for i in range(0, len(pf), k)]
    nb = len(pi) + len(pf) + (0.5 if pf else 0) + 0.4 * len(grupos)
    fig, ax = plt.subplots(figsize=(min(16, 0.6 * nb + 1), 1.9))
    x, cor = 0, 0
    tons = ["#dbe9f6", "#fde3c8"]
    for g in grupos:
        if g == ".":
            ax.text(x + 0.1, 0, ",", fontsize=20, ha="center", va="bottom")
            x += 0.5
            continue
        x0 = x
        for c in g:
            fc, tc = (PALETA["um"], "white") if c == "1" else (PALETA["zero"], PALETA["texto"])
            ax.add_patch(Rectangle((x, 0.3), 0.55, 0.55, fc=fc, ec="#666666", lw=0.6))
            ax.text(x + 0.275, 0.575, c, ha="center", va="center", fontsize=12, color=tc, family="monospace",
                    fontweight="bold")
            x += 0.6
        ax.add_patch(Rectangle((x0 - 0.06, 0.24), x - x0 + 0.06, 0.67, fc="none", ec="#1f4e79", lw=1.6))
        ax.add_patch(Rectangle((x0 - 0.06, -0.45), x - x0 + 0.06, 0.55, fc=tons[cor % 2], ec="#1f4e79", lw=1))
        ax.text((x0 + x) / 2 - 0.03, -0.17, DIGITOS[int(g, 2)], ha="center", va="center", fontsize=14,
                fontweight="bold", color="#1f4e79")
        cor += 1
        x += 0.4
    ax.set_xlim(-0.3, x)
    ax.set_ylim(-0.6, 1.1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(titulo or f"Grupos de {k} bits → dígitos {nome_base(base)}", fontsize=11, loc="left")
    return fig
