"""Summarise the run log of a batch.

Standard library only.  summary(text) returns a dict with keys:
  jobs     list of (label, exit code), one per 'JOB <label> DONE exit <n>' line
  seconds  label -> total whole seconds, from agent 'finished' lines
  stopped  text after 'BATCH STOP at step <n>: ' of the first such line, else None
  ok       True only when a 'BATCH DONE' line exists, stopped is None
           and every job exit code is 0
"""

import re

# JOB <label> DONE exit <number>   (number may be negative)
_JOB_RE = re.compile(r'^JOB\s+(\S+)\s+DONE\s+exit\s+(-?\d+)\s*$')

# Local agent '<label>' finished: exit <n>, watcher <word>, <n> s, turns <n>,
# tool errors <n>. Result: <anything>
_AGENT_RE = re.compile(
    r"^Local agent '(\S+)' finished: exit\s*(-?\d+),\s*watcher\s+[^,]*,"
    r"\s*(-?\d+)\s+s\b"
)

# BATCH STOP at step <number>: <text>
_STOP_RE = re.compile(r'^BATCH STOP at step\s+\d+:\s*(.*)$')


def summary(text):
    jobs = []
    seconds = {}
    stopped = None
    done = False
    for raw_line in text.splitlines():
        # lines may have spaces before/after and may end in CR LF
        line = raw_line.strip()
        if not line:
            continue
        m = _JOB_RE.match(line)
        if m:
            jobs.append((m.group(1), int(m.group(2))))
            continue
        m = _AGENT_RE.match(line)
        if m:
            label = m.group(1)
            seconds[label] = seconds.get(label, 0) + int(m.group(3))
            continue
        if stopped is None:
            m = _STOP_RE.match(line)
            if m:
                stopped = m.group(1)
                continue
        if line.startswith('BATCH DONE'):
            done = True
    ok = done and stopped is None and all(code == 0 for _, code in jobs)
    return {'jobs': jobs, 'seconds': seconds, 'stopped': stopped, 'ok': ok}
