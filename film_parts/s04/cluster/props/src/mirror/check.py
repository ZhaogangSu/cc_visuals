import bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get();D=bpy.data;O=D.objects;t=O['后视镜_转']
M0=Vector((0,-.385,1.425));CV=Vector((.10,0,1.408))-M0;TG=Vector((0,1.95,1.36))-M0
def aim():
    n=(CV.normalized()+TG.normalized()).normalized();t.rotation_euler=n.to_track_quat('Z','Y').to_euler();bpy.context.view_layer.update();return n
def tree(o):
    e=o.evaluated_get(dg);m=e.to_mesh();return BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[p.vertices for p in m.polygons]),[p.material_index for p in m.polygons]
def refr(d,n,r):
    c=-d.dot(n)
    if c<0:n=-n;c=-c
    return (d*r+n*(r*c-math.sqrt(1-r*r*(1-c*c)))).normalized()
for nm,rot in(('03-04',None),('默认',(math.radians(91.45),0,math.radians(157.05)))):
    if rot:t.rotation_euler=rot;bpy.context.view_layer.update()
    else:aim()
    dg=bpy.context.evaluated_depsgraph_get();n=t.matrix_world.to_3x3()@Vector((0,0,1))
    G,mi=tree(O['后视镜_镜面']);ot=[(o.name,tree(o)[0]) for o in O if o.type=='MESH' and o.name not in('后视镜_镜面','后视镜_脏')]
    eye=CV if not rot else Vector((.42,.385,.015));bad={};tot=0;dev=[];gh=[]
    for i in range(-23,24):
        for j in range(-4,5):
            p=t.matrix_world@Vector((i*.0048,j*.0052,0));d=(p-eye).normalized();h=G.ray_cast(eye,d)
            if not h[0] or abs(i)>20 and abs(j)>3:continue
            q=[k for k,b in ot if b.ray_cast(eye,d)[0] and (b.ray_cast(eye,d)[0]-eye).length<(h[0]-eye).length]
            for k in q:bad[k]=bad.get(k,0)+1
            f=d-2*d.dot(h[1])*h[1];r=refr(d,h[1],1/1.52);b=G.ray_cast(h[0]+r*1e-5,r);r2=r-2*r.dot(b[1])*b[1];x=G.ray_cast(b[0]+r2*1e-5,r2);out=refr(r2,x[1],1.52);tot+=1
            id_=d-2*d.dot(n)*n;dev.append(math.degrees(out.angle(id_)));gh.append(math.degrees(out.angle(f)))
            for k,bb in ot:
                if bb.ray_cast(x[0]+out*1e-4,out)[0]:bad['出 '+k]=bad.get('出 '+k,0)+1
    print(nm,'射线',tot,'被挡',bad,'出射偏离理想平面镜(度) 中位/最大',round(sorted(dev)[tot//2],3),round(max(dev),3),'重影错开(度)',round(sorted(gh)[tot//2],2))
    a=O['后视镜_球杆'].evaluated_get(dg);tip=a.matrix_world@Vector((0,.09478,0));print('杆头离球心(mm)',(tip-O['后视镜_背球心'].matrix_world.translation).length*1000,'伸缩',a.matrix_world.to_scale()[:])

    AT=tree(O['后视镜_球杆'])[0]
    for k in('后视镜_壳','后视镜_球窝','后视镜_窝暗','后视镜_扎带','后视镜_护套','后视镜_线束盖','后视镜_座'):print('  穿插',k,len(AT.overlap(tree(O[k])[0])))
    H=tree(O['后视镜_壳'])[0];A=[a.matrix_world@v.co for v in a.data.vertices];print('杆到壳最近(mm)',min(H.find_nearest(p)[3] for p in A if (p-O['后视镜_背球心'].matrix_world.translation).length>.012)*1000)
