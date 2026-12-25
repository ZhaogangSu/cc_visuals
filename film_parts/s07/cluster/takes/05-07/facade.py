"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector as V,noise
D=bpy.data
FX,BK=-4.92,-4.72;PY,PZ=3.3,3.5;KY=range(-6,8);KZ=range(-4,5)
yc=lambda k:-1.65+PY*k
def link(o):bpy.context.scene.collection.objects.link(o);return o
def boxes(name,B,mat,bevel=0):
    vs=[];fs=[]
    for a,b in B:
        i=len(vs);vs+=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];fs+=[tuple(i+k for k in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);o=D.objects.new(name,me)
    if bevel:m=o.modifiers.new('b','BEVEL');m.width=bevel;m.segments=2;m.limit_method='ANGLE'
    return o
class N:
    def __init__(s,name,col=(.5,.5,.5),rough=.85):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.nt=s.m.node_tree;s.b=next(x for x in s.nt.nodes if x.type=='BSDF_PRINCIPLED');s.b.inputs['Base Color'].default_value=(*col,1);s.b.inputs['Roughness'].default_value=rough
    def n(s,t,ins={},**kw):
        x=s.nt.nodes.new('ShaderNode'+t)
        for k,v in kw.items():setattr(x,k,v)
        for k,v in ins.items():
            if hasattr(v,'is_output'):s.nt.links.new(v,x.inputs[k])
            else:x.inputs[k].default_value=v
        return x
    def math(s,op,a,b=0.,c=0.,clamp=False):return s.n('Math',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def noise(s,vec,sc,det=6,rough=.55,dist=0.):return s.n('TexNoise',{'Vector':vec,'Scale':sc,'Detail':det,'Roughness':rough,'Distortion':dist}).outputs[0]
    def step(s,x,a,b,c=0.,d=1.):return s.n('MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        x=s.nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type=blend
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'):s.nt.links.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v if i==0 else (*v,1)[:4]
        return x.outputs[2]
    def bump(s,h,dist,strength=1.,normal=None):
        i={'Height':h,'Distance':dist,'Strength':strength}
        if normal is not None:i['Normal']=normal
        return s.n('Bump',i).outputs[0]
    def set(s,**kw):
        for k,v in kw.items():
            k=k.replace('_',' ')
            if hasattr(v,'is_output'):s.nt.links.new(v,s.b.inputs[k])
            else:s.b.inputs[k].default_value=v
        return s.m
def scale(m,vec,sc):return m.n('Mapping',{0:vec,3:sc}).outputs[0]
def m_brick():
    m=N('F07_砖墙_look');P=m.n('NewGeometry').outputs['Position'];s=m.n('SeparateXYZ',{0:P});u=m.math('ADD',s.outputs[0],s.outputs[1]);v=m.n('CombineXYZ',{0:u,1:s.outputs[2]}).outputs[0]
    wob=m.n('VectorMath',{0:v,1:m.n('VectorMath',{0:m.n('TexNoise',{'Vector':P,'Scale':9.}).outputs[1],3:.006},operation='SCALE').outputs[0]},operation='ADD').outputs[0]
    b=m.n('TexBrick',{'Vector':wob,'Color1':(.40,.30,.19,1),'Color2':(.24,.165,.10,1),'Mortar':(.30,.28,.25,1),'Scale':1.,'Brick Width':.215,'Row Height':.0725,'Mortar Size':.006,'Mortar Smooth':.25,'Bias':-.15})
    soot=m.step(m.noise(scale(m,P,(1,2.2,.28)),.9,8,.6,.4),.36,.68,.42,1.05);fine=m.noise(P,60,5)
    c=m.mix(1.,b.outputs[0],m.n('CombineColor',{0:soot,1:soot,2:soot}).outputs[0],'MULTIPLY');c=m.mix(m.step(fine,.62,.8,0,.35),c,(.08,.07,.06))
    h=m.math('MULTIPLY_ADD',b.outputs['Fac'],-1.,m.math('MULTIPLY',fine,.35));return m.set(Base_Color=c,Roughness=m.step(fine,.3,.7,.78,.95),Normal=m.bump(h,.007,.9))
def m_stone(name='F07_石灰石_look',c0=(.23,.21,.18),c1=(.50,.465,.40)):
    m=N(name);P=m.n('NewGeometry').outputs['Position'];big=m.noise(scale(m,P,(1,2.0,.45)),1.4,8,.62,.5);mid=m.noise(P,14,8,.68);fine=m.noise(P,210,5,.7);pit=m.n('TexVoronoi',{'Vector':P,'Scale':95.}).outputs[0]
    pits=m.math('MULTIPLY',m.step(pit,.22,.05),m.step(mid,.46,.62));run=m.step(m.noise(scale(m,P,(3,7,.22)),2.2,5,.6),.54,.74)
    s=m.n('SeparateXYZ',{0:P});joint=m.n('TexBrick',{'Vector':m.n('CombineXYZ',{0:s.outputs[1],1:s.outputs[2]}).outputs[0],'Scale':1.,'Brick Width':1.12,'Row Height':.4375,'Mortar Size':.0028,'Mortar Smooth':.1}).outputs['Fac']
    c=m.mix(m.step(big,.32,.64),c0,c1);c=m.mix(m.math('MULTIPLY',run,.55),c,(.07,.065,.058));c=m.mix(m.math('MULTIPLY',m.step(mid,.5,.72),.3),c,(.15,.135,.11));c=m.mix(m.math('MULTIPLY',pits,.7),c,(.05,.045,.04));c=m.mix(m.math('MULTIPLY',joint,.6),c,(.10,.09,.08))
    h=m.math('ADD',m.math('MULTIPLY',mid,1.),m.math('MULTIPLY_ADD',fine,.35,m.math('MULTIPLY_ADD',pits,-.8,m.math('MULTIPLY',joint,-1.2))));return m.set(Base_Color=c,Roughness=m.step(fine,.3,.7,.7,.95),Normal=m.bump(h,.0035,.8))
def m_snow():
    m=N('F07_雪_台',(.80,.86,.94),.62);P=m.n('NewGeometry').outputs['Position'];a=m.noise(P,38,6,.6);b=m.noise(P,420,3,.7);return m.set(Base_Color=m.mix(m.step(a,.3,.7,0,.35),(.82,.88,.95),(.66,.74,.86)),Normal=m.bump(m.math('MULTIPLY_ADD',b,.25,a),.006,.8),Subsurface_Weight=.25,Subsurface_Radius=(.012,.016,.02),Subsurface_Scale=1.)
def fb(x,y,s):return noise.fractal(V((x,y,s*7.31)),1.,2.1,4)
def drift(name,w,d,h,seed,mat,nx,ny,back=.10,corner=.07,lip=.02):
    """render script"""
    co=[];fs=[];r=random.Random(seed);slump=[(r.uniform(-w*.4,w*.4),r.uniform(.08,.2),r.uniform(.3,.75)) for _ in range(2)]
    for i in range(nx+1):
        y=-w/2+w*i/nx;e=min(1,min(i,nx-i)/nx*w/.02);sl=1-sum(a*math.exp(-((y-c)/b)**2) for c,b,a in slump)*.55
        for j in range(ny+1):
            u=j/ny;cor=math.exp(-(w/2-abs(y))/.13)*corner*(1-u*.7);t=h*(.82+.5*fb(y*2.2,u*.8,seed))+back*math.exp(-u*d/.075)+cor+.006*fb(y*17,u*d*17,seed+3)
            t*=(1-(1-sl)*max(0,u-.35)/.65);edge=math.sqrt(max(0,1-max(0,(u-.72)/.28)**2.4)) if u<1 else 0
            co.append((-d*u-(lip*(.4+1.2*(fb(y*6,3.1,seed)+.4)))*max(0,(u-.6)/.4)**.7,y,(t*edge if j<ny else -.018-.012*fb(y*9,1,seed))*(.35+.65*e)))
    for i in range(nx):
        for j in range(ny):a=i*(ny+1)+j;fs.append((a,a+1,a+ny+2,a+ny+1))
    me=D.meshes.new(name);me.from_pydata(co,[],fs);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(fs));return me
def curtain(n,y0,y1,z0,z1,mat,amp=.03):
    k=int((y1-y0)*70);vs=[];fs=[]
    for i in range(k+1):
        y=y0+(y1-y0)*i/k;x=-4.50+amp*math.sin(i*.95+.8*math.sin(i*.13));vs+=[(x,y,z0),(x*.998,y,z1)]
    me=D.meshes.new(n);me.from_pydata(vs,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(k)]);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*k);return me
