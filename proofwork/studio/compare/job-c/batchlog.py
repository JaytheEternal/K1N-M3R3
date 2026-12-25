import re

_JOB = re.compile(r'JOB (\S+) DONE exit (-?\d+)')
_AGENT = re.compile(r"Local agent '(\S+)' finished: exit -?\d+, watcher \S+, (-?\d+) s,")
_STOP = re.compile(r'BATCH STOP at step \d+: (.*)')


def summary(text):
    jobs = []
    seconds = {}
    stopped = None
    seen_done = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = _JOB.match(line)
        if m:
            jobs.append((m.group(1), int(m.group(2))))
            continue
        m = _AGENT.match(line)
        if m:
            label, secs = m.group(1), int(m.group(2))
            seconds[label] = seconds.get(label, 0) + secs
            continue
        m = _STOP.match(line)
        if m:
            if stopped is None:
                stopped = m.group(1)
            continue
        if line.startswith('BATCH DONE'):
            seen_done = True
    return dict(
        jobs=jobs,
        seconds=seconds,
        stopped=stopped,
        ok=seen_done and stopped is None and all(code == 0 for _, code in jobs),
    )
