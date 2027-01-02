"""Read-only mesh topology audit. No CAD/geometry library needed.

Connect faces through shared EDGES, not objects, vertices, overlapping bounds,
materials, or intersecting volumes. Exact-position indexing reconstructs STL
triangle soup and material seams without proximity welding or modifying a file.
"""
from collections import Counter, defaultdict
import math


def analyze(vertices, faces, loose_edges=0, merge_exact=True):
    vertices = list(vertices)
    faces = list(faces)
    unique, remap = {}, []
    coords = []
    for p in vertices:
        p = tuple(float(x) for x in p)
        if len(p) != 3 or not all(math.isfinite(x) for x in p):
            raise ValueError("non-finite or invalid vertex coordinates")
        if p not in unique:
            unique[p] = len(unique)
        if merge_exact:
            remap.append(unique[p])
        else:
            remap.append(len(coords));coords.append(p)
    if merge_exact:
        coords = list(unique)
    edge_faces = defaultdict(list)
    triangles = []
    invalid = 0
    used_raw = set()
    for f in faces:
        if len(f) != 3 or any(type(i) is not int or i < 0 or i >= len(remap) for i in f):
            raise ValueError("invalid triangle indices")
        used_raw.update(f)
        a, b, c = (remap[i] for i in f)
        # Zero-area triangles cannot prove geometric connectivity.
        u = tuple(coords[b][j] - coords[a][j] for j in range(3))
        v = tuple(coords[c][j] - coords[a][j] for j in range(3))
        cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        if len({a,b,c}) != 3 or not any(cross):
            invalid += 1
            continue
        i = len(triangles)
        triangles.append((a,b,c))
        for e in ((a,b),(b,c),(c,a)):
            edge_faces[tuple(sorted(e))].append(i)
    # Union-find for face adjacency by full edges.
    parent = list(range(len(triangles)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for linked in edge_faces.values():
        for i in linked[1:]:
            parent[root(i)] = root(linked[0])
    groups = defaultdict(list)
    for i, f in enumerate(triangles):
        groups[root(i)].append(f)
    shells = []
    for group in groups.values():
        verts = {v for f in group for v in f}
        counts = Counter(tuple(sorted(e)) for a,b,c in group for e in ((a,b),(b,c),(c,a)))
        # Check vertex links: a surface vertex must have a single connected fan.
        # This catches pinched/bow-tie vertices even when every edge has incidence 2.
        incident = defaultdict(list)
        for a,b,c in group:
            incident[a].append((b,c));incident[b].append((a,c));incident[c].append((a,b))
        bad_vertices = 0
        for pairs in incident.values():
            adj = defaultdict(set)
            for a,b in pairs:
                adj[a].add(b);adj[b].add(a)
            pending = [next(iter(adj))]; seen = set()
            while pending:
                a = pending.pop()
                if a not in seen:
                    seen.add(a);pending.extend(adj[a]-seen)
            degrees = [len(n) for n in adj.values()]
            if len(seen) != len(adj) or any(d not in (1,2) for d in degrees) or degrees.count(1) not in (0,2):
                bad_vertices += 1
        boundary = sum(n == 1 for n in counts.values())
        nonmanifold = sum(n > 2 for n in counts.values())
        shells.append(dict(vertices=len(verts), triangles=len(group), boundary_edges=boundary,
                           nonmanifold_edges=nonmanifold, nonmanifold_vertices=bad_vertices,
                           watertight=boundary==0 and nonmanifold==0 and bad_vertices==0,
                           bounds=[[min(coords[v][k] for v in verts),max(coords[v][k] for v in verts)] for k in range(3)]))
    return dict(raw_vertices=len(vertices), vertices=len(unique), triangles=len(faces),
                component_count=len(shells), components=shells,
                degenerate_triangles=invalid,
                duplicate_triangles=sum(n-1 for n in Counter(tuple(sorted(f)) for f in triangles).values()),
                loose_vertices=len(vertices)-len(used_raw), loose_edges=loose_edges,
                index_method=("exact-position" if merge_exact else "native vertex indices")+"; face-edge adjacency")


def problems(stats, topology="closed"):
    errors = []
    if stats["component_count"] != 1:
        errors.append(f"expected 1 connected shell, found {stats['component_count']}")
    for k in ("degenerate_triangles","duplicate_triangles","loose_vertices","loose_edges"):
        if stats[k]:
            errors.append(f"{k}={stats[k]}")
    for i, shell in enumerate(stats["components"], 1):
        if shell["nonmanifold_edges"] or shell["nonmanifold_vertices"]:
            errors.append(f"shell {i} is nonmanifold")
        if topology == "closed" and not shell["watertight"]:
            errors.append(f"shell {i} is not watertight")
    return errors
