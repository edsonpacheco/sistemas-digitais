"""sd: biblioteca dos notebooks de Sistemas Digitais (UFPR, Prof. Edson José Pacheco).

Núcleo (L1): expr, tabela, simplifica, canonicas, kmap, quine, desenho, explica, universais, cenario.
Blocos e sequenciais (L2): numeros, aritmetica, codigos, blocos, sequencial (importe direto: from sd import blocos).

Atalhos:
    parse, tabela_verdade, conferir, explicar, TEOREMAS (numeração dos teoremas, a mesma da folha de consulta)
"""
from . import expr, tabela, explica, quine  # noqa: F401
from .expr import parse, Var, Const, Not, And, Or, Xor, Nand, Nor, formatar, literais, mintermos  # noqa: F401
from .tabela import tabela_verdade, conferir, equivalentes  # noqa: F401
from .explica import explicar, configurar  # noqa: F401

try:  # módulos mais pesados/novos: não derrubam o pacote se faltar algo
    from . import simplifica, canonicas, kmap, desenho, universais, cenario  # noqa: F401
    from .simplifica import TEOREMAS, simplificar  # noqa: F401
    from .kmap import karnaugh  # noqa: F401
except ImportError as _e:  # pragma: no cover
    import warnings as _w
    _w.warn(f"sd: parte da biblioteca não carregou ({_e})")

__version__ = "2026.11.26"
