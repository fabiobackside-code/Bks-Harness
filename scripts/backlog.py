#!/usr/bin/env python3
"""Backlog de correção no formato fix-N, sem chamada de modelo: validação e ondas sem arquivo repetido.

Uso:
  backlog.py check ARQUIVO [--repo REPO]                      sai 0 válido, 1 com problema, 2 sem arquivo
  backlog.py waves ARQUIVO [--json] [--only P0,P1] [--ids fix-1,fix-3]
"""
import argparse
import io
import json
import os
import re
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')

KEYS = ('resumo', 'severidade', 'eixo', 'arquivos', 'local', 'descricao', 'correcao', 'verificacao')
REQUIRED = ('resumo', 'severidade', 'arquivos', 'local', 'correcao', 'verificacao')
SEVERITIES = ('P0', 'P1', 'P2', 'P3')
MAX_PER_WAVE = 4
FENCE_OPEN = re.compile(r'^```(fix-\S*)\s*$')
FENCE_CLOSE = re.compile(r'^```\s*$')
ITEM_ID = re.compile(r'^fix-[1-9]\d*$')
KEY_LINE = re.compile(r'^([a-z_]+):\s*(.*?)\s*$')


class BacklogError(Exception):
    """Pedido que o backlog não atende: a mensagem diz o que corrigir."""


def _block(fid, line, body):
    item, problems, i = {'id': fid, 'linha': line}, [], 0
    while i < len(body):
        raw = body[i]
        i += 1
        if not raw.strip():
            continue
        m = KEY_LINE.match(raw)
        if not m:
            problems.append('%s, linha %d: esperava `chave: valor`' % (fid, line + i))
            continue
        key, value = m.groups()
        if key not in KEYS:
            problems.append('%s: chave desconhecida `%s`' % (fid, key))
            continue
        if key in item:
            problems.append('%s: chave `%s` repetida' % (fid, key))
        if value == '|':
            lines = []
            while i < len(body) and (not body[i].strip() or body[i][:1] in (' ', '\t')):
                lines.append(body[i])
                i += 1
            indent = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
            value = '\n'.join(l[indent:] for l in lines).strip()
        item[key] = value
    return item, problems


def parse(text):
    """Itens fix-N do texto e os problemas de forma encontrados na leitura."""
    items, problems = [], []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        start, body = i + 1, []
        i += 1
        while i < len(lines) and not FENCE_CLOSE.match(lines[i]):
            body.append(lines[i])
            i += 1
        if i >= len(lines):
            problems.append('%s, linha %d: bloco sem cercado de fechamento' % (m.group(1), start))
        item, found = _block(m.group(1), start, body)
        items.append(item)
        problems += found
        i += 1
    return items, problems


def files_of(item):
    return [f.strip().replace('\\', '/') for f in (item.get('arquivos') or '').split(',') if f.strip()]


def validate(items, repo=None):
    problems, seen = [], set()
    if not items:
        return ['nenhum bloco fix-N']
    for item in items:
        fid = item['id']
        if not ITEM_ID.match(fid):
            problems.append('id `%s` fora do formato fix-N' % fid)
        if fid in seen:
            problems.append('id %s repetido' % fid)
        seen.add(fid)
        for key in REQUIRED:
            if not (item.get(key) or '').strip():
                problems.append('%s sem `%s`' % (fid, key))
        sev = item.get('severidade')
        if sev and sev not in SEVERITIES:
            problems.append('%s com severidade `%s`; use %s' % (fid, sev, ', '.join(SEVERITIES)))
        if item.get('arquivos') and not files_of(item):
            problems.append('%s com `arquivos` vazio' % fid)
        if repo:
            cited = files_of(item)
            local = (item.get('local') or '').split(':')[0].strip()
            if local:
                cited.append(local.replace('\\', '/'))
            for f in sorted(set(cited)):
                if not os.path.exists(os.path.join(repo, f)):
                    problems.append('%s cita %s, que não existe no repositório' % (fid, f))
    return problems


def _number(fid):
    m = re.search(r'(\d+)$', fid)
    return int(m.group(1)) if m else 0


def waves(items, only=None, ids=None):
    """Ondas de correção: cada item na primeira onda sem arquivo repetido e abaixo do teto."""
    chosen = [i for i in items if (not only or i['severidade'] in only) and (not ids or i['id'] in ids)]
    chosen.sort(key=lambda i: (SEVERITIES.index(i['severidade']), _number(i['id'])))
    out = []
    for item in chosen:
        mine = set(files_of(item))
        for wave in out:
            if len(wave) < MAX_PER_WAVE and not mine & {f for w in wave for f in files_of(w)}:
                wave.append(item)
                break
        else:
            out.append([item])
    return out


def load(path, repo=None):
    if not os.path.isfile(path):
        raise BacklogError('%s não encontrado' % path)
    with io.open(path, encoding='utf-8') as fh:
        items, problems = parse(fh.read())
    return items, problems + validate(items, repo)


def _csv(value):
    return [v.strip() for v in value.split(',') if v.strip()] if value else None


def main(argv=None):
    ap = argparse.ArgumentParser(description='backlog de correção no formato fix-N')
    ap.add_argument('cmd', choices=('check', 'waves'))
    ap.add_argument('arquivo')
    ap.add_argument('--repo')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--only')
    ap.add_argument('--ids')
    a = ap.parse_args(argv)
    try:
        items, problems = load(a.arquivo, os.path.abspath(a.repo) if a.repo else None)
    except BacklogError as exc:
        print('backlog: %s' % exc, file=sys.stderr)
        return 2
    if a.cmd == 'check' or problems:
        print('backlog: %s' % ('ok, %d item(ns)' % len(items) if not problems
                               else '%d problema(s)' % len(problems)))
        for p in problems:
            print('  - %s' % p)
        return 1 if problems else 0
    only, ids = _csv(a.only), _csv(a.ids)
    bad = [s for s in only or [] if s not in SEVERITIES] + \
          [i for i in ids or [] if i not in {x['id'] for x in items}]
    if bad:
        print('backlog: filtro desconhecido: %s' % ', '.join(bad), file=sys.stderr)
        return 1
    result = waves(items, only, ids)
    if a.json:
        keep = ('id', 'severidade', 'resumo', 'local', 'verificacao')
        print(json.dumps([[dict({k: i.get(k) for k in keep}, arquivos=files_of(i)) for i in w] for w in result],
                         ensure_ascii=False, indent=1))
    else:
        for n, wave in enumerate(result, 1):
            print('onda %d: %s' % (n, ', '.join('%s (%s)' % (i['id'], i['severidade']) for i in wave)))
        if not result:
            print('nenhum item no filtro')
    return 0


if __name__ == '__main__':
    sys.exit(main())
