"""Create a readable FGT and functional graph from one frozen project table."""
import argparse
from collections import Counter, defaultdict
from html import escape
import json
from pathlib import Path
import re
import subprocess
import textwrap

from check_3d_table import load, require, validate
from hierarchy import tree_lines, hierarchy
from functional_contract import contract

COLORS = ("#c6e4e7", "#ffd7ba", "#f4efe5", "#dce4f2", "#ffe39b", "#e3d8f2", "#d8eed7")


def cell(value):
    if isinstance(value, dict):
        return "<br>".join(f"{cell(k)} = {cell(v)}" for k, v in value.items())
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False)
    # Keep arbitrary project labels literal inside a Markdown table.
    return re.sub(r"([\\`*_~|\[\]])", r"\\\1", escape(value)).replace("\n", "<br>")


def counts(doc, edges):
    parts = sum(r.get("kind")!="assembly" for r in doc["parts"])
    links = len(edges)
    if doc.get("inventory_kind") == "nodes":
        return f"Узлов {parts} · Связей {links}" if doc.get("language") == "ru" else f"Nodes {parts} · Relationships {links}"
    if doc.get("language") == "ru":
        return f"Деталей {parts} · Интерфейсов {links}"
    return f"Parts {parts} · Interfaces {links}"


def specification(doc, digest, edges):
    ru = doc.get("language") == "ru"
    lines = [f"# FGT · {cell(doc['source'])}", "",
             f"r{doc['revision']} · {counts(doc, edges)}",
             "", f"SHA-256 `{digest}`", "", cell(doc["scope"]), "",
             f"{cell(doc['units'])} · {cell(doc['axes'])}", "",
             ("| ID | Название | Функция | Связи | Геометрия | Критерий приёмки |" if ru else
              "| ID | Name | Function | Interfaces | Geometry | Acceptance check |"),
             "| --- | --- | --- | --- | --- | --- |"]
    if doc.get("assumptions"):
        lines[-2:-2] = [("Допущения · " if ru else "Assumptions · ") + cell(doc["assumptions"]), ""]
    for part in doc["parts"]:
        links = []
        for link in part.get("links",[]):
            detail = {k: v for k, v in link.items() if k not in ("to", "type") and v != ""}
            links.append(f"{cell(link['to'])} · {cell(link['type'])}<br>{cell(detail)}")
        function = cell(part["function"])
        if part.get("material"):
            function += "<br>" + cell(part["material"])
        fields = [cell(part["id"]), cell(part["name"] + (" [assembly]" if part.get("kind")=="assembly" else "")), function, "<br><br>".join(links) or "—",
                  cell(part.get("geometry","—")), cell(part["check"])]
        lines.append("| " + " | ".join(fields) + " |")
    if doc.get("shots"):
        lines.extend(["", "## Планы" if ru else "## Shots", ""])
        lines.extend(cell(shot) + "\n" for shot in doc["shots"])
    return "\n".join(lines) + "\n"


def interfaces(rows):
    # validate() has already checked both endpoints and every shared attribute.
    for a, part in rows.items():
        for link in part["links"]:
            b = link["to"]
            if b == "@world" or a > b:
                continue
            pair = link.get("direction", [a, b])
            require(pair in ([a, b], [b, a]), f"invalid direction for {a} / {b}")
            yield pair[0], pair[1], link


def quote(label):
    return json.dumps(label, ensure_ascii=False)


def graph(doc, digest, rows, edges):
    groups = defaultdict(list)
    for key, row in rows.items():
        groups[re.match("[A-Z]+", key).group()].append(row)
    names = doc.get("groups", {})
    title = (f"{textwrap.fill(doc['source'], width=64)}\n{counts(doc, edges)}"
             f"   ·   r{doc['revision']} / {digest[:12]}")
    lines = ["digraph FGT {",
             'graph [rankdir=LR, labelloc=t, bgcolor="#f6f8fa", pad=0.24, dpi=160, '
             'fontname="DejaVu Sans", fontsize=17, nodesep=0.24, ranksep=0.54, '
             f'label={quote(title)}]',
             'node [shape=box, style="rounded,filled", color="#476071", fontname="DejaVu Sans", '
             'fontsize=11, margin="0.12,0.07"]',
             'edge [color="#657f90", arrowsize=0.7, tailport=e, headport=w]']
    for index, (prefix, parts) in enumerate(sorted(groups.items())):
        name = prefix + (" · " + names[prefix] if names.get(prefix) else "")
        lines.extend([f"subgraph cluster_{prefix} {{",
                      f'graph [label={quote(name)}, fontsize=14, labeljust=r, color="#a6bac7", style=rounded, margin=14]',
                      f'node [fillcolor="{COLORS[index % len(COLORS)]}"]'])
        for part in parts:
            label = textwrap.fill(part["id"],width=42) + "\n" + textwrap.fill(part["name"], width=24)
            lines.append(f'{quote(part["id"])} [label={quote(label)}]')
        lines.append("}")
    parallel = Counter(tuple(sorted((a, b))) for a, b, _ in edges)
    for a, b, link in edges:
        attrs = ["dir=forward" if "direction" in link else "dir=none"]
        if link.get("highlight") is True and not link.get("functional_transfers"):
            attrs.append('color="#e46114", penwidth=2.6')
        transfers=link.get("functional_transfers",[])
        if isinstance(transfers,list) and transfers:
            directions={tuple(t["direction"]) for t in transfers if isinstance(t,dict) and t.get("direction") in ([a,b],[b,a])}
            if directions:
                attrs[0]="dir=both" if len(directions)==2 else ("dir=forward" if (a,b) in directions else "dir=back")
            attrs.append('color="#11865a", penwidth=2.5')
        if parallel[tuple(sorted((a, b)))] > 1 or link.get("key") or transfers:
            label = link["type"] + (": " + link["key"] if link.get("key") else "")
            if isinstance(transfers,list):
                label += "".join("\n"+str(t.get("requirement","?"))+": "+" → ".join(map(str,t.get("direction",[]))) for t in transfers if isinstance(t,dict))
            attrs.append(f'label={quote(label)}, fontsize=9, fontname="DejaVu Sans"')
        lines.append(f'{quote(a)} -> {quote(b)} [{", ".join(attrs)}]')
    if not rows:
        for i, shot in enumerate(doc["shots"]):
            lines.append(f'shot{i} [style=dashed, label={quote(shot["id"] + " · " + shot["camera"])}]')
    return "\n".join(lines + ["}"])


