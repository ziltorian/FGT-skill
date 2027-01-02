"""Render an arbitrary-depth ownership window and actual leaf-interface view of a branch."""
import argparse
import textwrap
from pathlib import Path
from check_3d_table import load, validate, require
from hierarchy import hierarchy, depth, parent
from render_3d_fgt import quote, graph, interfaces, render_png

def render_branch(table,dest,branch,levels=2,scene=False,expected=None):
    doc,digest=load(Path(table))
    require(doc["schema"]=="FGT-1.3","branch rendering requires FGT-1.3")
    require(expected is None or digest==expected.lower(),"frozen SHA-256 mismatch")
    physical=validate(doc,scene)
    all_rows,_,children=hierarchy(doc)
    require(branch in all_rows,"unknown branch")
    require(type(levels) is int and levels>=1,"levels must be positive")
    dest=Path(dest);require(not dest.exists(),"choose unused output directory")
    def within(k):return k==branch or k.startswith(branch+".")
    window=[k for k in all_rows if within(k) and depth(k)-depth(branch)<levels]
    limit=set(window)
    dot=["digraph Ownership {",f'graph [rankdir=LR, labelloc=t, label={quote("Ownership only · "+branch+" · r"+str(doc["revision"])+" / "+digest[:12])}, bgcolor="#f6f8fa", dpi=160, fontname="DejaVu Sans"]',
         'node [shape=box, style="rounded,filled", fontname="DejaVu Sans"]; edge [style=dashed, color="#8293a4"]']
    for k in window:
        r=all_rows[k];omitted=sum(c not in limit for c in children[k])
        label=textwrap.fill(k,width=42)+"\n"+textwrap.fill(r["name"],width=28)+"\n"+r["kind"]+(f" [+{omitted} child branches]" if omitted else "")
        dot.append(f'{quote(k)} [label={quote(label)}, fillcolor="{("#e3d8f2" if r["kind"]=="assembly" else "#c6e4e7")}"]')
        if parent(k) in limit:dot.append(f'{quote(parent(k))} -> {quote(k)}')
    dot.append("}")
    tree,_=render_png("\n".join(dot))
    inside={k for k in physical if within(k)}
    # Include true boundary endpoints and links. No synthetic edges to logical ancestors.
    edges=[(a,b,l) for a,b,l in interfaces(physical) if a in inside or b in inside]
    shown=inside|{k for a,b,_ in edges for k in (a,b)}
    view={k:physical[k] for k in physical if k in shown}
    view_doc=dict(doc,source=f"Branch {branch} — {len(inside)} internal / {len(shown-inside)} external leaf endpoints",parts=list(view.values()))
    png,_=render_png(graph(view_doc,digest,view,edges))
    dest.mkdir(parents=True)
    (dest/"hierarchy_branch.png").write_bytes(tree)
    (dest/"physical_branch.png").write_bytes(png)
    (dest/"branch.md").write_text(f"# Branch {branch}\nPlan: {digest}\nOwnership depth window: {levels}\nInternal physical leaves: {len(inside)}\nExternal actual endpoints: {len(shown-inside)}\nActual physical edges touching branch: {len(edges)}\nNo synthetic interfaces.\n",encoding="utf-8")
    return dest
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path);p.add_argument("dest",type=Path)
    p.add_argument("--branch",required=True);p.add_argument("--levels",type=int,default=2)
    p.add_argument("--scene",action="store_true");p.add_argument("--expect-sha256")
    a=p.parse_args()
    try:print(render_branch(a.table,a.dest,a.branch,a.levels,a.scene,a.expect_sha256))
    except (ValueError,OSError) as exc:p.exit(1,f"FAIL {exc}\n")
