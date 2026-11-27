"""Declarative custom props: no execution of generated code."""
import math
from stik import OUT

def validate(parts):
    if not isinstance(parts,list) or not 1 <= len(parts) <= 100: raise ValueError('aset: 1–100 parts required')
    for p in parts:
        kind=p['shape']; a=p['coords']; col=p['color']
        if kind not in ('box','ellipse','polygon','line'): raise ValueError('unknown shape')
        if not isinstance(a,list) or (kind in ('box','ellipse') and len(a)!=4) or (kind in ('polygon','line') and (len(a)<(6 if kind=='polygon' else 4) or len(a)%2 or len(a)>100)): raise ValueError('invalid coords')
        if any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>3000 for v in a): raise ValueError('invalid coordinate')
        if kind in ('box','ellipse') and min(a[2:])<=0: raise ValueError('invalid size')
        if len(col)!=3 or any(type(v)!=int or not 0<=v<=255 for v in col): raise ValueError('invalid RGB')
    return parts

def draw(c,f,s,t,parts):
    for p in validate(parts):
        k=p['shape']; a=p['coords']; col=tuple(p['color'])
        if k=='box':
            x,y,w,h=a; c.poly([f(x,y),f(x+w,y),f(x+w,y+h),f(x,y+h)],col,3*s,OUT)
        elif k=='ellipse':
            x,y,rx,ry=a; c.ell(*f(x,y),rx*s,ry*s,col,3*s,OUT)
        elif k=='polygon': c.poly([f(*a[i:i+2]) for i in range(0,len(a),2)],col,3*s,OUT)
        else: c.line([f(*a[i:i+2]) for i in range(0,len(a),2)],col,5*s,False)
