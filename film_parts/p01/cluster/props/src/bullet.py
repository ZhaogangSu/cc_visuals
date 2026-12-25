"""render script"""
import sys,os;sys.path.insert(0,'/home/user/vrcg/cluster/props/src')
import numpy as np
from bhc_util import *
D=P+'bullet/';R0=.00508;RL=.00497;NG=6;TW=22.
def profile():
    p=[(-.00735,0.),(-.00737,.0012),(-.00748,.0026),(-.00768,.0036)]
    for a in np.linspace(0,np.pi/2,9):p.append((-.0071-.0007*np.cos(a),.00438+.0007*np.sin(a)))
    p+=[(-.0060,R0),(.0008,R0)]
    for t in np.linspace(0,1,42)[1:]:
        s=np.sin(t*np.pi/2);p.append((.0008+.0077*s**1.0,R0*max(0,1-s**2.25)**.56))
    p[-1]=(.0085,0.);return p
PR=profile()
def band(X,T):
    """render script"""
    w=(T+X*TW)/(2*np.pi)*NG;k=np.floor(w);f=w-k-.5;return f*2*np.pi*R0/NG,k%NG
HALF=.00098
def relief(X,R,T,S=None):
    d,k=band(X,T);jit=(np.sin(k*2.4)*.00005);e=smooth(HALF+jit-np.abs(d),-.00005,.00006)
    cut=np.minimum(R,RL);r=R*(1-e)+cut*e
    hit=smooth(R,RL-.00001,RL+.00006)*(X>-.0074)
    r=r+.000022*np.exp(-((np.abs(d)-HALF-jit-.00007)/.00005)**2)*hit;return r
def bake():
    L=Lathe(PR,2048,2048);X,R,T,Pp=L.X,L.R,L.TH,L.P;d,k=band(X,T);edge=HALF+np.sin(k*2.4)*.00005
    hit=smooth(R,RL-.00002,RL+.00003)*(X>-.0074);groove=smooth(edge-np.abs(d),-.00004,.00004)*hit

    q=np.stack([X*260,d*9e4*.55,k*31.7],-1);st=fbm(q,3,4,.6);q2=np.stack([X*90,d*2.2e4,k*13.1+5],-1);st2=fbm(q2,11,3,.6)
    side=np.stack([X*300,(T+X*TW)*R0*6e4,X*0],-1);st3=fbm(side,21,4,.6);bear=smooth(R,.00500,.00507)*(X>-.0072)*(1-groove)
    big=fbm(Pp*420,31,5);mid=fbm(Pp*1700,41,5,.6);fine=fbm(Pp*9000,51,4,.6)
    sc=scratches(L,190,5,.0008,.0050,(.0,1.1),arc=.6);sc2=scratches(L,26,8,.002,.006,(.8,2.2),arc=.3);ding=np.zeros_like(X);r=np.random.default_rng(12)
    for _ in range(46):
        a=r.uniform(0,6.28);x=r.uniform(-.006,.0084);rr=np.interp(x,L.p[12:,0],L.p[12:,1]);c=np.array([x,rr*np.cos(a),rr*np.sin(a)]);w=r.uniform(.00004,.00022);ding=np.maximum(ding,np.exp(-((Pp-c)**2).sum(-1)/w**2)*r.uniform(.3,1)*min(1,w/.00014))
    pit=smooth(fine*.6+mid*.4,.62,.74)

    ax=smooth(X,-.0015,-.0072);lick=fbm(np.stack([X*260,np.cos(T+X*TW)*9,np.sin(T+X*TW)*9],-1),61,5,.62);cor=np.exp(-((np.abs(d)-edge+.00009)/.00008)**2)*hit
    soot=np.clip(smooth(lick+ax*.62,.62,1.02)*(.55+.45*mid*1.6)+(X<-.0070)*(.45+.5*big)+cor*smooth(mid,.38,.62)*(.35+.4*ax),0,1);soot*=1-.75*np.maximum(sc,sc2)

    heat=np.clip(smooth(X+(big-.5)*.0052,-.0002,-.0062)*.85+np.exp(-((np.abs(d)-edge-.00016)/.00020)**2)*hit*.55,0,1)*(1-groove*.55)
    clean=np.array([.90,.565,.36]);bright=np.array([.96,.69,.485]);tar=np.array([.50,.245,.125]);straw=np.array([.72,.40,.16]);violet=np.array([.34,.19,.21])
    tn=smooth(big*.6+mid*.4,.40,.68)*(.34+.66*(1-groove))*(1-.55*bear*smooth(st3,.45,.6))
    mx=lambda a,b,f:a*(1-f[...,None])+b*f[...,None];col=np.broadcast_to(clean,X.shape+(3,));col=mx(col,tar,tn*.72)
    col=mx(col,straw,heat*.55);col=mx(col,violet,smooth(heat*(.6+.8*mid),.45,.95)*.55);pol=np.clip(groove*smooth(st,.40,.66)*.8+np.exp(-((np.abs(d)-edge-.00006)/.00005)**2)*hit*.75+sc*.65+sc2*.7,0,1);col=mx(col,bright,pol*(1-soot*.6))

    col=mx(col,np.array([.20,.10,.06]),pit*.5);col=mx(col,np.array([.030,.024,.021]),soot*.93)
    rough=.17+.13*tn+.16*heat*mid+.10*(1-groove)*smooth(mid,.5,.7)+.07*groove*st+.36*soot+.14*pit;metal=1-.82*smooth(soot,.25,.9)
    h=(2.6e-6*(st-.5)*2+2.6e-6*(st2-.5)*2)*groove+2.2e-6*(st3-.5)*bear+1.4e-6*(fine-.5)+5e-6*(mid-.5)-3.5e-6*sc-9e-6*sc2-2.4e-5*ding-3e-6*pit+3e-6*soot*fine
    save(srgb(col),D+'base.jpg');save(L.normal(h,1.),D+'nor.jpg',95);save(np.stack([soot,rough,metal],-1),D+'rm.jpg',90)