def render_png(dot, executable="dot"):
    """Keep the reference font where available. Only retry a known missing-font diagnostic."""
    for font in ("DejaVu Sans", "Segoe UI", "Arial", "Sans"):
        source = dot.replace('fontname="DejaVu Sans"', f'fontname="{font}"')
        result = subprocess.run([executable, "-Tpng"], input=source.encode(), capture_output=True, timeout=90)
        warning = result.stderr.decode(errors="replace").strip()
        require(result.returncode == 0, warning or "Graphviz failed")
        if not warning:
            break
        fallback = rf'couldn\'t load font "{re.escape(font)} [^"]+", falling back to "[^"]+", expect ugly output\.'
        require(not re.sub(fallback, "", warning).strip(), warning)
    else:
        raise ValueError(warning)
    require(result.stdout.startswith(b"\x89PNG\r\n\x1a\n") and result.stdout.endswith(bytes.fromhex("49454e44ae426082")),
            "invalid PNG output")
    return result.stdout, font


def render(table, dest, expected=None, scene=False):
    doc, digest = load(table)
    require(expected is None or digest == expected.lower(), "table differs from frozen revision")
    rows = validate(doc, scene)
    edges = list(interfaces(rows))
    md = specification(doc, digest, edges)
    dot = graph(doc, digest, rows, edges)
    png, font = render_png(dot)
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "FGT.md").write_text(md, encoding="utf-8", newline="\n")
    (dest / "functional_graph.png").write_bytes(png)
    result={"font":font,"revision":doc["revision"],"sha256":digest,"parts":len(rows),"interfaces":len(edges)}
    if doc["schema"]=="FGT-1.3":
        tree=["# Ownership / hierarchy (not physical links)",f"SHA-256: `{digest}`",f"LOD max depth: {doc['lod']['max_depth']}","",
              "| ID | Parent | Depth | Kind | Name |","|---|---|---:|---|---|"]
        for key,parent,d,kind,name in tree_lines(doc):
            tree.append(f"| {key} | {parent} | {d} | {kind} | {cell(name)} |")
        (dest/"hierarchy.md").write_text("\n".join(tree)+"\n",encoding="utf-8")
        audit=contract(doc,rows)
        lines=["# Functional requirements and planned routes",f"SHA-256: `{digest}`",f"Plan: {audit['status']} — actual completeness and kinematics NOT RUN",""]
        for req in doc.get("functional_contract",{}).get("requirements",[]):
            if not isinstance(req,dict): continue
            lines.extend([f"## {cell(req.get('id','?'))}: {cell(req.get('intent',''))}",f"Source: {cell(req.get('source',''))}",f"Mode: {cell(req.get('mode',''))}"])
            if req.get("mode")=="chain":
                lines.extend(["Required stages: "+cell(req.get("required_stages",[])), "Route: "+
                              " → ".join(f"{cell(s.get('part','?'))} ({cell(s.get('stages',[]))})" for s in req.get("route",[]) if isinstance(s,dict)),
                              "Hops: "+cell(req.get("hops",[])), "Constraints: "+cell(req.get("constraints",[]))])
            elif req.get("mode")=="excluded":
                lines.append("Exclusion: "+cell(req.get("scope_reason",""))+" / "+cell(req.get("scope_authority","")))
            else: lines.append("Local parts: "+cell(req.get("parts",[])))
            lines.extend(["Acceptance: "+cell(req.get("acceptance","")), ""])
        if audit["errors"]:lines.extend(["## Errors"]+["- "+cell(e) for e in audit["errors"]])
        (dest/"functional_routes.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
        result["hierarchy_nodes"]=len(doc["parts"])
        result["functional_plan"]=audit["status"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("dest", type=Path, help="new output directory")
    parser.add_argument("--expect-sha256")
    parser.add_argument("--scene", action="store_true", help="require a world datum per independent island")
    args = parser.parse_args()
    try:
        print(json.dumps(render(args.table, args.dest, args.expect_sha256, args.scene)))
    except (ValueError, OSError, OverflowError, RecursionError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"FAIL {exc}\n")
