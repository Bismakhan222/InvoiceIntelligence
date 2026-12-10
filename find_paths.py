import xml.etree.ElementTree as ET
import pickle, base64, ast, re

def find_c_paths(fname):
    with open(fname, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    matches = set(re.findall(r'[A-Za-z]:/[^<"\',; \t\r\n]+', content))
    print(f"=== Paths in {fname} text: ===")
    for m in sorted(matches):
        print(" ", m)

find_c_paths("Invoice_Intelligence_Outlier.ows")
find_c_paths("Invoice_Intelligence_Outlier (1).ows")
find_c_paths("models/Invoice_Intelligence_Outlier.ows")

