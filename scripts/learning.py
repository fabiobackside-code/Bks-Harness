#!/usr/bin/env python3
"""Aprendizado candidato: propõe, filtra dado sensível, leva ao vault, promove e rejeita. Sem modelo.

Uso:
  learning.py propose [REPO] --type correction|learning|contradiction --rule TEXTO --evidence TEXTO --origin TEXTO
  learning.py propose [REPO] --type success --rule TEXTO --commit HASH --test TESTE --origin TEXTO
  learning.py propose [REPO] --type case --rule TEXTO --cause TEXTO --fix TEXTO --origin TEXTO [--contradicts PAGINA]
  learning.py propose [REPO] --type concept --rule TEXTO --evidence TEXTO --origin TEXTO
  learning.py propose [REPO] --type reverted --rule TEXTO --adr ADR-NNN --evidence MOTIVO --origin TEXTO
  learning.py suggest [REPO]                       casos do LEARNINGS.md e ADRs revertidos sem proposta
  learning.py list [REPO]
  learning.py export [REPO] [--vault DIR]          padrão: BKS_VAULT
  learning.py promote [REPO] --file F --scope project|vault|kit [--vault DIR] [--kit DIR]
  learning.py reject [REPO] --file F --reason TEXTO
  learning.py resolve [REPO] --file F --fix TEXTO   contradição corrigida no guia
  learning.py apply --file F --skill NOME [--kit DIR]     proposta para-eval no histórico da skill
  learning.py scrub --text TEXTO

Flag e valor de flag em inglês; o arquivo da proposta grava tipo e escopo em português.
"""
import argparse
import glob
import io
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import date, datetime, timezone

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

EXPERIENCE = ('sucesso', 'caso', 'conceito', 'revertida')
KINDS = ('correcao', 'aprendizado', 'contradicao') + EXPERIENCE
SCOPES = ('projeto', 'vault', 'kit')
TYPE_FLAG = {'correction': 'correcao', 'learning': 'aprendizado', 'contradiction': 'contradicao',
             'success': 'sucesso', 'case': 'caso', 'concept': 'conceito', 'reverted': 'revertida'}