def build(seed=507,glass='rm_窗玻璃'):
    r=random.Random(seed);brick,stone,snow=m_brick(),m_stone(),m_snow();spand=m_stone('F07_窗下石_look',(.17,.155,.135),(.38,.35,.30))
    frame=N('F07_窗框_look',(.085,.09,.085),.45).m;dark=N('F07_屋里黑',(.012,.012,.014),.9).m
    y0,y1=yc(KY[0])-PY/2,yc(KY[-1])+PY/2;z0,z1=PZ*KZ[0]-1,PZ*(KZ[-1]+1)

    B=[((FX,yc(k)+1.0,z0),(BK,yc(k+1)-1.0,z1)) for k in range(KY[0]-1,KY[-1]+1)]+[((FX-.13,yc(k)+1.27,z0),(BK,yc(k+1)-1.27,z1)) for k in range(KY[0]-1,KY[-1]+1)]
    B+=[((FX,yc(k)-1.0,PZ*j+2.86),(BK,yc(k)+1.0,PZ*j+3.0)) for k in KY for j in KZ];link(boxes('F07_砖墙',B,brick,.004))
    ST=[];SP=[]
    for j in KZ:
        z=PZ*j;zl=z-.5
        for k in KY:
            y=yc(k);q=(k,j) in((0,0),(1,0))
            ST+=[((FX-.12,y-1.06,z-.10),(-4.60,y+1.06,z-.004)),((FX-.05,y-1.02,z-.15),(BK,y+1.02,z-.10)),
                 ((FX-.045,y-1.02,z+2.66),(BK,y+1.02,z+2.86)),((FX-.085,y-1.05,z+2.86),(BK,y+1.05,z+2.92)),((FX-.10,y-.10,z+2.64),(BK,y+.10,z+2.97)),
                 ((FX-.035,y-1.02,z-.004),(-4.64,y-.9,z+2.66)),((FX-.035,y+.9,z-.004),(-4.64,y+1.02,z+2.66))]
            for s_ in(-1,1):
                for t in(.45,1.32,2.19):ST.append(((FX-.052,y+s_*.96-.075,z+t-.215),(BK,y+s_*.96+.075,z+t+.215)))
            SP.append(((FX+.02,y-1.0,zl),(BK,y+1.0,z-.14)))
            for i in range(11):yy=y-.90+i*.18;SP.append(((FX-.035-.02*(i==5),yy-.055,zl+.05),(FX+.04,yy+.055,z-.19-.0*(i%2))))
        for k in range(KY[0]-1,KY[-1]+1):
            y=yc(k)+PY/2;ST+=[((FX-.17,y-.42,z-.62),(BK,y+.42,z-.50)),((FX-.15,y-.40,z-.70),(BK,y+.40,z-.62))]
        ST+=[((FX-.075,y0,z-.60),(BK,y1,z-.50))]
    link(boxes('F07_石活',ST,stone,.008));link(boxes('F07_窗下板',SP,spand,.008))

    near=link(D.objects.new('F07_我们的窗台雪',drift('F07_我们的窗台雪',1.90,.40,.055,1,snow,420,60)));near.location=(-4.655,yc(0),-.004)
    SD=[drift(f'F07_台雪{i}',1.98,.39,[.06,.085,.05,.075,.07][i],i+2,snow,90,14) for i in range(5)];CP=[drift(f'F07_帽雪{i}',.84,.17,.05,20+i,snow,40,9,.02,.0) for i in range(3)];LN=[drift(f'F07_线雪{i}',2.0,.075,.028,30+i,snow,70,7,.012,.0,.008) for i in range(3)];LT=[drift(f'F07_楣雪{i}',2.08,.085,.03,40+i,snow,70,7,.012,.0,.008) for i in range(3)]
    def inst(me,x,y,z,flip=False):o=link(D.objects.new(me.name,me));o.location=(x,y,z);o.scale=(1,-1 if flip else 1,1);return o
    for j in KZ:
        for k in KY:
            if (k,j)!=(0,0):inst(SD[(k*3+j*5)%5],-4.65,yc(k),PZ*j-.004,(k+j)%2)
            inst(CP[(k+2*j)%3],FX,yc(k)+PY/2,PZ*j-.50,k%2);inst(LN[(k+j)%3],FX,yc(k),PZ*j-.50,j%2);inst(LT[(2*k+j)%3],FX,yc(k),PZ*j+2.92,(k+j)%2)

    WF=boxes('F07_别家框',[((-4.665,a,.06),(-4.595,b,2.66)) for a,b in((-.9,-.84),(.84,.9),(-.042,.042))]+[((-4.663,-.9,a),(-4.597,.9,b)) for a,b in((.0,.15),(2.05,2.11),(2.6,2.66))],frame,.004)
    WG=D.meshes.new('F07_别家玻璃');WG.from_pydata([(-4.63,-.86,.1),(-4.63,.86,.1),(-4.63,.86,2.62),(-4.63,-.86,2.62)],[],[(0,1,2,3)]);WG.materials.append(D.materials[glass])
    WB=D.meshes.new('F07_别家屋');WB.from_pydata([(x,y,z) for x in(-2.6,-4.56) for y,z in((-1.3,-.1),(1.3,-.1),(1.3,2.9),(-1.3,2.9))],[],[(0,1,2,3),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)]);WB.materials.append(N('F07_别家墙',(.30,.28,.26),.9).m)
    CM=[N('F07_帘%d'%i,c,.9) for i,c in enumerate(((.42,.40,.37),(.10,.11,.14),(.22,.15,.11)))];sheer=CM[0];sheer.set(Transmission_Weight=0.);CM=[c.m for c in CM]
    CU=[curtain('F07_帘a',-.88,-.42,.05,2.64,CM[0]),curtain('F07_帘b',.45,.88,.05,2.64,CM[1]),curtain('F07_帘c',-.88,.88,1.35,2.64,CM[0],.006),curtain('F07_帘d',-.88,-.05,.05,2.64,CM[2]),curtain('F07_帘e',-.88,.86,.05,2.64,CM[1]),curtain('F07_帘f',.02,.88,.05,2.64,CM[0])]
    PK={0:(0,1),1:(2,),2:(0,),3:(3,1),4:(),5:(4,),6:(0,5),7:(2,1),8:(3,5)}
    FAINT={(3,1):((.75,.86,1),.050,(0,5)),(-2,-1):((.40,.58,1),.075,(0,)),(2,-2):((1,.80,.58),.016,(3,5)),(-3,2):((.8,.9,.85),.022,(2,)),(5,-1):((.62,.76,1),.05,(4,))}
    for j in KZ:
        for k in KY:
            if j==0 and k in(0,1):continue
            off=V((0,yc(k),PZ*j));w=link(D.objects.new('F07_别家框',WF.data));w.location=off
            for me in(WG,WB):o=link(D.objects.new(me.name,me));o.location=off
            f=FAINT.get((k,j))
            for q in (f[2] if f else PK[r.randrange(9)]):o=link(D.objects.new('F07_帘',CU[q]));o.location=off
            if f:
                d=D.lights.new('F07_微光','POINT');d.color=f[0];d.shadow_soft_size=.12;d.energy=e=f[1]*6;o=link(D.objects.new('F07_微光',d));o.location=off+V((-3.5,.45,1.0));o.visible_camera=False
                if j==-1 and k<0:
                    for fr in range(490,606,4):d.energy=e*r.uniform(.5,1.25);d.keyframe_insert('energy',frame=fr)
    return snow
