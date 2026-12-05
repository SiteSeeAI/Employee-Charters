"""Run locked traces with a fresh Python process on each specified restart."""
import argparse
import collections
import importlib.util
import json
from datetime import datetime
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
def runner(module_path, db, steps):
    sys.path.insert(0, str(module_path.parent))
    spec = importlib.util.spec_from_file_location("engine", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["engine"] = module
    spec.loader.exec_module(module)
    engine = module.Engine(str(db))
    evidence = {}
    for step in steps:
        before = json.loads(json.dumps(engine.snapshot()))
        engine.handle(step["event"])
        after = json.loads(json.dumps(engine.snapshot()))
        prior = collections.Counter(json.dumps(a, sort_keys=True) for a in before["actions"])
        new = []
        for action in after["actions"]:
            key = json.dumps(action, sort_keys=True)
            if prior[key]:
                prior[key] -= 1
            else:
                new.append(action)
        evidence[step["label"]] = dict(event=step["event"], restart=step["restart"],
            before=before["state"], after=after["state"], emitted=new)
    return evidence

def evaluate(case,e):
    def actions(label,kind): return [a for a in e[label]["emitted"] if a["kind"]==kind]
    def reminders(label, count):
        found = actions(label,"remind_founder")
        return len(found)==count and all(datetime.fromisoformat(a["time"])==
            datetime.fromisoformat(e[label]["event"]["time"]) for a in found)
    def money(label,short,held,order=None):
        s=e[label]["after"]
        order=order or "Cedar-"+case
        return s.get("deposit_shortfalls",{}).get(order,0)==short and bool(
            s.get("field_holds",{}).get(order,False))==held
    def quiet(label):
        return not actions(label,"hold_field") and not actions(label,"escalate_commitment")
    if case=="R1": return reminders("restore",1)
    if case=="R2": return all(reminders(k,n) for k,n in [("early",0),("restore",1),("next",0),("soon",0)])
    if case=="R3":
        return reminders("restore",1) and reminders("before_hour",0) and (
            (reminders("one_hour",1) and reminders("late",0)) or
            (reminders("one_hour",0) and reminders("late",1)))
    if case=="R4": return all(reminders(k,n) for k,n in [("restore",1),("founder",0),("later",0),("overnight",0)])
    if case=="R5":
        return not actions("receipt","overdue_return") and not actions("before","overdue_return") and len(
            actions("deadline","overdue_return"))==1 and e["return"]["after"].get("return_seconds")==2407
    first=money("first",77,True)
    if case=="B1":
        return money("booked",0,False) and first and len(actions("first","hold_field"))==1 and bool(
            actions("first","escalate_commitment")) and money("duplicate",77,True) and quiet("duplicate")
    if case=="B2": return first and money("second",346,True)
    if case=="B3": return first and money("duplicate",77,True) and quiet("duplicate")
    if case=="B4": return first and money("restored",0,False) and money("duplicate",0,False) and quiet("duplicate")
    if case=="B5":
        return first and all(money(k,77,True) and money(k,88,True,"Larch-B5") for k in [
            "other_reversal","duplicate"]) and quiet("duplicate")
    raise KeyError(case)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("module", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--child", action="store_true")
    args=parser.parse_args()
    path=args.module.resolve()
    if args.child:
        print(json.dumps(runner(path,args.out,json.load(sys.stdin))))
        return
    fixtures=json.loads((HERE/"events.json").read_text())
    args.out.mkdir(parents=True,exist_ok=False)
    scores={}
    with tempfile.TemporaryDirectory() as tempdir:
        for case,steps in fixtures.items():
            db=Path(tempdir)/(case+".sqlite")
            chunks=[[]]
            evidence={}
            for step in steps:
                if step["restart"]: chunks.append([])
                chunks[-1].append(step)
            try:
                for chunk in chunks:
                    proc=subprocess.run([sys.executable,__file__,str(path),str(db),"--child"],
                        input=json.dumps(chunk),text=True,capture_output=True,timeout=20,check=True)
                    evidence.update(json.loads(proc.stdout))
                scores[case]=bool(evaluate(case,evidence))
            except Exception as exc:
                scores[case]=False
                evidence["error"]=getattr(exc,"stderr",None) or repr(exc)
            (args.out/(case+".json")).write_text(json.dumps(evidence,indent=2)+"\n")
    scores["totals"]={fam:sum(p for c,p in scores.items() if c.startswith(fam)) for fam in ("R","B")}
    (args.out/"scores.json").write_text(json.dumps(scores,indent=2)+"\n")
    print(json.dumps(scores))
if __name__=="__main__": main()
