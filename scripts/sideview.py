"""Articulated classic 2D profile, facing right in local coordinates."""
import math
from stik import *

def draw_profile(c, p, st):
    from tokoh import SIT_DROP, eks, expression, warna, kulit_of, _rr, _quad, _star, _ellpts, _head_shape
    s=st['s']*p['skala']; fl=-1 if st.get('hadap')=='kiri' else 1; x=st['x']; y=st['y']+st.get('hop',0)
    arm_state = st if st.get("arm_r2") else None
    if st.get("seat_constraint"):
        from interaction_polish import align_seat
        st = align_seat(st,-150,s)
    jump=st.get('jump_pose',0); phase=st.get('phase',0); amp=st.get('amp',0)
    lean=math.radians(st.get('lean',0)); sx,sy=st.get("squash",(1,1))
    v10 = st.get("v10", False)
    sit = st.get("sit", 0) if v10 else 0
    drop = sit * SIT_DROP + st.get("body_drop", 0)
    tilt = math.radians(st.get("tilt", 0)) if v10 else 0
    shift = st.get("head_shift", 0)
    sway = st.get("hair_sway", 0)
    bag = st.get("bag_sway", 0)
    head = False
    cl, sl = math.cos(lean), math.sin(lean)
    ch, sh = math.cos(tilt), math.sin(tilt)

    def T(a, b):
        if head and v10:
            b += 375
            a, b = shift + a * ch - b * sh, a * sh + b * ch - 375
        b += drop
        return (x + s * sx * fl * (a * cl - b * sl), y + s * sy * (a * sl + b * cl))

    def inverse(wx, wy):
        rx = (wx - x) / (s * sx * fl)
        ry = (wy - y) / (s * sy)
        return rx * cl + ry * sl, -rx * sl + ry * cl - drop
    def poly(pts,col,w=2): c.poly([T(*q) for q in pts],col,w*s,OUT)
    def box(a,b,w,h,col,r=5): poly(_rr(a,b,w,h,r),col)
    def ell(a,b,rx,ry,col,w=0): c.ell(*T(a,b),rx*s,ry*s,col,w*s,OUT)
    def line(pts,col,w=3): c.line([T(*q) for q in pts],col,w*s,False)
    def limb(a,b,w,col): poly(_quad(a,b,w,ext0=3,ext1=3),col)
    skin=kulit_of(p); shirt=warna(p.get('kemeja'),PUTIH); stripe=warna(p.get('kemeja_garis')); pants=warna(p.get('bawah_warna'),HITAM); shoe=warna(p.get('sepatu'),PUTIH); hair=warna(p.get('rambut_warna'),HITAM); r=p.get('rambut')
    c.bayang(x,st['y']+3*s,65*s,10*s,a=55)
    if p.get('ransel'):
        bag_color = warna(p["ransel"],PUTIH) if p.get("generated_character") and p["ransel"] is not True else PUTIH
        box(-57,-225,48,100,bag_color,15)
        box(-65,-204,30,43,terang(bag_color,.12) if p.get("generated_character") else (225,225,230),8)
    if p.get('tas_botol'): box(-65+bag,-235,38,108,PUTIH,12); box(-65+bag*.6,-252,27,24,PINK,5); box(-65+bag,-220,36,32,PINK,5)
    long=r in ('vanesa','nuy','mak','key','vivy')
    def lock(points, width, color):
        # Continuous tapered ribbon, with a strand highlight.
        # Catmull-Rom interpolation softens the angular strand silhouette.
        raw = [(xx + sway * clamp((yy + 390) / 230)**2
                + (shift * (1 - clamp((yy + 410) / 130)) if not head else 0), yy)
               for xx, yy in points]
        points = []
        for j in range(len(raw)-1):
            a,b,d,e=raw[max(0,j-1)],raw[j],raw[j+1],raw[min(len(raw)-1,j+2)]
            for k in range(6):
                t=k/6; points.append(tuple(.5*((2*b[z])+(-a[z]+d[z])*t+(2*a[z]-5*b[z]+4*d[z]-e[z])*t*t+(-a[z]+3*b[z]-3*d[z]+e[z])*t*t*t) for z in (0,1)))
        points.append(raw[-1])
        left=[]; right=[]
        for i,(xx,yy) in enumerate(points):
            w=width*(.95 if i==0 else max(.30,1-.75*i/(len(points)-1)))
            left.append((xx-w,yy)); right.append((xx+w,yy))
        poly(left+right[::-1],color,1.5)
        line([(xx-width*.22,yy) for xx,yy in points[:-1]],terang(color,.20),3)
    if long:
        if r=='vivy':
            lock([(-45,-438),(-91,-435),(-110,-390),(-104,-345),(-117,-300),(-105,-250),(-113,-205),(-91,-166)],32,hair)
        elif r=='key':
            lock([(-60,-419),(-88,-380),(-94,-325),(-91,-260),(-98,-195),(-85,-153)],25,gelap(hair,.12))
        else:
            wave=0 if r=='nuy' else 10
            lock([(-48,-435),(-76,-390),(-79-wave,-335),(-76+wave,-285),(-87-wave,-235),(-77,-185),(-60,-155)],39,hair)
    hands={}
    def leg(i):
        q=phase+i*math.pi; stride=math.sin(q)*52*amp; lift=max(0,-math.cos(q))*22*amp
        h=(0,-150); k=(stride*.55+ (18 if i else -12)*jump,-78-35*jump); f=(stride+(40 if i else -30)*jump,-5-lift-30*jump)
        if v10:
            fx, fy = st["feet"][i]
            fx = lerp(fx, 82 + i * 5, sit) + (2 * i - 1) * 9 * st["width"]
            f = inverse(x + fl * s * sx * fx, y + (fy - 8.5) * s * sy)
            k = (lerp((h[0] + f[0]) * .5 + 13 * jump, 83 + i * 5, sit),
                 lerp((h[1] + f[1]) * .5, -145, sit))
        if "seat_feet" in st:
            foot_x, foot_y = st["seat_feet"][i]
            f = inverse(foot_x, foot_y - 8.5 * s * sy)
        if "interaction_geometry" in st:
            st["interaction_geometry"].setdefault("foot_y", []).append(T(*f)[1] + 8.5*s*sy)
            st["interaction_geometry"]["hip_y"] = T(*h)[1]
        col=gelap(pants,.17) if i==0 else pants
        limb(h,k,49,col); limb(k,f,46,skin if p.get('celana_pendek') else col)
        if p.get('tambal'): box(k[0],k[1]-15,20,23,(111,164,123),2)
        if p.get('kaki_garis'): box(f[0],f[1]-25,46,7,HITAM,1)
        if p.get('motif_kucing'): ell(f[0]+8,f[1]-20,8,7,(150,104,76))
        if v10:
            foot_x, foot_y = T(*f)
            c.poly(_rr(foot_x + 10 * s * fl, foot_y - 4 * s * sy,
                       63 * s * sx, 25 * s * sy, 5 * s), shoe, 2 * s, OUT)
        else:
            box(f[0]+10,f[1]-4,63,25,shoe,5)
    def arm(i):
        q=phase+i*math.pi; a=-math.sin(q)*.75*amp+(.85 if i else -.65)*jump
        angles=st.get('arms',{}).get('R' if i else 'L',(0,0,'m'))
        if v10 or (not amp and not jump):
            a = math.radians(angles[0]) * .85
        elbow = math.radians(-angles[1]) * .75 if v10 or not jump else .65 * jump
        target = st.get("reach",{}).get("R" if i else "L")
        shift = 0 if target else st.get("shoulder_sway",0)*(2*i-1)
        sh=(0,-265+shift); el=(math.sin(a)*65,sh[1]+math.cos(a)*65); b=a+elbow; h=(el[0]+math.sin(b)*63,el[1]+math.cos(b)*63)
        if arm_state is not None:
            from arm_rig import projected_arm
            rig = projected_arm(arm_state,s,"R" if i else "L")
            sh,el,h = (inverse(*rig[key]) for key in ("shoulder","elbow","tip"))
        elif v10:
            from animation import reach_arm
            el, h = reach_arm(sh, el, h, 65, 63, st["reach"]["R" if i else "L"], inverse, -1)
        col=gelap(shirt,.18) if i==0 else shirt
        limb(sh,el,40,skin if p.get('tanpa_lengan') else col); limb(el,h,37,col if p.get('lengan')=='panjang' else skin)
        if stripe and not p.get('tanpa_lengan'):
            for u in (.25,.65):
                v=(sh[0]+(el[0]-sh[0])*u,sh[1]+(el[1]-sh[1])*u); box(*v,35,9,stripe,1)
        ell(*h,18,17,skin,1)
        if arm_state is not None:
            hands["R" if i else "L"] = rig
            return
        hands['R' if i else 'L']={'pos':T(*h),'ang':math.atan2((h[1]-el[1]),fl*(h[0]-el[0])),'elbow':T(*el)}
    leg(0); arm(0); leg(1)
    box(0,-221,91,145,shirt,8)
    if stripe:
        for yy in range(-280,-155,23): box(0,yy,86,10,stripe,1)
    if p.get("component_uniform"):
        from character_creator import draw_component
        draw_component(c,p,T,s,"component_uniform","side")
    if p.get('hoodie'): box(-35,-282,54,37,shirt,12)
    if p.get('dasi'): box(40,-238,10,68,warna(p['dasi']),2)
    if p.get('bawah')=='rok': box(0,-143,100,58,pants,5)
    if p.get('kelinci'):
        kc = warna(p.get('kelinci_warna'), PUTIH)
        line([(-18, -282), (43 + bag, -184)], PUTIH, 7)
        ell(49 + bag, -177, 22, 25, kc, 1)
        ell(49 + bag, -202, 20, 17, kc, 1)
        for ear in (40, 56):
            ell(ear + bag, -225, 7, 17, kc, 1)
        ell(56 + bag, -204, 2, 3, HITAM)
    if p.get('stroberi'):
        line([(-15, -280), (48 + bag, -185)], MERAH, 5)
        ell(48 + bag, -177, 25, 30, MERAH, 2)
        ell(48 + bag, -205, 17, 7, HIJAU)
        for dx, dy in [(-9, -9), (8, 0), (-4, 12)]:
            ell(48 + bag + dx, -177 + dy, 2, 3, PUTIH)
    arm(1)
    head = True
    poly(_head_shape(0,-375,139,158),skin)
    # profile silhouette: only one eye, nose and mouth at front edge
    poly([(62,-375),(76,-359),(63,-350)],skin,1)
    if v10:
        ex = expression(st)
        blink = st["blink"]
        lx, ly = st["look"]
        eye_open = {"half": .53, "wide": 1.15, "dot": .75,
                    "arc_up": .15, "arc_dn": .12, "wink": .22}
        height = sum(eye_open.get(eks(name)["eyes"], 1) * amount
                     for name, amount in st["face"].items())
        lid = height * (1 - .94 * blink)
        ell(45, -381, 14, 17 * lid, PUTIH)
        ell(50 + 2 * lx, -381 + 2 * ly * lid, 8, 12 * lid, warna(p.get('mata_warna'), HITAM))
        ell(52 + 2 * lx, -381 - 4 * lid, 3, 4 * lid, PUTIH)
        brow = ex.get("brow", (0, 0, 0))
        if any(brow):
            line([(30, -403 + brow[0] * .2), (57, -405 - 5 * brow[2])], HITAM, 3)
        talk = st["talk"] or 0
        mouth_shape = {"smile": 4, "grin": 5, "smirk": 4, "frown": -5, "pout": -3, "wave": -2}
        curve = sum((3 if name == "senang" else mouth_shape.get(eks(name)["mouth"], 0)) * amount
                    for name, amount in st["face"].items())
        opening = sum((eks(name).get("open", .55) if eks(name)["mouth"] in
                       ("open", "grin", "o", "yawn", "wave_o") and name != "senang" else 0) * amount
                      for name, amount in st["face"].items())
        if st.get("viseme"):
            opening = 0
            curve = 0
        if max(talk, opening) > .1:
            ell(59, -333, 6, 2 + 9 * max(talk, opening), MERAH_TUA)
        else:
            line([(52, -334), (59, -334 + curve), (65, -335)], HITAM, 3)
    else:
        if st.get('blink',0)>.5: line([(35,-381),(54,-381)],HITAM,3)
        else:
            ell(45,-381,14,17,PUTIH); ell(50,-381,8,12,warna(p.get('mata_warna'),HITAM)); ell(52,-385,3,4,PUTIH)
        if st.get('talk') is not None and st['talk']>.12: ell(60,-333,6,4+8*st['talk'],MERAH_TUA)
        else: line([(52,-333),(65,-334)],HITAM,3)
    if r not in (None,'botak') and not p.get('hijab'):
        # Base scalp coverage follows the same rounded crown as the face.
        crown=_head_shape(-3,-379,153,174)[38:]
        poly(crown+[(73,-402),(35,-419),(-8,-402),(-25,-365),(-60,-340),(-79,-375)],hair,0)
    if long and not p.get('hijab'):
        # Crown and nape overlay the head; the eye and nose remain unobstructed.
        outer=[(-73,-321),(-85,-350),(-87,-400),(-80,-435),(-59,-455),(-28,-466),(8,-466),(40,-455),(62,-439),(72,-417)]
        if r in ('nuy','key'):
            fringe=[(66,-403),(48,-405),(32,-402),(16,-406),(0,-402),(-12,-407),(-17,-378),(-26,-347),(-40,-320)]
        else:
            fringe=[(64,-407),(48,-421),(30,-436),(12,-438),(2,-415),(-10,-391),(-21,-365),(-35,-338),(-48,-319)]
        poly(outer+fringe,hair,1.6)
        for offset in (0,12,24):
            line([(-57+offset,-445),(-69+offset,-418),(-65+offset,-382),(-54+offset,-348)],terang(hair,.15+offset*.003),2.5)
        if r=='nuy':
            lock([(-31,-416),(-25,-369),(-24,-315),(-17,-260),(-12,-205),(-20,-174)],22,hair)
            for xx in (5,23,42): line([(xx-5,-450),(xx,-425),(xx,-409)],gelap(hair,.15),2)
        elif r=='key':
            lock([(-48,-410),(-55,-370),(-62,-315),(-56,-260),(-65,-205),(-57,-155)],25,hair)
            ell(-48,-410,10,9,gelap(hair,.3),1)
        elif r=='mak':
            lock([(-26,-421),(-22,-381),(-13,-342),(4,-305),(-9,-272),(5,-239),(-7,-205),(5,-172)],27,hair)
        elif r=='vivy':
            lock([(-29,-421),(-20,-382),(-28,-344),(-13,-310),(-22,-277),(-8,-242)],20,hair)
            ell(-64,-438,12,9,gelap(hair,.25),1)
        else:
            lock([(-30,-421),(-19,-380),(-29,-340),(-12,-300),(-22,-263),(-9,-222),(-18,-183)],25,hair)
    elif r not in ('botak',None) and not p.get('hijab'):
        poly([(-72,-385),(-79,-429),(-48,-457),(24,-459),(64,-436),(70,-398),(48,-410),(36,-389),(18,-421),(-5,-398),(-28,-420),(-35,-365),(-60,-350)],hair)
        line([(-60,-430),(-20,-447),(23,-442)],terang(hair,.2),4)
    if not p.get('hijab'):
        if r=='keriting':
            for a,b in [(-55,-425),(-30,-449),(0,-455),(30,-450),(54,-430),(-67,-398)]: ell(a,b,23,22,hair,1)
        elif r=='jambul': poly([(-48,-431),(-20,-470),(20,-480),(62,-455),(45,-420)],hair)
        elif r=='bob':
            poly([(-75,-323),(-84,-360),(-85,-410),(-67,-445),(-35,-460),(10,-462),(45,-449),(67,-425),(69,-404),(35,-410),(12,-426),(-9,-398),(-15,-350),(-22,-319),(-47,-309)],hair,1.5)
            line([(-57,-438),(-65,-398),(-59,-355),(-47,-323)],terang(hair,.22),3)
        elif r=='rapi': box(-5,-439,125,34,hair,12)
    if p.get('hijab'):
        hj=warna(p['hijab']); hd=warna(p.get('hijab_tua'),gelap(hj,.15))
        poly([(-70,-330),(-85,-397),(-65,-445),(-25,-460),(28,-455),(62,-429),(65,-410),(25,-419),(-5,-396),(-12,-348),(35,-312),(43,-280),(-35,-265),(-78,-295)],hj)
        line([(-60,-416),(-65,-355),(-40,-310),(25,-286)],hd,5)
    if p.get("component_hair") or p.get("component_face"):
        from character_creator import draw_component
        for slot in ("component_hair","component_face"):
            draw_component(c,p,lambda a,b:T(a,b-375),s,slot,"side")
    if p.get("generated_character") and p.get("peci"):
        poly([(-73,-431),(-64,-488),(37,-495),(66,-478),(70,-431)],HITAM)
    if p.get('kumis'): ell(56,-346,13,5,hair)
    if p.get('bulu_mata') and st.get('blink',0)<=.5: line([(52,-395),(60,-401)],HITAM,2)
    if p.get('headphone'): ell(-26,-382,25,33,(52,52,60),2); line([(-45,-407),(-40,-449),(3,-464),(36,-447)],HITAM,8)
    if p.get('kuping_kucing'): poly([(-42,-449),(-40,-479),(-12,-456)],HITAM)
    if p.get('topi'):
        box(-4,-447,145,49,warna(p['topi']),18); box(58,-427,89,12,warna(p['topi']),5)
        if p.get('topi_bintang'): poly(_star(29,-448,12),warna(p['topi_bintang']))
        if p.get('topi_coret') or p.get('topi_emblem'): line([(-8,-454),(5,-440),(17,-454)],(70,70,80),3)
    if p.get('kacamata'):
        box(47, -380, 39, 28, HITAM, 4)
        box(47, -380, 31, 20, skin, 3)
        ell(52, -380, 6, 9 * lid if v10 else 9, HITAM)
        line([(28, -384), (-24, -390)], HITAM, 4)
    if r=='vanesa': poly(_star(18,-432,13),(200,200,210)); poly(_star(-5,-437,10),(200,200,210))
    if p.get('pita'): poly([(-12,-449),(-49,-475),(-49,-437),(-12,-449),(22,-475),(22,-437)],warna(p['pita']))
    if p.get('kacamata_kepala'): box(36,-435,50,18,MERAH,5); box(36,-435,38,10,HITAM,3)
    if p.get('jepit_bunga'): ell(7,-416,9,9,MERAH)
    return hands
