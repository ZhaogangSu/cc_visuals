"""render script"""
import bpy, os, math, random, sys, time
HERE=os.path.dirname(os.path.abspath(__file__)); src=open(HERE+'/night_places.py',encoding='utf-8').read(); exec(compile(src[:src.index("exec(compile(open(")],'night_places.py','exec'))
from mathutils import Euler
_t=open(HERE+'/night_places_sets.py',encoding='utf-8').read(); _i=_t.index('def person(P'); exec(compile(_t[_i:_t.index('\ndef ',_i+5)],'night_places_sets.py','exec'))
T0=time.time(); OUT=os.environ.get('OUT',HERE+'/bronx_near.blend'); TEX=os.environ.get('TEX','/tmp/claude-0/s/296488520314/scratchpad/dl/bronx_near/small')
SOD=(1,.36,.065); LEDC=(.80,.90,1.); WARM=(1,.56,.22); RED=(1,.035,.015); GRN=(.04,1,.25); PINK=(1,.09,.28)
R=random.Random(149); P=Place('bronx_near',px=.6,seed=149); SA=Place('bronx_salon',px=.6,seed=26);
P.col.children.link(SA.col); S.collection.children.unlink(SA.col); SA.ctrl.parent=P.ctrl
nz=lambda x,y,z=0.:noise.noise(V((x,y,z)))
MASTER={}; _drive=drive
def drive(sock,ctrl,prop=None): _drive(sock,MASTER.get(ctrl.name,ctrl),prop)
def sub(name,parent,seed):
    """render script"""
    p=Place(name,px=.6,seed=seed); S.collection.children.unlink(p.col); parent.col.children.link(p.col); p.ctrl.parent=parent.ctrl; p.mm=parent.mm; p.fg=parent.fg; p.sky=(0,0,0)
    for k in('on','gain','px'): del p.ctrl[k]
    MASTER[p.ctrl.name]=parent.ctrl; return p
P.fg='bronx_near'; SA.fg='bronx_salon'
def fire_group(name): return D.node_groups['np_fire_'+name]

IMG={}
def img(name,m,col=False):
    k=(name,m)
    if k not in IMG:
        i=D.images.load(f'{TEX}/{name}/{m}.jpg'); i.name=f'{name}_{m}'; i.colorspace_settings.name='sRGB' if col else 'Non-Color'; IMG[k]=i
        i.pack()
    return IMG[k]
