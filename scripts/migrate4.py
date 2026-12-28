#!/usr/bin/env python3
"""Migração de um projeto do bkhar para a estrutura da 4.0.0.

Uso:
  migrate4.py plan  [REPO] [--json]   lista o que muda; sai 1 quando algo impede a migração
  migrate4.py apply [REPO]            põe a tag antes-da-4 e aplica o plano com git mv e git rm, sem commit
"""
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hooks', 'scripts'))
import _gitexe as gitexe  # noqa: E402
import brief  # noqa: E402

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

TAG = 'antes-da-4'
KEEP = '.gitkeep'
OLD_DIRS = ('docs/canonical', 'docs/history', 'docs/prompts', 'docs/input/scope', 'docs/input/interviews',
            'docs/input/research', 'docs/input/assets', 'docs/library/architecture/models',
            'docs/library/architecture/render', 'docs/library/site', 'docs/library/architecture', 'docs/library',
            'brain/domain', 'brain/engineering', 'specs/tests', 'specs/tasks')
ABSORBED = (re.compile(r'^docs/canonical/PRD-[^/]+\.md$'), re.compile(r'^outputs/PLAN-[^/]+\.md$'),
            re.compile(r'^outputs/ARCH-[^/]+\.md$'), re.compile(r'^docs/library/architecture/ARCH-[^/]+\.md$'))
GENERATED = (re.compile(r'^docs/library/LIBRARY\.md$'), re.compile(r'^docs/library/site/'))


class MigrationError(Exception):
    pass


def _git(repo, *args, check=True):
    try:
        exe = gitexe.git(repo)
    except OSError as exc:
        raise MigrationError(str(exc))
    r = subprocess.run((exe, '-C', repo) + args, capture_output=True)
    if check and r.returncode != 0:
        raise MigrationError('git %s: %s' % (' '.join(args), r.stderr.decode('utf-8', 'replace').strip()))
    return r


def _tracked(repo):
    raw = _git(repo, 'ls-files', '-z').stdout.decode('utf-8')
    return [p for p in raw.split('\0') if p]


def _pending(repo):
    """Mudança rastreada e arquivo novo, cada um com o caminho que o git imprime."""
    raw = _git(repo, 'status', '--porcelain', '-z', '--untracked-files=all').stdout.decode('utf-8')
    changed, untracked = [], []
    for entry in (e for e in raw.split('\0') if e):
        code, path = entry[:2], entry[3:]
        (untracked if code == '??' else changed).append(path)
    return changed, untracked


def _brief_approved(repo):
    path = brief.brief_path(repo)
    if not os.path.isfile(path):
        return False
    with io.open(path, encoding='utf-8') as fh:
        return brief.front(fh.read()).get('status') == 'aprovado'


def _under(path, folder):
    return path == folder or path.startswith(folder + '/')


