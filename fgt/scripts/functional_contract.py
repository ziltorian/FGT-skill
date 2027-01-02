"""Functional coverage and route validation; independent of ordinary assembly connectivity."""
from collections import Counter
import re

def text(v):
    return isinstance(v,str) and bool(v.strip())

def token(v):
    return text(v) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",v) is not None

def edge_key(a,b,kind,key):
    return (a,b,kind,key)

def check_id(prefix,a,b,kind,key):
    return f"{prefix}:{a}>{b}:{kind}:{key}"

def contract(doc, physical):
    """Return a diagnosable plan audit. No semantic/geometry PASS inferred from this."""
    if doc.get("inventory_kind","parts")!="parts" or not physical:
        return dict(status="NOT APPLICABLE",errors=[],requirements=[])
    data=doc.get("functional_contract")
    if data is None:
        return dict(status="NOT RUN",errors=["functional_contract missing: enumerate requirements from brief before modeling"],requirements=[])
    errors=[];results=[];ids=set();used_transfers=set()
    def need(ok,msg):
        if not ok: errors.append(msg)
        return bool(ok)
    if not need(isinstance(data,dict),"functional_contract must be an object"):
        return dict(status="FAIL",errors=errors,requirements=[])
    need(text(data.get("coverage_basis")),"coverage_basis must identify brief/reference and scope review")
    requirements=data.get("requirements")
    if not need(isinstance(requirements,list) and bool(requirements),"requirements must be a nonempty list"):
        return dict(status="FAIL",errors=errors,requirements=[])
    # Index exact typed/keyed local physical edges, not paths via assembly ancestors.
    edges={(a,l["to"],l["type"],l.get("key","")):l for a,r in physical.items() for l in r["links"] if l["to"]!="@world"}
    all_transfer_records=set()
    for (a,b,kind,key),link in edges.items():
        if "functional_transfers" not in link: continue
        ts=link["functional_transfers"]
        if not need(isinstance(ts,list) and bool(ts),f"{a}/{b}:{key} invalid functional_transfers"):continue
        seen=set()
        for t in ts:
            if not need(isinstance(t,dict),f"{a}/{b}:{key} malformed transfer"):continue
            rid=t.get("requirement");direction=t.get("direction");mode=t.get("mode")
            ok=need(token(rid) and direction in ([a,b],[b,a]) and mode in ("transmit","convert","support") and text(t.get("action")),
                    f"{a}/{b}:{key} invalid transfer (requirement/direction/mode/action)")
            if not ok: continue
            ident=(rid,*direction,kind,key)
            need(ident not in seen,f"duplicate transfer {ident}");seen.add(ident)
            all_transfer_records.add(ident)
    for req in requirements:
        start=len(errors)
        if not need(isinstance(req,dict),"invalid requirement record"):continue
        rid=req.get("id")
        if not need(token(rid) and rid not in ids,"missing/duplicate requirement id"):continue
        ids.add(rid)
        def must(ok,msg):return need(ok,f"{rid}: {msg}")
        must(text(req.get("intent")) and text(req.get("source")),"intent and brief/reference source required")
        mode=req.get("mode");checks=[]
        must(mode in ("chain","local","excluded"),"mode chain/local/excluded required")
        if mode=="excluded":
            must(text(req.get("scope_reason")) and text(req.get("scope_authority")),"excluded function needs explicit scope reason and authority/reference")
            must(not any(req.get(k) for k in ("route","hops","parts","constraints","required_stages","input","output")),"excluded function cannot claim a represented route")
            checks.append("scope")
        elif mode=="local":
            parts=req.get("parts")
            if must(isinstance(parts,list) and bool(parts) and all(isinstance(p,str) and p in physical for p in parts),"local function needs physical parts (not assembly IDs)"):
                must(len(set(parts))==len(parts),"duplicate local part")
                checks.extend(f"local:{p}" for p in parts)
            must(text(req.get("acceptance")),"acceptance criterion required")
            must(not any(req.get(k) for k in ("route","hops","constraints","required_stages","input","output")),"local mode cannot disguise a transfer route")
        elif mode=="chain":
            domain=req.get("domain")
            must(domain in ("control","drive","load","fluid","electrical","signal","thermal","other"),"invalid domain")
            inp,out=req.get("input"),req.get("output")
            must(isinstance(inp,str) and isinstance(out,str) and inp in physical and out in physical,"input/output must be physical IDs")
            stages=req.get("required_stages")
            stages_ok=must(isinstance(stages,list) and len(stages)>=2 and all(token(s) for s in stages)
                           and len(set(stages))==len(stages),"ordered, unique required_stages (>=2) needed")
            route=req.get("route")
            route_ok=must(isinstance(route,list) and len(route)>=2 and all(isinstance(s,dict) and isinstance(s.get("part"),str)
                          and s["part"] in physical and isinstance(s.get("stages"),list) and s["stages"]
                          and all(token(x) for x in s["stages"]) for s in route),"route needs >=2 physical steps with stages")
            must(text(req.get("acceptance")),"end-to-end acceptance criterion required")
            must(req.get("kinematics") in ("required","not_modeled","not_applicable"),"kinematics required/not_modeled/not_applicable needed")
            if domain in ("control","drive"):
                must(req.get("kinematics")!="not_applicable","control/drive must explicitly require or exclude kinematic proof")
            if route_ok:
                path=[s["part"] for s in route]
                must(path[0]==inp and path[-1]==out,"route doesn't reach declared endpoints")
                # Explicitly closed circuits may return to start; no other accidental loops.
                must(len(set(path))==len(path) or (inp==out and path[-1]==path[0] and len(set(path[:-1]))==len(path)-1),
                     "unexplained repeated route part")
                flattened=[x for s in route for x in s["stages"]]
                if stages_ok:
                    must(flattened==stages,"route does not cover every required stage once, in order")
                for step in route:
                    if len(step["stages"])>1:
                        must(text(step.get("integral_reason")),f"{step['part']} covers multiple stages without integral-body justification")
                    checks.extend(f"stage:{stage}:{step['part']}" for stage in step["stages"])
                hops=req.get("hops")
                if must(isinstance(hops,list) and len(hops)==len(path)-1,"one exact typed/keyed hop required per consecutive route pair"):
                    for a,b,hop in zip(path,path[1:],hops):
                        if not must(isinstance(hop,dict) and text(hop.get("type")) and text(hop.get("key")),"invalid hop type/key"):continue
                        kind,key=hop["type"],hop["key"]
                        link=edges.get(edge_key(a,b,kind,key))
                        if not must(link is not None,f"missing local interface {a} -> {b} ({kind}:{key})"):continue
                        transfers=link.get("functional_transfers",[])
                        match=[t for t in transfers if isinstance(t,dict) and t.get("requirement")==rid and t.get("direction")==[a,b]] if isinstance(transfers,list) else []
                        allowed=("transmit","convert","support") if domain=="load" else ("transmit","convert")
                        must(len(match)==1 and match[0].get("mode") in allowed and text(match[0].get("action")),
                             f"no explicit allowed directional transfer on {a} -> {b} ({kind}:{key}); assembly/support alone is insufficient")
                        used_transfers.add((rid,a,b,kind,key))
                        checks.append(check_id("hop",a,b,kind,key))
            constraints=req.get("constraints",[])
            if must(isinstance(constraints,list),"constraints must be an array"):
                seen=set()
                for c in constraints:
                    if not must(isinstance(c,dict) and all(text(c.get(k)) for k in ("a","b","type","key","check")),"invalid constraint (a,b,type,key,check required)"):continue
                    a,b,k,key=(c[x] for x in ("a","b","type","key"))
                    ref=(a,b,k,key)
                    must(ref in edges,f"missing required local constraint {ref}")
                    canonical=(tuple(sorted((a,b))),k,key)
                    must(canonical not in seen,"duplicate constraint");seen.add(canonical)
                    checks.append(check_id("constraint",a,b,k,key))
        if mode!="excluded": checks.append("acceptance")
        results.append(dict(id=rid,mode=mode,status="FAIL" if len(errors)>start else "PASS",checks=checks,
                            kinematics=req.get("kinematics","not_applicable")))
    need(any(r["mode"] in ("chain","local") for r in results),"at least one represented requirement needed for physical geometry")
    for transfer in sorted(all_transfer_records-used_transfers):
        errors.append(f"unclaimed functional transfer {transfer}; map to an actual route")
    return dict(status="FAIL" if errors else "PASS",errors=errors,requirements=results,
                limits="Declared requirements/route coverage only. Independent brief review and actual physical evidence still required.")
