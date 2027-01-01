"""Classify the actual tested merge tree. Unknown paths require every suite."""
import os
import subprocess

FULL = {'core', 'images', 'optimizer', 'hurwitz', 'conformance'}
DOCS = {'README.md', 'RESULTS.md', 'evidence/external-baselines.jsonl'}


def select(paths):
    if not paths:
        return FULL
    jobs = set()
    for path in paths:
        if path in DOCS:
            continue
        jobs.add('core')  # includes archive compatibility and standalone recovery
        if path in {'test_spatial.py', 'test_partial.py'}:
            jobs.add('images')
        elif path in {'test_sfx.py', 'test_archive_dispatch.py', 'test_structured.py'}:
            continue
        elif path.startswith('research/shortest_x86/') and path.endswith(('.lean', '.py')):
            jobs.update(('optimizer', 'conformance'))
            if '/hurwitz/' in path:
                jobs.add('hurwitz')
            if '/contours/' in path:
                jobs.add('images')
        elif path.startswith('proofs/') and path.endswith('.lean'):
            jobs.update(('optimizer', 'conformance'))
            if path in {'proofs/Spatial.lean', 'proofs/JXModes.lean'}:
                jobs.add('images')
        else:
            return FULL
    return jobs


def changed():
    if os.environ['GITHUB_EVENT_NAME'] != 'pull_request':
        return []
    # Checkout uses the synthetic merge commit. Never classify just the last push.
    parents = subprocess.check_output(['git', 'rev-list', '--parents', '-1', 'HEAD']).split()
    if len(parents) != 3 or parents[1].decode() != os.environ['BASE_SHA']:
        return []
    raw = subprocess.check_output(['git', 'diff', '--no-renames', '--name-only',
                                   '-z', 'HEAD^1', 'HEAD'])
    return [os.fsdecode(p) for p in raw.split(b'\0') if p]


if __name__ == '__main__':
    paths = changed()
    jobs = select(paths)
    if 'evidence/external-baselines.jsonl' in paths:
        import json
        with open('evidence/external-baselines.jsonl') as stream:
            for line in stream:
                json.loads(line)
    print('Selected:', sorted(jobs))
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        for job in sorted(FULL):
            print(f'{job}={str(job in jobs).lower()}', file=out)
