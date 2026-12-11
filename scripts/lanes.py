#!/usr/bin/env python3
"""Papel da sessão nas linhas paralelas: raiz, que escreve nos compartilhados, ou linha, que não escreve.

Uso:
  python scripts/lanes.py role [REPO]    sai 0 na raiz e 1 numa linha, com o motivo

Linha é um worktree do git em .claude/worktrees/ ou numa branch lane/ ou linha/. Um worktree
comum, como o de uma versão do kit ou o de uma task do /bkhar:loop, é raiz.
"""
import os
import re
import subprocess
import sys

LANE_DIR = '/.claude/worktrees/'
LANE_BRANCH = re.compile(r'^(lane|linha)/(.+)$')


def git(repo, *args):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def norm(path):
    return os.path.normcase(os.path.realpath(path)).replace('\\', '/')


def role(repo):
    """('raiz', motivo) ou ('linha', nome)."""
    git_dir = git(repo, 'rev-parse', '--absolute-git-dir')
    common = git(repo, 'rev-parse', '--git-common-dir')
    if git_dir is None or common is None:
        return 'raiz', 'fora de repositório git'
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    if norm(git_dir) == norm(common):
        return 'raiz', 'checkout principal'
    top = norm(git(repo, 'rev-parse', '--show-toplevel') or repo)
    branch = git(repo, 'branch', '--show-current') or ''
    m = LANE_BRANCH.match(branch)
    if m:
        return 'linha', m.group(2)
    if LANE_DIR in top + '/':
        return 'linha', top.rstrip('/').rsplit('/', 1)[-1]
    return 'raiz', 'worktree fora das linhas (%s)' % (branch or 'HEAD solto')


def main(argv):
    if not argv or argv[0] != 'role':
        print(__doc__.strip())
        return 2
    repo = argv[1] if len(argv) > 1 else '.'
    kind, detail = role(repo)
    if kind == 'raiz':
        print('raiz: %s' % detail)
        return 0
    print('linha %s: só a raiz escreve STATUS.md, JOURNAL.md, ADR e canônicos; '
          'descreva a mudança no pacote de entrega da linha' % detail)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