SKYG,q,i,o=group('bn_skyglow',[],[('Sky','Float')]); SKYV=q.n('ShaderNodeValue',name='sky').outputs[0]; q.put(o[0],q.m('MULTIPLY',SKYV,.013))
P.ctrl['sky']=1.; P.ctrl.id_properties_ui('sky').update(min=0.,max=100.,description='how much sky glow lies on roofs and snow'); drive(SKYV,P.ctrl,'sky')
class MT(NT):
    def __init__(s,name): s.mt=D.materials.new('bn_'+name); s.mt.use_nodes=True; super().__init__(s.mt.node_tree); s.N.clear(); s.mt.cycles.emission_sampling='NONE'
    def tex(s,name,m,uv): x=s.n('ShaderNodeTexImage',image=img(name,m,m=='Diffuse')); s.put(x.inputs[0],uv); return x.outputs[0]
    def uv(s): return s.n('ShaderNodeUVMap',uv_map='UV').outputs[0]
    def pos(s): return s.n('ShaderNodeTexCoord').outputs['Object']
    def nup(s): return s.xyz(s.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    def nmap(s,c,k=1.): x=s.n('ShaderNodeNormalMap',uv_map='UV'); s.put(x.inputs['Color'],c); x.inputs['Strength'].default_value=k; return x.outputs[0]
    def bump(s,h,dist,k=1.,n=None): x=s.n('ShaderNodeBump'); s.put(x.inputs['Height'],h); x.inputs['Distance'].default_value=dist; x.inputs['Strength'].default_value=k; s.put(x.inputs['Normal'],n); return x.outputs[0]
    def bsdf(s,col,rough,normal=None,metal=0.,spec=.5):
        b=s.n('ShaderNodeBsdfPrincipled'); s.put(b.inputs['Base Color'],(*col,1) if isinstance(col,tuple) and len(col)==3 else col); s.put(b.inputs['Roughness'],rough); s.put(b.inputs['Metallic'],metal); b.inputs['Specular IOR Level'].default_value=spec
        if normal is not None: s.put(b.inputs['Normal'],normal)
        lp=s.n('ShaderNodeLightPath').outputs; s.put(b.inputs['Emission Color'],s.v('MULTIPLY',b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else tuple(b.inputs['Base Color'].default_value)[:3],(.86,.84,1.))); s.put(b.inputs['Emission Strength'],s.mul(s.m('MULTIPLY',s.grp(SKYG)[0],lp['Is Camera Ray']),s.ss(s.xyz(s.pos())[2],1.5,13.,.05,1.),s.ss(s.nup(),-.6,1.,.10,1.)))
        return b
    def done(s,sh): s.L.new(s.grp(AIR,sh)[0],s.n('ShaderNodeOutputMaterial').inputs[0]); return s.mt
    def tone(s,c,f): return s.v('SCALE',c,f)
    def hsv(s,c,sat,val): x=s.n('ShaderNodeHueSaturation'); s.put(x.inputs['Color'],c); s.put(x.inputs['Saturation'],sat); s.put(x.inputs['Value'],val); return x.outputs[0]
SNOWC=(.80,.83,.88)
def lay_snow(q,col,rough,nor,amount=.5,scale=.8,lo=.45):
    """render script"""
    p=q.pos(); up=q.ss(q.nup(),lo,lo+.3); n=q.m('ADD',q.noise(p,scale,6.),q.m('MULTIPLY',q.m('SUBTRACT',q.noise(p,7.,3.),.5),.16)); t=1-amount; f=q.m('MULTIPLY',up,q.ss(n,t-.03,t+.03)); rim=q.m('MULTIPLY',up,q.ss(n,t-.10,t))
    c=q.v('SCALE',col,q.m('SUBTRACT',1.,q.m('MULTIPLY',rim,.45))); sc=q.mix(q.noise(p,2.3,5.),(.50,.52,.56),SNOWC); return q.mix(f,c,sc),q.f(f,q.f(rim,rough,.12),.72),f
def m_brick(name,t,tile,sat=1.,val=1.,snow=.0):
    q=MT(name); u=q.v('SCALE',q.uv(),1/tile); c=q.tex(t,'Diffuse',u); p=q.pos(); s=q.xyz(p); c=q.hsv(c,sat,q.m('MULTIPLY',val,q.m('ADD',.62,q.m('MULTIPLY',q.noise(p,.23,4.),.75))))
    streak=q.noise(q.v('MULTIPLY',p,(1.3,1.3,.09)),1.3,5.); c=q.v('SCALE',c,q.ss(streak,.36,.66,1.05,.45)); patch=q.ss(q.noise(p,.31,2.),.64,.65); c=q.mix(q.m('MULTIPLY',patch,.45),c,q.hsv(c,.55,1.5))
    low=q.ss(s[2],2.2,.1); salt=q.m('MULTIPLY',low,q.ss(q.noise(p,1.7,5.),.42,.6)); c=q.mix(q.m('MULTIPLY',salt,.4),c,(.42,.42,.42)); ro=q.m('ADD',.12,q.m('MULTIPLY',q.tex(t,'Rough',u),.8)); ro=q.m('MULTIPLY',ro,q.f(q.m('MULTIPLY',low,.6),1.,.5))
    n=q.nmap(q.tex(t,'nor_gl',u),1.2); c,ro,f=lay_snow(q,c,ro,n,.5,.7); return q.done(q.bsdf(c,ro,n).outputs[0])
def m_tex(name,t,tile,tint=None,sat=1.,val=1.,metal=0.,snow=.45,k=1.,rmul=1.,sscale=.8):
    q=MT(name); u=q.v('SCALE',q.uv(),1/tile); c=q.hsv(q.tex(t,'Diffuse',u),sat,q.m('MULTIPLY',val,q.m('ADD',.7,q.m('MULTIPLY',q.noise(q.pos(),.4,4.),.6))))
    if tint: c=q.v('MULTIPLY',c,tint)
    n=q.nmap(q.tex(t,'nor_gl',u),k); c,ro,f=lay_snow(q,c,q.m('MULTIPLY',q.tex(t,'Rough',u),rmul),n,snow,sscale); return q.done(q.bsdf(c,ro,n,metal).outputs[0])
def m_paint(name,col,rough=.45,metal=0.,rust=.3,snow=.4):
    q=MT(name); p=q.pos(); r=q.ss(q.m('ADD',q.noise(p,2.1,6.),q.m('MULTIPLY',q.noise(p,17.,3.),.18)),.74-rust*.3,.80-rust*.3); c=q.mix(r,q.v('SCALE',col,q.m('ADD',.7,q.m('MULTIPLY',q.noise(p,3.,4.),.6))),(.10,.035,.014)); c,ro,f=lay_snow(q,c,q.f(r,rough,.85),None,snow,1.6); return q.done(q.bsdf(c,ro,q.bump(q.noise(p,30.,4.),.003,.6),metal).outputs[0])
def m_snow(name,dirt=.0):
    q=MT(name); p=q.pos(); u=q.v('SCALE',q.uv(),.5); a=q.m('ADD',q.noise(p,.9,6.),q.m('MULTIPLY',q.noise(p,6.,4.),.25)); g=q.ss(a,.80-dirt*.4,.52-dirt*.4); d=q.tex('snow_03','Diffuse',u); clean=q.mix(q.noise(p,1.7,5.),(.55,.575,.63),(.82,.85,.90)); c=q.mix(q.m('SUBTRACT',1.,g),clean,q.v('SCALE',q.mix(.5,d,(.12,.115,.11)),.55))
    n=q.bump(q.m('ADD',q.noise(p,3.,8.),q.m('MULTIPLY',q.noise(p,24.,3.),.18)),.07,.8,q.nmap(q.tex('snow_02','nor_gl',u),.7)); b=q.bsdf(c,q.ss(q.noise(p,1.1,3.),.4,.65,.35,.8),n); return q.done(b.outputs[0])
def m_road():
    """render script"""
    q=MT('road'); p=q.v('ADD',q.uv(),q.com(q.m('MULTIPLY',q.n('ShaderNodeObjectInfo').outputs['Random'],331.),0.,0.)); lon=q.v('MULTIPLY',p,(.10,1.5,1.)); u=q.v('SCALE',q.uv(),1/3.); c=q.hsv(q.tex('asphalt_02','Diffuse',u),.7,q.m('ADD',.28,q.m('MULTIPLY',q.noise(p,.17,5.),.5))); sl=q.att('sl','Fac'); f=q.m('ADD',sl,q.m('MULTIPLY',q.m('ADD',q.m('MULTIPLY',q.m('SUBTRACT',q.noise(lon,1.6,6.),.5),1.05),q.m('MULTIPLY',q.m('SUBTRACT',q.noise(p,4.5,6.),.5),.35)),.80)); slu=q.ss(f,.46,.60); wet=q.ss(q.m('ADD',q.noise(q.v('MULTIPLY',p,(.45,1.,1.)),.40,5.),q.m('MULTIPLY',sl,.14)),.36,.46)
    rim=q.ss(f,.30,.47); wet=q.m('MAXIMUM',wet,rim); c=q.v('SCALE',c,q.f(wet,1.,.42)); sc=q.mix(q.noise(p,2.6,6.),(.10,.10,.105),(.40,.42,.45)); n=q.nmap(q.tex('asphalt_02','nor_gl',u),1.1); flat=q.n('ShaderNodeNewGeometry').outputs['Normal']; mixn=q.n('ShaderNodeMix',data_type='VECTOR'); q.put(mixn.inputs[0],q.m('MULTIPLY',wet,.86)); q.put(mixn.inputs[4],n); q.put(mixn.inputs[5],flat); h=q.m('MULTIPLY',slu,q.m('ADD',.6,q.noise(p,7.,6.)))
    return q.done(q.bsdf(q.mix(slu,c,sc),q.f(slu,q.f(wet,q.m('ADD',.33,q.m('MULTIPLY',q.tex('asphalt_02','Rough',u),.5)),q.ss(q.noise(p,.8,3.),.35,.65,.07,.19)),q.ss(q.noise(p,2.,3.),.4,.6,.28,.75)),q.bump(h,.05,.9,mixn.outputs[1])).outputs[0])
def m_walk():
    q=MT('sidewalk'); p=q.pos(); s=q.xyz(p); u=q.v('SCALE',q.uv(),1/1.8); c=q.v('SCALE',q.tex('grey_plaster_03','Diffuse',u),q.m('ADD',.25,q.m('MULTIPLY',q.noise(p,.5,5.),.55))); j=q.m('MAXIMUM',q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('DIVIDE',s[0],1.52)),.5)),.485,.492),q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('DIVIDE',s[1],1.52)),.5)),.485,.492)); c=q.v('SCALE',c,q.m('SUBTRACT',1.,q.m('MULTIPLY',j,.7))); gum=q.ss(q.noise(p,9.,1.),.72,.75); c=q.v('SCALE',c,q.m('SUBTRACT',1.,q.m('MULTIPLY',gum,.5)))
    f=q.m('ADD',q.att('sl','Fac'),q.m('MULTIPLY',q.m('SUBTRACT',q.noise(p,1.5,7.),.5),1.1)); sn=q.ss(f,.47,.55); wet=q.m('MAXIMUM',q.ss(q.noise(p,.45,5.),.44,.56),q.ss(f,.25,.47)); c=q.mix(sn,q.v('SCALE',c,q.f(wet,1.,.5)),q.mix(q.noise(p,3.,6.),(.22,.22,.23),(.70,.73,.78))); n=q.bump(q.m('ADD',q.m('MULTIPLY',sn,q.m('ADD',.7,q.noise(p,8.,5.))),q.m('MULTIPLY',j,-.15)),.045,.9); return q.done(q.bsdf(c,q.f(sn,q.f(wet,.7,.14),.65),n).outputs[0])
