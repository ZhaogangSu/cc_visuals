"""render script"""
import bpy,math
from mathutils import Vector as V,Matrix
D=bpy.data;S=bpy.context.scene;S.frame_start=1;S.frame_end=2
top=D.objects['HERO_CASKET'];top.location=(0,0,.62)
w=D.worlds.new('NIGHT');S.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.4,.5,.7,1);b.inputs[1].default_value=.0015
for n in('CASKET_THROW','CASKET_CRANK','HERO_casket_LOD'):D.collections[n].hide_render=True;D.collections[n].hide_viewport=True
def mat(n,c,r,m=0,nz=0):
    a=D.materials.new(n);a.use_nodes=True;t=a.node_tree;p=t.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if nz:
        tc=t.nodes.new('ShaderNodeTexCoord');q=t.nodes.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=nz;q.inputs['Detail'].default_value=9;q.inputs['Roughness'].default_value=.65;t.links.new(tc.outputs['Object'],q.inputs[0]);u=t.nodes.new('ShaderNodeMapRange');u.inputs[1].default_value=.40;u.inputs[2].default_value=.62;u.inputs[3].default_value=r*.35;u.inputs[4].default_value=min(1,r*1.8);t.links.new(q.outputs[0],u.inputs[0]);t.links.new(u.outputs[0],p.inputs['Roughness'])
    return a
