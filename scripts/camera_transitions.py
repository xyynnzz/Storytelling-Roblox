"""Film and intra-scene transitions for the V11 timeline."""
from math import pi, sin

from PIL import Image, ImageDraw, ImageFilter
from stik import clamp, e_io, lerp

KINDS = {"hard_cut", "fade_in", "fade_out", "cross_dissolve", "dip_to_black", "match_cut",
         "whip_pan", "zoom_transition", "foreground_wipe", "comic_panel"}


def zoomed(im, amount, anchor=(.5,.5)):
    W, H = im.size
    w, h = W/amount, H/amount
    x, y = (W-w)*anchor[0], (H-h)*anchor[1]
    return im.transform((W,H),Image.Transform.EXTENT,(x,y,x+w,y+h),Image.Resampling.BICUBIC)


def transition(A, B, p, spec):
    k = spec["type"]
    if k in ("hard_cut", "match_cut"):
        return A if p < .5 else B
    if p <= 0:
        return A
    if p >= 1:
        return B
    q = e_io(p)
    if k == "cross_dissolve":
        return Image.blend(A,B,q)
    if k in ("fade_in", "fade_out", "dip_to_black"):
        dark = Image.new("RGB",A.size)
        if k == "fade_in":
            return Image.blend(dark,B,q)
        if k == "fade_out":
            return Image.blend(A,dark,q)
        return Image.blend(A,dark,e_io(p*2)) if p < .5 else Image.blend(dark,B,e_io((p-.5)*2))
    if k == "zoom_transition":
        anchor = spec.get("anchor",(.5,.5))
        strength = clamp(spec.get("intensity",.48),0,1)
        return Image.blend(zoomed(A,1+strength*q,anchor),zoomed(B,1+strength*(1-q),anchor),q)
    W, H = A.size
    direction = -1 if spec.get("direction") == "right" else 1
    if k == "comic_panel":
        gap = max(1,round(W*.014*sin(pi*q)))
        cut = round(W*q)
        unseen = B if direction>0 else A
        backing = A if direction>0 else B
        result = backing.copy()
        edge = cut if direction>0 else W-cut
        bounds = (0,0,edge,H)
        if edge:
            result.paste(unseen.crop(bounds),(0,0))
        d = ImageDraw.Draw(result)
        d.rectangle((edge-gap,0,edge+gap,H),fill=tuple(spec.get("color",(37,35,60))))
        d.line(((edge-gap-2,0),(edge-gap-2,H)),fill=(255,247,221),width=max(1,gap//3))
        return result
    if k == "foreground_wipe":
        edge = int(lerp(-W*.12,W*1.12,q))
        result = A.copy()
        boundary = int(W*.092*sin(pi*q))
        if direction > 0:
            result.paste(B.crop((0,0,max(0,min(W,edge)),H)),(0,0))
            x = edge
        else:
            x = W-edge
            cut = max(0,min(W,x))
            result.paste(B.crop((cut,0,W,H)),(cut,0))
        if boundary > 0:
            stripe = Image.new("RGBA", A.size)
            ImageDraw.Draw(stripe).polygon(((x-boundary,0),(x+boundary,0),(x+boundary*2,H),(x,H)),
                                         fill=tuple(spec.get("color",(32,40,48)))+(238,))
            result.paste(stripe,(0,0),stripe)
        return result
    slide = round(W*q)
    result = Image.new("RGB",A.size)
    result.paste(A,(-direction*slide,0))
    result.paste(B,(direction*(W-slide),0))
    return result.filter(ImageFilter.GaussianBlur(4*sin(pi*p)*clamp(spec.get("intensity",1),0,3)))
