"""render script"""
import sys,os;sys.path.insert(0,'/home/user/vrcg/cluster/props/src')
import numpy as np
from bhc_util import *
D=P+'casing/';H=.0126;RO=.00540
def profile():
    p=[(-H+.00004,0.),(-H+.00004,.0019),(-H+.00007,.00222),(-H+.00022,.00235),(-H+.00026,.00241),(-H+.00006,.00252),(-H,.0027)]
    p+=[(-H,.0050)]+[(-H+.00022*(1-np.cos(a)),.00518+.00022*np.sin(a)) for a in np.linspace(0,np.pi/2,6)]+[(-H+.00108,RO)]
    p+=[(-H+.00118,.00533),(-H+.00124,.0052),(-H+.0013,.00482),(-H+.00142,.00472),(-H+.0021,.00471),(-H+.0024,.0049),(-H+.0030,.00533),(-H+.0032,.00540),(-H+.0052,.00545),(-H+.0075,.00541),(0,.00539),(H-.004,.00538),(H-.0004,.00537)]
    p+=[(H-.00017*(1-np.sin(a)),.00518+.00018*np.cos(a)) for a in np.linspace(.2,np.pi-.2,8)]
    p+=[(H-.0005,.00499),(0,.00494),(-H+.006,.00482),(-H+.0044,.0044),(-H+.0040,.0034),(-H+.0039,0.)];return p
PR=profile();ARC=np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(PR),axis=0).T))]
IN0=np.interp(H-.0001,[p[0] for p in PR[:36]],ARC[:36])
def bake():
    L=Lathe(PR,2048,2048);X,R,T,Pp=L.X,L.R,L.TH,L.P;S=L.S
    im=int(np.argmax([p[0] for p in PR]));inside=smooth(S,ARC[im],ARC[im]+.0004);out=1-inside;head=(R<.0053)*(X<-H+.0004);prim=(R<.00236)*head
    big=fbm(Pp*330,3,5);mid=fbm(Pp*1500,13,5,.6);fine=fbm(Pp*8000,23,4,.6);draw=fbm(np.stack([X*120,np.cos(T)*60,np.sin(T)*60],-1),33,5,.65);turn=fbm(np.stack([X*2.4e4,R*2.4e4,T*.25],-1),43,3,.6)
    sc=scratches(L,260,7,.001,.007,(0,1.),arc=.4);sc2=scratches(L,34,9,.002,.006,(.8,2.4),arc=.25);drag=scratches(L,60,15,.004,.012,(0.,1.3),arc=.02)
    dm=H-X
    lick=fbm(np.stack([X*150,np.cos(T)*5,np.sin(T)*5],-1),53,5,.6);side=.5+.5*np.cos(T-.9)
    soot=np.clip(smooth(lick*.9+smooth(dm,.0095,.0)*(.55+.30*side),.62,1.08),0,1)*out*(dm<.012);soot=soot*(.65+.5*mid);soot=np.maximum(soot,smooth(dm,.0009,.0002)*(.35+.6*mid)*out)
    ring=np.exp(-((np.hypot(R-.00238,0))/.00012)**2)*head;soot=np.maximum(soot,ring*(.45+.7*mid));soot=np.maximum(soot,(X<-H+.0024)*(X>-H+.0012)*smooth(mid,.40,.62)*.75);soot=np.clip(soot,0,1)*(1-.8*np.maximum(sc,sc2))
    isoot=inside*(.62+.38*smooth(mid*.6+big*.4,.35,.6))

    heat=np.exp(-((dm-.0068+(big-.5)*.004)/.0016)**2)*out;heat2=np.exp(-((dm-.0045+(big-.5)*.004)/.0014)**2)*out
    tarn=smooth(big*.65+mid*.35,.42,.66);spot=smooth(fine*.5+mid*.5,.64,.74)
    mx=lambda a,b,f:a*(1-f[...,None])+b*f[...,None]
    col=np.broadcast_to(np.array([.86,.63,.29]),X.shape+(3,));col=mx(col,np.array([.90,.83,.70]),prim*.55);col=mx(col,np.array([.48,.29,.10]),tarn*.62);col=mx(col,np.array([.62,.36,.12]),heat*.5);col=mx(col,np.array([.36,.25,.25]),heat2*.5)
    pol=np.clip(sc*.7+sc2*.7+drag*.45+smooth(draw,.56,.72)*.35*out,0,1);col=mx(col,np.array([.95,.78,.44]),pol);col=mx(col,np.array([.12,.075,.03]),spot*.6);col=mx(col,np.array([.028,.024,.021]),soot*.92);col=mx(col,np.array([.035,.029,.022]),isoot)
    rough=.16+.17*tarn+.38*soot+.42*isoot+.12*spot+.08*draw+.06*prim;metal=1-.85*np.maximum(smooth(soot,.3,.95),isoot*.8)
    h=3.2e-6*(draw-.5)*out+2.2e-6*(turn-.5)*head*(1-prim)+1.6e-6*(fine-.5)+7e-6*(mid-.5)-4e-6*sc-1.1e-5*sc2-4e-6*drag-3e-6*spot+4e-6*(soot+isoot)*fine

    for a,w,dp in((.7,.17,2.2e-5),(3.6,.12,1.6e-5)):
        g=np.exp(-((np.angle(np.exp(1j*(T-a))))/w)**4)*np.exp(-((R-.0047)/.00032)**4)*head*(R>.003);h=h-dp*g*(.7+.6*turn);col=mx(col,np.array([.95,.78,.44]),g*.6)
    save(srgb(col),D+'base.jpg');save(L.normal(h),D+'nor.jpg',95);save(np.stack([soot,rough,metal],-1),D+'rm.jpg',90)
def build():
    import bpy
    c=fresh('casing');me=lathe_mesh('casing',PR,320,None,.00012);v=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);x,y,z=v[:,0],-v[:,1],v[:,2];r=np.hypot(x,z)
    q=np.hypot(x-.00022,z+.00012);a=(y<-H+.0003)&(r<.0021);v[:,1]-=a*(.00042*np.clip(1-(q/.00088)**2,0,1)**.5-.00005*np.exp(-((q-.00100)/.00017)**2))
    m=smooth(y,.001,H);th=np.arctan2(z,x);dent=np.exp(-(np.angle(np.exp(1j*(th-2.2)))/.42)**2);k=1+m*(.012*np.cos(2*(th-.6))-.040*dent*m);v[:,0]*=k;v[:,2]*=k
    me.vertices.foreach_set('co',v.reshape(-1));me.materials.append(mapmat('旧黄铜',D+'base.jpg',D+'nor.jpg',D+'rm.jpg'));me.update();o=add(c,'casing',me);o['note']='口朝 -Y；躺平离地 0.0054';store('casing')
if __name__=='__main__':
    try:import bpy
    except ImportError:bake()
    else:build()
