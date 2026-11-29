import math
from stik import OUT

def draw(kind,c,f,s,t,warna=None,on=True,**kw):
    col=tuple(warna or (115,160,181)); dark=(65,73,85); white=(235,239,239); wood=(184,144,105); glass=(167,211,226)
    def box(x,y,w,h,color):
        c.poly([f(x,y),f(x+w,y),f(x+w,y+h),f(x,y+h)],color,3*s,OUT)
    def line(a,b,color=dark,w=5): c.line([f(*a),f(*b)],color,w*s,False)
    def disk(x,y,r,color): c.ell(*f(x,y),r*s,r*s,color,3*s,OUT)
    def poly(pts,color): c.poly([f(*p) for p in pts],color,3*s,OUT)
    if kw.get("scale_vehicle"):
        from world_scale import draw_vehicle
        draw_vehicle(kind,c,f,s,t,warna,kw.get("bergerak",False))
        return
    if kind in ('mobil','bus','truk','sepeda','motor'):
        if kind in ('sepeda','motor'):
            for x in (-105,105): disk(x,-40,40,dark); disk(x,-40,30,white)
            for a,b in [((-105,-40),(0,-40)),((0,-40),(-30,-115)),((-30,-115),(-105,-40)),((0,-40),(70,-115)),((70,-115),(105,-40))]: line(a,b,col,9)
            line((-50,-115),(-10,-115),dark,10); line((70,-115),(65,-145)); line((50,-145),(85,-145))
            if kind=='motor': box(-65,-105,100,48,col)
            wheels=(-105,105); r=30
        else:
            w=320 if kind=='mobil' else 440; h=125 if kind=='mobil' else 205
            box(-w/2,-h,w,h-30,col)
            if kind=='mobil': poly([(-110,-125),(-65,-195),(65,-195),(120,-125)],col); box(-58,-182,52,48,glass); box(8,-182,52,48,glass)
            elif kind=='bus':
                for x in range(-195,160,75): box(x,-185,58,85,glass)
            else: box(-205,-240,270,160,wood); box(85,-185,105,65,glass)
            box(w/2-25,-90,22,22,(250,224,151)); box(-w/2,-90,15,22,(199,87,83)); wheels=(-w*.32,w*.32); r=35
            for x in wheels: disk(x,-35,35,dark); disk(x,-35,21,white)
        for x in wheels:
            for i in range(4):
                a=t*5+i*math.pi/2 if kw.get('bergerak') else i*math.pi/2
                line((x,-r),(x+math.cos(a)*r*.5,-r+math.sin(a)*r*.5),dark,3)
    elif kind in ('sofa','kasur','meja','kursi','lemari','tv','kulkas','komputer'):
        if kind=='sofa': box(-150,-160,300,110,col); box(-165,-85,330,65,col); box(-165,-115,45,95,col); box(120,-115,45,95,col); box(-140,-20,25,20,wood); box(115,-20,25,20,wood)
        elif kind=='kasur': box(-180,-80,360,65,wood); box(-180,-155,25,140,wood); box(-150,-105,320,45,white); box(-50,-105,220,55,col); box(-150,-115,80,30,white)
        elif kind in ('meja','kursi'):
            w=260 if kind=='meja' else 100; h=140 if kind=='meja' else 90
            box(-w/2,-h,w,22,wood); box(-w/2+10,-h+22,18,h-22,wood); box(w/2-28,-h+22,18,h-22,wood)
            if kind=='kursi':
                box(-50,-205,22,115,wood)
                box(-50,-205,34 if kw.get("seat_profile") else 100,60,col)
        elif kind in ('lemari','kulkas'):
            box(-95,-290,190,290,wood if kind=='lemari' else white); line((0,-290),(0,0)) if kind=='lemari' else line((-95,-195),(95,-195)); box(-15,-165,8,50,dark); box(8,-165,8,50,dark)
        else: box(-130,-180,260,150,dark); box(-118,-168,236,126,glass if on else (38,44,52)); box(-15,-30,30,20,dark); box(-60,-10,120,10,dark)
    elif kind=='tenda': poly([(-170,0),(0,-230),(170,0)],col); poly([(-65,0),(0,-160),(65,0)],dark); line((0,-230),(0,-160),white)
    elif kind in ('tablet','kamera','mikrofon','senter','kompas'):
        if kind=='tablet': box(-48,-65,96,130,dark); box(-40,-55,80,110,glass)
        elif kind=='kamera': box(-55,-35,110,70,dark); box(-35,-48,38,13,dark); disk(8,0,25,glass); disk(8,0,12,dark)
        elif kind in ('mikrofon','senter'): box(-12,-15,24,65,dark); disk(0,-25,22,col if kind=='mikrofon' else white)
        else: disk(0,0,40,wood); disk(0,0,32,white); poly([(0,-28),(10,10),(-10,10)],(190,75,75)); poly([(0,28),(10,-10),(-10,-10)],dark)
    elif kind in ('burger','pizza','es_krim','botol'):
        if kind=='burger': box(-45,-15,90,20,(111,72,49)); box(-45,-25,90,10,(100,155,82)); poly([(-45,-25),(-32,-45),(32,-45),(45,-25)],wood); box(-43,5,86,18,wood)
        elif kind=='pizza': poly([(-45,-35),(45,-35),(0,55)],(241,197,105)); line((-45,-35),(45,-35),wood,10); disk(-12,-15,8,(180,72,63)); disk(12,0,8,(180,72,63))
        elif kind=='es_krim': poly([(-24,0),(24,0),(0,65)],wood); disk(0,-17,29,(228,166,180))
        else: box(-20,-42,40,85,glass); box(-12,-55,24,13,col); box(-20,-10,40,30,white)
    elif kind=='sapu': line((0,-90),(0,35),wood,9); poly([(-12,20),(12,20),(35,65),(-35,65)],wood)
    else:
        box(-45,-42,90,84,wood if kind=='kardus' else col)
        if kind=='kardus': line((0,-42),(0,42),white,8)
        else: line((-20,-42),(-20,-65)); line((-20,-65),(20,-65)); line((20,-65),(20,-42)); box(-32,-10,64,35,white)
        if kind=='koper': disk(-30,48,8,dark); disk(30,48,8,dark)

def register(reg):
    for kind in 'mobil bus sepeda motor truk sofa kasur meja kursi lemari tv kulkas tablet kamera mikrofon komputer burger pizza es_krim botol ransel senter tenda kompas koper kardus sapu tas_belanja'.split():
        def fn(c,f,s,t,_kind=kind,**kw): draw(_kind,c,f,s,t,**kw)
        reg[kind]=fn
