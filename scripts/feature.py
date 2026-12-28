#!/usr/bin/env python3
"""Arquivo único da feature: FEAT, cenários e tasks num só, conferido e aprovado sem modelo.

Uso:
  feature.py check REPO ARQUIVO     sai 1 com a lista do que falta
  feature.py approve REPO ARQUIVO   grava status aprovada; recusa com check falho
  feature.py next-id REPO           o próximo T-NNN livre no projeto
Opção --json em todos.
"""
import datetime
import glob
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief  # noqa: E402

SECTIONS = ('Objetivo', 'Regras de negócio', 'Critérios de aceite', 'Fora de escopo', 'Cenários', 'Tasks')
STATES = ('rascunho', 'aprovada', 'em-execucao', 'entregue')
SLICES = ('esqueleto', 'incremento')
CLASSES = ('ferramenta', 'produto', 'sensivel')
CA = re.compile(r'\bCA-\d+(?:\.\d+)?')
CA_ITEM = re.compile(r'^\s*[-*]\s+\[[ xX]\]\s+(CA-\d+(?:\.\d+)?)', re.M)
SCENARIO = re.compile(r'^###\s+(C\d+)\b')
BORDER_ROW = re.compile(r'^\|\s*(B\d+)\s*\|')
TASK_ROW = re.compile(r'^\|\s*(T-\d+)\s*\|')
TASK_HEAD = re.compile(r'^###\s+(T-\d+)\b')
TASK_ID = re.compile(r'\bT-(\d+)\b')
RULE = re.compile(r'^\s*[-*]\s+(R\d+)\b', re.M)
EMPTY = ('', '—', '-', 'n/a', 'nenhuma', 'nenhum')


def _read(path):
    with io.open(path, encoding='utf-8') as fh:
        return fh.read()


def _cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def _base(ca):
    return ca.split('.')[0]


def scenarios(sec):
    """{C1: corpo} da seção Cenários, até o `### Bordas`."""
    out, cur, lines = {}, None, []
    for line in sec.splitlines():
        if line.startswith('### '):
            if cur:
                out[cur] = '\n'.join(lines)
            m = SCENARIO.match(line)
            cur, lines = (m.group(1) if m else None), []
        elif cur:
            lines.append(line)
    if cur:
        out[cur] = '\n'.join(lines)
    return out


def task_rows(sec):
    """[(id, células)] da tabela de tasks; a ordem das colunas é a do modelo."""
    return [(TASK_ROW.match(l.strip()).group(1), _cells(l)) for l in sec.splitlines() if TASK_ROW.match(l.strip())]


def _other_specs(repo, path):
    own = os.path.normcase(os.path.abspath(path))
    files = glob.glob(os.path.join(repo, 'specs', 'features', '*.md')) + glob.glob(os.path.join(repo, 'specs', 'tasks', '*.md'))
    return [f for f in files if os.path.normcase(os.path.abspath(f)) != own]


def _brief_facts(repo):
    """(CAs, fases) do BRIEF; None quando o projeto não tem BRIEF."""
    path = brief.brief_path(repo)
    if not os.path.isfile(path):
        return None
    sec = brief.sections(_read(path))
    cas = set(CA_ITEM.findall(sec.get('Escopo e critérios de aceite', '')))
    phases = {brief.PHASE_ROW.match(l.strip()).group(1) for l in sec.get('Fases', '').splitlines()
              if brief.PHASE_ROW.match(l.strip())}
    return cas, phases


