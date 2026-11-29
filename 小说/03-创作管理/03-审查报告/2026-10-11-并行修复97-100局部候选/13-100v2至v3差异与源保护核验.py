from pathlib import Path
import hashlib, json, difflib, re
from datetime import datetime, timezone

D = Path(__file__).resolve().parent
P = D.parents[2]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write_new(path, text):
    with path.open('x', encoding='utf-8', newline='\n') as f: f.write(text)

v2=D/'03-第100章-完整候选-v2.md'; v3=D/'12-第100章-完整候选-v3.md'
a=v2.read_text(encoding='utf-8-sig'); b=v3.read_text(encoding='utf-8-sig')
patch='\n'.join(difflib.unified_diff(a.splitlines(), b.splitlines(), fromfile='第100章候选v2（冻结）', tofile='第100章候选v3（送审）', lineterm=''))+'\n'
write_new(D/'14-第100章-v2至v3唯一局修差异.patch', patch)
old=json.loads((D/'00-写前全部既有文件哈希.json').read_text(encoding='utf-8-sig'))
changes=[]; missing=[]; same=0
for x in old['files']:
    p=Path(x['path'])
    if not p.exists(): missing.append(x)
    elif p.stat().st_size==x['bytes'] and sha(p)==x['sha256']: same+=1
    else: changes.append(dict(x,current_bytes=p.stat().st_size,current_sha256=sha(p)))
copies=json.loads((D/'00-源副本核验.json').read_text(encoding='utf-8-sig'))
source_checks=[dict(source=x['source'],copy=x['copy'],frozen_sha256=x['sha256'],live_source_sha256=sha(Path(x['source'])),copy_sha256=sha(Path(x['copy'])),source_and_copy_match=(sha(Path(x['source']))==x['sha256']==sha(Path(x['copy'])))) for x in copies]
frozen=json.loads((D/'11-交付文件冻结清单-v1.json').read_text(encoding='utf-8-sig'))
frozen_checks=[dict(path=x['path'],expected_sha256=x['sha256'],current_sha256=sha(Path(x['path'])),matches=sha(Path(x['path']))==x['sha256']) for x in frozen]
assert '墨水洇开' not in b and '黑色印痕' not in b and '等墨迹完全干' not in b
assert '纸上有字迹，也不能单凭它认人' in b
assert all(s in b for s in ['早上08:10','签名','NY-1986-0042','第七处记录逐项合拢','仅授权公开复核程序','职责身份核实1/12，RP-01程序授权1/11'])
assert b.index('伸手接稳') < b.index('已完成')
assert all(x['source_and_copy_match'] for x in source_checks)
assert all(x['matches'] for x in frozen_checks)
report=dict(checked_at=datetime.now(timezone.utc).isoformat(),approval='审阅会话独立阅读99v1/100v2后认可主体修复并限定返修材料表现；本文件仅按其意见核验该唯一局修',candidate=dict(path=str(v3),bytes=v3.stat().st_size,sha256=sha(v3),nonwhite=len(re.sub(r'\s','',b)),han=len(re.findall(r'[\u4e00-\u9fff]',b))),frozen_v2=dict(path=str(v2),bytes=v2.stat().st_size,sha256=sha(v2)),v2_to_v3_patch=dict(path=str(D/'14-第100章-v2至v3唯一局修差异.patch'),sha256=sha(D/'14-第100章-v2至v3唯一局修差异.patch')),checks=dict(removed_unsupported_ink_effects=True,ordinary_text_and_crosschecks_preserved=True,receipt_before_completion=True,time_and_counts_kept=True,source_copy_count=len(source_checks),all_copies_match=all(x['source_and_copy_match'] for x in source_checks),frozen_deliverable_count=len(frozen_checks),all_frozen_deliverables_match=all(x['matches'] for x in frozen_checks)),preexisting_project_snapshot=dict(captured=len(old['files']),unchanged=same,missing=len(missing),changed=changes),status='仅100v3送审；99v1、100v2及既有证据冻结；正文/台账未合并')
write_new(D/'15-100v3哈希与保护核验.json',json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(dict(candidate=report['candidate'],frozen_v2=report['frozen_v2'],patch=report['v2_to_v3_patch'],checks=report['checks'],snapshot=report['preexisting_project_snapshot']),ensure_ascii=False,indent=2))
