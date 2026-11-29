"""Grand Hub: distinct connected districts, world-space scenery."""
import math
from stik import *
BOUNDS=(-9500,9500,-1800,1800)
DISTRICTS=[(-7600,'COMMUNITY CENTER'),(-5100,'SOCIAL PARK'),(-2500,'GAME DISTRICT'),(0,'GRAND ROBLOX HUB'),(3000,'AVATAR MARKET'),(6500,'FOOD DISTRICT')]
def background(c,t,o):
    import dunia as d
    d.langit(c,o); c.set_depth(.25)
    a,b,_,_=c.visible(500)
    for i in range(math.floor(a/700)-1,math.ceil(b/700)+2):
        if d.waktu_of(o)!='malam': d.awan(c,i*700+(t*12)%700,-780+(i%3)*100,1.5)
    c.set_depth(.48); a,b,_,_=c.visible(500)
    for i in range(math.floor(a/420),math.ceil(b/420)+1):
        x=i*420; h=240+(i%5)*75
        c.rect(x-180,-h-70,x+180,-70,(151,177,190))
        for j in range(3):
            for k in range(2): c.rect(x-130+j*90,-h-35+k*70,x-75+j*90,-h+5+k*70,(204,222,229))
    c.set_depth(1); a,b,lo,hi=c.visible(600)
    c.grad_v(a,0,b,max(1800,hi),(202,209,209),(151,165,174),24)
    c.rect(a,0,b,28,(113,139,151)); c.rect(a,180,b,205,(234,222,187))
    for i in range(math.floor(a/180),math.ceil(b/180)+1):
        for y in (65,120,260,390,560,780,1050): c.ell(i*180,y,18,6,(179,193,198),1,(140,158,168))
    def sign(x,y,label,w=650):
        c.rect(x-w/2,y-42,x+w/2,y+42,(47,73,92),3,(84,119,139),r=12); c.text(x,y,label,38,(245,249,246),'judul')
    def building(x,w,h,col,label):
        d.blok(c,x,0,w,h,col,studs=False); d.blok(c,x,-h,w+40,45,(65,91,108),studs=False)
        for dx in (-w*.32,w*.32): c.rect(x+dx-65,-h+90,x+dx+65,-100,(169,218,228),4,(85,125,145),r=8)
        c.rect(x-85,-230,x+85,0,(81,112,130),4,(52,76,90),r=8); sign(x,-h-95,label,w*.9)
    for x,label in DISTRICTS:
        if a-1800<x<b+1800: sign(x,-850,label,850)
    if a-900<0<b+900:
        for x in (-760,760):
            d.blok(c,x,0,120,590,(222,229,228),studs=False)
        d.blok(c,0,-590,1640,75,(76,123,145),studs=False)
        c.text(0,-628,o.get('papan','WELCOME TO ROBLOX'),56,PUTIH,'judul')
        c.ell(0,-15,350,65,(112,145,157),4,(72,110,126)); c.ell(0,-32,310,43,(106,193,211),3,(74,145,170))
        d.blok(c,0,-40,100,170,(205,218,218),studs=False)
        for j in range(9):
            phase=(t*.8+j/9)%1; xx=(j-4)*53*phase; yy=-210-170*math.sin(math.pi*phase)
            c.ell(xx,yy,7,13,(133,214,231))
        c.text(0,105,'SPAWN PLAZA',38,(65,94,112),'judul')
    for x,col,label in [(-3700,(93,159,115),'MOUNTAIN'),(-2900,(139,126,185),'DANCE'),(-2100,(204,164,88),'TYCOON'),(-1300,(98,151,195),'ARENA')]:
        if a-400<x<b+400:
            d.portal_game(c,x,col,label)
            for j in range(7): c.ell(x+85*math.sin(j*2),-65-(t*85+j*55)%365,6,9,(240,249,255,190))
    for x,w,h,col,label in [(2200,850,460,(186,205,215),'AVATAR SHOP'),(3650,850,420,(213,190,177),'ACCESSORIES'),(5700,900,420,(211,190,158),'BLOCK CAFE'),(7300,850,350,(181,205,184),'SNACKS'),(-7600,1100,520,(171,190,210),'LEADERBOARD')]:
        if a-w<x<b+w: building(x,w,h,col,label)
    if a-1000<-7600<b+1000:
        c.rect(-8000,-425,-7200,-110,(49,72,91),4,(110,150,167),r=10)
        for j in range(4): c.text(-7600,-375+j*65,f'{j+1:02}   PLAYER   {1200-j*170}',32,(229,240,244),'judul')
    for x in (-9000,-6500,-5800,-4800,-4200,1200,4700,8200,9000):
        if a-400<x<b+400 and o.get("world_scale") != "v13.1-r2":
            d.pohon_blok(c,x,1.15); d.blok(c,x+210,0,230,55,(162,128,91),studs=False); d.blok(c,x+210,-55,230,60,(182,147,105),studs=False)
    for x in range(-9000,9500,1000):
        if a-150<x<b+150:
            c.rect(x-12,-390,x+12,0,(91,111,122)); c.rect(x-55,-420,x+55,-375,(241,225,173),3,(110,132,140),r=8)
    d.tint(c,o)
