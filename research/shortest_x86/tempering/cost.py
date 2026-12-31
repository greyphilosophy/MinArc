"""No addition of nested screen, pair or compile subtotals."""
from .audit import GROUPS, read


def cpu(cost):
    return sum(cost[k] for k in ('parent','child_user','child_system'))


def ledger():
    stages = {}
    initial = read('setup')
    stages['build_reference'] = cpu(initial.pop('reference_build'))
    stages['record_screens'] = sum(map(cpu, initial.values()))
    for name in (*GROUPS,'results','headers','global','pool','retune','descent',
                 'cross','finish','build','control','wide_native','refit_native','native'):
        stages[name] = cpu(read(name)['cost'])
    stages['regression'] = cpu(read('regression'))
    return stages


if __name__ == '__main__':
    stages = ledger()
    for name, seconds in stages.items():
        print(f'{name:20} {seconds:10.3f}')
    print(f'Total CPU seconds {sum(stages.values()):.3f}')
