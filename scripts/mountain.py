"""Mountain obby: world-space scenery and scripted traversal waypoints."""
import math
import dunia as d
from stik import *
BOUNDS=(-1800,10500,-4900,1300)
# x, surface y, width, type
ROUTE=[(0,0,650,'camp')]+[(400+i*155,-70*(i+1),155,'step') for i in range(7)]+[(1650+i*300,-490-(i%2)*35,190,'stone') for i in range(4)]+[(2750+i*140,-570,140,'bridge') for i in range(8)]+[(3950+i*350,-750-i*170,230,'cliff') for i in range(5)]+[(5750+i*320,-1600-i*170,220,'water') for i in range(4)]+[(7050+i*175,-2300-i*115,175,'snow') for i in range(9)]+[(8850,-3350,650,'summit')]
LABELS={'camp':'BASE CAMP','step':'STONE STAIRS','stone':'RIVER CROSSING','bridge':'ROPE BRIDGE','cliff':'ROCK LEDGES','water':'WATERFALL','snow':'SNOW TRAIL','summit':'SUMMIT'}
def background(c,t,o):
    d.langit(c,o)
    for depth,col,spacing in [(.22,(155,190,205),1500),(.48,(108,151,158),1150)]:
        c.set_depth(depth); a,b,lo,hi=c.visible(300)
        for i in range(math.floor(a/spacing)-1,math.ceil(b/spacing)+2):
            x=i*spacing; peak=-700-(i%4)*330
            c.poly([(x-spacing,hi+300),(x,peak),(x+spacing,hi+300)],col)
            c.poly([(x-180,peak+350),(x,peak),(x+180,peak+350),(x,peak+290)],(225,239,240))
        if depth==.22:
            for i in range(math.floor((a-t*22)/850),math.ceil((b-t*22)/850)+1):
                d.awan(c,i*850+t*22,-550-(i%3)*500,.85)
    c.set_depth(1); a,b,lo,hi=c.visible(500)
    # continuous mountain silhouette below the trail, with deep ravines
    for i,(x,y,w,k) in enumerate(ROUTE):
        if x+w<a or x-w>b: continue
        if k in ('camp','step','cliff','snow','summit'):
            col=(111,121,132) if k in ('snow','summit') else (125,110,92)
            c.poly([(x-w/2,y+25),(x+w/2,y+25),(x+w/2+90,hi+600),(x-w/2-90,hi+600)],col)
    if a<2850 and b>1350:
        c.rect(1350,-260,2850,hi+500,(65,157,194))
        for j in range(12):
            xx=1350+(j*131+t*75)%1500; yy=-220+(j%4)*55
            c.line([(xx,yy),(xx+75,yy)],(160,222,237),4)
    if a<6900 and b>5500:
        c.rect(5500,-2450,6900,hi+500,(95,139,153))
        for j in range(7):
            xx=5650+j*155; c.rect(xx,-2450,xx+75,hi+500,(92,190,222))
            for n in range(7):
                yy=-2450+(n*310+t*260+j*53)%2200
                c.line([(xx+15,yy),(xx+15,yy+100)],(200,242,250),5)
    for i,(x,y,w,k) in enumerate(ROUTE):
        if x+w<a or x-w>b: continue
        col={'camp':(90,165,89),'step':(135,145,139),'stone':(133,145,153),'bridge':(177,125,77),'cliff':(130,122,115),'water':(125,147,156),'snow':(190,220,233),'summit':(224,239,244)}[k]
        h=35 if k=='bridge' else 75
        d.blok(c,x,y+h,w,h,col,studs=k not in ('stone','bridge'))
        if k in ('camp','summit'): d.blok(c,x,y+20,w,20,(105,180,99) if k=='camp' else (244,249,250))
        if k=='bridge':
            c.line([(x-w/2,y-115),(x+w/2,y-115)],(112,77,49),7)
            c.line([(x-w/2,y),(x-w/2,y-115)],(112,77,49),7)
        if k=='water':
            # moving decorative lift below fixed landing, not a physics platform
            yy=y+150+55*math.sin(t*1.8+i); d.blok(c,x+130,yy,100,28,(230,180,72),studs=False)
        if k=='camp':
            for dx in (-220,220):
                c.poly([(x+dx-85,y),(x+dx,y-140),(x+dx+85,y)],(230,154,73),3,OUT)
        if i==0 or k!=ROUTE[i-1][3]:
            c.line([(x-70,y),(x-70,y-155)],ABU_TUA,7)
            c.poly([(x-70,y-155),(x+35,y-130),(x-70,y-105)],(80,215,135),3,OUT)
            d.papan_nama(c,x,y-205,300,48,LABELS[k],PUTIH,25)
    d.tint(c,o)
