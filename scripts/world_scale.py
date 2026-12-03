"""Phase 1 dimensions in standing adult avatar heights, at the interaction plane."""

from math import isfinite

from tokoh import HEAD_Y, HEAD_H, HIP_Y, SIT_DROP

H = -HEAD_Y + HEAD_H / 2
MODE = "v13.1"
REVISION_2 = "v13.1-r2"
SCALE_MODES = (MODE, REVISION_2)
# width/H, height/H, original width and height. X and Y share one reference.
FURNITURE = {
    "kursi": (.34, .57, 100, 205),
    "sofa": (1.50, .56, 330, 160),
    "meja": (1.35, .52, 260, 140),
    "kasur": (1.80, .61, 360, 155),
    "lemari": (.86, 1.40, 190, 290),
    "kulkas": (.80, 1.28, 190, 290),
}
# width/H, height/H, navigation footprint half-depth/H.
VEHICLES = {
    "mobil": (2.8, .96, .21), "bus": (4.6, 1.38, .29),
    "truk": (3.7, 1.22, .27), "motor": (1.30, .64, .12), "sepeda": (1.25, .64, .10),
}
SURFACES = {"kursi":90, "sofa":85, "meja":140, "kasur":105}
REFERENCE = {
    "adult_height":H, "ambient_adult":.93*H, "door_height":1.3*H,
    "door_width":.58*H, "window_height":.64*H, "house_width":3.65*H,
    "house_wall":1.67*H, "building_storey":1.7*H, "road_width":1.25*H,
    "sidewalk_width":.38*H, "tree_height":1.65*H, "stair_rise":.155*H,
    "bridge_segment":.31*H, "obby_stone_width":.42*H, "handheld_width":.18*H,
}


# Decorative assets at the interaction plane. Each entry includes its ground
# footprint, which excludes the overhang of a tree canopy or bench backrest.
ENVIRONMENT = {
    "bench": (1.22, .49, .61, .12),
    "tree": (.68, 1.65, .105, .085),
    "fence": (1.32, .46, .66, .045),
}


def ambient_scale(native, lane):
    """Use the same adult dimensions, then apply the authored rear lane's perspective."""
    adult_variation = .92 + max(0., min(1., (native - .48) / .24)) * .08
    relative_distance = (.39, .26)[lane]
    return (H / 265) * adult_variation / (1 + relative_distance)


def map_props(map_name):
    placements = {
        "kota": [("tree",0,0),("tree",700,0),("bench",350,15)],
        "lobi": [(kind,x+offset,0) for x in (-9000,-6500,-5800,-4800,-4200,1200,4700,8200,9000)
                 for kind,offset in (("tree",0),("bench",275))],
        "rumah_depan": [("fence",-565,56),("fence",565,56)],
    }
    for index,(profile,x,y) in enumerate(placements.get(map_name,())):
        width,height,half,depth = (n * H for n in ENVIRONMENT[profile])
        solid_height = height*.62 if profile=="tree" else height
        yield dict(id=f"@scale-{profile}-{index}",jenis="furnitur_map",x=x,y=y,tetap=True,
                   physics={"kind":"static","material":"wood","half_size":[half,solid_height/2],
                            "center":[0,-solid_height/2]},
                   lapis="belakang",environment_profile=profile,halang=[half,depth],
                   camera_box=[-width/2,-height,width/2,0],
                   **({"seat_anchor":[0,-.27*H],"scale_dimensions":[width,height]} if profile=="bench" else {}))


