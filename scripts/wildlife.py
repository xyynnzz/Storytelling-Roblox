import math
from stik import OUT
ANIMALS='kucing anjing kelinci ayam sapi kambing domba rusa burung kupu_kupu ikan'.split()
SKY='matahari bulan awan bintang'.split()
def draw(kind,c,f,s,t,warna=None,bergerak=True,**kw):
    if s<=0:return
    def poly(p,col):c.poly([f(*v) for v in p],col,3*s,OUT)
    def box(x,y,w,h,col):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],col)
    def oval(x,y,rx,ry,col,edge=True):c.ell(*f(x,y),rx*s,ry*s,col,2*s if edge else 0,OUT)
    def line(p,col=OUT,w=5):c.line([f(*v) for v in p],col,w*s)
    a=math.sin(t*7) if bergerak else 0
    if kind=='matahari':
        for i in range(12):
            q=i*math.pi/6; line([(math.cos(q)*57,math.sin(q)*57),(math.cos(q)*73,math.sin(q)*73)],(244,194,87),5)
        oval(0,0,49,49,warna or (255,218,120),False);return
    if kind=='bulan':
        poly([(math.cos(i*math.pi/20)*50,math.sin(i*math.pi/20)*50) for i in range(21)]+[( -15+35*math.sin(i*math.pi/20),-50*math.cos(i*math.pi/20)) for i in range(21)],warna or (245,239,203));return
    if kind=='awan':
        for x,y,r in [(-48,5,30),(-10,-15,43),(35,0,35),(5,15,32)]:oval(x,y,r,r,warna or (245,248,250),False)
        return
    if kind=='bintang':
        poly([(math.cos(i*math.pi/5-math.pi/2)*(28 if i%2==0 else 12),math.sin(i*math.pi/5-math.pi/2)*(28 if i%2==0 else 12)) for i in range(10)],warna or (255,237,168));return
    if kind in ('burung','kupu_kupu','ikan'):
        col=warna or {'burung':(117,161,190),'kupu_kupu':(201,147,184),'ikan':(230,159,91)}[kind]
        if kind=='kupu_kupu':
            for sign in (-1,1):oval(sign*28,-35,22+8*a,35,col);oval(sign*20,0,17+5*a,23,col)
            box(-5,-48,10,65,OUT);line([(0,-45),(-12,-65)]);line([(0,-45),(12,-65)])
        elif kind=='ikan':
            poly([(-35,0),(-80,-28+a*9),(-80,28+a*9)],col);oval(0,0,48,29,col);oval(27,-8,5,5,OUT)
        else:
            oval(0,-25,43,25,col);poly([(-15,-25),(-55,-55-a*30),(15,-35)],(80,119,151));oval(35,-45,23,23,col);poly([(53,-48),(76,-40),(53,-33)],(232,178,83));oval(41,-50,4,4,OUT)
        return
    col=warna or {'kucing':(180,160,145),'anjing':(174,126,85),'kelinci':(230,225,216),'ayam':(240,228,203),'sapi':(235,232,222),'kambing':(181,167,145),'domba':(235,231,218),'rusa':(167,116,79)}[kind]
    large=kind in ('sapi','kambing','domba','rusa'); w=150 if large else 95; h=75 if large else 50; leg=65 if large else 34
    if kind=='ayam':
        oval(0,-50,45,38,col);oval(30,-85,24,25,col);poly([(48,-90),(68,-82),(48,-75)],(230,174,72));oval(30,-112,10,12,(190,75,70));oval(37,-90,4,4,OUT)
        for x in (-15,15):line([(x,-25),(x+a*8,0)],(191,137,65),6)
        return
    for i,x in enumerate((-w*.35,w*.3,-w*.18,w*.43)):
        dx=a*12*(-1)**i;poly([(x-9,-leg-8),(x+9,-leg-8),(x+dx+9,0),(x+dx-9,0)],col)
    line([(-w/2,-leg-h/2),(-w/2-25,-leg-h-12+a*12)],col,13)
    box(-w/2,-leg-h,w,h,col); hx=w*.43; hy=-leg-h-18
    box(hx-30,hy-30,60,60,col)
    if kind=='kelinci':
        for x in (hx-17,hx+12):box(x-8,hy-78,16,55,col);box(x-4,hy-72,8,39,(218,165,172))
    elif kind in ('kucing','anjing'):
        for x in (hx-20,hx+17):poly([(x-12,hy-25),(x,hy-55),(x+12,hy-25)],col)
    elif kind in ('rusa','kambing','sapi'):
        for x in (hx-18,hx+15):line([(x,hy-25),(x-6,hy-53),(x+5,hy-67)],(118,94,75),6)
    if kind=='sapi':box(-45,-leg-h+8,37,35,(85,79,75));box(hx+10,hy+5,27,20,(215,169,166))
    if kind=='domba':
        for x in (-50,-20,10,40):oval(x,-leg-h+10,24,24,col)
    oval(hx+15,hy-8,5,5,OUT);oval(hx+29,hy+12,5,4,(95,75,70))
def register(reg):
    for kind in ANIMALS+SKY:
        def fn(c,f,s,t,_kind=kind,**kw):draw(_kind,c,f,s,t,**kw)
        reg[kind]=fn

def ambient(c,name,t,o):
    import benda
    if not o.get('hewan_ambient',True):return
    if name not in ('hutan','kota','lobi'):return
    a,b,_,_=c.visible(200)
    for i in range(math.floor(a/950)-1,math.ceil(b/950)+1):
        x=i*950+180*math.sin(t*.25+i)
        if name=='hutan':
            # Flying animals avoid uncertain terrain and river geometry.
            benda.gambar(c,'burung',x,-480-70*(i%3),.65,t=t+i)
            benda.gambar(c,'kupu_kupu',x+140,-230+35*math.sin(t+i),.4,t=t+i)
        else:
            benda.gambar(c,'burung',x,-780-70*(i%3),.55,t=t+i)
