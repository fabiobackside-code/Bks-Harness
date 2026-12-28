#!/usr/bin/env python3
"""BRIEF do projeto: estrutura, aprovação, defasagem e quando sugerir o canonize antes. Sem modelo.

Uso:
  brief.py check REPO      confere docs/BRIEF.md; sai 1 com a lista do que falta
  brief.py approve REPO    grava status aprovado; recusa com pergunta sem decisão ou estrutura falha
  brief.py stale REPO      sai 1 quando o CONTEXT ou um ADR passou do que o BRIEF leu
  brief.py deep REPO       sai 1 quando o material pede o /bkhar:canonize antes do /bkhar:shape
Opção --json em todos.
"""
import datetime
import glob
import io
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import context_intake  # noqa: E402

SECTIONS = ('Contexto', 'Escopo e critérios de aceite', 'Fases', 'Arquitetura', 'Suposições', 'Perguntas')
STATES = ('rascunho', 'aprovado')
MAX_QUESTIONS = 5
DEEP_TOKENS = 80000
CONTEXT_PATHS = ('docs/CONTEXT.md', 'docs/canonical/CONTEXT.md')
FRONT = re.compile(r'^---\r?\n(.*?)\r?\n---\r?\n?', re.S)
PLACEHOLDER = re.compile(r'(^|[\s|(])\.\.\.(?=[\s|).]|$)')
ASSUMPTION = re.compile(r'^\|\s*(S\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|')
SCENARIO_ROW = re.compile(r'^\|\s*\|\s*Cen[aá]rio:\s*\S')
QUESTION = re.compile(r'^###\s+(P\d+)\b')
DECISION = re.compile(r'^Decis[aã]o:')
DELIVERED = re.compile(r'\bentregue\b', re.I)
PHASE_ROW = re.compile(r'^\|\s*(\d+)\s*\|')
QUESTION_LIKE = re.compile(r'^#{1,6}\s*\**\s*P\s*\d+', re.I)
ADR_NUM = re.compile(r'ADR-(\d+)')


def brief_path(repo):
    return os.path.join(repo, 'docs', 'BRIEF.md')


def _read(path):
    with io.open(path, encoding='utf-8') as fh:
        return fh.read()


def front(text):
    m = FRONT.match(text)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(':')
        if sep and not line.startswith((' ', '\t', '-')):
            out[k.strip()] = v.split('#')[0].strip().strip('"\'').strip()
    return out


def headings(text):
    """Títulos de nível 2 na ordem do arquivo, repetidos inclusive."""
    return [l[3:].strip() for l in FRONT.sub('', text, count=1).splitlines() if l.startswith('## ')]


def sections(text):
    """{título de nível 2: corpo}, na ordem em que aparecem."""
    body = FRONT.sub('', text, count=1)
    out, name, lines = {}, None, []
    for line in body.splitlines():
        if line.startswith('## '):
            if name is not None:
                out[name] = '\n'.join(lines).strip()
            name, lines = line[3:].strip(), []
        elif name is not None:
            lines.append(line)
    if name is not None:
        out[name] = '\n'.join(lines).strip()
    return out


def _int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _context_version(value):
    if value == 'nenhum':
        return 0
    m = re.fullmatch(r'v?(\d+)', value or '')
    return int(m.group(1)) if m else None


def _norm(text):
    return unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode('ascii').strip().lower()


def _yes_no(value):
    v = _norm(value)
    if v.startswith('sim'):
        return 'sim'
    if v.startswith('nao'):
        return 'nao'
    return None


def questions(sec):
    """[(id, corpo)] das perguntas da seção Perguntas."""
    out, cur, lines = [], None, []
    for line in sec.splitlines():
        m = QUESTION.match(line)
        if m:
            if cur:
                out.append((cur, '\n'.join(lines)))
            cur, lines = m.group(1), []
        elif cur:
            lines.append(line)
    if cur:
        out.append((cur, '\n'.join(lines)))
    return out


def _decided(body):
    m = re.search(r'^Decis[aã]o:[ \t]*(.*)$', body, re.M)
    return bool(m and m.group(1).strip() and not PLACEHOLDER.search(' ' + m.group(1).strip()))


