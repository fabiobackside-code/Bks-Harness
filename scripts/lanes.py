#!/usr/bin/env python3
"""Linhas paralelas: a raiz escreve nos compartilhados, e cada linha entrega um pacote para ela.

Uso: python scripts/lanes.py <subcomando> [argumentos]

  role [REPO]                                  sai 0 na raiz e 1 numa linha, com o motivo
  status [<nome>]                              linhas, fila e travas (os dois lados)
  shared                                       os padrões de compartilhado em vigor

  Na raiz:
  open <nome> [--submodule <caminho>]          worktree em .claude/worktrees/<nome>, branch lane/<nome>
  reserve <nome> <reserva> [argumentos]        número ou código sem colisão entre as linhas abertas
  check <nome>                                 compartilhado tocado pela linha
  receive <nome>                               merge sem commit da linha que tem a trava de entrega
  received <nome>                              registra o recebimento depois do commit
  withdraw <nome> <motivo>                     tira da fila e volta a linha a aberta
  close <nome>                                 remove worktree e branch da linha sem trabalho pendente
  reopen <nome>                                linha confirmada recomeça sobre a raiz
  break-lock <delivery|recurso> <motivo>       solta trava presa

  Na linha (o nome sai da pasta do worktree):
  sync                                         traz a branch da raiz
  deliver                                      entra na fila de entrega
  prepare [--continue]                         na vez da linha: trava de entrega e merge da raiz
  confirm                                      prova que a entrega está na raiz e solta a trava

  Nos dois lados:
  lock <recurso> take <descrição> <objeto>...  trava de recurso com os objetos que a linha troca
  lock <recurso> release
"""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hooks', 'scripts'))
import _gitexe as gitexe  # noqa: E402

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

LANE_DIR = '/.claude/worktrees/'
LANE_BRANCH = re.compile(r'^(lane|linha)/(.+)$')
NAME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
RESERVED_NAMES = ('root', 'raiz', 'main', 'master')
WORKTREES = '.claude/worktrees'
STATE_DIR = 'bks-lanes'
DELIVERY = 'docs/lanes/{name}/DELIVERY.md'
DELIVERY_SECTIONS = ('Decisões para ADR', 'Parágrafo do STATUS.md', 'Entrada do JOURNAL.md', 'Verificado')
DEFAULT_SHARED = ['STATUS.md', 'JOURNAL.md', 'CLAUDE.md', 'WORKFLOW.md', 'README.md', 'LEARNINGS.md',
                  'decisions/**', 'docs/BRIEF.md', 'docs/CONTEXT.md', 'docs/ARCHITECTURE.md',
                  'docs/PRD-*.md', 'docs/AGENTE-*.md', 'docs/canonical/**']
SUSPECT_AFTER_S = 7200
QUEUE_TRIES = 100
OPEN, QUEUED, DELIVERING, RECEIVED, CONFIRMED, CLOSED = (
    'aberta', 'na-fila', 'entregando', 'recebida', 'confirmada', 'fechada')


class LaneError(Exception):
    """Operação recusada; a mensagem diz o que fazer."""


