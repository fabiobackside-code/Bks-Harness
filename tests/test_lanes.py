"""Testes do scripts/lanes.py: papel da sessão e o ciclo das linhas sobre repositórios temporários.

Os casos do ciclo são o porte do testar-linhas.sh do nquantic, mais um por achado da revisão de lá.
Uso: python tests/test_lanes.py
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'lanes.py')
spec = importlib.util.spec_from_file_location('lanes', SCRIPT)
lanes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanes)

os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='protocol.file.allow', GIT_CONFIG_VALUE_0='always')
os.environ.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.com',
                  GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.com')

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
    r = subprocess.run(['git', '-C', repo, '-c', 'user.name=t', '-c', 'user.email=t@example.com'] + list(args),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr.strip()))
    return r.stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8', newline='\n') as f:
        f.write(text)


def test_role():
    print('\npapel da sessão')
    base = tempfile.mkdtemp(prefix='bkhar-lanes-')
    try:
        repo = os.path.join(base, 'proj')
        os.makedirs(repo)
        git(repo, 'init', '-q', '-b', 'main')
        git(repo, 'commit', '-q', '--allow-empty', '-m', 'base')
        check('checkout principal é raiz', lanes.role(repo)[0] == 'raiz', lanes.role(repo))
        check('fora de repositório é raiz', lanes.role(base)[0] == 'raiz')
        lane = os.path.join(repo, '.claude', 'worktrees', 'saque')
        git(repo, 'worktree', 'add', '-q', '-b', 'linha/saque', lane)
        check('linha/ em .claude/worktrees é linha', lanes.role(lane) == ('linha', 'saque'), lanes.role(lane))
        sub = os.path.join(lane, 'docs')
        os.makedirs(sub)
        check('subpasta da linha é linha', lanes.role(sub)[0] == 'linha')
        other = os.path.join(base, 'proj-lane')
        git(repo, 'worktree', 'add', '-q', '-b', 'lane/titularidade', other)
        check('branch lane/ fora da pasta é linha', lanes.role(other) == ('linha', 'titularidade'), lanes.role(other))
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
        lanes.main(['status'], cwd=repo)
        check('status num repositório sem linhas não cria estado',
              not os.path.exists(os.path.join(repo, '.git', lanes.STATE_DIR)))
        default = lanes.Lanes(repo)
        moved = ('docs/BRIEF.md', 'docs/CONTEXT.md', 'docs/ARCHITECTURE.md', 'docs/PRD-p.md', 'docs/AGENTE-p.md',
                 'docs/canonical/PRD-p.md')
        check('padrão protege o que a 4.0.0 tirou de docs/canonical', all(default.is_shared(p) for p in moved),
              [p for p in moved if not default.is_shared(p)])
        check('padrão não protege material de docs/input', not default.is_shared('docs/input/visao.md'))
    finally:
        shutil.rmtree(base, ignore_errors=True)


CONFIG = {
    'lanes': {
        'root_branch': 'docs/v3',
        'shared': ['STATUS.md', 'JOURNAL.md', 'decisions/**', 'docs/canonical/**',
                   'app/sql/*/003-SeedConsolidado.sql', 'outputs/rastreabilidade/index.html',
                   'outputs/apis/*/index.html', 'app/dotnet/api-falsa'],
        'reservations': {
            'spt': {'type': 'file', 'dir': 'app/sql/quanticcore/procedures/spt', 'step': 10, 'ignore': [[900, 999]]},
            'erro': {'type': 'series', 'file': 'app/sql/quanticcore/003-SeedConsolidado.sql',
                     'pattern': r'^\s*,?\s*\((\d+)', 'digits': 5},
            'transacao': {'type': 'claim'},
            'porta': {'type': 'claim'},
        },
        'resources': ['banco'],
        'sparse_exclude': ['docs/history'],
    }
}
SECTIONS = ''.join('## %s\n\n' % s for s in lanes.DELIVERY_SECTIONS)


class World:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix='bkhar-lanes-')
        self.repo = os.path.join(self.tmp, 'repo')
        self.api = self.bare_api('api-falsa', 'README.md')
        os.makedirs(self.repo)
        r = self.repo
        git(r, 'init', '-q', '-b', 'docs/v3')
        git(r, 'config', 'core.autocrlf', 'false')
        write(os.path.join(r, 'STATUS.md'), 'status\n')
        write(os.path.join(r, 'docs', 'canonical', 'X.md'), 'canone\n')
        write(os.path.join(r, 'docs', 'history', 'x', 'velho.md'), 'antigo\n')
        for f in ('290-a', '300-b', '900-demo'):
            write(os.path.join(r, 'app', 'sql', 'quanticcore', 'procedures', 'spt', f + '.sql'), '-- %s\n' % f)
        write(os.path.join(r, 'app', 'sql', 'quanticcore', '003-SeedConsolidado.sql'),
              "INSERT INTO dbo.CodigoErro VALUES\n(50929, N'a')\n,(50930, N'b')\n")
        write(os.path.join(r, '.bks-profile.json'), json.dumps(CONFIG, indent=2))
        git(r, 'add', '-A')
        git(r, 'commit', '-q', '-m', 'base')
        git(r, 'submodule', 'add', '-q', '-b', 'dev-1.0.0', self.api, 'app/dotnet/api-falsa')
        git(r, 'commit', '-q', '-m', 'submodulo')

    def bare_api(self, name, first):
        bare = os.path.join(self.tmp, name + '.git')
        work = os.path.join(self.tmp, name + '-trabalho')
        git(self.tmp, 'init', '-q', '--bare', bare)
        git(self.tmp, 'clone', '-q', bare, work)
        git(work, 'checkout', '-q', '-b', 'dev-1.0.0')
        write(os.path.join(work, first), 'api\n')
        git(work, 'add', '-A')
        git(work, 'commit', '-q', '-m', 'api')
        git(work, 'push', '-q', 'origin', 'dev-1.0.0')
        return bare

    def wt(self, name):
        return os.path.join(self.repo, '.claude', 'worktrees', name)

    def run(self, *args, at=None):
        return lanes.run(list(args), self.wt(at) if at else self.repo)

    def commit(self, name, rel, text=None):
        write(os.path.join(self.wt(name), rel), text if text is not None else '%d\n' % random.random())
        git(self.wt(name), 'add', '-A')
        git(self.wt(name), 'commit', '-q', '-m', 'x')

    def state(self, name):
        return lanes.Lanes(self.repo).get(name)

    def statedir(self):
        return os.path.join(self.repo, '.git', lanes.STATE_DIR)

    def events(self):
        p = os.path.join(self.statedir(), 'events.log')
        return open(p, encoding='utf-8').read() if os.path.exists(p) else ''

    def queue(self):
        return lanes.Lanes(self.repo).queue()

    def lock(self, res='delivery'):
        return os.path.join(self.statedir(), 'locks', res + '.lock')


def ok(desc, fn, cond=None):
    try:
        res = fn()
    except Exception as e:
        check(desc, False, repr(e))
        return None
    check(desc, True if cond is None else cond(res), res)
    return res


def refused(desc, expected, fn):
    try:
        res = fn()
    except lanes.LaneError as e:
        check(desc, expected in str(e), 'mensagem: %s' % e)
        return
    except Exception as e:
        check(desc, False, 'erro inesperado: %r' % e)
        return
    check(desc, False, 'passou, devia recusar: %s' % res)


def test_cycle():
    w = World()
    try:
        cycle(w)
    finally:
        shutil.rmtree(w.tmp, ignore_errors=True)


def cycle(w):
    r = w.repo
    print('\nabertura e fechamento')
    ok('open saque cria branch, worktree e estado aberta', lambda: w.run('open', 'saque'),
       lambda _: git(r, 'rev-parse', '-q', '--verify', 'lane/saque') and
       os.path.isfile(os.path.join(w.wt('saque'), 'STATUS.md')) and w.state('saque')['status'] == 'aberta')
    check('open garante .claude/worktrees/ no exclude',
          '.claude/worktrees/' in open(os.path.join(r, '.git', 'info', 'exclude'), encoding='utf-8').read().split())
    check('worktree da linha não traz o que o sparse_exclude tira',
          not os.path.exists(os.path.join(w.wt('saque'), 'docs', 'history')))
    check('o estado não grava a chave base, que ninguém lê', 'base' not in w.state('saque'))
    refused('open saque de novo falha', 'linha saque já existe', lambda: w.run('open', 'saque'))
    for bad in ('root', 'raiz'):
        refused('linha chamada %s é recusada' % bad, 'se confunde com a raiz', lambda: w.run('open', bad))
    sub_before = git(os.path.join(r, 'app', 'dotnet', 'api-falsa'), 'rev-parse', 'HEAD')
    ok('open tit com submódulo o inicia só no worktree', lambda: w.run('open', 'tit', '--submodule', 'app/dotnet/api-falsa'),
       lambda _: os.path.isfile(os.path.join(w.wt('tit'), 'app', 'dotnet', 'api-falsa', 'README.md')) and
       git(os.path.join(w.wt('tit'), 'app', 'dotnet', 'api-falsa'), 'branch', '--show-current') == 'dev-1.0.0' and
       git(os.path.join(r, 'app', 'dotnet', 'api-falsa'), 'rev-parse', 'HEAD') == sub_before)
    refused('open outra com o mesmo submódulo falha', 'submódulo já está na linha tit',
            lambda: w.run('open', 'outra', '--submodule', 'app/dotnet/api-falsa'))
    ok('close saque aberta e sem commit remove worktree e branch', lambda: w.run('close', 'saque'),
       lambda _: not os.path.isdir(w.wt('saque')) and w.state('saque')['status'] == 'fechada' and
       subprocess.run(['git', '-C', r, 'rev-parse', '-q', '--verify', 'lane/saque'],
                      capture_output=True).returncode != 0)
    refused('open com submódulo inexistente falha', 'abertura de quebrada desfeita',
            lambda: w.run('open', 'quebrada', '--submodule', 'app/dotnet/nao-existe'))
    check('abertura que falhou não deixa branch nem worktree',
          not os.path.isdir(w.wt('quebrada')) and
          subprocess.run(['git', '-C', r, 'rev-parse', '-q', '--verify', 'lane/quebrada'],
                         capture_output=True).returncode != 0)
    w.commit('tit', 'docs/input/notas/tit.md')
    refused('close com commit próprio falha', 'linha tem trabalho não entregue', lambda: w.run('close', 'tit'))
    check('events.log registra a abertura', '|saque|open|' in w.events())

    print('\nreservas')
    w.run('open', 'saque')
    ok('arquivo ignora a faixa 9xx', lambda: w.run('reserve', 'saque', 'spt', '1'), lambda v: v == '310')
    ok('a reserva seguinte considera as abertas', lambda: w.run('reserve', 'tit', 'spt', '1'), lambda v: v == '320')
    ok('série 509 segue o maior da carga', lambda: w.run('reserve', 'saque', 'erro', '509', '2'),
       lambda v: v.split() == ['50931', '50932'])
    ok('série com zero à esquerda não vira octal', lambda: w.run('reserve', 'saque', 'erro', '09', '1'),
       lambda v: v == '9000')
    refused('quantidade zero é recusada', 'maior que zero', lambda: w.run('reserve', 'saque', 'spt', '0'))
    refused('quantidade não numérica é recusada', 'inteiro positivo', lambda: w.run('reserve', 'saque', 'spt', 'x'))
    w.run('open', 't3')
    w.run('reserve', 't3', 'transacao', '108')
    refused('transação reivindicada por outra linha', 'transacao 108 reivindicado pela linha t3',
            lambda: w.run('reserve', 'saque', 'transacao', '108'))
    w.run('close', 't3')
    ok('linha fechada libera a transação', lambda: w.run('reserve', 'saque', 'transacao', '108'))
    refused('reserva desconhecida', 'reserva desconhecida', lambda: w.run('reserve', 'saque', 'codigo', '1'))
    refused('reserve rodado na linha falha', 'roda só na raiz', lambda: w.run('reserve', 'saque', 'porta', '05', at='saque'))

    print('\nentrega, fila e confirmação')
    w.commit('saque', 'STATUS.md')
    refused('check recusa compartilhado e o lista', 'STATUS.md', lambda: w.run('check', 'saque'))
    git(w.wt('saque'), 'revert', '--no-edit', 'HEAD')
    git(w.wt('saque'), 'mv', 'docs/canonical/X.md', 'docs/X.md')
    git(w.wt('saque'), 'commit', '-q', '-m', 'mv')
    refused('check recusa renome de compartilhado', 'docs/canonical/X.md', lambda: w.run('check', 'saque'))
    git(w.wt('saque'), 'revert', '--no-edit', 'HEAD')
    w.commit('saque', '.gitmodules', '# x\n')
    ok('check aceita .gitmodules', lambda: w.run('check', 'saque'))
    w.commit('saque', 'docs/input/notas/saque.md')
    refused('deliver sem DELIVERY.md falha', 'DELIVERY.md', lambda: w.run('deliver', at='saque'))
    w.commit('saque', 'docs/lanes/saque/DELIVERY.md', '## Verificado\n')
    refused('deliver com DELIVERY.md sem as seções falha', 'sem as seções', lambda: w.run('deliver', at='saque'))
    w.commit('saque', 'docs/lanes/saque/DELIVERY.md', SECTIONS)
    write(os.path.join(w.wt('saque'), 'sujo.txt'), 'sujo\n')
    refused('deliver com alteração sem commit falha', 'há alteração sem commit', lambda: w.run('deliver', at='saque'))
    os.remove(os.path.join(w.wt('saque'), 'sujo.txt'))
    refused('deliver rodado da raiz falha', 'roda no worktree de uma linha', lambda: w.run('deliver'))
    ok('deliver saque entra na fila', lambda: w.run('deliver', at='saque'))

    w.commit('tit', 'docs/lanes/tit/DELIVERY.md', SECTIONS)
    sub = os.path.join(w.wt('tit'), 'app', 'dotnet', 'api-falsa')
    write(os.path.join(sub, 'README.md'), 'y\n')
    git(sub, 'commit', '-q', '-am', 'y')
    git(w.wt('tit'), 'commit', '-q', '-am', 'ponteiro')
    ok('ponteiro de submódulo que casa padrão de compartilhado não conta', lambda: w.run('check', 'tit'))
    refused('submódulo não publicado bloqueia', 'commit do submódulo não publicado', lambda: w.run('deliver', at='tit'))
    git(sub, 'push', '-q', 'origin', 'dev-1.0.0')
    ok('deliver tit entra na fila', lambda: w.run('deliver', at='tit'))
    check('fila em ordem de chegada', w.queue() == ['saque', 'tit'], w.queue())
    refused('prepare fora da vez falha', 'a vez é de saque', lambda: w.run('prepare', at='tit'))

    w.commit('saque', 'STATUS.md')
    refused('prepare reconfere compartilhado depois do deliver', 'STATUS.md', lambda: w.run('prepare', at='saque'))
    check('a recusa do prepare não pega a trava', not os.path.isdir(w.lock()))
    git(w.wt('saque'), 'revert', '--no-edit', 'HEAD')

    write(os.path.join(r, 'docs', 'input', 'notas', 'saque.md'), 'raiz\n')
    git(r, 'add', '-A')
    git(r, 'commit', '-q', '-m', 'conflito')
    refused('prepare com conflito para', 'conflito', lambda: w.run('prepare', at='saque'))
    check('a trava continua com saque', (lanes.Lanes(r).owner(w.lock()) or [''])[0] == 'saque')
    check('a linha continua na-fila', w.state('saque')['status'] == 'na-fila')
    git(w.wt('saque'), 'checkout', '-q', '--theirs', 'docs/input/notas/saque.md')
    git(w.wt('saque'), 'add', '-A')
    git(w.wt('saque'), 'commit', '-q', '--no-edit')
    ok('prepare --continue conclui', lambda: w.run('prepare', '--continue', at='saque'))
    check('situação entregando com o commit registrado', w.state('saque')['status'] == 'entregando' and
          w.state('saque')['commit_lane'] == git(r, 'rev-parse', 'lane/saque'))
    refused('receive de linha sem a trava', 'a trava de entrega é de saque', lambda: w.run('receive', 'tit'))
    refused('receive rodado na linha falha', 'roda só na raiz', lambda: w.run('receive', 'saque', at='saque'))
    w.commit('saque', 'docs/input/notas/saque2.md')
    refused('receive de linha que andou', 'a linha andou depois do preparo', lambda: w.run('receive', 'saque'))
    check('a recusa do receive não deixa merge',
          subprocess.run(['git', '-C', r, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], capture_output=True).returncode != 0)
    w.commit('saque', 'JOURNAL.md')
    refused('prepare --continue reconfere compartilhado', 'JOURNAL.md', lambda: w.run('prepare', '--continue', at='saque'))
    git(w.wt('saque'), 'revert', '--no-edit', 'HEAD')
    w.run('prepare', '--continue', at='saque')
    write(os.path.join(r, 'docs', 'input', 'notas', 'outra.md'), 'raiz\n')
    git(r, 'add', '-A')
    git(r, 'commit', '-q', '-m', 'raiz andou')
    refused('receive com a raiz adiante diz o que a linha roda', 'na linha, rode sync e depois prepare --continue',
            lambda: w.run('receive', 'saque'))
    w.run('sync', at='saque')
    w.run('prepare', '--continue', at='saque')
    write(os.path.join(r, 'docs', 'input', 'notas', 'saque2.md'), 'sem versão\n')
    events_before = w.events().count('|saque|receive|')
    refused('receive com merge que falha desfaz e recusa', 'falhou e foi desfeito', lambda: w.run('receive', 'saque'))
    check('merge que falhou não registra o recebimento', w.events().count('|saque|receive|') == events_before and
          subprocess.run(['git', '-C', r, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], capture_output=True).returncode != 0)
    os.remove(os.path.join(r, 'docs', 'input', 'notas', 'saque2.md'))
    ok('receive deixa o merge sem commit', lambda: w.run('receive', 'saque'),
       lambda _: subprocess.run(['git', '-C', r, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'],
                                capture_output=True).returncode == 0)
    refused('received antes do commit falha', 'merge sem commit', lambda: w.run('received', 'saque'))
    git(r, 'commit', '-q', '--no-edit')
    refused('received com o pacote na raiz falha', 'pacote não removido', lambda: w.run('received', 'saque'))
    git(r, 'rm', '-q', 'docs/lanes/saque/DELIVERY.md')
    git(r, 'commit', '-q', '-m', 'pacote')
    ok('received grava recebida e o commit da raiz', lambda: w.run('received', 'saque'),
       lambda _: w.state('saque')['status'] == 'recebida' and w.state('saque')['commit_root'] == git(r, 'rev-parse', 'HEAD'))
    ok('confirm solta a trava', lambda: w.run('confirm', at='saque'), lambda _: not os.path.isdir(w.lock()))
    check('confirm tira da fila', 'saque' not in w.queue())
    check('situação confirmada', w.state('saque')['status'] == 'confirmada')
    ok('prepare de tit passa depois da confirmação', lambda: w.run('prepare', at='tit'))
    old = time.time() - 3 * 3600
    os.utime(os.path.join(w.lock(), 'owner'), (old, old))
    ok('status mostra trava suspeita', lambda: w.run('status'), lambda s: 'suspeita' in s)
    refused('break-lock sem motivo falha', 'motivo', lambda: w.run('break-lock', 'delivery'))
    ok('break-lock com motivo remove e registra', lambda: w.run('break-lock', 'delivery', 'sessão', 'perdida'),
       lambda _: not os.path.isdir(w.lock()) and 'break-lock|delivery sessão perdida' in w.events())
    refused('break-lock de trava livre é recusado', 'já está livre', lambda: w.run('break-lock', 'delivery', 'de novo'))

    print('\ntrava de recurso')
    ok('lock take grava a trava e os objetos',
       lambda: w.run('lock', 'banco', 'take', 'spt do tit', 'sptSaque', 'spxPosicao', at='tit'),
       lambda _: os.path.isdir(w.lock('banco')) and 'spxPosicao' in w.state('tit')['objects']['banco'])
    refused('recurso preso por outra linha', 'banco em uso por tit: spt do tit',
            lambda: w.run('lock', 'banco', 'take', 'x', 'outro', at='saque'))
    refused('a raiz não solta a trava de uma linha', 'a trava banco é de tit', lambda: w.run('lock', 'banco', 'release'))
    w.run('lock', 'banco', 'release', at='tit')
    refused('objeto aplicado por outra linha aberta', 'spxPosicao aplicado pela linha tit',
            lambda: w.run('lock', 'banco', 'take', 'x', 'spxPosicao', at='saque'))
    check('a recusa por objeto solta a trava que pegou', not os.path.isdir(w.lock('banco')))
    refused('a raiz também respeita os objetos das linhas', 'spxPosicao aplicado pela linha tit',
            lambda: w.run('lock', 'banco', 'take', 'deploy', 'spxPosicao'))
    w.run('lock', 'banco', 'take', 'y', 'outro', at='saque')
    refused('soltar a trava de outra linha falha', 'a trava banco é de saque', lambda: w.run('lock', 'banco', 'release', at='tit'))
    w.run('lock', 'banco', 'release', at='saque')
    refused('break-lock de recurso sem motivo falha', 'motivo', lambda: w.run('break-lock', 'banco'))
    refused('recurso não declarado é recusado', 'não declarado', lambda: w.run('lock', 'fila-mq', 'take', 'x', 'y'))
    lanes.Lanes(r).take(w.lock(), 'tit')
    w.run('prepare', '--continue', at='tit')
    w.run('receive', 'tit')
    git(r, 'rm', '-qf', 'docs/lanes/tit/DELIVERY.md')
    git(r, 'commit', '-q', '--no-edit', '-m', 'recebe tit')
    w.run('received', 'tit')
    w.run('confirm', at='tit')
    ok('linha recebida libera os objetos', lambda: w.run('lock', 'banco', 'take', 'z', 'spxPosicao', at='saque'))
    w.run('lock', 'banco', 'release', at='saque')

    print('\ncompartilhado por padrão do projeto')
    w.run('open', 'idx')
    w.commit('idx', 'outputs/rastreabilidade/index.html')
    w.commit('idx', 'outputs/apis/bks/index.html')
    refused('índice da rastreabilidade é compartilhado', 'outputs/rastreabilidade/index.html', lambda: w.run('check', 'idx'))
    refused('índice com curinga é compartilhado', 'outputs/apis/bks/index.html', lambda: w.run('check', 'idx'))
    w.run('reserve', 'idx', 'porta', '04')
    refused('porta reivindicada por outra linha', 'porta 04 reivindicado pela linha idx',
            lambda: w.run('reserve', 'saque', 'porta', '04'))
    refused('porta 4 e 04 são a mesma', 'reivindicado pela linha idx', lambda: w.run('reserve', 'saque', 'porta', '4'))

    print('\nrevisão final')
    refused('rodado de dentro de submódulo recusa', 'submódulo',
            lambda: lanes.run(['status'], os.path.join(w.wt('tit'), 'app', 'dotnet', 'api-falsa')))
    nova = w.bare_api('api-nova', 'N.md')
    w.run('open', 'nova')
    git(w.wt('nova'), 'submodule', 'add', '-q', '-b', 'dev-1.0.0', nova, 'app/dotnet/api-nova')
    ns = os.path.join(w.wt('nova'), 'app', 'dotnet', 'api-nova')
    write(os.path.join(ns, 'N.md'), 'z\n')
    git(ns, 'commit', '-q', '-am', 'z')
    write(os.path.join(w.wt('nova'), 'docs', 'lanes', 'nova', 'DELIVERY.md'), SECTIONS)
    git(w.wt('nova'), 'add', '-A')
    git(w.wt('nova'), 'commit', '-q', '-m', 'nova')
    refused('submódulo criado na linha e não publicado bloqueia', 'commit do submódulo não publicado',
            lambda: w.run('deliver', at='nova'))
    git(ns, 'push', '-q', 'origin', 'dev-1.0.0')
    w.run('deliver', at='nova')
    write(os.path.join(ns, 'N.md'), 'depois\n')
    git(ns, 'commit', '-q', '-am', 'depois do deliver')
    git(w.wt('nova'), 'commit', '-q', '-am', 'ponteiro novo')
    refused('commit de submódulo depois do deliver bloqueia o prepare', 'commit do submódulo não publicado',
            lambda: w.run('prepare', at='nova'))
    w.run('withdraw', 'nova', 'teste')

    w.run('open', 'r1')
    w.commit('r1', 'docs/lanes/r1/DELIVERY.md', SECTIONS)
    w.run('deliver', at='r1')
    w.run('prepare', at='r1')
    check('r1 pegou a trava', (lanes.Lanes(r).owner(w.lock()) or [''])[0] == 'r1')
    refused('withdraw sem motivo falha', 'motivo', lambda: w.run('withdraw', 'r1'))
    ok('withdraw solta a trava da linha', lambda: w.run('withdraw', 'r1', 'abandonada'), lambda _: not os.path.isdir(w.lock()))
    check('withdraw tira da fila', 'r1' not in w.queue())
    check('withdraw volta a situação para aberta', w.state('r1')['status'] == 'aberta')
    check('withdraw registra o motivo', '|r1|withdraw|abandonada' in w.events())

    os.makedirs(w.lock('banco'))
    ok('trava sem arquivo de dono não derruba o status', lambda: w.run('status'), lambda s: 'trava órfã' in s)
    refused('trava sem dono não é tomada', 'trava órfã', lambda: w.run('lock', 'banco', 'take', 'x', 'y', at='r1'))
    w.run('break-lock', 'banco', 'órfã')

    w.run('open', 'meio')
    git(r, 'worktree', 'remove', '--force', w.wt('meio'))
    ok('close que caiu no meio termina na segunda vez', lambda: w.run('close', 'meio'),
       lambda _: w.state('meio')['status'] == 'fechada')

    w.run('open', 'presa')
    holder = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'], cwd=w.wt('presa'))
    try:
        time.sleep(0.5)
        ok('close termina com a pasta do worktree em uso', lambda: w.run('close', 'presa'),
           lambda _: w.state('presa')['status'] == 'fechada' and
           'presa' not in git(r, 'worktree', 'list'))
    finally:
        holder.kill()
        holder.wait()

    print('\nrevisão de segurança')
    w.run('open', 'sec')
    w.commit('sec', 'decisions/ADR-001-decisão.md')
    refused('compartilhado com acento no nome é visto', 'decisions/ADR-001-decisão.md', lambda: w.run('check', 'sec'))
    git(w.wt('sec'), 'rm', '-q', 'decisions/ADR-001-decisão.md')
    git(w.wt('sec'), 'commit', '-q', '-m', 'tira')
    w.commit('sec', 'Decisions/ADR-002.md')
    refused('compartilhado com outra caixa é visto', 'Decisions/ADR-002.md', lambda: w.run('check', 'sec'))
    git(w.wt('sec'), 'rm', '-q', 'Decisions/ADR-002.md')
    git(w.wt('sec'), 'commit', '-q', '-m', 'tira')
    git(w.wt('sec'), 'update-index', '--add', '--cacheinfo',
        '160000,%s,decisions/sub' % git(r, 'rev-parse', 'HEAD'))
    git(w.wt('sec'), 'commit', '-q', '-m', 'gitlink novo')
    refused('gitlink novo em caminho compartilhado é visto', 'decisions/sub', lambda: w.run('check', 'sec'))
    git(w.wt('sec'), 'reset', '-q', '--hard', 'HEAD~1')
    w.run('lock', 'banco', 'take', 'primeiro', 'objA', at='tit')
    w.run('open', 'sec2')
    w.state('sec2')
    lane = lanes.Lanes(r).get('sec2')
    lane['objects'] = {'banco': ['objB']}
    lanes.Lanes(r).save(lane)
    refused('recusa por objeto com a trava já sua', 'objB aplicado pela linha sec2',
            lambda: w.run('lock', 'banco', 'take', 'segundo', 'objB', at='tit'))
    check('a recusa não solta a trava que já era da linha',
          (lanes.Lanes(r).owner(w.lock('banco')) or [''])[0] == 'tit')
    w.run('lock', 'banco', 'release', at='tit')
    gitfile = os.path.join(w.wt('sec'), '.git')
    keep = open(gitfile, encoding='utf-8').read()
    def put(text):
        with open(gitfile, 'r+', encoding='utf-8') as f:
            f.write(text)
            f.truncate()
    put('gitdir: %s\n' % os.path.join(w.tmp, 'nao-existe'))
    refused('close com git quebrado no worktree recusa em vez de apagar', 'não responde pelo worktree',
            lambda: w.run('close', 'sec'))
    check('o worktree segue no disco', os.path.isdir(w.wt('sec')))
    put(keep)
    write(os.path.join(w.wt('sec'), 'sujo.txt'), 'trabalho\n')
    os.remove(gitfile)
    refused('close sem o .git do worktree recusa em vez de ler a raiz', 'não responde pelo worktree',
            lambda: w.run('close', 'sec'))
    check('o trabalho sem commit segue no disco', os.path.isfile(os.path.join(w.wt('sec'), 'sujo.txt')))
    with open(gitfile, 'w', encoding='utf-8') as f:
        f.write(keep)
    os.remove(os.path.join(w.wt('sec'), 'sujo.txt'))

    write(os.path.join(ns, 'N.md'), 'ignorado\n')
    git(ns, 'commit', '-q', '-am', 'com ignore=all')
    git(w.wt('nova'), 'commit', '-q', '-am', 'ponteiro com ignore=all')
    git(r, 'config', 'diff.ignoreSubmodules', 'all')
    git(r, 'config', 'submodule.app/dotnet/api-nova.ignore', 'all')
    refused('ignore=all na configuração não esconde o submódulo não publicado', 'commit do submódulo não publicado',
            lambda: w.run('deliver', at='nova'))
    git(r, 'config', '--unset', 'diff.ignoreSubmodules')

    print('\nconcorrência')
    for n in ('c1', 'c2', 'c3'):
        w.run('open', n)
    code = ('import sys; sys.path.insert(0, %r); import lanes; '
            'sys.exit(lanes.main(["lock", "banco", "take", "corrida", sys.argv[1]]))' % os.path.dirname(SCRIPT))
    procs = [subprocess.Popen([sys.executable, '-c', code, n], cwd=w.wt(n),
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for n in ('c1', 'c2', 'c3')]
    codes = [p.wait() for p in procs]
    check('três linhas pegando o recurso ao mesmo tempo: só uma leva', codes.count(0) == 1, codes)
    for n in ('c1', 'c2', 'c3'):
        w.commit(n, 'docs/lanes/%s/DELIVERY.md' % n, SECTIONS)
    code = ('import sys; sys.path.insert(0, %r); import lanes; sys.exit(lanes.main(["deliver"]))'
            % os.path.dirname(SCRIPT))
    procs = [subprocess.Popen([sys.executable, '-c', code], cwd=w.wt(n),
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for n in ('c1', 'c2', 'c3')]
    codes = [p.wait() for p in procs]
    check('três entregas ao mesmo tempo entram todas na fila', codes == [0, 0, 0] and
          sorted(n for n in w.queue() if n.startswith('c')) == ['c1', 'c2', 'c3'], (codes, w.queue()))

    ok('CLI imprime e sai 0', lambda: lanes.main(['status'], cwd=r), lambda c: c == 0)
    ok('CLI recusa com saída 1', lambda: lanes.main(['receive', 'nao-existe'], cwd=r), lambda c: c == 1)


def main():
    test_role()
    test_cycle()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
