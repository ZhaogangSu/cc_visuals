"""render script"""
import bpy,math
from mathutils import Vector,Quaternion,Matrix
D=bpy.data;R_=math.radians
def _parts(root):
    p={o['can']:o for o in root.children_recursive if 'can' in o}
    return p['body'],p['lid'],p['money'],sorted((o for o in root.children_recursive if 'can_roll' in o),key=lambda o:o['can_roll'])
def swap(old='咖啡罐',keep=('盐罐',),**k):
    import s03
    e=D.objects.get(old);m=e.matrix_world.copy() if e else Matrix()
    if e:
        for o in e.children_recursive:
            if not any(w in o.name for w in keep):o.hide_render=o.hide_viewport=True
    k.setdefault('loc',m.translation);k.setdefault('rot',m.to_euler());return s03.prop('coffee_can',**k)
def _cdf(a,b,n=200):
    w=[((i+.5)/n)**a*(1-(i+.5)/n)**b for i in range(n)];s=sum(w);c=[0]
    for x in w:c.append(c[-1]+x/s)
    def f(u):
        u=max(0,min(1,u))*n;i=min(n-1,int(u));return c[i]+(c[i+1]-c[i])*(u-i)
    return f
_tw,_tw2=_cdf(.7,1.7),_cdf(.55,2.3)
sm=lambda x:(lambda t:t*t*(3-2*t))(max(0,min(1,x)))
ring=lambda t,f,d:math.exp(-t*d)*math.sin(2*math.pi*f*t) if t>0 else 0.
def _state(T,t,g,rest):
    """render script"""
    k=T/1.9;t0,t1,t2,t3,t4,t5,t6=(x*k for x in(.62,.76,.96,1.30,1.40,1.74,1.90))
    A1,A2,A3,AB=R_(215),R_(150),R_(9),R_(24)
    tot=A1+A2+A3;p=g['pitch']/(2*math.pi);shut=g['shut'];top=shut+tot*p

    a=tot+AB*.35-R_(30)*(1-sm(t/t0))
    a+=AB*.65*sm((t-t1)/(t2-t1)*1.7)-AB*sm((t-t1)/(t2-t1)*2.2-1.2)
    a-=A1*_tw((t-t2)/(t3-t2))+A2*_tw2((t-t4)/(t5-t4))+A3*sm((t-t5)/(t6-t5))
    a+=R_(1.6)*ring(t-t3,7,22)+R_(.9)*ring(t-t5,9,26)

    u=sm(t/t0);u=u*.86+.14*(t/t0 if t<t0 else 1);hop=.011*math.sin(math.pi*min(1,t/t0)**.8)
    lift=top+.0095;off=Vector((.0009,-.0011))
    z=rest[2]+(lift-rest[2])*u+hop;x=rest[0]*(1-u)+off.x*u;y=rest[1]*(1-u)+off.y*u
    tilt=R_(5.5)*math.sin(math.pi*min(1,t/t0))+R_(3.6)*sm(t/t0*2-1)
    if t>t0:
        q=min(1,(t-t0)/(t1-t0));z=lift-(lift-top-.0024)*q*q;tilt=R_(3.6)
        if t>t1:
            w=(t-t1)/(t2-t1);c=sm(w*2.2-1.2)
            z=top+.0024*(1-c)+.0011*abs(ring(t-t1,8,20))*(1-c);tilt=R_(3.6)*(1-c)*(1-.35*sm(w*2))+R_(.8)*ring(t-t1,8,17)
            x=off.x*(1-c);y=off.y*(1-c)
            if t>t2:
                w=max(0,tot-a);z=max(shut,top-min(w,tot)*p);j=1-sm((t-t2)/(t3-t2));tilt=R_(.55)*j*math.cos(a*1.0);x=y=0
    tq=Quaternion(Vector((.80,-.60,0)).normalized(),-tilt)
    if t<t0:h=math.hypot(rest[0],rest[1]) or 1;tq=tq@Quaternion(Vector((-rest[1]/h,rest[0]/h,0)),.020*(1-sm(t/t0*3)))

    yaw=-R_(1.3)*sm((t-t2-.05)/(t3-t2)*1.15)-R_(3.4)*sm((t-t4-.10*k)/(t5-t4)*1.1)-R_(1.7)*sm((t-t5)/(t6-t5))
    yaw+=R_(.45)*ring(t-t3,6,14)+R_(.7)*ring(t-t5,7,15)+R_(.35)*ring(t-t6,8,16)
    tip=R_(.42)*ring(t-t1,9,15)+R_(.16)*ring(t-t2,10,18)+R_(.10)*math.sin(2*math.pi*3.1*t)*(t2<t<t5)*.6
    return Vector((x,y,z)),tq,a,yaw,tip
def _apply(root,st,g,f=None,press=None):
    body,lid,money,rolls=_parts(root);p,tq,a,yaw,tip=st
    G=Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(tip,4,Vector((.8,-.6,0)).normalized())

    G=Matrix.Translation((0,0,abs(math.sin(tip))*g['foot']))@G
    L=G@Matrix.Translation(p)@tq.to_matrix().to_4x4()@Matrix.Rotation(a,4,'Z')
    for o,m in((body,G),(money,G),(lid,L)):
        l,q,_=m.decompose();o.rotation_mode='QUATERNION'
        if f is not None and o.get('_q') and Quaternion(o['_q']).dot(q)<0:q.negate()
        o.location=l;o.rotation_quaternion=q
        if f is not None:o['_q']=tuple(q);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    n=tq@Vector((0,0,1))
    for i,o in enumerate(rolls):
        c=Vector(o['base']);pl=p+n*g['under'];hz=pl.z-(n.x*(c.x-p.x)+n.y*(c.y-p.y))/n.z
        if math.hypot(c.x-p.x,c.y-p.y)>g['under_r']:hz=9
        press[i]=max(press[i],c.z+o['top']-(hz-.0004));o.location=c-Vector((0,0,max(0,press[i])))
        if f is not None:o.keyframe_insert('location',index=2,frame=f)
def _g(root):l=_parts(root)[1];return {k:l[k] for k in('pitch','shut','under','under_r','foot')}
REST=(.034,.080,.1352)
def pose(root,how='shut',rest=REST):
    g=_g(root);_apply(root,_state(1.9,99 if how=='shut' else 0,g,rest),g,None,[0]*9)
def close(root,f0,f1,rest=REST):
    g=_g(root);T=(f1-f0)/30.;pr=[0]*9
    for o in(*_parts(root)[:3],*_parts(root)[3]):o.animation_data_clear();o.pop('_q',None)
    for f in range(int(f0)-1,int(f1)+13):_apply(root,_state(T,max(0,(f-f0)/30.),g,rest),g,f,pr)
    import s03
    for o in(*_parts(root)[:3],*_parts(root)[3]):s03.interp(o)
    k=(f1-f0)/1.9;return {n:round(f0+x*k,1) for n,x in(('drop',.76),('catch',.96),('twist1',1.06),('twist2',1.46),('tight',1.90))}
