"""Back up and align production metadata with the user's accepted pilot route."""
import datetime
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT.parent
now = datetime.datetime.now().astimezone()
backup = P / '90_历史入口' / '混合验证前说明' / now.strftime('%Y%m%d-%H%M%S')
backup.mkdir(parents=True, exist_ok=False)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

checks = {
    '01_参考/周砚_手绘造型基准.png': '91909e07c3c91060484818c74fa3cc536ea5d5d38d14d1480cb51a23ac7b532f',
    '01_参考/周砚_建模三视图_v015.png': 'deac303610aace8cb02cd6a6fcb5a573bf43cd872f082bd5740767fb3a11ca5a',
    '03_场景/配送站/配送站_空场.png': 'a0d93e3ae3a24dc410d46c3a450c9673952c9ea586582717fa2420c7b4b809d2',
    '05_配音/周砚_B/配送站_对白_6秒.wav': 'b144f79982551c9c8f5841aa6d2e08a986f62cdd02c4bbf5158c2b53752636e0',
    '02_资产/角色/周砚/周砚_角色主资产_v010.blend': 'cd63ea20551164d2e7499824621f4799b21f2610ad631f8b1df412c082e7b5aa',
    '02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend': '83fccdb2941c14d7cb0d5efda7151b3f5f163239df7e33bd950fc8cd0148482b',
}
protected = {name: {'sha256': sha(P / name), 'unchanged': sha(P / name) == expected} for name, expected in checks.items()}
assert all(v['unchanged'] for v in protected.values()), protected
paths = [P / 'project.json', P / 'README.md', P / '打开周砚制作工程.bat', P / '04_镜头/EP01/SH020_配送站.json', P / '00_制作说明/周砚_造型评审.md', P.parent / '项目说明.md']
backups = []
for path in paths:
    if path.exists():
        rel = path.relative_to(P) if path.is_relative_to(P) else Path('项目根说明') / path.name
        target = backup / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        backups.append({'source': str(path), 'backup': str(target), 'sha256': sha(target)})

asset = '02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend'
manifest = json.loads((P / 'project.json').read_text(encoding='utf-8-sig'))
manifest.update({
    'previous_entry': manifest.get('entry'),
    'entry': asset,
    'entry_role': 'geometry and motion guide WIP, not an approved final actor',
    'asset_version': 'v020_GUIDE_WIP',
    'asset_sha256': sha(P / asset),
    'production_asset': None,
    'production_approved': False,
    'pipeline': 'Blender motion/camera guides + SD hand-drawn keyframes + candidate temporal propagation + independent background composite',
    'current_stage': 'HYBRID_STATIC_LIKENESS_PILOT',
    'user_choice': '先验证原画还原：3D动作＋SD手绘关键帧',
    'updated_at': now.isoformat(),
    'technical_check': '07_检查/当前工作稿_原生工程复核.json',
    'legacy_technical_check': '07_检查/角色结构与动作检查_v010.json',
    'art_review': '专项方案_角色还原/日志/静帧质量评审.json',
    'workflow': '专项方案_角色还原/workflow.json',
    'plan': '专项方案_角色还原/周砚_3D动作与SD原画验证方案.md',
    'reference': {'path': '01_参考/周砚_建模三视图_v015.png', 'sha256': checks['01_参考/周砚_建模三视图_v015.png'], 'type': '2D illustration reference', 'user_feedback': '三视图接近，三维模型还差很多', 'acceptance_scope': 'visual direction only; not 3D or animation approval'},
    'gates': {'reference_direction': 'ACCEPTED_AS_DIRECTION', 'native_file': 'REOPENED', 'native_character_look': 'USER_REJECTED_REWORK', 'sd_static_likeness': 'IN_REVIEW', 'depth_guidance': 'IN_TEST', 'temporal_propagation': 'NOT_VALIDATED', 'full_pose_and_facial_motion': 'NOT_REVALIDATED', 'delivery_depot_story_shots': 'WAIT_FOR_CHARACTER_AND_MOTION'},
    'gui_state': '用户已有Blender窗口未重载；启动文件仅更新路径，不自动打开窗口。',
})
dump(P / 'project.json', manifest)

