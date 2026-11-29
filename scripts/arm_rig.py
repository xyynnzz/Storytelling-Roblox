"""Classic arm hinge in body coordinates, before mirroring or projection."""
from dataclasses import dataclass
from math import acos, atan2, cos, degrees, hypot, pi, radians, sin, sqrt

from stik import clamp, e_io, font, lerp

MODE = "v13.1-r2"
MAX_FLEX = radians(145)
MIN_IK_FLEX = radians(.5)
REAR_CUT = radians(-135)
REAR_BLEND = radians(26)
MIN_SHOULDER, MAX_SHOULDER = radians(-115), radians(195)
# In profile both elbows flex towards local forward (+x). The front view
# projects each hinge towards its own outside edge.
PROFILE_SHOULDER = (0., -265.)
PROFILE_LENGTHS = (65., 63.)
FRONT_GRIP_INSET = 12.


@dataclass(frozen=True)
class Arm:
    shoulder: tuple
    elbow: tuple
    wrist: tuple
    flex: float
    pole: int


def hinge_pose(shoulder, lengths, pole, shoulder_angle, flex, target=None, weight=0.):
    """Blend shoulder heading and unsigned hinge flex in a single IK branch."""
    upper, lower = lengths
    # Heading is measured from down towards the hinge's forward direction.
    shoulder_angle = clamp(shoulder_angle,MIN_SHOULDER,MAX_SHOULDER)
    flex = clamp(abs(flex), 0., MAX_FLEX)
    if target is not None and weight > 0:
        dx, dy = target[0]-shoulder[0], target[1]-shoulder[1]
        reach = hypot(dx,dy)
        # Limit fold and keep the extended arm clear of the 180-degree singularity.
        def bound(angle):
            return sqrt(upper**2+lower**2+2*upper*lower*cos(angle))
        distance = clamp(reach,bound(MAX_FLEX),bound(MIN_IK_FLEX))
        solved_flex = acos(clamp((distance**2-upper**2-lower**2)/(2*upper*lower),-1.,1.))
        offset = atan2(lower*sin(solved_flex),upper+lower*cos(solved_flex))
        if reach > 1e-6:
            heading = (atan2(pole*dx,dy)-REAR_CUT)%(2*pi)
            # The branch cut lies in the space behind and above the shoulder.
            # Ease out IK there so a target crossing the cut cannot snap the arm.
            weight *= e_io(min(heading,2*pi-heading)/REAR_BLEND) * e_io(reach/(upper*.12))
            goal = clamp(heading+REAR_CUT-offset,MIN_SHOULDER,MAX_SHOULDER)
            shoulder_angle = lerp(shoulder_angle,goal,weight)
        else:
            weight = 0.
        flex = lerp(flex,solved_flex,weight)
    x,y = shoulder
    elbow = (x+pole*upper*sin(shoulder_angle),y+upper*cos(shoulder_angle))
    wrist = (elbow[0]+pole*lower*sin(shoulder_angle+flex),
             elbow[1]+lower*cos(shoulder_angle+flex))
    return Arm(shoulder,elbow,wrist,flex,pole)


def solve_view(state, scale, side, facing):
    from interaction_polish import align_seat
    from tokoh import FORE_ARM, HIP_Y, SHOULDER_X, SHOULDER_Y, SIT_DROP, UP_ARM

    profile = facing != "depan"
    sign = -1 if side == "L" else 1
    mirror = -1 if facing == "kiri" else 1
    lean = radians(state.get("lean",0))
    sx,sy = state.get("squash",(1.,1.))
    state = align_seat(state,-150 if profile else HIP_Y-6,scale)
    x,y = state["x"],state["y"]+state.get("hop",0)
    drop = state["sit"]*SIT_DROP + state.get("body_drop",0)
    co,si = cos(lean),sin(lean)

    def world(px,py):
        py += drop
        return x+(px*co-py*si)*scale*sx*mirror, y+(px*si+py*co)*scale*sy

    def local(wx,wy):
        a,b = (wx-x)/(scale*sx*mirror),(wy-y)/(scale*sy)
        return a*co+b*si, b*co-a*si-drop

    a,e,_ = state["arms"][side]
    reach = state.get("reach",{}).get(side)
    weight = reach[2] if reach else 0.
    # Ramp out shoulder sway during reach, avoiding a pivot jump at first contact.
    sway = state.get("shoulder_sway",0)*sign*(1-weight)
    if profile:
        shoulder = PROFILE_SHOULDER[0],PROFILE_SHOULDER[1]+sway
        lengths = PROFILE_LENGTHS
        pole = 1
        heading,flex = radians(a*.85),radians(e*.75)
        inset = 0.
    else:
        shoulder = sign*SHOULDER_X, SHOULDER_Y+20+sway
        lengths = UP_ARM,FORE_ARM-FRONT_GRIP_INSET
        pole = sign
        gain = lerp(.35,1., e_io((max(a,abs(e))-14)/20))
        heading,flex = radians(a*gain),radians(e*gain)
        inset = FRONT_GRIP_INSET
    arm = hinge_pose(shoulder,lengths,pole,heading,flex,local(*reach[:2]) if weight else None,weight)
    wrist = arm.wrist
    tip = tuple(p+(p-j)*inset/lengths[1] for p,j in zip(wrist,arm.elbow))
    return (world(*shoulder),world(*arm.elbow),world(*wrist),world(*tip)), arm


def projected_arm(state, scale, side):
    """Project both silhouette endpoints during a turn, including the joints."""
    views = state.get("arm_views", ((state["hadap"],1.),))
    points = [[0.,0.] for _ in range(4)]
    flex = 0.
    for facing, amount in views:
        geometry, arm = solve_view(state,scale,side,facing)
        for result, vector in zip(points,geometry):
            for axis in range(2):
                result[axis] += vector[axis]*amount
        flex += degrees(arm.flex)*amount
    shoulder,elbow,wrist,tip = map(tuple,points)
    reach = state.get("reach",{}).get(side)
    return {
        "shoulder":shoulder, "elbow":elbow, "pos":wrist, "tip":tip, "flex":flex,
        "ang":atan2(tip[1]-elbow[1],tip[0]-elbow[0]),
        "target":reach[:2] if reach and reach[2]>.001 else None,
    }


def draw_debug(canvas, hands):
    for side, color in (("L",(92,218,255)),("R",(255,164,71))):
        arm = hands.get(side,{})
        if "shoulder" not in arm:
            continue
        points = [canvas.P(*arm[key]) for key in ("shoulder","elbow","pos")]
        d = canvas.d
        d.line(points, fill=(25,27,36), width=6*canvas.ss)
        d.line(points, fill=color, width=3*canvas.ss)
        r = 5*canvas.ss
        for x,y in points:
            d.ellipse((x-r,y-r,x+r,y+r),fill=color,outline=(25,27,36),width=2*canvas.ss)
        x,y = points[1]
        label_font = font("bold",17*canvas.ss)
        d.text((x+(12 if side=="R" else -67)*canvas.ss,y-9*canvas.ss),
               f"{side} {arm['flex']:.0f}°",font=label_font,fill=color,
               stroke_width=2*canvas.ss,stroke_fill=(25,27,36))
        if arm["target"] is not None:
            x,y = canvas.P(*arm["target"])
            d.line(((x-r,y),(x+r,y)),fill=(245,255,135),width=2*canvas.ss)
            d.line(((x,y-r),(x,y+r)),fill=(245,255,135),width=2*canvas.ss)