def m_roof():
    """render script"""
    q=MT('roof'); p=q.pos(); s=q.xyz(p); u=q.v('SCALE',q.uv(),1/2.2); c=q.hsv(q.tex('tarred_gravel','Diffuse',u),.5,q.m('ADD',.25,q.m('MULTIPLY',q.noise(p,.35,5.),.8))); k=q.xyz(q.uv()); seam=q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('ADD',k[1],q.m('MULTIPLY',q.noise(p,1.2,2.),.05))),.5)),.475,.49); c=q.v('SCALE',c,q.m('SUBTRACT',1.,q.m('MULTIPLY',seam,.6))); seed=q.att('sl','Fac')
    f=q.m('ADD',q.m('ADD',q.noise(p,.22,3.),q.m('MULTIPLY',q.m('SUBTRACT',q.noise(p,1.4,7.),.5),.38)),q.m('MULTIPLY',q.m('SUBTRACT',seed,.5),.26)); sn=q.ss(f,.47,.50); wet=q.ss(f,.36,.46); c=q.v('SCALE',c,q.f(wet,1.,.5)); foot=q.ss(q.noise(q.v('MULTIPLY',p,(1.,2.2,1.)),2.3,1.),.66,.70); sc=q.mix(q.noise(p,2.,6.),(.50,.53,.58),(.80,.83,.89)); sc=q.mix(q.m('MULTIPLY',foot,.35),sc,(.3,.31,.33))
    n=q.bump(q.m('ADD',q.m('MULTIPLY',sn,q.m('ADD',.8,q.m('MULTIPLY',q.noise(p,2.6,7.),.8))),q.m('MULTIPLY',seam,.12)),.07,1.,q.nmap(q.tex('tarred_gravel','nor_gl',u),.6)); return q.done(q.bsdf(q.mix(sn,c,sc),q.f(sn,q.f(wet,.75,.07),.7),n).outputs[0])
