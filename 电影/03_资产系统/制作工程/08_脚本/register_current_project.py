"""Register a verified working actor, update entries, preserve prior versions."""
from pathlib import Path
import hashlib,json,datetime,shutil
P=Path(__file__).resolve().parents[1];ROOT=P.parent
BLENDER=Path(r'F:\BaiduNetdiskDownload\blender-5.4.0-alpha+main.3f4216e1bad1-windows.amd64-release\blender.exe')
ENTRY='02_资产/角色/周砚/周砚_角色主资产_v010.blend'
ACTOR=P/ENTRY
QA=P/'07_检查'/'角色结构与动作检查_v010.json'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write_json(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def safe_move(src,dst):
    # Every moved file is checked against this explicitly owned project root.
    assert src.resolve().is_relative_to(P.resolve()),str(src)
    assert dst.resolve().is_relative_to(P.resolve()),str(dst)
    if dst.exists():raise FileExistsError(str(dst))
    before=digest(src);dst.parent.mkdir(parents=True,exist_ok=True);src.rename(dst)
    assert digest(dst)==before
    return {'from':str(src),'to':str(dst),'sha256':before}
assert ACTOR.is_file() and QA.is_file() and BLENDER.is_file()
qa=json.loads(QA.read_text(encoding='utf-8'))
assert qa['topology']['components']==[13380]
assert all(r['unweighted']==0 and r['max_def_weight_sum_error']<1e-4 for r in qa['checks'].values())
assert not qa['old_cutout_objects'] and not qa['invalid_face_drivers']
qa['visual_review']={
  'reviewer':'制作代理直接检查本轮实际渲染；非独立美术评审',
  'reviewed':['正面','三分之四','侧面','半身','31帧陈述抬手','101帧追问转头','双眼全闭正面与侧面'],
  'sample_result':'本轮抽检未见旧二维拼接断裂；眉线被眨眼拉裂与裤腰穿插已修正。',
  'art_status':'NOT_APPROVED',
  'remaining':['脸型、眼形和五官仍偏通用三维头像，与手绘基准存在差距。','发束过整齐，需要更自然的碎发轮廓。','服装需要进一步完善翻领、卷袖、门襟和褶皱设计。','当前为三色带加轮廓线的NPR候选，未达到手绘基准的笔触与电影画面质感。','尚未做全关节运动范围和连续全片穿插验收。']
}
qa['status']='LIMITED_TECHNICAL_SAMPLES_REVIEWED_ART_NOT_APPROVED'
write_json(QA,qa)
manifest=json.loads((P/'project.json').read_text(encoding='utf-8'))
for copy in manifest['copies']:
    assert digest(P/copy['copy'])==copy['sha256'],copy['copy']
manifest.update({
 'entry':ENTRY,'current_stage':'ZHOUYAN_LOOKDEV','asset_version':'v010',
 'updated_at':datetime.datetime.now().astimezone().isoformat(),
 'asset_sha256':digest(ACTOR),'native_audio_packed':True,
 'technical_check':'07_检查/角色结构与动作检查_v010.json',
 'art_review':'00_制作说明/周砚_造型评审.md',
 'gates':{'continuous_body':'PASS','weight_assignment':'PASS','sampled_poses':'REVIEWED_LIMITED','character_likeness':'OPEN','hair_design':'OPEN','costume_final':'OPEN','hand_drawn_finish':'OPEN','delivery_depot_story_shots':'WAIT_FOR_CHARACTER'},
 'gui_state':'现有Blender窗口是否切换未验证；启动入口已改为本工程。'
})
write_json(P/'project.json',manifest)
shot_path=P/'04_镜头'/'EP01'/'SH020_配送站.json'
shot=json.loads(shot_path.read_text(encoding='utf-8'));shot['asset']=ENTRY
shot['asset_sha256']=manifest['asset_sha256'];shot['stage']='BLOCKED_CHARACTER_LOOKDEV'
shot['asset_usage']='后续镜头使用Blender Link/Library Override引用角色主资产；不再复制二维部件。'
write_json(shot_path,shot)
readme='''# 凌晨三点 · 制作工程

当前入口：`打开周砚制作工程.bat`。它打开真正的三维角色主资产，旧二维分层启动器也已改为指向此入口。

当前结论：人体连接替代已完成；周砚造型仍是工作候选，尚未达到已选手绘基准。先完善人物，再进入配送站剧情镜头。

```text
制作工程/
├─ 打开周砚制作工程.bat      Blender 工作入口
├─ project.json             当前版本、哈希、制作阶段
├─ 00_制作说明/              造型约束、评审与制作顺序
├─ 01_参考/                  已选手绘人物基准
├─ 02_资产/角色/周砚/        当前三维角色 .blend
├─ 02_资产/材质/             材质命名与复用说明
├─ 03_场景/配送站/           固定背景资产
├─ 04_镜头/EP01/             镜头清单及资产引用
├─ 05_配音/周砚_B/           已选 B 男声
├─ 06_渲染/                  造型四视图与关键动作检查帧
├─ 07_检查/                  权重、连通性、视觉评审和交付哈希
├─ 08_脚本/                  建模、修正、检查、注册脚本
└─ 90_历史入口/              旧启动器、旧版资产与说明备份
```

主资产：`02_资产/角色/周砚/周砚_角色主资产_v010.blend`。
文件包含连续人体、五官、真实三维发束、海军蓝修身便装、骨骼控制、口型与眨眼形态、造型相机、材质和已打包的 B 配音。

Blender 内部集合按人体、服装、头发、五官分组，头、颈、躯干、手臂、手掌为同一人体网格。可见人体 13,380 个顶点共用一个连通分量；这不等同于全部动作均已验收。

打开后默认是三分之四造型机位。时间轴为 1—144 帧、24 fps，保留六秒对白动作测试。查看骨骼时开启视图叠加并选中 `RIG_ZhouYan_3D`；Rigify GUI 面板尚未在当前桌面会话复核。

最新图片：`06_渲染/角色造型/v010/`。实际动作抽检：`06_渲染/动作检查/v010/`。检查了两帧陈述/追问手势和正、侧面闭眼；没有把四帧抽检写成完整动画验收。

美术待修见 `00_制作说明/周砚_造型评审.md`。配送站镜头清单已接到此角色，当前保持待制作，背景和 B 声音无需重新生成。

后续镜头引用 `CHAR_ZhouYan_三维主资产` 集合，使用 Library Override 制作镜头动作；人物外观集中修改，避免每个镜头重新造人。造型通过后才标记为发布版本。

源小说和正式台账未纳入本轮写入范围。历史失败版本已保留，当前有效文件只以 project.json 的 entry 为准。重建脚本仍依赖原目录中的三维底模与本机 MPFB；已打包的角色 .blend 可独立继续编辑。
'''
(P/'README.md').write_text(readme,encoding='utf-8')
review='''# 周砚造型评审 · 当前工作候选

已完成项目结构和三维人体替代，尚未完成角色美术定稿。

## 对齐基准

`01_参考/周砚_手绘造型基准.png` 是用户认可方向的造型参照。使用清瘦有精神的眉眼、黑色错落碎发、修身便装和简练手绘线条。具体年龄、经历与剧情信息依正式小说，本轮不新增设定。

## 本轮实际修正

- 头、颈、躯干、双臂与双手为连续的三维人体，替代旧 ART 图片部件。
- 制作三维发束、棕色虹膜、配套服装与轮廓材质，并保留已有骨骼和 B 声音动作。
- 袖口沿手臂方向切割，服装与人体继承一致的权重。
- 眨眼曾导致眉线锯齿拉裂，已解除眉线与眼睑的错误耦合；闭眼线重新贴合闭合后的皮肤。
- 修复裤腰、内搭和外套在腰部的可见穿插；保留衣物覆盖区下的完整基础人体数据。

## 未达标项及下一步

1. 脸：当前仍像通用三维头像。继续按基准修眼形、眉眼间距、鼻梁与下颌转折，不以更换滤镜代替造型修正。
2. 发：已有立体发束，但侧分走向偏整齐。继续整理额前交错碎发、鬓角与后脑轮廓。
3. 衣：已具备修身蓝外套与米白内搭；卷袖、门襟、纽扣和褶皱还需按服装结构细化。
4. 渲染：当前只是 NPR 材质候选。需要在固定造型和灯光下完成线条粗细、脸部阴影设计、衣料笔触，之后才扩大镜头范围。
5. 动作：当前仅检查了关键帧，不代表肩肘腕、手指及衣服的全部运动范围通过。美术修改后复用相同检查帧回归。

## 阶段状态

结构检查通过；关键动作与闭眼抽检已查看。美术尚未通过，未投入配送站剧情渲染。本评审来自制作代理，尚无独立美术评审或用户定稿。
'''
(P/'00_制作说明'/'周砚_造型评审.md').write_text(review,encoding='utf-8')
(P/'02_资产'/'材质'/'README.md').write_text('角色材质保存在当前角色主资产 .blend 内。命名以 ZY_ 开头，分肤色、米白棉布、海军蓝外套、炭灰长裤、发束、暖墨结构线和棕色虹膜。镜头直接链接角色集合和材质，不逐镜复制或重新生成。当前材质为手绘风格探索候选，见造型评审。\n',encoding='utf-8')
launcher=f'''@echo off
chcp 65001 >nul
setlocal
set "PROJECT_DIR=%~dp0"
set "BLENDER54_BIN={BLENDER}"
if not exist "%BLENDER54_BIN%" (
  echo Blender executable not found. Update BLENDER54_BIN in this launcher.
  pause
  exit /b 1
)
"%BLENDER54_BIN%" "%PROJECT_DIR%{ENTRY.replace('/',chr(92))}"
'''
(P/'打开周砚制作工程.bat').write_bytes(launcher.replace('\n','\r\n').encode('utf-8'))
oldlauncher=ROOT/'EP01-电影样片-20261018'/'打开周砚绑定工程-Blender54.bat'
backup=P/'90_历史入口'/'旧启动入口_二维分层_v1.bat.txt'
assert digest(backup)=='d56ec315861a52acbb2ac8ea75353dcd3f2b299666c4008e6606d19a022cb230'
assert digest(oldlauncher)==digest(backup) or '制作工程' in oldlauncher.read_text(encoding='utf-8')
oldlauncher.write_bytes('@echo off\r\nchcp 65001 >nul\r\ncall "%~dp0..\\制作工程\\打开周砚制作工程.bat"\r\n'.encode('utf-8'))
oldinfo=ROOT/'项目说明.md';info_backup=P/'90_历史入口'/'项目说明_建立制作工程前.md'
if not info_backup.exists():shutil.copy2(oldinfo,info_backup)
history=info_backup.read_text(encoding='utf-8').split('\n',1)[1]
history=history.replace('**最新有效状态：**','**此历史阶段的状态（已由上方入口替代）：**')
prefix='''# 凌晨三点 · 漫剧项目

## 当前工作入口（2026-10-18）

已建立 `制作工程/`，启动 `制作工程/打开周砚制作工程.bat`。旧的“打开周砚绑定工程-Blender54.bat”也已指向新入口。

主资产为真实三维连续人体 `制作工程/02_资产/角色/周砚/周砚_角色主资产_v010.blend`，有效文件及哈希以 `制作工程/project.json` 为准。旧二维拼接角色退出当前生产入口，历史文件完整保留。

目前完成的是项目结构、连续人体替代、配套服装与部分动作检查。脸型、发型和手绘观感尚未达到美术基准，不称为周砚定稿或电影规格成片。集中完成角色，再进入配送站剧情镜头。

背景和用户选定的 B 温和松弛男声继续复用。详细状态见 `制作工程/README.md` 和 `制作工程/00_制作说明/周砚_造型评审.md`。

## 以下为旧版制作记录，仅供追溯

'''
oldinfo.write_text(prefix+history,encoding='utf-8')
archive=P/'90_历史入口'/'角色造型迭代';moves=[]
for path in sorted((P/'02_资产'/'角色'/'周砚').glob('周砚_角色主资产_v*.blend*')):
    if path==ACTOR:continue
    moves.append(safe_move(path,archive/path.name))
history_path=P/'07_检查'/'历史资产迁移记录.json'
previous=json.loads(history_path.read_text(encoding='utf-8'))['files'] if history_path.exists() else []
write_json(history_path,{'files':previous+moves})
delivery={'entry':str(ACTOR),'sha256':digest(ACTOR),'bytes':ACTOR.stat().st_size,
 'native_reopen':'PASS','technical_report':str(QA),'art_status':'NOT_APPROVED',
 'launcher':str(P/'打开周砚制作工程.bat'),'legacy_launcher_redirected':str(oldlauncher),
 'current_gui_scene_reloaded':False,'audio_sha256':digest(P/'05_配音'/'周砚_B'/'配送站_对白_6秒.wav'),
 'reviewed_frames':4,'independent_review':False,'shot_stage':'WAIT_FOR_CHARACTER_LOOKDEV'}
write_json(P/'07_检查'/'当前工程交付.json',delivery)
print(json.dumps(delivery,ensure_ascii=False,indent=2))