def check_text(text, repo=None, path=None):
    problems = []
    fm = brief.front(text)
    if fm.get('tipo') != 'feature':
        problems.append('frontmatter: `tipo: feature` ausente')
    if not fm.get('nome'):
        problems.append('frontmatter: `nome` ausente')
    if brief._int(fm.get('fase')) is None:
        problems.append('frontmatter: `fase` precisa ser o número da fase do BRIEF')
    if fm.get('fatia') not in SLICES:
        problems.append('frontmatter: `fatia` precisa ser %s' % ' ou '.join(SLICES))
    if fm.get('status') not in STATES:
        problems.append('frontmatter: `status` precisa ser %s' % ', '.join(STATES))
    try:
        datetime.date.fromisoformat(fm.get('atualizado', ''))
    except ValueError:
        problems.append('frontmatter: `atualizado` precisa ser AAAA-MM-DD')

    sec = brief.sections(text)
    heads = brief.headings(text)
    for s in SECTIONS:
        if s not in sec:
            problems.append('seção ausente: ## %s' % s)
        elif heads.count(s) > 1:
            problems.append('seção repetida: ## %s' % s)
    present = [h for h in heads if h in SECTIONS]
    if present != [s for s in SECTIONS if s in sec]:
        problems.append('seções fora da ordem: %s' % ' → '.join(SECTIONS))
    for s in SECTIONS:
        for line in sec.get(s, '').splitlines():
            if brief.PLACEHOLDER.search(line):
                problems.append('## %s: trecho do modelo não preenchido: %s' % (s, line.strip()[:80]))
                break

    cas = set(CA_ITEM.findall(sec.get('Critérios de aceite', '')))
    if 'Critérios de aceite' in sec and not cas:
        problems.append('## Critérios de aceite: nenhum item `- [ ] CA-NN — ...`')
    rules = set(RULE.findall(sec.get('Regras de negócio', '')))

    scen = scenarios(sec.get('Cenários', ''))
    if 'Cenários' in sec and not scen:
        problems.append('## Cenários: nenhum cenário `### C<n>`')
    covered = set()
    for cid, body in scen.items():
        m = re.search(r'\*\*Crit[eé]rio:\*\*\s*(.+)', body)
        cited = set(CA.findall(m.group(1))) if m else set()
        if not cited:
            problems.append('%s: cenário sem critério de origem (`**Critério:** CA-NN`)' % cid)
        for ca in sorted(cited - cas):
            problems.append('%s: cita %s, que não está nos critérios de aceite da feature' % (cid, ca))
        covered |= cited & cas
    for ca in sorted(cas - covered):
        problems.append('%s: critério de aceite sem cenário' % ca)

    borders = set()
    for line in sec.get('Cenários', '').splitlines():
        m = BORDER_ROW.match(line.strip())
        if not m:
            continue
        borders.add(m.group(1))
        origin = _cells(line)[-1]
        if origin.lower() in EMPTY:
            problems.append('%s: borda sem origem (regra, critério ou dependência)' % m.group(1))
        for ref in re.findall(r'\bR\d+\b', origin):
            if ref not in rules:
                problems.append('%s: cita a regra %s, que não existe' % (m.group(1), ref))
        for ca in CA.findall(origin):
            if ca not in cas:
                problems.append('%s: cita %s, que não está nos critérios de aceite' % (m.group(1), ca))

    rows = task_rows(sec.get('Tasks', ''))
    if 'Tasks' in sec and not rows:
        problems.append('## Tasks: nenhuma task na tabela')
    own_ids = [tid for tid, _ in rows]
    for tid in sorted({t for t in own_ids if own_ids.count(t) > 1}):
        problems.append('%s: repetida na tabela' % tid)
    earlier = set()
    if repo:
        for f in _other_specs(repo, path or ''):
            earlier |= {'T-' + n for n in TASK_ID.findall(_read(f))}
        for tid in sorted(set(own_ids) & earlier):
            problems.append('%s: já existe noutra spec do projeto (use o feature.py next-id)' % tid)
    heads_t = {TASK_HEAD.match(l).group(1) for l in sec.get('Tasks', '').splitlines() if TASK_HEAD.match(l)}
    in_tasks = set()
    for tid, cells in rows:
        if len(cells) < 8:
            problems.append('%s: a tabela de tasks precisa das 8 colunas do modelo' % tid)
            continue
        klass, consumers, cited = cells[2].lower(), cells[5], cells[6]
        if klass not in CLASSES:
            problems.append('%s: classe `%s` fora de %s' % (tid, cells[2], ', '.join(CLASSES)))
        refs = re.findall(r'\b(T-\d+|C\d+)\b', consumers)
        if not refs:
            problems.append('%s: peça sem consumidor; diga a task ou o cenário que a usa' % tid)
        for ref in refs:
            if ref == tid:
                problems.append('%s: consumida por ela mesma' % tid)
            elif ref.startswith('T-') and ref not in own_ids and ref not in earlier:
                problems.append('%s: consumida por %s, que não existe nesta feature nem numa anterior' % (tid, ref))
            elif ref.startswith('C') and ref not in scen:
                problems.append('%s: consumida pelo cenário %s, que não existe' % (tid, ref))
        for ref in re.findall(r'\b([CB]\d+)\b', cited):
            if ref not in scen and ref not in borders:
                problems.append('%s: cita o cenário %s, que não existe' % (tid, ref))
            in_tasks.add(ref)
        if tid not in heads_t:
            problems.append('%s: falta o bloco `### %s` com a instrução' % (tid, tid))
    for cid in sorted(set(scen) - in_tasks, key=lambda c: int(c[1:])):
        problems.append('%s: cenário sem task' % cid)

    if repo:
        facts = _brief_facts(repo)
        if facts is not None:
            brief_cas, phases = facts
            for ca in sorted({_base(c) for c in cas} - brief_cas):
                problems.append('%s: não existe no docs/BRIEF.md' % ca)
            if brief._int(fm.get('fase')) is not None and fm.get('fase') not in phases:
                problems.append('fase %s: não existe no docs/BRIEF.md' % fm.get('fase'))
        if fm.get('fatia') == 'incremento' and not _other_specs(repo, path or ''):
            problems.append('primeira feature do projeto: `fatia: esqueleto`, o caminho que anda de ponta a ponta')
    return problems