def m_flat(name,col,rough=.5,metal=0.): q=MT(name); return q.done(q.bsdf(col,rough,None,metal).outputs[0])
def m_glass():
    q=MT('shopglass'); p=q.pos(); z_=q.xyz(p)[2]; g=q.n('ShaderNodeBsdfAnisotropic'); g.inputs['Roughness'].default_value=.05; tr=q.n('ShaderNodeBsdfTransparent'); lw=q.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35; m1=q.n('ShaderNodeMixShader'); q.put(m1.inputs[0],q.m('ADD',.05,q.m('MULTIPLY',lw.outputs['Fresnel'],.5))); q.L.new(tr.outputs[0],m1.inputs[1]); q.L.new(g.outputs[0],m1.inputs[2])
    fog=q.m('MULTIPLY',q.ss(q.m('ADD',z_,q.m('MULTIPLY',q.noise(q.v('MULTIPLY',p,(2.,2.,.8)),1.4,6.),1.6)),2.5,1.2),.55); t=q.n('ShaderNodeBsdfTranslucent'); q.put(t.inputs[0],(.6,.6,.6,1)); m2=q.n('ShaderNodeMixShader'); q.put(m2.inputs[0],q.m('ADD',fog,.03)); q.L.new(m1.outputs[0],m2.inputs[1]); q.L.new(t.outputs[0],m2.inputs[2]); return q.done(m2.outputs[0])
def m_goods():
    q=MT('goods'); w=q.wn(q.v('ADD',q.uv(),(.5,.5,.3))); c=q.ramp(w.outputs['Value'],[(0,(.30,.07,.04)),(.14,(.42,.30,.12)),(.3,(.50,.42,.28)),(.46,(.10,.13,.08)),(.6,(.36,.17,.06)),(.74,(.08,.10,.17)),(.88,(.55,.50,.42)),(1,(.18,.08,.04))]); return q.done(q.bsdf(c,.35).outputs[0])