def draw_environment(c, f, scale, profile):
    from stik import OUT
    w,h,_,_ = (n * H for n in ENVIRONMENT[profile])

    def rect(x0,y0,x1,y1,color):
        c.poly([f(x0,y0),f(x1,y0),f(x1,y1),f(x0,y1)],color,3*scale,OUT)

    if profile == "tree":
        rect(-.14*w,-.62*h,.14*w,0,(147,110,77))
        rect(-w/2,-.89*h,w/2,-.52*h,(88,146,86))
        rect(-.36*w,-h,.40*w,-.60*h,(109,165,96))
    elif profile == "bench":
        rect(-.40*w,-.29*h,-.34*w,0,(89,84,78))
        rect(.34*w,-.29*h,.40*w,0,(89,84,78))
        rect(-w/2,-h,w/2,-.64*h,(162,124,91))
        rect(-w/2,-.27*H,w/2,-.21*H,(185,145,107))
    else:
        rect(-w/2,-h*.68,w/2,-h*.58,(213,220,210))
        rect(-w/2,-h*.27,w/2,-h*.18,(213,220,210))
        for i in range(8):
            x = -w/2 + .025*w + i * .133*w
            rect(x,-h,x+.064*w,0,(234,238,225))


def pair(value, name):
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or any(type(v) not in (int, float) or not isfinite(v) for v in value)):
        raise ValueError(f"Skala V13.1 invalid: {name}")
    return value


def scale_prop(prop, revision=MODE):
    if prop.get("world_scale") is False:
        return prop
    kind = prop["jenis"]
    factor = float(prop.get("skala", 1))
    if not isfinite(factor) or factor <= 0:
        raise ValueError(f"Skala V13.1 harus positif: {prop.get('id',kind)}")
    result = dict(prop)
    if kind in VEHICLES:
        width, height, depth = (part * H for part in VEHICLES[kind])
        result.update(scale_vehicle=True, camera_box=[-width/2,-height,width/2,0])
        if prop.get("halang") is not False:
            result["halang"] = [width/2,depth]
        if "physics" in prop:
            result["physics"] = {**prop["physics"], "half_size":[width*factor/2,height*factor/2],
                                 "center":[0,-height*factor/2]}
        return result
    declaration = prop.get("dimensions_h")
    if declaration is not None:
        width, height = (side * H for side in pair(declaration,"dimensions_h"))
        native = prop.get("camera_box")
        if not native or len(native) != 4:
            raise ValueError("Prop kustom dimensions_h memerlukan camera_box lokal")
        left, top, right, bottom = native
    elif kind in FURNITURE:
        width_h,height_h,nw,nh = FURNITURE[kind]
        width,height = width_h*H,height_h*H
        left,top,right,bottom = -nw/2,-nh,nw/2,0
    else:
        return prop
    if min(width,height,right-left,bottom-top) <= 0:
        raise ValueError(f"Dimensi V13.1 harus positif: {kind}")
    x_scale,y_scale = width/(right-left), height/(bottom-top)
    bounds = [left*x_scale,top*y_scale,right*x_scale,bottom*y_scale]
    result.update(skala=factor*y_scale, stretch_x=x_scale/y_scale,
                  camera_box=[v/y_scale for v in bounds], scale_dimensions=[width*factor,height*factor])
    if prop.get("halang") is not False:
        footprint = prop.get("halang")
        depth = footprint[1] if isinstance(footprint,(list,tuple)) else 28
        result["halang"] = [max(abs(bounds[0]),abs(bounds[2]))/y_scale,depth/y_scale]
    if "physics" in prop:
        result["physics"] = {**prop["physics"],"half_size":[width*factor/2,height*factor/2],
                             "center":[(bounds[0]+bounds[2])*factor/2,(bounds[1]+bounds[3])*factor/2]}
    if revision == REVISION_2 and kind in ("kursi","sofa"):
        result["seat_anchor"] = [-.10 * width*factor if kind=="kursi" else 0,
                                 -SURFACES[kind]*y_scale*factor]
    if "offset_genggam" in prop:
        x,y=pair(prop["offset_genggam"],"offset_genggam")
        result["offset_genggam"] = [x*x_scale,y*y_scale]
    return result


def vehicle_seat(kind, slot, factor, actor_scale):
    half_width = VEHICLES[kind][0]*H/2
    x = {"driver": .28*half_width, "passenger": -.25*half_width}.get(slot)
    if x is None:
        raise ValueError(f"Kursi kendaraan V13.1 tidak dikenal: {slot}")
    if kind in ("motor","sepeda"):
        return x*factor, -.31*H*factor - (HIP_Y+SIT_DROP)*actor_scale
    # Seat base is below the side sill and the seated head is inside the roof.
    cabin = VEHICLES[kind][1]*H*factor
    return x*factor, -cabin + .97*H*actor_scale


