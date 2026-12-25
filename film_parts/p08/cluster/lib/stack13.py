"""render script"""
import math
LAYERS=69; H=.0238; C=(1.45,9.05); DIR=(-.72,.69)
def layout(slip=0):
    """render script"""
    import random
    r=random.Random(1305); out=[]
    for k in range(LAYERS):
        u=k/(LAYERS-1); s=.045*u*u+slip*.16*max(0,u-.45)/.55; jx,jy=r.gauss(0,.0022),r.gauss(0,.0022); tw=r.gauss(0,.006)
        for a in range(3):
            for b in range(8):
                x=(a-1)*.1705+(.012 if k%2 else -.012); y=(b-3.5)*.0772; g=r.gauss(0,.0016),r.gauss(0,.0014),r.gauss(0,.016),r.randrange(8)
                out.append((C[0]+x-y*tw+jx+DIR[0]*s+g[0],C[1]+y+x*tw+jy+DIR[1]*s+g[1],.012+k*H,g[2]+tw,g[3]))
    return out
def _cash():
    import os,sys; p=os.path.dirname(os.path.abspath(__file__)); p in sys.path or sys.path.insert(0,p); from props import cash; return cash
def bill_material(translucent=.18):
    """render script"""
    return _cash().bill_material(translucent)
def meshes():
    """render script"""
    return _cash().meshes()
def build(slip=0,name='码好的钱'):
    import bpy
    ME=meshes(); D=bpy.data; c=D.collections.new(name); bpy.context.scene.collection.children.link(c); out=[]
    b=D.objects.get(name+'_垫板')
    if not b:
        me=D.meshes.new(name+'_垫板'); x,y,z=.33,.36,.005; me.from_pydata([(i,j,k) for i in(-x,x) for j in(-y,y) for k in(-z,z)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); b=D.objects.new(name+'_垫板',me); b.location=(C[0],C[1],.006); b.rotation_euler.z=.05; c.objects.link(b)
        m=D.materials.get('纸箱_box_plain'); m and me.materials.append(m)
    for x,y,z,a,m in layout(slip):
        o=D.objects.new(name,ME[m]); c.objects.link(o); o.location=(x,y,z); o.rotation_euler=(0,0,a); out.append(o)
    return out
