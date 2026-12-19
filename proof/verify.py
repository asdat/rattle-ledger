import sys
from pathlib import Path
import z3 as z
from mir import interpret, MAX
from source import evaluate

def same(a,b):
    return z.And(*[x == y for x,y in zip(a,b,strict=True)])


def ledger(args, out):
    b,m,p,g,r,last,i,k,ref,a = args
    B,M,P,G,R,L,ok = out
    def valid(b,m,p,g,r,last):
        return z.And(p <= last, r <= g, (p == 0) == (g == 0), m+r >= g)
    active = z.And(p > 0, ref == p)
    fresh = z.And(valid(*args[:6]), i > last)
    pay = z.And(fresh, k == 1, p == 0, ref == 0, a > 0, a <= b, m+a <= MAX)
    refund = z.And(fresh, k == 2, active, a > 0, r+a <= g, b+a <= MAX)
    close = z.And(fresh, k == 3, active, a == 0)
    return {
        'admission': ok == z.If(z.Or(pay,refund,close),1,0),
        'payment': z.Implies(pay, same(out,(b-a,m+a,i,a,0,i,1))),
        'refund': z.Implies(refund, same(out,(b+a,m-a,p,g,r+a,i,1))),
        'close': z.Implies(close, same(out,(b,m,0,0,0,i,1))),
        'conservation': B+M == b+m,
        'refund_limit': z.Implies(z.And(ok == 1,k == 2),z.And(R <= g, P == p, R == r+a)),
        'induction': z.Implies(valid(*args[:6]),valid(*out[:6])),
    }



def verify(name, fields, size, spec):
    if len(sys.argv)==3 and sys.argv[1]!=name:
        return
    args = z.Ints(fields)
    domain = z.And(*[z.And(x>=0,x<=MAX) for x in args])
    paths, risk = interpret(name,args,size)
    direct, danger = evaluate(Path(name,"src/lib.rt").read_text(),args,size)
    violations = {'overflow_or_no_return': [risk]}
    violations["source_contracts_and_ranges"] = [danger]
    for path, out in paths:
        last, i = args[size-2:size]
        checks = spec(args,out)
        checks["source_matches_mir"] = same(out,direct)
        checks.update(
            ranges=z.And(*[z.And(x>=0,x<=MAX) for x in out]),
            atomic=z.Implies(out[-1]==0,same(out[:-1],args[:size-1])),
            watermark=out[-2] == z.If(out[-1]==1,i,last),
            replay=z.And(out[-2]>=last,z.Implies(i<=last,out[-1]==0)),
        )
        for prop, claim in checks.items():
            violations.setdefault(prop,[]).append(z.And(path,z.Not(claim)))
    if len(sys.argv)==3 and sys.argv[2] not in violations:
        raise ValueError("unknown property")
    for prop, cases in violations.items():
        if len(sys.argv)==3 and sys.argv[2]!=prop:
            continue
        s = z.Solver()
        s.add(domain,z.Or(*cases))
        Path('build',name+'-'+prop+'.smt2').write_text(s.to_smt2())
        result = s.check()
        if result != z.unsat:
            raise SystemExit(f'{name}/{prop}: {result} {s.model() if result==z.sat else s.reason_unknown()}')
        print(name, prop, 'UNSAT')


if __name__ == '__main__':
    if len(sys.argv)!=1 and (len(sys.argv)!=3 or sys.argv[1] not in ("ledger","economy")):
        raise ValueError("expected no arguments or a kernel and property")
    verify('ledger','buyer merchant payment gross refunded last id kind reference amount',7,ledger)
