"""Caminho absoluto do git, procurado só nas entradas absolutas do PATH fora das pastas não confiáveis."""
import os
import sys

NAME = 'git.exe' if sys.platform == 'win32' else 'git'


def _real(path):
    return os.path.normcase(os.path.realpath(path))


def _inside(path, roots):
    for root in roots:
        try:
            if os.path.commonpath([path, root]) == root:
                return True
        except ValueError:
            continue
    return False


def find(path_env=None, cwd=None, untrusted=()):
    """O primeiro git do PATH fora da pasta atual e das pastas dadas; None quando não há."""
    roots = [_real(cwd or os.getcwd())] + [_real(u) for u in untrusted if u]
    for entry in (path_env if path_env is not None else os.environ.get('PATH', '')).split(os.pathsep):
        entry = entry.strip().strip('"')
        if not entry or not os.path.isabs(entry) or _inside(_real(entry), roots):
            continue
        candidate = os.path.join(entry, NAME)
        if os.path.isfile(candidate) and not _inside(_real(candidate), roots):
            return candidate
    return None


def git(*untrusted):
    """O git a passar ao subprocess, fora das pastas dadas; falha cedo quando não há."""
    path = find(untrusted=untrusted)
    if path is None:
        raise OSError('git não encontrado nas entradas absolutas e confiáveis do PATH')
    return path
