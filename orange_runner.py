"""
Orange Data Mining Standalone Execution Bridge
Uses Orange 3's native engine installed at C:\\Users\\Raza\\AppData\\Local\\Programs\\Orange
to execute the exact pipeline from Invoice_Intelligence_Outlier.ows.
"""
import sys
import os
import ast
import tempfile
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np

# Suppress matplotlib tempdir warnings
os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

def run_orange_pipeline(workspace_dir: str):
    os.chdir(workspace_dir)
    
    # 1. Read settings directly from the .ows workflow file
    ows_candidates = [
        os.path.join(workspace_dir, "models", "Invoice_Intelligence_Outlier.ows"),
        os.path.join(workspace_dir, "Invoice_Intelligence_Outlier.ows"),
        os.path.join(workspace_dir, "Invoice_Intelligence_Outlier (1).ows"),
    ]
    
    contamination = 0.05
    replicable = True
    
    for ows_path in ows_candidates:
        if os.path.exists(ows_path):
            try:
                tree = ET.parse(ows_path)
                root = tree.getroot()
                for p in root.findall(".//properties"):
                    nid = p.get("node_id")
                    fmt = p.get("format")
                    if nid in ["12", "14", "5"] and fmt == "literal" and p.text:
                        d = ast.literal_eval(p.text.strip())
                        if "isf_editor" in d:
                            isf = d["isf_editor"]
                            if "cont" in isf:
                                contamination = float(isf["cont"]) / 100.0
                            if "replicable" in isf:
                                replicable = bool(isf["replicable"])
                            break
            except Exception:
                pass
            break

    # 2. Load historical invoices & new invoice
    hist_file = os.path.join(workspace_dir, "data", "historical_invoices.csv")
    new_file = os.path.join(workspace_dir, "new_invoice_for_orange.csv")
    out_file = os.path.join(workspace_dir, "invoice_outliers.csv")
    
    if not os.path.exists(new_file):
        print(f"Error: {new_file} does not exist.")
        return False

    df_new = pd.read_csv(new_file)
    df_hist = pd.read_csv(hist_file) if os.path.exists(hist_file) else pd.DataFrame()
    
    # Node 2 filter: CURRENCY == USD
    if not df_hist.empty and "CURRENCY" in df_hist.columns:
        df_hist = df_hist[df_hist["CURRENCY"].astype(str).str.strip().str.upper() == "USD"]
        
    # Node 10 Concatenate (New invoice first, followed by historical benchmarks)
    df_combined = pd.concat([df_new, df_hist], ignore_index=True)
    temp_csv = os.path.join(workspace_dir, "_temp_orange_input.csv")
    df_combined.to_csv(temp_csv, index=False)
    
    try:
        # 3. Import native Orange engine (lean import without GUI/Qt overhead)
        import Orange
        from Orange.classification.outlier_detection import IsolationForestLearner
        
        table = Orange.data.Table(temp_csv)
        
        # Exact Column Selection (Node 11 in Orange):
        # Attribute: INVOICE_TOTAL
        # Metas: all remaining columns (APP_ROW_ID, INVOICE_NUMBER, CURRENCY, etc.)
        inv_total_var = [v for v in table.domain.variables if v.name == "INVOICE_TOTAL"]
        if not inv_total_var:
            inv_total_var = [v for v in table.domain.metas if v.name == "INVOICE_TOTAL"]
        
        if inv_total_var:
            feat_var = inv_total_var[0]
            metas = [v for v in table.domain.variables + table.domain.metas if v.name != "INVOICE_TOTAL"]
            dom = Orange.data.Domain(attributes=[feat_var], metas=metas)
            table = table.transform(dom)
        
        # 4. Isolation Forest with workflow settings
        random_state = 42 if replicable else None
        learner = IsolationForestLearner(
            contamination=contamination,
            random_state=random_state,
        )
        classifier = learner(table)
        res = classifier(table)
        
        # 5. Extract Outlier results
        outlier_idx = [i for i, v in enumerate(res.domain.metas) if v.name == "Outlier"][0]
        outlier_var = res.domain.metas[outlier_idx]
        
        outliers_list = []
        for row in res:
            val = row.metas[outlier_idx]
            if np.isnan(val):
                outliers_list.append("No")
            else:
                outliers_list.append(str(outlier_var.values[int(val)]))
                
        df_combined["Outlier"] = outliers_list
        df_combined.to_csv(out_file, index=False)
        print(f"Orange execution complete! Outlier for {df_combined.iloc[0].get('APP_ROW_ID', 'row_0')}: {df_combined.iloc[0]['Outlier']}")
        return True
    finally:
        # Clean up temp
        if os.path.exists(temp_csv):
            try:
                os.remove(temp_csv)
            except Exception:
                pass

if __name__ == "__main__":
    workspace = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    run_orange_pipeline(workspace)
