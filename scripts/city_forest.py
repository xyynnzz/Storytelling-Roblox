"""V9.5: connected city and forest districts in world coordinates."""
import math
import dunia as d
from stik import *
BOUNDS=(-6500,6500,-1800,1800)

def background(name,c,t,o):
    city=name=='kota'; d.langit(c,o); c.set_depth(.25)
    a,b,_,_=c.visible(500)
    for i in range(math.floor(a/650)-1,math.ceil(b/650)+2):
        if d.waktu_of(o)!='malam': d.awan(c,i*650+(t*14)%650,-720+(i%3)*90,1.1)
    c.set_depth(.48); a,b,_,_=c.visible(500)
    for i in range(math.floor(a/420),math.ceil(b/420)+1):
        x=i*420
        if city:
            h=220+(i%5)*85; c.rect(x-180,-h,x+180,0,(145,173,188))
            for j in range(3): c.rect(x-125+j*90,-h+45,x-75+j*90,-h+95,(195,215,224))
        else:
            c.poly([(x-380,0),(x,-420-(i%4)*100),(x+380,0)],(125,166,149))
    c.set_depth(1); a,b,lo,hi=c.visible(600)
    c.grad_v(a,0,b,max(1800,hi),(183,192,190) if city else (119,165,103),(136,151,153) if city else (80,125,77),24)
    def sign(x,y,label,w=500):
        c.rect(x-w/2,y-35,x+w/2,y+35,(67,91,103),3,(100,130,137),r=8); c.text(x,y,label,32,PUTIH,'judul')
    def visible(x,w=700):return a-w<x<b+w
    if city:
        from world_scale import REVISION_2, SCALE_MODES
        calibrated = o.get("world_scale") in SCALE_MODES
        if calibrated:
            from world_scale import REFERENCE
        road_end = 205+REFERENCE["road_width"] if calibrated else 570
        stripe = (205+road_end)/2 if calibrated else 380
        c.rect(a,30,b,205,(205,211,208)); c.rect(a,205,b,road_end,(76,85,94)); c.rect(a,road_end,b,road_end+30,(220,217,199))
        for i in range(math.floor(a/330),math.ceil(b/330)+1):c.rect(i*330,stripe,i*330+155,stripe+12,(237,221,159))
        for x,w,h,col,label in [(-5400,900,420,(206,188,166),'RESIDENTIAL'),(-4000,850,470,(180,200,210),'APARTMENTS'),(-2500,950,430,(210,187,176),'MARKET'),(-1000,850,380,(186,207,192),'BLOCK CAFE'),(1700,1000,560,(177,194,211),'CITY HALL'),(3200,850,420,(214,201,176),'LIBRARY'),(5200,950,490,(187,200,213),'STATION')]:
            if not visible(x,w):continue
            d.blok(c,x,0,w,h,col,studs=False); d.blok(c,x,-h,w+40,42,(100,124,139),studs=False)
            for dx in (-w*.32,0,w*.32):
                c.rect(x+dx-65,-h+85,x+dx+65,-h+205,(167,211,225),4,(91,124,142),r=5)
            c.rect(x-80,-170,x+80,0,(85,111,125),4,(61,82,93)); sign(x,-h-85,label,w*.8)
        if visible(350):
            c.rect(-200,-10,900,25,(115,157,103))
            sign(350,-420 if o.get("world_scale") != REVISION_2 else -800,'CITY PARK')
            if o.get("world_scale") != REVISION_2:
                d.pohon_blok(c,0,1); d.pohon_blok(c,700,1)
                d.blok(c,350,0,260,65,(174,137,98),studs=False)
        for x in (-6100,-3300,-1750,1000,4100,6100):
            if visible(x,100):
                c.rect(x-10,-350,x+10,0,(90,110,120)); c.rect(x-45,-370,x+45,-335,(245,227,176),2,(90,110,120),r=5)
        for x in (-1750,4100):
            if visible(x):
                for j in range(6):c.rect(x-125,220+j*55,x+125,245+j*55,(224,228,222))
        traffic_spacing = 3200 if calibrated else 1000
        if o.get("traffic",True):
            for i in range(math.floor((a-t*140)/traffic_spacing)-1,math.ceil((b-t*140)/traffic_spacing)+2):
                x=i*traffic_spacing+t*140; col=[(115,155,180),(193,132,112),(213,193,135)][i%3]
                if calibrated:
                    from benda import gambar
                    gambar(c,"mobil",x,road_end-45,1,0,t,warna=col,scale_vehicle=True,bergerak=True)
                else:
                    d.blok(c,x,340,235,72,col,studs=False); d.blok(c,x-15,268,125,55,(173,211,225),studs=False)
                    for dx in (-75,75):c.ell(x+dx,340,24,24,(54,63,70),3,(90,100,105))
    else:
        c.rect(a,35,b,170,(188,165,119)); c.rect(a,170,b,185,(152,133,91))
        for i in range(math.floor(a/410),math.ceil(b/410)+1):
            x=i*410
            if -1100<x<1100 or 3500<x<4900:continue
            d.pohon_blok(c,x,.85+(i%4)*.17)
            c.ell(x+120,25,50,15,(83,133,77)); c.ell(x+120,10,22,18,(105,155,86))
        if visible(0,1200):
            c.rect(-950,-80,950,520,(102,172,191));
            for j in range(12):
                x=-900+(j*155+t*65)%1800; y=205+(j%4)*65; c.line([(x,y),(x+65,y)],(166,216,222),4)
            c.rect(-1100,-18,1100,125,(164,122,79),3,(102,79,57))
            for x in range(-1080,1100,95):c.line([(x,-18),(x,125)],(110,85,62),3)
            for x in (-1080,-540,0,540,1080):c.rect(x-12,-145,x+12,0,(116,85,58))
            c.line([(-1080,-125),(1080,-125)],(133,97,65),13); sign(0,-235,'RIVER BRIDGE')
        if visible(4200,1000):
            for x,col in [(3850,(193,151,100)),(4550,(119,158,148))]:
                c.poly([(x-220,0),(x,-310),(x+220,0)],col,4,(87,106,87)); c.poly([(x-75,0),(x,-170),(x+75,0)],(77,91,82))
            sign(4200,-420,'FOREST CAMP'); c.ell(4200,40,85,22,(150,126,90));
            for j in range(3):c.poly([(4160+j*25,30),(4180+j*25,-40-15*math.sin(t*5+j)),(4200+j*25,30)],(225,157,83))
        for x,label in [(-5200,'FOREST TRAIL'),(-2400,'RIVER AHEAD'),(2400,'WOODLAND'),(5700,'LOOKOUT')]:
            if visible(x):sign(x,-270,label,400)
    d.tint(c,o)
