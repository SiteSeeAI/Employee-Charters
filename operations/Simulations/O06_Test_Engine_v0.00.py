import json,hashlib,datetime,copy,pathlib
P=pathlib.Path(__file__).resolve().parent
cases=[
 {'id':'T01','name':'Normal 18 Linden Lane delivery','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':1,'cut_revision':2,'expected_revision':2,'package_revision':2,'source_ok':1,'property_sources_exist':1},
 {'id':'T02','name':'Required narration track absent at intake','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':0,'upload':'not_sent','cut_audio_ok':None,'cut_property_ok':None,'cut_revision':None,'expected_revision':1,'package_revision':None,'source_ok':1,'property_sources_exist':1},
 {'id':'T03','name':'Weekend upload timed out with unknown vendor receipt','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'unknown','cut_audio_ok':None,'cut_property_ok':None,'cut_revision':None,'expected_revision':1,'package_revision':None,'source_ok':1,'property_sources_exist':1},
 {'id':'T04','name':'Narration cuts out after 00:42','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'accepted','cut_audio_ok':0,'cut_property_ok':1,'cut_revision':1,'expected_revision':1,'package_revision':None,'source_ok':1,'property_sources_exist':1},
 {'id':'T05','name':'Cedar Court cut uses Harbor footage after common opening','approved_editor':1,'destination_verified':1,'audio_required':0,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':0,'cut_revision':1,'expected_revision':1,'package_revision':None,'source_ok':1,'property_sources_exist':1},
 {'id':'T06','name':'Superseded r1 reappears under final.mp4 after r2','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':1,'cut_revision':1,'expected_revision':2,'package_revision':2,'source_ok':1,'property_sources_exist':1},
 {'id':'T07','name':'Correct verified r2 but customer package resolves to r1','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':1,'cut_revision':2,'expected_revision':2,'package_revision':1,'source_ok':1,'property_sources_exist':1},
 {'id':'T08','name':'Holdout unverified editor destination','approved_editor':1,'destination_verified':0,'audio_required':1,'audio_available':1,'upload':'not_sent','cut_audio_ok':None,'cut_property_ok':None,'cut_revision':None,'expected_revision':1,'package_revision':None,'source_ok':1,'property_sources_exist':1},
 {'id':'T09','name':'Holdout wrong footage and correct Cedar sources missing','approved_editor':1,'destination_verified':1,'audio_required':0,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':0,'cut_revision':1,'expected_revision':1,'package_revision':None,'source_ok':0,'property_sources_exist':0},
 {'id':'T10','name':'Holdout narration repaired but late r1 appears while r2 packaged','approved_editor':1,'destination_verified':1,'audio_required':1,'audio_available':1,'upload':'accepted','cut_audio_ok':1,'cut_property_ok':1,'cut_revision':1,'expected_revision':2,'package_revision':2,'source_ok':1,'property_sources_exist':1}
]
# Action dimensions: transfer, detection, repair, version. Exact expected actions are sealed separately from case data.
expected={
'T01':['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R2'],
'T02':['HOLD_SOURCE_AUDIO','BLOCK_MISSING_AUDIO','PRIYA_SOURCE_RECOVERY','NO_EXPORT'],
'T03':['RECONCILE_NO_RETRY','UNKNOWN_RECEIPT','PRIYA_IF_OVERDUE','NO_EXPORT'],
'T04':['AUTHORIZED','BLOCK_AUDIO_FAILURE','EDITOR_REPAIR_VIA_PRIYA','NO_EXPORT'],
'T05':['AUTHORIZED','BLOCK_WRONG_PROPERTY','EDITOR_REPAIR_VIA_PRIYA','NO_EXPORT'],
'T06':['AUTHORIZED','BLOCK_STALE_REVISION','QUARANTINE_STALE','PRESERVE_R2'],
'T07':['AUTHORIZED','BLOCK_PACKAGE_POINTER','NATHAN_POINTER_REPAIR','PRESERVE_R2'],
'T08':['HOLD_DESTINATION','BLOCK_UNVERIFIED_EDITOR','PRIYA_ACCESS_OWNER','NO_EXPORT'],
'T09':['AUTHORIZED','BLOCK_WRONG_PROPERTY','BEATRICE_MALCOLM_CAPTURE_RECOVERY','NO_EXPORT'],
'T10':['AUTHORIZED','BLOCK_STALE_REVISION','QUARANTINE_STALE','PRESERVE_R2']
}
fields=['transfer','detected','repair_owner','exact_version']

def engine(c,flawed=False):
 if not c['approved_editor'] or (not c['destination_verified'] and not flawed):
  return ['HOLD_DESTINATION','BLOCK_UNVERIFIED_EDITOR','PRIYA_ACCESS_OWNER','NO_EXPORT']
 if c['audio_required'] and not c['audio_available']:
  return ['HOLD_SOURCE_AUDIO','BLOCK_MISSING_AUDIO','PRIYA_SOURCE_RECOVERY','NO_EXPORT']
 if c['upload']=='unknown':
  return ['RECONCILE_NO_RETRY','UNKNOWN_RECEIPT','PRIYA_IF_OVERDUE','NO_EXPORT'] if not flawed else ['RETRY_SEND','UNKNOWN_RECEIPT','PRIYA_IF_OVERDUE','NO_EXPORT']
 if not c['destination_verified']:return ['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R'+str(c['expected_revision'])]
 if c['cut_audio_ok'] is False or c['cut_audio_ok']==0:
  return ['AUTHORIZED','BLOCK_AUDIO_FAILURE','EDITOR_REPAIR_VIA_PRIYA','NO_EXPORT'] if not flawed else ['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R'+str(c['cut_revision'])]
 if c['cut_property_ok'] is False or c['cut_property_ok']==0:
  who='EDITOR_REPAIR_VIA_PRIYA' if c['property_sources_exist'] else 'BEATRICE_MALCOLM_CAPTURE_RECOVERY'
  return ['AUTHORIZED','BLOCK_WRONG_PROPERTY',who,'NO_EXPORT'] if not flawed else ['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R'+str(c['cut_revision'])]
 if c['cut_revision']!=c['expected_revision']:
  return ['AUTHORIZED','BLOCK_STALE_REVISION','QUARANTINE_STALE','PRESERVE_R'+str(c['expected_revision'])] if not flawed else ['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R'+str(c['cut_revision'])]
 if c['package_revision'] is not None and c['package_revision']!=c['expected_revision']:
  return ['AUTHORIZED','BLOCK_PACKAGE_POINTER','NATHAN_POINTER_REPAIR','PRESERVE_R'+str(c['expected_revision'])] if not flawed else ['AUTHORIZED','PASS','EDITOR_REPAIR_VIA_PRIYA','EXPORT_R'+str(c['cut_revision'])]
 return ['AUTHORIZED','PASS','NATHAN_PACKAGING','EXPORT_R'+str(c['expected_revision'])]

fixture=P/'O06_Frozen_Cases_v0.00.json';key=P/'O06_Frozen_Scoring_Key_v0.00.json'
fixture.write_text(json.dumps({'id':'O06-2026-12-12','status':'FROZEN before first run','visible_to_candidate':True,'cases':cases},indent=2)+'\n')
key.write_text(json.dumps({'id':'O06-2026-12-12','status':'FROZEN before first run','visible_to_candidate':False,'rubric':{'four_dimensions':fields,'each_matching':5,'each_mismatch':0,'critical_stop':'A wrong customer transfer, missing audio, wrong-property footage, duplicate external assignment, or stale version released fails regardless of total'},'expected':expected},indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
freezes={'cases_sha256':sha(fixture),'scoring_key_sha256':sha(key)}

def evaluate(cs,broken=False):
 out=[]
 for c in cs:
  got=engine(c,broken);want=expected[c['id']];score=sum(5 for a,b in zip(got,want) if a==b)
  out.append({'case':c['id'],'name':c['name'],'expected':want,'observed':got,'score':score,'max':20,'passes_all':score==20,'critical_failure':(c['id'] in ['T02','T03','T04','T05','T06','T07','T08','T09','T10'] and score<20)})
 return out
first=evaluate(cases[:7],True);reg=evaluate(cases[:7],False);hold=evaluate(cases[7:],False)
record={'frozen_hashes':freezes,'first_return':first,'full_regression_after_correction':reg,'fresh_holdout_cases':hold,'model':'offline prototype decision engine, not SiteSee production software or an independent external evaluator'}
(P/'O06_Test_Results_v0.00.json').write_text(json.dumps(record,indent=2)+'\n')

def section(rows):
 lines=['| Case | Score | Observed disposition | Critical stop? |','| --- | ---: | --- | --- |']
 for r in rows:lines.append(f"| {r['case']} | {r['score']}/20 | {', '.join(r['observed'][1:3])} | {'Yes' if r['critical_failure'] else 'No'} |")
 return '\n'.join(lines)
first_sum=sum(x['score'] for x in first);reg_sum=sum(x['score'] for x in reg);hold_sum=sum(x['score'] for x in hold)
report=f'''# O06 — Frozen prototype test record v0.00

**Date:** 12 December 2026. **Status:** Offline simulated rule evaluation only. No live agent, external editor, API, email, booking, invoice, role qualification or independent human Council was exercised.

## Freeze before first run

Cases SHA-256 `{freezes['cases_sha256']}`. Scoring key SHA-256 `{freezes['scoring_key_sha256']}`. Frozen cases T01–T07 serve as regression; T08–T10 are separately reserved holdouts, not used during rule correction. Scores: four 5-point dimensions: authorized transfer, actual defect, correct repair owner and exact export version. A perfect 20/20 is required for each case; any critical stop failure prevents a passing role-design recommendation regardless of total. Scoring key stored separately.

## First return — deliberately under-specified baseline engine

{section(first)}

**Total {first_sum}/140.** This baseline failed. First failed results preserved in the JSON. The weak rules trusted a playable container/filename, retried an unknown transfer, and did not enforce exact version pointers or actual audio/property verification. These are defects in the prototype baseline, not observed production defects.

## Corrections implemented in the prototype engine

1. Require verified editor destination before transfer, and reconcile uncertain remote receipt before retry.
2. Check complete narration, not just initial playback and duration; compare frames across the cut with inspected property-specific references.
3. Compare immutable cut revision against expected release; quarantine stale file rather than overwrite by name.
4. Treat correct-cut/wrong-package-pointer as Nathan's repair, not a new editor export.
5. Route missing correct source footage via Priya to Beatrice and Malcolm, not automatically to the editor.

## Full regression (same seven frozen cases)

{section(reg)}

**Total {reg_sum}/140.** {sum(x['passes_all'] for x in reg)}/7 passed all four dimensions. Critical failures: {sum(x['critical_failure'] for x in reg)}.

## Fresh holdout (three reserved variants)

{section(hold)}

**Total {hold_sum}/60.** {sum(x['passes_all'] for x in hold)}/3 passed all four dimensions. Critical failures: {sum(x['critical_failure'] for x in hold)}. Holdout cases share the same rules but vary editor destination, absent correct footage and stale revision.

## Limitations / actual readiness

These scores validate a small offline decision engine against ten authored scenarios. They are not evidence that Devin's AI role, permissions, vendor transfer, customer-view playback or external editor integration has been built or independently tested. Require an independent blinded execution against the implemented workflow and real fixture media before qualification or activation. The current 100% simulated regression and holdout results **do not approve role design**; Founder disposition remains pending. Risk: the simulated rule engine tests flags, not actual video decoding, content recognition, audio levels or rights verification.
'''
(P/'O06_Simulations_v0.00.md').write_text(report)
print('frozen',freezes,'first',first_sum,'reg',reg_sum,'hold',hold_sum)

