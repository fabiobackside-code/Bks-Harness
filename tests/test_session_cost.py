"""Testes do scripts/session_cost.py: onde ele procura os transcripts.

Uso: python tests/test_session_cost.py
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('session_cost', os.path.join(ROOT, 'scripts', 'session_cost.py'))
session_cost = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session_cost)

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        print('  FALHA %s' % name)
        if detail:
            print('          %s' % detail)
        failures.append(name)


def test_projects_dir():
    print('\npasta dos transcripts')
    got = session_cost.projects_dir({'CLAUDE_CONFIG_DIR': os.path.join('X:', os.sep, 'Claude')})
    check('CLAUDE_CONFIG_DIR define a pasta', got == Path('X:', os.sep, 'Claude', 'projects'), str(got))
    got = session_cost.projects_dir({})
    check('sem a variável vale ~/.claude', got == Path(os.path.expanduser('~'), '.claude', 'projects'), str(got))
    got = session_cost.projects_dir({'CLAUDE_CONFIG_DIR': ''})
    check('variável vazia vale ~/.claude', got == Path(os.path.expanduser('~'), '.claude', 'projects'), str(got))
    got = session_cost.projects_dir({'CLAUDE_CONFIG_DIR': os.path.join('~', 'cfg')})
    check('til na variável é expandido', got == Path(os.path.expanduser('~'), 'cfg', 'projects'), str(got))


def test_current_models_priced():
    print('\npreço dos modelos atuais')
    pricing = session_cost.load_pricing()
    for model in ('claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-fable-5-2'):
        got = session_cost.resolve_model(pricing, model)
        check('%s tem entrada própria' % model, got == model, 'resolveu para %r' % got)
    expected = {'claude-sonnet-5': (2.00, 10.00), 'claude-fable-5': (10.00, 50.00),
                'claude-opus-5-5': (4.00, 20.00), 'claude-haiku-5-5': (0.10, 0.50)}
    for model, (inp, out) in expected.items():
        p = pricing['models'].get(model, {})
        check('%s a US$ %.2f / %.2f' % (model, inp, out), (p.get('input'), p.get('output')) == (inp, out),
              str(p))


def _notif(aid, uid, tokens):
    tag = '<tool-use-id>%s</tool-use-id>' % uid if uid else ''
    return {'type': 'user', 'message': {'content': '<task-notification><task-id>%s</task-id>%s'
                                                   '<subagent_tokens>%d</subagent_tokens></task-notification>'
                                                   % (aid, tag, tokens)}}


def test_subagents():
    print('\nconsumo por subagente')
    root = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(root, 'antiga', 'subagents'))
        with open(os.path.join(root, 'antiga', 'subagents', 'agent-agB.meta.json'), 'w', encoding='utf-8') as fh:
            json.dump({'agentType': 'bkhar:tester', 'toolUseId': 'perdida'}, fh)
        call = {'message': {'content': [{'type': 'tool_use', 'id': 'c1', 'name': 'Agent',
                                         'input': {'subagent_type': 'bkhar:developer'}}]}}
        recs = [call, _notif('agA', 'c1', 100), _notif('agA', 'c1', 100), _notif('agA', None, 130),
                _notif('agB', 'outra', 40)]
        path = os.path.join(root, 'nova.jsonl')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(json.dumps(r) for r in recs) + '\n')
        got = {k[0]: v for k, v in session_cost.parse_subagents(path).items()}
        check('notificação repetida e acumulada: vale o maior valor', got['bkhar:developer']['tokens'] == 130, got)
        check('agente retomado conta como uma invocação', got['bkhar:developer']['invocacoes'] == 1, got)
        check('papel pelo meta.json de outra sessão', got.get('bkhar:tester', {}).get('tokens') == 40, got)
        check('nenhum desconhecido', 'desconhecido' not in got, got)
    finally:
        shutil.rmtree(root)


def main():
    print('testes do session_cost.py')
    test_projects_dir()
    test_current_models_priced()
    test_subagents()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
