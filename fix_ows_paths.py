import xml.etree.ElementTree as ET
import pickle, base64, ast, os

def update_main_ows(fpath):
    print(f"Updating {fpath}...")
    tree = ET.parse(fpath)
    root = tree.getroot()
    
    # 1. Update Node 0 (CSV File Import)
    for p in root.findall(".//properties"):
        nid = p.get("node_id")
        fmt = p.get("format")
        txt = p.text or ""
        
        if nid == "0" and fmt == "literal":
            d = ast.literal_eval(txt.strip())
            d["_session_items_v2"] = [
                (
                    {"type": "AbsPath", "path": "D:/InvoiceIntelligence/data/historical_invoices.csv"},
                    {
                        "encoding": "utf-8",
                        "delimiter": ",",
                        "quotechar": '"',
                        "doublequote": True,
                        "skipinitialspace": True,
                        "quoting": 0,
                        "columntypes": [{"start": 0, "stop": 12, "value": "Auto"}],
                        "rowspec": [{"start": 0, "stop": 1, "value": "Header"}],
                        "decimal_separator": ".",
                        "group_separator": ""
                    }
                )
            ]
            d["dialog_state"] = {
                "directory": "D:/InvoiceIntelligence/data",
                "filter": "Text - comma separated (*.csv, *)"
            }
            p.text = repr(d)

        # 2. Update Node 8 (File widget)
        elif nid == "8" and fmt == "pickle":
            d = pickle.loads(base64.b64decode(txt.strip()))
            # Update recent_paths
            if "recent_paths" in d and len(d["recent_paths"]) > 0:
                first_rp = d["recent_paths"][0]
                first_rp.abspath = "D:/InvoiceIntelligence/new_invoice_for_orange.csv"
                first_rp.relpath = "new_invoice_for_orange.csv"
            p.text = base64.b64encode(pickle.dumps(d)).decode("ascii")

        # 3. Update Save Data nodes (7, 13, 15)
        elif nid in ["7", "13", "15"] and fmt == "literal":
            d = ast.literal_eval(txt.strip())
            d["stored_path"] = "D:/InvoiceIntelligence"
            if nid == "13":
                d["stored_name"] = "invoice_outliers.csv"
                d["auto_save"] = True
                d["add_type_annotations"] = False
            elif nid == "15":
                d["stored_name"] = "orange_scored_invoices.csv"
            elif nid == "7":
                d["stored_name"] = "invoices.tab"
            p.text = repr(d)

    tree.write(fpath, encoding="utf-8", xml_declaration=True)
    print(f"Successfully updated {fpath}!")

def update_copy_ows(fpath):
    print(f"Updating copy {fpath}...")
    tree = ET.parse(fpath)
    root = tree.getroot()
    
    for p in root.findall(".//properties"):
        nid = p.get("node_id")
        fmt = p.get("format")
        txt = p.text or ""
        
        if nid == "0" and fmt == "literal":
            d = ast.literal_eval(txt.strip())
            d["_session_items_v2"] = [
                (
                    {"type": "AbsPath", "path": "D:/InvoiceIntelligence/data/historical_invoices.csv"},
                    {
                        "encoding": "utf-8",
                        "delimiter": ",",
                        "quotechar": '"',
                        "doublequote": True,
                        "skipinitialspace": True,
                        "quoting": 0,
                        "columntypes": [{"start": 0, "stop": 12, "value": "Auto"}],
                        "rowspec": [{"start": 0, "stop": 1, "value": "Header"}],
                        "decimal_separator": ".",
                        "group_separator": ""
                    }
                )
            ]
            d["dialog_state"] = {
                "directory": "D:/InvoiceIntelligence/data",
                "filter": "Text - comma separated (*.csv, *)"
            }
            p.text = repr(d)

        elif nid == "8" and fmt == "pickle":
            d = pickle.loads(base64.b64decode(txt.strip()))
            if "recent_paths" in d and len(d["recent_paths"]) > 0:
                first_rp = d["recent_paths"][0]
                first_rp.abspath = "D:/InvoiceIntelligence/new_invoice_for_orange.csv"
                first_rp.relpath = "new_invoice_for_orange.csv"
            p.text = base64.b64encode(pickle.dumps(d)).decode("ascii")

        elif nid in ["7", "11", "15"] and fmt == "literal":
            d = ast.literal_eval(txt.strip())
            d["stored_path"] = "D:/InvoiceIntelligence"
            if nid == "15":
                d["stored_name"] = "invoice_outliers.csv"
                d["auto_save"] = True
                d["add_type_annotations"] = False
                d["filter"] = "Comma-separated values (*.csv)"
            elif nid == "11":
                d["stored_name"] = "orange_scored_invoices.csv"
                d["auto_save"] = True
                d["add_type_annotations"] = False
            elif nid == "7":
                d["stored_name"] = "invoices.tab"
            p.text = repr(d)

    tree.write(fpath, encoding="utf-8", xml_declaration=True)
    print(f"Successfully updated copy {fpath}!")

if __name__ == "__main__":
    update_main_ows("Invoice_Intelligence_Outlier.ows")
    update_main_ows("models/Invoice_Intelligence_Outlier.ows")
    if os.path.exists("Invoice_Intelligence_Outlier (1).ows"):
        update_copy_ows("Invoice_Intelligence_Outlier (1).ows")

