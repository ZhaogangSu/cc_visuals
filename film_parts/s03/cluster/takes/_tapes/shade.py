import numpy as np,sys,os
from PIL import Image
H='/home/user/vrcg/cluster/takes/_tapes/tiles/'; O='/tmp/claude-0/s/411154111414/scratchpad/'
for f in sys.argv[1:]:
    B=np.load(f'{O}rm_{f}.npz')['B']; m=B[...,0]-2; col=B[...,6:9].copy(); col[m==-1]=.06; col[m==7]=(.3,.19,.1)
    for k,s in((0,'L'),(1,'P')):
        q=m==k; u,v=B[...,1],B[...,2]; id_=np.floor(u).astype(int)+10*np.floor(v).astype(int)+1001
        for t in np.unique(id_[q]):
            p=f'{H}{s}.{t}.jpg'
            if not os.path.exists(p): col[q&(id_==t)]=(1,0,1); continue
            im=(np.asarray(Image.open(p)).astype('float32')/255)**2.2; w=q&(id_==t); uu,vv=u[w]%1,v[w]%1; col[w]=im[np.clip(((1-vv)*im.shape[0]).astype(int),0,im.shape[0]-1),np.clip((uu*im.shape[1]).astype(int),0,im.shape[1]-1)]
    l=B[...,9]; l=l/np.percentile(l[m>=-1],90); im=np.clip(col*(l*.9+.10)[...,None],0,1)**(1/2.2); im[B[...,0]==0]=0; Image.fromarray((im*255).astype('uint8')).save(f'{O}rm_{f}.png')
