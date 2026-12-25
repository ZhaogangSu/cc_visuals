"""render script"""
import bpy,os
from bridge_fx import G,D,_img,_mix,_noise,_fogmat
def road(wetness=1.,snow_=1.):
    """render script"""
    m=D.materials['桥面雪泥'];t=m.node_tree;at=next((n.attribute_name for n in t.nodes if n.type=='ATTRIBUTE'),m.get('雪属性',''));m['雪属性']=at;t.nodes.clear();g=G(t)
    if m.get('雾'):del m['雾']
    P=g.n('ShaderNodeNewGeometry','Position');x=g.xyz(P);X,Y=x[0],x[1];mul=lambda a,b:g.m('MULTIPLY',a,b);add=lambda a,b:g.m('ADD',a,b);sub=lambda a,b:g.m('SUBTRACT',a,b);ab=lambda a:g.m('ABSOLUTE',a);lt=lambda a,b:g.m('LESS_THAN',a,b)
    u1=g.v('SCALE',P,scale=1/3.1);u2=g.v('ADD',g.v('SCALE',g.n('ShaderNodeVectorRotate',_set={'rotation_type':'Z_AXIS'},Vector=P,Angle=.9),scale=1/4.7),(.37,.61,0.))
    k=g.mr(_noise(g,P,.23),.42,.58);A=_mix(g,k,_img(g,'asphalt_02_diffuse.jpg',u1),_img(g,'asphalt_02_diffuse.jpg',u2));Rg=_mix(g,k,_img(g,'asphalt_02_rough.jpg',u1,True),_img(g,'asphalt_02_rough.jpg',u2,True));H=_mix(g,k,_img(g,'asphalt_02_displacement.jpg',u1,True),_img(g,'asphalt_02_displacement.jpg',u2,True))
    H=g.xyz(H)[0];Rg=g.xyz(Rg)[0];big=_noise(g,P,.11,4.);mid=_noise(g,P,.9,5.,.65);fine=_noise(g,P,17.,3.)

    ax=ab(X);lane=g.m('MINIMUM',g.m('MINIMUM',ab(sub(ax,2.5)),ab(sub(ax,5.8))),ab(sub(ax,9.3)));wob=mul(sub(_noise(g,g.comb(0.,Y,0.),.05,1.),.5),.5);wan=mul(sub(_noise(g,g.comb(mul(g.m('ROUND',mul(X,.3)),3.),mul(Y,.09),7.),1.,3.,.5),.5),.9);ragged=mul(sub(_noise(g,g.comb(mul(X,1.6),mul(Y,.5),2.),1.,5.,.62),.5),.40);brk=g.mr(_noise(g,g.comb(mul(X,.35),mul(Y,.055),9.),1.,3.,.55),.32,.50);rut=mul(g.mr(add(ab(sub(add(lane,wan),.85)),ragged),.04,.40,1.,0.),mul(brk,.85))
    col=_mix(g,1.,A,(.40,.41,.43),'MULTIPLY');col=_mix(g,mul(g.mr(big,.35,.7),.45),col,(.030,.030,.032));col=_mix(g,mul(rut,.25),col,(.050,.050,.052))

    li=g.m('FLOOR',g.m('DIVIDE',add(X,14.2),3.4));cy=g.m('FLOOR',g.m('DIVIDE',Y,17.));wn=g.n('ShaderNodeTexWhiteNoise',None,_set={'noise_dimensions':'3D'},Vector=g.comb(li,cy,3.));rr=g.xyz(wn.outputs['Color']);fy=sub(g.m('DIVIDE',Y,17.),cy);fx=sub(g.m('DIVIDE',add(X,14.2),3.4),li);jit=mul(sub(mid,.5),.03)
    dx=sub(ab(sub(add(fx,jit),.5)),g.mr(rr[1],0,1,.20,.46));dy=sub(ab(sub(add(fy,mul(jit,.3)),.5)),g.mr(rr[2],0,1,.05,.40));dd=g.m('MAXIMUM',mul(dx,3.4),mul(dy,17.));on=lt(wn.outputs['Value'],.34);patch=mul(on,g.mr(dd,-.01,.01,1.,0.));seam=mul(on,g.mr(ab(dd),.02,.06,1.,0.))
    col=_mix(g,mul(patch,.75),col,_mix(g,lt(rr[0],.5),(.075,.074,.070),(.020,.020,.022)))

    cr=ab(sub(_noise(g,g.v('MULTIPLY',P,(1.,.35,1.)),.16,3.,.5),.5));tar=g.m('MAXIMUM',mul(g.mr(cr,.0014,.0030,1.,0.),g.mr(big,.5,.55)),seam);col=_mix(g,mul(tar,.9),col,(.006,.006,.007))

    dash=lt(g.m('MODULO',add(Y,12192.),12.192),3.05);ln=lambda c,w:g.mr(ab(sub(ax,c)),w,w+.012,1.,0.);line=add(add(ln(11.1,.075),ln(.9,.075)),mul(dash,add(ln(7.5,.075),ln(4.1,.075))));line=mul(line,mul(g.mr(add(mul(H,.5),mul(mid,.6)),.42,.62),1.));col=_mix(g,line,col,(.62,.62,.57))

    jy=ab(sub(g.m('MODULO',add(Y,30.48*400+15.24),30.48),15.24));joint=lt(jy,.17);gap=mul(joint,lt(ab(sub(jy,mul(g.m('PINGPONG',X,.09),.9))),.013))

    salt=mul(mul(g.mr(mid,.44,.72),g.mr(H,.35,.75)),sub(1.,mul(rut,.75)));salt=mul(salt,.42);col=_mix(g,salt,col,(.30,.30,.30))

    streak=_noise(g,g.comb(mul(X,7.),mul(Y,.06),4.),1.,4.,.55);long_=_noise(g,g.comb(mul(X,.5),mul(Y,.03),0.),1.,3.,.5)
    pud=mul(mul(rut,g.mr(add(long_,mul(sub(streak,.5),.5)),.30,.62,.35,1.)),sub(1.,mul(joint,.7)));damp=g.m('MAXIMUM',rut,g.mr(add(mul(big,.6),mul(mid,.4)),.42,.62,.08,.75))
    col=_mix(g,mul(damp,.8),col,_mix(g,1.,col,(.30,.30,.32),'MULTIPLY'))
    r=add(mul(Rg,.55),.40);r=g.mr(damp,0,1,r,add(.24,mul(streak,.16)),False);r=g.mr(pud,0,1,r,.085,False);r=g.mr(tar,0,1,r,.24,False)
    col=_mix(g,joint,col,(.10,.095,.09));col=_mix(g,gap,col,(.002,.002,.002));r=g.mr(joint,0,1,r,add(.22,mul(mid,.35)),False)

    sn=g.n('ShaderNodeAttribute','Factor',_set={'attribute_name':at}) if at else 0.;S1=_img(g,'snow_03_diffuse.jpg',g.v('SCALE',P,scale=1/1.7));SH=g.xyz(_img(g,'snow_03_displacement.jpg',g.v('SCALE',P,scale=1/1.7),True))[0]

    slush=mul(sub(1.,rut),g.mr(add(mul(mid,.55),mul(_noise(g,g.v('MULTIPLY',P,(1.,.4,1.)),.5,4.,.6),.6)),.40,.62));slush=mul(slush,mul(sub(1.,mul(line,1.1)),.90));slush=mul(slush,sub(1.,mul(joint,.8)))
    edge=g.mr(ab(X),10.7,11.9);sv=add(mul(slush,.44),mul(edge,add(mul(sn,snow_),mul(add(SH,mid),.25))));sm=g.mr(sv,.13,.30);sc=_mix(g,1.,S1,(.80,.82,.86),'MULTIPLY');dirt=g.mr(sv,.45,1.3,.62,.25);sc=_mix(g,mul(dirt,g.mr(mid,.3,.62,.55,1.)),sc,(.055,.050,.046));col=_mix(g,sm,col,sc);r=g.mr(sm,0,1,r,g.mr(dirt,.2,.9,.62,.32),False)
    h=add(mul(H,mul(.009,sub(1.,mul(pud,.93)))),mul(patch,.004));h=add(h,mul(gap,-.03));h=add(h,mul(tar,.003));h=g.mr(sm,0,1,h,add(.012,mul(SH,.055)),False);h=add(h,mul(mul(pud,fine),.0004))
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(col,b.inputs['Base Color']);g.put(b.inputs['Roughness'],r);b.inputs['IOR'].default_value=1.42;g.put(b.inputs['Metallic'],mul(joint,.6));g.put(b.inputs['Normal'],g.n('ShaderNodeBump',Height=h,Strength=.9,Distance=1.))
    t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';_fogmat(m);return m
