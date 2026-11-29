"""Register the real state: accepted reference direction, unapproved 3D WIP.
Only production-project metadata is written. Novel/ledgers are outside scope.
"""
import pathlib,json,hashlib,shutil,datetime
P=pathlib.Path(__file__).resolve().parent.parent;PROJECT=P.parent
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
stamp=now.strftime('%Y%m%d-%H%M%S');backup=P/'90_历史入口'/'造型返工前说明'/stamp;backup.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def dump(p,d):write(p,json.dumps(d,ensure_ascii=False,indent=2)+'\n')
for f in [P/'project.json',P/'README.md',P/'打开周砚制作工程.bat',P/'04_镜头/EP01/SH020_配送站.json',PROJECT/'项目说明.md',P/'00_制作说明/周砚_造型评审.md']:
 if f.exists():
  rel=f.relative_to(P) if f.is_relative_to(P) else pathlib.Path('项目根说明')/f.name
  target=backup/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)

manifest=json.loads((P/'project.json').read_text(encoding='utf-8'))
asset='02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend';native=P/asset
audit=json.loads((P/'07_检查/当前工作稿_原生工程复核.json').read_text(encoding='utf-8'))
assert native.exists() and audit['reopened'] and audit['sha256']==sha(native)
ref=P/'01_参考/周砚_建模三视图_v015.png';original=P/'01_参考/周砚_手绘造型基准.png'
old=P/'02_资产/角色/周砚/周砚_角色主资产_v010.blend'
protected={'original_reference':(original,'91909e07c3c91060484818c74fa3cc536ea5d5d38d14d1480cb51a23ac7b532f'),
 'background':(P/'03_场景/配送站/配送站_空场.png','a0d93e3ae3a24dc410d46c3a450c9673952c9ea586582717fa2420c7b4b809d2'),
 'voice_B':(P/'05_配音/周砚_B/配送站_对白_6秒.wav','b144f79982551c9c8f5841aa6d2e08a986f62cdd02c4bbf5158c2b53752636e0'),
 'legacy_v010':(old,'cd63ea20551164d2e7499824621f4799b21f2610ad631f8b1df412c082e7b5aa')}
protection={k:{'path':str(f),'sha256':sha(f),'unchanged':sha(f)==expected} for k,(f,expected) in protected.items()}
assert all(v['unchanged'] for v in protection.values()),protection
manifest['previous_entry']=manifest['entry'];manifest['entry']=asset;manifest['asset_version']='v020_HEAD_REBUILD_WIP'
manifest['current_stage']='HEAD_REBUILD_REFERENCE_FITTING';manifest['production_asset']=None;manifest['production_approved']=False
manifest['asset_sha256']=sha(native);manifest['updated_at']=now.isoformat();manifest['technical_check']='07_检查/当前工作稿_原生工程复核.json'
manifest['legacy_technical_check']='07_检查/角色结构与动作检查_v010.json'
manifest['reference']={'path':'01_参考/周砚_建模三视图_v015.png','sha256':sha(ref),'type':'generated 2D modeling reference derived from the original illustration','user_feedback':'三视图接近，三维模型还差很多','status':'ACCEPTED_AS_MODELING_BASIS','is_3d_result':False,'original_reference':'01_参考/周砚_手绘造型基准.png','prompt':'01_参考/周砚_建模三视图_v015_生成提示词.txt'}
manifest['art_review']='00_制作说明/周砚_造型返工记录.md'
manifest['gates']={'reference_direction':'ACCEPTED_AS_MODELING_BASIS','native_file':'REOPENED','character_likeness':'REWORK','hair_design':'REWORK','neck_collar':'REWORK','costume_final':'REWORK','hand_drawn_finish':'REWORK','full_pose_and_facial_motion':'NOT_REVALIDATED','delivery_depot_story_shots':'WAIT_FOR_CHARACTER'}
manifest['gui_state']='未关闭或重载用户现有Blender窗口；启动器已指向新的在制工作稿。'
manifest['rejected_experiments']=[{'version':'v010-v014','status':'USER_REJECTED_CHARACTER_LOOK'},{'version':'v015','status':'REFERENCE_WORKBENCH_NOT_APPROVED'},{'version':'v016','status':'FAILED_WHOLE_FACE_PROJECTION_GHOSTING'},{'version':'v017-v019','status':'HEAD_STUDIES_FAILED_ART_REVIEW'}]
dump(P/'project.json',manifest)

