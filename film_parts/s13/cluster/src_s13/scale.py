import bpy
for n in('地面','左墙','前墙左','门扇','踏板','踏板.003','踢板','防滑条','铁柱','梁.002','灯架','灯管','灯管.002','灯脚','灯管端','排水管','消防管','铜管','门闩条','插销','旋钮','猫眼','拉手','门外拉手','扶手','扶手架','楼梯左墙','门框','梯墙','立管','梁','管卡','踢脚钢板','门外锁','监视器','合页','条帘'):
    o=bpy.data.objects.get(n)
    if o:print(n,o.type,'loc',[round(x,3) for x in o.location],'rot',[round(x,3) for x in o.rotation_euler],'sc',[round(x,3) for x in o.scale],'pinv',[round(x,3) for x in o.matrix_parent_inverse.translation] if o.parent else '','bb',[round(x,3) for x in o.bound_box[0]],[round(x,3) for x in o.bound_box[6]],'smooth',o.data.polygons[0].use_smooth if o.type=='MESH' else (o.data.bevel_depth,[[round(q,3) for q in p.co] for s in o.data.splines for p in (s.bezier_points or s.points)]))
