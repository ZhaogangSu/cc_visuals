import json,struct,io,sys,numpy as np
from PIL import Image
def load(p):
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+n]);B=b[28+n:]
    def acc(i):
        a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];t={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride');dt=np.dtype(t)
        if st and st!=k*dt.itemsize:return np.stack([np.frombuffer(B,dt,k,o+s*st) for s in range(a['count'])])
        return np.frombuffer(B,dt,a['count']*k,o).reshape(-1,k)
    V=[];F=[];U=[];M=[];c=0
    for m in J['meshes']:
        for q in m['primitives']:
            v=acc(q['attributes']['POSITION']);f=acc(q['indices']).reshape(-1,3).astype('i8');u=acc(q['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in q['attributes'] else np.zeros((len(v),2));V.append(v);F.append(f+c);U.append(u);M+=[q.get('material',0)]*len(f);c+=len(v)
    I=[]
    for im in J.get('images',[]):
        v=J['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);I.append(Image.open(io.BytesIO(B[o:o+v['byteLength']])).convert('RGB'))
    return np.concatenate(V).astype('f8'),np.concatenate(F),np.concatenate(U).astype('f8'),np.array(M),I,J
def shot(V,F,U,tex,R,S=520,n=3000000):
    r=np.random.default_rng(0);v=(V-(V.min(0)+V.max(0))/2);v=v/np.abs(v).max()@R.T;a,b,c=v[F[:,0]],v[F[:,1]],v[F[:,2]];N=np.cross(b-a,c-a);A=np.linalg.norm(N,axis=1);k=r.choice(len(F),n,p=A/A.sum());w=r.random((n,2));w=np.where(w.sum(1,keepdims=True)>1,1-w,w);P=a[k]+w[:,:1]*(b[k]-a[k])+w[:,1:]*(c[k]-a[k]);u=U[F[k,0]]+w[:,:1]*(U[F[k,1]]-U[F[k,0]])+w[:,1:]*(U[F[k,2]]-U[F[k,0]]);T=np.asarray(tex)/255.;C=T[(np.clip(u[:,1]%1,0,.9999)*T.shape[0]).astype(int),(np.clip(u[:,0]%1,0,.9999)*T.shape[1]).astype(int)]
    n_=N[k]/A[k][:,None];C=C*(.45+.55*np.clip(np.abs(n_@np.array([.4,.5,.77])),0,1))[:,None];x=((P[:,0]*.48+.5)*S).astype(int);y=((.5-P[:,1]*.48)*S).astype(int);o=np.argsort(P[:,2]);im=np.zeros((S,S,3));im[y[o],x[o]]=C[o];return (im*255).astype('u1')
if __name__=='__main__':
    import glob
    rows=[]
    Rx=lambda t:np.array([[1,0,0],[0,np.cos(t),-np.sin(t)],[0,np.sin(t),np.cos(t)]]);Ry=lambda t:np.array([[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]])
    for p in sorted(glob.glob('/root/w/ext/crates/dl/*/m.glb')):
        V,F,U,M,I,J=load(p);print(p[-46:-38],len(F),V.min(0),V.max(0),[i.size for i in I],[m.get('name') for m in J['materials']],[ (m.get('pbrMetallicRoughness',{}).get('baseColorTexture'),m.get('normalTexture')) for m in J['materials']][:3])
        if not I:continue
        k=J['materials'][0]['pbrMetallicRoughness'].get('baseColorTexture',{}).get('index',0);k=J['textures'][k]['source'];rows.append(np.concatenate([shot(V,F,U,I[k],R) for R in(np.eye(3),Ry(1.57),Rx(1.57),Rx(-1.57))],1))
    Image.fromarray(np.concatenate(rows,0)).save('/root/w/ext/crates/out/scans.jpg',quality=88)
