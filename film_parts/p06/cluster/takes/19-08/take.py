import sys,os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,R+'/cluster/lib'); from h19 import *
import look, numpy as np
S=begin('19-08'); switch(19,'内'); H_=heroes(hearse=(0,.73,0,180)); HC=H_['casket']; HH=H_['hearse']
D=bpy.data; rnd=random.Random(1908); N=S.frame_end
for n in('LID_HEAD_HINGE','LID_FOOT_HINGE'): HC[n].rotation_euler.y=0
for k in HH['HEARSE_ROOT'].keys():
    if isinstance(HH['HEARSE_ROOT'][k],float): HH['HEARSE_ROOT'][k]=0.

for c in('停车场','警车','门外东西','龙虾_爬'): show(c,False)
for k,o in HC.items():
    if any(q in k for q in('TUFT','PUFF','BUTTONS','INNER_WALL','THROW','MATTRESS','PILLOW','LINING','PINE_','BOARD_','VELVET','TACK_','TAG_','SLIT_GLOW')): o.hide_render=True
_g={'__name__':'m'}; exec(D.texts['market_switch'].as_string(),_g); _g['钟'](3,15)
nz3=lambda x,y,z=0.: noise.noise(Vector((x,y,z)))
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))

LV=.10
wm=[n for n in D.worlds['夜'].node_tree.nodes if n.type=='MIX'][0]; wm.inputs[6].default_value=(.90*LV,.97*LV,1.0*LV,1)
for m in D.materials:
    if m.name.startswith('灯管_') and m.node_tree:
        nt=m.node_tree
        for em in[n for n in nt.nodes if n.type=='EMISSION']:
            ln=em.inputs['Strength'].links
            if not ln: continue
            src=ln[0].from_socket; oi=nt.nodes.new('ShaderNodeObjectInfo'); sp=nt.nodes.new('ShaderNodeSeparateColor'); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'
            nt.links.new(oi.outputs['Color'],sp.inputs[0]); nt.links.new(src,mu.inputs[0]); nt.links.new(sp.outputs[0],mu.inputs[1]); nt.links.new(mu.outputs[0],em.inputs['Strength'])
for o in D.collections['灯_吊灯'].objects: o.color=((.42 if rnd.random()<.24 else .004),1,1,1)

KP=Vector((-1.75,9.05,2.12)); KT=light('KEY_TUBE','AREA',KP,30,(.84,.95,1),.05,at=(-1.45,7.35,.85)); KT.data.shape='RECTANGLE'; KT.data.size=1.15; KT.data.size_y=.045; KT.data.spread=2.4
K2=light('KEY_TUBE_LID','AREA',(-2.05,6.35,2.35),13,(.84,.95,1),.04,at=(-1.5,6.35,1.2)); K2.data.shape='RECTANGLE'; K2.data.size=.045; K2.data.size_y=1.9; K2.rotation_euler=(0,-.44,0); K2.data.spread=2.0
K3=light('KEY_TUBE_EDGE','AREA',(-3.25,8.42,1.95),16,(.82,.94,1),.04,at=(-1.6,7.4,.85)); K3.data.shape='RECTANGLE'; K3.data.size=1.3; K3.data.size_y=.045
_d=(Vector((-1.6,7.4,.85))-K3.location).normalized(); _u=(Vector((-.87,.48,0))-_d*Vector((-.87,.48,0)).dot(_d)).normalized(); K3.rotation_euler=Matrix((_u,_d.cross(_u)*-1,-_d)).transposed().to_euler()
_c=Vector((-1.72,7.46,.66)); _p=Vector((-3.15,6.84,1.19)); KW=light('KEY_WET','AREA',_p,1.6,(.84,.95,1),.03); KW.data.shape='RECTANGLE'; KW.data.size=.85; KW.data.size_y=.03; KW.visible_diffuse=False
_z=(_p-_c).normalized(); _x=Vector((-_z.y,_z.x,0)).normalized(); KW.rotation_euler=Matrix((_x,_z.cross(_x),_z)).transposed().to_euler()
KH=light('KEY_HANDLE','SPOT',(-2.75,8.75,1.95),46,(.88,.95,1),.012,at=(-1.55,7.34,.93)); KH.data.spot_size=math.radians(20); KH.data.spot_blend=.6
box('KEY_HOUSING',KP+Vector((0,.012,.045)),(1.24,.10,.05),mat('HOUSING',(.45,.47,.46),.5,.6,bump=.2),.008); _t=lathe('KEY_GLASS',[(.0,-.58),(.013,-.58),(.013,.58),(0,.58)],mat('TUBE_GLASS_LOOK',(.84,.95,1),.3,emit=9),n=20); _t.rotation_euler=(0,math.pi/2,0); _t.location=KP; _t.visible_diffuse=False; _t.visible_shadow=False
for sx_ in(-.5,.5): lathe('KEY_WIRE',[(.002,0),(.002,4.2)],mat('WIRE_K',(.05,.05,.05),.5),loc=KP+Vector((sx_,.012,.06)),n=8)

def img(name,a,nc=True):
    h,w=a.shape[:2]; im=D.images.new(name,w,h,alpha=False,float_buffer=False); im.colorspace_settings.name='Non-Color' if nc else 'sRGB'
    px=np.ones((h,w,4),np.float32); px[...,:3]=a if a.ndim==3 else a[...,None]; im.pixels.foreach_set(px.ravel()); im.pack(); return im
def fbm(n,cells,seed,oct_=5,aspect=1.):
    g=np.random.default_rng(seed); out=np.zeros((n,n),np.float32); amp=1.; tot=0
    for o_ in range(oct_):
        c=max(2,int(cells*2**o_)); cx=max(2,int(c*aspect)); q=g.random((c,cx),dtype=np.float32); y=np.arange(n)/n*c; x=np.arange(n)/n*cx; y0=y.astype(int); x0=x.astype(int); fy=(y-y0)[:,None]; fx=(x-x0)[None]; fy=fy*fy*(3-2*fy); fx=fx*fx*(3-2*fx); y1=(y0+1)%c; x1=(x0+1)%cx
        out+=amp*((q[y0][:,x0]*(1-fx)+q[y0][:,x1]*fx)*(1-fy)+(q[y1][:,x0]*(1-fx)+q[y1][:,x1]*fx)*fy); tot+=amp; amp*=.55
    return out/tot
def prints(n,scale,groups,seed,singles=0):
    """render script"""
    R_=random.Random(seed); g=np.zeros((n,n),np.float32); wob=fbm(n,14,seed+1,3)
    def one(cx,cy,an,k,smear):
        a,b=.0078*k*scale,.0115*k*scale*(1+smear); m=int(max(a,b)*1.5)+2; ys=np.arange(cy-m,cy+m); xs=np.arange(cx-m,cx+m); X,Y=np.meshgrid(xs-cx,ys-cy); ca,sa=math.cos(an),math.sin(an); u=(X*ca+Y*sa)/a; v=(-X*sa+Y*ca)/b; d=u*u+v*v; w=wob[np.ix_(ys%n,xs%n)]
        rr_=np.sqrt((u*1.1)**2+(v+.35)**2*1.7)*a+w*7; ridge=.5+.5*np.sin(rr_*2*math.pi/(.00052*scale)); e=np.clip((1-d)*2.6,0,1)*(.35+.65*np.clip((w-.36)*5,0,1)); val=e*(ridge*(1-smear)+.6*smear); q=g[np.ix_(ys%n,xs%n)]; g[np.ix_(ys%n,xs%n)]=np.maximum(q,val*R_.uniform(.45,1))
    for _ in range(groups):
        cx,cy=R_.uniform(0,n),R_.uniform(0,n); an=R_.uniform(-.7,.7)+R_.choice((0,1.57)); sm_=R_.choice((0,0,.3,1.2))
        for k in range(4): d=(k-1.5)*.021*scale; off=(.006,.0,.001,.010)[k]*scale; one(int(cx+d*math.cos(an)-off*math.sin(an)),int(cy+d*math.sin(an)+off*math.cos(an)),an+(k-1.5)*.09,R_.uniform(.85,1.05),sm_)
    for _ in range(singles): one(int(R_.uniform(0,n)),int(R_.uniform(0,n)),R_.uniform(0,6),1.15,R_.choice((0,0,.4)))
    return g
NB=2048; SC_=NB/.36; fp=prints(NB,SC_,9,11,10)
scr=np.zeros((NB,NB),np.float32); R_=random.Random(4)
for k in range(78):
    x,y=R_.uniform(0,NB),R_.uniform(0,NB); L_=R_.expovariate(1/220)+20; an=R_.gauss(.06,.13) if R_.random()<.88 else R_.uniform(0,3.1); cv=R_.gauss(0,.0022); w_=.10+.45*R_.random()**2; q=np.arange(int(L_)); a_=an+cv*q; X=(x+np.cumsum(np.cos(a_))).astype(int)%NB; Y=(y+np.cumsum(np.sin(a_))).astype(int)%NB; f_=np.sin(q/len(q)*math.pi)**.5*w_; scr[Y,X]=np.maximum(scr[Y,X],f_)
    if R_.random()<.25: scr[(Y+1)%NB,X]=np.maximum(scr[(Y+1)%NB,X],f_*.7)
ring_=np.zeros((NB,NB),np.float32); yy,xx=np.mgrid[0:NB,0:NB]
for k in range(46):
    rd=int(R_.uniform(8,34)); cx,cy=R_.randrange(rd+4,NB-rd-4),R_.randrange(rd+4,NB-rd-4); sl=(slice(cy-rd-3,cy+rd+3),slice(cx-rd-3,cx+rd+3)); d=np.hypot(xx[sl]-cx,(yy[sl]-cy)*R_.uniform(.8,1.1))/rd; ring_[sl]=np.maximum(ring_[sl],(np.exp(-((d-.92)/.07)**2)+.18*(d<.92))*R_.uniform(.3,.9))
for k in range(9):
    x,y=R_.uniform(0,NB),R_.uniform(0,NB); L_=R_.uniform(50,520); an=R_.gauss(.06,.16); q=np.arange(int(L_)); a_=an+R_.gauss(0,.0016)*q+.05*np.sin(q/37.+k); X=(x+np.cumsum(np.cos(a_))).astype(int)%NB; Y=(y+np.cumsum(np.sin(a_))).astype(int)%NB; f_=np.sin(q/len(q)*math.pi)**.7*(.95 if k<2 else R_.uniform(.18,.45))*(.55+.45*np.sin(q/23.+k*2))
    for o_ in range(R_.choice((2,3,4))): scr[(Y+o_)%NB,X]=np.maximum(scr[(Y+o_)%NB,X],f_)
IM=img('BRONZE_MARKS',np.stack([fp,scr,ring_],-1)); IM_B=IM
cut_=np.zeros((NB,NB),np.float32); st_=np.zeros((NB,NB),np.float32)
for k in range(12):
    x,y=R_.uniform(0,NB),R_.uniform(0,NB); L_=R_.uniform(90,900)*(1 if R_.random()<.5 else .4); an=R_.choice((.2,1.25,-.6))+R_.gauss(0,.12); q=np.arange(int(L_)); X=(x+q*math.cos(an)).astype(int)%NB; Y=(y+q*math.sin(an)).astype(int)%NB; f_=np.clip((1-q/len(q))*4,0,1)*np.clip(q/12,0,1)*R_.uniform(.12,.6)
    for o_ in range(R_.choice((1,1,2,3))): cut_[(Y+o_)%NB,X]=np.maximum(cut_[(Y+o_)%NB,X],f_)
wb=fbm(NB,10,61,5)
for k in range(9):
    rd=int(R_.uniform(18,70)); cx,cy=R_.randrange(rd+6,NB-rd-6),R_.randrange(rd+6,NB-rd-6); m_=rd+5; sl=(slice(cy-m_,cy+m_),slice(cx-m_,cx+m_)); d=np.hypot(xx[sl]-cx,yy[sl]-cy)/rd*(1+.9*(wb[sl]-.5)); st_[sl]=np.maximum(st_[sl],(np.exp(-((d-.80)/.030)**2)+.30*(d<.80))*R_.uniform(.10,.35))
IM_T=img('TABLE_MARKS',np.stack([fp*.6,cut_,st_],-1))
def patina(m,base,dark,rlo,rhi,scale=1/.36,cut=.75):
    nt=m.node_tree; Q=nt.nodes; L=nt.links; b=[x for x in Q if x.type=='BSDF_PRINCIPLED'][0]
    for k in('Base Color','Roughness','Normal'):
        for l in list(b.inputs[k].links): L.remove(l)
    def ramp(x,a,c,d,e):
        q=Q.new('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'; L.new(x,q.inputs[0])
        for i,v in enumerate((a,c,d,e)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def M(op,a,c=None):
        q=Q.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c)):
            if v is None: continue
            if hasattr(v,'links'): L.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    def mix(f,a,c):
        q=Q.new('ShaderNodeMix'); q.data_type='RGBA'; L.new(f,q.inputs[0])
        for i,v in((6,a),(7,c)):
            if hasattr(v,'links'): L.new(v,q.inputs[i])
            else: q.inputs[i].default_value=(*v,1)
        return q.outputs[2]
    tc=Q.new('ShaderNodeTexCoord').outputs['Object']; mp=Q.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; mp.inputs['Rotation'].default_value=(.02,.03,.05); L.new(tc,mp.inputs[0]); it=Q.new('ShaderNodeTexImage'); it.image=IM; it.projection='BOX'; it.projection_blend=.15; L.new(mp.outputs[0],it.inputs[0]); sp=Q.new('ShaderNodeSeparateColor'); L.new(it.outputs[0],sp.inputs[0]); FP,SR,RG=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    def nz(sc,det=7,dist=0.,rough=.6,st=None):
        q=Q.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Distortion'].default_value=dist; q.inputs['Roughness'].default_value=rough; v=tc
        if st: w=Q.new('ShaderNodeMapping'); w.inputs['Scale'].default_value=st; L.new(tc,w.inputs[0]); v=w.outputs[0]
        L.new(v,q.inputs['Vector']); return q.outputs[0]
    blot=ramp(nz(5.5,8,.8,.68),.44,.66,0,1); spk=ramp(nz(70,5,.3,.7),.60,.72,0,1); drip=ramp(nz(16,5,.4,.6,(3,3,.35)),.52,.70,0,.7)
    ao=Q.new('ShaderNodeAmbientOcclusion'); ao.samples=6; ao.inputs['Distance'].default_value=.014; crev=ramp(ao.outputs['AO'],.86,.40,0,1)
    ox=M('MINIMUM',M('ADD',M('MULTIPLY',blot,.40),M('ADD',M('MULTIPLY',spk,.22),M('MULTIPLY',drip,.4))),1.)
    c=mix(ox,base,dark); c=mix(M('MULTIPLY',FP,.45),c,(.13,.075,.035)); c=mix(M('MULTIPLY',RG,.45),c,(.30,.27,.22)); c=mix(M('MULTIPLY',SR,cut),c,(.85,.62,.36))
    gr=ramp(nz(28,6,.5),.50,.68,0,1); vg=M('MULTIPLY',crev,gr); c=mix(crev,c,(.010,.007,.005)); c=mix(M('MULTIPLY',vg,.30),c,(.05,.10,.075)); L.new(c,b.inputs['Base Color'])
    me_=M('SUBTRACT',1,M('MULTIPLY',crev,.85)); me_=M('MULTIPLY',me_,M('SUBTRACT',1,M('MULTIPLY',ox,.25))); L.new(me_,b.inputs['Metallic'])
    ro=M('ADD',ramp(nz(11,6,1.2),.3,.7,rlo,rhi),M('MULTIPLY',ox,.22)); ro=M('ADD',ro,M('MULTIPLY',FP,.34)); ro=M('ADD',ro,M('MULTIPLY',SR,.12)); ro=M('ADD',ro,M('MULTIPLY',RG,.18)); ro=M('ADD',ro,M('MULTIPLY',crev,.4)); L.new(ro,b.inputs['Roughness'])
    bp=Q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0004; L.new(M('ADD',M('MULTIPLY',SR,-1.),M('ADD',M('MULTIPLY',spk,-.5),M('MULTIPLY',RG,.25))),bp.inputs['Height'])
    b2=Q.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.10; b2.inputs['Distance'].default_value=.004; L.new(nz(13,3),b2.inputs['Height']); L.new(b2.outputs[0],bp.inputs['Normal']); L.new(bp.outputs[0],b.inputs['Normal'])