def m_window(place='bronx_near'):
    """render script"""
    q=MT('window'); F=fire_group(place); a=q.xyz(q.att('pu')); r=q.xyz(q.att('pr')); z=q.xyz(q.att('pz')); d=q.xyz(q.att('pd')); g=q.n('ShaderNodeNewGeometry'); vt=lambda x,k:(lambda n:(q.put(n.inputs[0],x),n.outputs[0])[1])(q.n('ShaderNodeVectorTransform',vector_type=k,convert_from='WORLD',convert_to='OBJECT'))
    I=q.v('SCALE',vt(g.outputs['Incoming'],'VECTOR'),-1.); T=q.att('pt'); N=q.v('CROSS_PRODUCT',T,(0,0,1)); du=q.dot(I,T); dz=q.xyz(I)[2]; dn=q.m('MAXIMUM',q.m('MULTIPLY',q.dot(I,N),-1.),.02); safe=lambda x:q.m('MULTIPLY',q.f(q.m('GREATER_THAN',x,0.),-1.,1.),q.m('MAXIMUM',q.m('ABSOLUTE',x),1e-4)); dus,dzs=safe(du),safe(dz)
    tx=q.m('DIVIDE',q.m('SUBTRACT',q.f(q.m('GREATER_THAN',du,0.),r[0],r[1]),a[0]),dus); tz=q.m('DIVIDE',q.m('SUBTRACT',q.f(q.m('GREATER_THAN',dz,0.),z[0],z[1]),a[1]),dzs); ty=q.m('DIVIDE',r[2],dn); t=q.m('MINIMUM',q.m('MINIMUM',tx,tz),ty); hu=q.m('ADD',a[0],q.m('MULTIPLY',du,t)); hz=q.m('ADD',a[1],q.m('MULTIPLY',dz,t)); hn=q.m('MULTIPLY',dn,t)
    back=q.m('LESS_THAN',q.m('SUBTRACT',ty,t),1e-4); side=q.m('LESS_THAN',q.m('SUBTRACT',tx,t),1e-4); fc=q.m('LESS_THAN',q.m('SUBTRACT',tz,t),1e-4); ceil=q.m('MULTIPLY',fc,q.m('GREATER_THAN',dz,0.)); floor=q.m('MULTIPLY',fc,q.m('LESS_THAN',dz,0.)); shop=q.m('COMPARE',d[1],1.,.3); hall=q.m('COMPARE',d[1],2.,.3)
    w=q.wn(q.com(q.m('MULTIPLY',d[0],913.),1.7,3.1)); h=q.xyz(w.outputs['Color']); h0=w.outputs['Value']; w2=q.wn(q.com(q.m('MULTIPLY',d[0],513.),7.7,9.1)); k=q.xyz(w2.outputs['Color'])
    wall=q.ramp(h[0],[(0,(.62,.50,.30)),(.25,(.60,.57,.48)),(.45,(.36,.47,.38)),(.6,(.66,.62,.55)),(.8,(.56,.36,.28)),(1,(.34,.42,.52))]); wx=q.f(back,hn,hu); wn=q.wn(q.com(q.m('FLOOR',q.m('MULTIPLY',wx,1.4)),q.m('FLOOR',q.m('MULTIPLY',q.m('SUBTRACT',hz,z[0]),1.25)),q.m('MULTIPLY',d[0],91.))); wr=q.xyz(wn.outputs['Color']); fx=q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',wx,1.4)),.5)); fz=q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',q.m('SUBTRACT',hz,z[0]),1.25)),.5))
    thing=q.mul(q.m('LESS_THAN',fx,q.m('ADD',.2,q.m('MULTIPLY',wr[1],.28))),q.m('LESS_THAN',fz,q.m('ADD',.2,q.m('MULTIPLY',wr[2],.28))),q.m('LESS_THAN',wr[0],.38),q.m('SUBTRACT',1.,fc)); wall=q.mix(thing,wall,q.v('SCALE',wn.outputs['Color'],q.f(q.m('LESS_THAN',hz,q.m('ADD',z[0],1.)),.45,.12)))

    gx,gz=q.m('MULTIPLY',wx,8.),q.m('MULTIPLY',q.m('SUBTRACT',hz,z[0]),2.6); gd=q.wn(q.com(q.m('FLOOR',q.m('DIVIDE',gx,5.)),q.m('FLOOR',gz),q.m('MULTIPLY',d[0],37.))); gv=gd.outputs['Value']; one=q.wn(q.com(q.m('FLOOR',gx),q.m('FLOOR',gz),d[0])).outputs['Value']; full=q.mul(q.m('LESS_THAN',q.m('FRACT',gz),q.m('ADD',.42,q.m('MULTIPLY',gv,.38))),q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',gx),.5)),.49,.40),q.m('SUBTRACT',1.,fc),q.m('GREATER_THAN',one,.10)); goods=q.mix(full,(.045,.034,.025),q.v('SCALE',q.v('ADD',q.v('MULTIPLY',gd.outputs['Color'],(.42,.30,.20)),(.07,.05,.035)),q.m('ADD',.6,q.m('MULTIPLY',one,.5)))); goods=q.hsv(goods,.6,1.); goods=q.mix(q.m('GREATER_THAN',q.m('FRACT',gz),.93),goods,(.36,.31,.24)); goods=q.mix(q.m('LESS_THAN',hz,q.m('ADD',z[0],2.1)),(.42,.37,.30),goods); wall=q.mix(shop,wall,goods); wall=q.mix(hall,wall,(.42,.50,.40))
    col=q.mix(floor,q.mix(ceil,wall,(.72,.70,.66)),q.f(shop,.0,.0) if False else q.mix(shop,(.12,.065,.035),(.30,.29,.27)))
    lu,lz,ln=q.m('MULTIPLY',q.m('SUBTRACT',h[1],.5),1.2),q.m('SUBTRACT',z[1],q.m('ADD',.14,q.m('MULTIPLY',h[2],.6))),q.m('MULTIPLY',r[2],q.m('ADD',.30,q.m('MULTIPLY',h[1],.3))); dl=q.v('SUBTRACT',q.com(hu,hz,hn),q.com(lu,lz,ln)); L2=q.dot(dl,dl); E1=q.m('DIVIDE',1.35,q.m('ADD',L2,.35))
    tub=q.mul(shop,ceil,q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',hn,.55)),.5)),.07,.04),q.m('LESS_THAN',q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',hu,.42)),.5)),.4)); E=q.f(shop,E1,q.m('ADD',.75,q.m('MULTIPLY',tub,9.)))
    tint=q.ramp(k[0],[(0,(1,.42,.13)),(.35,(1,.53,.22)),(.70,(1,.64,.33)),(.88,(1,.82,.58)),(.95,(.85,.95,.9)),(1,(.66,.86,1.))]); tint=q.mix(shop,tint,q.ramp(k[0],[(0,(1,.60,.29)),(.5,(1,.70,.42)),(.8,(1,.80,.55)),(1,(.88,.95,.88))])); tint=q.mix(hall,tint,(.80,1.,.74))
    body=q.v('MULTIPLY',col,q.v('SCALE',tint,E))
    lv=q.v('SUBTRACT',q.com(lu,lz,ln),q.com(a[0],a[1],0.)); cr=q.ln(q.v('CROSS_PRODUCT',lv,q.v('NORMALIZE',q.com(du,dz,dn)))); bulb=q.mul(q.ss(cr,.17,.13),q.m('SUBTRACT',1.,shop),q.m('SUBTRACT',1.,q.m('MULTIPLY',ceil,0.)),q.m('LESS_THAN',ln,hn)); body=q.v('ADD',body,q.v('SCALE',tint,q.m('MULTIPLY',bulb,3.2)))

    t1=q.m('DIVIDE',1.1,dn); pu,pz=q.m('ADD',a[0],q.m('MULTIPLY',du,t1)),q.m('ADD',a[1],q.m('MULTIPLY',dz,t1)); ell=lambda cx,cz,ax,az:q.m('LESS_THAN',q.m('ADD',q.m('POWER',q.m('DIVIDE',q.m('SUBTRACT',pu,cx),ax),2.),q.m('POWER',q.m('DIVIDE',q.m('SUBTRACT',pz,cz),az),2.)),1.); inr=q.m('LESS_THAN',t1,t); cx=q.m('MULTIPLY',q.m('SUBTRACT',k[1],.5),1.6)
    man=q.mul(q.m('MAXIMUM',ell(cx,q.m('ADD',z[0],1.52),.115,.15),ell(cx,q.m('ADD',z[0],.95),.27,.46)),q.m('LESS_THAN',k[2],.16)); sofa=q.mul(q.m('LESS_THAN',pz,q.m('ADD',z[0],q.m('ADD',.55,q.m('MULTIPLY',h[2],.45)))),q.m('LESS_THAN',q.m('ABSOLUTE',q.m('SUBTRACT',pu,q.m('MULTIPLY',cx,-1.))),.65),q.m('LESS_THAN',h[0],.7)); body=q.mix(q.mul(inr,q.m('MAXIMUM',man,sofa)),body,q.v('SCALE',tint,.035))

    fr=q.n('ShaderNodeValue',name='frame').outputs[0]; drive(fr,P.ctrl); ph=q.m('MULTIPLY',h0,900.); fl=q.noise(None,.09,2.,'1D',q.m('ADD',fr,ph)); cut=q.wn(q.com(q.m('FLOOR',q.m('DIVIDE',q.m('ADD',fr,ph),47.)),h0,0.)).outputs['Value']; tv=q.m('MULTIPLY',q.m('LESS_THAN',h0,.13),q.m('LESS_THAN',d[1],.5)); dt=q.v('SUBTRACT',q.com(hu,hz,hn),q.com(q.m('MULTIPLY',cx,.8),q.m('ADD',z[0],.9),.7)); Et=q.mul(q.m('DIVIDE',.8,q.m('ADD',q.dot(dt,dt),.4)),q.ss(fl,.35,.62,.35,1.),q.m('ADD',.35,cut)); body=q.mix(tv,body,q.v('MULTIPLY',col,q.v('SCALE',q.mix(cut,(.18,.38,1.),(.45,.62,1.)),Et)))

    hw=z[2]; au=q.m('ABSOLUTE',a[0]); ty_=k[2]; fold=q.m('ADD',.72,q.m('MULTIPLY',.28,q.m('SINE',q.m('ADD',q.m('MULTIPLY',a[0],62.),q.m('MULTIPLY',q.m('SINE',q.m('ADD',q.m('MULTIPLY',a[0],19.),ph)),2.))))); op=q.m('MULTIPLY',hw,q.m('ADD',.04,q.m('MULTIPLY',k[1],1.0))); cur=q.ss(au,op,q.m('ADD',op,.015)); shade=q.mul(q.m('GREATER_THAN',a[1],q.m('ADD',-.55,q.m('MULTIPLY',h[1],1.3))),q.m('GREATER_THAN',ty_,.62)); bl=q.m('MULTIPLY',q.m('GREATER_THAN',ty_,.84),q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',a[1],19.)),.5)),.30,.36)); cover=q.m('MAXIMUM',cur,q.f(q.m('GREATER_THAN',ty_,.84),shade,bl)); cover=q.m('MULTIPLY',cover,q.m('LESS_THAN',d[1],.5))
    ccol=q.ramp(k[0],[(0,(.75,.55,.30)),(.3,(.72,.66,.52)),(.5,(.62,.20,.12)),(.7,(.70,.70,.66)),(1,(.25,.36,.45))]); glow=q.v('MULTIPLY',ccol,q.v('SCALE',q.mix(tv,tint,(.25,.45,1.)),q.m('MULTIPLY',fold,q.f(tv,.42,q.m('MULTIPLY',Et,.2))))); body=q.mix(cover,body,glow)

    ax,az=q.m('MULTIPLY',a[0],1.9),q.m('MULTIPLY',q.m('ADD',a[1],3.),1.45); pn=q.wn(q.com(q.m('FLOOR',ax),q.m('FLOOR',az),q.m('MULTIPLY',d[0],77.))); pr=q.xyz(pn.outputs['Color']); pap=q.mul(shop,q.m('LESS_THAN',pn.outputs['Value'],.40),q.m('LESS_THAN',q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',ax),.5)),q.m('ADD',.24,q.m('MULTIPLY',pr[0],.2))),q.m('LESS_THAN',q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',az),.5)),q.m('ADD',.26,q.m('MULTIPLY',pr[1],.2)))); line=q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('MULTIPLY',a[1],q.m('ADD',7.,q.m('MULTIPLY',pr[2],9.)))),.5)),.22,.28,.45,1.); body=q.mix(pap,body,q.v('SCALE',q.v('MULTIPLY',q.mix(pr[2],(.55,.42,.26),(.50,.20,.12)),tint),q.m('MULTIPLY',line,.34)))
    fog=q.mul(shop,q.ss(q.m('ADD',a[1],q.m('MULTIPLY',q.noise(q.com(q.m('MULTIPLY',a[0],2.2),q.m('MULTIPLY',a[1],.7),d[0]),1.3,6.),1.8)),1.5,.1),.80); body=q.mix(fog,body,q.v('SCALE',tint,.30))
    dirt=q.ss(q.noise(q.v('MULTIPLY',q.pos(),(2.,2.,.7)),1.6,5.),.3,.75,1.,.55); lvl=q.f(shop,q.m('ADD',.5,q.m('MULTIPLY',q.m('POWER',h[2],2.),1.6)),.48); lit=q.m('LESS_THAN',d[2],1.); f=q.grp(F,d[2],2.,d[0])[0]; st=q.mul(lit,f,lvl,dirt)
    lp=q.n('ShaderNodeLightPath').outputs; st=q.m('MULTIPLY',st,q.m('MAXIMUM',lp['Is Camera Ray'],lp['Is Glossy Ray'])); wob=q.bump(q.noise(q.v('ADD',q.pos(),q.com(ph,0.,0.)),1.1,2.),.012,.7); b=q.bsdf((.006,.007,.008),q.ss(q.noise(q.pos(),3.,4.),.45,.7,.03,.22),wob); q.put(b.inputs['Emission Color'],body); q.put(b.inputs['Emission Strength'],st); return q.done(b.outputs[0])
