import math
import re
import sys


def table(log):
    rows=[]
    for line in open(log,encoding="utf8",errors="ignore"):
        m=re.match(r"\s+([0-9.]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s*$",line)
        if m: rows.append(tuple(float(x) for x in m.groups()))
    return rows
def gap_for(rows,qe_target):
    g=[r[0] for r in rows]; q=[r[3] for r in rows]
    for i in range(len(q)-1):
        if q[i]<=qe_target<=q[i+1]:
            t=(math.log(qe_target)-math.log(q[i]))/(math.log(q[i+1])-math.log(q[i]))
            return g[i]+t*(g[i+1]-g[i])
    return None
if __name__=="__main__":
    for log in sys.argv[1:]:
        rows=table(log); print(log, [(r[0],round(r[3],3)) for r in rows])
