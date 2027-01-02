"""FGT-1.3 hierarchy: flat paths of unbounded practical depth, physical leaves only."""
from collections import defaultdict
import re

def valid_path(value):
    return isinstance(value,str) and re.fullmatch(r"[A-Z]+(?:\.[1-9][0-9]*)*",value) is not None

def parent(key):
    return key.rsplit(".",1)[0] if "." in key else None

def depth(key):
    return key.count(".")+1

def hierarchy(doc):
    """Validate the explicit ownership tree; return all rows, physical leaves, children."""
    def require(ok,msg):
        if not ok: raise ValueError(msg)
    require(isinstance(doc.get("parts"),list),"parts must be a flat row array")
    lod=doc.get("lod")
    require(isinstance(lod,dict) and type(lod.get("max_depth")) is int and lod["max_depth"]>=1
            and isinstance(lod.get("goal"),str) and lod["goal"].strip(),"lod.max_depth and lod.goal required")
    rows={}
    children=defaultdict(list)
    for row in doc["parts"]:
        require(isinstance(row,dict) and valid_path(row.get("id")),"invalid FGT-1.3 path ID (A, A.1, A.1.2, ...)")
        key=row["id"]
        require(key not in rows,f"duplicate hierarchy ID {key}")
        require(row.get("kind") in ("assembly","physical"),f"{key} requires kind assembly/physical")
        require(depth(key)<=lod["max_depth"],f"{key} exceeds declared LOD max_depth")
        rows[key]=row
        children[parent(key)].append(key)
    for key,row in rows.items():
        p=parent(key)
        require(p is None or p in rows,f"{key} missing explicit parent {p}")
        require(p is None or rows[p]["kind"]=="assembly",f"{key} parent {p} is a physical leaf; refine parent first")
        if row["kind"]=="assembly":
            require(bool(children[key]),f"{key} assembly has no child rows")
            require(not row.get("links"),f"{key} assembly cannot own physical interfaces; link actual leaves")
        else:
            require(not children[key],f"{key} physical row cannot also contain descendants")
    return rows,{k:v for k,v in rows.items() if v["kind"]=="physical"},children

def tree_lines(doc):
    rows,_,children=hierarchy(doc)
    pending=list(reversed(children[None]))
    lines=[]
    while pending:
        key=pending.pop();r=rows[key]
        lines.append((key,parent(key) or "—",depth(key),r["kind"],r["name"]))
        pending.extend(reversed(children[key]))
    return lines