for m_ in('S16_bronze','S16_gold'):
    _dk=D.materials[m_].node_tree; _b=[x for x in _dk.nodes if x.type=='BSDF_PRINCIPLED'][0]; _c=_b.inputs['Base Color']; _s=_c.links[0].from_socket if _c.links else None
    _g=_dk.nodes.new('ShaderNodeNewGeometry'); _v=_dk.nodes.new('ShaderNodeSeparateXYZ'); _r=_dk.nodes.new('ShaderNodeMapRange'); _h=_dk.nodes.new('ShaderNodeHueSaturation'); _r.inputs[1].default_value=.78; _r.inputs[2].default_value=.88; _r.inputs[3].default_value=.5; _r.inputs[4].default_value=1
    if _s: _dk.links.new(_s,_h.inputs['Color'])
    else: _h.inputs['Color'].default_value=_c.default_value
    _dk.links.new(_g.outputs['Position'],_v.inputs[0]); _dk.links.new(_v.outputs[2],_r.inputs[0]); _dk.links.new(_r.outputs[0],_h.inputs['Value']); _dk.links.new(_h.outputs[0],_c)
for m_,ds_ in(('S16_bronze',.030),('S16_bronze_lid',.026),('S16_gold',.016),('S16_gold_handle',.012)):
    if m_ not in D.materials: continue
    _dk=D.materials[m_].node_tree; _b=[x for x in _dk.nodes if x.type=='BSDF_PRINCIPLED'][0]; _c=_b.inputs['Base Color']; _s=_c.links[0].from_socket if _c.links else None
    _ao=_dk.nodes.new('ShaderNodeAmbientOcclusion'); _ao.samples=5; _ao.inputs['Distance'].default_value=ds_; _tc=_dk.nodes.new('ShaderNodeTexCoord'); _z=_dk.nodes.new('ShaderNodeTexNoise'); _z.inputs['Scale'].default_value=34; _z.inputs['Detail'].default_value=6; _dk.links.new(_tc.outputs['Object'],_z.inputs['Vector'])
    _a=_dk.nodes.new('ShaderNodeMath'); _a.operation='ADD'; _dk.links.new(_ao.outputs['AO'],_a.inputs[0]); _dk.links.new(_z.outputs[0],_a.inputs[1]); _r=_dk.nodes.new('ShaderNodeMapRange'); _r.interpolation_type='SMOOTHSTEP'; _r.inputs[1].default_value=1.02; _r.inputs[2].default_value=1.40; _r.inputs[3].default_value=.82; _r.inputs[4].default_value=0
    _x=_dk.nodes.new('ShaderNodeMix'); _x.data_type='RGBA'; _dk.links.new(_a.outputs[0],_r.inputs[0]); _dk.links.new(_r.outputs[0],_x.inputs[0]); _x.inputs[7].default_value=(.020,.015,.010,1)
    if _s: _dk.links.new(_s,_x.inputs[6])
    else: _x.inputs[6].default_value=_c.default_value
    _dk.links.new(_x.outputs[2],_c)
tbm=D.materials['不锈钢'].copy(); tbm.name='TABLE_STEEL_08'; D.objects['棺材钢台'].material_slots[0].material=tbm
IM=IM_T; patina(tbm,(.115,.12,.125),(.045,.040,.034),.30,.50,scale=1/.5,cut=.04); IM=IM_B
_n=tbm.node_tree; _b=[x for x in _n.nodes if x.type=='BSDF_PRINCIPLED'][0]; _t=_n.nodes.new('ShaderNodeTexCoord'); _m=_n.nodes.new('ShaderNodeMapping'); _m.inputs['Scale'].default_value=(900,9,9); _z=_n.nodes.new('ShaderNodeTexNoise'); _z.inputs['Scale'].default_value=1; _z.inputs['Detail'].default_value=3; _p=_n.nodes.new('ShaderNodeBump'); _p.inputs['Strength'].default_value=.22; _p.inputs['Distance'].default_value=.0004
_n.links.new(_t.outputs['Object'],_m.inputs[0]); _n.links.new(_m.outputs[0],_z.inputs['Vector']); _n.links.new(_z.outputs[0],_p.inputs['Height']); _n.links.new(_b.inputs['Normal'].links[0].from_socket,_p.inputs['Normal']); _n.links.new(_p.outputs[0],_b.inputs['Normal'])

wtr=D.materials.new('MELT水'); wtr.use_nodes=True; _n=wtr.node_tree; _n.nodes.clear(); _new=_n.nodes.new; _o=_new('ShaderNodeOutputMaterial'); _x=_new('ShaderNodeMixShader'); _f=_new('ShaderNodeFresnel'); _f.inputs[0].default_value=1.33; _a=_new('ShaderNodeBsdfTransparent'); _a.inputs[0].default_value=(.90,.885,.87,1); _g=_new('ShaderNodeBsdfGlossy'); _g.inputs['Roughness'].default_value=.03; _gm=_new('ShaderNodeNewGeometry'); _lp=_new('ShaderNodeLightPath')
_q=[_new('ShaderNodeMath') for _ in range(3)]; _q[0].operation='MAXIMUM'; _q[1].operation='SUBTRACT'; _q[1].inputs[0].default_value=1; _q[2].operation='MULTIPLY'
_t=_new('ShaderNodeTexCoord'); _z=_new('ShaderNodeTexNoise'); _z.inputs['Scale'].default_value=70; _bp=_new('ShaderNodeBump'); _bp.inputs['Strength'].default_value=.30; _bp.inputs['Distance'].default_value=.001
for a_,c_2 in((_gm.outputs['Backfacing'],_q[0].inputs[0]),(_lp.outputs['Is Shadow Ray'],_q[0].inputs[1]),(_q[0].outputs[0],_q[1].inputs[1]),(_f.outputs[0],_q[2].inputs[0]),(_q[1].outputs[0],_q[2].inputs[1]),(_q[2].outputs[0],_x.inputs[0]),(_t.outputs['Object'],_z.inputs['Vector']),(_z.outputs[0],_bp.inputs['Height']),(_bp.outputs[0],_g.inputs['Normal']),(_bp.outputs[0],_f.inputs['Normal']),(_a.outputs[0],_x.inputs[1]),(_g.outputs[0],_x.inputs[2]),(_x.outputs[0],_o.inputs[0])): _n.links.new(a_,c_2)
R3=random.Random(77)
wrm=D.materials.new('MELT湿边'); wrm.use_nodes=True; _n=wrm.node_tree; _n.nodes.clear(); _o=_n.nodes.new('ShaderNodeOutputMaterial'); _a=_n.nodes.new('ShaderNodeBsdfTransparent'); _v=_n.nodes.new('ShaderNodeVertexColor'); _v.layer_name='湿'; _n.links.new(_v.outputs[0],_a.inputs[0]); _n.links.new(_a.outputs[0],_o.inputs[0])
def wetrim(cx,cy,r_,sx,seed):
    n=110; V=[]; F=[]; C_=[]
    for k,(q,t_) in enumerate(((.9,.62),(1.03,.66),(1.10,.80),(1.17,.93),(1.24,1.))):
        for i in range(n):
            a=2*math.pi*i/n; w=r_*(1+.42*nz3(math.cos(a)*1.3+seed,math.sin(a)*1.3,seed)+.16*nz3(math.cos(a)*4+seed,math.sin(a)*4,3)+(.07+.10*(q>1))*nz3(math.cos(a)*11,math.sin(a)*11+seed,6)); V.append((cx+w*q*math.cos(a)*sx,min(7.544,cy+w*q*math.sin(a)),.66045)); C_.append(t_)
    F=[(k*n+i,(k+1)*n+i,(k+1)*n+(i+1)%n,k*n+(i+1)%n) for k in range(4) for i in range(n)]; o=mesh('MELT_RIM',V,F,wrm); o.visible_shadow=False
    at=o.data.color_attributes.new('湿','FLOAT_COLOR','POINT')
    for q,t_ in zip(at.data,C_): q.color=(t_,t_,t_,1)
def blob(cx,cy,r_,sx=1.,seed=0):
    n=110; QS=(0,.4,.7,.85,.92,.955,.975,.99,1.); K=8; V=[(cx,cy,.6609+min(.0030,r_*.10))]; F=[]
    for k in range(1,K+1):
        q=QS[k]; h_=min(.0030,r_*.10)*(max(0,1-q**5))**.55
        for i in range(n):
            a=2*math.pi*i/n; w=r_*(1+.42*nz3(math.cos(a)*1.3+seed,math.sin(a)*1.3,seed)+.16*nz3(math.cos(a)*4+seed,math.sin(a)*4,3)+.07*nz3(math.cos(a)*11,math.sin(a)*11+seed,6)); V.append((cx+w*q*math.cos(a)*sx,min(7.542,cy+w*q*math.sin(a)),.6609+h_))
    F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+(k-1)*n+i,1+k*n+i,1+k*n+(i+1)%n,1+(k-1)*n+(i+1)%n) for k in range(1,K) for i in range(n)]
    return mesh('MELT',V,F,wtr,smooth=True)
for i,(x,y,r_,sx) in enumerate(((-1.70,7.45,.060,2.1),(-1.91,7.43,.085,.9),(-1.79,7.40,.035,1.3),(-1.36,7.47,.032,1.8),(-1.985,7.20,.05,.7),(-1.52,7.50,.018,1.5),(-1.80,7.515,.014,1),(-1.13,7.30,.030,.8),(-1.12,6.9,.04,.8))): blob(x,y,r_,sx,i*3.7); wetrim(x,y,r_,sx,i*3.7)
for i in range(34): x,y=R3.gauss(-1.72,.13),R3.gauss(7.45,.045); (blob(x,y,min(.009,R3.expovariate(1/.0028)+.0012),R3.uniform(.8,1.3),i*1.9+50) if -2.0<x<-1.1 and 7.36<y<7.535 else None)
icem=mat('ICE_CHIP水',(.96,.985,1.),.05,trans=1.,ior=1.31,bump=.35,scale=240); _n=icem.node_tree; _b=_n.nodes['Principled BSDF']; _o=[x for x in _n.nodes if x.type=='OUTPUT_MATERIAL'][0]; _x=_n.nodes.new('ShaderNodeMixShader'); _a=_n.nodes.new('ShaderNodeBsdfTransparent'); _a.inputs[0].default_value=(.90,.93,.94,1); _l=_n.nodes.new('ShaderNodeLightPath')
for a_,c_2 in((_l.outputs['Is Shadow Ray'],_x.inputs[0]),(_b.outputs[0],_x.inputs[1]),(_a.outputs[0],_x.inputs[2]),(_x.outputs[0],_o.inputs[0])): _n.links.new(a_,c_2)
V=[];F=[]; import bmesh
for i in range(150):
    g_=R3.random(); cx,cy=((R3.gauss(-1.93,.055),R3.gauss(7.43,.05)) if g_<.42 else (R3.gauss(-1.70,.08),R3.gauss(7.485,.03)) if g_<.72 else (R3.uniform(-2.02,-1.08),R3.uniform(7.36,7.545)))
    if not(-2.025<cx<-1.075 and 7.355<cy<7.542): continue
    a=min(.0065,R3.expovariate(1/.0014)+.0005); sc=(R3.uniform(.7,1.7),R3.uniform(.5,1.1),R3.uniform(.25,.65)); bm=bmesh.new()
    for _ in range(9): d=Vector([R3.gauss(0,1) for _ in range(3)]).normalized(); bm.verts.new((d.x*a*sc[0],d.y*a*sc[1],d.z*a*sc[2]))
    bmesh.ops.convex_hull(bm,input=list(bm.verts)); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); q=Euler([R3.gauss(0,.35),R3.gauss(0,.35),R3.uniform(0,6.3)]).to_matrix(); P_=[q@v.co for v in bm.verts]; lo=min(v.z for v in P_); b0=len(V); ix={v:k for k,v in enumerate(bm.verts)}
    V+=[Vector((cx,cy,.6606))+v-Vector((0,0,lo)) for v in P_]; F+=[tuple(b0+ix[v] for v in f.verts) for f in bm.faces]; bm.free()
mesh('ICE_CHIPS',V,F,icem,bevel=.0003)
scl=mat('SCALE_SL',(.62,.66,.70),.16,.75,coat=1.); V=[];F=[]
for k in range(46):
    cx,cy=(R3.gauss(-1.74,.10),R3.uniform(7.37,7.535)); r0=R3.uniform(.0016,.0040); ax,ay=R3.gauss(0,.16),R3.gauss(0,.16); b0=len(V); V.append((cx,cy,.6613)); V+=[(cx+r0*math.cos(q),cy+r0*.84*math.sin(q),.6611+r0*(ax*math.cos(q)+ay*math.sin(q))) for q in[i*math.pi/8 for i in range(16)]]; F+=[(b0,b0+1+i,b0+1+(i+1)%16) for i in range(16)]
