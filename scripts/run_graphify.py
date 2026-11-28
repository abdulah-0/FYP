import json
import sys
from pathlib import Path
from graphify.detect import detect
from graphify.extract import collect_files, extract
from graphify.build import build_from_json
from graphify.cluster import cluster, score_all
from graphify.analyze import god_nodes, surprising_connections, suggest_questions
from graphify.report import generate
from graphify.export import to_json

out = Path("graphify-out")
out.mkdir(exist_ok=True)

det = detect(Path("."))
out.joinpath(".graphify_detect.json").write_text(json.dumps(det, ensure_ascii=False), encoding="utf-8")
print(f"Detected {det['total_files']} files")

code_files = []
for f in det.get("files", {}).get("code", []):
    p = Path(f)
    code_files.extend(collect_files(p) if p.is_dir() else [p])

ast_res = extract(code_files, cache_root=Path(".")) if code_files else {"nodes":[], "edges":[], "input_tokens":0, "output_tokens":0}
print(f"AST: {len(ast_res['nodes'])} nodes, {len(ast_res['edges'])} edges")

docs = det.get("files", {}).get("document", [])
sem_nodes = []
sem_edges = []
for doc in docs:
    p = Path(doc)
    if p.exists() and p.suffix in [".md", ".txt"]:
        node_id = f"doc:{p.name}"
        sem_nodes.append({"id": node_id, "label": p.name, "type": "document", "source_file": str(p)})
        if "architecture" in p.name:
            sem_edges.append({"source": node_id, "target": "System Architecture", "relation": "documents"})
        elif "implementation" in p.name:
            sem_edges.append({"source": node_id, "target": "Implementation Plan", "relation": "specifies"})
        elif "memory" in p.name:
            sem_edges.append({"source": node_id, "target": "Phase Status Log", "relation": "tracks"})

seen = {n["id"] for n in ast_res["nodes"]}
all_nodes = list(ast_res["nodes"])
for n in sem_nodes:
    if n["id"] not in seen:
        all_nodes.append(n)
        seen.add(n["id"])

all_edges = ast_res["edges"] + sem_edges

merged = {"nodes": all_nodes, "edges": all_edges, "hyperedges": [], "input_tokens": 0, "output_tokens": 0}
out.joinpath(".graphify_extract.json").write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")

G = build_from_json(merged, root=".", directed=False)
communities = cluster(G)
cohesion = score_all(G, communities)
gods = god_nodes(G)
surprises = surprising_connections(G, communities)

community_names = {
    0: "Edge Gateway & Ingestion Server",
    1: "ML Classifier & Feature Engineering",
    2: "Computer Vision & Pretrained Inference",
    3: "Deforestation & Remote Sensing",
    4: "Fusion Engine & Risk Rules",
    5: "Project Documentation & Specifications"
}
labels = {cid: community_names.get(cid, f"Subsystem {cid}") for cid in communities}
questions = suggest_questions(G, communities, labels)

to_json(G, communities, "graphify-out/graph.json", community_labels=labels)
rep = generate(G, communities, cohesion, labels, gods, surprises, det, {"input":0, "output":0}, ".", suggested_questions=questions)
out.joinpath("GRAPH_REPORT.md").write_text(rep, encoding="utf-8")
print(f"Graph complete: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, {len(communities)} communities")
