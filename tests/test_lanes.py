"""Testes do scripts/lanes.py: raiz no checkout principal e em worktree comum, linha pela pasta ou pela branch.

Uso: python tests/test_lanes.py
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('lanes', os.path.join(ROOT, 'scripts', 'lanes.py'))
lanes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanes)

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        failures.append(name)
        print('  FALHA %s %s' % (name, detail))


def git(repo, *args):
    subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True, check=True)


def main():
    base = tempfile.mkdtemp(prefix='bkhar-lanes-')
    try:
        repo = os.path.join(base, 'proj')
        os.makedirs(repo)
        git(repo, 'init', '-q', '-b', 'main')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@example.com',
            'commit', '-q', '--allow-empty', '-m', 'base')

        check('checkout principal é raiz', lanes.role(repo)[0] == 'raiz', lanes.role(repo))
        check('fora de repositório é raiz', lanes.role(base)[0] == 'raiz')

        lane = os.path.join(repo, '.claude', 'worktrees', 'saque')
        git(repo, 'worktree', 'add', '-q', '-b', 'linha/saque', lane)
        check('linha/ em .claude/worktrees é linha', lanes.role(lane) == ('linha', 'saque'),
              lanes.role(lane))

        sub = os.path.join(lane, 'docs')
        os.makedirs(sub)
        check('subpasta da linha é linha', lanes.role(sub)[0] == 'linha')

        other = os.path.join(base, 'proj-lane')
        git(repo, 'worktree', 'add', '-q', '-b', 'lane/titularidade', other)
        check('branch lane/ fora da pasta é linha',
              lanes.role(other) == ('linha', 'titularidade'), lanes.role(other))

        in_dir = os.path.join(repo, '.claude', 'worktrees', 'sem-prefixo')
        git(repo, 'worktree', 'add', '-q', '-b', 'feat/x', in_dir)
        check('pasta .claude/worktrees sem prefixo na branch é linha',
              lanes.role(in_dir) == ('linha', 'sem-prefixo'), lanes.role(in_dir))

        version = os.path.join(base, 'proj-3.2')
        git(repo, 'worktree', 'add', '-q', '-b', 'feat/3.2.0', version)
        check('worktree de versão é raiz', lanes.role(version)[0] == 'raiz', lanes.role(version))

        wave = os.path.join(base, 'proj-wt', 'T-004')
        git(repo, 'worktree', 'add', '-q', '-b', 'wave/2/T-004', wave)
        check('worktree de task do loop é raiz', lanes.role(wave)[0] == 'raiz', lanes.role(wave))

        check('CLI sai 0 na raiz', lanes.main(['role', repo]) == 0)
        check('CLI sai 1 na linha', lanes.main(['role', lane]) == 1)
        check('CLI sem subcomando sai 2', lanes.main([]) == 2)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
