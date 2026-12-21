#!/usr/bin/env python3
# job_watchdog.py - early warning for a slowly failing local worker job.
# Reads a JSON-lines log and prints WATCHDOG: lines only when something
# needs attention. Python 3, standard library only, no backslashes.
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile

NL = bytes([10])
BOM = bytes([239, 187, 191])
OVERFLOW = 'Prompt is too long'
ERR_LIMIT = 10000


def emit(level, text):
    print('WATCHDOG: ' + level + ' ' + text, flush=True)


def fail(what):
    print('WATCHDOG SELFTEST FAIL ' + what, flush=True)
    return 1


def default_state():
    return dict(offset=0, ctx=0, think=0, err_text='', err_run=0,
                said=[], fatal=False)


def load_state(path):
    if path and os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return default_state()


def save_state(path, state):
    if path:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(state, f)


def result_text(part):
    c = part.get('content', '')
    if isinstance(c, list):
        pieces = []
        for sub in c:
            if isinstance(sub, dict):
                t = sub.get('text', '')
                if isinstance(t, str):
                    pieces.append(t)
        return ''.join(pieces)
    if isinstance(c, str):
        return c
    return ''


def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    return 0


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(message, file=sys.stderr)
        sys.exit(1)


def handle_assistant(msg, state):
    fatal = False
    usage = msg.get('usage')
    if isinstance(usage, dict):
        c = 0
        for key in ('input_tokens', 'cache_read_input_tokens',
                    'cache_creation_input_tokens'):
            c += num(usage.get(key, 0))
        if c > 0:
            state['ctx'] = c
        state['think'] = 0
    content = msg.get('content')
    if isinstance(content, list):
        for part in content:
            if not isinstance(part, dict):
                continue
            ptype = part.get('type')
            if ptype == 'text':
                text = part.get('text', '')
                if isinstance(text, str) and OVERFLOW in text:
                    emit('FATAL', 'context overflow (' + OVERFLOW + ')')
                    fatal = True
                    break
            elif ptype == 'tool_use' and part.get('name') == 'Bash':
                inp = part.get('input')
                if isinstance(inp, dict):
                    cmd = inp.get('command', '')
                    if isinstance(cmd, str) and len(cmd) > ERR_LIMIT:
                        emit('WARN', 'one Bash command of ' + str(len(cmd)) +
                             ' characters (limit ' + str(ERR_LIMIT) + ')')
    return fatal


def handle_user(msg, state):
    fatal = False
    content = msg.get('content')
    if isinstance(content, list):
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get('type') != 'tool_result':
                continue
            text = result_text(part)
            if part.get('is_error') is True:
                if text == state.get('err_text'):
                    state['err_run'] = num(state.get('err_run', 0)) + 1
                else:
                    state['err_text'] = text
                    state['err_run'] = 1
                if state['err_run'] >= 3:
                    emit('FATAL', 'same tool error 3 times in a row: ' +
                         text[:80])
                    fatal = True
                    break
            else:
                state['err_run'] = 0
                state['err_text'] = ''
    return fatal