def snowfall(name,P,rad,fps=30,vz=(.75,1.15),wind=(.05,-.32),seed=3,t0=0.,t1=20.,mat=None,anchor=None):
    """render script"""
    r=np.random.default_rng(seed);P=np.asarray(P,float);n=len(P);rad=np.broadcast_to(np.asarray(rad,float),n);A=np.broadcast_to(np.asarray(anchor if anchor is not None else t1,float),n)
    k=6;a=np.arange(k)*2*np.pi/k;base=np.zeros((n,k+1,3));q=r.uniform(.55,1.2,(n,k));u=r.normal(size=(n,3));u/=np.linalg.norm(u,axis=1)[:,None];h=np.cross(u,r.normal(size=(n,3)));h/=np.linalg.norm(h,axis=1)[:,None];w=np.cross(u,h)
    base[:,1:]=(np.cos(a)[None,:,None]*h[:,None]+np.sin(a)[None,:,None]*w[:,None])*q[:,:,None]+u[:,None]*r.uniform(-.3,.3,(n,k))[:,:,None];base*=rad[:,None,None]
    vel=np.stack([wind[0]+r.normal(0,.05,n),wind[1]+r.normal(0,.10,n),-r.uniform(*vz,n)],1);om=np.array([1.7,2.6])[r.integers(0,2,n)];ph=r.uniform(0,6.28,n);am=r.uniform(.02,.09,n)
    S={};S['d']=vel*(t1-t0);c0=P-vel*(A-t0)[:,None]
    for i,o_ in enumerate((1.7,2.6)):
        m=(om==o_)*am;S[f's{i}']=np.stack([m*np.cos(ph),m*np.sin(ph),0*m],1);S[f'c{i}']=np.stack([m*np.sin(ph),-m*np.cos(ph),0*m],1)
    me=D.meshes.new(name);me.from_pydata((base+c0[:,None]).reshape(-1,3).tolist(),[],[(b,b+1+i,b+1+(i+1)%k) for b in range(0,n*(k+1),k+1) for i in range(k)])
    if mat is None:mm=N('F07_雪片',(.85,.9,1),.75);mm.set(Emission_Color=(.55,.70,1,1),Emission_Strength=.012);mat=mm.m
    me.materials.append(mat);o=link(D.objects.new(name,me));o.visible_shadow=False;o.shape_key_add(name='Basis',from_mix=False);co0=(base+c0[:,None])
    for key,d in S.items():
        kb=o.shape_key_add(name=key,from_mix=False);kb.slider_min,kb.slider_max=-1.01,1.01;kb.data.foreach_set('co',(co0+d[:,None]).reshape(-1).astype('f4'))
        fr=np.arange(int(t0*fps)+1,int(t1*fps)+3,1 if key!='d' else 10**6);t=(fr-1)/fps
        if key=='d':
            for tt,v in((t0,0.),(t1,1.)):kb.value=v;kb.keyframe_insert('value',frame=tt*fps+1)
        else:
            w_=(1.7,2.6)[int(key[1])]
            for f_,tt in zip(fr[::3],t[::3]):kb.value=(math.sin if key[0]=='s' else math.cos)(w_*tt);kb.keyframe_insert('value',frame=int(f_))
    import text3d as T
    act=me.shape_keys.animation_data.action
    for ly in act.layers:
        for st in ly.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    fc.extrapolation='LINEAR' if '"d"' in fc.data_path else 'CONSTANT'
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR' if '"d"' in fc.data_path else 'BEZIER'
    return o