def check(repo, path):
    if not os.path.isfile(path):
        return ['%s não existe' % path]
    return check_text(_read(path), repo, path)


def approve(repo, path, today=None):
    problems = check(repo, path)
    if problems:
        return problems
    text = _read(path)
    m = brief.FRONT.match(text)
    head = re.sub(r'^status:.*$', 'status: aprovada', m.group(1), flags=re.M)
    head = re.sub(r'^atualizado:.*$', 'atualizado: %s' % (today or datetime.date.today().isoformat()), head, flags=re.M)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('---\n%s\n---\n' % head + text[m.end():])
    return []


def next_id(repo):
    nums = [0]
    for f in glob.glob(os.path.join(repo, 'specs', '**', '*.md'), recursive=True) + \
            glob.glob(os.path.join(repo, 'outputs', 'GRAPH-*.json')):
        nums += [int(n) for n in TASK_ID.findall(_read(f))]
    return 'T-%03d' % (max(nums) + 1)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    as_json = '--json' in args
    args = [a for a in args if a != '--json']
    if not args or args[0] not in ('check', 'approve', 'next-id') or \
            len(args) != (2 if args[0] == 'next-id' else 3):
        print(__doc__.strip())
        return 2
    repo = os.path.abspath(args[1])
    if args[0] == 'next-id':
        nid = next_id(repo)
        print(json.dumps({'proximo': nid}) if as_json else nid)
        return 0
    path = os.path.abspath(args[2])
    items = check(repo, path) if args[0] == 'check' else approve(repo, path)
    if as_json:
        print(json.dumps({'comando': args[0], 'itens': items}, ensure_ascii=False, indent=1))
    else:
        print('\n'.join('- %s' % i for i in items) if items else
              ('feature em ordem' if args[0] == 'check' else 'feature aprovada'))
    return 1 if items else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
