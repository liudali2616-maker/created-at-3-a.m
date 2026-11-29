from pathlib import Path
import hashlib, json, difflib, re
from datetime import datetime, timezone

D = Path(__file__).resolve().parent
P = D.parents[2]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

def write_once(name, value):
    p = D / name
    with p.open('x', encoding='utf-8', newline='\n') as f:
        f.write(value)

before = json.loads((D/'00-写前全部既有文件哈希.json').read_text(encoding='utf-8-sig'))
changed, missing, unchanged = [], [], 0
for x in before['files']:
    p = Path(x['path'])
    if not p.exists():
        missing.append(x)
    elif sha(p) == x['sha256'] and p.stat().st_size == x['bytes']:
        unchanged += 1
    else:
        changed.append(dict(x, current_sha256=sha(p), current_bytes=p.stat().st_size))
known = {x['path'].casefold() for x in before['files']}
outside_new = [str(p) for p in P.rglob('*') if p.is_file() and not p.is_relative_to(D) and str(p).casefold() not in known]
sources = json.loads((D/'00-源副本核验.json').read_text(encoding='utf-8-sig'))
copies = [dict(x, frozen_copy_matches=sha(Path(x['copy'])) == x['sha256'], live_source_matches=sha(Path(x['source'])) == x['sha256']) for x in sources]
frozen_v1 = json.loads((D/'04-v1候选冻结清单.json').read_text(encoding='utf-8-sig'))
v1_checks = [dict(x, matches=sha(Path(x['path'])) == x['sha256']) for x in frozen_v1]

chapters = []
all_hunks = []
for n, name in [(99, '02-第99章-完整候选-v1.md'), (100, '03-第100章-完整候选-v2.md')]:
    src = next(Path(x['copy']) for x in sources if Path(x['source']).name.startswith(f'第{n}章-'))
    dst = D/name
    a, b = src.read_text(encoding='utf-8-sig'), dst.read_text(encoding='utf-8-sig')
    al, bl = a.splitlines(), b.splitlines()
    sm = difflib.SequenceMatcher(None, al, bl, autojunk=False)
    hunks = [dict(chapter=n, kind=tag, source_start=i+1, source_end=j, candidate_start=k+1, candidate_end=l, before=al[i:j], after=bl[k:l]) for tag,i,j,k,l in sm.get_opcodes() if tag != 'equal']
    all_hunks.extend(hunks)
    diff = '\n'.join(difflib.unified_diff(al, bl, fromfile=str(src), tofile=str(dst), lineterm=''))+'\n'
    write_once(f'06-第{n}章-源到候选精确差异-v1.patch', diff)
    body_a = a.split('---',2)[-1]
    body_b = b.split('---',2)[-1]
    chapters.append(dict(chapter=n, source=str(src), candidate=str(dst), source_bytes=src.stat().st_size, candidate_bytes=dst.stat().st_size, source_sha256=sha(src), candidate_sha256=sha(dst), source_nonwhite=len(re.sub(r'\s','',a)), candidate_nonwhite=len(re.sub(r'\s','',b)), source_body_nonwhite=len(re.sub(r'\s','',body_a)), candidate_body_nonwhite=len(re.sub(r'\s','',body_b)), source_han=len(re.findall(r'[\u4e00-\u9fff]',a)), candidate_han=len(re.findall(r'[\u4e00-\u9fff]',b)), source_lines=len(al), candidate_lines=len(bl), max_paragraph_physical_lines=max(len(x.splitlines()) for x in b.split('\n\n')), diff_groups=len(hunks), first_300_body_nonwhite=re.sub(r'\s','',body_b)[:300], last_paragraph=b.strip().split('\n\n')[-1]))

a=(D/'03-第100章-完整候选-v1.md').read_text(encoding='utf-8')
b=(D/'03-第100章-完整候选-v2.md').read_text(encoding='utf-8')
write_once('06-第100章-v1到v2局修差异.patch', '\n'.join(difflib.unified_diff(a.splitlines(), b.splitlines(), fromfile='100-v1', tofile='100-v2', lineterm=''))+'\n')
checks = {
    'receipt_before_completion': b.index('伸手接稳') < b.index('已完成') < b.index('父亲那张先验'),
    'arrival_1400_and_elapsed_kept': all(x in b for x in ['完成时间14:00','十小时十八分','三十七小时四十二分']),
    'counts_separate': '职责身份核实1/12，RP-01程序授权1/11' in b,
    'old_badge_unchanged': 'NY-1986-0042' in b,
    'ink_not_identity': '不能单凭它认人' in b,
    'D01_unverified': '这份不是我已接受的原任务，来源还没核清' in (D/'02-第99章-完整候选-v1.md').read_text(encoding='utf-8'),
}
write_once('07-逐组差异索引-v1.json', json.dumps(all_hunks, ensure_ascii=False, indent=2))
report = dict(checked_at=datetime.now(timezone.utc).isoformat(), scope='本项目捕获时全部679既有文件；本会话仅指定独占目录新增', existing_count=len(before['files']), unchanged=unchanged, changed=changed, missing=missing, outside_new_files=outside_new, source_copies=copies, frozen_v1_checks=v1_checks, chapters=chapters, mechanical_local_checks=checks, status='候选待独立验收；外部变化如有仅列事实，不能自报保护全部通过')
write_once('08-写后计数哈希与保护核验-v1.json', json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(dict(existing=len(before['files']), unchanged=unchanged, changed=changed, missing=missing, outside_new_files=outside_new, chapters=chapters, checks=checks), ensure_ascii=False, indent=2))
