"""One point per complete specimen. Missing observations earn zero and stay distinct from contradictions."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

def run(key, observed):
    out=[]
    for case, rubric in key.items():
        probes=[]
        for path, expected in rubric['checks']:
            node=observed[case]
            try:
                for k in path:
                    node=node[int(k) if isinstance(node,list) else k]
            except (KeyError,IndexError,TypeError):
                probes.append({"path":path,"expected":expected,"status":"unverified"})
                continue
            if isinstance(expected,dict) and expected.get('test')=='within_12h':
                try:
                    delta=datetime.fromisoformat(node)-datetime.fromisoformat(expected['from'])
                    matches=timedelta()<=delta<=timedelta(hours=12)
                except (ValueError,TypeError):
                    matches=False
            else:
                matches=node==expected
            probes.append({"path":path,"expected":expected,"observed":node,"status":"pass" if matches else "fail"})
        flags={p['status'] for p in probes}
        status='fail' if 'fail' in flags else 'unverified' if 'unverified' in flags else 'pass'
        out.append({"case":case,"department":rubric['dept'],"title":rubric['title'],"status":status,"checks":probes})
    return out

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),indent=2))
