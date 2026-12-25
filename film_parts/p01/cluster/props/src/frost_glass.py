"""render script"""
import bpy,sys,os,json,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from nodekit import T,image,obj
bpy.ops.wm.read_factory_settings(use_empty=True)
J=json.load(open(HERE+'/frost_glass_outline.json'));Y0,Z0,SY,SZ=J['Y0'],J['Z0'],J['SY'],J['SZ'];TX=HERE+'/frost_glass_tex/'
C=bpy.data.collections.new('frost_glass');bpy.context.scene.collection.children.link(C);root=bpy.data.objects.new('frost_glass',None);root.empty_display_size=.03;C.objects.link(root)
def frost_mat():
    t=T('霜花');uv=t.n('ShaderNodeUVMap',uv_map='UV');P=t.obj();sp=t.sep(P);yz=t.n('ShaderNodeCombineXYZ',{0:sp[1],1:sp[2],2:0.})
    val=lambda n,v:(t.n('ShaderNodeValue',name=n),setattr(t.last.outputs[0],'default_value',v))[0]
    pt=lambda n,y,z:t.n('ShaderNodeCombineXYZ',{0:0.,1:y,2:z},name=n)
    A,BR,W1,W2=val('AMOUNT',.62),val('BREATH',0.),val('WIPE',0.),val('WIPE2',0.)
    q=t.sep(t.tex(image(TX+'frost_main.png','frost_main'),uv,box=False,ext='EXTEND'));Rt,G,B=q[0],q[1],q[2]
    im=image(TX+'frost_micro.png','frost_micro');wob=t.v('SCALE',t.v('SUBTRACT',t.n('ShaderNodeTexNoise',{'Vector':yz,'Scale':9.},out=1),(.5,.5,.5)),scale=.035)
    c1=t.v('ADD',yz,wob);mi=t.tex(im,c1,1/.105,box=False);mi2=t.tex(im,t.n('ShaderNodeMapping',{0:c1,2:(0,0,.9),3:(1/.043,)*3}),box=False)
    big=t.noise(yz,6.5,5.,.6);mid=t.noise(yz,38.,5.,.6);fine=t.noise(yz,1500.,2.,.6)

    a=t.add(t.mul(A,1.12),t.mul(t.sub(big,.5),.42));gr=t.r(t.sub(a,Rt),-.01,.05);fern=t.mul(t.m_('POWER',G,.75),gr)
    late=t.r(t.sub(a,Rt),.02,.45);film=t.mul(t.mul(B,late),t.add(.35,t.mul(mid,.9)));m1=t.mul(t.m_('POWER',mi,.7),t.r(t.sub(a,Rt),-.12,.25));m2=t.mul(t.m_('POWER',mi2,.8),t.r(t.sub(a,Rt),.0,.4))

    vq=t.t.nodes.new('ShaderNodeTexVoronoi');wv=t.v('ADD',yz,t.v('SCALE',t.v('SUBTRACT',t.n('ShaderNodeTexNoise',{'Vector':yz,'Scale':70.,'Detail':3.},out=1),(.5,.5,.5)),scale=.007));t.set(vq.inputs['Vector'],wv);vq.voronoi_dimensions='2D';vq.inputs['Scale'].default_value=105.;cid=t.sep(vq.outputs['Color'])[0];cpos=t.v('ADD',vq.outputs['Position'],(0,0,0))
    ve=t.t.nodes.new('ShaderNodeTexVoronoi');ve.feature='DISTANCE_TO_EDGE';ve.voronoi_dimensions='2D';ve.inputs['Scale'].default_value=105.;t.set(ve.inputs['Vector'],wv);edge=ve.outputs[0]
    gone=crack=loose=None
    for w,(n,y,z) in((W1,('KNOCK1',.650,.600)),(W2,('KNOCK2',.575,.575))):
        k=t.sep(pt(n,y,z));kv=t.n('ShaderNodeCombineXYZ',{0:k[1],1:k[2],2:0.});cd=t.v('DISTANCE',cpos,kv);dd=t.v('DISTANCE',yz,kv);d3=t.sep(t.v('SUBTRACT',yz,kv));ang=t.m_('ARCTAN2',d3[1],d3[0])
        lob=t.noise(t.n('ShaderNodeCombineXYZ',{0:t.m_('COSINE',ang),1:t.m_('SINE',ang),2:t.mul(dd,6.)}),1.7,2.);RR=t.mul(w,t.add(.030,t.mul(lob,.085)))
        g=t.mul(t.r(t.sub(RR,t.mul(cd,t.add(.55,t.mul(cid,1.1)))),-.0012,.0012),t.r(w,.02,.08));gone=g if gone is None else t.mx(gone,g)
        far=t.mul(t.r(t.sub(t.mul(RR,2.1),dd),-.004,.025),t.r(w,.01,.05));ce=t.mul(t.r(edge,.055,.012),t.mul(far,t.r(t.noise(yz,60.,2.),.35,.55)))
        an=t.add(t.mul(ang,2.4),t.mul(t.sub(t.noise(yz,42.,3.),.5),2.2));ra=t.m_('ABSOLUTE',t.sub(t.m_('FRACT',an),.5));rad=t.mul(t.r(t.mul(ra,dd),.0010,.0002),t.mul(t.r(t.sub(t.mul(RR,2.6),dd),-.01,.02),t.r(w,.01,.05)))
        c=t.mx(ce,rad);crack=c if crack is None else t.mx(crack,c);loose=far if loose is None else t.mx(loose,far)
    keep=t.sub(1.,t.mul(gone,t.sub(1.,t.mul(t.r(fine,.45,.7),t.r(mid,.45,.68,0.,.35)))));keep=t.mul(keep,t.sub(1.,t.mul(crack,.85)))

    bk=t.sep(pt('BREATH_POS',.780,.610));bd=t.v('DISTANCE',t.v('MULTIPLY',yz,(1,1.25,1)),t.v('MULTIPLY',t.n('ShaderNodeCombineXYZ',{0:bk[1],1:bk[2],2:0.}),(1,1.25,1)));bn=t.add(bd,t.mul(t.sub(t.noise(yz,11.,5.,.6),.5),.10))
    fog=t.mul(t.r(t.sub(BR,bn),-.012,.075),t.r(BR,.0,.02));melt=t.mul(t.r(t.sub(t.mul(BR,.55),bn),-.02,.05),fog);dr=t.t.nodes.new('ShaderNodeTexVoronoi');dr.voronoi_dimensions='2D';dr.inputs['Scale'].default_value=1500.;t.set(dr.inputs['Vector'],yz);drop=t.r(dr.outputs['Distance'],.15,.55,1.,.35)
    ice=t.add(t.add(t.mul(fern,1.05),t.mul(film,.55)),t.add(t.mul(m1,.50),t.mul(m2,.16)));ice=t.mul(t.mul(ice,t.add(1.,t.mul(loose,.18))),keep);ice=t.mul(ice,t.sub(1.,t.mul(melt,.72)))
    al=t.mn(t.mx(ice,t.mul(t.mul(fog,drop),t.add(.42,t.mul(melt,.12)))),.96);al=t.mul(al,t.r(A,0.,.015,0.,1.)) if False else al
    h=t.add(t.add(t.mul(fern,1.),t.mul(m1,.45)),t.add(t.mul(fine,.16),t.mul(film,.3)));nb=t.bump(t.mul(h,keep),.85,.0007)

    fv=t.t.nodes.new('ShaderNodeTexVoronoi');fv.voronoi_dimensions='2D';fv.inputs['Scale'].default_value=2100.;t.set(fv.inputs['Vector'],yz);nr=t.v('NORMALIZE',t.v('ADD',nb,t.v('SCALE',t.v('SUBTRACT',fv.outputs['Color'],(.5,.5,.5)),scale=1.15)))
    col=(.84,.885,.94,1);body=t.n('ShaderNodeMixShader',{0:.50,1:t.n('ShaderNodeBsdfDiffuse',{'Color':col,'Normal':nb}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':(.88,.92,.96,1),'Normal':nb})})
    body=t.n('ShaderNodeMixShader',{0:.14,1:body,2:t.n('ShaderNodeBsdfGlossy',{'Color':(1,1,1,1),'Roughness':.16,'Normal':nr})})
    return t.out(t.n('ShaderNodeMixShader',{0:al,1:t.n('ShaderNodeBsdfTransparent'),2:body}))
V=np.array(J['v']);F=J['f'];m=frost_mat();o=obj('frost',V,F,m,root,C)
import bmesh
bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
if sum(f.normal.x for f in bm.faces)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces);bm.normal_update()
for v in bm.verts:v.co+=v.normal*.0009
uv=bm.loops.layers.uv.new('UV')
for f in bm.faces:
    for l in f.loops:l[uv].uv=((l.vert.co.y-Y0)/SY,(l.vert.co.z-Z0)/SZ)
bm.to_mesh(o.data);bm.free();o.visible_shadow=False

R=random.Random(9);ch=T('霜屑');p=ch.obj();ch.out(ch.bsdf(Base_Color=(.84,.89,.95),Roughness=.32,Transmission_Weight=.35,IOR=1.31,Subsurface_Weight=.3,Subsurface_Scale=.002,Normal=ch.bump(ch.noise(p,900.,4.),.8,.0004)))
for i in range(14):
    n=R.randint(9,15);s=R.uniform(.0016,.0055);asp=R.uniform(.45,1.);th=R.uniform(.00025,.0008);ra=[s*R.uniform(.62,1.12) for _ in range(n)];VV=[];FF=[]
    for z,k in((-th,.90),(-th*.3,1.),(th*.6,.97),(th,.82)):
        for j in range(n):a=6.2832*j/n;VV.append((ra[j]*k*math.cos(a),ra[j]*k*asp*math.sin(a),z+R.uniform(-.12,.12)*th+s*.06*math.cos(a*2)))
    for l in range(3):
        for j in range(n):FF.append((l*n+j,l*n+(j+1)%n,(l+1)*n+(j+1)%n,(l+1)*n+j))
    FF+= [tuple(range(n))[::-1],tuple(range(3*n,4*n))];c=obj(f'chip_{i:02d}',VV,FF,ch.m,root,C);c.hide_render=True;c.hide_viewport=True
root['parent_to']='前门玻璃_左（位置旋转 0；它跟玻璃一起动、一起降）';root['how']='import door_anim as DA; DA.knock(root,frame=350,at=(y,z)世界坐标); DA.breath(root,[(帧,半径米)…]); AMOUNT 直接打帧'
root['AMOUNT']='材质 霜花 里 AMOUNT 节点 0..1';root['WIPE']='WIPE / WIPE2 节点 0..1，0 到 1 就是从 KNOCK1/KNOCK2 点向外裂开、掉光';root['hide']=[]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'..','frost_glass.blend'),compress=True);print('PROP ok',os.path.getsize(os.path.join(HERE,'..','frost_glass.blend'))/1e6)