COMMIT = re.compile(r'^[0-9a-f]{7,40}$')
ADR_ID = re.compile(r'^ADR-\d{1,4}$')
PAGE = re.compile(r'^experiencia/[a-z0-9][a-z0-9-]*\.md$')
REVERTED = ('superada', 'revertida', 'depreciada', 'cancelada')
SAFE_FILE = re.compile(r'^ADR-[A-Za-z0-9._-]+\.md$')
CONTROL = re.compile(r'[\x00-\x1f\x7f]')
SHELL = re.compile(r'[$`"\'\\;|&<>]')
INPUT_KEYS = ('type', 'rule', 'evidence', 'origin', 'commit', 'test', 'cause', 'fix', 'adr', 'contradicts')
SCOPE_FLAG = {'project': 'projeto', 'vault': 'vault', 'kit': 'kit'}
KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SENSITIVE = (
    ('e-mail', re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')),
    ('CPF', re.compile(r'\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b')),
    ('CNPJ', re.compile(r'\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b')),
    ('cartão', re.compile(r'\b(?:\d[ -]?){13,19}\b')),
    ('chave de API', re.compile(r'\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}')),
    ('token do GitHub', re.compile(r'\bgh[pousr]_[A-Za-z0-9]{20,}')),
    ('chave da AWS', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('senha', re.compile(r'(?i)\b(?:password|senha|pwd|secret|token)\s*[=:]\s*\S+')),
    ('chave privada', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('JWT', re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}')),
)


class LearningError(Exception):
    """Operação recusada: nada foi escrito."""


def scrub(text):
    return ['%s: %s' % (name, m.group(0)[:12] + '…') for name, rx in SENSITIVE for m in rx.finditer(text or '')]


def _display(text):
    """Título só para leitura: uma linha, sem caractere de controle, cortado."""
    return SHELL.sub('', CONTROL.sub('', _one_line(text)))[:120]


def _one_line(value):
    return ' '.join(str(value).split())


def _slug(text):
    s = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii').lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:48] or 'regra'


def meta(path):
    with io.open(path, encoding='utf-8') as fh:
        m = re.match(r'^---\n(.*?)\n---', fh.read(), re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, _, v = line.partition(':')
        out[k.strip()] = v.strip()
    return out


def _body(path):
    with io.open(path, encoding='utf-8') as fh:
        return re.sub(r'^---\n.*?\n---\n?', '', fh.read(), count=1, flags=re.S)


def _write(path, fields, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = '\n'.join('%s: %s' % (k, _one_line(v)) for k, v in fields.items() if v is not None)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('---\n%s\n---\n%s' % (head, body))
    return path


def _free(path):
    base, ext = os.path.splitext(path)
    n, out = 2, path
    while os.path.exists(out):
        out = '%s-%d%s' % (base, n, ext)
        n += 1
    return out


def _experience(kind, evidence, extra):
    """Campos próprios do tipo de experiência; recusa o tipo sem a evidência que o prova."""
    x = {k: _one_line(v) for k, v in (extra or {}).items() if v and _one_line(v)}
    if kind == 'sucesso':
        if not COMMIT.match(x.get('commit', '')) or not x.get('teste'):
            raise LearningError('sucesso pede --commit (hash) e --test (o teste que prova)')
        return {'commit': x['commit'], 'teste': x['teste']}, evidence or 'commit %s, teste %s' % (x['commit'], x['teste'])
    if kind == 'caso':
        if not x.get('causa') or not x.get('conserto'):
            raise LearningError('caso pede --cause e --fix')
        page = x.get('contradiz')
        if page and not PAGE.match(page):
            raise LearningError('--contradicts aponta experiencia/<tema>.md, não %r' % page)
        return {'causa': x['causa'], 'conserto': x['conserto'], 'contradiz': page}, \
            evidence or 'causa: %s; conserto: %s' % (x['causa'], x['conserto'])
    if kind == 'revertida':
        if not ADR_ID.match(x.get('adr', '')):
            raise LearningError('revertida pede --adr ADR-NNN, o ADR que caiu')
        return {'adr': x['adr']}, evidence
    return {}, evidence


def propose(repo, kind, rule, evidence, origem, extra=None):
    if kind not in KINDS:
        raise LearningError('tipo %r; use %s' % (kind, ' ou '.join(KINDS)))
    fields_x, evidence = _experience(kind, evidence, extra) if kind in EXPERIENCE else ({}, evidence)
    if not _one_line(rule) or not _one_line(evidence or '') or not _one_line(origem or ''):
        raise LearningError('proposta precisa de regra, evidência e origem')
    today = date.today().isoformat()
    path = _free(os.path.join(repo, 'inbox', 'proposals', '%s-%s.md' % (today, _slug(rule))))
    fields = {'tipo': kind, 'projeto': os.path.basename(os.path.abspath(repo)), 'status': 'candidata',
              'data': today, 'origem': origem, 'evidencia': evidence}
    fields.update(fields_x)
    title = 'Experiência proposta' if kind in EXPERIENCE else 'Regra proposta'
    return _write(path, fields, '\n# %s\n\n%s\n' % (title, rule.strip()))


def _known_origins(repo):
    out = set()
    for folder in ('inbox/proposals', 'archive/proposals', 'brain/engineering/regras'):
        for p in glob.glob(os.path.join(repo, *folder.split('/'), '*.md')):
            out.add(meta(p).get('origem', ''))
    return out


def suggest(repo):
    """Candidatos de experiência que o projeto já registrou e ainda não viraram proposta."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import harvest
    known = _known_origins(repo)
    out = []
    learn = os.path.join(repo, 'LEARNINGS.md')
    if os.path.isfile(learn):
        with io.open(learn, encoding='utf-8') as fh:
            chunks = re.split(r'(?m)^## ', fh.read())[1:]
        for c in chunks:
            title = c.splitlines()[0].strip()
            origem = 'LEARNINGS.md#%s' % _slug(title)
            if title and '{{' not in title and origem not in known:
                out.append({'tipo': 'caso', 'origem': origem, 'titulo': _display(title)})
    for adr in sorted(glob.glob(os.path.join(repo, 'decisions', 'ADR-*.md'))):
        with io.open(adr, encoding='utf-8') as fh:
            text = fh.read()
        name = os.path.basename(adr)
        origem = 'decisions/%s' % (name if SAFE_FILE.match(name) else _slug(name))
        if harvest.state('\n'.join(text.splitlines()[:15])) in REVERTED and origem not in known:
            title = next((l[2:].strip() for l in text.splitlines() if l.startswith('# ')), name)
            out.append({'tipo': 'revertida', 'origem': origem, 'titulo': _display(title)})
    return out


def candidates(repo):
    return [p for p in sorted(glob.glob(os.path.join(repo, 'inbox', 'proposals', '*.md')))
            if meta(p).get('status') == 'candidata']


def export_to_vault(repo, vault):
    result = {'exportadas': [], 'recusadas': []}
    if not vault:
        return result
    project = os.path.basename(os.path.abspath(repo))
    for path in candidates(repo):
        m = meta(path)
        if m.get('exportado_em'):
            continue
        with io.open(path, encoding='utf-8') as fh:
            hits = scrub(fh.read())
        if not hits:
            try:
                _vault_gate(repo, vault, path)
            except LearningError as exc:
                hits = [str(exc)]
        if hits:
            result['recusadas'].append({'arquivo': path, 'achados': hits})
            continue
        dest = _free(os.path.join(vault, 'inbox', 'proposals', '%s--%s' % (project, os.path.basename(path))))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(path, dest)
        m['exportado_em'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        _write(path, m, _body(path))
        result['exportadas'].append(path)
    return result


def promote(repo, path, scope, vault=None, kit=None):
    if scope not in SCOPES:
        raise LearningError('escopo %r; use %s' % (scope, ', '.join(SCOPES)))
    if not os.path.isfile(path):
        raise LearningError('proposta %s não existe' % path)
    if scope in ('vault', 'kit') and not vault:
        raise LearningError('promover ao %s pede BKS_VAULT ou --vault, para conferir a categoria e a lista '
                            'de bloqueio' % scope)
    inbox = os.path.join(repo, 'inbox', 'proposals')
    if os.path.normcase(os.path.realpath(os.path.dirname(path))) != os.path.normcase(os.path.realpath(inbox)):
        raise LearningError('proposta fora de inbox/proposals/ do projeto: %s' % path)
    m = meta(path)
    with io.open(path, encoding='utf-8') as fh:
        hits = scrub(fh.read()) if scope != 'projeto' else []
    if hits:
        raise LearningError('dado sensível na proposta: %s' % '; '.join(hits))
    name = os.path.basename(path)
    project = _slug(os.path.basename(os.path.realpath(repo)))
    if m.get('projeto') and _slug(m['projeto']) != project:
        raise LearningError('a proposta diz projeto %r, mas está em %s' % (_display(m['projeto']), project))
    if scope in ('vault', 'kit'):
        _vault_gate(repo, vault, path)
    if scope == 'vault' and m.get('tipo') in EXPERIENCE:
        folder = os.path.join(vault, 'knowledge', 'wiki', 'experiencia', '_promovidas')
        dest, status = os.path.join(folder, '%s--%s' % (project, name)), 'promovida'
    elif scope == 'projeto':
        folder = os.path.join(repo, 'brain', 'engineering', 'regras')
        dest, status = os.path.join(folder, name), 'promovida'
    elif scope == 'vault':
        folder = os.path.join(vault, 'workbench', 'regras')
        dest, status = os.path.join(folder, name), 'promovida'
    else:
        folder = os.path.join(kit or KIT_ROOT, 'inbox', 'proposals')
        dest, status = os.path.join(folder, '%s--%s' % (project, name)), 'para-eval'
    _contained(dest, folder)
    m.update(projeto=project, status=status, promovida_em=date.today().isoformat(), escopo=scope)
    if scope == 'kit':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import harvest
        m['categoria_origem'] = harvest.source_category(repo, vault)
    dest = _write(_free(dest), m, _body(path))
    os.remove(path)
    return dest


def _contained(dest, folder):
    """O destino fica direto na pasta que o escopo escolheu; nome com separador ou `..` não sai dela."""
    real = os.path.normcase(os.path.realpath(os.path.dirname(dest)))
    if os.path.basename(dest) in ('', '.', '..') or real != os.path.normcase(os.path.realpath(folder)):
        raise LearningError('destino fora da pasta do escopo: %s' % dest)


def _vault_gate(repo, vault, path):
    """Proposta só sai do projeto para o vault ou o kit se a categoria permite e o texto passa no filtro."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import harvest
    why = harvest.project_gate(repo, vault)
    if why:
        raise LearningError('%s: promoção recusada' % why)
    _text_gate(vault, path)


def _text_gate(vault, path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import harvest
    with io.open(path, encoding='utf-8') as fh:
        hits = harvest.check_page(vault, fh.read())
    if hits:
        raise LearningError('a proposta não passa no filtro do vault: %s' % '; '.join(hits))


def reject(repo, path, reason):
    if not _one_line(reason):
        raise LearningError('rejeição precisa de motivo')
    m = meta(path)
    m.update(status='rejeitada', motivo=reason, rejeitada_em=date.today().isoformat())
    dest = _write(_free(os.path.join(repo, 'archive', 'proposals', os.path.basename(path))), m, _body(path))
    os.remove(path)
    return dest


def resolve(repo, path, correction):
    """Arquiva a contradição corrigida no guia, com o que foi corrigido."""
    if not _one_line(correction):
        raise LearningError('resolução precisa dizer o que foi corrigido')
    m = meta(path)
    m.update(status='corrigida', correcao=correction, corrigida_em=date.today().isoformat())
    dest = _write(_free(os.path.join(repo, 'archive', 'proposals', os.path.basename(path))), m, _body(path))
    os.remove(path)
    return dest


HISTORY = '## Histórico de regras'


def apply(kit, path, skill, vault=None):
    """Leva a proposta promovida ao kit para o histórico da skill e a arquiva como aplicada."""
    if not os.path.isfile(path):
        raise LearningError('proposta %s não existe' % path)
    if not vault:
        raise LearningError('aplicar no kit pede BKS_VAULT ou --vault, para conferir a lista de bloqueio')
    inbox = os.path.join(kit, 'inbox', 'proposals')
    if os.path.normcase(os.path.realpath(os.path.dirname(path))) != os.path.normcase(os.path.realpath(inbox)):
        raise LearningError('proposta fora de inbox/proposals/ do kit: %s' % path)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import harvest
    m = meta(path)
    declared, project = m.get('categoria_origem') or '', _slug(m.get('projeto') or '')
    if declared == 'kit':
        ok = project == _slug(os.path.basename(os.path.realpath(kit)))
    else:
        ok = harvest.category_ok(declared) and harvest.project_categories(vault, project) == {declared}
    if not project or not ok:
        raise LearningError('a origem da proposta não se confere no vault (projeto %r, categoria_origem %r): '
                            'promova de novo pelo /bkhar:retro' % (_display(project), _display(declared)))
    _text_gate(vault, path)
    if m.get('status') != 'para-eval':
        raise LearningError('só proposta promovida ao kit (status para-eval) se aplica; esta está %s'
                            % m.get('status'))
    target = os.path.join(kit, 'skills', skill or '', 'SKILL.md')
    if not skill or not os.path.isfile(target):
        raise LearningError('skill %r não existe no kit' % skill)
    rule = _one_line(re.sub(r'(?m)^#.*$', '', _body(path)))
    name = os.path.basename(path)
    today = date.today().isoformat()
    line = '- %s · %s · origem: `archive/proposals/%s` (%s; evidência: %s)' % (
        today, rule, name, m.get('origem', '?'), m.get('evidencia', '?'))
    with io.open(target, encoding='utf-8') as fh:
        text = fh.read()
    if HISTORY not in text:
        text = text.rstrip('\n') + '\n\n%s\n\nRegra que entrou pelo `/bkhar:retro`, com a proposta de origem.\n' % HISTORY
    text = text.rstrip('\n') + '\n' + line + '\n'
    with io.open(target, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    m.update(status='aplicada', skill=skill, aplicada_em=today, eval='pendente')
    dest = _write(_free(os.path.join(kit, 'archive', 'proposals', name)), m, _body(path))
    os.remove(path)
    return dest


def _fill(args, path):
    """Completa os argumentos com o JSON da proposta; o que veio na linha de comando prevalece."""
    try:
        with io.open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise LearningError('--input ilegível: %s' % exc)
    if not isinstance(data, dict) or set(data) - set(INPUT_KEYS):
        raise LearningError('--input aceita só as chaves %s' % ', '.join(INPUT_KEYS))
    for key in INPUT_KEYS:
        value = data.get(key)
        if value is not None and not isinstance(value, str):
            raise LearningError('--input: %s precisa ser texto' % key)
        if getattr(args, key) is None and value:
            setattr(args, key, value)


def main(argv=None):
    ap = argparse.ArgumentParser(description='aprendizado candidato do bkhar')
    ap.add_argument('cmd', choices=('propose', 'suggest', 'list', 'export', 'promote', 'reject', 'resolve',
                                    'apply', 'scrub'))
    ap.add_argument('repo', nargs='?', default=os.getcwd())
    ap.add_argument('--type', choices=sorted(TYPE_FLAG))
    ap.add_argument('--scope', choices=sorted(SCOPE_FLAG))
    for flag in ('--rule', '--evidence', '--origin', '--file', '--vault', '--kit', '--reason', '--fix',
                 '--text', '--skill', '--commit', '--test', '--cause', '--adr', '--contradicts'):
        ap.add_argument(flag)
    ap.add_argument('--input', help='JSON com os campos da proposta, para o texto livre não passar pelo shell')
    a = ap.parse_args(argv)
    repo = os.path.abspath(a.repo)
    try:
        if a.cmd == 'propose':
            if a.input:
                _fill(a, a.input)
            extra = {'commit': a.commit, 'teste': a.test, 'causa': a.cause, 'conserto': a.fix, 'adr': a.adr,
                     'contradiz': a.contradicts}
            print(propose(repo, TYPE_FLAG.get(a.type), a.rule, a.evidence, a.origin, extra))
        elif a.cmd == 'suggest':
            found = suggest(repo)
            for s in found:
                print('%-10s %s  (%s)' % (s['tipo'], s['origem'], s['titulo']))
            print('%d candidato(s) sem proposta' % len(found))
        elif a.cmd == 'list':
            for p in candidates(repo):
                print('%s  %s' % (os.path.basename(p), meta(p).get('origem', '')))
        elif a.cmd == 'export':
            r = export_to_vault(repo, a.vault or os.environ.get('BKS_VAULT'))
            print('exportadas: %d' % len(r['exportadas']))
            for x in r['recusadas']:
                print('recusada: %s — %s' % (os.path.basename(x['arquivo']), '; '.join(x['achados'])))
        elif a.cmd == 'promote':
            print(promote(repo, a.file, SCOPE_FLAG.get(a.scope), a.vault or os.environ.get('BKS_VAULT'), a.kit))
        elif a.cmd == 'reject':
            print(reject(repo, a.file, a.reason))
        elif a.cmd == 'resolve':
            print(resolve(repo, a.file, a.fix))
        elif a.cmd == 'apply':
            print(apply(os.path.abspath(a.kit) if a.kit else KIT_ROOT, a.file, a.skill,
                        a.vault or os.environ.get('BKS_VAULT')))
        elif a.cmd == 'scrub':
            hits = scrub(a.text)
            print('\n'.join(hits) or 'limpo')
            return 1 if hits else 0
    except LearningError as exc:
        print('recusado: %s' % exc)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