MB=[('red_brick_03',1.0,.72,.62),('brick_wall_001',3.0,.75,.80),('brick_wall_09',2.0,.8,.72),('brick_wall_11',4.0,.8,.75),('red_brick_03',1.0,.35,.42)]
_real_mats=mats; P.mm=mats(P); SA.mm=mats(SA); mats=lambda s:s.mm
M={f'brick{i}':m_brick(f'brick{i}',*a) for i,a in enumerate(MB)}
M.update(stone=m_tex('stone','grey_plaster_03',1.6,(.78,.72,.62),.6,.55,snow=.55,k=.6),plaster=m_tex('plaster','grey_plaster_03',1.2,(.9,.88,.84),.4,.42,snow=.5),shutter=m_tex('shutter','painted_metal_shutter',2.0,None,.6,.40,metal=.2,snow=.2),wood=m_tex('wood','wood_planks_grey',1.5,(.72,.60,.50),1.3,.42,snow=.45,k=1.4),rusty=m_tex('rusty','rusty_metal_02',1.0,(.5,.45,.42),.9,.35,metal=.35,snow=.35),
    iron=m_paint('iron',(.018,.019,.020),.42,.2,.35,.42),green=m_paint('green',(.03,.075,.05),.45,.1,.55,.45),galv=m_paint('galv',(.20,.21,.22),.38,.7,.15,.4),cornice=m_paint('cornice',(.13,.14,.12),.5,0.,.30,.5),cornice2=m_paint('cornice2',(.20,.07,.045),.5,0.,.35,.5),white=m_paint('white',(.42,.41,.38),.5,0.,.15,.35),
    snow=m_snow('snow',.0),bank=m_snow('bank',.55),yard=m_snow('yard',.18),road=m_road(),walk=m_walk(),roof=m_roof(),window=m_window(),dark=m_flat('dark',(.008,.008,.009),.6),bark=m_paint('bark',(.055,.043,.034),.9,0.,0.,.42),rubber=m_flat('wire',(.012,.012,.012),.5),glass=m_glass(),goods=m_goods(),tile=m_flat('tile',(.30,.27,.23),.25),wallpaint=m_flat('wallpaint',(.55,.50,.40),.6),enamel=m_flat('enamel',(.62,.62,.60),.25),paper=m_flat('paper',(.55,.47,.34),.8),yellow=m_paint('yellow',(.45,.27,.02),.45,0.,.2,.35),paint=m_paint('roadpaint',(.38,.38,.36),.5,0.,.62,0.))
