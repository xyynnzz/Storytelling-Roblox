"""Original Roblox-style neon dance plaza, in world coordinates."""
import math
from stik import *
BOUNDS=(-3600,3600,-1500,1000)
COLORS=[(96,181,205),(196,135,170),(147,137,190),(117,190,177)]
def background(c,t,o):
    import dunia as d
    c.fill((30,36,48)); c.set_depth(.45)
    a,b,lo,hi=c.visible(100)
    c.grad_v(a,lo,b,hi,(26,33,48),(65,77,99),24)
    for i in range(-12,13):
        x=i*420; h=220+(i%5)*80
        c.rect(x-160,-h-220,x+160,-220,(43,53,70))
        for j in range(3):
            for k in range(3): c.rect(x-115+j*90,-h-190+k*55,x-80+j*90,-h-166+k*55,(155,146,126))
    c.set_depth(1); a,b,lo,hi=c.visible(200)
    c.grad_v(a,0,b,max(hi,1000),(91,98,109),(55,62,73),20)
    for i in range(-18,19):
        for j in range(5):
            x=i*200; y=j*130
            col=COLORS[(i+j)%4]; pulse=.32+.07*math.sin(t*3+i+j)
            c.rect(x+4,y+4,x+196,y+126,tuple(int(v*pulse) for v in col),2,(67,75,87))
    # Main stage, LED wall and speakers; walking surface stays at y=0.
    c.rect(-850,-690,850,-100,(48,56,69),5,(104,119,139),r=20)
    c.rect(-720,-610,720,-200,(24,32,44),4,(104,124,145),r=12)
    for i in range(24):
        h=35+110*(.5+.5*math.sin(t*4+i*.65))
        c.rect(-670+i*56,-225-h,-635+i*56,-225,COLORS[i%4],r=5)
    c.text(0,-490,'NEON BLOCKS',76,(239,240,255),'judul')
    c.text(0,-410,'DANCE PLAZA',35,(119,223,245),'judul')
    for x in (-940,940):
        c.rect(x-95,-390,x+95,-35,(29,31,48),5,(88,93,130),r=10)
        for y in (-285,-130):
            c.ell(x,y,65,65,(54,57,80),5,COLORS[int(x>0)]); c.ell(x,y,25,25,(23,25,43))
    d.blok(c,0,0,1650,65,(83,96,113),studs=False)
    d.blok(c,0,-65,450,120,(58,71,87),studs=False)
    c.text(0,-120,'DJ',44,(130,232,245),'judul')
    for i,x in enumerate((-750,-450,450,750)):
        col=COLORS[i]; end=x+330*math.sin(t*.9+i)
        c.poly([(x,-720),(end-150,-80),(end+150,-80)],(*col,18))
        c.ell(x,-720,30,20,col)
    # Lounge and entry on opposite ends, not repeated copies of stage.
    for x,label in [(-2350,'LOUNGE'),(2350,'WELCOME')]:
        c.rect(x-570,-610,x+570,-40,(54,64,79),4,(105,122,140),r=20)
        c.text(x,-530,label,64,(228,233,255),'judul')
        if x<0:
            for dx in (-310,310):
                c.rect(x+dx-220,-180,x+dx+220,-25,(105,113,130),4,(145,153,167),r=25)
                c.rect(x+dx-200,-85,x+dx+200,-25,(132,143,157),r=12)
            d.blok(c,x,0,220,85,(77,85,125),studs=False)
        else:
            for dx in (-350,350):
                c.rect(x+dx-90,-420,x+dx+90,0,(65,82,99),4,(111,183,194),r=12)
            c.rect(x-350,-420,x+350,-360,(83,108,126),4,(111,183,194))
            c.text(x,-280,'DANCE  •  HANGOUT',32,(158,232,245),'judul')
    for x in (-1550,1550,-3150,3150):
        c.rect(x-12,-460,x+12,0,(85,90,130)); c.ell(x,-460,48,24,(115,224,235))
    c.set_depth(1)

def foreground(c,t,o):
    pass