def attr(me,n,a):
    x=me.attributes.new(n,'FLOAT','POINT');x.data.foreach_set('value',np.asarray(a,np.float32))
def airmat(name,ior,strength,tint,glow,scale):
    import bpy
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();a=nn(nt,'ShaderNodeAttribute',attribute_name='fade').outputs['Fac'];tc=nn(nt,'ShaderNodeTexCoord').outputs['Object']
    mp=nn(nt,'ShaderNodeMapping',{0:tc,'Scale':(1,.35,1)});no=nn(nt,'ShaderNodeTexNoise',{'Vector':mp.outputs[0],'Scale':scale,'Detail':5.,'Roughness':.6,'Distortion':.8}).outputs[0]
    bp=nn(nt,'ShaderNodeBump',{'Height':no,'Strength':strength,'Distance':.0012});rf=nn(nt,'ShaderNodeBsdfRefraction',{'Color':(1,1,1,1),'Roughness':0.,'IOR':ior,'Normal':bp.outputs[0]});tr=nn(nt,'ShaderNodeBsdfTransparent')
    mix=nn(nt,'ShaderNodeMixShader',{0:a,1:tr.outputs[0],2:rf.outputs[0]})

    lw=nn(nt,'ShaderNodeLayerWeight',{'Blend':.12});g=nn(nt,'ShaderNodeMath',{0:lw.outputs['Facing'],1:a},operation='MULTIPLY');rp=nn(nt,'ShaderNodeMapRange',{0:no,1:.45,2:.68});g2=nn(nt,'ShaderNodeMath',{0:g.outputs[0],1:rp.outputs[0]},operation='MULTIPLY');g3=nn(nt,'ShaderNodeMath',{0:g2.outputs[0],1:glow},operation='MULTIPLY')
    df=nn(nt,'ShaderNodeBsdfTranslucent',{0:tint});mx=nn(nt,'ShaderNodeMixShader',{0:g3.outputs[0],1:mix.outputs[0],2:df.outputs[0]});o=nn(nt,'ShaderNodeOutputMaterial',{0:mx.outputs[0]});return m
def wake():
    """render script"""
    import bpy
    V=[];F=[];A=[];MI=[];N=128
    def tube(rows,mi,close=False):
        b=len(V);M=len(rows)
        for y,rad,al,wob,sd in rows:
            for k in range(N):
                t=2*np.pi*k/N;c=np.array([np.cos(t)*1.6,y*42,np.sin(t)*1.6]);w=1+wob*(float(fbm(c*1.3,sd,4))-.5)*2;V.append((rad*w*np.cos(t),y,rad*w*np.sin(t)));A.append(al)
        for j in range(M-1):
            for k in range(N):F.append((b+j*N+k,b+j*N+(k+1)%N,b+(j+1)*N+(k+1)%N,b+(j+1)*N+k));MI.append(mi)
    ts=np.linspace(0,1,46)

    f=lambda t,o:(-.0098+.085*t**1.6,(np.sqrt((.0045+.62*.085*t**1.6)**2-.0045**2)+.0002)+o)
    tube([(*f(t,0),.75*(1-t)**1.3,.02*t,71) for t in ts],0);tube([(*f(t,.0011*(1-t)+.0001),.75*(1-t)**1.3,.02*t,71) for t in ts],0)
    g=lambda t,o:(.0078+.060*t**1.4,.0040+.42*.060*t**1.4+o)
    tube([(*g(t,0),.45*(1-t)**1.5*min(1,t*12),.05*t,72) for t in ts],0);tube([(*g(t,.0008*(1-t)),.45*(1-t)**1.5*min(1,t*12),.05*t,72) for t in ts],0)
    ts=np.linspace(0,1,150)
    tube([(.0074+.29*t**1.25,.0036-.0011*np.exp(-((t-.05)/.03)**2)+.0085*t**.75,min(1,t*25)*(1-t)**1.1,.10+.55*t**.6,73) for t in ts],1);tube([(.0080+.24*t**1.25,.0014+.0046*t**.7,.9*min(1,t*25)*(1-t)**1.2,.2+.6*t**.6,79) for t in ts],1)
    me=bpy.data.meshes.new('wake');me.from_pydata(V,[],F);me.materials.append(airmat('空气_激波',1.035,.10,(.8,.88,1,1),.10,260));me.materials.append(airmat('空气_尾迹',1.030,.55,(.82,.88,1,1),.16,210));me.polygons.foreach_set('material_index',MI);me.polygons.foreach_set('use_smooth',[True]*len(F));attr(me,'fade',A);return me