launcher='''@echo off
chcp 65001 >nul
setlocal
set "PROJECT_DIR=%~dp0"
set "BLENDER54_BIN=F:\\BaiduNetdiskDownload\\blender-5.4.0-alpha+main.3f4216e1bad1-windows.amd64-release\\blender.exe"
if not exist "%BLENDER54_BIN%" (
  echo Blender executable not found. Update BLENDER54_BIN in this launcher.
  pause
  exit /b 1
)
"%BLENDER54_BIN%" "%PROJECT_DIR%02_资产\\角色\\周砚\\在制\\周砚_头部重建工作稿_v020.blend"
'''
(P/'打开周砚制作工程.bat').write_bytes(launcher.replace('\n','\r\n').encode('utf-8'))

shotpath=P/'04_镜头/EP01/SH020_配送站.json';shot=json.loads(shotpath.read_text(encoding='utf-8'))
shot['previous_asset']=shot['asset'];shot['asset']=None;shot['asset_sha256']=None;shot['workbench']=asset
shot['stage']='BLOCKED_CHARACTER_ART_REWORK';shot['asset_usage']='正式角色尚未发布。在制头部稿只用于造型校准，不作为配送站剧情镜头的演员。';dump(shotpath,shot)

readme='''# 凌晨三点 · 制作工程

当前状态：**周砚角色造型返工，尚无通过美术验收的三维生产资产。**

用户最新反馈：“三视图接近，三维模型还差很多”。三视图已作为继续建模的方向；这不代表三维造型、服装或动画通过验收。

当前工作入口：`打开周砚制作工程.bat`，对应 `02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend`。`project.json` 记录路径、哈希和阶段。

## 当前可以检查的内容

- `01_参考/周砚_建模三视图_v015.png`：正面、四分之三、侧面的二维建模参考。
- 当前 `.blend`：连续皮肤网格、五官、发型体积与独立发束、服装分件均为原生三维数据。
- `06_渲染/角色造型/当前头部工作稿/`：实际三维正面、四分之三和侧面检查图；不是通过验收的角色展示。
- `07_检查/当前工作稿_原生工程复核.json`：重新打开原生文件后的检查结果。文件可读、引用可用和权重存在，不等于造型或完整动作通过。

## 编辑分组

- `01_SKIN_皮肤`：一件连续皮肤网格，含头颈、躯干和四肢。
- `02_FACE_五官表情`：眼口等表面和保留的形态数据。
- `03_HAIR_头发`：发型体积、独立三维发束及线条。
- `04_COSTUME_服装`：主体衣片、内搭、领口、袖口、口袋等。
- `00_REFERENCE_三视图与测量`：默认隐藏的正/侧参考平面，且不参与渲染；工作比例0.0005米/像素，仅为初步对齐。

默认使用REST姿态检查头型。旧六秒动作作为数据保留，新头型下的闭眼、口型、手部、衣服穿插和完整表演尚待重新检查。

## 本轮结论

眉眼绘制试验比通用底模更接近参考，但仍存在贴图过渡、脸型侧面、耳部、发束过于规整、颈部和衣领等问题。v016整脸投射因重影和拉伸淘汰；其他试验保留追溯，不进入剧情。

先完成头部轮廓与发型，再完成修身服装，随后检验眨眼、说话、转头和肩肘手腕。只有美术与动作分别通过，才发布可供镜头引用的角色。

配送站背景和已选B温和松弛男声继续复用；剧情镜头当前等待角色。小说正文和台账不在本轮写入范围。

`90_历史入口/造型返工前说明/` 保存更新前的说明与入口记录。旧模型没有被删除，不能将旧v010的检查结论套用到当前工作稿。
'''
write(P/'README.md',readme)

review='''# 周砚造型返工记录

## 用户判定及范围

用户明确反馈“差距仍然特别大”，随后确认“三视图接近，三维模型还差很多”。采用三视图作为建模方向；三维角色未通过美术验收，不进入配送站剧情镜头。

## 看图后的问题

- 脸型：通用头像感仍明显，颧部、下颌转折、鼻唇和耳部需要逐处塑形；仅调整长宽比例无法还原角色。
- 发型：已有真正三维的体积与独立发束，但走向过于规整，顶部、侧区和刘海仍缺少参考中的短、碎、蓬松轮廓。
- 手绘：整脸投射产生重影与侧面拉伸，已淘汰。局部眉眼鼻唇贴图仍有过渡和变形问题，不能视为最终表情方案。
- 连接和穿搭：皮肤在拓扑上连通，但颈部轮廓、领座、领片和肩部的视觉关系仍需修；拓扑连通不能替代视觉检查。
- 动画：保留旧骨架、表情和动作数据；新造型下的口型与闭眼贴图、转头、关节和服装穿插没有通过重新验收。

## 顺序与验收依据

1. 同比例正面、侧面、四分之三的灰模：眼线、鼻底、口裂、下颌与轮廓必须同时接近参考；先不依赖贴图来弥补体块。
2. 单独检查发型剪影，再检查发流与长短层次；皮肤和发束不能穿插。
3. 衣领、肩线、衣身与卷袖采用专门衣片校形，完成合身外观和头肩活动范围。
4. 在中性灯光下检验手绘材质；逐角度查看贴图，排除重影、拉伸与浮在皮肤上的五官。
5. 检查闭眼、五个基础口型、转头、抬手和压肩的短测试。造型和动作通过后才进入镜头。

## 实验边界

v010-v014：用户否定的造型候选。v015：参考工作台。v016：失败的整脸投射试验。v017-v019：头部形状与局部贴图研究。当前v020：可继续编辑的工作稿，仍标记REWORK_NOT_APPROVED。

不能把版本数量、能打开工程、能渲染、皮肤连通或有权重写成角色制作完成。当前没有达到动画电影角色品质。
'''
write(P/'00_制作说明/周砚_造型返工记录.md',review)
write(P/'00_制作说明/周砚_造型评审.md','当前评审已更新到《周砚_造型返工记录.md》。旧v010检查只用于历史追溯，更新前说明已备份在90_历史入口。\n')