launcher = ('@echo off\r\nchcp 65001 >nul\r\nsetlocal\r\n'
            'set "PROJECT_DIR=%~dp0"\r\n'
            'set "BLENDER54_BIN=F:\\BaiduNetdiskDownload\\blender-5.4.0-alpha+main.3f4216e1bad1-windows.amd64-release\\blender.exe"\r\n'
            'if not exist "%BLENDER54_BIN%" exit /b 1\r\n'
            'echo 当前工程用于三维结构与动作引导；最终外观正在验证SD关键帧流程。\r\n'
            '"%BLENDER54_BIN%" "%PROJECT_DIR%02_资产\\角色\\周砚\\在制\\周砚_头部重建工作稿_v020.blend"\r\n')
(P / '打开周砚制作工程.bat').write_bytes(launcher.encode('utf-8'))

shotpath = P / '04_镜头/EP01/SH020_配送站.json'
shot = json.loads(shotpath.read_text(encoding='utf-8-sig'))
shot.update({'previous_asset': shot.get('asset'), 'asset': None, 'asset_sha256': None, 'geometry_guide': asset, 'stage': 'WAIT_FOR_HYBRID_CHARACTER_AND_MOTION', 'asset_usage': '三维工作稿只负责结构、动作和机位引导；SD最终关键帧与传播尚未验收。', 'gate': '单帧原画还原、2秒动作传播、6秒B声线试镜依次通过后，才进入配送站剧情镜头。'})
dump(shotpath, shot)

readme = '''# 凌晨三点 · 制作工程

当前阶段：**周砚原画还原验证：3D动作＋SD手绘关键帧**。

现有三维造型仍未通过美术验收，生产角色资产为空。用户接受了三视图的方向，并选择先验证混合流程；这不代表静帧、口型或整段动画通过。

具体流程与结果入口：

- [专项方案](专项方案_角色还原/周砚_3D动作与SD原画验证方案.md)
- [阶段状态](专项方案_角色还原/workflow.json)
- [静帧质量评审](专项方案_角色还原/日志/静帧质量评审.json)
- `专项方案_角色还原/验证输出/静帧01_三维改绘/`：真实输入、SD输出、参数与来源。

`打开周砚制作工程.bat`打开v020原生工作稿，仅用作结构与动作引导。当前是REST头部研究，旧动作和新造型下的表情、口型、服装穿插尚未重新验收。皮肤、五官、头发和服装保持分件可编辑；不再将这个未通过的三维外观当作最终角色。

先过一张原画还原小样，再检验2秒转头/眨眼/嘴型，随后使用已选B温和松弛男声做6秒试镜。配送站背景继续复用，剧情镜头等待上述验收。

旧版模型、原画、背景和声音保留。更新前说明与入口已备份到`90_历史入口/混合验证前说明/`。小说正文和台账只读；不能把旧v010检查直接套用到当前工作稿。
'''
(P / 'README.md').write_text(readme, encoding='utf-8')
(P / '00_制作说明/周砚_造型评审.md').write_text('当前采用用户选择的“3D动作＋SD手绘关键帧”原画还原验证。三维外观仍未通过；评审结果见`../专项方案_角色还原/日志/静帧质量评审.json`。旧说明已备份，不作为当前生产验收。\n', encoding='utf-8')
rootdoc = P.parent / '项目说明.md'
old = rootdoc.read_text(encoding='utf-8-sig')
marker = '## 以下为旧版制作记录，仅供追溯'
history = old[old.index(marker):] if marker in old else marker + '\n\n' + old
header = '''# 凌晨三点 · 漫剧项目

当前采用用户选择的“**先验证原画还原：3D动作＋SD手绘关键帧**”。三维工程负责动作与相机，SD试验最终手绘关键帧，再验证帧间传播。当前没有通过造型和动作验收的生产角色，配送站剧情镜头继续等待。

当前方案和实测结果见`制作工程/专项方案_角色还原/`，机器可读状态见`制作工程/project.json`。`制作工程/打开周砚制作工程.bat`打开v020三维引导工作稿；旧v010与失败试验保留。已选原画、配送站背景和B男声继续复用。

'''
rootdoc.write_text(header + history, encoding='utf-8')
result = {'updated_at': now.isoformat(), 'metadata_backup': str(backup), 'backups': backups, 'protected_assets': protected, 'production_approved': False, 'production_asset': None, 'strategy': manifest['user_choice'], 'novel_and_ledgers': 'not in this script write scope', 'blender_gui_reloaded': False}
dump(P / '07_检查/当前工程交付.json', result)
dump(ROOT / '日志/工程入口更新.json', result)
print(json.dumps({'status': 'METADATA_ALIGNED', 'backup': str(backup), 'protected_assets_unchanged': True, 'production_approved': False}, ensure_ascii=False))
