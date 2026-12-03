"""Persistent, series-scoped character identities and production casting."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import date
import fcntl
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import unicodedata

from character_creator import BODY_KEYS, CATEGORIES, OUTFIT_KEYS, create, validate_appearance, validate_outfit, verify
from tokoh import PRESET
from voice_v12 import object_hash

STATUSES = {"generated","validated","approved","revision_requested","locked","archived"}
USABLE = {"validated","approved","locked"}


def slug(text):
    normalized = unicodedata.normalize("NFKD", text).encode("ascii","ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+","_",normalized).strip("_")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,mode="w",encoding="utf-8",delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(value,output,ensure_ascii=False,indent=2)
            output.write("\n")
            output.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


class Registry:
    def __init__(self, root):
        self.root = Path(root)
        self.index_path = self.root/"registry.json"

    @contextmanager
    def edit(self):
        self.root.mkdir(parents=True,exist_ok=True)
        with (self.root/".registry.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            self.index = read(self.index_path) if self.index_path.exists() else {"version":1,"characters":{}}
            if self.index["version"]!=1:
                raise ValueError("Versi Character Registry tidak didukung")
            self.pending = {}
            yield
            for uid, entry in self.pending.items():
                digest = object_hash(entry)
                write(self.root/uid/(digest+".json"),entry)
                self.index["characters"][uid]["manifest"] = digest
            if self.pending:
                write(self.index_path,self.index)

    def matching(self, series, ref):
        key = slug(ref)
        if key in self.index["characters"]:
            return [key] if self.index["characters"][key]["series_id"]==series else []
        return [uid for uid,row in self.index["characters"].items()
                if row["series_id"]==series and key in row["aliases"]]

    def load(self, uid):
        if uid in self.pending:
            return self.pending[uid]
        digest = self.index["characters"][uid]["manifest"]
        if not re.fullmatch(r"[A-Z0-9_]+",uid) or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError("Manifest registry invalid")
        entry = read(self.root/uid/(digest+".json"))
        if object_hash(entry)!=digest or entry["id"]!=uid:
            raise ValueError(f"Checksum manifest berubah: {uid}")
        return entry

    def save(self, entry):
        uid = entry["id"]
        aliases = entry["profile"].get("aliases",[])
        name = entry["profile"]["name"]
        nickname = entry["profile"].get("nickname",name)
        self.index["characters"][uid] = {"series_id":entry["series_id"],"name":name,
                                         "aliases":sorted({slug(v) for v in [name,nickname,*aliases]})}
        self.pending[uid] = entry

    def resolve(self, series, ref, brief, episode):
        matches = self.matching(series,ref)
        if len(matches)>1:
            raise ValueError(f"Identitas ambigu {ref!r}: pilih {' / '.join(matches)}")
        if matches:
            entry = self.load(matches[0])
            if entry["status"] not in USABLE:
                raise ValueError(f"{entry['id']} berstatus {entry['status']}")
            return entry,"reused"
        if ref.upper().startswith("CHR_"):
            raise ValueError(f"Character ID belum terdaftar dalam seri: {ref}")
        data = dict(brief or {})
        data.setdefault("name",ref)
        category = data.setdefault("category","supporting")
        if category not in CATEGORIES or not slug(data["name"]):
            raise ValueError("Nama atau kategori karakter invalid")
        if data.get("appearance_status")=="mentioned":
            raise ValueError(f"Karakter hanya disebut: {ref}")
        prefix = f"CHR_{series}_{slug(data['name'])}"
        uid = next(f"{prefix}_{i:03d}" for i in range(1,len(self.index["characters"])+2)
                   if f"{prefix}_{i:03d}" not in self.index["characters"])
        entry = create(data,uid)
        digest = entry["identity_hash"]
        if any(self.load(other)["identity_hash"]==digest for other in self.matching(series,data["name"])):
            raise ValueError(f"Identitas visual ganda: {data['name']}")
        entry.update(id=uid,series_id=series,status="validated",category=category,asset_version=1,
                     created=date.today().isoformat(),first_appearance=episode,last_appearance=episode,
                     history={},relationships=data.get("relationships",{}))
        return entry,"generated"

    def update(self, uid, operation, data):
        entry = deepcopy(self.load(uid))
        if operation=="status":
            if data not in STATUSES or (data in USABLE and not entry.get("validation")):
                raise ValueError("Status karakter invalid")
            if entry["status"]=="locked" and data not in ("locked","archived"):
                raise ValueError("Identitas terkunci")
            entry["status"] = data
        elif operation=="outfit":
            name,outfit = data
            if entry["status"] in ("archived","locked") or name in entry["outfits"]:
                raise ValueError("Outfit terkunci, arsip, atau sudah tersedia")
            entry["outfits"][name] = validate_outfit(name,outfit)
            validate_appearance({**entry["appearance"],**outfit})
            entry["asset_version"] += 1
        elif operation=="revise":
            if entry["status"]!="revision_requested" or not data or set(data)-(BODY_KEYS|OUTFIT_KEYS):
                raise ValueError("Revisi memerlukan revision_requested dan komponen yang diizinkan")
            entry["appearance"].update(data)
            entry["validation"] = verify(entry["appearance"])
            for outfit in entry["outfits"].values():
                validate_appearance({**entry["appearance"],**outfit})
            identity = {k:v for k,v in entry["appearance"].items() if k not in OUTFIT_KEYS}
            entry["identity_hash"] = object_hash(identity)
            entry["rig"]["scale"] = entry["appearance"]["skala"]
            entry["asset_version"] += 1
            entry["status"] = "validated"
        elif operation=="promote":
            if entry["category"]!="npc" or entry["status"] not in ("validated","approved"):
                raise ValueError("Promosi memerlukan NPC aktif")
            entry["profile"]["aliases"] = [*entry["profile"].get("aliases",[]),entry["profile"]["name"]]
            entry["profile"]["name"] = data
            entry["category"] = "recurring"
        self.save(entry)


def compile_episode(source, registry):
    """Only actor appearances and dialogue speaker fields can introduce a role."""
    project = deepcopy(source)
    context = project.pop("character_creator")
    series, episode = slug(context["series_id"]),context["episode_id"]
    if not series or not isinstance(episode,str) or not slug(episode):
        raise ValueError("Series dan episode ID diperlukan")
    specs = context.get("briefs",{})
    cast = project.setdefault("tokoh",{})
    voices = project.setdefault("audio_v12",{}).setdefault("voices",{})
    report, seen = {}, {}
    bindings = {}
    with registry.edit():
        for scene_index,scene in enumerate(project["adegan"],1):
            actors = scene.setdefault("tokoh",[])
            scene_aliases = {}
            present = {row.get("id") for row in actors}
            for label in scene.pop("cast_present",[]):
                if label not in present:
                    actors.append({"id":label})
                    present.add(label)
            for line in scene.get("dialogue",[]):
                if line.get("on_screen") is True and line["speaker"] not in present:
                    actors.append({"id":line["speaker"]})
                    present.add(line["speaker"])
            for row in actors:
                selector = row.pop("character",None)
                actor = row.get("id")
                if not actor and not selector:
                    continue
                if selector is None and (actor in cast or actor in PRESET):
                    continue
                selector = selector or actor
                if isinstance(selector,str):
                    selector = {"ref":selector}
                ref = selector.get("ref") or selector.get("npc_key")
                if not ref:
                    raise ValueError("Karakter tanpa nama perlu npc_key yang stabil")
                key = slug(ref)
                if key not in seen:
                    brief = specs.get(ref,specs.get(key))
                    if not selector.get("ref") and not brief:
                        brief = {"name":ref,"category":"npc"}
                    entry,outcome = registry.resolve(series,ref,brief,episode)
                    if outcome=="generated":
                        registry.save(entry)
                    seen[key] = entry,outcome
                entry, outcome = seen[key]
                uid = entry["id"]
                variant = selector.get("outfit","default")
                if variant not in entry["outfits"]:
                    raise ValueError(f"Outfit tidak tersedia: {uid}/{variant}")
                render_id = uid if variant=="default" else f"{uid}-{variant}"
                if render_id in cast and render_id not in bindings:
                    raise ValueError(f"Cast ID bentrok: {render_id}")
                row["id"] = render_id
                row.setdefault("arm_rig",entry["rig"]["arm_rig"])
                cast[render_id] = {**entry["appearance"],**entry["outfits"][variant],"nama":entry["profile"]["name"]}
                bindings[render_id] = uid
                voices[uid] = entry["voice"]
                for field in ("dasar","rambut","kemeja","bawah","kulit","skala_dasar","skala"):
                    if field in row:
                        raise ValueError(f"Gunakan outfit atau profil registry untuk {render_id}/{field}")
                for label in (actor,ref,uid,render_id):
                    if label:
                        if label in report.get("_scene_bindings",{}) and report["_scene_bindings"][label]!=render_id:
                            raise ValueError(f"Alias ganda dalam adegan: {label}")
                        report.setdefault("_scene_bindings",{})[label] = render_id
                for alias in registry.index["characters"][uid]["aliases"]:
                    scene_aliases.setdefault(alias,set()).add(render_id)
                history = entry["history"].setdefault(episode,[])
                appearance = {"scene":scene.get("id",str(scene_index)),
                              "outfit":variant,"render_id":render_id}
                if appearance not in history:
                    history.append(appearance)
                    entry["last_appearance"] = episode
                    registry.save(entry)
                report[uid] = {"mode":report.get(uid,{}).get("mode",outcome),"identity_hash":entry["identity_hash"],
                               "asset_version":entry["asset_version"],"rig":entry["rig"]}
            labels = report.pop("_scene_bindings",{})
            for index,row in enumerate(actors):
                if "x" not in row:
                    row["x"] = (index-(len(actors)-1)/2)*320
                    row.setdefault("y",100)
            rewrite_scene(scene,labels,bindings,cast,scene_aliases)
        project["character_bindings"] = bindings
        project.setdefault("animasi","v13.1")
        project.setdefault("arm_rig","v13.1-r2")
    return project,report


def rewrite_scene(scene, labels, bindings, cast, aliases):
    """Rewrite only actor-valued production fields. Leave user dialogue intact."""
    def resolve(label, strict=False):
        if label in labels:
            return labels[label]
        matches = aliases.get(slug(label),())
        if len(matches)==1:
            return next(iter(matches))
        if strict and matches:
            raise ValueError(f"Identitas ambigu dalam adegan {label!r}: pilih {' / '.join(sorted(matches))}")
        return label

    def visit(value):
        if isinstance(value,list):
            return [visit(v) for v in value]
        if not isinstance(value,dict):
            return value
        actor_fields = {"speaker","actor","oleh","tokoh","character","follow_id","foreground"}
        result = {}
        for key,item in value.items():
            if isinstance(item,str) and (key in actor_fields or key in ("to","target","ke","pemilik")):
                result[key] = resolve(item,key in actor_fields)
            elif key in ("fokus","targets","actors","from","target") and isinstance(item,list):
                result[key] = [resolve(v) if isinstance(v,str) else visit(v) for v in item]
            else:
                result[key] = visit(item)
        return result

    scene.update(visit(scene))
    for line in scene.get("dialogue",[]):
        speaker = line["speaker"]
        if speaker in bindings:
            line["character_id"] = bindings[speaker]
            line.setdefault("voice",bindings[speaker])
            line["speaker_label"] = cast[speaker]["nama"]
        elif speaker not in PRESET and speaker not in {a.get("id") for a in scene["tokoh"]} and line.get("bus")!="narration":
            raise ValueError(f"Speaker baru tanpa kemunculan visual: {speaker}")



def screenplay(source):
    """Convert scene headings, visible cast cues, and speaker lines to a production brief."""
    project = {"judul":source.stem,"audio_mode":"v12","character_creator":{"briefs":{}},
               "adegan":[]}
    scene = None
    for number,line in enumerate(source.read_text(encoding="utf-8").splitlines(),1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key,separator,value = line.partition(":")
        value = value.strip()
        if not separator:
            raise ValueError(f"Baris naskah {number} memerlukan penanda atau pembicara")
        if key in ("SERIES","EPISODE"):
            project["character_creator"][key.lower()+"_id"] = value
        elif key=="CHARACTER":
            brief = json.loads(value)
            project["character_creator"]["briefs"][brief["name"]] = brief
        elif key=="SCENE":
            name,map_name,duration = (part.strip() for part in value.split("|"))
            scene = {"id":name,"latar":map_name,"durasi":float(duration),"cast_present":[],"dialogue":[]}
            project["adegan"].append(scene)
        elif scene is None:
            raise ValueError(f"Baris {number} harus berada dalam adegan")
        elif key=="CAST":
            scene["cast_present"].extend(part.strip() for part in value.split("|"))
        else:
            # Speaker labels introduce an on-screen role. Names inside the line are literal text.
            at,text = value.split("|",1)
            scene["dialogue"].append({"id":f"line-{number}","speaker":key.strip(),"start":float(at),
                                      "text":text.strip(),"on_screen":True})
    return project

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--registry",type=Path,required=True)
    commands = cli.add_subparsers(dest="command",required=True)
    compile_cmd = commands.add_parser("compile")
    compile_cmd.add_argument("source",type=Path)
    compile_cmd.add_argument("project",type=Path)
    compile_cmd.add_argument("--no-previews",action="store_true")
    update = commands.add_parser("update")
    update.add_argument("id")
    update.add_argument("operation",choices=("status","outfit","promote","revise"))
    update.add_argument("value")
    update.add_argument("--name")
    args = cli.parse_args()
    registry = Registry(args.registry)
    if args.command=="compile":
        project,report = compile_episode(read(args.source) if args.source.suffix==".json" else screenplay(args.source),registry)
        write(args.project/"proyek.json",project)
        write(args.project/"cast-report.json",report)
        generated = [uid for uid,row in report.items() if row["mode"]=="generated"]
        if generated and not args.no_previews:
            from character_preview import sheet
            destination = args.project/"previews"
            destination.mkdir(parents=True,exist_ok=True)
            with registry.edit():
                entries = [registry.load(uid) for uid in generated]
            for entry in entries:
                sheet(entry,destination/(entry["id"]+".jpg"))
    else:
        value = args.value
        if args.operation=="outfit":
            value = (args.name,read(Path(args.value)))
        elif args.operation=="revise":
            value = read(Path(args.value))
        with registry.edit():
            registry.update(args.id,args.operation,value)


if __name__=="__main__":
    main()
