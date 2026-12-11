#!/usr/bin/env python3
"""Rigor do projeto e classe de risco da task: a classe que vale é a declarada, limitada pelo rigor."""
import io
import json
import os

CLASSES = ('ferramenta', 'produto', 'sensivel')
DEFAULT_CLASS = 'produto'
RIGORS = ('poc', 'mvp', 'completo')
ALIASES = {'producao': 'completo'}
DEFAULT_RIGOR = 'completo'
CAP = {'poc': {'produto': 'ferramenta', 'sensivel': 'produto'}}
SKIPS = 'outputs/SALTOS.md'


class RiskError(Exception):
    """Valor de rigor ou de classe fora da lista."""


def normalize_rigor(value):
    value = ALIASES.get(value, value) or DEFAULT_RIGOR
    if value not in RIGORS:
        raise RiskError('rigor %r; use %s' % (value, ', '.join(RIGORS)))
    return value


def profile(repo):
    path = os.path.join(repo, '.bks-profile.json')
    if not os.path.isfile(path):
        return {}
    with io.open(path, encoding='utf-8') as fh:
        return json.load(fh)


def rigor_of(repo):
    return normalize_rigor((profile(repo).get('axes') or {}).get('rigor'))


def effective_class(declared, rigor):
    """Classe que o rito usa: em poc, produto vira ferramenta e sensivel vira produto."""
    declared = declared or DEFAULT_CLASS
    if declared not in CLASSES:
        raise RiskError('classe %r; use %s' % (declared, ', '.join(CLASSES)))
    return CAP.get(normalize_rigor(rigor), {}).get(declared, declared)
