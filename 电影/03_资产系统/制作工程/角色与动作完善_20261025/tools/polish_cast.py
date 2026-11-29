"""Candidate wardrobe fit: shared skin weights and character-specific sleeves."""
import bpy,math,json
from mathutils import Vector
from mathutils.kdtree import KDTree
import cast_build as B
C=B.C

def apply(actor,body,rig):
 tree=KDTree(len(body.data.vertices))
 for v in body.data.vertices:tree.insert(v.co,v.index)
 tree.balance();names={g.index:g.name for g in body.vertex_groups}
 deform={b.name for b in rig.data.bones if b.use_deform}
 def weights(points):
  result=[]
  for p in points:
   _,i,_=tree.find(p);ws={names[g.group]:g.weight for g in body.data.vertices[i].groups if names[g.group] in deform}
   total=sum(ws.values());result.append({k:v/total for k,v in ws.items()} if total else {'DEF-spine.002':1.})
  return result
 cloth=bpy.data.collections['04_COSTUME_服装']
 outer=bpy.data.objects['SHIRT_主体裁片']
 fitted=0
 for ob in cloth.objects:
  if ob.type!='MESH' or not ob.name.startswith(('SHIRT_主体','SHIRT_贴合卷袖','SHIRT_双折卷袖')):continue
  for v in ob.data.vertices:
   x=abs(v.co.x)
   if x<.175:continue
   skin,_,_=tree.find(v.co)
   offset=v.co-skin
   if offset.length<.0001:continue
   target=skin+offset.normalized()*.006
   t=min(1,max(0,(x-.175)/.070))*.72
   v.co=v.co.lerp(target,t);fitted+=1
  ob.data.update();C.rest_attribute(ob)
 if actor!='ZY':
  for ob in cloth.objects:
   if any(x in ob.name for x in ['卷袖','袖口']):ob.hide_render=True;ob.hide_viewport=True
  mat=outer.data.materials[0]
  col=C.collection(actor+'_COSTUME_长袖修型')
  for sign,side in [(1,'L'),(-1,'R')]:
   upper=rig.data.bones['DEF-upper_arm.'+side];fore=rig.data.bones['DEF-forearm.'+side]
   a=upper.head_local.copy();b=fore.head_local.copy();c=fore.tail_local.copy()
   centers=[];v=[];f=[];N=24;R=25
   for j in range(R):
    t=j/(R-1)
    if t<.5:p=a.lerp(b,t*2)
    else:p=b.lerp(c,(t-.5)*2)
    centers.append(p)
   for j,p in enumerate(centers):
    t=j/(R-1);axis=(centers[min(j+1,R-1)]-centers[max(j-1,0)]).normalized()
    n=axis.cross(Vector((0,-1,0))).normalized();q=axis.cross(n).normalized()
    r=.052*(1-t)+.026*t+.0025*math.exp(-((t-.64)/.11)**2)
    for k in range(N):
     angle=k*math.tau/N;rr=r*(1+.035*math.sin(t*math.pi*7)*math.cos(angle*2))
     v.append(p+n*(math.cos(angle)*rr)+q*(math.sin(angle)*rr))
   for j in range(R-1):
    for k in range(N):i=j*N+k;nxt=j*N+(k+1)%N;f.append((i,nxt,nxt+N,i+N))
   ob=C.mesh(actor+'_长袖_'+side,v,f,mat,col,rig,weights(v))
   sol=ob.modifiers.new('袖布厚度','SOLIDIFY');sol.thickness=.0012
   sub=ob.modifiers.new('袖面细分','SUBSURF');sub.levels=sub.render_levels=1
   cuff=[]
   axis=(c-b).normalized();n=axis.cross(Vector((0,-1,0))).normalized();q=axis.cross(n).normalized()
   for k in range(N+1):
    ang=math.tau*k/N;cuff.append(c+n*(math.cos(ang)*.027)+q*(math.sin(ang)*.027))
   B.tube(actor+'_袖口_'+side,cuff,.0018,mat,col,rig)
   # Sleeve trim uses the same skin-weight source as the sleeve, not head weights.
   trim=bpy.data.objects[actor+'_袖口_'+side]
   for g in list(trim.vertex_groups):trim.vertex_groups.remove(g)
   for i,ws in enumerate(weights([x.co for x in trim.data.vertices])):
    for name,w in ws.items():
     group=trim.vertex_groups.get(name) or trim.vertex_groups.new(name=name);group.add([i],w,'REPLACE')
  if actor=='JC':
   src=bpy.data.objects['SHIRT_左胸贴袋'];o=src.copy();o.data=src.data.copy();o.name='JC_另一侧工具口袋';col.objects.link(o)
   for v in o.data.vertices:v.co.x=-v.co.x
   for g in list(o.vertex_groups):o.vertex_groups.remove(g)
   for i,ws in enumerate(weights([x.co for x in o.data.vertices])):
    for name,w in ws.items():
     group=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);group.add([i],w,'REPLACE')
 if actor=='MCG':
  col=C.collection('MCG_FACE_年龄结构线');ink=C.emission('MCG_克制皱纹','A18068')
  for sign in [-1,1]:
   for j in range(2):
    points=[(sign*(.062+.006*t),-.099+.020*t,1.519-(.003+j*.002)*t) for t in [0,.25,.5,.75,1]]
    C.line('MCG_眼尾纹_%s_%s'%(sign,j),points,.00020,ink,col,rig)
   points=[(sign*(.015+.009*t),-.119+.009*t,1.484-.023*t) for t in [0,.2,.4,.6,.8,1]]
   C.line('MCG_鼻唇转折_'+str(sign),points,.00022,ink,col,rig)
 # Reduce the overly sharp neck value transitions while retaining the cel pass.
 mat=body.data.materials[0];nt=mat.node_tree;n=nt.nodes;l=nt.links
 if 'CAST_SKIN_柔和基色' not in n:
  em=next(x for x in n if x.type=='EMISSION');base=em.inputs[0].links[0].from_socket
  mix=n.new('ShaderNodeMixRGB');mix.name='CAST_SKIN_柔和基色';mix.inputs[0].default_value=.36
  l.new(base,mix.inputs[1]);mix.inputs[2].default_value=(*C.rgb('DDB08B'),1);l.new(mix.outputs[0],em.inputs[0])
 bpy.context.view_layer.update()
 return {'sleeve_fit_vertices':fitted,'new_long_sleeves':0 if actor=='ZY' else 2,'same_source_weights':True}
