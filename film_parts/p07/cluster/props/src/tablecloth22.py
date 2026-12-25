"""render script"""
import sys,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))
if 'sim' in sys.argv:
    sys.path.insert(0,H+'/coat_chair');import sim
    W,Lh,h=1.76,1.20,.0135;nx,ny=round(W/h),round(Lh/h);I,J=np.meshgrid(np.arange(nx+1),np.arange(ny+1));Q0=np.stack([I*h-W/2,J*h-Lh/2],-1);id_=lambda i,j:j*(nx+1)+i
    F=np.array([(id_(i,j),id_(i+1,j),id_(i+1,j+1),id_(i,j+1)) for j in range(ny) for i in range(nx)]);q=Q0.reshape(-1,2);n=len(q);rng=np.random.default_rng(5)
    a=.035;X=np.c_[q@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])*[.985,.985]+[.012,-.015],np.full(n,.475)];X[:,2]+=.008*np.sin(q[:,0]*13+1.7*np.sin(q[:,1]*5))+.006*np.sin(q[:,1]*17+q[:,0]*4)+rng.normal(0,.0003,n)
    E=[];El=[];Ec=[];B=[];Bl=[];Bc=[];k=9e-6/h**2*1.6
    for j in range(ny+1):
        for i in range(nx+1):
            if i<nx: E.append((id_(i,j),id_(i+1,j)));El.append(h);Ec.append(1e-6)
            if j<ny: E.append((id_(i,j),id_(i,j+1)));El.append(h);Ec.append(1e-6)
            if i<nx and j<ny: E+=[(id_(i,j),id_(i+1,j+1)),(id_(i+1,j),id_(i,j+1))];El+=[h*2**.5]*2;Ec+=[.03]*2
            hm=3 if min(j,ny-j)<2 or min(i,nx-i)<2 else 1
            if 0<i<nx: B.append((id_(i-1,j),id_(i,j),id_(i+1,j)));Bl.append(0);Bc.append(1/(k*hm))
            if 0<j<ny: B.append((id_(i,j-1),id_(i,j),id_(i,j+1)));Bl.append(0);Bc.append(1/(k*hm))
    T=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]);m=np.full(n,h*h*.26);t=dict(W=1/m,E=np.array(E),El=El,Ec=Ec,B=np.array(B),Bl=Bl,Bc=Bc,T=T,m=m,NT=0,SL=np.zeros(len(T),bool))
    x,y,z0,z1=.654,.379,.36,.45;c=np.array([(sx*x,sy*y,z) for z in(z0,z1) for sy in(-1,1) for sx in(-1,1)]);fs=[(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)];tb=np.array([c[[f[0],f[1],f[2]]] for f in fs]+[c[[f[0],f[2],f[3]]] for f in fs]).reshape(-1,3)
    A=sim.run(X,t,tb,[[30,3,9.8,-1,0,0,0,0],[70,1.5,9.8,-1,0,0,0,0],[50,4,9.8,-1,2,0,0,0]],th=.003,muc=.5,mus=.3,sub=14,rch=.0022,tag='cloth');np.savez_compressed(sys.argv[-1],P=A[-2],F=F,q=q);print(A[-2].min(0),A[-2].max(0));sys.exit()
import bpy,math
D=bpy.data;Z=np.load(sys.argv[-1]);NAME='tablecloth22';PH='/tmp/claude-0/s/901010009134/scratchpad/n22/ph/rough_linen/'
for o in list(D.objects): D.objects.remove(o)
col=D.collections.new(NAME);bpy.context.scene.collection.children.link(col);root=D.objects.new(NAME,None);col.objects.link(root)
me=D.meshes.new('台布22');me.from_pydata(Z['P'].astype(float),[],Z['F'].tolist());me.shade_smooth();o=D.objects.new('台布22',me);col.objects.link(o);o.parent=root;u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',Z['q'][Z['F']].ravel())
m=D.materials.new('台布亚麻');m.use_nodes=True;m.node_tree.nodes.new('NodeFrame').name='LOOK'
N=m.node_tree.nodes;L=m.node_tree.links;p=next(q for q in N if q.type=='BSDF_PRINCIPLED');uv=N.new('ShaderNodeUVMap');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(3.3,3.3,1);L.new(uv.outputs[0],mp.inputs[0])
import glob
def tex(k,nc):
    f=[f for f in glob.glob(PH+'**/*.*',recursive=True) if k in os.path.basename(f)][0];n=N.new('ShaderNodeTexImage');n.image=D.images.load(f);n.image.colorspace_settings.name='Non-Color' if nc else 'sRGB';L.new(mp.outputs[0],n.inputs[0]);return n
df=tex('diff',True);bw=N.new('ShaderNodeMapRange');bw.inputs[1].default_value=.25;bw.inputs[2].default_value=.75;L.new(df.outputs[0],bw.inputs[0]);mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L.new(bw.outputs[0],mx.inputs[0]);mx.inputs[6].default_value=(.44,.42,.385,1);mx.inputs[7].default_value=(.60,.58,.54,1);L.new(mx.outputs[2],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.92;p.inputs['Specular IOR Level'].default_value=.2;p.inputs['Sheen Weight'].default_value=.15

sx=N.new('ShaderNodeSeparateXYZ');L.new(uv.outputs[0],sx.inputs[0])
def mt(op,a,b=0.,c=False): n=N.new('ShaderNodeMath');n.operation=op;n.use_clamp=c;[L.new(v,n.inputs[i]) if isinstance(v,bpy.types.NodeSocket) else setattr(n.inputs[i],'default_value',v) for i,v in enumerate((a,b))];return n.outputs[0]
def ridge(a,w=.0035): return mt('SUBTRACT',1.,mt('DIVIDE',mt('ABSOLUTE',a),w),True)
r=mt('ADD',ridge(sx.outputs[1]),mt('ADD',ridge(mt('SUBTRACT',mt('ABSOLUTE',sx.outputs[0]),.44)),ridge(sx.outputs[0])));hem=mt('GREATER_THAN',mt('MAXIMUM',mt('SUBTRACT',mt('ABSOLUTE',sx.outputs[0]),.88-.025),mt('SUBTRACT',mt('ABSOLUTE',sx.outputs[1]),.60-.025)),0.)
hh=mt('ADD',mt('MULTIPLY',r,.0009),mt('ADD',mt('MULTIPLY',bw.outputs[0],.0005),mt('MULTIPLY',hem,.0007)));b=N.new('ShaderNodeBump');b.inputs['Distance'].default_value=1.;b.inputs['Strength'].default_value=.8;L.new(hh,b.inputs['Height']);L.new(b.outputs[0],p.inputs['Normal'])
s=o.modifiers.new('细分','SUBSURF');s.levels=1;s.render_levels=1;s=o.modifiers.new('厚','SOLIDIFY');s.thickness=.0009;s.offset=0
for i in D.images:
    if i.source=='FILE' and not i.packed_file: i.pack()
out=H+'/../tablecloth22.blend';D.libraries.write(out,{col},compress=True,fake_user=True);print('## 存',round(os.path.getsize(out)/1e6,1),'MB',len(me.polygons),'面')
