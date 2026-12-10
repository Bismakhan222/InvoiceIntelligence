
import io
import csv
import re
from pathlib import Path
from datetime import datetime

import streamlit as st
import pandas as pd
import pytesseract
from PIL import Image, ImageOps, ImageEnhance
from sklearn.ensemble import IsolationForest


# ==================================================
# 1. CONFIGURATION
# ==================================================

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

st.set_page_config(
    page_title="Invoice Intelligence",
    page_icon="📄",
    layout="wide",
)

APP_DIR = Path(__file__).resolve().parent

HISTORY_FILE = APP_DIR / "invoice_history.csv"
ORANGE_HISTORY_FILE = APP_DIR / "invoice_outliers.csv"
ORANGE_INPUT_FILE = APP_DIR / "new_invoice_for_orange.csv"

HISTORY_COLUMNS = [
    "saved_at",
    "invoice_number",
    "dates",
    "subtotal",
    "tax",
    "discount",
    "total",
    "calculated_total",
    "total_matches",
    "filename",
]

NUMBER = r"\d[\d,]*(?:\.\d{1,2})?"
AMOUNT = rf"\$?\s*({NUMBER})"


# ==================================================
# 2. OCR
# ==================================================

def preprocess_image(image):
    image = ImageOps.exif_transpose(image)
    image = ImageOps.grayscale(image)

    if image.width < 1500:
        scale = 1500 / image.width
        image = image.resize(
            (1500, int(image.height * scale)),
            Image.Resampling.LANCZOS,
        )

    image = ImageOps.autocontrast(image)
    return ImageEnhance.Contrast(image).enhance(1.5)


def run_ocr(image_bytes, psm=6):
    with Image.open(io.BytesIO(image_bytes)) as source:
        image = source.convert("RGB")

    image = preprocess_image(image)

    return pytesseract.image_to_string(
        image,
        config=f"--oem 3 --psm {psm}",
    ).strip()


# ==================================================
# 3. EXTRACT INVOICE DETAILS
# ==================================================

def to_number(value):
    try:
        return float(value.replace(",", "").replace("$", "").strip())
    except (ValueError, AttributeError):
        return None


def find_amount(text, labels, exclude=None):
    for line in text.splitlines():
        if exclude and any(
            re.search(pattern, line, re.I)
            for pattern in exclude
        ):
            continue

        for label in labels:
            match = re.search(
                rf"{label}\s*[:.\-–—#]?\s*{AMOUNT}",
                line,
                re.I,
            )
            if match:
                value = to_number(match.group(1))
                if value is not None:
                    return value

    return None


def extract_invoice(text):
    invoice_number = None

    patterns = [
        r"\b(?:invoice|inv|bill)\s*"
        r"(?:number|no\.?|#)\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-]{2,})",
        r"\b(?:invoice|inv|bill)\s*[:#\-]\s*"
        r"([A-Z0-9][A-Z0-9/_\-]{2,})",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            invoice_number = match.group(1).strip("-/_ ")
            break

    subtotal = find_amount(
        text,
        [r"\bsub\s*-?\s*total\b", r"\bnet\s+total\b"],
    )

    tax = find_amount(
        text,
        [r"\b(?:sales\s+)?tax\b", r"\bVAT\b", r"\bGST\b"],
    )

    total = find_amount(
        text,
        [
            r"\bgrand\s+total\b",
            r"\binvoice\s+total\b",
            r"\btotal\s+amount\b",
            r"\btotal\s+payable\b",
            r"\bamount\s+due\b",
            r"\bbalance\s+due\b",
        ],
    )

    if total is None:
        total = find_amount(
            text,
            [r"\btotal\b"],
            exclude=[r"\bsub\s*-?\s*total\b"],
        )

    discount = find_amount(text, [r"\bdiscount\b"])

    if total is None:
        amounts = [
            to_number(match.group(1))
            for match in re.finditer(AMOUNT, text)
        ]
        amounts = [value for value in amounts if value is not None]
        if amounts:
            total = max(amounts)

    dates = re.findall(
        r"\b\d{4}-\d{2}-\d{2}\b|"
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        text,
    )

    calculated = None
    matches = None

    if subtotal is not None and tax is not None:
        calculated = round(subtotal + tax - (discount or 0), 2)
        if total is not None:
            matches = round(calculated, 2) == round(total, 2)

    return {
        "invoice_number": invoice_number or "",
        "dates": dates,
        "subtotal": subtotal,
        "tax": tax,
        "discount": discount,
        "total": total,
        "calculated_total": calculated,
        "total_matches": matches,
    }


# ==================================================
# 4. LOAD HISTORICAL USD AMOUNTS
# ==================================================

def load_historical_amounts(uploaded_csv=None):
    """
    Prefer Orange exported dataset.
    Agar user CSV upload kare to usay bhi use kar sakte hain.
    """

    if uploaded_csv is not None:
        df = pd.read_csv(uploaded_csv)
    elif ORANGE_HISTORY_FILE.exists():
        df = pd.read_csv(ORANGE_HISTORY_FILE, encoding="utf-8-sig")
    else:
        raise FileNotFoundError(
            "invoice_outliers.csv nahi mili. "
            "Historical invoice CSV upload karein."
        )

    df.columns = [str(c).strip() for c in df.columns]
    columns = {c.lower(): c for c in df.columns}

    amount_column = next(
        (
            columns[name]
            for name in [
                "invoice_total",
                "total",
                "transaction_amount",
                "amount",
            ]
            if name in columns
        ),
        None,
    )

    if amount_column is None:
        raise ValueError(
            "CSV mein INVOICE_TOTAL, total, "
            "transaction_amount ya amount column nahi mila."
        )

    amounts = pd.to_numeric(
        df[amount_column].astype(str).str.replace(",", "", regex=False),
        errors="coerce",
    )

    currency_column = columns.get("currency")
    if currency_column:
        currency = df[currency_column].astype(str).str.strip().str.upper()
        amounts = amounts[currency == "USD"]

    amounts = amounts.dropna()
    amounts = amounts[amounts >= 0]

    if len(amounts) < 10:
        raise ValueError(
            "ML ke liye kam az kam 10 valid historical amounts chahiye. "
            "Bari historical CSV upload karein."
        )

    return amounts.to_numpy(dtype=float), len(amounts)


# ==================================================
# 5. ML ANOMALY DETECTION
# ==================================================

def detect_anomaly(amount, historical_amounts, contamination):
    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=42,
    )

    model.fit(historical_amounts.reshape(-1, 1))

    prediction = model.predict([[float(amount)]])[0]
    score = model.decision_function([[float(amount)]])[0]

    return {
        "is_anomaly": prediction == -1,
        "score": float(score),
    }


