import bpy,pathlib,json
P=pathlib.Path(__file__).resolve().parents[1]
SRC=P/'02_资产'/'角色'/'周砚'/'周砚_角色主资产_v009.blend'
DST=SRC.with_name('周砚_角色主资产_v010.blend')
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene
body=bpy.data.objects['GEO_ZhouYan_连续人体'];pants=bpy.data.objects['COSTUME_炭灰长裤']
# Keep the complete, connected anatomical mesh in the asset. Hide only skin
# permanently covered by the trousers, as with the original clothing masks.
group=body.vertex_groups.new(name='ZY_裤装下身体显隐')
indices=[v.index for v in body.data.vertices if not(v.co.z<.925 and abs(v.co.x)<.25)]
group.add(indices,1,'REPLACE');mask=body.modifiers.new('ZY_裤装内身体隐藏','MASK');mask.vertex_group=group.name
while list(body.modifiers).index(mask)>next(i for i,m in enumerate(body.modifiers) if m.type=='SUBSURF'):
    i=list(body.modifiers).index(mask);body.modifiers.move(i,i-1)
# The system trousers' upper ease exceeded that of the fitted shirt. Reduce
# its hidden waistband volume; no body/garment collision is left exposed.
for v in pants.data.vertices:
    t=max(0,min(1,(v.co.z-.77)/.08));v.co.x*=1-.08*t;v.co.y*=1-.20*t
pants.data.update()
out=P/'06_渲染'/'角色造型'/'v010';out.mkdir(parents=True,exist_ok=True)
sc.frame_set(1)
for name,cam in [('threequarter','CAM_02_三分之四'),('front','CAM_01_正面'),('side','CAM_03_侧面'),('body','CAM_04_半身')]:
    sc.camera=bpy.data.objects[cam];sc.render.filepath=str(out/('周砚_'+name+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['CAM_02_三分之四']
bpy.ops.wm.save_as_mainfile(filepath=str(DST),relative_remap=False)
print('LAYER_FIXED '+str(DST),flush=True)