provenance={'reference':str(ref),'sha256':sha(ref),'created_with':'image_gen','original_reference':str(original),'original_sha256':sha(original),'generated_source':'C:/Users/29207/.codex/generated_images/01a13099-93d0-7f11-ad4e-a6decbd6bd91/exec-aaca1d34-e8f2-4ff5-8f46-a16a4b98ab9e.png','prompt':str(P/'01_参考/周砚_建模三视图_v015_生成提示词.txt'),'user_feedback':'三视图接近，三维模型还差很多','acceptance_scope':'Modeling direction only; not approval of 3D model or unseen exact geometry','inferred_content':'Front and profile views inferred from the original single illustration.'}
dump(P/'01_参考/周砚_建模三视图_v015_来源.json',provenance)
sourcejson=pathlib.Path('E:/AI_Train/VRoid_CC0_Components/sources.json')
if sourcejson.exists():shutil.copy2(sourcejson,P/'00_制作说明/VRoid基础拓扑_来源记录.json')
write(P/'00_制作说明/基础素材来源.md','''# 基础素材来源

人体沿用本项目已有MPFB/MakeHuman工作底模。头部拓扑与早期发束研究使用VRoid HairSample_Male基础样例，并已重新校形、赋权和制作材质；不能宣称整套拓扑从零原创。

下载、校验与样例元信息见 `VRoid基础拓扑_来源记录.json`。

官方样例许可说明：[VRoid Studio sample conditions](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use)。官方将基础模型和HairSample_Male列入CC0样例。当前自制发型体积与新发束仍处于研究阶段。

角色造型参考为本项目已选手绘图，以及由它推导、用户接受作建模方向的三视图。样例许可不会使当前造型自动成为可交付的成品。
''')

rootdoc=PROJECT/'项目说明.md';oldtext=rootdoc.read_text(encoding='utf-8');marker='## 以下为旧版制作记录，仅供追溯'
history=oldtext[oldtext.index(marker):] if marker in oldtext else '## 以下为旧版制作记录，仅供追溯\n\n'+oldtext
header='''# 凌晨三点 · 漫剧项目

## 当前工作入口（头部造型返工）

用户已确认：三视图接近目标，三维模型仍相差很大。目前没有通过美术验收的周砚三维生产资产。

工作入口为 `制作工程/打开周砚制作工程.bat`，打开 `制作工程/02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend`。原v010不再作为当前入口，历史模型保留。

本轮新增同一角色的三视图建模参考、分件头部研究、三角度检查图和造型返工记录。当前是待返工的工作稿；不能写作电影规格角色、口型完成或动作通过。先完成脸型与发型，再进入修身穿搭和配送站镜头。

详细状态见 `制作工程/project.json`、`制作工程/README.md`、`制作工程/00_制作说明/周砚_造型返工记录.md`。已选B男声和配送站背景继续复用。

'''
write(rootdoc,header+history)
delivery={'updated_at':now.isoformat(),'entry':asset,'sha256':sha(native),'reference':provenance,'protection':protection,'metadata_backup':str(backup),'native_check':audit,'art_status':'REWORK_NOT_APPROVED','production_asset':None,'story_shots_started':False,'gui_reloaded':False}
dump(P/'07_检查/当前工程交付.json',delivery)
print(json.dumps({'entry':str(native),'sha256':sha(native),'art_status':'REWORK_NOT_APPROVED','protected_files_unchanged':all(v['unchanged'] for v in protection.values()),'backup':str(backup)},ensure_ascii=False))