# ==================================================
# 6. SAVE ORANGE INPUT
# ==================================================

def write_orange_input(amount):
    row_id = "APPROW_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    pd.DataFrame([{
        "APP_ROW_ID": row_id,
        "CURRENCY": "USD",
        "INVOICE_TOTAL": float(amount),
    }]).to_csv(ORANGE_INPUT_FILE, index=False, encoding="utf-8-sig")

    return row_id


# ==================================================
# 7. INVOICE HISTORY
# ==================================================

def load_invoice_history():
    if not HISTORY_FILE.exists():
        return []

    try:
        with HISTORY_FILE.open(
            "r", newline="", encoding="utf-8-sig"
        ) as file:
            return list(csv.DictReader(file))
    except (OSError, csv.Error):
        return []


def save_invoice(fields, filename):
    if fields["total"] is None:
        return False, "Invoice total nahi mila."

    if not fields["invoice_number"]:
        return False, "Invoice number nahi mila. OCR verify karein."

    history = load_invoice_history()

    for row in history:
        old_number = row.get("invoice_number", "").strip().casefold()
        old_total = row.get("total", "")

        try:
            same_total = round(float(old_total), 2) == round(fields["total"], 2)
        except (ValueError, TypeError):
            same_total = False

        if (
            old_number == fields["invoice_number"].strip().casefold()
            and same_total
        ):
            return False, "Yeh invoice pehle se history mein mojood hai."

    new_row = {
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "invoice_number": fields["invoice_number"],
        "dates": ", ".join(fields["dates"]),
        "subtotal": fields["subtotal"] if fields["subtotal"] is not None else "",
        "tax": fields["tax"] if fields["tax"] is not None else "",
        "discount": fields["discount"] if fields["discount"] is not None else "",
        "total": fields["total"],
        "calculated_total": (
            fields["calculated_total"]
            if fields["calculated_total"] is not None else ""
        ),
        "total_matches": (
            fields["total_matches"]
            if fields["total_matches"] is not None else ""
        ),
        "filename": filename,
    }

    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    exists = HISTORY_FILE.exists() and HISTORY_FILE.stat().st_size > 0

    with HISTORY_FILE.open("a", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=HISTORY_COLUMNS)
        if not exists:
            writer.writeheader()
        writer.writerow(new_row)

    return True, "Invoice history mein save ho gayi."


# ==================================================
# 8. STREAMLIT INTERFACE
# ==================================================

st.title("📄 Invoice Intelligence")
st.caption("Invoice OCR, total verification and ML-supported anomaly detection")

with st.sidebar:
    st.header("ML Settings")
    st.write("Historical invoice amounts se Isolation Forest model train hota hai.")
    st.caption("Anomaly ka matlab unusual amount hai, confirmed fraud nahi.")

st.subheader("1. Historical Invoice Data")

historical_upload = st.file_uploader(
    "Optional: historical invoices CSV upload karein",
    type=["csv"],
    key="historical_csv",
)

contamination_percent = st.slider(
    "Expected unusual records (%)",
    min_value=1,
    max_value=20,
    value=5,
)

