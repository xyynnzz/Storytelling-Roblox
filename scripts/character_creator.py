"""Build original Classic 2D cast specifications and validate their shared rig."""
from hashlib import sha256
from math import dist, isfinite
import random

from custom_assets import validate as validate_parts
from tokoh import KULIT, PRESET, casting
from voice_v12 import VoiceRegistry, object_hash

SCALES = {"child":.72,"teen":.91,"adult":1.,"senior":.94}
HAIR = {"rapi","jambul","keriting","bob","kuncir","uban","botak","acak","kepang","sanggul"}
CATEGORIES = {"main","supporting","recurring","guest","temporary","npc"}
OUTFIT_KEYS = {"kemeja","bawah","bawah_warna","sepatu","lengan","hoodie","krah","kancing","dasi",
               "peci","ransel","kacamata","component_uniform"}
BODY_KEYS = {"kulit","rambut","rambut_warna","skala","jk","bulu_mata","mata_warna","kumis","jenggot",
             "component_hair","component_face"}
PALETTES = [
    ([68,117,135],[53,62,88]), ([173,90,60],[58,66,70]), ([106,99,153],[75,65,93]),
    ([74,132,100],[53,65,72]), ([154,110,71],[61,83,92]), ([159,79,108],[72,63,84]),
]
COMPONENT_BOUNDS = {"component_hair":(-136,-135,136,190),
                    "component_face":(-90,-90,90,100),
                    "component_uniform":(-76,-288,76,-157)}


def motif(color, profile=False):
    """Original batik-inspired geometry in torso coordinates."""
    columns = (-25,5,31) if profile else (-48,-16,16,48)
    return [
        {"shape":"polygon","coords":[x,y-7,x+8,y,x,y+7,x-8,y],"color":color}
        for y in (-267,-240,-213,-186) for x in columns
    ]


def bun(color, profile=False):
    return [{"shape":"ellipse","coords":[-65 if profile else 48,-80,25,24],"color":color}]


def apron(color, profile=False):
    w = 36 if profile else 58
    return [{"shape":"polygon","coords":[-w+7,-268,w-7,-268,w,-158,-w,-158],"color":color},
            {"shape":"box","coords":[-16,-210,32,28],"color":[198,151,106]}]


def pair(front, side):
    return {"front":front,"side":side}


def create(brief, uid):
    seed = int.from_bytes(sha256(uid.encode()).digest()[:8],"big")
    rng = random.Random(seed)
    age = brief.get("age_group","adult")
    if age not in SCALES:
        raise ValueError(f"Kategori usia tidak dikenal: {age}")
    gender = brief.get("gender","unspecified")
    method = brief.get("method","modular")
    if method not in ("modular","derivation","original"):
        raise ValueError(f"Metode karakter tidak dikenal: {method}")
    selected = brief.get("derive_from")
    if method=="derivation" and selected not in PRESET:
        raise ValueError("Derivation memerlukan derive_from dari preset")
    source = PRESET.get(selected,{}) if method=="derivation" else {}
    shirt,pants = rng.choice(PALETTES)
    hair = rng.choice(("rapi","jambul","keriting","bob","kuncir","acak"))
    if age=="senior":
        hair = "uban"
    appearance = {
        "dasar":"classic_generated","nama":brief["name"],"jk":"p" if gender=="female" else "l",
        "kulit":source.get("kulit",rng.choice(("sawo","sawo_tua","terang","kuning_langsat"))),
        "rambut":hair,"rambut_warna":[146,143,153] if age=="senior" else rng.choice(
            ([38,34,39],[61,45,40],[49,40,54],[77,54,43])),
        "mata_warna":[52,41,49],"bulu_mata":gender=="female",
        "skala":SCALES[age]*{"short":.93,"average":1.,"tall":1.07}.get(brief.get("height","average"),1.),
        "kemeja":shirt,"lengan":"panjang","bawah":"celana","bawah_warna":pants,
        "sepatu":[56,50,63],"krah":False,"kancing":False,
    }
    hints = brief.get("design",{})
    if set(hints)-(BODY_KEYS|OUTFIT_KEYS):
        raise ValueError(f"Komponen karakter tidak dikenal: {sorted(set(hints)-(BODY_KEYS|OUTFIT_KEYS))}")
    appearance.update(hints)
    requests = brief.get("components",[])
    if "batik" in requests:
        tone = [225,177,118]
        appearance["component_uniform"] = pair(motif(tone),motif(tone,True))
    if "bun" in requests:
        tone = list(appearance["rambut_warna"])
        appearance["component_hair"] = pair(bun(tone),bun(tone,True))
    if "apron" in requests:
        tone = [148,94,69]
        appearance["component_uniform"] = pair(apron(tone),apron(tone,True))
    if set(requests)-{"batik","bun","apron"}:
        raise ValueError("Komponen prosedural tidak dikenal")
    wardrobe = {"default":{}}
    for key,variant in brief.get("outfits",{}).items():
        wardrobe[key] = validate_outfit(key,variant)
    identity = {key:value for key,value in appearance.items() if key not in OUTFIT_KEYS}
    voice = make_voice(uid,brief)
    validation = verify(appearance)
    for outfit in wardrobe.values():
        validate_appearance({**appearance,**outfit})
    VoiceRegistry({uid:voice})
    return {"appearance":appearance, "outfits":wardrobe, "identity_hash":object_hash(identity),
            "voice":voice,"seed":seed,"validation":validation,
            "rig":{"template":"classic_2d","arm_rig":"v13.1-r2","scale":appearance["skala"]},
            "expressions":{"template":"classic_2d","lip_sync":"v12"},
            "animation":{"template":"v13.1","interaction_quality":"v13.1"},
            "decisions":{"method":method,"derived_from":selected,"inferred":sorted(set(appearance)-set(hints)-{"dasar","nama"}),
                         "components":requests},
            "profile":{key:value for key,value in brief.items() if key not in ("design","outfits","voice")}}


