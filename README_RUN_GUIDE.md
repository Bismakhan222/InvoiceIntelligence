
# Invoice Intelligence: Complete System & Run Guide

Yeh guide aapke project **Invoice Intelligence** ke tamam components, Machine Learning (Orange Data Mining) integration, OCR extraction, aur run karne ka mukammal tareeqa wazeh karti hai.

---

## 1. Project Architecture & Components Overview

```
InvoiceIntelligence/
│
├── data/
│   ├── app_orange_connected.py    <-- MAIN STREAMLIT APPLICATION (Updated & Corrected)
│   ├── app.py                     <-- Standalone scikit-learn app
│   ├── historical_invoices.csv    <-- Full 114-row historical benchmark dataset (USD, EUR, CLP)
│   └── README_RUN_GUIDE.md        <-- This comprehensive guide
│
├── invoices/                      <-- Sample test invoice images (JPEG/PNG)
│   ├── WhatsApp Image 2026-10-24 at 7.39.13 PM.jpeg
│   ├── WhatsApp Image 2026-10-24 at 7.39.14 PM (1).jpeg
│   ├── WhatsApp Image 2026-10-24 at 7.39.14 PM (2).jpeg
│   └── WhatsApp Image 2026-10-24 at 7.39.14 PM.jpeg
│
├── models/
│   └── Invoice_Intelligence_Outlier.ows  <-- Official Orange Data Mining Workflow Scheme
│
├── invoice_history.csv            <-- System record of verified processed invoices
├── new_invoice_for_orange.csv     <-- Active interface CSV sent to Orange File widget
├── invoice_outliers.csv           <-- Scored results exported by Orange Save Data widget
├── orange_scored_invoices.tab     <-- Orange TAB format backup
└── venv/                          <-- Python 3.13 Virtual Environment
```

---

## 2. Machine Learning – Orange Data Mining Integration Explained

Orange Data Mining workflow (`models/Invoice_Intelligence_Outlier.ows`) ke andar 16 nodes connect kiye gaye hain:

### Workflow Node Pipeline:
1. **Node 0 (CSV File Import)**: Historical invoice data (`invoices.csv` / `data/historical_invoices.csv`) ko import karta hai (Total 114 rows).
2. **Node 2 (Select Rows)**: Sirf **`CURRENCY == 'USD'`** invoices ko filter karta hai (Total 35 benchmark invoices).
3. **Node 3 (Select Columns)**: Feature column **`INVOICE_TOTAL`** ko select karta hai aur meta columns (`INVOICE_NUMBER`, `INVOICE_ID`, etc.) ko preserve karta hai.
4. **Node 8 (File Widget)**: Streamlit app se export hone wali nayi invoice file **`new_invoice_for_orange.csv`** ko read karta hai (Columns: `APP_ROW_ID`, `INVOICE_TOTAL`).
5. **Node 9 (Select Columns 1)**: Nayi invoice se `INVOICE_TOTAL` ko feature aur `APP_ROW_ID` ko meta select karta hai.
6. **Node 10 (Concatenate)**: Naye invoice aur purane 35 benchmark USD invoices ko ek hi dataset (36 rows) mein jorta hai.
7. **Node 11 (Select Columns 2)**: Concatenated dataset ke attributes aur metadata ko final model input ke liye align karta hai.
8. **Node 12 (Outliers 1 - Isolation Forest)**:
   - **Algorithm**: Isolation Forest (`outlier_method: 3`)
   - **Contamination**: `5%` (`isf_editor: {'cont': 5, 'replicable': True}`)
   - **Replicable**: `True` (Fixed random seed for deterministic mathematical consistency)
   - **Feature**: `INVOICE_TOTAL`
9. **Node 13 (Save Data 2)**: Outlier results ko **`invoice_outliers.csv`** mein write karta hai (`add_type_annotations: False`, `auto_save: True`).