def vehicle_window(kind):
    w,h,_ = (value*H for value in VEHICLES[kind])
    half = w/2
    return [(-.61*half,-.47*h),(-.49*half,-.90*h),(.36*half,-.90*h),(.61*half,-.47*h)]


def draw_vehicle(kind, c, f, scale, time, color, moving=False):
    from stik import OUT, gelap, terang

    width, height, _ = (ratio*H for ratio in VEHICLES[kind])
    body = tuple(color or (90,137,157))
    rim, rubber, glass = (220,225,222), (43,49,55), (155,198,210)
    def panel(points, ink):
        c.poly([f(x,y) for x,y in points],ink,3.5*scale,OUT)

    if kind in ("motor","sepeda"):
        wheel = .19*height
        for x in (-width*.34,width*.34):
            c.ell(*f(x,-wheel),wheel*scale,wheel*scale,rubber,4*scale,OUT)
            c.ell(*f(x,-wheel),wheel*.68*scale,wheel*.68*scale,rim,3*scale,OUT)
        panel([(-width*.35,-wheel),(0,-wheel),(-width*.10,-height*.60)],body)
        c.line([f(0,-wheel),f(width*.34,-wheel),f(width*.25,-height*.9)],body,11*scale)
        c.line([f(-width*.20,-height*.62),f(0,-height*.62)],rubber,13*scale)
        c.line([f(width*.20,-height),f(width*.32,-height)],rubber,9*scale)
        return

    h = height
    x = width/2
    wheel = .173*h
    sill = -.47*h
    panel([(-.76*x,sill),(-.56*x,-h),(.41*x,-h),(.75*x,sill)],gelap(body,.15))
    panel(vehicle_window(kind),glass)
    c.line([f(-.05*x,-.89*h),f(-.03*x,sill)],gelap(body,.22),9*scale)
    panel([(-x,-.37*h),(-.76*x,sill),(.75*x,sill),(x,-.35*h),
           (.98*x,-.19*h),(-.97*x,-.19*h)],body)
    panel([(-.96*x,-.245*h),(.97*x,-.245*h),(.98*x,-.18*h),
           (-.94*x,-.18*h)],gelap(body,.24))
    c.line([f(-.70*x,-.42*h),f(.72*x,-.42*h)],terang(body,.24),5*scale)
    c.line([f(-.06*x,-.41*h),f(-.06*x,-.25*h)],gelap(body,.18),3*scale)
    c.line([f(.15*x,-.36*h),f(.27*x,-.36*h)],rim,6*scale)
    panel([(.89*x,-.34*h),(.985*x,-.34*h),(.975*x,-.28*h),(.89*x,-.28*h)],(249,226,166))
    for center in (-.66*x,.66*x):
        c.ell(*f(center,-wheel),wheel*scale,wheel*scale,rubber,4*scale,OUT)
        c.ell(*f(center,-wheel),wheel*.53*scale,wheel*.53*scale,rim,3*scale,OUT)
        if moving:
            from math import cos,sin
            c.line([f(center,-wheel),f(center+cos(time*5)*wheel*.46,-wheel+sin(time*5)*wheel*.46)],
                   rubber,3*scale)

def draw_open_door(kind, canvas, transform, scale, opening, color=None):
    from stik import OUT, gelap
    if opening <= 0.015:
        return
    width,height,_ = (ratio*H for ratio in VEHICLES[kind])
    hinge = .32*width
    swing = width*.16*opening
    paint = tuple(color or (90,137,157))
    def polygon(points, fill):
        canvas.poly([transform(*point) for point in points],fill,3*scale,OUT)
    polygon([(hinge,-.47*height),(hinge+swing,-.37*height),(hinge+swing,-.10*height),
             (hinge,-.19*height)],gelap(paint,.22))
    canvas.line([transform(hinge+swing*.67,-.30*height),
                 transform(hinge+swing*.90,-.29*height)],(203,209,210),3.5*scale,False)