MK=list(M);

class Msh:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.mi=[];s.sm=[];s.at={}
    def q(s,a,b,c,d,mat,uv=None,smooth=False,**at):
        n=len(s.v); p=[V(a),V(b),V(c),V(d)]; s.v+=p; s.f.append((n,n+1,n+2,n+3)); s.mi.append(MK.index(mat)); s.sm.append(smooth)
        if uv is None:
            e=p[1]-p[0]; g=p[3]-p[0]; nn=e.cross(g);
            if nn.length<1e-9: nn=Z1
            ax=max(range(3),key=lambda i:abs(nn[i])); uv=[(x[1],x[2]) if ax==0 else (x[0],x[2]) if ax==1 else (x[0],x[1]) for x in p]
        s.uv+=uv
        for k,x in at.items(): s.at.setdefault(k,{})[len(s.f)-1]=x
    def box(s,x0,x1,y0,y1,z0,z1,mat,top=None,bottom=True,M4=None):
        p=[V((x,y,z)) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; p=[M4@x for x in p] if M4 else p
        for i,f in enumerate(((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0))):
            if i==5 and not bottom: continue
            s.q(*[p[j] for j in f],top if i==4 and top else mat)
    def tube(s,pts,r,mat,n=6,cap=True):
        pts=[V(p) for p in pts]; rs=r if isinstance(r,(list,tuple)) else [r]*len(pts); L=0; rings=[]
        for i,p in enumerate(pts):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); x=d.cross(Z1 if abs(d.z)<.95 else X1).normalized(); y=d.cross(x); L+=(p-pts[i-1]).length if i else 0; rings.append([(p+(x*math.cos(2*math.pi*j/n)+y*math.sin(2*math.pi*j/n))*rs[i],L) for j in range(n+1)])
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            for j in range(n): c=2*math.pi*max(rs)/n; s.q(a[j][0],a[j+1][0],b[j+1][0],b[j][0],mat,[(j*c,a[j][1]),(j*c+c,a[j][1]),(j*c+c,b[j][1]),(j*c,b[j][1])],n>4)
        if cap and n>=6:
            for rg,i in((rings[0],0),(rings[-1],-1)):
                for j in range(0,n-2,1): s.q(rg[0][0],rg[j+1][0],rg[j+2][0],rg[j+2][0],mat)
    def snowline(s,a,b,w,h,mat='snow',seed=0.,step=.22,n=6):
        """render script"""
        a,b=V(a),V(b); L=(b-a).length; m=max(2,int(L/step)); d=(b-a).normalized(); sd=Z1.cross(d).normalized(); rows=[]
        for i in range(m+1):
            t=i/m; p=a.lerp(b,t); k=nz(p.x*.9+seed,p.y*.9,p.z)+.6*nz(p.x*3.1+seed,p.y*3.1,p.z); hh=h*max(.04,.62+.75*k)*min(1,min(i,m-i)*.6+.25); ww=w*(.94+.12*k); rows.append([p+sd*(ww*(-math.cos(math.pi*j/n))/2)+Z1*(hh*math.sin(math.pi*j/n)**.6+.02*nz(p.x*7,p.y*7,j)) for j in range(n+1)])
        for r0,r1 in zip(rows,rows[1:]):
            for j in range(n): s.q(r0[j],r1[j],r1[j+1],r0[j+1],mat,None,True) if False else s.q(r0[j+1],r0[j],r1[j],r1[j+1],mat,None,True)
    def merge(s,o,m4):
        n=len(s.v); s.v+=[m4@p for p in o.v]; s.f+=[tuple(i+n for i in f) for f in o.f]; s.uv+=o.uv; s.mi+=o.mi; s.sm+=o.sm
    def make(s,name,col,parent=None,weld=False):
        me=D.meshes.new(name); used=sorted(set(s.mi)); rm={m:i for i,m in enumerate(used)}

        co=np.round(np.array([tuple(p) for p in s.v])*2048).astype(np.int64); own=np.zeros(len(co),np.int64)
        for fi in s.at.get('pd',{}): own[list(s.f[fi])]=[i+1 for i in s.f[fi]]
        for fi,x in s.at.get('sl',{}).items(): own[list(s.f[fi])]=[-1-int(y*2000) for y in x]
        _,first,inv=np.unique(np.column_stack([co,own]),axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); F=[]; UV=[]; MI=[]; SMO=[]
        for fi,f in enumerate(s.f):
            g=[];u=[]
            for i in f:
                w=int(inv[i])
                if w not in g: g.append(w); u.append(s.uv[i])
            if len(g)>2: F.append(g); UV+=u; MI.append(rm[s.mi[fi]]); SMO.append(s.sm[fi])
        me.from_pydata((co[first]/2048).tolist(),[],F)
        for m in used: me.materials.append(M[MK[m]])
        me.polygons.foreach_set('material_index',MI); me.polygons.foreach_set('use_smooth',SMO); uv=me.uv_layers.new(name='UV'); uv.data.foreach_set('uv',(np.round(np.array(UV,np.float32)*512)/512).ravel())
        for k,dct in s.at.items():
            x0=next(iter(dct.values())); vec=len(np.shape(x0[0]))>0; arr=np.zeros((len(s.v),3) if vec else len(s.v),np.float32)
            for fi,x in dct.items():
                for i,y in zip(s.f[fi],x): arr[i]=y
            setattr_(me,k,arr[first])
        o=D.objects.new(name,me); col.objects.link(o); o.parent=parent; return o
