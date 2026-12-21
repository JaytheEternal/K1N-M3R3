"""rule_dump.py - one-off for track M (memory consolidation, Owner 12/14): pull every WORKFLOW rule line from all doc
sources into ONE file, tagged source:line, so Claude reads it once instead of 10 files + 136 memories.
Usage: python -B proofwork/rule_dump.py > proofwork/rule-dump.txt"""
import glob, io, os, re

DOCS = '<WORKSPACE>/'
KIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEM = '<HOME>/.claude/projects/'
SOURCES = [DOCS + 'Claude-Handoffs/ENVIRONMENT-RUNBOOK-V2.md', DOCS + 'coder-bench/prompts/PROMPT-CHECKLIST.md',
           DOCS + 'coder-bench/prompts/LOCAL-AGENT-PROMPT-LOG.md', DOCS + 'coder-bench/prompts/REVIEWER-PERFORMANCE.md',
           DOCS + 'Claude-Handoffs/DOCKET-HANDBOOK.md', DOCS + 'Claude-Handoffs/agent-team-prompting-notes.md']
SOURCES += [os.path.join(KIN, f) for f in ('COMPACT-SUMMARY.md', 'TOOLS.md', 'HANDOFF-DEEP.md', 'NK-NOTES.md',
                                           'KINMERE-DOCKET.md', 'LOCAL-TEAM-SCORECARD.md')]
SOURCES += sorted(glob.glob(MEM + '<PROJECT-MEMORY>/memory/*.md'))
SOURCES += sorted(glob.glob(MEM + '<PROJECT-MEMORY>/memory/*.md'))

RULE = re.compile(r'Owner[ ,:(]*(rule|RULE|OK|says|decided|wants|asked)?\s*\(?(1[12])/\d+|OWNER RULE|\bRULE\b|\bnever\b|'
                  r'\balways\b|\bmust\b|\bMUST\b|\bNEVER\b|\bALWAYS\b|Lesson|lesson|\bslip\b|\bSLIP\b', re.I)
TOPIC = re.compile(r'review|batch|brief|spec\b|spec[- ]|proof|planted|mutat|suite|test|GPU|booking|load|unload|slot|'
                   r'qwen|gpt-oss|gemma|ministral|worker|job|launcher|run_batch|run-job|watchdog|token|reasoning|'
                   r'commit|trailer|lint|memory|handoff|compact', re.I)
SKIP_DIRS = ('/archive/',)


def main():
    seen = set()
    total = 0
    for path in SOURCES:
        if not os.path.isfile(path) or any(s in path.replace('\\', '/') for s in SKIP_DIRS):
            continue
        short = path.replace(DOCS, '').replace(MEM, 'MEM:').replace(KIN.replace('\\', '/'), 'KIN')
        short = short.replace(KIN, 'KIN')
        with io.open(path, encoding='utf-8', errors='replace') as fh:
            lines = fh.read().splitlines()
        out = []
        for n, line in enumerate(lines, 1):
            s = ' '.join(line.split())
            if len(s) < 25 or not RULE.search(s) or not TOPIC.search(s):
                continue
            key = s[:120].lower()
            if key in seen:
                continue
            seen.add(key)
            out.append('%d: %s' % (n, s[:700]))
        if out:
            print('##### %s (%d)' % (short, len(out)))
            print('\n'.join(out))
            total += len(out)
    print('##### TOTAL %d rule lines' % total)


if __name__ == '__main__':
    main()
