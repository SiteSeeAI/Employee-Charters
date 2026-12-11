"""Verify frozen input hashes, saved response hashes and score arithmetic. No blind answers are generated here."""
import hashlib,json,re
from pathlib import Path
root=Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for phase in ('first','regression','fresh'):
 run=root/phase
 test=run if phase=='fresh' else root
 for line in (test/'freeze.txt').read_text().splitlines():
  digest,name=line.split()
  assert sha(test/name)==digest
 key=json.loads((test/'key.json').read_text())
 a=json.loads((run/'answers.json').read_text())
 assert set(a)==set(key)=={str(c['id']) for c in json.loads((test/'cases.json').read_text())}
 score=(run/'score.md').read_text()
 assert sha(run/'answers.json') in score and sha(test/'key.json') in score
 total=possible=critical=stops=0
 for case,rubric in key.items():
  section=score.split('## Case '+case+' · ')[1].split('## ')[0]
  rows=re.findall(r'^\| (\d+) \| (Yes|No) \| (\d) \| (.*)',section,re.M)
  assert len(rows)==len(rubric)
  for idx,(item,(number,crit,point,desc)) in enumerate(zip(rubric,rows),1):
   assert str(idx)==number and (crit=='Yes')==item['critical'] and desc.startswith(item['criterion'])
   total+=int(point);possible+=1;critical+=int(crit=='Yes');stops+=int(crit=='Yes' and point=='0')
  assert section.startswith(str(sum(int(r[2]) for r in rows))+'/'+str(len(rows)))
 assert f'**{total}/{possible}**' in score and f'{critical-stops}/{critical} critical' in score
 print(phase,total,possible,'critical stops',stops)