def plan(repo):
    """Ações da migração: tag, mover, remover; e o que impede, em `bloqueios`."""
    repo = os.path.abspath(repo)
    if _git(repo, 'rev-parse', '--is-inside-work-tree', check=False).returncode != 0:
        raise MigrationError('%s não é repositório git' % repo)
    files = _tracked(repo)
    present = set(files)
    approved = _brief_approved(repo)
    moves, removes, notes, blocks = [], [], [], []

    def move(src, dst, why):
        if dst in present or os.path.exists(os.path.join(repo, *dst.split('/'))):
            blocks.append('%s já existe; %s não pode ir para lá' % (dst, src))
        else:
            moves.append({'de': src, 'para': dst, 'motivo': why})
            present.add(dst)

    for f in files:
        name = f.rsplit('/', 1)[-1]
        if name == KEEP:
            continue
        if any(p.match(f) for p in ABSORBED):
            if approved:
                removes.append({'arquivo': f, 'motivo': 'absorvido pelo BRIEF aprovado'})
            elif f.startswith('docs/canonical/'):
                move(f, 'docs/' + name, 'PRD ainda vale: sem BRIEF aprovado')
            continue
        if _under(f, 'docs/history'):
            removes.append({'arquivo': f, 'motivo': 'cópia de versão antiga; o git e a tag guardam'})
        elif any(p.match(f) for p in GENERATED):
            removes.append({'arquivo': f, 'motivo': 'gerado; o library.py build o refaz em outputs/library/'})
        elif f.startswith('docs/canonical/') and '/' not in f[len('docs/canonical/'):]:
            move(f, 'docs/' + name, 'docs/canonical/ sai da estrutura')
        elif f.startswith('docs/canonical/'):
            blocks.append('%s está numa subpasta de docs/canonical/; decida o destino à mão' % f)

    gone = {r['arquivo'] for r in removes} | {m['de'] for m in moves}
    for f in files:
        if f.rsplit('/', 1)[-1] != KEEP:
            continue
        folder = f.rsplit('/', 1)[0] if '/' in f else ''
        others = [p for p in files if _under(p, folder) and p != f and p not in gone]
        if folder in OLD_DIRS and not others:
            removes.append({'arquivo': f, 'motivo': 'pasta que a estrutura da 4 não tem'})
        elif others:
            removes.append({'arquivo': f, 'motivo': 'marcador de pasta que já tem conteúdo'})

    if not approved and any(p.match(f) for f in files for p in ABSORBED):
        notes.append('sem BRIEF aprovado, PRD, PLAN e ARCH ficam; rode o /bkhar:shape e migre de novo')

    touched = {m['de'] for m in moves} | {r['arquivo'] for r in removes}
    folders = {t.rsplit('/', 1)[0] for t in touched if '/' in t}
    changed, untracked = _pending(repo)
    if changed:
        blocks.append('há mudança rastreada pendente: %s; commite antes' % ', '.join(sorted(changed)[:5]))
    stray = sorted(u for u in untracked if any(_under(u, d) for d in folders))
    if stray:
        blocks.append('arquivo não rastreado numa pasta que a migração mexe: %s' % ', '.join(stray[:5]))
    tagged = _git(repo, 'rev-parse', '-q', '--verify', 'refs/tags/' + TAG, check=False).returncode == 0
    if _git(repo, 'rev-parse', '-q', '--verify', 'HEAD', check=False).returncode != 0:
        blocks.append('o repositório não tem commit para a tag %s' % TAG)
    return {'tag': None if tagged else TAG, 'mover': moves, 'remover': sorted(removes, key=lambda r: r['arquivo']),
            'notas': notes, 'bloqueios': blocks, 'brief_aprovado': approved}


def empty(p):
    return not p['mover'] and not p['remover']


def apply(repo):
    repo = os.path.abspath(repo)
    p = plan(repo)
    if p['bloqueios']:
        raise MigrationError('; '.join(p['bloqueios']))
    if empty(p):
        return p
    if p['tag']:
        _git(repo, 'tag', '-a', TAG, '-m', 'estrutura anterior à 4.0.0 do bkhar')
    for m in p['mover']:
        os.makedirs(os.path.join(repo, *m['para'].split('/')[:-1]), exist_ok=True)
        _git(repo, 'mv', '--', m['de'], m['para'])
    for r in p['remover']:
        _git(repo, 'rm', '-q', '--', r['arquivo'])
    return p


def _print(p):
    if p['tag']:
        print('tag: %s no commit atual, antes de mexer' % p['tag'])
    for m in p['mover']:
        print('mover:   %s -> %s  (%s)' % (m['de'], m['para'], m['motivo']))
    for r in p['remover']:
        print('remover: %s  (%s)' % (r['arquivo'], r['motivo']))
    for n in p['notas']:
        print('nota: %s' % n)
    for b in p['bloqueios']:
        print('bloqueio: %s' % b)
    if empty(p) and not p['bloqueios']:
        print('o projeto já está na estrutura da 4.0.0')


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = '--json' in argv
    argv = [a for a in argv if a != '--json']
    if not argv or argv[0] not in ('plan', 'apply') or len(argv) > 2:
        print(__doc__.strip())
        return 2
    repo = argv[1] if len(argv) > 1 else '.'
    try:
        p = plan(repo) if argv[0] == 'plan' else apply(repo)
    except MigrationError as exc:
        print('recusado: %s' % exc)
        return 1
    if as_json:
        print(json.dumps(p, ensure_ascii=False, indent=2))
    else:
        _print(p)
    return 1 if p['bloqueios'] else 0


if __name__ == '__main__':
    sys.exit(main())
