"""Create one stable production tree; never move or overwrite earlier assets."""
import pathlib,json,hashlib,shutil
P=pathlib.Path(__file__).resolve().parents[1];PROJECT=P.parent
OLD=PROJECT/'EP01-电影样片-20261018'
if (P/'project.json').exists():
    print(json.dumps({'project':str(P),'status':'ALREADY_INITIALIZED_CURRENT_ENTRY_PRESERVED'},ensure_ascii=False))
    raise SystemExit(0)
for d in ['00_制作说明','01_参考','02_资产/角色/周砚','02_资产/材质','03_场景/配送站','04_镜头/EP01','05_配音/周砚_B','06_渲染/角色造型/v001','06_渲染/动作检查/v001','07_检查','08_脚本','90_历史入口']:
    (P/d).mkdir(parents=True,exist_ok=True)
copies={
    OLD/'美术基准'/'02-周砚-前倾追问-v2-手绘.png':P/'01_参考'/'周砚_手绘造型基准.png',
    OLD/'生产素材'/'Blender54-角色绑定'/'配送站-可复用空场-v1.png':P/'03_场景'/'配送站'/'配送站_空场.png',
    OLD/'检查'/'周砚-B声线表演-v3'/'周砚-B声线-对白独立轨.wav':P/'05_配音'/'周砚_B'/'配送站_对白_6秒.wav',
    OLD/'打开周砚绑定工程-Blender54.bat':P/'90_历史入口'/'旧启动入口_二维分层_v1.bat.txt',
}
records=[]
for src,dst in copies.items():
    assert src.exists(),src
    if not dst.exists():shutil.copy2(src,dst)
    assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest(),dst
    records.append({'source':str(src),'copy':str(dst.relative_to(P)),'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()})
shot={'id':'EP01_SH020','location':'配送站','stage':'BLOCKED_CHARACTER_LOOKDEV','character':'ZHOUYAN','asset':'02_资产/角色/周砚/周砚_角色主资产_v001.blend','background':'03_场景/配送站/配送站_空场.png','voice':'05_配音/周砚_B/配送站_对白_6秒.wav','fps':24,'frames':[1,144],'dialogue':['我打了六次电话。','退件也交回去了。','到底哪一步违规？'],'camera_intent':'保留原画的柜台位置和视线方向；造型通过后制作中景陈述与近景追问。','gate':'角色造型和服装动作检查通过后才进入剧情镜头。'}
(P/'04_镜头'/'EP01'/'SH020_配送站.json').write_text(json.dumps(shot,ensure_ascii=False,indent=2),encoding='utf-8')
manifest={'project':'凌晨三点漫剧','pipeline':'continuous 3D character + hand-drawn NPR + reusable painted sets','current_stage':'ZHOUYAN_LOOKDEV','entry':'02_资产/角色/周砚/周砚_角色主资产_v001.blend','retired_entry':str(OLD/'动画工程'/'周砚-二维分层绑定初检-v1-Blender54.blend'),'retired_reason':'用户否定头、手臂、身体拼接；不可作为新的角色生产入口','copies':records,'voice_locked':'B 温和松弛男声','script_source':'小说正式正文与台账只读，本轮不改写剧情'}
(P/'project.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(P/'00_制作说明'/'周砚_造型约束.md').write_text('''# 周砚造型约束

基准：`01_参考/周砚_手绘造型基准.png`。虚构原创成年男性；具体人物信息沿用项目正文，造型不另造年龄或身世。

- 脸：清瘦、有明确下颌转折，眉眼清醒；避免圆胖脸、粗重嘴唇和通用真人头像的塑料质感。
- 发：黑色短发，额前有错落的碎发和侧向流动；保持体积，避免贴头皮的发帽。
- 身体：修长、利落，肩臂相接，脖颈与下颌连贯；手掌和手指具有连续网格和骨骼。
- 配送站穿搭：合身海军蓝敞开衬衫式外套、米白内搭、炭灰长裤。随场景调整衣着，深色是此场景的情绪选择。
- 渲染：简练的深色轮廓、少量内部结构线、稳定的色块与轻微纸面/笔触变化。纹理附着于模型，避免逐帧随机闪烁。
- 声音：锁定用户选定的 B 温和松弛男声；本轮不重新选角。

检查顺序：中性正面、三分之四、侧面 → 头肩肘腕与手指动作 → 内搭和外套穿插 → 表情口型 → 配送站布景和运镜。
''',encoding='utf-8')
print(json.dumps({'project':str(P),'copied_files':len(records)},ensure_ascii=False))

if __name__=='__main__':pass
