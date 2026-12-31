"""Native measurements supply witnesses. Only a separate proof can exclude cheaper programs."""
import re


def incumbent(report):
    rows = (report['rows'] if 'rows' in report else
            [row for case in report['cases'] for row in case['rows']])
    if not rows or not re.fullmatch('[0-9a-f]{64}', report['target']):
        raise ValueError('missing target or witnesses')
    for row in rows:
        if (row['output'] != report['target'] or
                not re.fullmatch('[0-9a-f]{64}', row['sha']) or
                any(type(row[k]) is not int or row[k] <= 0
                    for k in ('packet','overhead','bytes')) or
                row['packet'] + row['overhead'] != row['bytes']):
            raise ValueError('invalid witness or cost')
    best = min(rows, key=lambda row: row['bytes'])
    if (report['winner'], report['bytes']) != (best['sha'], best['bytes']):
        raise ValueError('inconsistent incumbent')
    return dict(status='incumbent', universe='standalone-linux-x86_64-stdout-v1',
                target_sha256=report['target'], image_sha256=best['sha'],
                measured_count=len(rows), upper_bound_bytes=best['bytes'],
                lower_bound_bytes=None, optimality_gap_bytes=None)


def check_claim(report):
    # A numeric assertion, even a matching one, is not an exclusion proof.
    expected = incumbent(report)
    if report.get('optimality') != expected or any(
            k in report for k in ('minimum','certified_minimum','optimal','lower_bound_bytes',
                                  'upper_bound_bytes','optimality_gap_bytes','status')):
        raise ValueError('unsupported optimality claim')
    return expected
