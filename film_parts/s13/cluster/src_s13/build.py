import bpy,sys,os,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
import mats,crate,cash
O='/root/w/ext/crates/out/';D=bpy.data;what=sys.argv[sys.argv.index('--')+1].split(',')
def im(p):
    i=D.images.load(p);i.pack();return i
mats.plastic();mats.labels();mats.straw();mats.drops();t0=time.time()
if 'crate' in what:
    lab,glue,tape=[D.materials[n] for n in('旧标签','残胶','封箱胶带残')];S1,S2,AR,PER=crate.S1,crate.S2,crate.AR,crate.PER;L0=S1/2;E0=S1+AR+S2/2;L1=S1+2*AR+S2+S1/2;E1=PER-AR-S2/2
    crate.make('菜筐_筐A',1,chips=[(S1+AR*.5,.262,.026),(L1+.13,.259,.013)],bars=[(L0-.128,.095,.0085),(L0-.113,.092,.007),(E0+.03,.15,.0075)],cracks=[(L0+.105,.17,.254)],labels=[(L0+.004,.128,.098,.062,lab,.0012,24,16,3,.03),(E1-.02,.202+.027,.05,.014,glue,.0098-.0087,10,6,4,0)])
    crate.make('菜筐_筐B',2,chips=[(E0+.112,.263,.021),(L0-.17,.031,.012)],bars=[(L1+.06,.14,.009),(L1+.0745,.143,.007),(L0+.15,.062,.0075)],cracks=[(E0+.066,.2,.254),(L1-.07,.215,.254)],labels=[(L0-.006,.126,.104,.066,glue,.0011,20,14,8,-.05),(L1,.128,.1,.06,lab,.0012,24,16,14,-.02)])
    crate.make('菜筐_筐C',3,chips=[(S1+2*AR+S2-AR*.4,.258,.019),(L0+.05,.2625,.012),(E1+.08,.262,.0125)],bars=[(L0+.127,.157,.008),(E1+.05,.112,.008)],cracks=[(S1+AR*.2,.18,.254)],labels=[(L0+.01,.130,.086,.05,tape,.0011,20,12,21,.10),(L1+.005,.126,.1,.066,glue,.0011,20,14,22,.02)])
    crate.make('菜筐_筐_轻',4,hi=False)
if 'cash' in what:
    mats.money(im(O+'note_a.jpg'),im(O+'note_b.jpg'));cash.all()
if 'veg' in what:
    import veg;veg.all();veg.scraps()
for o in list(D.objects):D.objects.remove(o)
for m in list(D.meshes):
    if not m.name.startswith('菜筐_'):D.meshes.remove(m)
import numpy as np
UQ=2048 if 'veg' in what else 4096
Q=65536 if 'cash' in what else 32768
for m in D.meshes:
    a=np.empty(len(m.vertices)*3,'f4');m.vertices.foreach_get('co',a);m.vertices.foreach_set('co',np.round(a*Q)/Q)
    for l in m.uv_layers:a=np.empty(len(m.loops)*2,'f4');l.data.foreach_get('uv',a);l.data.foreach_set('uv',np.round(a*UQ)/UQ)
    for t in m.attributes:
        if t.data_type=='FLOAT':a=np.empty(len(t.data),'f4');t.data.foreach_get('value',a);k=16384 if t.name=='ex' else 32;t.data.foreach_set('value',np.round(a*k)/k)
p=O+(os.environ.get('OUT') or '_'.join(what))+'.blend';bpy.ops.wm.save_as_mainfile(filepath=p,compress=True);print('存',p,os.path.getsize(p)/1e6,'MB',round(time.time()-t0),'秒')