def check_text(text):
    problems = []
    fm = front(text)
    if fm.get('tipo') != 'brief':
        problems.append('frontmatter: `tipo: brief` ausente')
    if _int(fm.get('versao')) is None or _int(fm.get('versao')) < 1:
        problems.append('frontmatter: `versao` precisa ser inteiro a partir de 1')
    if fm.get('status') not in STATES:
        problems.append('frontmatter: `status` precisa ser %s' % ' ou '.join(STATES))
    if _context_version(fm.get('fonte_contexto')) is None:
        problems.append('frontmatter: `fonte_contexto` precisa ser `nenhum` ou `vN`')
    if _int(fm.get('adr_ate')) is None:
        problems.append('frontmatter: `adr_ate` precisa ser o número do último ADR lido (0 sem ADR)')
    try:
        datetime.date.fromisoformat(fm.get('atualizado', ''))
    except ValueError:
        problems.append('frontmatter: `atualizado` precisa ser AAAA-MM-DD')

    sec = sections(text)
    names = list(sec)
    seen = headings(text)
    for s in SECTIONS:
        if seen.count(s) > 1:
            problems.append('seção repetida: ## %s' % s)
    for s in SECTIONS:
        if s not in sec:
            problems.append('seção ausente: ## %s' % s)
    present = [n for n in names if n in SECTIONS]
    if present != [s for s in SECTIONS if s in sec]:
        problems.append('seções fora da ordem: %s' % ' → '.join(SECTIONS))
    for s in SECTIONS:
        for line in sec.get(s, '').splitlines():
            if PLACEHOLDER.search(line) and not DECISION.match(line):
                problems.append('## %s: trecho do modelo não preenchido: %s' % (s, line.strip()[:80]))
                break

    if 'Contexto' in sec and len(re.sub(r'\s+', ' ', sec['Contexto'])) < 80:
        problems.append('## Contexto: curto demais para se ler sozinho')
    if 'Escopo e critérios de aceite' in sec and not re.search(r'\bCA-\d+', sec['Escopo e critérios de aceite']):
        problems.append('## Escopo e critérios de aceite: nenhum critério CA-NN')
    defined_ca = set(re.findall(r'\bCA-\d+', sec.get('Escopo e critérios de aceite', '')))
    rows = [l for l in sec.get('Fases', '').splitlines() if PHASE_ROW.match(l.strip())]
    if 'Fases' in sec and not rows:
        problems.append('## Fases: nenhuma fase na tabela')
    for row in rows:
        phase = PHASE_ROW.match(row.strip()).group(1)
        cited = set(re.findall(r'\bCA-\d+', row))
        if not cited and not DELIVERED.search(row):
            problems.append('fase %s: não cita nenhum CA nem está marcada como entregue' % phase)
        for ca in sorted(cited - defined_ca):
            problems.append('fase %s: cita %s, que não existe no escopo' % (phase, ca))
    if 'Arquitetura' in sec and not re.search(r'^```|!\[', sec['Arquitetura'], re.M):
        problems.append('## Arquitetura: sem diagrama')

    lines = sec.get('Suposições', '').splitlines()
    for i, line in enumerate(lines):
        m = ASSUMPTION.match(line.strip())
        if not m:
            continue
        sid, _, source, rev = (g.strip() for g in m.groups())
        if not source:
            problems.append('%s: sem fonte; escreva `sem fonte` quando não houver' % sid)
        answer = _yes_no(rev)
        if answer is None:
            problems.append('%s: `Reversível?` precisa ser sim ou não' % sid)
        elif answer == 'nao' and _norm(source).startswith('sem fonte'):
            problems.append('%s: irreversível e sem fonte; vira pergunta' % sid)
        if not (i + 1 < len(lines) and SCENARIO_ROW.match(lines[i + 1].strip())):
            problems.append('%s: falta a linha de cenário logo abaixo' % sid)

    qs = questions(sec.get('Perguntas', ''))
    in_question = False
    for line in sec.get('Perguntas', '').splitlines():
        if QUESTION.match(line):
            in_question = True
        elif QUESTION_LIKE.match(line):
            problems.append('## Perguntas: título fora do formato `### P<n> — título`: %s' % line.strip()[:60])
        elif DECISION.match(line) and not in_question:
            problems.append('## Perguntas: `Decisão:` fora de uma pergunta `### P<n>`')
    if len(qs) > MAX_QUESTIONS:
        problems.append('## Perguntas: %d perguntas; o teto é %d' % (len(qs), MAX_QUESTIONS))
    for qid, body in qs:
        if not re.search(r'^Cen[aá]rio:\s*\S', body, re.M):
            problems.append('%s: sem cenário' % qid)
        if not re.search(r'^Recomenda[cç][aã]o:\s*\S', body, re.M):
            problems.append('%s: sem recomendação' % qid)
        if len(re.findall(r'^\s*[-*]\s+\*\*Op[cç][aã]o\b', body, re.M)) < 2:
            problems.append('%s: precisa de pelo menos duas opções `- **Opção X — ...**`' % qid)
        if not re.search(r'^Decis[aã]o:', body, re.M):
            problems.append('%s: sem a linha `Decisão:`' % qid)
    return problems


def open_questions(text):
    return [qid for qid, body in questions(sections(text).get('Perguntas', '')) if not _decided(body)]


def check(repo):
    path = brief_path(repo)
    if not os.path.isfile(path):
        return ['docs/BRIEF.md não existe (/bkhar:shape)']
    text = _read(path)
    problems = check_text(text)
    fm = front(text)
    read_adr, now_adr = _int(fm.get('adr_ate')), last_adr(repo)
    if read_adr is not None and read_adr > now_adr:
        problems.append('frontmatter: `adr_ate: %d`, mas o maior ADR do projeto é o %d' % (read_adr, now_adr))
    read_ctx, now_ctx = _context_version(fm.get('fonte_contexto')), context_version(repo)
    if read_ctx and now_ctx is not None and read_ctx > now_ctx:
        problems.append('frontmatter: `fonte_contexto: v%d`, mas o CONTEXT está na v%d' % (read_ctx, now_ctx))
    return problems


