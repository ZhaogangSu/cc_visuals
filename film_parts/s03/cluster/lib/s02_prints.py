"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise
D=bpy.data
_T=[0,.02,.06,.15,.30,.45,.60,.72,.84,.93,.98,1]
SHAPE={
 'sneaker':(.29,[0,.017,.028,.036,.036,.040,.048,.052,.047,.034,.018,0],[0,.017,.028,.034,.029,.026,.037,.046,.046,.035,.019,0]),
 'dress':(.30,[0,.017,.027,.033,.031,.034,.043,.045,.037,.023,.012,0],[0,.017,.027,.031,.024,.021,.034,.041,.035,.023,.012,0])}
def _col(o,name='S02'):
    c=D.collections.get(name)
    if not c: c=D.collections.new(name); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o
def _material(snow,dirt):
    n='PRINT_%.2f_%.2f_%.2f_%.2f_%.2f_%.2f'%(*snow,*dirt); m=D.materials.get(n)
    if m: return m
    m=D.materials.new(n); m.use_nodes=True; t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); L=t.links.new
    a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='press'; r=t.nodes.new('ShaderNodeValToRGB'); L(a.outputs['Fac'],r.inputs[0])
    e=r.color_ramp.elements; e[0].position=.12; e[0].color=(*snow,1); e[1].position=.85; e[1].color=(*dirt,1)
    q=t.nodes.new('ShaderNodeMapRange'); L(a.outputs['Fac'],q.inputs[0]); q.inputs[3].default_value=.62; q.inputs[4].default_value=.16
    L(r.outputs[0],b.inputs['Base Color']); L(q.outputs[0],b.inputs['Roughness']); return m
def press_field(X,Y,kind='sneaker',side='left',var=0):
    """render script"""
    ln,out,inn=SHAPE[kind]; tt=np.linspace(0,1,61); X=X if side=='right' else -X
    bend=lambda t:.006*np.sin(np.pi*t)
    lat=np.interp(tt,_T,out)-bend(tt); med=-np.interp(tt,_T,inn)-bend(tt)
    P=np.array([(x,y) for x,y in zip(lat,(tt-.5)*ln)]+[(x,y) for x,y in zip(med[::-1],(tt[::-1]-.5)*ln)][1:-1])
    A=P; B=np.roll(P,-1,0); best=np.full(X.shape,9.); ins=np.zeros(X.shape,bool)
    for (ax,ay),(bx,by) in zip(A,B):
        dx,dy=bx-ax,by-ay; u=np.clip(((X-ax)*dx+(Y-ay)*dy)/max(1e-9,dx*dx+dy*dy),0,1)
        best=np.minimum(best,np.hypot(X-ax-u*dx,Y-ay-u*dy))
        if abs(dy)>1e-9: ins^=((ay>Y)!=(by>Y))&(X<(bx-ax)*(Y-ay)/dy+ax)
    d=np.where(ins,-best,best); t=Y/ln+.5; rnd=lambda k,sc:np.array([noise.noise((x*sc+k*3.1,y*sc,var*9.7)) for x,y in zip(X,Y)])
    n1,n2=rnd(1,38),rnd(2,130); d=d+.0022*n1
    edge=np.clip(-d/.005,0,1)
    if kind=='sneaker':
        wave=np.sin((Y+.010*np.abs(np.sin(X*150)))*2*np.pi/.0165); tread=np.clip(wave*2.2-.4,0,1)
        hx=np.maximum(np.abs(np.sin(X*170)),np.abs(np.sin(Y*170+X*98))); heel=np.clip((.55-hx)*5,0,1)
        lug=np.where(t<.27,heel,tread); lug=np.where((t>.31)&(t<.44),.65*np.clip(1-np.abs(X)/.02,0,1)+.2,lug); lug=np.where(best<.006,0,lug)
        press=edge*(1-.62*lug)
    else:
        gap=np.clip(1-np.abs(t-.335)/.045,0,1); gap=np.clip(gap*2.5,0,1); press=edge*(1-.95*gap)*(1-.16*(np.abs(best-.008)<.0018))
    return d,np.clip(press*(1+.28*n2)-.12*np.clip(n1,0,1),0,1),n1,n2