def context_check(state, context):
    if context and context > 0:
        used = num(state.get('ctx', 0)) + num(state.get('think', 0))
        if used * 100 >= 90 * context and 'ctx90' not in state['said']:
            pct = int(used * 100 // context)
            emit('WARN', 'context ' + str(pct) + '% (used of context tokens)')
            state['said'].append('ctx90')


def handle_event(obj, state, context):
    kind = obj.get('type')
    msg = obj.get('message')
    if not isinstance(msg, dict):
        msg = dict()
    fatal = False
    if kind == 'assistant':
        fatal = handle_assistant(msg, state)
    elif kind == 'system' and obj.get('subtype') == 'thinking_tokens':
        state['think'] = num(obj.get('estimated_tokens', 0))
    elif kind == 'system' and obj.get('subtype') == 'status':
        if obj.get('status') == 'compacting':
            emit('FATAL', 'context full: the agent started compacting')
            fatal = True
    elif kind == 'user':
        fatal = handle_user(msg, state)
    elif kind == 'result':
        r = obj.get('result', '')
        if isinstance(r, str) and OVERFLOW in r:
            emit('FATAL', 'context overflow (' + OVERFLOW + ')')
            fatal = True
    if not fatal:
        context_check(state, context)
    return fatal


def run(log_path, context, state_path):
    state = load_state(state_path)
    if state.get('fatal'):
        return 2
    if not os.path.exists(log_path):
        if state_path:
            save_state(state_path, state)
        return 0
    if not isinstance(state.get('said'), list):
        state['said'] = []
    fatal_now = False
    with open(log_path, 'rb') as f:
        offset = num(state.get('offset', 0))
        if offset < 0:
            offset = 0
        f.seek(offset)
        data = f.read()
        pieces = data.split(NL)
        tail = pieces.pop()
        first = (offset == 0)
        for line_bytes in pieces:
            if first:
                first = False
                if line_bytes.startswith(BOM):
                    line_bytes = line_bytes[3:]
            try:
                line_text = line_bytes.decode('utf-8')
            except UnicodeDecodeError:
                continue
            line_text = line_text.strip()
            try:
                obj = json.loads(line_text)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            fatal_now = handle_event(obj, state, context)
            if fatal_now:
                break
        if fatal_now:
            state['offset'] = offset + len(data)
        else:
            state['offset'] = offset + len(data) - len(tail)
    if fatal_now:
        state['fatal'] = True
    if state_path:
        save_state(state_path, state)
    return 2 if fatal_now else 0


def selftest():
    tmp = tempfile.mkdtemp(prefix='watchdog_')

    def write_log(path, events):
        with open(path, 'w', encoding='utf-8') as f:
            for e in events:
                f.write(json.dumps(dict(e)) + chr(10))

    def cap(log, state, context):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run(log, context, state)
        return code, buf.getvalue()

    try:
        p = os.path.join(tmp, 't1.log')
        s = os.path.join(tmp, 't1.json')
        write_log(p, [dict(type='assistant',
                           message=dict(usage=dict(input_tokens=29000)))])
        code, o1 = cap(p, s, 32000)
        if code != 0 or 'context 90' not in o1:
            return fail('90 percent warning missing or wrong exit')
        code, o2 = cap(p, s, 32000)
        if code != 0 or o2.strip():
            return fail('90 percent warning repeated')
        p = os.path.join(tmp, 't2.log')
        s = os.path.join(tmp, 't2.json')
        write_log(p, [dict(type='assistant', message=dict(content=[
            dict(type='text', text='Prompt is too long here')]))])
        code, o1 = cap(p, s, 0)
        if code != 2 or 'FATAL' not in o1:
            return fail('prompt too long not fatal')
        code, o2 = cap(p, s, 0)
        if code != 2 or o2.strip():
            return fail('fatal state not kept or output repeated')
        p = os.path.join(tmp, 't3.log')
        s = os.path.join(tmp, 't3.json')
        ev = [dict(type='user', message=dict(content=[
            dict(type='tool_result', is_error=True, content='boom')]))
            for i in range(3)]
        write_log(p, ev)
        code, o1 = cap(p, s, 0)
        if code != 2 or 'same tool error 3 times in a row' not in o1:
            return fail('three identical errors not fatal')
        p = os.path.join(tmp, 't4.log')
        s = os.path.join(tmp, 't4.json')
        ev = ev[:2]
        write_log(p, ev)
        code, o1 = cap(p, s, 0)
        if code != 0 or o1.strip():
            return fail('two errors must not be fatal')
        p = os.path.join(tmp, 't5.log')
        s = os.path.join(tmp, 't5.json')
        write_log(p, [dict(type='system', subtype='status',
                           status='compacting')])
        code, o1 = cap(p, s, 0)
        if code != 2 or o1.count('FATAL') != 1:
            return fail('compacting status not fatal or output wrong')
        code, o2 = cap(p, s, 0)
        if code != 2 or o2.strip():
            return fail('compacting fatal state not kept')
        p = os.path.join(tmp, 't6.log')
        s = os.path.join(tmp, 't6.json')
        write_log(p, [dict(type='system', subtype='status', status=None)])
        code, o1 = cap(p, s, 0)
        if code != 0 or o1.strip():
            return fail('null status must be ignored')
    except Exception as e:
        return fail(str(e))
    print('WATCHDOG SELFTEST OK', flush=True)
    return 0


def main():
    parser = Parser(description='early warning for a worker job log')
    parser.add_argument('--log')
    parser.add_argument('--context', type=int, default=0)
    parser.add_argument('--state')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.log:
        print('missing --log', file=sys.stderr)
        return 1
    return run(args.log, args.context, args.state)


if __name__ == '__main__':
    sys.exit(main())