def make_voice(uid,brief):
    gender = brief.get("gender","unspecified")
    notes = brief.get("voice",{})
    if set(notes)-{"accent","texture","style","intonation","pitch","tempo","pronunciation","emotional_range"}:
        raise ValueError("Override suara hanya untuk arahan penampilan")
    profile = dict(voice_id=uid+"-voice",identity_status="temporary",gender=gender,language="id-ID",
                   accent="Indonesia natural",texture="Suara natural yang jelas",
                   personality=brief.get("personality","Tenang dan wajar"),style="Percakapan sehari-hari",
                   intonation="Ikuti tujuan dialog",pitch=56 if gender=="female" else 45,tempo=154,
                   address={},word_choice="Bahasa Indonesia natural",pronunciation={},
                   emotional_range=["neutral","happy","sad","angry","surprised","confused","sarcastic"],
                   provider={"local":{"voice":"id"}})
    return {**profile,**notes}


def validate_outfit(name,outfit):
    from voiceover import valid_id
    if not valid_id(name) or name=="default" or not isinstance(outfit,dict) or set(outfit)-OUTFIT_KEYS:
        raise ValueError(f"Outfit mengubah komponen identitas atau ID invalid: {name}")
    return outfit


def validate_appearance(spec):
    if spec["rambut"] not in HAIR:
        raise ValueError(f"Rambut di luar katalog: {spec['rambut']}")
    scale = spec["skala"]
    if not isinstance(scale,(int,float)) or not isfinite(scale) or not .60<=scale<=1.18:
        raise ValueError("Skala karakter harus 0,60–1,18")
    if isinstance(spec["kulit"],str) and spec["kulit"] not in KULIT:
        raise ValueError("Warna kulit di luar palet")
    for key in ("kulit","rambut_warna","mata_warna","kemeja","bawah_warna","sepatu","dasi","ransel"):
        col = spec.get(key)
        if col is None or isinstance(col,(str,bool)):
            continue
        if not isinstance(col,(list,tuple)) or len(col)!=3 or any(type(n) is not int or not 0<=n<=255 for n in col):
            raise ValueError(f"Warna RGB invalid: {key}")
    for key,(left,top,right,bottom) in COMPONENT_BOUNDS.items():
        component = spec.get(key)
        if component is None:
            continue
        if not isinstance(component,dict) or set(component)!={"front","side"}:
            raise ValueError(f"Komponen {key} perlu geometri front dan side")
        for parts in component.values():
            for part in validate_parts(parts):
                shape,coords = part["shape"],part["coords"]
                if shape=="box":
                    x,y,w,h = coords
                    bounds = [(x,y),(x+w,y+h)]
                elif shape=="ellipse":
                    x,y,w,h = coords
                    bounds = [(x-w,y-h),(x+w,y+h)]
                else:
                    bounds = zip(coords[::2],coords[1::2])
                if any(not (left<=x<=right and top<=y<=bottom) for x,y in bounds):
                    raise ValueError(f"Komponen di luar anchor {key}")
    return spec


def verify(spec):
    validate_appearance(spec)
    from adegan import Aktor
    from interaction_polish import probe_rig
    from types import SimpleNamespace
    from camera_geometry import actor_box
    result = []
    for facing in ("depan","kiri","kanan"):
        scene = SimpleNamespace(film=SimpleNamespace(proj={"animasi":"v13.1","arm_rig":"v13.1-r2"}),when=lambda row:row["t"])
        scale = spec["skala"]
        target = [(-1 if facing=="kiri" else 1)*78*scale, -220*scale]
        if facing=="depan":
            target[0] = 159*scale
        actor = Aktor(scene,{"id":"candidate","x":0,"y":0,"hadap":facing,
                            "aksi":[{"t":.2,"jangkau":{"kanan":target},"baur":.2}]},{"candidate":spec})
        state,hands,_ = probe_rig(actor,.6)
        box = actor_box(actor,state)
        if dist(hands["R"]["pos"],target) > 2 or min(box.width,box.height)<=0:
            raise ValueError(f"Rig gagal validasi pada tampak {facing}")
        result.append(facing)
    fingerprint = ("rambut","rambut_warna","kulit","kemeja","bawah_warna","peci","kacamata","ransel")
    def signature(p):
        return [object_hash(p.get(k)) for k in fingerprint]
    candidate = signature(casting(spec))
    similarity = max(sum(a==b for a,b in zip(candidate,signature(p))) for p in PRESET.values())
    if similarity>=7:
        raise ValueError("Desain terlalu mirip dengan preset")
    return {"views":result,"ik_max_world_units":2,"style":"classic_2d","preset_max_similarity":similarity,
            "preset_traits_compared":len(fingerprint)}


def draw_component(canvas,preset,transform,scale,slot,view):
    from custom_assets import draw
    if component := preset.get(slot):
        draw(canvas,transform,scale,0,component[view])