def _mesh(kind,side,var,rim,snow,dirt):
    key=f'print_{kind}_{side}_{var}_{rim:.3f}_{snow[0]:.2f}{dirt[0]:.2f}'; me=D.meshes.get(key)
    if me: return me
    ln=SHAPE[kind][0]; st=.0036; xs=np.arange(-.092,.0921,st); ys=np.arange(-ln/2-.036,ln/2+.0361,st); X,Y=np.meshgrid(xs,ys); X=X.ravel();Y=Y.ravel()
    d,press,n1,n2=press_field(X,Y,kind,side,var); edge=np.clip(-d/.005,0,1); t=Y/ln+.5
    ring=np.clip(d/.005,0,1)*np.clip(1-(d-.007)/.021,0,1); toe=.75+.5*np.clip(1-t,0,1)
    Z=np.where(d>0,rim*ring*toe*(1+.8*n1+.5*n2)-.004*np.clip((d-.02)/.01,0,1),.0012+.0035*(1-press)*edge)
    nx,ny=len(xs),len(ys); keep=(d<.030); idx=np.arange(nx*ny).reshape(ny,nx)
    F=[(idx[j,i],idx[j,i+1],idx[j+1,i+1],idx[j+1,i]) for j in range(ny-1) for i in range(nx-1) if keep[idx[j,i]] and keep[idx[j,i+1]] and keep[idx[j+1,i+1]] and keep[idx[j+1,i]]]
    me=D.meshes.new(key); me.from_pydata([(float(x),float(y),float(z)) for x,y,z in zip(X,Y,Z)],[],[tuple(int(i) for i in f) for f in F])
    at=me.attributes.new('press','FLOAT','POINT'); at.data.foreach_set('value',press.astype('f')); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.materials.append(_material(snow,dirt)); me.update(); return me
def _crumbs(R,snow,dirt):
    v=[];f=[]
    for _ in range(9):
        a=R.uniform(0,6.283); r=R.uniform(.07,.19); s=R.uniform(.004,.011); c=Vector((math.cos(a)*r,math.sin(a)*r*1.3,R.uniform(0,.05))); i=len(v)
        v+=[c+Vector(p)*s*R.uniform(.7,1.3) for p in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
        f+=[(i,i+2,i+4),(i+2,i+1,i+4),(i+1,i+3,i+4),(i+3,i,i+4),(i+2,i,i+5),(i+1,i+2,i+5),(i+3,i+1,i+5),(i,i+3,i+5)]
    me=D.meshes.new('crumbs'); me.from_pydata(v,[],f); me.materials.append(_material(snow,dirt)); return me
def crumbs(x,y,z,frame,rot=(0,0,0),R=None,snow=(.62,.64,.68),dirt=(.030,.027,.025)):
    """render script"""
    c=_col(D.objects.new('PRINT_KICK',_crumbs(R or random.Random(f'{x:.3f}{y:.3f}'),tuple(snow),tuple(dirt)))); c.rotation_euler=rot
    for k in range(0,9):
        u=k/8; c.location=(x,y,z+.16*u*(1-u)*(1.6-u)-.03*u); c.scale=(.35+.75*u,.35+.75*u,1); c.keyframe_insert('location',frame=frame+k); c.keyframe_insert('scale',frame=frame+k)
    for f,h in((0,True),(frame,False),(frame+9,True)): c.hide_render=h; c.keyframe_insert('hide_render',frame=f)
    return c
def footprint(side,kind,pos,toward,frame=None,size=1.0,rim=.010,kick=False,seed=0,snow=(.62,.64,.68),dirt=(.030,.027,.025)):
    x,y=pos[0],pos[1]; z=pos[2](x,y) if callable(pos[2]) else pos[2]; R=random.Random(f'{seed}{side}{x:.3f}{y:.3f}')
    o=_col(D.objects.new(f'PRINT_{kind}_{side}',_mesh(kind,side,R.randrange(3),rim,tuple(snow),tuple(dirt))))
    o.location=(x,y,z); o.rotation_euler=(0,0,math.atan2(-toward[0],toward[1])); o.scale=(size,size,size)
    if frame and frame>1:
        for f,h in((0,True),(frame,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
        if kick: crumbs(x,y,z,frame,o.rotation_euler,R,snow,dirt)
    return o
def walk(path,z=0.0,kind='sneaker',step=.75,frames=None,width=.17,first='left',turnout=7,**kw):
    """render script"""
    P=[Vector((p[0],p[1])) for p in path]; seg=[(b-a).length for a,b in zip(P,P[1:])]; tot=sum(seg); n=max(1,round(tot/step)); out=[]; R=random.Random(f'{kw.get("seed",0)}{tot:.3f}')
    for i in range(n+1):
        s=tot*i/n; k=0
        while k<len(seg)-1 and s>seg[k]: s-=seg[k]; k+=1
        d=(P[k+1]-P[k]).normalized(); p=P[k]+d*s; side=('left','right')[(i+(first=='right'))%2]; sg=-1 if side=='left' else 1
        right=Vector((d.y,-d.x)); p=p+right*sg*width/2+Vector((R.uniform(-.02,.02),R.uniform(-.03,.03))); a=math.radians(-sg*turnout+R.uniform(-4,4))
        t=(d.x*math.cos(a)-d.y*math.sin(a),d.x*math.sin(a)+d.y*math.cos(a)); f=round(frames[0]+(frames[1]-frames[0])*i/n) if frames else None
        zz=z(p.x,p.y) if callable(z) else z; out.append((footprint(side,kind,(p.x,p.y,zz),t,f,**kw),side,(p.x,p.y,zz),f))
    return out
