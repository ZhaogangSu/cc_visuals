"""render script"""
import bpy, os, json, shutil, math
HERE=os.path.dirname(os.path.abspath(__file__)); CL=os.path.dirname(os.path.dirname(HERE)); LAY=json.load(open(HERE+'/layout.json')); D=bpy.data
for c in(D.objects,D.meshes,D.materials,D.lights,D.cameras,D.images):
    for x in list(c): c.remove(x)
def udim(s):
    us=sorted(v['u'] for v in LAY.values() if v['s']==s and os.path.exists(f'{HERE}/tiles/{s}.{v["u"]}.jpg')); im=D.images.load(f'{HERE}/tiles/{s}.{us[0]}.jpg'); im.name='tp_'+s; im.source='TILED'; im.filepath=f'{HERE}/tiles/{s}.<UDIM>.jpg'
    im.tiles[0].number=us[0]
    for u in us[1:]: im.tiles.new(u)
    im.reload(); im.pack(); print(s,len(im.tiles),'tiles packed',len(im.packed_files)); return im
IL,IP=udim('L'),udim('P')
class N:
    def __init__(s,name):
        m=D.materials.get(name) or D.materials.new(name); m.use_nodes=True; m.use_fake_user=True; s.m=m; s.t=m.node_tree; s.t.nodes.clear(); s.out=s.n('ShaderNodeOutputMaterial'); s.n('NodeFrame').name='LOOK'
        s.b=s.n('ShaderNodeBsdfPrincipled'); s.l(s.b.outputs[0],s.out.inputs[0]); tc=s.n('ShaderNodeTexCoord'); oi=s.n('ShaderNodeObjectInfo'); v=s.n('ShaderNodeVectorMath'); v.operation='ADD'; k=s.n('ShaderNodeVectorMath'); k.operation='SCALE'; k.inputs[0].default_value=(1,1.7,2.3); s.l(oi.outputs['Random'],k.inputs['Scale']); s.l(tc.outputs['Object'],v.inputs[0]); s.l(k.outputs[0],v.inputs[1]); s.P=v.outputs[0]; s.obj=tc.outputs['Object']; s.uv=tc.outputs['UV']
        a=s.n('ShaderNodeAttribute'); a.attribute_name='tp_c'; s.tint=a.outputs['Color']; e=s.n('ShaderNodeAttribute'); e.attribute_name='tp_e'; s.edge=e.outputs['Fac']; g=s.n('ShaderNodeNewGeometry'); s.geo=g; x=s.n('ShaderNodeSeparateXYZ'); s.l(g.outputs['Normal'],x.inputs[0]); s.up=x.outputs[2]
    def n(s,t): return s.t.nodes.new(t)
    def l(s,a,b): s.t.links.new(a,b)
    def set(s,i,v): s.l(v,i) if hasattr(v,'links') else setattr(i,'default_value',(*v,1) if hasattr(v,'__len__') and len(v)==3 and i.type=='RGBA' else v)
    def ma(s,op,a,b=0.,c=False): q=s.n('ShaderNodeMath'); q.operation=op; q.use_clamp=c; s.set(q.inputs[0],a); s.set(q.inputs[1],b); return q.outputs[0]
    def noise(s,sc,de=4,ro=.55,st=(1,1,1),dist=0,vec=None):
        mp=s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st; s.l(vec or s.P,mp.inputs[0]); q=s.n('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=de; q.inputs['Roughness'].default_value=ro; q.inputs['Distortion'].default_value=dist; s.l(mp.outputs[0],q.inputs['Vector']); return q.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.): q=s.n('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'; s.set(q.inputs[0],x); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'): q=s.n('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type=mode; s.set(q.inputs[0],f); s.set(q.inputs[6],a if hasattr(a,'links') else (*a,1)); s.set(q.inputs[7],b if hasattr(b,'links') else (*b,1)); return q.outputs[2]
    def bump(s,h,d,st=1.,nor=None): q=s.n('ShaderNodeBump'); q.inputs['Distance'].default_value=d; q.inputs['Strength'].default_value=st; s.l(h,q.inputs['Height']); (s.l(nor,q.inputs['Normal']) if nor else 0); return q.outputs[0]
    def dust(s,c,ro,k=.55):
        f=s.ma('MULTIPLY',s.rng(s.up,.55,.95),s.rng(s.noise(38,6,.7),.25,.7,.35*k,k)); return s.mix(f,c,(.23,.205,.175)),s.ma('ADD',ro,s.ma('MULTIPLY',f,.6),True)
    def fin(s,c,ro,nor=None,**k):
        s.set(s.b.inputs['Base Color'],c); s.set(s.b.inputs['Roughness'],ro); (s.l(nor,s.b.inputs['Normal']) if nor else 0); [s.set(s.b.inputs[a.replace('_',' ')],v) for a,v in k.items()]
def tex(q,im): t=q.n('ShaderNodeTexImage'); t.image=im; t.interpolation='Cubic'; q.l(q.uv,t.inputs[0]); return t.outputs[0]

q=N('tp_label'); c=tex(q,IL); fib=q.noise(900,4,.7); big=q.noise(60,4); q.fin(c,q.ma('ADD',.58,q.ma('MULTIPLY',big,.3)),q.bump(q.ma('ADD',fib,q.ma('MULTIPLY',q.noise(110,3),1.5)),.00009,.8),Specular_IOR_Level=.35)

q=N('tp_photo'); c=tex(q,IP); smear=q.rng(q.noise(26,6,.65,(1,1,1),1.2),.45,.68); fine=q.rng(q.noise(210,4,.7,(1,.25,1)),.5,.75); gl=q.ma('ADD',.15,q.ma('ADD',q.ma('MULTIPLY',smear,.20),q.ma('MULTIPLY',fine,.10))); ro=q.ma('ADD',gl,q.ma('MULTIPLY',q.edge,.62),True); c=q.mix(q.ma('MULTIPLY',smear,.06),c,(.45,.42,.36))
q.fin(c,ro,q.bump(q.noise(75,3,.5),.00022,.7),Specular_IOR_Level=.5)
q=N('tp_paper'); n1=q.noise(30,5); c=q.mix(q.rng(n1,.4,.75,0,.55),q.tint,q.mix(1,q.tint,(.70,.58,.40),'MULTIPLY')); q.fin(c,.82,q.bump(q.noise(700,4,.7),.00012,.7))

q=N('tp_card'); fb=q.noise(420,5,.75,(1,1,.35)); bl=q.noise(14,6,.62); sp=q.noise(130,3,.6); c=q.mix(q.rng(fb,.35,.75,0,.30),q.tint,q.mix(1,q.tint,(.55,.50,.42),'MULTIPLY')); c=q.mix(q.rng(bl,.50,.78,0,.42),c,q.mix(1,q.tint,(.52,.42,.30),'MULTIPLY')); wear=q.rng(q.ma('ADD',q.edge,q.ma('MULTIPLY',q.ma('SUBTRACT',q.noise(95,5,.7),.5),1.5)),.62,1.02)
c=q.mix(q.ma('MULTIPLY',wear,.75),c,q.mix(.55,q.tint,(.66,.58,.46))); scuff=q.rng(q.noise(55,6,.75,(1,1,.12)),.62,.80); c=q.mix(q.ma('MULTIPLY',scuff,.35),c,(.60,.52,.41)); c,ro=q.dust(c,.72,.5); q.fin(c,ro,q.bump(q.ma('ADD',fb,q.ma('ADD',q.ma('MULTIPLY',sp,.7),q.ma('MULTIPLY',wear,-.6))),.00016,.8))

q=N('tp_plastic'); gr=q.noise(1500,2); h1=q.rng(q.noise(300,3,.6,(.05,1,1)),.60,.70); h2=q.rng(q.noise(260,3,.6,(1,1,.05)),.62,.72); hh=q.ma('MAXIMUM',h1,h2); sm=q.rng(q.noise(22,5,.6),.4,.7); c=q.mix(q.ma('MULTIPLY',q.edge,q.rng(q.noise(80,4),.35,.7,.1,.7)),q.tint,q.mix(.18,q.tint,(.6,.58,.54))); c=q.mix(q.ma('MULTIPLY',hh,.10),c,(.5,.48,.45)); ro=q.ma('ADD',.30,q.ma('ADD',q.ma('MULTIPLY',sm,.18),q.ma('SUBTRACT',q.ma('MULTIPLY',hh,.12),q.ma('MULTIPLY',q.edge,.08)))); c,ro=q.dust(c,ro,.7); q.fin(c,ro,q.bump(gr,.00005,.6))
q=N('tp_metal'); br=q.noise(240,4,.6,(.04,1,1)); st=q.noise(34,5); c=q.mix(q.rng(st,.5,.75,0,.45),q.tint,q.mix(1,q.tint,(.55,.50,.42),'MULTIPLY')); ro=q.ma('ADD',.26,q.ma('ADD',q.ma('MULTIPLY',br,.18),q.ma('MULTIPLY',st,.14))); c,ro=q.dust(c,ro,.6); q.fin(c,ro,q.bump(br,.00004,.5),Metallic=.92)

q=N('tp_ply'); g1=q.noise(16,7,.65,(.12,2.2,2.2),1.0); g2=q.noise(190,4,.7,(.05,1,1)); xy=q.n('ShaderNodeSeparateXYZ'); q.l(q.obj,xy.inputs[0]); ly=q.ma('PINGPONG',xy.outputs[2],.0022); face=q.rng(q.ma('ABSOLUTE',q.up),.5,.8); c=q.mix(q.rng(g1,.3,.7),(.36,.225,.115),(.22,.125,.055)); c=q.mix(q.rng(g2,.45,.75,0,.4),c,(.13,.075,.035)); ed=q.mix(q.rng(ly,.0009,.0013),(.33,.20,.10),(.15,.08,.036)); ed=q.mix(q.rng(g2,.4,.7,0,.5),ed,(.10,.055,.025)); c=q.mix(face,ed,c); c=q.mix(q.rng(q.noise(9,6,.6),.52,.74,0,.6),c,(.075,.048,.028)); c=q.mix(1,c,q.tint,'MULTIPLY'); c,ro=q.dust(c,.62,.6); q.fin(c,ro,q.bump(q.ma('ADD',g2,q.ma('MULTIPLY',ly,120)),.0002,.7))
q=N('tp_string'); fz=q.noise(1300,3,.7); c=q.mix(q.rng(fz,.3,.7,0,.5),q.tint,q.mix(1,q.tint,(.6,.55,.5),'MULTIPLY')); q.fin(c,.92,q.bump(fz,.0001,.8),Sheen_Weight=.35)

def clear(name,film):
    q=N(name); tr=q.n('ShaderNodeBsdfTransparent'); mx=q.n('ShaderNodeMixShader'); fr=q.n('ShaderNodeFresnel'); fr.inputs[0].default_value=1.52; sc=q.rng(q.noise(260,4,.65,(.06,1,1)),.55,.72); s2=q.rng(q.noise(230,4,.65,(1,1,.06)),.58,.74); hz=q.ma('MAXIMUM',sc,s2); sm=q.rng(q.noise(24,6,.65,(1,1,1),1.0),.45,.7)
    if film:
        q.l(q.tint,tr.inputs[0]); air=q.rng(q.noise(120,5,.7,(.35,1,1)),.52,.60); f=q.ma('ADD',.12,q.ma('ADD',q.ma('MULTIPLY',fr.outputs[0],.8),q.ma('ADD',q.ma('MULTIPLY',air,.35),q.ma('MULTIPLY',q.edge,.3))),True); q.fin(q.mix(.35,q.tint,(.9,.85,.7)),q.ma('ADD',.20,q.ma('MULTIPLY',sm,.25)),q.bump(q.noise(70,4,.6,(.4,1,1)),.0004,.6))
    else:
        q.l(q.tint,tr.inputs[0]); f=q.ma('ADD',q.ma('MULTIPLY',fr.outputs[0],1.0),q.ma('ADD',q.ma('MULTIPLY',hz,.10),q.ma('ADD',q.ma('MULTIPLY',sm,.035),q.ma('MULTIPLY',q.edge,.22))),True); q.fin((.62,.61,.57),q.ma('ADD',.07,q.ma('ADD',q.ma('MULTIPLY',sm,.16),q.ma('MULTIPLY',hz,.25))),q.bump(hz,.00004,.5))
    q.l(f,mx.inputs[0]); q.l(tr.outputs[0],mx.inputs[1]); q.l(q.b.outputs[0],mx.inputs[2]); q.l(mx.outputs[0],q.out.inputs[0]); lp=q.n('ShaderNodeLightPath')
clear('tp_clear',False); clear('tp_cello',True)

q=N('tp_greased'); sx=q.n('ShaderNodeVectorMath'); sx.operation='SUBTRACT'; q.l(q.uv,sx.inputs[0]); sx.inputs[1].default_value=(.5,.5,0); ln=q.n('ShaderNodeVectorMath'); ln.operation='LENGTH'; q.l(sx.outputs[0],ln.inputs[0]); mid=q.rng(ln.outputs['Value'],.20,.40,1,0)
vo=q.n('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=5.6; vo.inputs['Randomness'].default_value=.45; wob=q.n('ShaderNodeVectorMath'); wob.operation='ADD'; nn=q.n('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=16; nn.inputs['Detail'].default_value=5; q.l(q.uv,nn.inputs['Vector']); sc_=q.n('ShaderNodeVectorMath'); sc_.operation='SCALE'; sc_.inputs['Scale'].default_value=.055; q.l(nn.outputs[1],sc_.inputs[0]); q.l(q.uv,wob.inputs[0]); q.l(sc_.outputs[0],wob.inputs[1]); q.l(wob.outputs[0],vo.inputs['Vector'])
pool=q.rng(vo.outputs['Distance'],.36,.41,1,0); ring=q.ma('MULTIPLY',q.rng(vo.outputs['Distance'],.30,.39,0,1),pool); drops=q.rng(q.noise(130,3,.5,vec=q.uv),.66,.69); oil=q.ma('MULTIPLY',q.ma('MAXIMUM',q.ma('MULTIPLY',pool,q.rng(q.noise(9,3,vec=q.uv),.40,.52)),drops),mid)
c=q.mix(oil,q.tint,(.40,.29,.155)); c=q.mix(q.ma('MULTIPLY',q.ma('MULTIPLY',ring,oil),.55),c,(.27,.17,.075)); c=q.mix(q.rng(q.noise(500,3,vec=q.uv),.5,.8,0,.12),c,(.5,.42,.3)); q.fin(c,q.ma('SUBTRACT',.60,q.ma('MULTIPLY',oil,.34)),q.bump(q.ma('ADD',q.noise(46,6,.62,dist=.6),q.ma('MULTIPLY',q.noise(320,3),.25)),.0011,.55)); tl=q.n('ShaderNodeBsdfTranslucent'); q.l(c,tl.inputs[0]); mx=q.n('ShaderNodeMixShader'); q.l(q.ma('ADD',.16,q.ma('MULTIPLY',oil,.18)),mx.inputs[0]); q.l(q.b.outputs[0],mx.inputs[1]); q.l(tl.outputs[0],mx.inputs[2]); q.l(mx.outputs[0],q.out.inputs[0])
json.dump({k:{a:(round(b,2) if isinstance(b,float) else b) for a,b in v.items()} for k,v in LAY.items()},open(CL+'/lib/s02_tapes.json','w'),separators=(',',':'))
out=CL+'/sets/s02_tapes.blend'; bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,check_existing=False); bk=out+'1'
print('saved',round(os.path.getsize(out)/1e6,1),'MB',[m.name for m in D.materials])