def git(repo, *args, check=False):
    r = subprocess.run([gitexe.git(repo), '-C', repo] + list(args), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if check and r.returncode != 0:
        raise LaneError('git %s: %s' % (' '.join(args[:2]), (r.stderr or r.stdout).strip()))
    return r


def out(repo, *args):
    r = git(repo, *args)
    return r.stdout.strip() if r.returncode == 0 else None


def norm(path):
    return os.path.normcase(os.path.realpath(path)).replace('\\', '/')


def merge_failure(repo, result, root_branch, then):
    if out(repo, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'):
        return 'conflito ao trazer a %s: %s' % (root_branch, then)
    return 'o merge da %s falhou: %s' % (root_branch, (result.stderr or result.stdout).strip())


def now():
    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')


def role(repo):
    """('raiz', motivo) ou ('linha', nome)."""
    git_dir = out(repo, 'rev-parse', '--absolute-git-dir')
    common = out(repo, 'rev-parse', '--git-common-dir')
    if git_dir is None or common is None:
        return 'raiz', 'fora de repositório git'
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    if norm(git_dir) == norm(common):
        return 'raiz', 'checkout principal'
    top = norm(out(repo, 'rev-parse', '--show-toplevel') or repo)
    branch = out(repo, 'branch', '--show-current') or ''
    m = LANE_BRANCH.match(branch)
    if m:
        return 'linha', m.group(2)
    if LANE_DIR in top + '/':
        return 'linha', top.rstrip('/').rsplit('/', 1)[-1]
    return 'raiz', 'worktree fora das linhas (%s)' % (branch or 'HEAD solto')


class Lanes:
    """Estado das linhas em <git-common-dir>/bks-lanes/, visto de qualquer worktree do repositório."""

    def __init__(self, cwd='.'):
        if out(cwd, 'rev-parse', '--show-superproject-working-tree'):
            raise LaneError('rodado de dentro de um submódulo; rode da raiz ou da pasta do worktree da linha')
        common = out(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir')
        if common is None:
            raise LaneError('fora de repositório git')
        self.cwd = cwd
        self.common = os.path.realpath(common)
        self.root = os.path.dirname(self.common)
        self.state = os.path.join(self.common, STATE_DIR)
        self.queue_file = os.path.join(self.state, 'queue')
        self.config = self._config()
        self.root_branch = self.config.get('root_branch') or out(self.root, 'branch', '--show-current')
        if not self.root_branch:
            raise LaneError('a raiz está sem branch; defina lanes.root_branch no .bks-profile.json')

    def _config(self):
        path = os.path.join(self.root, '.bks-profile.json')
        if not os.path.exists(path):
            return {}
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f).get('lanes') or {}
        except ValueError as e:
            raise LaneError('.bks-profile.json inválido: %s' % e)

    def _ensure(self):
        os.makedirs(os.path.join(self.state, 'lanes'), exist_ok=True)
        os.makedirs(os.path.join(self.state, 'locks'), exist_ok=True)

    def _path(self, name):
        return os.path.join(self.state, 'lanes', name + '.json')

    def get(self, name):
        try:
            with open(self._path(name), encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def save(self, lane):
        self._ensure()
        path = self._path(lane['name'])
        with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(lane, f, ensure_ascii=False, indent=2)
        os.replace(path + '.tmp', path)

    def event(self, name, what, detail=''):
        self._ensure()
        with open(os.path.join(self.state, 'events.log'), 'a', encoding='utf-8', newline='\n') as f:
            f.write('%s|%s|%s|%s\n' % (now(), name, what, detail))

    def all(self):
        if not os.path.isdir(os.path.join(self.state, 'lanes')):
            return []
        names = sorted(f[:-5] for f in os.listdir(os.path.join(self.state, 'lanes')) if f.endswith('.json'))
        return [l for l in (self.get(n) for n in names) if l]

    def active(self):
        return [l for l in self.all() if l['status'] != CLOSED]

    def lane(self, name, *statuses):
        lane = self.get(name)
        if not lane or lane['status'] == CLOSED:
            raise LaneError('linha %s não existe ou está fechada' % name)
        if statuses and lane['status'] not in statuses:
            raise LaneError('linha %s está %s; precisa estar %s' % (name, lane['status'], ' ou '.join(statuses)))
        return lane

    def worktree(self, lane):
        return os.path.join(self.root, lane['worktree'])

    def caller(self):
        """'root' no checkout principal; o nome da linha no worktree dela; None em outro worktree."""
        git_dir = out(self.cwd, 'rev-parse', '--absolute-git-dir')
        if git_dir and norm(git_dir) == norm(self.common):
            return 'root'
        top = norm(out(self.cwd, 'rev-parse', '--show-toplevel') or self.cwd)
        for lane in self.active():
            if norm(self.worktree(lane)) == top:
                return lane['name']
        return None

    def require_root(self, sub):
        if self.caller() != 'root':
            raise LaneError('%s roda só na raiz' % sub)

    def require_lane(self, sub):
        who = self.caller()
        if who in (None, 'root'):
            raise LaneError('%s roda no worktree de uma linha aberta' % sub)
        return self.lane(who)

    def shared_patterns(self):
        return list(self.config.get('shared') or DEFAULT_SHARED)

    def is_shared(self, path):
        path = path.casefold()
        for pat in (p.casefold() for p in self.shared_patterns()):
            if pat.endswith('/**'):
                if path.startswith(pat[:-2]):
                    return True
            elif fnmatch.fnmatchcase(path, pat):
                return True
        return False

    def _diff(self, lane):
        base = git(self.root, 'merge-base', self.root_branch, lane['branch'], check=True).stdout.strip()
        raw = git(self.root, 'diff-tree', '-r', '--raw', '-z', '--no-renames', '--ignore-submodules=none',
                  base, lane['branch'], check=True).stdout
        parts = raw.split('\0')
        for meta, path in zip(parts[0::2], parts[1::2]):
            fields = meta.lstrip(':').split()
            if len(fields) >= 4:
                yield fields, path

    def touched_shared(self, lane):
        pointer = lambda f: f[0] == '160000' and f[1] == '160000'
        return [p for f, p in self._diff(lane) if not pointer(f) and self.is_shared(p)]

    def require_no_shared(self, lane):
        found = self.touched_shared(lane)
        if found:
            raise LaneError('linha %s toca compartilhado (só a raiz escreve; leve ao %s):\n  %s'
                            % (lane['name'], DELIVERY.format(name=lane['name']), '\n  '.join(found)))

    def require_submodules_pushed(self, lane):
        wt = self.worktree(lane)
        for fields, path in self._diff(lane):
            if len(fields) < 4 or fields[1] != '160000':
                continue
            if not os.path.exists(os.path.join(wt, path, '.git')):
                raise LaneError('submódulo %s não inicializado no worktree da linha' % path)
            if not out(os.path.join(wt, path), 'branch', '-r', '--contains', fields[3]):
                raise LaneError('commit do submódulo não publicado: faça push de %s em %s antes de entregar'
                                % (fields[3], path))

    def own_git(self, wt):
        """Recusa quando o git na pasta responde por outro repositório (o .git do worktree sumiu)."""
        top = out(wt, 'rev-parse', '--show-toplevel')
        if not top or norm(top) != norm(wt):
            raise LaneError('o git em %s não responde pelo worktree da linha; confira o arquivo .git dela' % wt)

    def require_clean(self, lane):
        self.own_git(self.worktree(lane))
        if git(self.worktree(lane), 'status', '--porcelain', '--ignore-submodules=none', check=True).stdout.strip():
            raise LaneError('há alteração sem commit em %s' % lane['worktree'])

    def lock_dir(self, resource):
        return os.path.join(self.state, 'locks', resource + '.lock')

    def owner(self, lock):
        try:
            with open(os.path.join(lock, 'owner'), encoding='utf-8') as f:
                return f.read().strip().split('|')
        except OSError:
            return None

    def take(self, lock, who, detail=''):
        self._ensure()
        try:
            os.mkdir(lock)
        except FileExistsError:
            o = self.owner(lock)
            return 'held' if o and o[0] == who else ''
        with open(os.path.join(lock, 'owner'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('%s|%s|%s\n' % (who, now(), detail))
        return 'new'

    def drop(self, lock):
        shutil.rmtree(lock, ignore_errors=True)

    def describe_lock(self, label, lock):
        if not os.path.isdir(lock):
            return '%s: livre' % label
        o = self.owner(lock)
        if not o:
            return '%s: presa sem dono (trava órfã; break-lock com o motivo)' % label
        age = int(time.time() - os.path.getmtime(os.path.join(lock, 'owner')))
        return '%s: %s há %d min%s' % (label, ' · '.join(x for x in o if x), age // 60,
                                      ' (suspeita)' if age > SUSPECT_AFTER_S else '')

    def with_queue(self, fn):
        self._ensure()
        guard = os.path.join(self.state, 'queue.lock')
        for _ in range(QUEUE_TRIES):
            try:
                os.mkdir(guard)
                break
            except FileExistsError:
                time.sleep(0.1)
        else:
            raise LaneError('fila ocupada; tente de novo')
        try:
            names = self.queue()
            fn(names)
            with open(self.queue_file + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
                f.write(''.join(n + '\n' for n in names))
            os.replace(self.queue_file + '.tmp', self.queue_file)
        finally:
            os.rmdir(guard)

    def queue(self):
        try:
            with open(self.queue_file, encoding='utf-8') as f:
                return [l.strip() for l in f if l.strip()]
        except OSError:
            return []


def cmd_open(L, name, submodule=None):
    if not NAME.match(name or ''):
        raise LaneError('nome de linha inválido: use minúsculas, dígitos e hífen')
    if name in RESERVED_NAMES:
        raise LaneError('o nome %s se confunde com a raiz; escolha outro' % name)
    if L.get(name) and L.get(name)['status'] != CLOSED:
        raise LaneError('linha %s já existe' % name)
    for other in L.active():
        if submodule and other.get('submodule') == submodule:
            raise LaneError('submódulo já está na linha %s' % other['name'])
    wt_rel = '%s/%s' % (WORKTREES, name)
    wt = os.path.join(L.root, wt_rel)
    branch = 'lane/%s' % name
    exclude = os.path.join(L.common, 'info', 'exclude')
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    text = open(exclude, encoding='utf-8').read() if os.path.exists(exclude) else ''
    if WORKTREES + '/' not in text.splitlines():
        with open(exclude, 'a', encoding='utf-8', newline='\n') as f:
            f.write(('' if not text or text.endswith('\n') else '\n') + WORKTREES + '/\n')
    sparse = [p.strip('/') for p in L.config.get('sparse_exclude') or []]
    add = ['worktree', 'add', '-q'] + (['--no-checkout'] if sparse else []) + [wt, '-b', branch, L.root_branch]
    git(L.root, *add, check=True)
    try:
        if sparse:
            git(wt, 'sparse-checkout', 'set', '--no-cone', '/*', *['!/%s/' % p for p in sparse], check=True)
            git(wt, 'read-tree', '-mu', 'HEAD', check=True)
        if submodule:
            git(wt, 'submodule', 'update', '-q', '--init', submodule, check=True)
            sub_branch = out(wt, 'config', '-f', '.gitmodules', '--get', 'submodule.%s.branch' % submodule)
            if sub_branch:
                git(os.path.join(wt, submodule), 'checkout', '-q', sub_branch, check=True)
    except LaneError as e:
        git(L.root, 'worktree', 'remove', '--force', wt)
        if os.path.exists(wt):
            shutil.rmtree(wt, ignore_errors=True)
        git(L.root, 'worktree', 'prune')
        git(L.root, 'branch', '-q', '-D', branch)
        raise LaneError('abertura de %s desfeita: o worktree ou o submódulo não montou (%s)' % (name, e))
    L.save({'name': name, 'branch': branch, 'worktree': wt_rel, 'submodule': submodule or '',
            'status': OPEN, 'opened_at': now(), 'reservations': [], 'objects': {}})
    L.event(name, 'open', submodule or '')
    return 'linha %s aberta em %s\nabra a sessão com: cd "%s" && claude' % (name, wt, wt)


def has_work(L, lane):
    wt = L.worktree(lane)
    if os.path.isdir(wt) and os.listdir(wt):
        L.own_git(wt)
        if git(wt, 'status', '--porcelain', '--ignore-submodules=none', check=True).stdout.strip():
            return True
    if not out(L.root, 'rev-parse', '-q', '--verify', 'refs/heads/' + lane['branch']):
        return False
    ahead = git(L.root, 'rev-list', '--count', '%s..%s' % (L.root_branch, lane['branch']), check=True)
    return int(ahead.stdout.strip()) > 0


def remove_worktree(L, wt):
    if git(L.root, 'worktree', 'remove', '--force', wt).returncode == 0:
        return
    git(L.root, 'worktree', 'prune')
    listed = out(L.root, 'worktree', 'list', '--porcelain') or ''
    if any(norm(l[9:]) == norm(wt) for l in listed.splitlines() if l.startswith('worktree ')):
        raise LaneError('o worktree %s não saiu do git' % wt)
    shutil.rmtree(wt, ignore_errors=True)


def cmd_close(L, name):
    lane = L.lane(name, OPEN, CONFIRMED)
    wt = L.worktree(lane)
    if has_work(L, lane):
        raise LaneError('linha tem trabalho não entregue')
    if os.path.isdir(wt) and os.listdir(wt):
        git(wt, 'submodule', 'deinit', '-q', '-f', '--all')
        remove_worktree(L, wt)
    else:
        git(L.root, 'worktree', 'prune')
    if out(L.root, 'rev-parse', '-q', '--verify', 'refs/heads/' + lane['branch']):
        git(L.root, 'branch', '-q', '-D', lane['branch'], check=True)
    lane.update(status=CLOSED, objects={})
    L.save(lane)
    L.event(name, 'close')
    msg = 'linha %s fechada' % name
    if os.path.exists(wt):
        msg += '\na pasta %s ficou: está em uso; feche a sessão aberta nela e apague a pasta vazia' % lane['worktree']
    return msg


def cmd_reopen(L, name):
    lane = L.lane(name, CONFIRMED)
    wt = L.worktree(lane)
    r = git(wt, 'merge', '-q', '--no-edit', L.root_branch)
    if r.returncode != 0:
        raise LaneError(merge_failure(wt, r, L.root_branch, 'resolva no worktree e rode reopen de novo'))
    lane['status'] = OPEN
    L.save(lane)
    L.event(name, 'reopen')
    return 'linha %s reaberta sobre a %s' % (name, L.root_branch)


def _int(text, what):
    if not re.match(r'^\d+$', str(text or '')):
        raise LaneError('%s precisa ser inteiro positivo: %r' % (what, text))
    value = int(str(text), 10)
    if value <= 0:
        raise LaneError('%s precisa ser maior que zero' % what)
    return value


def _reserved(L, kind, scope):
    return [(r['value'], l['name']) for l in L.active() for r in l.get('reservations', [])
            if r['type'] == kind and r['scope'] == scope]


def _file_numbers(L, folder, ignore):
    names = out(L.root, 'ls-tree', '--name-only', L.root_branch, '--', folder.rstrip('/') + '/') or ''
    nums = []
    for n in names.splitlines():
        m = re.match(r'^(\d+)', n.rsplit('/', 1)[-1])
        if m:
            v = int(m.group(1), 10)
            if not any(lo <= v <= hi for lo, hi in ignore):
                nums.append(v)
    return nums


def _series_numbers(L, spec):
    text = out(L.root, 'show', '%s:%s' % (L.root_branch, spec['file'])) or ''
    return [int(m, 10) for m in re.findall(spec['pattern'], text, re.M)]


def cmd_reserve(L, name, key, args):
    lane = L.lane(name)
    specs = L.config.get('reservations') or {}
    spec = specs.get(key)
    if not spec:
        raise LaneError('reserva desconhecida: %s; as do projeto são %s'
                        % (key, ', '.join(sorted(specs)) or 'nenhuma (lanes.reservations)'))
    kind = spec.get('type')
    got = []
    if kind == 'file':
        qty = _int(args[0] if args else '1', 'quantidade')
        step = _int(spec.get('step', 1), 'passo')
        folder = spec['dir']
        ignore = [tuple(r) for r in spec.get('ignore', [])]
        top = max(_file_numbers(L, folder, ignore) + [v for v, _ in _reserved(L, key, folder)] + [0])
        for _ in range(qty):
            top += step
            got.append(top)
        scope = folder
    elif kind == 'series':
        if not args:
            raise LaneError('a reserva %s pede a série e a quantidade' % key)
        series = args[0]
        if not re.match(r'^\d+$', series):
            raise LaneError('série precisa ser só dígitos: %r' % series)
        qty = _int(args[1] if len(args) > 1 else '1', 'quantidade')
        free = _int(spec.get('digits', 5), 'dígitos') - len(series)
        if free < 1:
            raise LaneError('série %s longa demais' % series)
        lo = int(series, 10) * 10 ** free
        hi = lo + 10 ** free - 1
        used = [v for v in _series_numbers(L, spec) + [v for v, _ in _reserved(L, key, series)] if lo <= v <= hi]
        top = max(used + [lo - 1])
        for _ in range(qty):
            top += 1
            if top > hi:
                raise LaneError('série %s esgotada' % series)
            got.append(top)
        scope = series
    elif kind == 'claim':
        if not args:
            raise LaneError('a reserva %s pede o valor' % key)
        value = args[0]
        for v, owner in _reserved(L, key, '-'):
            same = int(v, 10) == int(value, 10) if v.isdigit() and value.isdigit() else v == value
            if same:
                if owner == name:
                    return v
                raise LaneError('%s %s reivindicado pela linha %s' % (key, value, owner))
        got.append(value)
        scope = '-'
    else:
        raise LaneError('tipo de reserva %r em lanes.reservations.%s: use file, series ou claim' % (kind, key))
    lane['reservations'] += [{'type': key, 'scope': scope, 'value': v} for v in got]
    L.save(lane)
    L.event(name, 'reserve', '%s %s' % (key, ' '.join(map(str, got))))
    return '\n'.join(map(str, got))


def cmd_check(L, name):
    L.require_no_shared(L.lane(name))
    return 'linha %s não toca compartilhado' % name


def cmd_receive(L, name):
    L.lane(name)
    o = L.owner(L.lock_dir('delivery'))
    if not o or o[0] != name:
        raise LaneError('a trava de entrega é de %s' % (o[0] if o else 'ninguém'))
    lane = L.lane(name, DELIVERING)
    if out(L.root, 'rev-parse', lane['branch']) != lane.get('commit_lane'):
        raise LaneError('a linha andou depois do preparo: na linha, rode prepare --continue')
    if out(L.root, 'branch', '--show-current') != L.root_branch:
        raise LaneError('a raiz precisa estar na %s' % L.root_branch)
    if out(L.root, 'status', '--porcelain', '--untracked-files=no'):
        raise LaneError('a raiz tem alteração sem commit')
    if git(L.root, 'merge-base', '--is-ancestor', L.root_branch, lane['branch']).returncode != 0:
        raise LaneError('a %s andou depois do preparo: na linha, rode sync e depois prepare --continue'
                        % L.root_branch)
    merge = git(L.root, 'merge', '-q', '--no-ff', '--no-commit', lane['branch'])
    if merge.returncode != 0:
        git(L.root, 'merge', '--abort')
        raise LaneError('o merge de %s falhou e foi desfeito: %s'
                        % (lane['branch'], (merge.stderr or merge.stdout).strip()))
    L.event(name, 'receive')
    return ('merge de %s sem commit na raiz: aplique %s, remova o pacote e faça o commit; depois, received %s'
            % (lane['branch'], DELIVERY.format(name=name), name))


def cmd_received(L, name):
    lane = L.lane(name, DELIVERING)
    if out(L.root, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'):
        raise LaneError('merge sem commit na raiz')
    if git(L.root, 'merge-base', '--is-ancestor', lane['commit_lane'], L.root_branch).returncode != 0:
        raise LaneError('o commit da linha não está na %s' % L.root_branch)
    if git(L.root, 'cat-file', '-e', '%s:%s' % (L.root_branch, DELIVERY.format(name=name))).returncode == 0:
        raise LaneError('pacote não removido: %s ainda está na %s' % (DELIVERY.format(name=name), L.root_branch))
    lane.update(status=RECEIVED, commit_root=out(L.root, 'rev-parse', L.root_branch), objects={})
    L.save(lane)
    L.event(name, 'received', lane['commit_root'])
    return 'linha %s recebida em %s; a linha roda confirm' % (name, lane['commit_root'])


def cmd_withdraw(L, name, reason):
    if not reason:
        raise LaneError('withdraw pede o motivo')
    lane = L.lane(name, QUEUED, DELIVERING)
    L.with_queue(lambda q: q.remove(name) if name in q else None)
    lock = L.lock_dir('delivery')
    o = L.owner(lock)
    if o and o[0] == name:
        L.drop(lock)
    lane['status'] = OPEN
    L.save(lane)
    L.event(name, 'withdraw', reason)
    return 'linha %s retirada da fila e de volta a aberta' % name


def cmd_break_lock(L, which, reason):
    if not reason:
        raise LaneError('break-lock pede o motivo')
    if which != 'delivery' and which not in (L.config.get('resources') or []):
        raise LaneError('trava desconhecida: use delivery ou um recurso de lanes.resources')
    lock = L.lock_dir(which)
    if not os.path.isdir(lock):
        raise LaneError('a trava %s já está livre' % which)
    L.drop(lock)
    L.event('-', 'break-lock', '%s %s' % (which, reason))
    return 'trava %s removida' % which


def cmd_sync(L, lane):
    wt = L.worktree(lane)
    r = git(wt, 'merge', '-q', '--no-edit', L.root_branch)
    if r.returncode != 0:
        raise LaneError(merge_failure(wt, r, L.root_branch,
                                      'resolva no worktree guardando o que a raiz decidiu e faça o commit'))
    L.event(lane['name'], 'sync', out(L.root, 'rev-parse', '--short', L.root_branch))
    return 'linha %s atualizada com a %s' % (lane['name'], L.root_branch)


def missing_sections(L, lane):
    text = out(L.root, 'show', '%s:%s' % (lane['branch'], DELIVERY.format(name=lane['name'])))
    if text is None:
        return None
    heads = {h.strip() for h in re.findall(r'^#+\s+(.+?)\s*$', text, re.M)}
    return [s for s in DELIVERY_SECTIONS if s not in heads]


def cmd_deliver(L, lane):
    name = lane['name']
    L.lane(name, OPEN)
    L.require_clean(lane)
    missing = missing_sections(L, lane)
    if missing is None:
        raise LaneError('falta %s com o pacote para a raiz' % DELIVERY.format(name=name))
    if missing:
        raise LaneError('%s sem as seções: %s' % (DELIVERY.format(name=name), ', '.join(missing)))
    L.require_no_shared(lane)
    L.require_submodules_pushed(lane)
    L.with_queue(lambda q: q.append(name) if name not in q else None)
    lane['status'] = QUEUED
    L.save(lane)
    L.event(name, 'deliver')
    return 'linha %s na fila, posição %d' % (name, L.queue().index(name) + 1)


def _register_prepare(L, lane):
    L.require_no_shared(lane)
    L.require_submodules_pushed(lane)
    lane.update(status=DELIVERING, commit_lane=out(L.root, 'rev-parse', lane['branch']))
    L.save(lane)
    L.event(lane['name'], 'prepare', lane['commit_lane'])
    return 'linha %s pronta para a raiz: na raiz, receive %s' % (lane['name'], lane['name'])


def cmd_prepare(L, lane, cont=False):
    name = lane['name']
    wt = L.worktree(lane)
    lock = L.lock_dir('delivery')
    if cont:
        L.lane(name, QUEUED, DELIVERING)
        o = L.owner(lock)
        if not o or o[0] != name:
            raise LaneError('a trava de entrega não é de %s' % name)
        if out(wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD'):
            raise LaneError('merge em andamento: conclua o commit no worktree')
        L.require_clean(lane)
        if git(L.root, 'merge-base', '--is-ancestor', L.root_branch, lane['branch']).returncode != 0:
            raise LaneError('a linha ainda não tem a %s: rode prepare sem --continue' % L.root_branch)
        return _register_prepare(L, lane)
    L.lane(name, QUEUED)
    q = L.queue()
    if not q or q[0] != name:
        raise LaneError('a vez é de %s' % (q[0] if q else 'ninguém'))
    L.require_clean(lane)
    L.require_no_shared(lane)
    L.require_submodules_pushed(lane)
    if not L.take(lock, name):
        o = L.owner(lock)
        raise LaneError('trava de entrega é de %s' % (o[0] if o else 'ninguém (trava órfã)'))
    r = git(wt, 'merge', '-q', '--no-edit', L.root_branch)
    if r.returncode != 0:
        L.event(name, 'conflict')
        raise LaneError(merge_failure(wt, r, L.root_branch, 'resolva no worktree, faça o commit e rode prepare '
                                      '--continue'))
    return _register_prepare(L, lane)


def cmd_confirm(L, lane):
    name = lane['name']
    L.lane(name, RECEIVED)
    if git(L.root, 'merge-base', '--is-ancestor', lane['commit_lane'], L.root_branch).returncode != 0:
        raise LaneError('o commit da linha não está na %s' % L.root_branch)
    lock = L.lock_dir('delivery')
    o = L.owner(lock)
    if o and o[0] == name:
        L.drop(lock)
    L.with_queue(lambda q: q.remove(name) if name in q else None)
    lane['status'] = CONFIRMED
    L.save(lane)
    L.event(name, 'confirm')
    return 'linha %s confirmada na %s; na raiz, close %s ou reopen %s' % (name, L.root_branch, name, name)


def cmd_lock(L, resource, action, args):
    if resource not in (L.config.get('resources') or []):
        raise LaneError('recurso %s não declarado em lanes.resources' % resource)
    who = L.caller()
    if who is None:
        raise LaneError('lock roda na raiz ou no worktree de uma linha aberta')
    lock = L.lock_dir(resource)
    if action == 'take':
        if len(args) < 2:
            raise LaneError('lock take pede a descrição e ao menos um objeto')
        desc, objects = args[0], args[1:]
        got = L.take(lock, who, desc)
        if not got:
            o = L.owner(lock)
            raise LaneError('%s em uso por %s' % (resource, '%s: %s' % (o[0], o[2]) if o and len(o) > 2
                                                   else 'ninguém (trava órfã)'))
        for obj in objects:
            for other in L.active():
                if other['name'] != who and obj in other.get('objects', {}).get(resource, []):
                    if got == 'new':
                        L.drop(lock)
                    raise LaneError('%s aplicado pela linha %s' % (obj, other['name']))
        if who != 'root':
            lane = L.get(who)
            mine = lane.setdefault('objects', {}).setdefault(resource, [])
            mine += [o for o in objects if o not in mine]
            L.save(lane)
        L.event(who, 'lock-take', '%s %s: %s' % (resource, desc, ' '.join(objects)))
        return '%s com %s: %s' % (resource, who, desc)
    if action == 'release':
        if not os.path.isdir(lock):
            return '%s já está livre' % resource
        o = L.owner(lock)
        if not o or o[0] != who:
            raise LaneError('a trava %s é de %s' % (resource, o[0] if o else 'ninguém (trava órfã)'))
        L.drop(lock)
        L.event(who, 'lock-release', resource)
        return '%s livre' % resource
    raise LaneError('lock pede take ou release')


def cmd_status(L, name=None):
    if name:
        lane = L.get(name)
        if not lane:
            raise LaneError('linha %s não existe' % name)
        return json.dumps(lane, ensure_ascii=False, indent=2)
    lines = ['raiz: %s · branch %s' % (L.root, L.root_branch), 'linhas:']
    lines += ['  %s: %s' % (l['name'], l['status']) for l in L.active()] or ['  nenhuma aberta']
    lines.append(L.describe_lock('trava de entrega', L.lock_dir('delivery')))
    for res in L.config.get('resources') or []:
        lines.append(L.describe_lock('trava %s' % res, L.lock_dir(res)))
    lines.append('fila:')
    lines += ['  %s (%s)' % (n, (L.get(n) or {}).get('status', '?')) for n in L.queue()] or ['  vazia']
    return '\n'.join(lines)


ROOT_CMDS = ('open', 'reserve', 'check', 'receive', 'received', 'withdraw', 'close', 'reopen', 'break-lock')
LANE_CMDS = ('sync', 'deliver', 'prepare', 'confirm')


def run(argv, cwd='.'):
    sub, args = argv[0], argv[1:]
    L = Lanes(cwd)
    if sub == 'status':
        return cmd_status(L, args[0] if args else None)
    if sub == 'shared':
        return '\n'.join(L.shared_patterns())
    if sub == 'lock':
        if len(args) < 2:
            raise LaneError('uso: lock <recurso> take <descrição> <objeto>... | lock <recurso> release')
        return cmd_lock(L, args[0], args[1], args[2:])
    if sub in ROOT_CMDS:
        L.require_root(sub)
        if sub == 'withdraw':
            return cmd_withdraw(L, args[0] if args else '', ' '.join(args[1:]))
        if sub == 'break-lock':
            return cmd_break_lock(L, args[0] if args else '', ' '.join(args[1:]))
        if not args:
            raise LaneError('%s pede o nome da linha' % sub)
        if sub == 'open':
            sm = None
            if '--submodule' in args:
                i = args.index('--submodule')
                sm = args[i + 1] if i + 1 < len(args) else ''
                if not sm:
                    raise LaneError('--submodule pede o caminho do submódulo')
            return cmd_open(L, args[0], sm)
        if sub == 'reserve':
            if len(args) < 2:
                raise LaneError('reserve pede a linha e a reserva')
            return cmd_reserve(L, args[0], args[1], args[2:])
        return {'check': cmd_check, 'receive': cmd_receive, 'received': cmd_received,
                'close': cmd_close, 'reopen': cmd_reopen}[sub](L, args[0])
    if sub in LANE_CMDS:
        lane = L.require_lane(sub)
        if sub == 'prepare':
            return cmd_prepare(L, lane, '--continue' in args)
        return {'sync': cmd_sync, 'deliver': cmd_deliver, 'confirm': cmd_confirm}[sub](L, lane)
    raise LaneError('subcomando desconhecido: %s' % sub)


def main(argv, cwd='.'):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__.strip())
        return 2 if not argv else 0
    if argv[0] == 'role':
        kind, detail = role(argv[1] if len(argv) > 1 else cwd)
        if kind == 'raiz':
            print('raiz: %s' % detail)
            return 0
        print('linha %s: só a raiz escreve nos compartilhados; o que iria para eles vai para o %s'
              % (detail, DELIVERY.format(name=detail)))
        return 1
    try:
        print(run(argv, cwd))
        return 0
    except LaneError as e:
        print('lanes: %s' % e, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