### Model Decision Logic:
- Historical USD amounts ki mean **$1,732.02** hai (range: $6.00 se $20,551.18).
- Model 5% contamination par train hota hai.
- **Outliers (Yes)**: Extreme values jaise $20,551.18 aur $10,976.06 ko model outlier mark karta hai.
- **Inliers (No)**: Normal operational amounts ($6.00 se $7,125.34) inliers rehte hain.

---

## 3. Review of Fixes & Improvements Implemented

| Issue / Area | Previous Problem | Correction & Improvement |
|---|---|---|
| **Subtotal Misparsing** | `Subtotal 145,00` ko comma strip karke `14500.0` bana deta tha. | European decimal comma aur OCR dot-as-comma (`145,00` -> `145.00`) logic add kiya gaya. |
| **Invoice Number** | `US.001` dot hone ki wajah se `None` ho jata tha. | Regex ko dots, dashes, aur table pipes (`INVOICE # \| ... \|`) handle karne ke liye improve kiya gaya. |
| **Tax Due Extraction** | `Tax due 21.56` label mismatch ki wajah se miss ho jata tha. | `tax\s*(?:due\|amount)?` aur `Tex:` typo handling add ki gayi. |
| **Payment Terms vs Total** | "Total payment due in 30 days" mein `30` total ban jata tha. | Payment terms (`due in \d+ days`) ko exclude karke actual `TOTAL $ 971.56` extract kiya gaya. |
| **Mathematical Validation** | Verification fail ho rahi thi. | `Subtotal + Tax - Discount == Total` validation now yields **True** across all sample invoices. |
| **Interactive Verification Mode** | User OCR ghaltiyan adjust nahi kar sakta tha. | Streamlit mein **"Review & Adjust Fields"** form add kiya gaya jo real-time calculations update karta hai. |
| **Orange Data Table Missing Data (14.4%)** | New invoice row mein tamam attributes `?` thay aur historical rows mein `APP_ROW_ID` missing tha. | Full 12-column schema align kiya gaya (`APP_ROW_ID`, `INVOICE_NUMBER`, `CURRENCY`, `INVOICE_TOTAL`, etc.) taake Data Table mein **0% missing data** aaye. |
| **Orange Concatenate Freeze** | Concatenate widget `auto_commit: False` tha, jo manual click ke baghair rows aage nahi bhejta tha. | Workflow file mein `auto_commit: True` set kiya gaya taake naya data aate hi automatically Outliers widget ko forward ho. |
| **Pure Orange Machine Learning** | Python mein duplicate ML model train ho raha tha. | Python ka tamam ML code remove kar diya gaya. Ab ML decision **sirf aur sirf Orange Data Mining workflow** se aata hai. |
| **Orange Settings Management** | Workflow file ke parameters manually text editor mein dhoondne parte thay. | Streamlit app mein **Orange ML Settings panel** add kiya gaya jahan se contamination slider se update ho sakti hai aur direct `.ows` file save hoti hai. |

---

## 4. How to Run the Application

1. VS Code mein terminal kholein:
   ```powershell
   cd D:\InvoiceIntelligence
   ```

2. Virtual environment activate karein:
   ```powershell
   venv\Scripts\activate
   ```

3. Streamlit app chalayein:
   ```powershell
   streamlit run data\app_orange_connected.py
   ```

4. Browser mein app khul jayegi: `http://localhost:8501`.

---

## 5. End-to-End Workflow Testing

1. **Upload Invoice Image**: `invoices/` folder se koi bhi test image upload karein (e.g. `WhatsApp Image 2026-10-24 at 7.39.13 PM.jpeg` ya `7.39.14 PM.jpeg`).
2. **Review & Adjust**: Extracted details check karein; green success badge dikhayega ke `Subtotal + Tax = Total`.
3. **Machine Learning Anomaly Check**:
   - **In-App Tab**: Instant ML score aur Plotly distribution chart check karein.
   - **Orange GUI Tab**: "Send Invoice Amount to Orange" dabayein -> Orange GUI mein Reload & Save karein -> "Check Result Exported from Orange" dabayein.
4. **Save Invoice to History**: "Save Verified Invoice to History" dabayein. Duplicates automatically reject honge aur valid records history table mein save honge.