INST={}
def put(mod,x,y,z,rz=0.,s=(1,1,1),tilt=(0,0)): INST.setdefault(mod,[]).append((x,y,z,rz,*( (s,)*3 if isinstance(s,(int,float)) else s),*tilt))
IG={}
def inst_group(obj):
    g,q,i,o=group('bn_inst_'+obj.name,[('Geometry','Geometry')],[('Geometry','Geometry')],'GeometryNodeTree'); mp=q.n('GeometryNodeMeshToPoints'); q.L.new(i[0],mp.inputs['Mesh']); ip=q.n('GeometryNodeInstanceOnPoints'); q.L.new(mp.outputs[0],ip.inputs['Points']); oi=q.n('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value=obj; oi.inputs['As Instance'].default_value=True; q.L.new(oi.outputs['Geometry'],ip.inputs['Instance']); e=q.n('FunctionNodeEulerToRotation'); q.put(e.inputs[0],q.ga('rot')); q.L.new(e.outputs[0],ip.inputs['Rotation']); q.put(ip.inputs['Scale'],q.ga('scl')); q.L.new(ip.outputs[0],o[0]); return g
def make_instances(objs,col,parent):
    for k,L in INST.items():
        ob=objs[k]; me=D.meshes.new('many_'+k); me.from_pydata([l[:3] for l in L],[],[]); setattr_(me,'rot',np.array([(l[7],l[8],l[3]) for l in L])); setattr_(me,'scl',np.array([l[4:7] for l in L])); o=D.objects.new('many_'+k,me); col.objects.link(o); o.parent=parent; o.modifiers.new('instances','NODES').node_group=inst_group(ob)
LCOUNT=[0]
def light(pl,name,kind,loc,I,col,ton,k=0,to=None,size=.2,sy=None,angle=150,blend=.7,seed=None,parent=None,colx=None):
    """render script"""
    d=D.lights.new(name,kind); W=I*4*math.pi/UNIT; d.energy=W if kind!='AREA' else W*.25*4/4; d.color=col; o=D.objects.new(name,d); (colx or pl.col).objects.link(o); o.parent=parent or pl.ctrl; o.location=loc; LCOUNT[0]+=1
    if kind=='SPOT': d.spot_size=math.radians(angle); d.spot_blend=blend; d.shadow_soft_size=size
    if kind=='POINT': d.shadow_soft_size=size
    if kind=='AREA': d.shape='RECTANGLE'; d.size=size; d.size_y=sy or size; o.visible_camera=False; o.visible_glossy=False
    if to is not None: o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler()
    d.use_nodes=True; q=NT(d.node_tree); e=[n for n in q.N if n.type=='EMISSION'][0]; q.L.new(q.grp(fire_group(pl.fg),float(ton),float(k),float(seed if seed is not None else R.random()))[0],e.inputs['Strength']); return o
exec(compile(open(HERE+'/bronx_near_build.py',encoding='utf-8').read(),'bronx_near_build.py','exec'))
