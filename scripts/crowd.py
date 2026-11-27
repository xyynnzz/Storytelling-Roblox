"""Deterministic ambient NPC silhouettes, separate from story actors."""
import math, random
import mountain

def people(name,t,density=1):
    rng=random.Random(810+sum(map(ord,name)))
    if name=='obby':
        for i,(x,y,w,k) in enumerate(mountain.ROUTE):
            if i%3==0:
                yield x+w*.25,y, .66, i, 'idle', 115+i%4*13
        return
    spacing=240 if name in ('dance','lobi') else 420
    limit=3400 if name=='dance' else (9200 if name=='lobi' else 6200)
    for i,x in enumerate(range(-limit,limit,spacing)):
        if rng.random()>density: continue
        x+=rng.uniform(-45,45); s=rng.uniform(.48,.72); shade=rng.randint(105,165)
        action='dance' if name=='dance' and abs(x)<1500 else ('walk' if i%3==0 else 'idle')
        if action=='walk': x+=65*math.sin(t*.55+i)
        yield x, -8, s,i,action,shade

def draw(c,name,t,o,actors=()):
    if not o.get('crowd',True): return
    density=max(0,min(1,float(o.get('crowd_density',.85))))
    if density==0:return
    c.set_depth(1); a,b,lo,hi=c.visible(200)
    for x,y,s,i,action,g in people(name,t,density):
        if not (a<x<b and lo<y<hi+250):continue
        if any(abs(x-ax)<125 and abs(y-ay)<130 for ax,ay in actors):continue
        phase=t*(5 if action=='dance' else 3)+i*1.7
        bob=(7 if action=='dance' else 2)*math.sin(phase)
        def p(dx,dy):return (x+dx*s,y+(dy+bob)*s)
        def rect(x0,y0,x1,y1,col,r=0):c.rect(*p(x0,y0),*p(x1,y1),col,2,(70,75,82),r=r*s)
        def limb(dx,dy,angle,length,col):
            q=p(dx,dy); end=(q[0]+math.sin(angle)*length*s,q[1]+math.cos(angle)*length*s)
            c.line([q,end],col,30*s,cap=False)
        skin=(g+24,g+26,g+29); shirt=(g,g+3,g+8); pants=(g-28,g-24,g-18)
        c.ell(x,y,52*s,9*s,(30,35,42,65))
        swing=.5*math.sin(phase) if action=='walk' else .12*math.sin(phase)
        for sign in (-1,1):limb(sign*23,-85,sign*swing,78,pants)
        rect(-48,-178,48,-82,shirt,5)
        for sign in (-1,1):
            angle=sign*(1.2+.55*math.sin(phase+sign)) if action=='dance' else sign*(.12+swing)
            limb(sign*62,-162,angle,78,skin)
        rect(-43,-260,43,-180,skin,18)
        if i%3!=0:rect(-46,-265,46,-239,(g-35,g-31,g-26),12)
        for dx in (-14,14):c.ell(*p(dx,-220),3*s,4*s,(65,68,75))