mesh('TABLE_SCALES',V,F,scl,smooth=True)

tp=D.objects['警戒带']; tp.visible_glossy=False; me=tp.data; MW=tp.matrix_world.copy(); IM=MW.to_3x3().inverted()
posts=[Vector(p) for p in((-2.35,4.75),(-2.35,7.95),(.02,7.85),(.12,4.72))]
m_=me.materials[0]; nt=m_.node_tree; b=[x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'][0]; ot=[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0]
_hs=nt.nodes.new('ShaderNodeHueSaturation'); _hs.inputs['Value'].default_value=.55; _hs.inputs['Saturation'].default_value=.92; nt.links.new(b.inputs['Base Color'].links[0].from_socket,_hs.inputs['Color']); nt.links.new(_hs.outputs[0],b.inputs['Base Color'])
import bmesh as _bm
_b=_bm.new(); _b.from_mesh(me); _bm.ops.subdivide_edges(_b,edges=[e for e in _b.edges if abs((MW.to_3x3()@(e.verts[0].co-e.verts[1].co)).z)<.6*e.calc_length()],cuts=4,use_grid_fill=True); _b.to_mesh(me); _b.free()
_bz={}
for v in me.vertices: w=MW@v.co; _bz.setdefault((round(w.x,3),round(w.y,3)),[]).append(w.z)
for v in me.vertices:
    w=MW@v.co; zs_=_bz[(round(w.x,3),round(w.y,3))]; zc=(min(zs_)+max(zs_))/2; best=None
    for k_ in range(4):
        a=posts[k_]; b_=posts[(k_+1)%4]; d=b_-a; L_=d.length; t=max(0,min(1,(w.xy-a).dot(d)/L_**2)); e=(w.xy-a-d*t).length
        if best is None or e<best[0]: best=(e,t,k_,d/L_)
    e,t,k_,d=best
    if e>.05: continue
    th_=0.; nar=1.
    for t0,wd_,sg_ in {1:((.27,.050,1),),2:((.30,.045,1),(.71,.035,-1))}.get(k_,()):
        q_=sm(t0-wd_,t0+wd_,t); th_+=sg_*2*math.pi*q_; nar-=.38*math.exp(-((t-t0)/(wd_*.8))**2)
    of=(w.z-zc)*nar; w.x+=d.y*of*math.sin(th_); w.y-=d.x*of*math.sin(th_); w.z=zc+of*math.cos(th_)-.075*4*t*(1-t)*(1 if k_==2 else .3)+.006*nz3(t*9,k_*3.)
    v.co=MW.inverted()@w
me.update()
tl=nt.nodes.new('ShaderNodeBsdfTranslucent'); ms=nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value=.42; nt.links.new(b.inputs['Base Color'].links[0].from_socket,tl.inputs[0]); nt.links.new(b.outputs[0],ms.inputs[1]); nt.links.new(tl.outputs[0],ms.inputs[2]); nt.links.new(ms.outputs[0],ot.inputs[0]); b.inputs['Roughness'].default_value=.22
_tc=nt.nodes.new('ShaderNodeTexCoord'); _mp=nt.nodes.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value=(9,9,70); _nz=nt.nodes.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value=1; _nz.inputs['Detail'].default_value=5; _nz.inputs['Distortion'].default_value=1.5; _bp=nt.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value=.6; _bp.inputs['Distance'].default_value=.004
nt.links.new(_tc.outputs['Object'],_mp.inputs[0]); nt.links.new(_mp.outputs[0],_nz.inputs['Vector']); nt.links.new(_nz.outputs[0],_bp.inputs['Height']); nt.links.new(_bp.outputs[0],b.inputs['Normal']); nt.links.new(_bp.outputs[0],tl.inputs['Normal'])
tp.shape_key_add(name='Basis'); W=[MW@v.co for v in me.vertices]; wav=[]
for k,(kx,az,ax) in enumerate(((3.1,.016,.03),(3.1,.016,.03),(8.5,.006,.014),(8.5,.006,.014))):
    sk=tp.shape_key_add(name=f'w{k}'); sk.slider_min=-2; sk.slider_max=2
    for i,w in enumerate(W):
        m=min(1,min((w.xy-p).length for p in posts)/.55); s=(w.x*.8-w.y); ph=kx*s+(0 if k%2==0 else math.pi/2)
        a=math.sin(ph)*m; tw=(w.z-.9)*8
        sk.data[i].co=me.vertices[i].co+IM@Vector((ax*a*(1+tw*.6),ax*a*(1+tw*.6)*.7,az*a))
    wav.append(sk)
for f in range(0,N+3,2):
    t=f/FPS; g=.55+.45*noise.noise(Vector((t*.55,3.3,0)))*1.6
    for k,sk in enumerate(wav):
        w=(5.2,12.5)[k//2]; sk.value=g*(math.cos(w*t) if k%2==0 else math.sin(w*t)); sk.keyframe_insert('value',frame=f)

def eps(name,dirt):
    """render script"""
    m=mat(name,(.74,.75,.72),.62); nt=m.node_tree; b=nt.nodes['Principled BSDF']; N_=nt.nodes; L=nt.links; tc=N_.new('ShaderNodeTexCoord'); vo=N_.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=260; vo.feature='DISTANCE_TO_EDGE'; L.new(tc.outputs['Object'],vo.inputs['Vector']); bp=N_.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.0009; mr=N_.new('ShaderNodeMapRange'); mr.inputs[2].default_value=.12; L.new(vo.outputs[0],mr.inputs[0]); L.new(mr.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    n1=N_.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=7; n1.inputs['Detail'].default_value=9; n1.inputs['Distortion'].default_value=.8; L.new(tc.outputs['Object'],n1.inputs['Vector']); r_=N_.new('ShaderNodeValToRGB'); r_.color_ramp.elements[0].position=.40; r_.color_ramp.elements[0].color=(*dirt,1); r_.color_ramp.elements[1].position=.58; r_.color_ramp.elements[1].color=(.30,.295,.27,1); L.new(n1.outputs[0],r_.inputs[0]); L.new(r_.outputs[0],b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value=.25; b.inputs['Subsurface Radius'].default_value=(.006,.006,.005); b.inputs['Subsurface Scale'].default_value=1.; return m
foam=eps('FOAM',(.085,.070,.050)); foam2=eps('FOAMLID',(.10,.085,.062))
def fbox(name,loc,size,mt,rz,seed):
    """render script"""
    nx,ny,nz_=[max(4,int(q/.012)) for q in size]; P={}; V=[]; F=[]; sx,sy,szz=[q/2 for q in size]; rr_=.011
    def vid(i,j,k):
        if (i,j,k) not in P:
            q=Vector((-sx+2*sx*i/nx,-sy+2*sy*j/ny,-szz+2*szz*k/nz_)); c=Vector((max(-sx+rr_,min(sx-rr_,q.x)),max(-sy+rr_,min(sy-rr_,q.y)),max(-szz+rr_,min(szz-rr_,q.z)))); d=q-c
            if d.length>1e-6: d.normalize(); q=c+d*rr_
            e=sum(abs(abs(a)-h)<.02 for a,h in zip(q,(sx,sy,szz))); a=nz3(q.x*22+seed,q.y*22,q.z*22); q-=d*(max(0,a-.12)*.030*(e>1)+.0015*abs(nz3(q.x*70,q.y*70+seed,q.z*70))) if d.length>.5 else Vector()
            w=nz3(q.x*9,q.y*9+seed,q.z*9); q*=1-.006*max(0,w); P[i,j,k]=len(V); V.append(q)
        return P[i,j,k]
    for A,B,f_ in((nx,ny,lambda a,b,s_:(a,b,s_*nz_)),(nx,nz_,lambda a,b,s_:(a,s_*ny,b)),(ny,nz_,lambda a,b,s_:(s_*nx,a,b))):
        for s_ in(0,1):
            for a in range(A):
                for b in range(B): F.append(tuple(vid(*f_(x,y,s_)) for x,y in((a,b),(a+1,b),(a+1,b+1),(a,b+1))))
    o=mesh(name,V,F,mt,smooth=True,loc=loc); o.rotation_euler=(0,0,rz); import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
tpm=mat('PACKTAPE',(.42,.30,.14),.18,coat=.8,bump=.5,scale=45)
TEA=Vector((-.40,8.33,.985))
for i,(h,dx,rz) in enumerate(((.35,0,.33),(.35,.012,.25),(.35,-.006,.39))):
    fbox(f'FOAM{i}',(TEA.x+dx,TEA.y-.004*i,.110+.35*i),(.60,.44,.325),foam,rz,i*5.); fbox(f'FOAMLID{i}',(TEA.x+dx,TEA.y-.004*i,.265+.35*i),(.615,.455,.036),foam2,rz,i*5.+2)
    t_=box(f'PTAPE{i}',(TEA.x+dx-.17*math.cos(rz),TEA.y-.004*i-.17*math.sin(rz),.265+.35*i),(.048,.4575,.0368),tpm,.0105,(0,0,rz))
cupm=mat('CUP_CHINA',(.72,.715,.68),.09,coat=.5); tea=mat('TEA水',(.42,.22,.03),.03)
prof=[(.0004,.0012),(.0165,.0012),(.0190,.0),(.0205,.0001),(.0210,.0016),(.0212,.0046),(.0232,.0064),(.0275,.0105),(.0316,.0170),(.0343,.0250),(.0358,.0335),(.0366,.0410),(.0372,.0462),(.0373,.0474),(.0370,.0480),(.0364,.0479),(.0359,.0470),(.0352,.0410),(.0342,.0335),(.0326,.0255),(.0298,.0180),(.0256,.0122),(.0200,.0088),(.0120,.0074),(.0004,.0070)]
TEA=TEA+Vector((0,0,-.002)); cp=lathe('CUP',prof,cupm,TEA,n=128)
for i_,v in enumerate(cp.data.vertices):
    k_,a_=divmod(i_,128); a_*=math.pi/64; d=(a_+2.05+math.pi)%(2*math.pi)-math.pi; w_=max(0,1-(d/.085)**2)*(1 if 11<=k_<=17 else 0); v.co.z-=.0026*w_; r_=1+.0045*math.sin(2*a_+.7)+.0025*math.sin(3*a_); v.co.x*=r_; v.co.y*=r_
lathe('TEA',[(0,.0385),(.0348,.0385)],tea,TEA)
def vapor(name,col,dens,scale,rise,seed,glow=.55):
    m=D.materials.new(name); m.use_nodes=True; n=m.node_tree; Q=n.nodes; L=n.links; Q.clear(); out=Q.new('ShaderNodeOutputMaterial'); mx=Q.new('ShaderNodeMixShader'); tr=Q.new('ShaderNodeBsdfTransparent'); em=Q.new('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); em.inputs[1].default_value=glow
    uv=Q.new('ShaderNodeTexCoord'); mp=Q.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=scale; nz=Q.new('ShaderNodeTexNoise'); nz.noise_dimensions='4D'; nz.inputs['Scale'].default_value=1; nz.inputs['Detail'].default_value=3; nz.inputs['Distortion'].default_value=1.4
    L.new(uv.outputs['UV'],mp.inputs[0]); L.new(mp.outputs[0],nz.inputs['Vector'])
    for f in(0,N+2):
        mp.inputs['Location'].default_value=(seed,-rise*f/FPS,0); mp.inputs['Location'].keyframe_insert('default_value',frame=f); nz.inputs['W'].default_value=seed+f/FPS*.35; nz.inputs['W'].keyframe_insert('default_value',frame=f)
    for fc in T._fc(n):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    r=Q.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.44; r.inputs[2].default_value=.78; L.new(nz.outputs[0],r.inputs[0])
    sx=Q.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'],sx.inputs[0])
    def M(op,a,b=None):
        q=Q.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    e=M('SUBTRACT',1,M('POWER',M('ABSOLUTE',M('SUBTRACT',M('MULTIPLY',sx.outputs[0],2),1)),2)); y=sx.outputs[1]
    top=M('POWER',M('SUBTRACT',1,y),1.3); bot=M('MINIMUM',M('MULTIPLY',y,9),1)
    a=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',e,top),bot),M('MULTIPLY',r.outputs[0],dens)); L.new(a,mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0]); return m
def plume(name,base,w0,w1,h,yaw,m,bend=.05):
    """render script"""
    n=14; V=[];F=[]; d=Vector((math.cos(yaw),math.sin(yaw),0)); e=Vector((-d.y,d.x,0))
    for i in range(n+1):
        u=i/n; w=w0+(w1-w0)*u**.8; c=Vector((0,0,h*u))+e*bend*math.sin(u*4)+d*(bend*.8*math.sin(u*3+1)+.42*u**1.7)
        V+=[c-d*w/2,c+d*w/2]
    for i in range(n):F.append((2*i,2*i+1,2*i+3,2*i+2))
    o=mesh(name,V,F,m,smooth=True,loc=base); uv=o.data.uv_layers.new(name='UV')
    for p in o.data.polygons:
        for li,vi in zip(p.loop_indices,p.vertices): uv.data[li].uv=(vi%2,(vi//2)/n)
    o.visible_shadow=False; o.visible_diffuse=False; return o
yaw=math.atan2(.79,-.6)
for i in range(3): plume(f'STEAM{i}',TEA+Vector((.012*(i-1),.01*(i-1),.040)),.05,.62+.10*i,.40+.05*i,yaw+.35*(i-1),vapor(f'VAP{i}',(1,.97,.92),(.42,.34,.28)[i],(1.3,4.6,1),.50+.1*i,7.7*i+1,.9),.035)

for o in D.objects:
    if o.name.startswith('STEAM'):
        for f_,h_ in((1,False),(sec(3.4),True)): o.hide_render=h_; o.keyframe_insert('hide_render',frame=f_)

TS=D.scenes.new('TXTTMP'); _tm={}
def tmesh(t,f,al,shear):
    k=(t,f,al,shear)
    if k not in _tm:
        c=D.curves.new('TAGTXT','FONT'); c.body=t; c.font=T.font(f); c.size=1; c.align_x=al; c.shear=shear; c.resolution_u=5; c.offset=.017 if f.startswith('Liu') else 0; o=D.objects.new('TAGTXT',c); TS.collection.objects.link(o); vl=TS.view_layers[0]; vl.update(); _tm[k]=(D.meshes.new_from_object(o.evaluated_get(vl.depsgraph)),o.evaluated_get(vl.depsgraph).dimensions.x); D.objects.remove(o); D.curves.remove(c)
    return _tm[k]
def adv(ch,f): return max(.05,tmesh('H'+ch+'H',f,'LEFT',0.)[1]-tmesh('HH',f,'LEFT',0.)[1])
for ch_ in '这么说，你不是卖棺材的。对起有人需要吗？青铜成了凶杀案证物必须扣下':
    for f_ in('NotoSansSC-Regular.otf','NotoSansSC-Bold.otf','NotoSerifSC-Bold.otf','NotoSerifSC-Regular.otf'): T._W[(ch_,f_)]=1.0 if ord(ch_)>=0x2E80 else adv(ch_,f_)
T.speak('Haggerty','这么说，你不是卖棺材的。',"So you're not a casket salesman.",start=sec(.8),dur=69)
T.speak('他','不是。对不起。',"No. I'm sorry.",start=sec(3.5),dur=42)
T.speak('他','有人需要棺材吗？','Did someone need one?',start=sec(5.0),dur=52)
T.narr('青铜棺材成了凶杀案的证物，必须扣下。',sec(8.1),sec(11.6))

HK=Vector((-1.458,7.341,.882)); HT=Vector((-1.458,7.366,.882)); tag=D.objects.new('TAG',None); S.collection.objects.link(tag); tag.location=HT
def tp_(o): o.parent=tag; return o
def tagtex(back=False):
    n=1536; g=np.random.default_rng(8+back); f1=fbm(n,5,20+back,6); f2=fbm(n,60,21,4,3.); f3=fbm(n,300,22,2,.3); yy,xx=np.mgrid[0:n,0:n]/n
    c=np.array([.66,.50,.29],np.float32)*(.80+.42*(f1-.5)[...,None]*1.5+.20*(f2-.5)[...,None]+.16*(f3-.5)[...,None]+.12)
    spec=g.random((n,n))>.9988; c[spec]*=.45
    w=fbm(n,4,31,7); d=(yy*1.05+.16*xx+1.25*(w-.5)+.10*(f2-.5)+.05)
    wet_=1/(1+np.exp((d-.20)*38)); rim_=np.exp(-((d-.225)/.013)**2)*np.clip(f1*2.4-.5,0,1); rim2=np.exp(-((d-.36)/.010)**2)*.35
    c*=(1-.22*wet_-.34*rim_-.3*rim2)[...,None]; c*=np.array([1,.97,.90])**(wet_+rim_)[...,None]
    ed=np.minimum.reduce([xx*.088,(1-xx)*.088,yy*.15,(1-yy)*.15]); e_=np.exp(-ed/.0022)*np.clip((fbm(n,18,40,4)-.30)*3,0,1); c*=(1-.55*e_)[...,None]
    oil=prints(n,n/.10,1,51+back,3); c*=(1-.40*oil)[...,None]; sm1=np.exp(-(((xx-.86)/.13)**2+((yy-.52)/.10)**2))*np.clip(fbm(n,9,44,4)*2-.4,0,1); c*=(1-.42*sm1)[...,None]
    k1=np.exp(-((yy-.255-.10*xx+.012*(fbm(n,8,46,3)-.5))/.0022)**2); k2=np.exp(-((yy-1.05+.30*xx)/.002)**2)*(xx>.6)
    c*=(1-.35*k1-.25*k2)[...,None]; h_=.5+.30*(f2-.5)+.35*(f3-.5)-.45*k1-.35*k2+.25*(f1-.5); return img('TAG_COL%d'%back,np.clip(c,0,1)**(1/2.2),False),img('TAG_H%d'%back,np.clip(h_,0,1)),wet_
IC,IH,_=tagtex()
card=D.materials.new('MANILA'); card.use_nodes=True; nt=card.node_tree; b=nt.nodes['Principled BSDF']; ot=[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0]
uvn=nt.nodes.new('ShaderNodeUVMap'); t1=nt.nodes.new('ShaderNodeTexImage'); t1.image=IC; t2=nt.nodes.new('ShaderNodeTexImage'); t2.image=IH; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.0006; b.inputs['Roughness'].default_value=.78; b.inputs['Sheen Weight'].default_value=.15
tl=nt.nodes.new('ShaderNodeBsdfTranslucent'); ms=nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value=.16
for a_,c_2 in((uvn.outputs[0],t1.inputs[0]),(uvn.outputs[0],t2.inputs[0]),(t1.outputs[0],b.inputs['Base Color']),(t1.outputs[0],tl.inputs[0]),(t2.outputs[0],bp.inputs['Height']),(bp.outputs[0],b.inputs['Normal']),(b.outputs[0],ms.inputs[1]),(tl.outputs[0],ms.inputs[2]),(ms.outputs[0],ot.inputs[0])): nt.links.new(a_,c_2)
TW,TH,TZ=.088,.150,-.040
c_=.016; out=[(-TW/2,-TH),(TW/2,-TH),(TW/2,-c_),(TW/2-c_,0),(-TW/2+c_,0),(-TW/2,-c_)]
def bow(x,z):
    u,v=x/TW,z/TH; q=max(0,(u*.9-v)-.98); return .0045*math.sin((v+1)*2.6)+.0030*(u*2)**2*(1+v)+.0006*nz3(u*5,v*7,2)+.0011*nz3(u*2,v*3,8)-.10*q*q+.0012*math.exp(-((v+.745-.10*u)/.03)**2)
NX,NZ=70,120; V=[];F=[];UV=[]
for j in range(NZ+1):
    z=-TH*j/NZ; hw=TW/2-max(0,c_+z) if -z<c_ else TW/2
    for i in range(NX+1):
        x=-hw+2*hw*i/NX; ex=(1 if i in(0,NX) else 0); ez=(1 if j in(0,NZ) else 0); x2=x+ex*(.00045*nz3(z*900,i,1)+.0005*nz3(z*130,i,4)); z2=z+ez*(.0005*nz3(x*900,j,2)+.0006*nz3(x*120,j,5))
        ck=[(TW/2,-TH,.0040),(-TW/2,-TH,.0026),(TW/2,-c_,.0018),(-TW/2,-c_,.0022),(TW/2-c_,0,.0016),(-TW/2+c_,0,.0020)]; sf=0
        for ax_,az_,rc_ in ck:
            dd=math.hypot(x-ax_,z-az_); g_=math.exp(-(dd/(rc_*1.1))**2); L_=math.hypot(ax_,az_+TH/2); x2-=ax_/L_*g_*rc_*.34; z2-=(az_+TH/2)/L_*g_*rc_*.34; sf+=g_*rc_*.32
        V.append((x2,bow(x,z)+sf+(ex or ez)*.0005*nz3(x*500,z*500,3),TZ+z2)); UV.append((.5-x/TW,1+z/TH))
F=[(j*(NX+1)+i,j*(NX+1)+i+1,(j+1)*(NX+1)+i+1,(j+1)*(NX+1)+i) for j in range(NZ) for i in range(NX)]
o=tp_(mesh('TAGCARD',V,F,card,smooth=True)); ul=o.data.uv_layers.new(name='UVMap')
for p_ in o.data.polygons:
    for li,vi in zip(p_.loop_indices,p_.vertices): ul.data[li].uv=UV[vi]
md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.0006; md.offset=0
def fuzz(name,pts,rad,m,par=None):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rad; cu.bevel_resolution=0; cu.materials.append(m)
    for P in pts:
        sp=cu.splines.new('POLY'); sp.points.add(len(P)-1)
        for q,c in zip(sp.points,P): q.co=(*c,1)
    o=D.objects.new(name,cu); S.collection.objects.link(o); o.parent=par; return o
fz=[]
for k in range(2600):
    e_=rnd.random()
    if e_<.38: x,z,n_=-TW/2,-c_-rnd.random()*(TH-c_),(-1,0)
    elif e_<.76: x,z,n_=TW/2,-c_-rnd.random()*(TH-c_),(1,0)
    else: x,z,n_=rnd.uniform(-TW/2,TW/2),-TH,(0,-1)
    l_=rnd.expovariate(1/.0007)+.0003; l_=min(l_,.0032); a_=rnd.gauss(0,.8); dx=n_[0]*math.cos(a_)-n_[1]*math.sin(a_); dz=n_[0]*math.sin(a_)+n_[1]*math.cos(a_); y=bow(x,z)+rnd.uniform(-.0003,.0003); fz.append([(x-dx*.0003,y,TZ+z-dz*.0003),(x+dx*l_*.6,y+rnd.gauss(0,.25)*l_,TZ+z+dz*l_*.6),(x+dx*l_+rnd.gauss(0,.3)*l_,y+rnd.gauss(0,.5)*l_,TZ+z+dz*l_)])
fuzz('PAPER_FUZZ',fz,.000035,mat('PFUZZ',(.55,.43,.27),.9),tag)
V=[];F=[]
for sd in(0,1,2):
    n_=420; b0=len(V)
    for k in range(n_+1):
        q=k/n_; w_=.0004+.0016*max(0,nz3(q*26,sd*9.1,5)+.12)*1.6+.0005*abs(nz3(q*150,sd,8)); jx=.00055*nz3(q*230,sd*3,6)
        if sd<2: sg_=(-1,1)[sd]; z=-c_-.002-q*(TH-c_-.005); a_=(sg_*(TW/2-.0004)+jx,z); b_2=(sg_*(TW/2-.0004-w_),z)
        else: x=-TW/2+.004+q*(TW-.009); a_=(x,-TH+.0005+jx); b_2=(x,-TH+.0005+w_)
        for x_,z_ in(a_,b_2): V.append((x_,bow(x_,z_)+.00036,TZ+z_))
    F+=[(b0+2*k,b0+2*k+1,b0+2*k+3,b0+2*k+2) for k in range(n_)]
tp_(mesh('PAPER_CORE',V,F,mat('PFUZZ_CORE',(.66,.55,.38),.95,bump=.6,scale=1800))).visible_shadow=False
ring=lathe('EYELET',[(.0026,.0008),(.0034,.0014),(.0052,.0013),(.0060,.0005),(.0060,-.0005),(.0052,-.0013),(.0034,-.0014),(.0026,-.0008)],mat('EYE',(.62,.20,.10),.6),n=32); ring.rotation_euler=(math.pi/2,0,0); ring.location=(0,bow(0,-.011),TZ-.011); tp_(ring)
hole=lathe('EYEHOLE',[(0,.0016),(.0027,.0016)],mat('HOLE',(.01,.01,.01),.9),n=20); hole.rotation_euler=(-math.pi/2,0,0); hole.location=(0,bow(0,-.011),TZ-.011); tp_(hole)
def tube(name,P,rad,m,par=None):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rad; cu.bevel_resolution=3; sp=cu.splines.new('POLY'); sp.points.add(len(P)-1)
    for q,c in zip(sp.points,P): q.co=(*c,1)
    cu.materials.append(m); o=D.objects.new(name,cu); S.collection.objects.link(o); o.parent=par; return o
cord=mat('CORD',(.36,.29,.20),.95,bump=.4,scale=1500); CF=[]
def rope(name,P,par=None,rad=.00115,tw=1500.):
    """render script"""
    P=[Vector(p) for p in P]; Q_=[];
    for a_,b_ in zip(P[:-1],P[1:]):
        k=max(1,int((b_-a_).length/.0005)); Q_+=[a_.lerp(b_,i/k) for i in range(k)]
    Q_.append(P[-1]); up=Vector((.3,.9,.2)); L_=0; ST=[[],[],[]]; ff=[]
    for i,p in enumerate(Q_):
        d=(Q_[min(i+1,len(Q_)-1)]-Q_[max(0,i-1)]).normalized(); a_=d.cross(up).normalized(); b_=d.cross(a_); L_+=(p-Q_[i-1]).length if i else 0
        for s_ in range(3): th=L_*tw+s_*2.094; ST[s_].append(p+(a_*math.cos(th)+b_*math.sin(th))*rad*.52)
        for _ in range(2):
            if rnd.random()<.75: th=rnd.uniform(0,6.28); n_=a_*math.cos(th)+b_*math.sin(th); l_=min(.0042,rnd.expovariate(1/.0012)); q=p+n_*rad*.8; ff.append([q,q+n_*l_*.6+d*rnd.gauss(0,.5)*l_,q+n_*l_*.8+d*rnd.gauss(0,1.)*l_])
    fuzz(name,ST,rad*.56,cord,par).data.bevel_resolution=2; fuzz(name+'F',ff,.00003,mat('CFUZZ',(.42,.35,.25),.9),par)
def bez(P,n=26): K=[(i,Vector(p)) for i,p in enumerate(P)]; return [_cr(K,i*(len(P)-1)/n) for i in range(n+1)]
from h19 import _cr
rope('CORD_LOOP',[HK+Vector((.0030*math.sin(a),.0202*math.sin(a),.0195*math.cos(a))) for a in[i*math.pi/16 for i in range(33)]])
rope('CORD_LOOP2',[HK+Vector((.0042+.002*math.cos(a),.0208*math.sin(a),.0200*math.cos(a))) for a in[i*math.pi/16 for i in range(33)]])
rope('CORD_A',bez([(.004,-.006,.002),(.0032,-.001,-.010),(.0024,.004,-.026),(.0010,bow(0,-.011)+.0016,TZ-.0085)]),tag); rope('CORD_B',bez([(-.001,-.005,.001),(-.0030,-.002,-.012),(-.0030,.001,-.026),(-.0010,bow(0,-.011)-.0018,TZ-.0085)]),tag)
rope('KNOT',bez([(-.003,.002,-.002),(.001,.0055,.0016),(.0052,.002,-.001),(.002,-.001,-.0045),(-.002,.004,-.005),(.001,.0065,-.001),(.004,.003,.002)],40),tag)
rope('CORD_END',bez([(.003,.004,-.002),(.010,.007,.001),(.017,.009,-.006),(.0195,.008,-.017),(.018,.0085,-.026)]),tag); rope('CORD_END2',bez([(.002,.004,-.003),(.007,.009,-.006),(.0085,.010,-.016),(.0125,.0095,-.022)]),tag)
def inkm(name,col,fade,miss=.35,blotch=.0):
    """render script"""
    m=mat(name,col,.72); nt=m.node_tree; Q=nt.nodes; L=nt.links; b=Q['Principled BSDF']; b.inputs['Specular IOR Level'].default_value=.18; tc=Q.new('ShaderNodeTexCoord')
    def n_(sc,det,a,c_,lo,hi):
        z=Q.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=sc; z.inputs['Detail'].default_value=det; z.inputs['Roughness'].default_value=.65; L.new(tc.outputs['Object'],z.inputs['Vector']); q=Q.new('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'
        for i_,v_ in enumerate((a,c_,lo,hi)): q.inputs[i_+1].default_value=v_
        L.new(z.outputs[0],q.inputs[0]); return q.outputs[0]
    def mul(a,c_): q=Q.new('ShaderNodeMath'); q.operation='MULTIPLY'; L.new(a,q.inputs[0]); L.new(c_,q.inputs[1]); return q.outputs[0]
    L.new(mul(mul(n_(1500,4,.36,.54,1-miss,1.),n_(420,5,.34,.50,1-miss*.8,1.)),n_(75,4,.36,.56,fade*(1-blotch),fade)),b.inputs['Alpha']); return m
PRT=inkm('INK_PRINT',(.030,.026,.024),.80,.6,.45); RED=inkm('INK_RED',(.36,.022,.014),.88,.78,.62); PENB=inkm('INK_PEN',(.010,.013,.050),.92,.42,.18)
def tx(t,x,z,h,m,f='NotoSansSC-Bold.otf',al='LEFT',rot=0.,sx=1.,shear=0.):
    """render script"""
    me_=tmesh(t,f,al,shear)[0].copy()
    cr,sr=math.cos(rot),math.sin(rot)
    for v in me_.vertices:
        X,Z=v.co.x*h*sx,v.co.y*h; X,Z=X*cr-Z*sr,X*sr+Z*cr; X+=x; Z+=z; v.co=(-X,bow(-X,Z)+.00040,TZ+Z)
    me_.materials.clear(); me_.materials.append(m); o=D.objects.new('TAGTXT',me_); S.collection.objects.link(o); o.visible_shadow=False; return tp_(o)
def rule(x0,x1,z,m=PRT,w=.0004): return tp_(mesh('RULE',[(-x0,bow(-x0,z)+.0004,TZ+z-w/2),(-x1,bow(-x1,z)+.0004,TZ+z-w/2),(-x1,bow(-x1,z)+.0004,TZ+z+w/2),(-x0,bow(-x0,z)+.0004,TZ+z+w/2)],[(0,1,2,3)],m))
tx('EVIDENCE',0,-.0385,.0185,RED,al='CENTER',sx=.88); rule(-.038,.038,-.043,RED,.0009)
HF='LiuJianMaoCao-Regular.ttf'
GL={'C':(1.32,[[(1.22,1.55),(1.0,1.9),(.5,1.78),(.1,1.05),(.2,.28),(.65,-.02),(1.22,.28)]]),'a':(1.08,[[(.85,.85),(.5,1.),(.12,.66),(.1,.2),(.38,.0),(.72,.38),(.87,.88),(.82,.3),(.94,.02),(1.16,.16)]]),'s':(.84,[[(.72,.86),(.42,1.),(.18,.76),(.5,.5),(.62,.22),(.35,-.03),(.03,.13)]]),
'k':(.95,[[(.17,2.0),(.12,1.),(.1,-.02)],[(.78,1.02),(.36,.62),(.17,.5),(.46,.3),(.9,-.05)]]),'e':(.90,[[(.1,.46),(.5,.54),(.72,.8),(.45,1.),(.14,.7),(.12,.25),(.42,-.01),(.88,.22)]]),'t':(.74,[[(.36,1.72),(.3,.8),(.3,.2),(.5,.0),(.76,.17)],[(-.02,1.1),(.35,1.15),(.80,1.24)]]),',':(.4,[[(.15,.1),(.2,-.1),(.0,-.45)]]),
'b':(.96,[[(.17,2.),(.12,1.),(.1,.05),(.16,.62),(.5,.95),(.82,.6),(.7,.1),(.35,-.03),(.1,.16)]]),'r':(.70,[[(.1,.97),(.15,.5),(.12,-.01),(.18,.6),(.42,.95),(.72,.86)]]),'o':(.86,[[(.5,.98),(.15,.75),(.08,.3),(.4,-.02),(.75,.3),(.7,.8),(.42,.99),(.55,.86),(.92,.92)]]),'n':(.98,[[(.1,.95),(.14,.4),(.12,-.01),(.2,.6),(.5,.97),(.72,.7),(.7,.2),(.84,.0),(1.02,.15)]]),'z':(.86,[[(.08,.9),(.4,.96),(.70,.92),(.4,.45),(.08,.03),(.4,.08),(.86,.02)]]),
'0':(1.08,[[(.6,1.95),(.2,1.5),(.1,.7),(.4,.0),(.85,.5),(.9,1.4),(.6,1.97),(.42,1.82)]]),'1':(.62,[[(.08,1.5),(.40,1.98),(.36,1.),(.32,-.03)]]),'7':(1.02,[[(.05,1.8),(.45,1.88),(.92,1.92),(.62,1.),(.36,-.12)]]),'6':(1.0,[[(.78,1.98),(.4,1.55),(.12,.75),(.3,.05),(.72,.12),(.82,.65),(.5,.98),(.16,.62)]]),'-':(.82,[[(.08,.86),(.66,.93)]]),
'2':(1.08,[[(.1,1.5),(.45,1.95),(.85,1.55),(.5,.7),(.05,.03),(.5,.1),(1.,.0)]]),'3':(.98,[[(.1,1.75),(.5,1.95),(.8,1.55),(.4,1.08),(.85,.7),(.65,.1),(.05,.15)]]),'/':(.92,[[(.84,2.15),(.45,.95),(.05,-.2)]]),'5':(.98,[[(.2,1.85),(.13,1.1),(.55,1.22),(.8,.7),(.5,.05),(.03,.17)],[(.18,1.87),(.5,1.88),(.92,1.96)]]),'A':(1.05,[[(.02,-.02),(.3,1.1),(.52,1.96),(.72,1.),(.97,-.04)],[(.16,.66),(.5,.7),(.92,.78)]]),':':(.38,[[(.15,1.25),(.18,1.18)],[(.13,.36),(.16,.29)]])}
def hand(t,x,z,u,seed,w=.00125,sq=1.,sl=.10,rise=.02,up=.0004):
    """render script"""
    R_=random.Random(seed); cx=0; V=[]; F=[]
    def pt(X,Z): Z+=z+rise*X; X+=x; V.append((-X,bow(-X,Z)+up,TZ+Z))
    for ch in t:
        ad,st=GL[ch]; g=1+R_.uniform(-.13,.15); dy=R_.gauss(0,.055); ls=sl+R_.gauss(0,.05)
        for P in st:
            P=[(a+R_.gauss(0,.022),b+R_.gauss(0,.022)) for a,b in P]; a,b=P[-1],P[-2]; e_=R_.uniform(.10,.30); P=P+[(a[0]+(a[0]-b[0])*e_,a[1]+(a[1]-b[1])*e_)]
            E=[P[0]]+P+[P[-1]]; C_=[]
            for i in range(1,len(E)-2):
                p0,p1,p2,p3=[np.array(q) for q in E[i-1:i+3]]; m_=14
                C_+=[.5*(2*p1+(p2-p0)*q+(2*p0-5*p1+4*p2-p3)*q*q+(3*p1-p0-3*p2+p3)*q**3) for q in[k/m_ for k in range(m_)]]
            C_=np.array(C_+[np.array(P[-1])]); C_=np.stack([(cx+C_[:,0]*g*sq+C_[:,1]*ls)*u,(C_[:,1]*g+dy)*u],1); d=np.gradient(C_,axis=0); sp=np.linalg.norm(d,axis=1)+1e-9; T_=d/sp[:,None]; L_=np.concatenate([[0],np.cumsum(sp[1:])]); tot=L_[-1]
            v_=np.convolve(np.pad(sp,4,'edge'),np.ones(9)/9,'valid'); v_=v_/v_.max(); down=np.clip(-T_[:,1],0,1); wd=w*(.62+.30*down+.32*(1-v_))*(1+.10*np.sin(L_/u*5+seed))*np.array([1+.16*nz3(q*2600,seed) for q in L_]); wd*=1+.55*np.exp(-(L_/(w*.9))**2); tl=max(w*1.5,min(tot*.22,w*5)); wd*=np.clip((tot-L_)/tl,.10,1)**.65; o0=len(V); n_=len(C_)
            for (X,Z),(a,b),q in zip(C_,T_,wd): pt(X-b*q/2,Z+a*q/2); pt(X+b*q/2,Z-a*q/2)
            F+=[(o0+2*k,o0+2*k+1,o0+2*k+3,o0+2*k+2) for k in range(n_-1)]; bl=w*R_.uniform(.62,.82)
            for (X,Z),rr_ in((C_[0],bl),)+(((C_[int(n_*R_.uniform(.4,.7))],w*.55),) if R_.random()<.35 else ()):
                o0=len(V); pt(X,Z)
                for k in range(12): q=k*math.pi/6; pt(X+rr_*math.cos(q)*R_.uniform(.88,1.1),Z+rr_*math.sin(q)*R_.uniform(.88,1.1))
                F+=[(o0,o0+1+k,o0+1+(k+1)%12) for k in range(12)]
        cx+=ad*g*sq*R_.uniform(.95,1.06)
    o=mesh('PENHAND',V,F,PENB); o.visible_shadow=False; return tp_(o)
for lab,z,wr,h in(('ITEM NO.',-.060,'017',.0056),('CASE NO.',-.076,'26-1231',.0045)):
    tx(lab,-.038,z,.0054,PRT,'NotoSansSC-Regular.otf'); rule(-.012,.038,z-.0015); hand(wr,-.009,z,h,int(-z*1e4),.0012)
tx('DESCRIPTION',-.038,-.088,.0054,PRT,'NotoSansSC-Regular.otf')
hand('Casket,',-.036,-.1052,.0064,5,.0014); rule(-.038,.038,-.107); hand('bronze',-.027,-.1246,.0060,9,.0014,sq=.84,rise=.045); rule(-.038,.038,-.126)
tx('DATE',-.038,-.140,.0054,PRT,'NotoSansSC-Regular.otf'); hand('12/31',-.022,-.1403,.0036,3,.0010); hand('3:05A',.011,-.1400,.0036,4,.0010); rule(-.024,.038,-.1415)
tag.rotation_mode='XYZ'
FACE=-.98
for f in range(0,N+3):
    t=(f-1)/FPS; u=max(0,t-1.7)
    a=FACE+.95*math.exp(-u*1.25)*math.cos(u*2.3)+.05*math.sin(t*1.7)*min(1,u)+.02*math.sin(t*4.3)
    tag.rotation_euler=(.10+.03*math.sin(t*2.9),.03*math.sin(t*2.3+1),a); tag.location=HT+Vector((0,.042*abs(math.sin(a))*.62,0)); tag.keyframe_insert('rotation_euler',frame=f); tag.keyframe_insert('location',frame=f)

_b4=set(D.objects)
def nodes(name):
    m=D.materials.new(name); m.use_nodes=True; return m,m.node_tree,m.node_tree.nodes,m.node_tree.links
m,nt,Nd,L=nodes('黑羊毛');b=Nd['Principled BSDF'];b.inputs['Base Color'].default_value=(.011,.0105,.012,1);b.inputs['Roughness'].default_value=.95;b.inputs['Sheen Weight'].default_value=.65;b.inputs['Sheen Roughness'].default_value=.45;b.inputs['Sheen Tint'].default_value=(.55,.57,.62,1)
tc=Nd.new('ShaderNodeTexCoord');wv=Nd.new('ShaderNodeTexWave');wv.bands_direction='DIAGONAL';wv.inputs['Scale'].default_value=260;wv.inputs['Distortion'].default_value=2.5;wv.inputs['Detail'].default_value=3;no=Nd.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=420;no.inputs['Detail'].default_value=6;ad=Nd.new('ShaderNodeMath');L.new(tc.outputs['Object'],wv.inputs['Vector']);L.new(tc.outputs['Object'],no.inputs['Vector']);L.new(wv.outputs['Fac'],ad.inputs[0]);L.new(no.outputs[0],ad.inputs[1]);bp=Nd.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0012;L.new(ad.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);WOOL=m
SILK=mat('衬里缎子',(.10,.012,.022),.28,coat=.3);HORN=mat('牛角扣',(.022,.013,.009),.22,coat=.6,bump=.1,scale=120);THR=mat('扣线',(.02,.02,.022),.8)
def side(u,v):
    y=5.66+1.62*u;s=v*1.17;xe=1.292
    if s<.60: x=xe-.60+s;z=.878+.006*nz3(x*7,y*6,1)+.010*sm(.42,.60,s)*(1-sm(.56,.62,s));dn=0.
    else:
        t=s-.60;r=.03;a=min(math.pi/2,t/r);x=xe+r*math.sin(a);z=.878-r*(1-math.cos(a))-max(0,t-r*math.pi/2);dn=max(0,t-.03)
    w=dn/.5;fo=.030*w*math.sin(y*17+1.6*nz3(y*3,.3,4)+.7*w)+.016*w*math.sin(y*37+2+1.3*w)+.020*nz3(y*5,dn*5,7)*min(1,w*2)
    x+=fo+.020*w+(.004 if dn else 0);z+=(.022*nz3(y*4,2.2)+.012*math.sin(y*17+.5))*w;return Vector((x,y+.012*w*math.cos(y*17),z))
def over(u,v):
    pth=[(6.86,.892),(7.10,.892),(7.27,.905),(7.36,.965),(7.415,1.022),(7.447,1.032),(7.478,1.015),(7.49,.96),(7.492,.80),(7.486,.62),(7.482,.50)]
    i=v*(len(pth)-1);from h19 import _cr
    q=_cr([(k,Vector((p[0],p[1],0))) for k,p in enumerate(pth)],i);x=.875+.44*u;w=max(0,(1.0-q.y)/.5) if i>5 else 0
    fo=w*(.022*math.sin(x*31+.8)+.010*math.sin(x*67)+.018*nz3(x*6,q.y*5,3));x+=.03*w*(u-.4)+.012*nz3(q.y*6,1.1)*w
    return Vector((x,q.x+fo+.012*w,q.y+(.02*math.sin(x*9)*w if i>5 else .008*nz3(x*8,q.x*8,5))))
def cloth(name,fn,nu,nv,th=.0042,mask=None):
    V=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)];F=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    o=mesh(name,V,F,WOOL,smooth=True);o.data.materials.append(SILK);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=max(th,.0042);md.offset=0;bv=o.modifiers.new('边','BEVEL');bv.width=.0015;bv.segments=2;bv.limit_method='ANGLE';bv.angle_limit=1;return o
def nrm(fn,u,v,e=.004):
    a=fn(min(1,u+e),v)-fn(max(0,u-e),v);b=fn(u,min(1,v+e))-fn(u,max(0,v-e));return a.cross(b).normalized()
COAT=[cloth('大衣_身',side,260,150),cloth('大衣_领肩',over,90,130)]
def patch(fn,name,u0,u1,v0,v1,off,nu=60,nv=30,skew=lambda a,b:(a,b),mt=None):
    def f(a,b):
        a,b=skew(a,b);u=u0+(u1-u0)*a;v=v0+(v1-v0)*b;return fn(u,v)+nrm(fn,u,v)*off
    o=cloth(name,f,nu,nv,.0035)
    if mt:o.data.materials[0]=mt
    return o
sg=1 if nrm(side,.5,.8).x>0 else -1;so=1 if nrm(over,.5,.8).y>0 else -1
COAT+=[patch(side,'前襟贴边',.01,.99,.905,.998,sg*.0045,160,14),patch(side,'口袋盖',.40,.52,.66,.79,sg*.006,40,24,lambda a,b:(a+.10*(b-.5),b)),
       patch(over,'驳领',.02,.62,.52,.93,so*.007,50,44,lambda a,b:(a*(1-.72*max(0,b-.35)/.65)*(1 if not .30<b<.36 else .86),b))]
def stitch(fn,pts,off,sgn):
    V=[];F=[]
    for (u,v),(u2,v2) in pts:
        a=fn(u,v)+nrm(fn,u,v)*off*sgn;c=fn(u2,v2)+nrm(fn,u2,v2)*off*sgn;d=(c-a).normalized();n=nrm(fn,u,v)*sgn;s=d.cross(n)*.0005;b=len(V);V+=[a-s,a+s,(a+c)/2+n*.0006+s,(a+c)/2+n*.0006-s,c+s,c-s];F+=[(b,b+1,b+2,b+3),(b+3,b+2,b+4,b+5)]
    return mesh('车线',V,F,THR)
stitch(side,[((.012+k*.0032,.914),(.0142+k*.0032,.914)) for k in range(300)],.0078,sg)
for k in range(5):
    u=.13+.185*k;p=side(u,.952);n=nrm(side,u,.952)*sg;q=n.to_track_quat('Z','Y')
    o=lathe('扣子',[(0,.0012),(.0075,.0012),(.0095,.0032),(.0118,.0036),(.0130,.0024),(.0131,.0008),(.012,-.0008),(0,-.0008)],HORN,n=40);o.location=p+n*.0105;o.rotation_mode='QUATERNION';o.rotation_quaternion=q@Euler((.10*rnd.uniform(-1,1),.12*rnd.uniform(-1,1),k)).to_quaternion()
    for a in(0,1):
        t=box('扣线',(0,0,0),(.0065,.0009,.0007),THR,.0003);t.parent=o;t.location=(0,(.0022 if a else -.0022),.0017)
    for a in range(4):
        h=lathe('扣眼',[(0,.0013),(.0010,.0013)],THR,n=12);h.parent=o;h.location=((.0025 if a%2 else -.0025),(.0022 if a//2 else -.0022),.0001)

def sleeve(a,v):
    L_=.50; t=v*L_; w=.082-.020*v; th=.020+.006*math.sin(v*5+1); an=a*2*math.pi; x0=1.345+.02*math.sin(v*2.2); y0=7.06+.035*v
    e=Vector((x0+th*math.sin(an),y0+w*math.cos(an),.862-t)); k=1-sm(0,.16,v); e.x-=.10*k*k; e.z+=.018*k
    fo=.006*math.sin(v*31+math.cos(an)*3)*sm(.05,.3,v)*(1-sm(.80,.95,v)); e.x+=fo+.004*nz3(v*9,an,3); e.y+=.007*nz3(v*7,2.2,an); return e
NU,NV=72,110; SLV=mesh('大衣_袖',[sleeve(i/NU,j/NV) for j in range(NV+1) for i in range(NU)],[(j*NU+i,j*NU+(i+1)%NU,(j+1)*NU+(i+1)%NU,(j+1)*NU+i) for j in range(NV) for i in range(NU)],WOOL,smooth=True); SLV.data.materials.append(SILK)
md=SLV.modifiers.new('厚','SOLIDIFY'); md.thickness=.0038; md.offset=-1; md.material_offset=1; SPV=Vector((1.30,7.06,.875))
SL=D.objects.new('袖_轴',None); S.collection.objects.link(SL); SL.location=SPV; SLV.parent=SL; SLV.location=-SPV

def snrm(a,v): e=.004; q=(sleeve(a+e,v)-sleeve(a-e,v)).cross(sleeve(a,min(1,v+e))-sleeve(a,max(0,v-e))).normalized(); m_=(sleeve(a,v)-sleeve(a+.5,v)); return q if q.dot(m_)>0 else -q
def lp(P): return [p-SPV for p in P]
hem=[(sleeve(k/90,.990)+snrm(k/90,.985)*.0012) for k in range(91)]; fuzz('CUFF_EDGE',[lp(hem)],.0024,WOOL,SL).data.bevel_resolution=3
for v_ in(.905,.915):
    st_=[]
    for k in range(120):
        a0=k/120; st_.append(lp([sleeve(a0,v_)+snrm(a0,v_)*.0006,sleeve(a0+.0028,v_)+snrm(a0+.0028,v_)*.0011,sleeve(a0+.0056,v_)+snrm(a0+.0056,v_)*.0006]))
    fuzz('CUFF_STITCH',st_,.00028,THR,SL)
for k in range(3):
    a_,v_=.10,.80+.050*k; p=sleeve(a_,v_); n=snrm(a_,v_); o=lathe('袖扣',[(0,.0012),(.0052,.0012),(.0066,.0024),(.0080,.0028),(.0088,.0018),(.0087,-.0004),(0,-.0008)],HORN,n=36); o.parent=SL; off=.0042+(.0035 if k==2 else 0); o.location=p-SPV+n*off-(Vector((0,0,.004)) if k==2 else Vector()); o.rotation_mode='QUATERNION'; o.rotation_quaternion=n.to_track_quat('Z','Y')@Euler((.5 if k==2 else .08,.1*k-.1,k*1.1)).to_quaternion()
    for g_ in range(4):
        h=lathe('袖扣眼',[(0,.0015),(.0009,.0015)],THR,n=10); h.parent=o; h.location=((.0018 if g_%2 else -.0018),(.0018 if g_//2 else -.0018),.0001)
    fuzz('袖扣线',[lp([p+n*.0005,p+n*off*.6+Vector((0,.0006,-.0012*(k==2)))]) ],.0007,THR,SL)
p=sleeve(.13,.985); fuzz('线头',[lp([p,p+Vector((.004,.003,-.006)),p+Vector((.003,.009,-.015)),p+Vector((.006,.008,-.024)),p+Vector((.004,.012,-.029))])],.00022,THR,SL)
ff=[]; fl=[]
for k in range(5200):
    a_=rnd.random(); v_=1-.62*rnd.random()**1.6; p=sleeve(a_,v_); n=snrm(a_,v_); q=n+Vector([rnd.gauss(0,.7) for _ in range(3)]); l_=min(.005,rnd.expovariate(1/.0014)+.0005); p=p+n*.0012; ff.append(lp([p,p+q*l_*.5,p+q*l_*.8+Vector([rnd.gauss(0,.5) for _ in range(3)])*l_]))
fuzz('袖毛',ff,.000028,mat('SLFUZZ',(.045,.045,.05),.7),SL)
for k in range(46):
    a_,v_=rnd.uniform(-.25,.30),rnd.uniform(.35,.97); p=sleeve(a_%1,v_)+snrm(a_%1,v_)*.002; d=Vector([rnd.gauss(0,1) for _ in range(3)])*.0022; fl.append(lp([p-d,p+d*.3+Vector((0,0,.0006)),p+d+Vector((0,.001,.001))]))
fuzz('白绒',fl,.00006,mat('LINT',(.55,.54,.52),.9),SL)
scl=mat('SCALE_SL',(.62,.66,.70),.16,.75,coat=1.); V=[];F=[]
for k in range(9):
    a_,v_=rnd.uniform(-.15,.25)%1,rnd.uniform(.45,.98); p=sleeve(a_,v_)-SPV; n=snrm(a_,v_); u=n.orthogonal().normalized(); w=n.cross(u); r0=rnd.uniform(.0018,.0034); b0=len(V); V.append(p+n*.0024); V+=[p+n*(.0016+.0006*math.cos(3*q))+(u*math.cos(q)+w*math.sin(q))*r0*(1+.08*math.sin(q*5)) for q in[i*math.pi/6 for i in range(12)]]; F+=[(b0,b0+1+i,b0+1+(i+1)%12) for i in range(12)]
mesh('SLV_SCALES',V,F,scl,smooth=True).parent=SL
for f in range(0,N+3,3):
    t=f/FPS; SL.rotation_euler=(.018*math.sin(t*1.9)+.010*nz3(t*.8,5),.016*math.sin(t*1.4+1)-.004,0); SL.keyframe_insert('rotation_euler',frame=f)
COAT=[o for o in D.objects if o not in _b4]
light('COAT_RIM','AREA',(3.0,6.0,1.9),24,(.86,.93,1),.5,at=(1.3,6.8,.6)); light('COAT_WARM','AREA',(-.4,9.0,1.9),9,(1,.82,.6),.3,at=(1.1,7.4,.8))
wood=mat('WEDGE',(.46,.27,.11),.8,bump=.6,scale=55)
for i,(x,y,sg_) in enumerate(((.61,7.262,1),(1.19,7.262,1),(1.19,5.29,-1),(.61,5.29,-1))):
    q=[(-.028,-.006,0),(.028,-.006,0),(.028,.125,0),(-.028,.125,0),(-.028,-.006,.062),(.028,-.006,.062),(.028,.120,.006),(-.028,.120,.006)]
    o=mesh(f'WEDGE{i}',[(a,b*sg_,c) for a,b,c in q],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,4,7,3)],wood,bevel=.002,loc=(x,y,.001)); o.rotation_euler=(0,0,(.12,-.2,.1,-.05)[i])

for m_,sc_,ds_,dk_ in(('黑羊毛',95,.0016,1.),('旧白大褂',150,.0009,.45)):
    nt=D.materials[m_].node_tree; b=[x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'][0]; tc=nt.nodes.new('ShaderNodeTexCoord'); w1=nt.nodes.new('ShaderNodeTexWave'); w1.bands_direction='DIAGONAL'; w1.inputs['Scale'].default_value=sc_; w1.inputs['Distortion'].default_value=1.6; w1.inputs['Detail Scale'].default_value=.6
    cr_=nt.nodes.new('ShaderNodeTexNoise'); cr_.inputs['Scale'].default_value=11; cr_.inputs['Detail'].default_value=4; cr_.inputs['Distortion'].default_value=1.2; bA=nt.nodes.new('ShaderNodeBump'); bA.inputs['Strength'].default_value=.7; bA.inputs['Distance'].default_value=ds_; bB=nt.nodes.new('ShaderNodeBump'); bB.inputs['Strength'].default_value=.8; bB.inputs['Distance'].default_value=.018
    for q in(w1,cr_): nt.links.new(tc.outputs['Object'],q.inputs['Vector'])
    nt.links.new(cr_.outputs[0],bB.inputs['Height']); nt.links.new(w1.outputs[1],bA.inputs['Height']); nt.links.new(bB.outputs[0],bA.inputs['Normal'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket,bB.inputs['Normal'])
    nt.links.new(bA.outputs[0],b.inputs['Normal'])
    if dk_<1:
        hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=dk_; c_=b.inputs['Base Color']
        if c_.links: nt.links.new(c_.links[0].from_socket,hs.inputs['Color'])
        else: hs.inputs['Color'].default_value=c_.default_value
        nt.links.new(hs.outputs[0],c_)
D.objects['鱼箱_佟瑶坐'].hide_render=True

HB=Vector((-.40,6.94,.0)); HR=-.38; fbox('HK_BOX0',(HB.x-.02,HB.y-.01,.150),(.60,.42,.295),foam,HR+.09,17.); fbox('HK_BOX',(HB.x,HB.y,.485),(.60,.42,.36),foam,HR,31.); hx=Vector((math.cos(HR),math.sin(HR),0)); hy=Vector((-math.sin(HR),math.cos(HR),0)); HE=HB+hy*.2115+Vector((0,0,.6665))
nu,nv=130,120; V=[];F=[]
for i in range(nu):
    for j in range(nv):
        u=-.115+.300*i/(nu-1); v=-.135+.270*j/(nv-1); u+=.35*v*(.5+.5*i/nu)+.008*nz3(v*30,i*.02,3); hang=max(0,u); g_=1-.38*sm(0,.16,hang)
        x=v*g_+.010*nz3(u*18,v*8,5); fo_=(.0115*math.sin(v*78+2.2*nz3(u*9,v*9,1)+u*7)+.006*nz3(v*60,u*22,7))*(.35+.65*sm(0,.07,hang))+.0045*(1-abs(nz3(u*42,v*42,9))*2.4)
        rr_=.010; a_=min(1.,max(0,u)/(rr_*math.pi/2))*math.pi/2
        if u<=0: y=u; z=.0025+max(0,fo_)*.9
        else: d_=max(0,u-rr_*math.pi/2); y=rr_*math.sin(a_)+.004+max(-.0005,fo_*math.sin(a_))+.012*sm(.05,.2,d_)*0; z=-rr_*(1-math.cos(a_))-d_+.0025+max(0,fo_)*math.cos(a_)
        p_=HE+hx*(x+.10)+hy*y+Vector((0,0,z)); V.append(p_)
F=[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)]
hkm=D.materials.new('HANKIE_LINEN'); hkm.use_nodes=True; nt=hkm.node_tree; Q=nt.nodes; L=nt.links; b=Q['Principled BSDF']; b.inputs['Sheen Weight'].default_value=.1; b.inputs['Subsurface Weight'].default_value=.15; b.inputs['Subsurface Scale'].default_value=.004
tc=Q.new('ShaderNodeTexCoord'); z1=Q.new('ShaderNodeTexNoise'); z1.inputs['Scale'].default_value=13; z1.inputs['Detail'].default_value=5; L.new(tc.outputs['Object'],z1.inputs['Vector']); r1=Q.new('ShaderNodeValToRGB'); r1.color_ramp.elements[0].position=.44; r1.color_ramp.elements[0].color=(.27,.27,.255,1); r1.color_ramp.elements[1].position=.57; r1.color_ramp.elements[1].color=(.62,.62,.60,1); L.new(z1.outputs[0],r1.inputs[0]); L.new(r1.outputs[0],b.inputs['Base Color'])
r2=Q.new('ShaderNodeMapRange'); r2.inputs[1].default_value=.44; r2.inputs[2].default_value=.57; r2.inputs[3].default_value=.28; r2.inputs[4].default_value=.75; L.new(z1.outputs[0],r2.inputs[0]); L.new(r2.outputs[0],b.inputs['Roughness']); z2=Q.new('ShaderNodeTexNoise'); z2.inputs['Scale'].default_value=900; L.new(tc.outputs['Object'],z2.inputs['Vector']); bp=Q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.4; bp.inputs['Distance'].default_value=.0006; L.new(z2.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
o=mesh('HANKIE',V,F,hkm,smooth=True); q_=o.modifiers.new('s','SOLIDIFY'); q_.thickness=.0009
_e=[V[i*nv+j] for i,j in [(i,1) for i in range(nu)]+[(nu-2,j) for j in range(nv)]]; fuzz('HANKIE_HEM',[_e],.0011,hkm)
tag2=D.objects.new('TAG2',None); S.collection.objects.link(tag2); lo_=min(V,key=lambda q:q.z); tag2.location=lo_+hy*.020+Vector((0,0,.030)); tag2.scale=(.62,)*3; tag2.rotation_euler=(.05,.06,HR-.20)
for q in list(tag.children):
    if q.name.split('.')[0] in('TAGCARD','PAPER_CORE','EYELET','EYEHOLE','TAGTXT','RULE') or q.name in('PENHAND.001','PENHAND.004','PENHAND.005'): c_=q.copy(); S.collection.objects.link(c_); c_.parent=tag2; c_.animation_data_clear()
hand('016',-.009,-.060,.0056,61,.0012).parent=tag2
_k=tag2.location; _h=_k+Vector((0,0,-.030*.62-.011)); tube('HANKIE_CORD',[lo_+Vector((0,0,.012)),lo_+hy*.006+Vector((0,0,.006)),_k+Vector((.002,0,.0)),_k+Vector((.001,0,-.020)),_h+Vector((0,.0,-.010))],.0006,cord)
KN=light('HANKIE_KEY','SPOT',(-1.35,8.5,2.0),9,(.88,.95,1),.03,at=HE); KN.data.spot_size=math.radians(16); KN.data.spot_blend=.8

_o=D.objects['鱼箱_Richie坐']; PH=Vector((1.30,7.90,max((_o.matrix_world@Vector(c)).z for c in _o.bound_box)+.0303));
PX,PY=-.139,-.005; LIDZ=-.4
PR=2.33; TILT=math.radians(14); UD=Vector((-math.sin(PR),math.cos(PR),0)); VD=Vector((math.cos(PR),math.sin(PR),0)); RG=lambda x,y:(lambda q:(q.dot(UD),q.dot(VD)))(Vector((x-PX,y-PY,0))); in_rag=lambda x,y:(lambda a,b:-.02<a<.16 and abs(b)<.11)(*RG(x,y))

wet=D.materials.new('WETLID'); wet.use_nodes=True; n=wet.node_tree; Q=n.nodes; L=n.links; b=Q['Principled BSDF']
b.inputs['Base Color'].default_value=(.040,.046,.048,1); b.inputs['Coat Weight'].default_value=1; b.inputs['Coat Roughness'].default_value=.015
tc=Q.new('ShaderNodeTexCoord'); nz=Q.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=5; L.new(tc.outputs['Object'],nz.inputs['Vector'])
rr=Q.new('ShaderNodeMapRange'); rr.inputs[1].default_value=.42; rr.inputs[2].default_value=.60; rr.inputs[3].default_value=.03; rr.inputs[4].default_value=.42; L.new(nz.outputs[0],rr.inputs[0]); L.new(rr.outputs[0],b.inputs['Roughness'])
b1=Q.new('ShaderNodeBump'); b1.inputs['Strength'].default_value=.18; b1.inputs['Distance'].default_value=.004; L.new(nz.outputs[0],b1.inputs['Height'])
L.new(b1.outputs[0],b.inputs['Normal']); L.new(b1.outputs[0],b.inputs['Coat Normal'])
rig=D.objects.new('LID_RIG',None); S.collection.objects.link(rig); rig.location=PH; rig.rotation_euler=(0,0,LIDZ)
box('WETTOP',(0,0,-.015),(.66,.42,.030),wet,.006).parent=rig

dr=wtr.copy(); dr.name='DROP水'
for x in dr.node_tree.nodes:
    if x.type=='BSDF_TRANSPARENT': x.inputs[0].default_value=(.93,.95,.96,1)
V=[];F=[]
for i in range(260):
    x,y,a=rnd.uniform(-.32,.32),rnd.uniform(-.20,.20),rnd.uniform(.0008,.0036)*(1 if rnd.random()<.85 else 1.6)
    if (abs(x-PX)<.055 and abs(y-PY)<.075) or in_rag(x,y): continue
    o0=len(V); V.append((x,y,a*.62))
    for j in range(1,5):
        for k in range(10): th=j/4*math.pi/2; V.append((x+a*math.sin(th)*math.cos(k*.6283),y+a*math.sin(th)*math.sin(k*.6283),a*.62*math.cos(th)))
    F+=[(o0,o0+1+k,o0+1+(k+1)%10) for k in range(10)]+[(o0+1+(j-1)*10+k,o0+1+j*10+k,o0+1+j*10+(k+1)%10,o0+1+(j-1)*10+(k+1)%10) for j in range(1,4) for k in range(10)]
mesh('DROPS',V,F,dr,smooth=True,loc=(0,0,.0002)).parent=rig

V=[];F=[]
for i in range(150):
    g_=rnd.random(); cx,cy=(rnd.gauss(.17,.045),rnd.gauss(-.09,.04)) if g_<.5 else (rnd.gauss(-.27,.03),rnd.gauss(.10,.05)) if g_<.75 else (rnd.uniform(-.31,.31),rnd.uniform(-.19,.19))
    if abs(cx)>.315 or abs(cy)>.195 or (abs(cx-PX)<.06 and abs(cy-PY)<.09) or in_rag(cx,cy): continue
    a=min(.007,rnd.expovariate(1/.0018)+.0007); bm=bmesh.new(); sc=(rnd.uniform(.7,1.6),rnd.uniform(.5,1.1),rnd.uniform(.3,.7))
    for _ in range(9): d=Vector([rnd.gauss(0,1) for _ in range(3)]).normalized(); bm.verts.new((d.x*a*sc[0],d.y*a*sc[1],d.z*a*sc[2]))
    bmesh.ops.convex_hull(bm,input=list(bm.verts)); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); q=Euler([rnd.gauss(0,.35),rnd.gauss(0,.35),rnd.uniform(0,6.3)]).to_matrix(); P_=[q@v.co for v in bm.verts]; lo=min(v.z for v in P_); b0=len(V); ix={v:k for k,v in enumerate(bm.verts)}; V+=[Vector((cx,cy,-.0002))+v-Vector((0,0,lo)) for v in P_]; F+=[tuple(b0+ix[v] for v in f.verts) for f in bm.faces]; bm.free()
mesh('ICE_LID',V,F,icem,bevel=.0003).parent=rig
V=[];F=[]
for k in range(70):
    cx,cy=rnd.uniform(-.31,.31),rnd.uniform(-.19,.19); r0=rnd.uniform(.0016,.0036); ax,ay=rnd.gauss(0,.12),rnd.gauss(0,.12); b0=len(V)
    if (abs(cx-PX)<.045 and abs(cy-PY)<.065) or in_rag(cx,cy): continue
    V.append((cx,cy,.0007)); V+=[(cx+r0*math.cos(q),cy+r0*.86*math.sin(q),.0005+r0*(ax*math.cos(q)+ay*math.sin(q))*.5) for q in[i*math.pi/7 for i in range(14)]]; F+=[(b0,b0+1+i,b0+1+(i+1)%14) for i in range(14)]
scl=mat('SCALE_SL',(.62,.66,.70),.16,.75,coat=1.); mesh('LID_SCALES',V,F,scl,smooth=True).parent=rig
rope('TWINE',bez([(-.34,.07,-.02),(-.325,.065,.0022),(-.27,.095,.0024),(-.215,.075,.0024),(-.225,.045,.0024),(-.265,.050,.0046),(-.235,.105,.0024),(-.18,.125,.0024),(-.115,.115,.0024)],60),rig,rad=.0022,tw=900.)

nu,nv=120,150; V=[];F=[]
from mathutils import noise as _nz
for i in range(nu):
    for j in range(nv):
        u=-.004+.142*i/(nu-1); v=-.098+.196*j/(nv-1); e_=_nz.noise(Vector((u*30,v*30,2)))*.007; u2=u+e_*(i/nu); v2=v+_nz.noise(Vector((u*28,v*28,9)))*.009
        w=v2+.35*u2+.012*_nz.noise(Vector((u*22,v*22,4))); rd=max((1-abs(math.sin(w*44+1.3*math.sin(u2*31))))**2.2,.8*(1-abs(math.sin((u2*.8-v2*.45)*52+1.7*_nz.noise(Vector((u*20,v*20,1))))))**2.6); cr_=.5+.5*_nz.noise(Vector((u*45,v*45,7)))
        md=math.exp(-((u-.088)/.036)**2-((v-.006)/.062)**2); ed=min(1,min(i,nu-1-i)/10,min(j,nv-1-j)/12); bd=min(i,nu-1-i)*.142/119; bd=min(bd,min(j,nv-1-j)*.196/149); h=.0012+ed**.8*(.0022+.0125*rd*(.35+.65*cr_)+.024*md)+.0016*math.exp(-((bd-.0045)/.0032)**2)
        cl=(u+.0465)*math.tan(TILT)-.0002; k=max(0,min(1,(.036-abs(v))/.012))*max(0,min(1,(.060-u)/.012)); k=k*k*(3-2*k)
        h=h*(1-k)+min(max(.0012,cl),max(h,cl if u>.012 else .0012))*k
        p_=Vector((PX,PY,0))+UD*u2+VD*v2; V.append((p_.x,p_.y,h))
F=[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)]
rag=D.materials.new('RAG_LINEN'); rag.use_nodes=True; n=rag.node_tree; Q=n.nodes; L=n.links; b=Q['Principled BSDF']; b.inputs['Roughness'].default_value=.78; b.inputs['Sheen Weight'].default_value=.25
tc=Q.new('ShaderNodeTexCoord'); nz=Q.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=26; nz.inputs['Detail'].default_value=8; L.new(tc.outputs['Object'],nz.inputs['Vector']); rp=Q.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.36; rp.color_ramp.elements[0].color=(.075,.062,.050,1); rp.color_ramp.elements[1].position=.62; rp.color_ramp.elements[1].color=(.33,.31,.28,1); L.new(nz.outputs[0],rp.inputs[0]); L.new(rp.outputs[0],b.inputs['Base Color'])
wa=[]
for ax_ in('X','Y'):
    w_=Q.new('ShaderNodeTexWave'); w_.bands_direction=ax_; w_.inputs['Scale'].default_value=190; w_.inputs['Distortion'].default_value=1.2; w_.inputs['Detail Scale'].default_value=.4; L.new(tc.outputs['Object'],w_.inputs['Vector']); wa.append(w_)
mxx=Q.new('ShaderNodeMath'); mxx.operation='MAXIMUM'; L.new(wa[0].outputs[1],mxx.inputs[0]); L.new(wa[1].outputs[1],mxx.inputs[1]); bp=Q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.0009; L.new(mxx.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
_P=lambda i,j:Vector(V[i*nv+j]); stt=[]; thr=[]
for run in([(i,3) for i in range(4,nu-4)],[(i,nv-4) for i in range(4,nu-4)],[(nu-5,j) for j in range(4,nv-4)],[(4,j) for j in range(4,nv-4)]):
    for k in range(0,len(run)-3,4): a_,b_=_P(*run[k]),_P(*run[k+2]); stt.append([a_+Vector((0,0,.0002)),(a_+b_)/2+Vector((0,0,.0007)),b_+Vector((0,0,.0002))])
for k in range(34):
    e_=rnd.choice(('u','v','w')); i,j=(nu-1,rnd.randrange(4,nv-4)) if e_=='u' else (rnd.randrange(10,nu-2),0) if e_=='v' else (rnd.randrange(10,nu-2),nv-1); p_=_P(i,j); d_={'u':UD,'v':-VD,'w':VD}[e_]; a_=math.atan2(d_.y,d_.x)+rnd.gauss(0,.6); L_=rnd.choice((.004,.006,.009,.016,.026)); q=[p_]
    for c_ in range(9): a_+=rnd.gauss(0,.35); q.append(q[-1]+Vector((math.cos(a_)*L_/9,math.sin(a_)*L_/9,0))); q[-1].z=max(.0004,p_.z*(1-(c_+1)/5)+.0006*abs(math.sin(c_*1.3+k)))
    thr.append(q)
rgt=mat('RAG_THREAD',(.30,.28,.24),.85); fuzz('RAG_STITCH',stt,.00032,mat('RAG_STITCHM',(.10,.11,.14),.8),rig); fuzz('RAG_THREADS',thr,.00016,rgt,rig)
wt=Q.new('ShaderNodeTexNoise'); wt.inputs['Scale'].default_value=11; wt.inputs['Detail'].default_value=3; L.new(tc.outputs['Object'],wt.inputs['Vector']); wr=Q.new('ShaderNodeMapRange'); wr.interpolation_type='SMOOTHSTEP'; wr.inputs[1].default_value=.47; wr.inputs[2].default_value=.53; L.new(wt.outputs[0],wr.inputs[0])
hs=Q.new('ShaderNodeMix'); hs.data_type='RGBA'; hs.blend_type='MULTIPLY'; L.new(wr.outputs[0],hs.inputs[0]); L.new(rp.outputs[0],hs.inputs[6]); hs.inputs[7].default_value=(.36,.35,.34,1); L.new(hs.outputs[2],b.inputs['Base Color']); rw=Q.new('ShaderNodeMapRange'); rw.inputs[3].default_value=.82; rw.inputs[4].default_value=.30; L.new(wr.outputs[0],rw.inputs[0]); L.new(rw.outputs[0],b.inputs['Roughness'])
o=mesh('RAG',V,F,rag,smooth=True); o.parent=rig; q_=o.modifiers.new('s','SOLIDIFY'); q_.thickness=.0011; q_.offset=-1

pw=mat('PENCIL_PAINT',(.20,.035,.022),.42,bump=.25,scale=300); pc=mat('PENCIL_WOOD',(.42,.27,.14),.8,bump=.5,scale=400); pl=mat('PENCIL_LEAD',(.03,.03,.035),.45)
pe=D.objects.new('PENCIL',None); S.collection.objects.link(pe); pe.parent=rig; p_=Vector((PX,PY,0))-UD*.022+VD*.052; pe.location=(p_.x,p_.y,.0037); pe.rotation_euler=(0,math.pi/2,PR+1.15)
for nm,pf,mm_,k_ in(('PENCIL_A',[(0,0),(.0034,0),(.0037,.0006),(.0037,.052)],pw,6),('PENCIL_B',[(.0037,.052),(.0012,.0625)],pc,24),('PENCIL_C',[(.0012,.0625),(.0004,.0655),(0,.0657)],pl,16)): lathe(nm,pf,mm_,n=k_).parent=pe
ph=D.objects.new('PHONE',None); S.collection.objects.link(ph); ph.parent=rig
def part(o): o.parent=ph; return o
silver=mat('PH_SILVER',(.33,.35,.38),.34,.70,bump=.025,scale=900); dark=mat('PH_DARK',(.02,.022,.026),.22,coat=.7); gray=mat('PH_GRAY',(.12,.13,.14),.42,bump=.1,scale=200); chrome=mat('PH_CHROME',(.75,.76,.78),.12,1)
def slab(name,w,l,h,z,m,rc=.011,bv=.0032,y0=0,taper=1.):
    """render script"""
    P=[]
    for cx,cy,a0 in((w/2-rc,l/2-rc,0),(-w/2+rc,l/2-rc,90),(-w/2+rc,-l/2+rc,180),(w/2-rc,-l/2+rc,270)):
        for k in range(9): a=math.radians(a0+k*11.25); P.append((cx+rc*math.cos(a),cy+rc*math.sin(a)))
    n=len(P); V=[(x*(taper if y<0 else 1),y+y0,z) for x,y in P]+[(x*(taper if y<0 else 1),y+y0,z+h) for x,y in P]
    o=mesh(name,V,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m); b=o.modifiers.new('b','BEVEL'); b.width=bv; b.segments=5; b.limit_method='ANGLE'; o.data.polygons.foreach_set('use_smooth',[i>1 for i in range(n+2)]); return part(o)

slab('PH_BASE',.049,.093,.0125,.0008,gray); slab('PH_FLIP',.048,.088,.0095,.0138,silver,y0=-.002)
o=lathe('PH_HINGE',[(0,-.0165),(.0062,-.0165),(.0068,-.0155),(.0068,.0155),(.0062,.0165),(0,.0165)],gray); o.rotation_euler=(0,math.pi/2,0); o.location=(0,.0455,.0128); part(o)
o=lathe('PH_ANT',[(0,0),(.0042,0),(.0045,.002),(.0042,.017),(.003,.0195),(0,.0200)],dark,n=24); o.rotation_euler=(-math.pi/2,0,0); o.location=(.0165,.044,.0095); part(o)
slab('PH_WIN',.036,.036,.0006,.0230,dark,rc=.005,bv=.0003,y0=.006); slab('PH_RING',.0385,.0385,.0004,.0229,chrome,rc=.006,bv=.0002,y0=.006)
o=lathe('PH_LENS',[(.0,.0008),(.0026,.0008),(.0030,.0014),(.0040,.0014),(.0044,.0)],chrome); o.location=(0,.0335,.0230); part(o)
for k in range(5): part(box(f'PH_SLOT{k}',(-.006+.003*k,-.029,.0233),(.0012,.007,.0003),dark,.0001))
o=box('PH_KEY',(-.0248,.012,.0075),(.0016,.018,.005),gray,.0006); part(o)

lcd=mat('LCD',(.03,.10,.30),.3,emit=1.); _q=lcd.node_tree; _N=_q.nodes; _l=_q.links; _tc=_N.new('ShaderNodeTexCoord'); _s=_N.new('ShaderNodeSeparateXYZ'); _l.new(_tc.outputs['Object'],_s.inputs[0])
def _m(op,a,b=None,c=None):
    q=_N.new('ShaderNodeMath'); q.operation=op
    for i_,v_ in enumerate((a,b,c)):
        if v_ is None: continue
        if hasattr(v_,'links'): _l.new(v_,q.inputs[i_])
        else: q.inputs[i_].default_value=v_
    return q.outputs[0]
_yy=_m('SUBTRACT',_s.outputs[1],.006); _rr=_m('ADD',_m('POWER',_m('ABSOLUTE',_m('DIVIDE',_s.outputs[0],.0162)),2.6),_m('POWER',_m('ABSOLUTE',_m('DIVIDE',_yy,.0145)),2.6)); _vg=_m('MAXIMUM',_m('SUBTRACT',1.,_m('MULTIPLY',_rr,.72)),.10)
_gd=_m('MAXIMUM',_m('PINGPONG',_s.outputs[0],.00020),_m('PINGPONG',_yy,.00020)); _px=_m('SUBTRACT',1.,_m('MULTIPLY',_m('GREATER_THAN',_gd,.000165),.62))
_cm=_N.new('ShaderNodeCombineColor'); _e=_m('MULTIPLY',_vg,_px)
for i_,(v_,p_) in enumerate(((.045,1.5),(.27,1.15),(1.,1.))): _l.new(_m('MULTIPLY',_m('POWER',_e,p_),v_),_cm.inputs[i_])
_l.new(_cm.outputs[0],_N['Principled BSDF'].inputs['Emission Color'])
lcdk=mat('LCDINK',(.004,.012,.03),.5)
slab('PH_LCD',.030,.0265,.0002,.0236,lcd,rc=.0012,bv=.0001,y0=.006)
def ink(txt,x,y,h,f='NotoSansSC-Bold.otf',al='CENTER'):
    c=D.curves.new('INK','FONT'); c.body=txt; c.font=T.font(f); c.size=h; c.align_x=al; c.materials.append(lcdk); o=D.objects.new('INK',c); S.collection.objects.link(o); o.location=(x,y,.02395); return part(o)
ink('CALLING',0,.0058,.0056); ink('3:14 AM',.0136,.0143,.0034,al='RIGHT')
for k in range(4): part(box(f'SIG{k}',(-.0132+.0016*k,.0152+.0004*k,.0239),(.001,.0012+.0008*k,.0001),lcdk,0))
V=[];F=[]; _R=random.Random(12)
def crack(p,a,n,w):
    q=[Vector(p)]
    for k in range(n): a+=_R.gauss(0,.22); q.append(q[-1]+Vector((math.cos(a),math.sin(a)))*_R.uniform(.0012,.0030))
    o0=len(V)
    for k,c in enumerate(q):
        d=(q[min(k+1,n)]-q[max(k-1,0)]).normalized(); w_=w*(1-k/n*.75)
        if abs(c.x)>.0168: c.x=math.copysign(.0168,c.x)
        V.extend([(c.x-d.y*w_,c.y+d.x*w_,.02412),(c.x+d.y*w_,c.y-d.x*w_,.02412)])
    F.extend([(o0+2*k,o0+2*k+1,o0+2*k+3,o0+2*k+2) for k in range(n)]); return q
_c=crack((.0165,.0205),3.75,13,.00011); crack(_c[4],4.5,7,.00008); crack(_c[2],3.0,6,.00007); part(mesh('PH_CRACK',V,F,mat('PH_CRACKM',(.75,.8,.85),.25,.6)))

DEAD=11.45
def vis(o,f0,f1):
    for f_,h_ in((0,True),(max(1,f0),False),(f1,True)): o.hide_render=h_; o.keyframe_insert('hide_render',frame=f_)
for q in range(3):
    o=ink('.',-.0040+.0040*q,.0012,.0120); o.data.offset=.0002
    for f in range(0,N+3,3): t=(f-1)/FPS; c_=3 if 10.9<=t<11.2 else int(t/.45)%4; o.hide_render=c_<=q; o.keyframe_insert('hide_render',frame=f)
for q in range(8,13): vis(ink(f'0:{q+13:02d}',0,-.0055,.0044),sec(q),sec(q+1))
glow=light('PH_GLOW','AREA',(0,0,0),0,(.45,.74,1),.03); glow.data.shape='RECTANGLE'; glow.data.size=.03; glow.data.size_y=.026; glow.parent=ph; glow.location=(0,.006,.0245); glow.rotation_euler=(math.pi,0,0)
spill=light('PH_SPILL','POINT',(0,0,0),0,(.16,.40,1),.012); spill.parent=ph; spill.location=(0,.010,.046)
ph.location=(PX,PY,.0468*math.sin(TILT)); ph.rotation_euler=(TILT,0,PR)
RING=10.9
for f in range(0,N+3):
    t=(f-1)/FPS; e=(0 if t>=DEAD else (.45 if t>DEAD-.12 else 1.))*(1+.32*math.exp(-max(0,t-RING)/.22)*(1 if t>=RING else 0))
    q_=lcd.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; q_.default_value=2.6*e+.012; q_.keyframe_insert('default_value',frame=f)
    spill.data.energy=.16*e; spill.data.keyframe_insert('energy',frame=f)
D.objects.remove(glow)

PW=Vector((1.172,7.949,PH.z+.034)); TG=HT+Vector((.005,.036,-.115)); TL=Vector((-1.462,7.40,.788))
cam=camera(path=[(0,(-.03,8.47,1.205)),(.8,(-.12,8.36,1.19)),(1.7,(-.46,8.05,1.10)),(2.7,(-.75,7.87,1.015)),(3.95,(-.80,7.85,1.01)),(4.9,(-.44,8.12,1.31)),(5.7,(.10,8.45,1.46)),(6.7,(1.02,8.78,1.43)),(7.6,(1.60,8.88,1.36)),(8.5,(1.74,8.84,1.32)),(9.35,(1.68,8.58,.98)),(10.2,(1.42,8.07,.527)),(12,(1.338,7.995,.451))],
 look=[(0,(-1.10,7.63,.97)),(.8,(-1.32,7.47,.90)),(1.7,(-1.44,7.40,.80)),(2.7,TL),(3.95,TL+Vector((.004,0,.004))),(4.9,(-1.40,7.18,1.06)),(5.7,(-1.36,6.80,1.05)),(6.7,(-.62,6.55,.97)),(7.6,(.02,6.68,.93)),(8.5,(.16,6.74,.92)),(9.3,(.78,7.48,.52)),(10.2,(1.10,7.90,.362)),(11,(1.135,7.930,.386)),(12,(1.150,7.944,.391))],
 lens=[(0,45),(1.7,56),(2.7,72),(3.95,77),(4.9,60),(5.7,50),(6.7,44),(7.6,38),(8.5,39),(9.3,39),(10.2,31),(12,28.5)],hand=.6,seed=1908)
D.scenes.remove(TS)
def dof(cam,focus,depth,frames):
    """render script"""
    c=cam.data; c.dof.aperture_ratio=1.33; FL={(x.data_path,x.array_index):x for x in fcurves(cam)}; LN=[x for x in fcurves(c) if x.data_path=='lens'][0]
    for f in sorted({*range(int(frames[0]),int(frames[1])+1,3),int(frames[1])}):
        L_=Vector([FL['location',i].evaluate(f) for i in range(3)]); q=__import__('mathutils').Quaternion([FL['rotation_quaternion',i].evaluate(f) for i in range(4)])
        k=[x for x in focus if x[0]<=f] or focus[:1]; a=k[-1]; n=[x for x in focus if x[0]>f]; P_=Vector(a[1])
        if n: t=max(0,min(1,(f-a[0])/max(1,n[0][0]-a[0]))); t=t*t*(3-2*t); P_=P_.lerp(Vector(n[0][1]),t)
        z=max(.05,-(q.inverted()@(P_-L_)).z); c.dof.focus_distance=z; c.dof.aperture_fstop=max(1.4,min(22,depth*LN.evaluate(f)**2/(2*.025*z*1000))); c.dof.keyframe_insert('focus_distance',frame=f); c.dof.keyframe_insert('aperture_fstop',frame=f)
for x in list(fcurves(cam.data)):
    if x.data_path.startswith('dof.'): x.keyframe_points.clear()
for o in list(HH.values())+COAT+[o for c in('旗鱼台','叉车','坐的鱼箱_19场') for o in D.collections[c].objects]:
    if o.type in('MESH','CURVES','CURVE') and not o.hide_render:
        for f_,h_ in((1,False),(sec(2.4),True),(sec(4.0),False)): o.hide_render=h_; o.keyframe_insert('hide_render',frame=f_)
look.wear(1.0,skip=('S16_','MANILA','INK_','警戒带','LCD','PH_','CORD','VAP','TABLE_STEEL','CFUZZ','PFUZZ','LINT','SLFUZZ','SCALE_SL','RAG_','HANKIE'))
look.haze(.012,box=((-9,-8,-.1),(6,14,5.5)))
look.lowkey(key=['KEY_TUBE','KEY_TUBE_LID','KEY_HANDLE','KEY_WET','HANKIE_KEY','鱼台暖灯','COAT_RIM','COAT_WARM','PH_SPILL'],fill=.10); D.objects['鱼台暖灯'].data.energy*=.8
dof(cam,focus=[(1,TEA+Vector((0,0,.05))),(sec(.5),TEA+Vector((0,0,.10))),(sec(1.7),TG),(sec(2.6),TG)],depth=.12,frames=(1,sec(2.6)))
dof(cam,focus=[(sec(2.6),TG),(sec(3.95),TG),(sec(4.6),(-1.30,7.33,1.10))],depth=.075,frames=(sec(2.6)+3,sec(4.9)))
dof(cam,focus=[(sec(4.9),(-1.26,7.33,1.10)),(sec(5.9),(-1.22,7.25,1.10)),(sec(7.0),(1.0,7.1,.88)),(sec(8.5),(1.1,7.2,.88))],depth=.26,frames=(sec(4.9)+3,sec(8.5)))
dof(cam,focus=[(sec(8.5),(1.1,7.2,.88)),(sec(9.7),PW),(N,PW)],depth=.15,frames=(sec(8.5)+3,sec(9.7)))
dof(cam,focus=[(sec(9.7),PW),(N,PW)],depth=.07,frames=(sec(9.7)+3,N))
T.finish(cam)
