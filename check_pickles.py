import xml.etree.ElementTree as ET
import pickle, base64

tree = ET.parse("Invoice_Intelligence_Outlier.ows")
for p in tree.getroot().findall(".//properties"):
    nid = p.get("node_id")
    fmt = p.get("format")
    if fmt == "pickle":
        try:
            d = pickle.loads(base64.b64decode(p.text.strip()))
            s = repr(d)
            if "C:/Users/Raza" in s or "InvoiceIntelligence" in s:
                print(f"Node {nid} has C:/ references in pickle!")
                for k, v in d.items():
                    if "C:/Users/Raza" in repr(v):
                        print(f"  {k} -> {repr(v)[:200]}")
        except Exception as e:
            print(f"Error node {nid}: {e}")

