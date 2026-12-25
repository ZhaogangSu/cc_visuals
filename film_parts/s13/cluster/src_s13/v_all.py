import os;os.environ['CRATES']='/root/w/ext/crates/out/s13_a_crates.blend'
exec(open('/root/w/ext/crates/src/view.py').read());sys.path.insert(0,O);import s13_dress_crates as Z;sys.dont_write_bytecode=True;Z.load();random.seed(4)
OR=(.60,.150,.012,1);BL=(.016,.070,.235,1)
def cash(x,y,rz,n):
    e=D.objects.new('e',None);S.collection.objects.link(e);e.location=(x,y,0);e.rotation_euler.z=rz;o=ob(n,(0,0,0),col=OR);o.parent=e
    for l,(nx,ny) in enumerate(((3,4),)*4+((3,3),(2,3),(2,2))):
        for i in range(nx):
            for j in range(ny):
                k=random.choice((0,1,2,3,6,7,4,9));o=ob(f'菜筐_钱捆{k}',((i-(nx-1)/2)*.168+random.gauss(0,.009),(j-(ny-1)/2)*.094+random.gauss(0,.006),.150+l*.0285+random.uniform(0,.003)),rot=(random.gauss(0,.02),random.gauss(0,.02),random.gauss(0,.1)));o.parent=e
    for k in range(4):o=ob(f'菜筐_散张{k}',(random.uniform(-.12,.12),random.uniform(-.1,.1),.375),rz=random.uniform(0,6));o.parent=e
    o=ob('菜筐_搭沿散张0',(.05,-.2,.254),rz=-1.4);o.parent=e
def veg(x,y,rz,n):
    e=D.objects.new('e',None);S.collection.objects.link(e);e.location=(x,y,0);e.rotation_euler.z=rz;o=ob(n,(0,0,0),col=OR);o.parent=e
    for i,(a,b,z) in enumerate(((-.15,0,.04),(0,0,.04),(.15,0,.04),(-.15,0,.16),(.01,0,.157),(.16,.0,.15))):
        o=ob(f'菜筐_大白菜{(i*5+int(x*10))%6}' if i!=4 else '菜筐_白菜切半0',(a,b,z),rot=(random.gauss(0,.05),random.gauss(0,.2),random.choice((0,3.1))+random.gauss(0,.08)));o.scale=(.86,)*3;o.parent=e
    o=ob('菜筐_掉叶3',(-.05,-.2,.254),rz=3.14);o.parent=e
veg(-.32,0,.05,'菜筐_筐A');cash(.32,.02,-.06,'菜筐_筐B')
for i in range(4):ob(f'菜筐_碎叶{i}',(-.5+i*.25,-.42+.05*(i%2),0),rz=i)
ob('菜筐_地上的草',(-.3,-.35,0));ob('菜筐_掉叶1',(.05,-.5,0),rz=1)
C=[((0,-1.15,.62),(0,-.0,.18),35,None),((-.42,-.50,.50),(-.32,-.05,.27),50,None),((.20,-.46,.52),(.30,-.08,.30),50,(.28,-.15,.31)),((.62,-.55,.30),(.36,-.12,.27),50,None),((-.02,-.62,.10),(-.32,-.25,.12),50,None)]
c=cam(*C[0][:3],5)
for i,(a,t,mm,f) in enumerate(C):
    c.location=a;c.rotation_euler=(Vector(t)-Vector(a)).to_track_quat('-Z','Y').to_euler();c.data.lens=mm;c.data.dof.focus_distance=(Vector(f or t)-Vector(a)).length*.95;c.data.dof.aperture_fstop=7
    for q in('location','rotation_euler'):c.keyframe_insert(q,frame=i+1)
    c.data.keyframe_insert('lens',frame=i+1);c.data.dof.keyframe_insert('focus_distance',frame=i+1)
