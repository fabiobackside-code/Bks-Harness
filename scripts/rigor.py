#!/usr/bin/env python3
"""Rigor do projeto (poc, mvp, completo) e a passagem da rodada 1 para a rodada 2.

Uso:
  rigor.py show [REPO]                       rigor atual e itens no registro de saltos
  rigor.py promote [REPO] --to mvp|completo  troca o rigor; o registro de saltos tem de ser válido
"""
import argparse
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog  # noqa: E402
import risk  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')


def skips(repo):
    """Itens do registro de saltos, já validados contra o repositório; vazio sem registro."""
    path = os.path.join(repo, risk.SKIPS)
    if not os.path.isfile(path):
        return [], []
    items, problems = backlog.load(path, repo)
    return (items, problems) if items else ([], [])


def promote(repo, target):
    target = risk.normalize_rigor(target)
    current = risk.rigor_of(repo)
    if risk.RIGORS.index(target) <= risk.RIGORS.index(current):
        raise risk.RiskError('rigor %s não sobe para %s; só se promove para cima' % (current, target))
    items, problems = skips(repo)
    if problems:
        raise risk.RiskError('registro de saltos inválido: %s' % '; '.join(problems))
    path = os.path.join(repo, '.bks-profile.json')
    if not os.path.isfile(path):
        raise risk.RiskError('sem .bks-profile.json na raiz')
    data = risk.profile(repo)
    data.setdefault('axes', {})['rigor'] = target
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    return current, items


def main(argv=None):
    ap = argparse.ArgumentParser(description='rigor do projeto')
    ap.add_argument('cmd', choices=('show', 'promote'))
    ap.add_argument('repo', nargs='?', default=os.getcwd())
    ap.add_argument('--to')
    a = ap.parse_args(argv)
    repo = os.path.abspath(a.repo)
    try:
        if a.cmd == 'show':
            items, problems = skips(repo)
            print('rigor %s; %d salto(s) registrado(s) em %s' % (risk.rigor_of(repo), len(items), risk.SKIPS))
            for p in problems:
                print('  problema: %s' % p)
            return 1 if problems else 0
        if not a.to:
            raise risk.RiskError('promote pede --to')
        current, items = promote(repo, a.to)
        print('rigor %s -> %s' % (current, risk.normalize_rigor(a.to)))
        if items:
            print('rodada 2: %d salto(s); rode /bkhar:tasks --backlog %s' % (len(items), risk.SKIPS))
        else:
            print('nenhum salto registrado; a rodada 2 não tem backlog')
        return 0
    except (risk.RiskError, backlog.BacklogError) as exc:
        print('recusado: %s' % exc)
        return 1


if __name__ == '__main__':
    sys.exit(main())
