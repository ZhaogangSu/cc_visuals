import numpy as np,sys
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
O='/root/w/ext/crates/out/';Z=np.load(O+'scene.npz');T={k:(np.asarray(Image.open(O+f).convert('RGB'))/255.)**2.2 for k,f in dict(旧钞='note_a.jpg',大白菜_扫描='napa_col.jpg',大白菜_外叶='napa_unroll.jpg',大白菜_切面0='cut0.jpg',大白菜_切面1='cut1.jpg').items()};FL=dict(周转筐_塑料=(.6,.15,.012),周转筐_断口=(.7,.45,.3),旧标签=(.5,.47,.4),残胶=(.12,.1,.07),稻草=(.5,.38,.16),捆菜胶带=(.42,.02,.02),菜上水珠=(.8,.85,.8),旧橡皮筋_褐=(.36,.17,.05),旧橡皮筋_红=(.36,.03,.02),旧橡皮筋_蓝=(.03,.09,.2),封箱胶带残=(.36,.22,.09))
n=sum(k[0]=='o' and k[1:].isdigit() for k in Z.files);r=np.random.default_rng(0);W,H=960,540
for ci in map(int,sys.argv[1].split(',')):
    c=Z['cams'][ci];p,t,mm=c[:3],c[3:6],c[6];d=t-p;d/=np.linalg.norm(d);rt=np.cross(d,[0,0,1]);rt/=np.linalg.norm(rt);up=np.cross(rt,d);zb=np.full(W*2*H*2,9e9);im=np.zeros((W*2*H*2,3));
    for i in range(n):
        k=int(Z[f'i{i}']);M=Z[f'o{i}'];V=Z[f'v{k}']@M[:3,:3].T+M[:3,3];F=Z[f'f{k}'];q=V-p;z=q@d;x=(q@rt)/z*mm/36*W*2+W;y=H-(q@up)/z*mm/36*W*2
        a,b,e=F.T;ar=np.abs((x[b]-x[a])*(y[e]-y[a])-(x[e]-x[a])*(y[b]-y[a]))/2;ok=(z[F].min(1)>.03)&(x[F].max(1)>0)&(x[F].min(1)<2*W)&(y[F].max(1)>0)&(y[F].min(1)<2*H)
        if not ok.any():continue
        cnt=r.poisson(np.minimum(ar*ok*3.0,40000)+ok*1.5);j=np.repeat(np.arange(len(F)),cnt)
        if len(j)>25000000:continue
        w=r.random((len(j),2));w=np.where(w.sum(1,keepdims=True)>1,1-w,w);B=np.stack([1-w.sum(1),w[:,0],w[:,1]],1).astype('f4');f=F[j];xx=(B*x[f]).sum(1).astype(int);yy=(B*y[f]).sum(1).astype(int);zz=(B*z[f]).sum(1);g=(xx>=0)&(xx<2*W)&(yy>=0)&(yy<2*H);j,B,f,xx,yy,zz=[q[g] for q in(j,B,f,xx,yy,zz)]
        N=np.einsum('ij,ijk->ik',B,Z[f'n{k}'][j])@M[:3,:3].T;N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;P=np.einsum('ij,ijk->ik',B,V[f]);N=np.where(((p-P)*N).sum(1)[:,None]<0,-N,N);u=np.einsum('ij,ijk->ik',B,Z[f'u{k}'][j]);mt=Z[f'mats{k}'][Z[f'm{k}'][j]];C=np.full((len(j),3),.5)
        for m in np.unique(mt):
            s=mt==m
            if m in T:t_=T[m];C[s]=t_[((1-u[s,1])%1*t_.shape[0]).astype(int)%t_.shape[0],(u[s,0]%1*t_.shape[1]).astype(int)%t_.shape[1]]
            else:C[s]=FL.get(m,(.5,.5,.5))
        lt=0
        for lp,pw,cc in(((.9,1.4,1.5),2.6,(.9,1,.94)),((-1.6,-1.2,1.1),1.5,(1,.86,.68))):
            L=np.array(lp)-P;l2=(L**2).sum(1);L/=np.sqrt(l2)[:,None];lt=lt+(np.clip((N*L).sum(1),0,1)/l2*pw)[:,None]*np.array(cc)
        C=C*(lt+.10);key=yy*2*W+xx;o=np.argsort(-zz,kind='stable');key,zz,C=key[o],zz[o],C[o];last=np.unique(key[::-1],return_index=True);idx=len(key)-1-last[1];kk=last[0];m=zz[idx]<zb[kk];zb[kk[m]]=zz[idx][m];im[kk[m]]=C[idx][m]
    I=im.reshape(2*H,2*W,3);D=zb.reshape(2*H,2*W);D=np.where(D>9e8,3,D);ao=np.clip(1-np.clip(D-gf(D,7),0,.03)*22,.25,1);I=I*ao[...,None];I=I.reshape(H,2,W,2,3).mean((1,3));Image.fromarray((np.clip(I/(1+I*.4)*1.25,0,1)**(1/2.2)*255).astype('u1')).save(O+f'soft{ci}.jpg',quality=88);print(ci)
