"""render script"""
L=6.10;W=1.90;H=1.91
NOSE=3.05;TAIL=-3.05
AXF=2.10;AXR=-1.60;TRACK=1.62
TYRE_R=.3815;TYRE_W=.235;RIM_R=.2286
ARCH_R=.425
SILL_Z=.30;BELT_Z=1.08
HOOD_Z=(1.01,1.10)
COWL=(1.845,1.11);WS_TOP=(1.027,1.564)
ROOF_Y=(.20,-2.35)
DOOR_F=(1.585,.28)
DOOR_R=(.28,-.66)
SIDE_WIN_R=(-.76,-2.62)
REAR_DOOR=dict(x=.66,z=(.62,1.70),y=-2.99,hinge=(-.68,-2.97))
DECK=dict(z=.691,x=.60,y=(.05,-2.855),top=1.80)
TAIL_LAMP=dict(x=(.705,.872),z=(.72,1.42))
HEAD_LAMP=dict(x=(.52,.878),z=(.70,.885),y=2.86)
BUMP_R=dict(z=(.30,.61));BUMP_F=dict(z=(.24,.62))

ROOT='HEARSE_ROOT';BODY='HEARSE_BODY'
PIVOTS={'DOOR_FL':'z','DOOR_FR':'z','DOOR_RL':'z','DOOR_RR':'z','DOOR_REAR':'z','STEER_FL':'z','STEER_FR':'z','WHEEL_FL':'x','WHEEL_FR':'x','WHEEL_RL':'x','WHEEL_RR':'x','WIPER_L':'','WIPER_R':''}

MAT=('H_paint','H_chrome','H_glass_clear','H_glass_dark','H_rubber','H_plastic','H_lens_red','H_lens_clear','H_alloy','H_tyre')

LIGHT_PROPS=('head','drl','tail','brake','reverse','turn_l','turn_r','plate','cabin')
PLATE_TEXT='LVRY 0213'
