"""V6: extended world coordinates and deterministic animated scenery."""
import math
import dunia as d
import mountain
import dance_world
import lobby_world
import city_forest
from stik import *
MAPS={'lobi','obby','arena','avatar_shop','cafe_game','tycoon','kota','hutan','dance'}
BOUNDS={m:(-6500,6500,-1800,1800) for m in MAPS}
BOUNDS['obby']=mountain.BOUNDS
BOUNDS['dance']=dance_world.BOUNDS
BOUNDS['lobi']=lobby_world.BOUNDS
COLS=[(245,100,110),(255,198,65),(85,210,145),(75,155,245),(170,110,240)]
def platforms():
    return [(i*420,-i*165,310 if i else 650) for i in range(19)]
def background(name,c,t,o):
    o = dict(o, sky_time=t)
    if name in ("kota","hutan"): return city_forest.background(name,c,t,o)
    if name=='lobi': return lobby_world.background(c,t,o)
    if name=='obby': return mountain.background(c,t,o)
    if name=='dance': return dance_world.background(c,t,o)
    d.langit(c,o); c.set_depth(.22)
    a,b,lo,hi=c.visible(400)
    if d.waktu_of(o)!='malam':
        for i in range(math.floor((a-t*22)/620),math.ceil((b-t*22)/620)+1):
            for j in range(math.floor(lo/650),math.ceil(hi/650)+1):
                d.awan(c,i*620+t*22,j*650-150+(i%3)*65,.85)
    c.set_depth(.48)
    a,b,_,_=c.visible(400)
    for i in range(math.floor(a/500),math.ceil(b/500)+1):
        if name=='obby':
            y=-((i%7)*280)-350
            d.blok(c,i*500,y,300,65,(135,175,210),studs=False)
        else:
            d.blok(c,i*500,0,340,240+(i%5)*85,(140,175,195),studs=False)
    c.set_depth(1)
    a,b,lo,hi=c.visible(500)
    if name=='obby':
        c.grad_v(a,0,b,max(1500,hi),(255,155,65),(205,50,35),24)
        for i,(x,y,w) in enumerate(platforms()):
            if a-w<=x<=b+w and lo-100<=y<=hi+100:
                d.blok(c,x,y+55,w,55,COLS[i%5])
                if i%4==0:
                    c.rect(x-5,y-160,x+5,y,ABU_TUA,3,OUT)
                    c.poly([(x+5,y-160),(x+105,y-130),(x+5,y-100)],(80,225,135),3,OUT)
                    d.papan_nama(c,x,y-220,230,48,'START' if i==0 else 'CHECKPOINT',PUTIH,26)
        for i in (3,7,11,15):
            x=i*420+210; y=-i*165-75+35*math.sin(t*1.8+i)
            if a<x<b: d.blok(c,x,y+25,90,25,(240,240,245),studs=False)
    else:
        indoor=name in ('avatar_shop','cafe_game')
        if indoor: c.grad_v(a,min(lo,-1800),b,0,(220,235,245),(180,200,215),24)
        ground=(80,170,80) if name in ('hutan','tycoon') else (145,165,185)
        c.grad_v(a,0,b,max(1800,hi),terang(ground,.08),gelap(ground,.15),24)
        c.line([(a,0),(b,0)],OUT,4)
        for i in range(math.floor(a/190),math.ceil(b/190)+1):
            for y in (35,110,210,350,550,800,1100,1450):
                c.ell(i*190,y,24,9,terang(ground,.2),2,gelap(ground,.2))
        for i in range(math.floor(a/850),math.ceil(b/850)+1):
            x=i*850; col=COLS[i%5]
            if name=='lobi':
                if i==0: d.blok(c,x,0,550,35,(75,200,180)); d.papan_nama(c,x,-650,400,65,'GAME HUB',PUTIH,40)
                else:
                    d.portal_game(c,x,col,['OBBY','TYCOON','ARENA','SHOP','CAFE','CITY'][i%6])
                    for j in range(4):
                        yy=-70-((t*100+j*95)%360); c.ell(x+math.sin(j*3+i)*70,yy,7,7,(255,255,255,180))
            elif name=='hutan':
                d.pohon_blok(c,x,1.3); d.pohon_blok(c,x+310,.8); d.blok(c,x+180,0,120,65,(150,160,175))
            elif name=='tycoon':
                d.blok(c,x-220,0,300,350,col); d.blok(c,x+120,0,360,45,ABU_TUA)
                for j in range(3): d.blok(c,x-50+((t*100+j*120)%330),-45,55,55,KUNING)
                d.papan_nama(c,x,-450,280,55,'FACTORY',PUTIH,32)
            elif name=='avatar_shop':
                d.blok(c,x,0,650,80,col); c.rect(x-325,-500,x+325,-80,(235,245,250),4,OUT)
                for dx in (-190,0,190): d.blok(c,x+dx,-80,110,160,col); c.ell(x+dx,-285,43,43,(245,215,185),3,OUT)
                d.papan_nama(c,x,-570,500,60,['OUTFIT','AVATAR','ACCESSORIES'][i%3],PUTIH,35)
            elif name=='cafe_game':
                d.jendela(c,x,-600,350,300,o)
                if not o.get("furniture_backdrop",True):
                    pass
                elif o.get("world_scale") in ("v13.1","v13.1-r2"):
                    from world_scale import H, FURNITURE
                    width, height = FURNITURE["meja"][:2]
                    d.blok(c,x,0,.23*H,height*H,(130,90,70))
                    d.blok(c,x,-height*H,width*H,23,(235,190,140))
                else:
                    d.blok(c,x,0,80,150,(130,90,70)); d.blok(c,x,-150,300,35,(235,190,140))
                d.papan_nama(c,x,-680,350,55,'BLOCK CAFE',PUTIH,32)
            else:
                h=350+(i%4)*90; d.blok(c,x,0,620,h,col); c.rect(x-55,-150,x+55,0,(70,85,110),4,OUT)
                for dx in (-210,0,210): c.rect(x+dx-40,-h+65,x+dx+40,-h+145,(230,245,255),3,OUT)
                d.papan_nama(c,x,-h-65,430,60,(['BLUE TEAM','RED TEAM'][i%2] if name=='arena' else ['CAFE','SHOP','HOTEL','PLAZA'][i%4]),PUTIH,35)
        if name=='kota':
            c.rect(a,280,b,600,(72,76,86))
            for i in range(math.floor(a/350),math.ceil(b/350)+1): c.rect(i*350,430,i*350+170,445,KUNING)
            for i in range(math.floor((a-t*170)/1100),math.ceil((b-t*170)/1100)+1):
                x=i*1100+t*170; d.blok(c,x,405,220,80,COLS[i%5]); d.blok(c,x,325,110,55,(180,220,245)); c.ell(x-70,405,24,24,ABU_TUA); c.ell(x+70,405,24,24,ABU_TUA)
    d.tint(c,o)
