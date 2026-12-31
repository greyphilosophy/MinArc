"""Strict research gates. Missing results and missed targets are failures."""
import json,sys
def evaluate(r):
    a,b,x=(r[k] for k in ('Calgary','Canterbury','x86'))
    return dict(nonregression=a<=622250 and b<=328784 and x<=572220,
                profitable=a<622250 and b<328784,
                general_targets=a<=622000 and b<=328650,
                executable_target=x<=571000,quarter_gap=x<=569535,
                stretch=a<=620000 and b<=327500 and x<=565000,
                parsons=x<561481,ultimate=x<=560000)
if __name__=='__main__':
    from research.check_dynamics import validate
    if not __debug__: raise SystemExit('enable assertions')
    with open(sys.argv[1]) as f:
        checks=evaluate(validate(json.load(f)))
    print(json.dumps(checks,indent=2))
    sys.exit(not all(checks.values()))
