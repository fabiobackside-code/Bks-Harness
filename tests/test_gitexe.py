"""Testes do hooks/scripts/_gitexe.py: o git vem só de entrada absoluta do PATH, nunca da pasta atual."""
import importlib.util
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('gitexe', os.path.join(ROOT, 'hooks', 'scripts', '_gitexe.py'))
gx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gx)

checks, failures = 0, []


def check(name, condition, detail=''):
    global checks
    checks += 1
    print('  %s  %s' % ('ok   ' if condition else 'FALHA', name))
    if not condition:
        failures.append(name)
        if detail:
            print('        %s' % (detail,))


def plant(folder, name=None):
    path = os.path.join(folder, name or gx.NAME)
    with open(path, 'w') as fh:
        fh.write('')
    return path


def main():
    base = tempfile.mkdtemp()
    try:
        project, trusted = os.path.join(base, 'projeto'), os.path.join(base, 'bin')
        os.makedirs(project)
        os.makedirs(trusted)
        plant(project)
        good = plant(trusted)
        old = os.getcwd()
        os.chdir(project)
        try:
            check('pasta atual com git plantado e PATH sem git: nada', gx.find('') is None)
            check('entrada relativa no PATH é ignorada', gx.find(os.pathsep.join(['.', 'projeto'])) is None)
            check('a pasta atual no PATH, mesmo absoluta, é ignorada', gx.find(project) is None)
            found = gx.find(os.pathsep.join(['.', project, trusted]))
            check('acha o git da entrada absoluta confiável', found == good, found)
            sub = os.path.join(project, 'tools')
            os.makedirs(sub)
            plant(sub)
            check('subpasta da pasta atual no PATH é ignorada', gx.find(sub) is None)
            check('pasta não confiável dada, e o que há dentro dela, é ignorada',
                  gx.find(trusted, untrusted=[base]) is None and gx.find(trusted, untrusted=[trusted]) is None)
            if sys.platform == 'win32':
                wrappers = os.path.join(base, 'wrappers')
                os.makedirs(wrappers)
                plant(wrappers, 'git.cmd')
                plant(wrappers, 'git.bat')
                check('no Windows, git.cmd e git.bat não servem', gx.find(wrappers) is None)
        finally:
            os.chdir(old)
        check('o git real do PATH é absoluto', os.path.isabs(gx.git()))
    finally:
        shutil.rmtree(base)
    bare = re.compile(r'''\[\s*['"]git(\.exe)?['"]\s*[,\]+]''')
    loose = []
    for folder in ('scripts', os.path.join('hooks', 'scripts')):
        for name in sorted(os.listdir(os.path.join(ROOT, folder))):
            if name.endswith('.py'):
                with open(os.path.join(ROOT, folder, name), encoding='utf-8') as f:
                    loose += ['%s:%d' % (name, n) for n, line in enumerate(f, 1) if bare.search(line)]
    check('nenhum script nem guarda chama o git pelo nome solto', not loose, ', '.join(loose))
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