st.info(
    "Agar upload nahi karte, app data folder ki "
    "invoice_outliers.csv ko historical dataset ke taur par use karegi."
)

st.divider()
st.subheader("2. Upload an Invoice")

uploaded_image = st.file_uploader(
    "Invoice image",
    type=["png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"],
)

psm = st.selectbox(
    "OCR page segmentation mode",
    [6, 4, 3, 11],
    index=0,
)

if uploaded_image:
    image_bytes = uploaded_image.getvalue()

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            st.image(
                ImageOps.exif_transpose(image).convert("RGB"),
                caption=uploaded_image.name,
                use_container_width=True,
            )

        with st.spinner("Invoice ka text read ho raha hai..."):
            text = run_ocr(image_bytes, psm)

        with st.expander("Extracted OCR Text", expanded=True):
            st.text_area("OCR output", text, height=220)

        fields = extract_invoice(text)

        st.subheader("3. Extracted Invoice Details")

        c1, c2, c3 = st.columns(3)
        c1.metric("Invoice Number", fields["invoice_number"] or "Not found")
        c2.metric(
            "Total Amount",
            f'{fields["total"]:,.2f}' if fields["total"] is not None else "Not found",
        )
        c3.metric(
            "Subtotal",
            f'{fields["subtotal"]:,.2f}' if fields["subtotal"] is not None else "Not found",
        )

        c4, c5, c6 = st.columns(3)
        c4.metric(
            "Tax",
            f'{fields["tax"]:,.2f}' if fields["tax"] is not None else "Not found",
        )
        c5.metric(
            "Discount",
            f'{fields["discount"]:,.2f}' if fields["discount"] is not None else "Not found",
        )
        c6.metric(
            "Calculated Total",
            (
                f'{fields["calculated_total"]:,.2f}'
                if fields["calculated_total"] is not None
                else "Not available"
            ),
        )

        if fields["total_matches"] is True:
            st.success("Invoice total calculation se match karta hai.")
        elif fields["total_matches"] is False:
            st.warning("Invoice total calculation se match nahi karta. Manually verify karein.")
        else:
            st.info("Total verification ke liye subtotal aur tax dono chahiye.")

        if fields["dates"]:
            st.write("**Dates found:**", ", ".join(fields["dates"]))

        st.divider()
        st.subheader("4. ML Anomaly Detection")

        usd_confirmed = st.checkbox(
            "Main confirm karti hoon ke invoice total USD mein hai "
            "aur historical USD amounts ke scale ke comparable hai."
        )

        if st.button("🔍 Analyze Invoice Amount", type="primary"):
            if fields["total"] is None:
                st.error("Pehle invoice total ko OCR se read hona zaroori hai.")
            elif not usd_confirmed:
                st.warning("Analysis se pehle USD aur comparable amount scale confirm karein.")
            else:
                try:
                    historical, row_count = load_historical_amounts(historical_upload)

                    result = detect_anomaly(
                        fields["total"],
                        historical,
                        contamination_percent / 100,
                    )

                    st.caption(
                        f"Historical USD amounts used: {row_count} | "
                        f"Expected anomaly proportion: {contamination_percent}%"
                    )

                    if result["is_anomaly"]:
                        st.warning(
                            f'Unusual invoice amount detected: ${fields["total"]:,.2f}. '
                            "Manual review karein; yeh fraud ka proof nahi hai."
                        )
                    else:
                        st.success(
                            f'Amount model ke mutabiq unusual nahi hai: '
                            f'${fields["total"]:,.2f}. '
                            "Is se invoice ki correctness guarantee nahi hoti."
                        )

                    st.metric("Model decision score", f'{result["score"]:.4f}')

                    row_id = write_orange_input(fields["total"])
                    st.caption(
                        f"Orange ke liye input bhi update hua: "
                        f"{ORANGE_INPUT_FILE.name}"
                    )
                    st.caption(f"Current row ID: {row_id}")

                except Exception as error:
                    st.error(f"ML analysis nahi ho saki: {error}")

        st.divider()

        if st.button("💾 Save Invoice to History"):
            try:
                success, message = save_invoice(fields, uploaded_image.name)
                if success:
                    st.success(message)
                else:
                    st.warning(message)
            except Exception as error:
                st.error(f"History save nahi ho saki: {error}")

        with st.expander("Raw extraction details"):
            st.json(fields)

    except pytesseract.TesseractNotFoundError:
        st.error("Tesseract nahi mila. Installation path check karein.")
    except Exception as error:
        st.error(f"Invoice processing error: {error}")


st.divider()
st.subheader("📚 Saved Invoice History")

history = load_invoice_history()

if history:
    st.write(f"Saved invoices: **{len(history)}**")
    st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)

    st.download_button(
        "Download Invoice History CSV",
        data=pd.DataFrame(history).to_csv(index=False).encode("utf-8-sig"),
        file_name="invoice_history.csv",
        mime="text/csv",
    )
else:
    st.info("Abhi koi invoice history mein save nahi hui.")