def box(n,c,s,m,bev=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=3;o.data.materials.append(m);return o
STL=mat('TABLE',(.030,.028,.026),.62,0,3.1);box('TABLE',(0,0,.565),(.99,2.49,.11),STL,.006)
def cloth():
    """render script"""
    from mathutils import noise as N_
    nx,ny=150,330;hx,hy=.50,1.25;dr=.26;vs=[];fs=[]
    for j in range(ny):
        for i in range(nx):
            u=(i/(nx-1)*2-1)*(hx+dr);v=(j/(ny-1)*2-1)*(hy+dr);ox=max(0,abs(u)-hx);oy=max(0,abs(v)-hy);d=max(ox,oy);sx,sy=math.copysign(1,u),math.copysign(1,v)
            e=.010;t=min(1,d/.03);fold=(.020*N_.noise(V((u*7 if oy>ox else 0,v*7 if ox>=oy else 0,3)))+.009*math.sin((u if oy>ox else v)*31+2*N_.noise(V((u*3,v*3,8)))))*min(1,d/.14)
            x=min(abs(u),hx+.004)*sx;y=min(abs(v),hy+.004)*sy;z=.6245-d
            if ox>oy:x+=sx*(e*t+fold+.03*d)
            elif oy>0:y+=sy*(e*t+fold+.03*d)
            if d==0:z+=.0012*N_.noise(V((u*5,v*5,1)))+.0005*N_.noise(V((u*19,v*19,2)));q=max(abs(u)-.345,abs(v)-1.045);z+=-.0045 if q<.004 else .0025*math.exp(-((q-.022)/.012)**2)
            vs.append((x,y,z))
    for j in range(ny-1):
        for i in range(nx-1):a=j*nx+i;fs.append((a,a+1,a+nx+1,a+nx))
    me=D.meshes.new('BAIZE');me.from_pydata(vs,[],fs);o=D.objects.new('BAIZE',me);S.collection.objects.link(o);[setattr(q,'use_smooth',True) for q in me.polygons]
    m=mat('BAIZE',(.020,.018,.017),.95);p=m.node_tree.nodes['Principled BSDF'];p.inputs['Sheen Weight'].default_value=.35;p.inputs['Sheen Roughness'].default_value=.4;me.materials.append(m)
cloth()
for x in(-.42,.42):
    for y in(-1.1,1.1):box('LEG',(x,y,.27),(.04,.04,.54),STL)
bpy.ops.mesh.primitive_plane_add(size=30);bpy.context.object.data.materials.append(mat('FLOOR',(.03,.03,.03),.38,0,1.4))
c=D.cameras.new('CAM');cam=D.objects.new('CAM',c);S.collection.objects.link(cam);S.camera=cam;c.dof.use_dof=True;c.clip_start=.02;c.dof.aperture_blades=0
KF={1:0,2:1.5}
VIEW={1:(V((-2.35,-3.05,1.36)),V((-.03,-.16,.925)),58,7.1),2:(V((-1.02,-1.16,1.055)),V((-.325,-.690,.885)),70,8.0)}
def look(o,p,t):o.location=p;o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler()
for f,(p,t,l,st) in VIEW.items():
    look(cam,p,t);c.lens=l;c.dof.focus_distance=(t-p).length*(.93 if f==1 else 1);c.dof.aperture_fstop=st
    for a in('location','rotation_euler'):cam.keyframe_insert(a,frame=KF[f])
    c.keyframe_insert('lens',frame=KF[f]);c.dof.keyframe_insert('focus_distance',frame=KF[f]);c.dof.keyframe_insert('aperture_fstop',frame=KF[f])
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();METAL=[o for o in top.children_recursive if o.type=='MESH']
def hit(cp,aim):
    d=(aim-cp).normalized();ok,p,n,_,o,_=S.ray_cast(dg,cp,d);return(p,(n if n.dot(d)<0 else -n).normalized(),o.name) if ok else None
def strip(name,f,aim,dist,L,W,watt,col,along=V((0,1,0)),shift=V((0,0,0))):
    """render script"""
    cp=VIEW[f][0];h=hit(cp,aim);p,n,on=h;d=(p-cp).normalized();r=d-2*d.dot(n)*n;q=p+r*dist+shift;z=-(p-q).normalized();x=(along-z*along.dot(z)).normalized();y=z.cross(x)
    l=D.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=L;l.size_y=W;l.color=col;l.energy=watt;l.spread=math.radians(150);o=D.objects.new(name,l);S.collection.objects.link(o);o.matrix_world=Matrix((x,y,z)).transposed().to_4x4();o.location=q;o.visible_camera=False
    for k in(1,2):o.hide_render=k!=f;o.keyframe_insert('hide_render',frame=KF[k])
    print('STRIP',name,'mirrors in',on,[round(v,2) for v in p],'lamp at',[round(v,2) for v in q],'BLOCKED by '+S.ray_cast(dg,p+n*.002,(q-p).normalized(),distance=(q-p).length)[4].name if S.ray_cast(dg,p+n*.002,(q-p).normalized(),distance=(q-p).length)[0] else 'free',flush=True)
WARM=(1,.66,.37);DUSK=(1,.74,.48);TUBE=(.80,.91,1);O=V((0,0,.62))
strip('A_LID',1,O+V((-.20,-.10,.545)),2.0,2.6,.05,5.0,WARM)
strip('A_FOOT',1,O+V((.02,-.985,.505)),1.6,1.1,.035,1.3,TUBE,V((1,0,0)))
strip('A_SIDE',1,O+V((-.345,-.35,.412)),1.7,2.2,.04,2.2,WARM)
strip('A_RIM',1,O+V((.02,.10,.594)),2.4,3.0,.04,2.6,TUBE)
strip('A_END',1,O+V((.300,-1.035,.30)),1.5,1.5,.022,1.6,TUBE,V((0,0,1)))
strip('A_CORNER',1,O+V((-.318,-1.036,.30)),1.5,1.3,.018,.7,TUBE,V((0,0,1)))
strip('B_WALL',2,O+V((-.305,-.86,.31)),1.1,.5,.010,.078,DUSK)
strip('B_LEFT',2,O+V((-.345,-.40,.31)),1.2,.7,.05,.16,DUSK)
strip('B_PLATE',2,O+V((-.352,-.69,.305)),1.1,.30,.05,.12,DUSK)
strip('B_BAR',2,O+V((-.3555,-.62,.2245)),1.2,1.3,.016,.59,TUBE)
strip('B_TOP',2,O+V((-.345,-.55,.413)),1.1,1.1,.014,.28,DUSK)
strip('B_LEDGE',2,O+V((-.330,-.72,.098)),1.0,.9,.014,.23,DUSK)
for a in D.actions:
    for ly in a.layers:
        for sr in ly.strips:
            for bag in sr.channelbags:
                for fc in bag.fcurves:
                    if {round(k.co.x,1) for k in fc.keyframe_points}<={0.,1.5}:
                        for k in fc.keyframe_points:k.interpolation='CONSTANT'
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.5;S.frame_set(1)
