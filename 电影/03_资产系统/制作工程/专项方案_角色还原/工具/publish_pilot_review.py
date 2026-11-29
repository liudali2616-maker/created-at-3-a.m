"""Record a bounded pilot outcome and assemble an unchanged-input comparison."""
import datetime
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
P = ROOT.parent
OUT = ROOT / '验证输出/静帧01_三维改绘'
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

a = read(OUT / '参数与来源.json')
b = read(OUT / '参数与来源_候选B.json')
core = read(ROOT / '日志/Ezsynth核心检查.json')
assert a['status'] == b['status'] == 'GENERATED_NOT_APPROVED'
review = {
    'reviewed_at': datetime.datetime.now().astimezone().isoformat(),
    'reviewer': 'agent visual inspection, not user approval',
    'status': 'REWORK_NOT_APPROVED',
    'user_chosen_route': '先验证原画还原：3D动作＋SD手绘关键帧',
    'reference': '01_参考/周砚_建模三视图_v015.png',
    'candidate_A': {
        'path': str(OUT / 'SD_三维改绘_候选A.png'), 'sha256': a['output_sha256'], 'elapsed_seconds': a['elapsed_seconds'],
        'method': 'actual 3D beauty img2img + reference_only',
        'improved': ['hand-drawn hair and contour treatment'],
        'problems': ['head becomes more frontal than the guide', 'face and eyes drift from the selected reference', 'unrequested cyan background ornament'],
        'art_status': 'REWORK',
    },
    'candidate_B': {
        'path': str(OUT / 'SD_三维改绘_候选B.png'), 'sha256': b['output_sha256'], 'elapsed_seconds': b['elapsed_seconds'],
        'method': 'same seed/prompt/size/img2img settings + actual camera-depth ControlNet 0.7 until 0.75',
        'improved': ['more of the three-quarter orientation retained than A', 'drawn hair treatment instead of the original rigid clumps'],
        'problems': ['jaw proportions and narrow eye expression not yet matched', 'brow and nose shading too heavy', 'hair silhouette still differs', 'unrequested cyan background ornament', 'clothing only partially framed and not evaluated'],
        'art_status': 'REWORK',
    },
    'technical_result': 'Blender guide -> SD img2img/reference/depth runs locally at 512x640 on 4GB GPU. This does not establish final likeness or temporal quality.',
    'depth_test': {'status': 'GENERATED_AND_CONDITION_USED', 'source': str(OUT / '实际深度_来源.json'), 'angle_assessment': 'qualitative visual comparison only, no measured angular accuracy claim'},
    'ezsynth': {'commit': core['commit'], 'dll_hash_match': core['published_hash_match'], 'core_smoke': core['core_smoke'], 'scope': 'synthetic identical guides at 128x128, CPU', 'identity_guide_mae': core['identity_guide_mae'], 'limitation': 'Output is distorted and error is substantial under the tiny low-iteration smoke configuration. No reconstruction or propagation quality pass.', 'sequence_test': 'NOT_RUN'},
    'next_bounded_test': 'Improve reference likeness and isolate character from background before trying motion. Stronger reference conditioning or localized corrections must be compared to the selected reference; no full-episode batch.',
    'not_validated': ['cross-angle identity', 'full body and fitted clothing', 'joint motion', 'blink and mouth shape preservation', 'temporal propagation', 'lip sync', 'final output resolution'],
    'story_shots_started': False,
    'production_asset': None,
}
dump(ROOT / '日志/静帧质量评审.json', review)
for meta_path in [OUT / '参数与来源.json', OUT / '参数与来源_候选B.json']:
    meta = read(meta_path)
    meta['art_review'] = 'REWORK_NOT_APPROVED'
    meta['review_file'] = str(ROOT / '日志/静帧质量评审.json')
    dump(meta_path, meta)

workflow = read(ROOT / 'workflow.json')
workflow['status'] = 'STATIC_LIKENESS_REWORK'
workflow['stages'][0].update({'status': 'GENERATED_REWORK_NOT_APPROVED', 'review': '日志/静帧质量评审.json', 'method': 'A: actual beauty + reference_only; B: same settings plus actual camera-depth', 'not_tested': ['cross-angle identity', 'temporal consistency', 'lip sync', 'full body costume']})
dump(ROOT / 'workflow.json', workflow)
project = read(P / 'project.json')
project['current_stage'] = 'HYBRID_STATIC_LIKENESS_REWORK'
project['gates']['sd_static_likeness'] = 'AGENT_REWORK_NOT_APPROVED'
project['gates']['depth_guidance'] = 'CONDITION_RUN_ANGLE_IMPROVED_QUALITATIVELY'
project['gates']['temporal_propagation'] = 'CORE_CALL_ONLY_SEQUENCE_NOT_VALIDATED'
project['updated_at'] = review['reviewed_at']
dump(P / 'project.json', project)

font_path = next(path for path in [Path('C:/Windows/Fonts/msyh.ttc'), Path('C:/Windows/Fonts/simhei.ttf')] if path.exists())
title_font = ImageFont.truetype(str(font_path), 34)
label_font = ImageFont.truetype(str(font_path), 24)
note_font = ImageFont.truetype(str(font_path), 22)
sheet = Image.new('RGB', (2148, 830), '#f4f0e7')
draw = ImageDraw.Draw(sheet)
draw.text((28, 18), '周砚｜单帧原画还原验证 · 2026-10-18', font=title_font, fill='#20252b')
entries = [
    ('二维参考 · 已选方向', '输入_原画四分之三裁切.png'),
    ('实际三维引导 · 未通过造型', '输入_实际三维渲染.png'),
    ('SD A · 参考控制 · 85秒', 'SD_三维改绘_候选A.png'),
    ('SD B · 增加真实深度 · 97秒', 'SD_三维改绘_候选B.png'),
]
for i, (label, filename) in enumerate(entries):
    x = 26 + i * 530
    draw.text((x, 76), label, font=label_font, fill='#20252b')
    im = Image.open(OUT / filename).convert('RGB')
    assert im.size == (512, 640)
    sheet.paste(im, (x, 116))
draw.text((28, 774), '评审：B的转头角度控制有改善；脸型、眉眼、发型仍需校准。尚未验证动画、口型和时序稳定。', font=note_font, fill='#77452b')
sheet_path = OUT / '周砚_原画与3D_SD对照.png'
sheet.save(sheet_path)

protection = read(ROOT / '日志/工程入口更新.json')['protected_assets']
after = {name: {'sha256': sha(P / name), 'unchanged': sha(P / name) == item['sha256']} for name, item in protection.items()}
assert all(item['unchanged'] for item in after.values())
files = [ROOT / '周砚_3D动作与SD原画验证方案.md', ROOT / 'workflow.json', ROOT / '日志/静帧质量评审.json', sheet_path, OUT / 'SD_三维改绘_候选A.png', OUT / 'SD_三维改绘_候选B.png']
delivery = {'status': 'PILOT_REVIEW_DELIVERED_NOT_ART_APPROVED', 'files': [{'path': str(path), 'sha256': sha(path)} for path in files], 'protected_assets_after_test': after, 'source_blends_saved': False, 'full_episode_started': False, 'remaining_gate': 'character likeness before motion test'}
dump(ROOT / '日志/本轮交付与保护检查.json', delivery)
print(json.dumps({'status': delivery['status'], 'comparison': str(sheet_path), 'protected_assets_unchanged': True, 'production_approved': False}, ensure_ascii=False))
