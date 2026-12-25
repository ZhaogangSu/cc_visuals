"""render script"""
from lib10 import *

PATH=[(-3.0,5.3),(-3.72,4.9),(-3.68,3.7),(-3.0,2.2),(-2.3,1.65),(.3,1.5)]
GUARD=[(-4.35,5.55,1.57),(-4.35,4.65,1.57),(-4.35,3.75,1.57),(-4.35,2.85,1.57),(-4.35,1.95,1.57),(-1.0,1.22,3.14),(1.75,1.5,3.14)]
ROUTES=[[(1.9,12.0),(.3,10.2),(-3.4,8.6),(-5.15,6.4),(-4.85,5.7)],[(1.5,12.6),(-.6,10.4),(-4.3,8.9),(-5.55,5.4),(-4.9,4.75)],[(.9,13.0),(-1.6,10.7),(-5.0,9.0),(-5.95,4.6),(-4.95,3.85)],
        [(-.2,1.25),(-3.2,1.1),(-5.3,1.5),(-5.35,2.6),(-4.9,2.8)],[(-.4,1.2),(-3.6,.8),(-5.0,1.3),(-4.85,1.8)],[(.2,1.25),(-.55,1.24)],[(1.1,1.25),(1.4,1.35)]]
HOLES=[(-1.5,9,1.15,6.5),(-.2,-.05,3.2,1.15),(2.6,12.,1.4,3.)]
def ground():
    road.apply_street();return fresh_snow(-7.4,5.2,-3.4,13.5,cover=.74,holes=HOLES,clean=[PATH])
def stand(x,y,h,f):
    """render script"""
    c,s=math.cos(h),math.sin(h)
    for i,q in((True,.11),(False,-.11)):step(x+q*c,y+q*s,h,f,i)
def guards(starts=None,paces=(8,8,8,9,10,13,13)):
    """render script"""
    out=[]
    for i,(r,g) in enumerate(zip(ROUTES,GUARD)):
        e=walk(r,starts[i] if starts else 1,paces[i] if starts else 0,stride=.68,first_left=i%2==0);stand(*g,e if starts else 1);out.append(e)
    return out
def after_trap(door=62,slide=1,lin_int=True,van=True,steps=True,**kw):
    """render script"""
    L,A,B,VAN=cars(lin_int=lin_int,van=van,**kw);L['门_前右']=float(door);L['刹车灯']=0.;L['近光']=1.;L.update_tag();slide_door('A',[(1,slide),(2,slide)]);slide_door('B',[(1,slide),(2,slide)])
    ground()
    if steps:guards()
    if door:
        o=D.objects.get('L_INT_DOME')
        if o:o.data.energy=float(o.get('开灯功率W',4))
    return L,A,B,VAN
