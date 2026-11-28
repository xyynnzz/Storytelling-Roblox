"""2D subject geometry and safe framing for the cinematic camera."""
from dataclasses import dataclass
from math import cos, radians, sin

from navigation import SOLID
from stik import Cam, clamp, e_io, lerp
from tokoh import HEAD_Y, SIT_DROP


@dataclass(frozen=True)
class Box:
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top

    @property
    def center(self):
        return (self.left + self.right) / 2, (self.top + self.bottom) / 2

    def overlaps(self, other):
        return (self.left < other.right and self.right > other.left
                and self.top < other.bottom and self.bottom > other.top)

    @classmethod
    def union(cls, boxes):
        return cls(min(b.left for b in boxes), min(b.top for b in boxes),
                   max(b.right for b in boxes), max(b.bottom for b in boxes))


def actor_box(actor, st, crop="body"):
    """Conservative silhouette estimates using the original renderer's rig units."""
    s = st["s"] * actor.tk.p["skala"]
    root_y = st["y"] + st.get("hop", 0)
    drop = SIT_DROP * st.get("sit", 0) + st.get("body_drop", 0)
    x = st["x"]
    head_x = x + (st.get("head_shift", 0) * st["flip"] + sin(radians(st.get("lean", 0))) * 365) * s
    head_y = root_y + (HEAD_Y + drop) * s
    tilted = abs(st.get("tilt", 0))
    top = head_y - (140 + tilted * .48) * s
    rx = 158 if st.get("hadap") == "depan" else 135
    bottom = root_y + max(22, max((p[1] for p in st.get("feet", [])), default=0) + 18) * s
    if crop == "eyes":
        return Box(head_x - 94*s, head_y - 37*s, head_x + 94*s, head_y + 35*s)
    if crop == "head":
        return Box(head_x - rx*s, top, head_x + rx*s, head_y + 155*s)
    if crop == "chest":
        return Box(head_x - (rx+12)*s, top, head_x + (rx+12)*s, root_y + (-178+drop)*s)

    arm = max((abs(sin(radians(a))) + abs(sin(radians(a+e)))
               for a, e, _ in st.get("arms", {}).values()), default=0)
    reach = 98 + 64*arm
    leg = max((abs(p[0])+76 for p in st.get("feet", [])), default=95)
    rx = max(rx, reach, leg) + abs(head_x-x)/max(s, .01)
    torso = root_y + (-112 + drop)*s
    return Box(x-rx*s, top, x+rx*s, torso if crop == "waist" else bottom)


def prop_box(prop, x, y, scale):
    xy = prop.get("camera_box")
    if xy:
        x0, y0, x1, y1 = xy
    elif prop["jenis"].startswith("custom_") and prop.get("aset"):
        boxes = []
        for part in prop["aset"]:
            coords = part["coords"]
            if part["shape"] in ("ellipse", "box"):
                cx, cy, w, h = coords
                boxes.append(Box(cx-w/2, cy-h/2, cx+w/2, cy+h/2))
            else:
                boxes.append(Box(min(coords[::2]), min(coords[1::2]), max(coords[::2]), max(coords[1::2])))
        bounds = Box.union(boxes)
        x0, y0, x1, y1 = bounds.left, bounds.top, bounds.right, bounds.bottom
    elif prop["jenis"] in SOLID:
        half, _ = SOLID[prop["jenis"]]
        x0, y0, x1, y1 = -half, -max(120, half*1.1), half, 8
    else:
        x0, y0, x1, y1 = -55, -65, 55, 60
    # Rotate declared local corners to match prop drawing.
    r = radians(prop.get("rot", 0))
    points = [(a*cos(r)-b*sin(r), a*sin(r)+b*cos(r)) for a in (x0, x1) for b in (y0, y1)]
    return Box(x+min(p[0] for p in points)*scale, y+min(p[1] for p in points)*scale,
               x+max(p[0] for p in points)*scale, y+max(p[1] for p in points)*scale)


def framing(box, W, H, u, fill, lead=0, offset=(0, 0), portrait=False, protected=True):
    side, top, bottom = (.11, .12, .77) if portrait else (.085, .095, .79)
    z = min((1-2*side)*W/max(1,box.width), (bottom-top)*H/max(1,box.height)) / u * fill
    k = z*u
    cx, cy = box.center
    # Thirds create room on the side the subject looks or travels towards.
    cx += lead * W / k * (.10 if portrait else .13)
    cy += (.5-(top+bottom)/2)*H/k
    cx += offset[0]*W/k
    cy += offset[1]*H/k
    if protected:
        min_x, max_x = box.right-(.5-side)*W/k, box.left+(.5-side)*W/k
        min_y, max_y = box.bottom-(bottom-.5)*H/k, box.top+(.5-top)*H/k
        cx, cy = clamp(cx, min_x, max_x), clamp(cy, min_y, max_y)
    return Cam(cx, cy, z)


def interpolate_camera(a, b, amount):
    from math import log, exp
    cam = Cam(lerp(a.x,b.x,amount), lerp(a.y,b.y,amount), exp(lerp(log(a.z),log(b.z),amount)),
              lerp(a.r,b.r,amount), lerp(a.blur,b.blur,amount))
    cam.shk_x, cam.shk_y = lerp(a.shk_x,b.shk_x,amount), lerp(a.shk_y,b.shk_y,amount)
    return cam


def bound_camera(cam, W, H, u, bounds):
    xmin, xmax, ymin, ymax = bounds
    # The renderer crops its rotated raster, so this envelope is conservative.
    ox, oy = W/(2*u), H/(2*u)
    angle = radians(abs(cam.r))
    hw, hh = ox*cos(angle)+oy*sin(angle), oy*cos(angle)+ox*sin(angle)
    cam.z = max(cam.z, 2*hw/(xmax-xmin), 2*hh/(ymax-ymin))
    hw, hh = hw/cam.z, hh/cam.z
    cam.x = clamp(cam.x+cam.shk_x, xmin+hw, xmax-hw)-cam.shk_x
    cam.y = clamp(cam.y+cam.shk_y, ymin+hh, ymax-hh)-cam.shk_y
    return cam


def project(cam, W, H, u, x, y, depth=1.0):
    r = radians(cam.r if abs(cam.r) > .02 else 0.)
    z = 1+(cam.z-1)*depth
    dx = (x-(cam.x+cam.shk_x)*depth)*u*z
    dy = (y-(-300+(cam.y+cam.shk_y+300)*depth))*u*z
    scale = 1 + abs(r)*1.1
    return W/2+(dx*cos(r)+dy*sin(r))*scale, H/2+(-dx*sin(r)+dy*cos(r))*scale


def project_box(cam, W, H, u, box, depth=1.0):
    pts = [project(cam,W,H,u,x,y,depth) for x in (box.left,box.right) for y in (box.top,box.bottom)]
    return Box(min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts))


def overlap_face(cam, W, H, u, box, faces, depth):
    foreground = project_box(cam,W,H,u,box,depth)
    return any(foreground.overlaps(project_box(cam,W,H,u,b)) for b in faces)
