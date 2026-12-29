"""Exact analytic semantic-only document matching; no model, labels or new corpus.
For small finite distributions, sum over occupied ledger sets. The uniform
special case uses a count DP and scales to larger support. Tag guesses are
bounded separately by n_query*n_ledger*2**(-tag_bits).
"""
from collections import defaultdict
from itertools import product
from math import comb, isclose


def tail(n, q, threshold):
    return sum(comb(n,k)*q**k*(1-q)**(n-k) for k in range(threshold,n+1))


def exact_occupancy(p, n_ledger, n_query, threshold):
    if not p or any(x < 0 for x in p) or not isclose(sum(p),1):
        raise ValueError("p must be a probability mass function")
    if len(p)>20:
        raise ValueError("use uniform_occupancy for large uniform supports")
    mass={frozenset():1.0}
    for _ in range(n_ledger):
        new=defaultdict(float)
        for seen, pr in mass.items():
            for v,pv in enumerate(p):
                new[seen|{v}] += pr*pv
        mass=new
    return sum(pr*tail(n_query, sum(p[v] for v in seen), threshold)
               for seen,pr in mass.items())


def uniform_occupancy(m,n_ledger,n_query,threshold):
    mass={0:1.0}
    for _ in range(n_ledger):
        new=defaultdict(float)
        for d,pr in mass.items():
            new[d]+=pr*d/m
            if d<m: new[d+1]+=pr*(m-d)/m
        mass=new
    return sum(pr*tail(n_query,d/m,threshold) for d,pr in mass.items())


def plugin(p,n_ledger,n_query,threshold):
    f=sum(x*x for x in p)
    return tail(n_query,1-(1-f)**n_ledger,threshold)


def brute(p,n,threshold):
    """Independently enumerate all query and ledger draws; tiny support only."""
    rows=list(product(range(len(p)),repeat=n))
    def probability(xs):
        out=1.
        for x in xs: out*=p[x]
        return out
    return sum(probability(d)*probability(q) for d in rows for q in rows
               if sum(x in d for x in q)>=threshold)


def main():
    print("ANALYTIC/SYNTHETIC ONLY (no corpus or annotator data)")
    for p,n,k in [([.5,.5],3,2),([.9,.1],4,2),([.5,.3,.2],4,3)]:
        e=exact_occupancy(p,n,n,k)
        b=brute(p,n,k)
        assert isclose(e,b,abs_tol=1e-12)
        print(f"p={p}, n={n}, threshold={k}: exact={e:.9g}, plug-in={plugin(p,n,n,k):.9g}")
    e=uniform_occupancy(192,16,16,8)
    assert isclose(e,1.28e-5,rel_tol=.02)
    print(f"uniform support 192, n=16, threshold=8: exact={e:.9g}, plug-in={plugin([1/192]*192,16,16,8):.9g}")
    for m in range(2,5):
        for n in range(1,6):
            assert isclose(uniform_occupancy(m,n,n,(n+1)//2),
                           exact_occupancy([1/m]*m,n,n,(n+1)//2),abs_tol=1e-12)
    # Even n allows ties; exact half-probability crossing below .5.
    lo,hi=0.,.5
    for _ in range(60):
        mid=(lo+hi)/2
        if tail(16,mid,8)<.5: lo=mid
        else: hi=mid
    from math import log2
    print(f"n=16, threshold=8, P=0.5 crossing: s={hi:.9g}, L={-log2(hi):.9g}")
    print("PASS: exact enumeration, uniform DP, finite-n crossing")


if __name__=="__main__": main()
