import xml.etree.ElementTree as ET
import pickle, base64, ast

new_path = r"C:/Users/Raza/.gemini/antigravity/brain/77bfbf99-d90f-431b-bd64-8399ad692914/.user_uploaded/media_1794130611038_04641f14.ows"
old_path = r"C:\Users\Raza\InvoiceIntelligence\Invoice_Intelligence_Outlier.ows"

tree_new = ET.parse(new_path)
tree_old = ET.parse(old_path)

def dump_ows(tree):
    root = tree.getroot()
    nodes = {n.get("id"): (n.get("name"), n.get("title")) for n in root.findall(".//node")}
    links = [(l.get("source_node_id"), l.get("source_channel"), l.get("sink_node_id"), l.get("sink_channel")) for l in root.findall(".//link")]
    
    props = {}
    for p in root.findall(".//properties"):
        nid = p.get("node_id")
        fmt = p.get("format")
        txt = p.text or ""
        try:
            if fmt == "pickle":
                d = pickle.loads(base64.b64decode(txt.strip()))
            else:
                d = ast.literal_eval(txt.strip())
            props[nid] = (fmt, d)
        except Exception as e:
            props[nid] = (fmt, str(e))
    return nodes, links, props

nodes_new, links_new, props_new = dump_ows(tree_new)
nodes_old, links_old, props_old = dump_ows(tree_old)

print("=== NODES IN NEW UPLOAD ===")
for nid, (name, title) in sorted(nodes_new.items(), key=lambda x: int(x[0])):
    print(f"Node {nid:2s}: {name} ({title})")

print("\n=== LINKS IN NEW UPLOAD ===")
for s, sc, t, tc in links_new:
    print(f"  {s} [{sc}] ---> {t} [{tc}]")

print("\n=== DIFFERENCES BETWEEN OLD AND NEW ===")
all_nids = set(props_new.keys()).union(set(props_old.keys()))
for nid in sorted(all_nids, key=lambda x: int(x)):
    name, title = nodes_new.get(nid, ("Unknown", "Unknown"))
    p_new = props_new.get(nid, (None, {}))[1]
    p_old = props_old.get(nid, (None, {}))[1]
    
    diffs = []
    if isinstance(p_new, dict) and isinstance(p_old, dict):
        keys = set(p_new.keys()).union(set(p_old.keys()))
        for k in sorted(keys):
            if k in ["savedWidgetGeometry", "__version__", "context_settings"]:
                continue
            v_new = p_new.get(k)
            v_old = p_old.get(k)
            if v_new != v_old:
                diffs.append((k, v_old, v_new))
    if diffs:
        print(f"\n--- Node {nid}: {name} ({title}) ---")
        for k, v_old, v_new in diffs:
            print(f"  {k}:")
            print(f"     OLD: {repr(v_old)[:80]}")
            print(f"     NEW: {repr(v_new)[:80]}")

# Also check Select Columns context settings in Node 3, 9, 11
print("\n=== CHECKING COLUMN SELECTIONS (Node 3, 9, 11) ===")
for nid in ["3", "9", "11"]:
    if nid in props_new and isinstance(props_new[nid][1], dict):
        d = props_new[nid][1]
        cs = d.get("context_settings", [])
        print(f"\nNode {nid} has {len(cs)} contexts:")
        for idx, c in enumerate(cs):
            val = getattr(c, "values", {})
            hints = val.get("domain_role_hints", None)
            if hints:
                print(f"  Context {idx}: {hints[0]}")