def approve(repo, today=None):
    problems = check(repo)
    if problems:
        return problems
    path = brief_path(repo)
    text = _read(path)
    pending = open_questions(text)
    if pending:
        return ['pergunta sem decisão: %s' % ', '.join(pending)]
    m = FRONT.match(text)
    head = m.group(1)
    head = re.sub(r'^status:.*$', 'status: aprovado', head, flags=re.M)
    head = re.sub(r'^atualizado:.*$', 'atualizado: %s' % (today or datetime.date.today().isoformat()), head, flags=re.M)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('---\n%s\n---\n' % head + text[m.end():])
    return []


def last_adr(repo):
    nums = [int(n) for f in glob.glob(os.path.join(repo, 'decisions', 'ADR-*.md'))
            for n in ADR_NUM.findall(os.path.basename(f))[:1]]
    return max(nums) if nums else 0


def context_path(repo):
    """Caminho do CONTEXT: o de `docs/`, ou o antigo de `docs/canonical/` enquanto o projeto não migra."""
    for rel in CONTEXT_PATHS:
        path = os.path.join(repo, *rel.split('/'))
        if os.path.isfile(path):
            return path
    return os.path.join(repo, *CONTEXT_PATHS[0].split('/'))


def context_version(repo):
    """Versão do CONTEXT; 0 sem arquivo, None com arquivo de versão ilegível."""
    path = context_path(repo)
    if not os.path.isfile(path):
        return 0
    return _context_version(front(_read(path)).get('version'))


def stale(repo):
    path = brief_path(repo)
    if not os.path.isfile(path):
        return []
    fm = front(_read(path))
    reasons = []
    read_ctx, now_ctx = _context_version(fm.get('fonte_contexto')) or 0, context_version(repo)
    if now_ctx is None:
        reasons.append('CONTEXT sem `version` legível; não dá para saber se o BRIEF está em dia')
    elif now_ctx > read_ctx:
        reasons.append('CONTEXT na v%d; o BRIEF leu %s' % (now_ctx, fm.get('fonte_contexto') or 'nenhum'))
    read_adr, now_adr = _int(fm.get('adr_ate')) or 0, last_adr(repo)
    if now_adr > read_adr:
        reasons.append('ADR-%03d existe; o BRIEF leu até o ADR-%03d' % (now_adr, read_adr))
    return reasons


READING = (('material', ('docs/input', 'docs/design')), ('contexto', ('docs/CONTEXT.md', 'docs/canonical')),
           ('specs', ('specs',)), ('decisoes', ('decisions',)))


def reading(repo):
    """Tokens estimados por parte do que o shape lê."""
    out = {}
    for part, places in READING:
        total = 0
        for rel in places:
            path = os.path.join(repo, *rel.split('/'))
            if os.path.isdir(path):
                total += context_intake.scan(path)['tokens']
            elif os.path.isfile(path):
                total += context_intake.describe(path, rel)['tokens']
        out[part] = total
    return out


def deep(repo):
    """Motivos para rodar o /bkhar:canonize antes; o tamanho só conta o material bruto sem CONTEXT."""
    reasons = []
    parts = reading(repo)
    has_context = os.path.isfile(context_path(repo))
    tokens = parts['material']
    if not has_context and tokens > DEEP_TOKENS:
        reasons.append('material com ~%d tokens; uma passada do shape lê até ~%d' % (tokens, DEEP_TOKENS))
    legacy = os.path.join(repo, 'docs', 'input', 'legado')
    if not has_context and os.path.isdir(legacy) and any(os.scandir(legacy)):
        reasons.append('há documentação de legado em docs/input/legado/')
    return reasons, parts


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    as_json = '--json' in args
    args = [a for a in args if a != '--json']
    if len(args) != 2 or args[0] not in ('check', 'approve', 'stale', 'deep'):
        print(__doc__.strip())
        return 2
    cmd, repo = args[0], os.path.abspath(args[1])
    extra = {}
    if cmd == 'check':
        items = check(repo)
    elif cmd == 'approve':
        items = approve(repo)
    elif cmd == 'stale':
        items = stale(repo)
    else:
        items, extra['leitura'] = deep(repo)
    if as_json:
        print(json.dumps(dict(extra, comando=cmd, itens=items), ensure_ascii=False, indent=1))
    else:
        ok = {'check': 'BRIEF em ordem', 'approve': 'BRIEF aprovado',
              'stale': 'BRIEF em dia', 'deep': 'o /bkhar:shape lê o material direto'}[cmd]
        if cmd == 'stale' and not os.path.isfile(brief_path(repo)):
            ok = 'sem docs/BRIEF.md: nada a conferir (/bkhar:shape)'
        print('\n'.join('- %s' % i for i in items) if items else ok)
        if cmd == 'deep':
            print('leitura estimada: %s; total ~%d tokens' % (
                ', '.join('%s ~%d' % kv for kv in extra['leitura'].items()), sum(extra['leitura'].values())))
        if cmd == 'deep' and items:
            print('sugestão: rode o /bkhar:canonize antes do /bkhar:shape')
    return 1 if items else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