def flakes():
    """render script"""
    import bpy;from mathutils import Euler,Vector
    r=np.random.default_rng(21);V=[];F=[]
    def prism(pts,M,o,th):
        b=len(V);n=len(pts);c=np.mean(pts,0)
        for s,k in((-1,.86),(1,.86),(0,1.)):
            for p in pts:q=c+(np.array(p)-c)*k;V.append(tuple(o+M@Vector((q[0],q[1],s*th))))
        for lo,hi in((0,2),(2,1)):
            for i in range(n):j=(i+1)%n;F.append((b+lo*n+i,b+lo*n+j,b+hi*n+j,b+hi*n+i))
        F.append(tuple(b+i for i in range(n))[::-1]);F.append(tuple(b+n+i for i in range(n)))
    def bar(a,c,w0,w1):
        a,c=np.array(a),np.array(c);t=(c-a)/np.linalg.norm(c-a);n=np.array([-t[1],t[0]]);return [a-n*w0,c-n*w1,c+t*w1*1.2,c+n*w1,a+n*w0]
    def crystal(o,size,kind,M):
        th=size*.022
        if kind=='plate':prism([(size*.42*np.cos(i*np.pi/3),size*.42*np.sin(i*np.pi/3)) for i in range(6)],M,o,th*1.6);return
        prism([(size*.10*np.cos(i*np.pi/3+.52),size*.10*np.sin(i*np.pi/3+.52)) for i in range(6)],M,o,th*1.5);br=[(q,r.uniform(.16,.34)*(1.25-q)) for q in sorted(r.uniform(.22,.92,int(r.integers(3,6))))]
        for i in range(6):
            if kind=='broken' and r.random()<.35:continue
            a=i*np.pi/3;L=size*.5*(r.uniform(.45,1) if kind=='broken' else r.uniform(.93,1));d=np.array([np.cos(a),np.sin(a)]);prism(bar(d*size*.05,d*L,size*.020,size*.011),M,o,th)
            for q,l in br:
                if r.random()<.1:continue
                for s in(-1,1):e=np.array([np.cos(a+s*np.pi/3),np.sin(a+s*np.pi/3)]);prism(bar(d*L*q,d*L*q+e*l*size*.5,size*.013,size*.007),M,o,th*.8)
    n=0
    while n<74:
        y=r.uniform(-.055,.24)
        if y<-.010:rad=r.uniform(.006,.05)
        else:s=y+.010;rad=(.0065+.050*s**.62*1.15)*r.uniform(1.,1.55)
        if y<-.010 and rad<.012 and y>-.03:continue
        a=r.uniform(0,6.283);o=Vector((rad*np.cos(a),y,rad*np.sin(a)));M=Euler(r.uniform(0,6.28,3)).to_matrix();k=r.random();crystal(o,r.uniform(.0011,.0029),'dend' if k<.45 else 'broken' if k<.82 else 'plate',M);n+=1
    for _ in range(150):
        y=r.uniform(-.006,.12);rad=(.006+.055*(y+.008)**.7)*r.uniform(.95,1.2);a=r.uniform(0,6.283);z=r.uniform(.00005,.00022);M=Euler(r.uniform(0,6.28,3)).to_matrix();prism([(z*r.uniform(.5,1.2)*np.cos(i*1.2566),z*r.uniform(.5,1.2)*np.sin(i*1.2566)) for i in range(5)],M,Vector((rad*np.cos(a),y,rad*np.sin(a))),z*.4)
    me=bpy.data.meshes.new('snow');me.from_pydata(V,[],F);m=bpy.data.materials.new('冰晶');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];me.materials.append(m)
    for k,v in{'Base Color':(.93,.96,1,1),'Roughness':.16,'IOR':1.31,'Transmission Weight':.62}.items():b.inputs[k].default_value=v
    return me
def build():
    import bpy
    c=fresh('bullet');root=add(c,'bullet',None);root.empty_display_size=.01
    me=lathe_mesh('body',PR,480,relief,.00014);me.materials.append(mapmat('铜被甲',D+'base.jpg',D+'nor.jpg',D+'rm.jpg'));add(c,'body',me,root)
    w=add(c,'wake',wake(),root);w.visible_shadow=False;w.visible_diffuse=False;add(c,'snow',flakes(),w)
    root['note']='局部 -Y 是飞行方向；自转只转 body（绕 Y）';store('bullet')
if __name__=='__main__':
    try:import bpy
    except ImportError:bake()
    else:build()
