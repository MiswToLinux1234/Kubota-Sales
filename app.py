import os
import re
from datetime import datetime, timedelta
import streamlit as st
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT

# ΡΥΘΜΙΣΗ ΣΕΛΙΔΑΣ (PWA Icon & Τίτλος)
st.set_page_config(page_title="Σύστημα Προσφορών Kubota", page_icon="KUBOTA ICON.png", layout="centered")

# ΕΠΙΛΟΓΗ ΓΛΩΣΣΑΣ (UI & PDF)
lang_option = st.selectbox("Επιλογή Γλώσσας / Language", ["Ελληνικά", "English"])
is_english = (lang_option == "English")

# --- ΠΡΟΕΠΙΛΟΓΕΣ ΕΤΑΙΡΕΙΩΝ ΑΘΗΝΑΣ (ΣΤΟΙΧΕΙΑ ΠΩΛΗΤΗ, ΑΦΜ & ΗΜΕΡΟΜΗΝΙΑ ΣΕ ΣΧΕΣΗ ΜΕ ΠΕΤΡΟΠΟΥΛΟ) ---
ATHENS_COMPANY_PRESETS = {
    "Πετρόπουλος": {
        "seller_name": "",
        "seller_title": "",
        "seller_email": "",
        "seller_phone": "",
        "seller_afm": "",
        "day_offset": 0,
    },
    "Φίλης": {
        "seller_name": "ΦΙΛΗΣ ΒΑΣΙΛΕΙΟΣ",
        "seller_title": "",
        "seller_email": "filisvas@yahoo.gr",
        "seller_phone": "27420 27200",
        "seller_afm": "054430957",
        "day_offset": -2,  # 2 ημέρες νωρίτερα από Πετρόπουλο
    },
    "Σούρτζης": {
        "seller_name": "",
        "seller_title": "",
        "seller_email": "stsourtzis@hotmail.com",
        "seller_phone": "22310 93045",
        "seller_afm": "999352130",
        "day_offset": -1,  # 1 ημέρα νωρίτερα από Πετρόπουλο
    },
}

# --- ΠΩΛΗΤΕΣ ΠΕΤΡΟΠΟΥΛΟΥ ΑΝΑ EMAIL ---
PETROPOULOS_SELLERS_BY_EMAIL = {
    "nikitasb@petropoulos.com": {
        "name": "ΝΙΚΉΤΑΣ ΜΠ'ΑΡΛΑΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΉΣΕΩΝ",
        "phone": "6947310772",
        "stamps": [
            "nikitasb_sig.jpg", "nikitasb_sig.jpeg", "nikitasb_sig.png",
            "nikitasb_stamp.jpg", "nikitasb_stamp.png", "nikitasb.jpg", "nikitasb.png"
        ],
    },
    "nikolaosp@petropoulos.com": {
        "name": "",
        "title": "",
        "phone": "",
        "stamps": [
            "nikolaosp_sig.jpg", "nikolaosp_sig.png",
            "nikolaosp_stamp.png", "nikolaosp_stamp.jpg",
            "stamp_nikolaosp.png", "stamp_nikolaosp.jpg",
            "nikolaosp.png", "nikolaosp.jpg"
        ],
    },
}

def resolve_petropoulos_seller_stamp(seller_email, uploaded_stamp=None):
    if uploaded_stamp is not None:
        temp_path = f"uploaded_stamp_{uploaded_stamp.name}"
        with open(temp_path, "wb") as f:
            f.write(uploaded_stamp.getbuffer())
        return temp_path

    email_clean = (seller_email or "").strip().lower()
    if not email_clean:
        return None

    seller_cfg = PETROPOULOS_SELLERS_BY_EMAIL.get(email_clean, {})
    for cand in seller_cfg.get("stamps", []):
        if os.path.exists(cand):
            return cand

    local_part = email_clean.split("@")[0] if "@" in email_clean else email_clean
    safe_local = re.sub(r"[^a-z0-9_.-]", "", local_part)
    if safe_local:
        auto_candidates = [
            f"{safe_local}_sig.jpg", f"{safe_local}_sig.jpeg", f"{safe_local}_sig.png",
            f"{safe_local}_stamp.png", f"{safe_local}_stamp.jpg", f"{safe_local}_stamp.jpeg",
            f"stamp_{safe_local}.png", f"stamp_{safe_local}.jpg", f"stamp_{safe_local}.jpeg",
            f"{safe_local}.png", f"{safe_local}.jpg", f"{safe_local}.jpeg"
        ]
        for cand in auto_candidates:
            if os.path.exists(cand):
                return cand
    return None

# --- ΚΩΔΙΚΟΠΟΙΗΜΕΝΕΣ ΕΤΟΙΜΕΣ ΕΠΙΛΟΓΕΣ ΠΡΟΑΙΡΕΤΙΚΟΥ ΕΞΟΠΛΙΣΜΟΥ ---
PRESET_OPTIONAL_EQUIPMENT = {
    "Ελεύθερο κείμενο": None,
    "Επιλογή Α": (
        "Υδραυλική τιράντα\n"
        "Υδραυλικό ραντάρ\n"
        "Αντίβαρα στους πίσω τροχούς"
    ),
    "Επιλογή Β": (
        "Εμπρόσθια ανάρτηση\n"
        "Υδραυλική τιράντα\n"
        "Αεροκάθισμα με ανάρτηση"
    ),
    "Επιλογή Γ": (
        "Υδραυλικό ραντάρ\n"
        "Επιπλέον υδραυλικές παροχές διπλής ενέργειας\n"
        "Φίλτρα ενεργού άνθρακα καμπίνας"
    ),
    "Ζεύγος τροχών": "Ζεύγος τροχών",
}

# ΠΛΗΡΗΣ ΚΑΙ ΕΝΙΑΙΑ ΒΑΣΗ ΔΕΔΟΜΕΝΩΝ
database = {
    # --- 1. ΝΕΑ ΤΡΑΚΤΕΡ & ΟΧΗΜΑΤΑ ---
    "B1181": {"cat": "Τρακτέρ", "series": "Σειρά B1 - T2a", "hp": 17.00, "price": 14500, "info": "17.00 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1181."},
    "B1241": {"cat": "Τρακτέρ", "series": "Σειρά B1 - T2a", "hp": 21.35, "price": 15500, "info": "21.35 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1241."},
    "B2261": {"cat": "Τρακτέρ", "series": "Σειρά B2 - T2a", "hp": 24.75, "price": 17500, "info": "24.75 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B2261."},
    "LX351": {"cat": "Τρακτέρ", "series": "Σειρά LX - T2a", "hp": 34.82, "price": 33500, "info": "34.82 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX351."},
    "LX401": {"cat": "Τρακτέρ", "series": "Σειρά LX - T2a", "hp": 39.85, "price": 43500, "info": "39.85 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX401."},
    "L2372": {"cat": "Τρακτέρ", "series": "Σειρά L2 - T2a", "hp": 36.58, "price": 35500, "info": "36.58 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2372."},
    "L2452": {"cat": "Τρακτέρ", "series": "Σειρά L2 - T2a", "hp": 44.88, "price": 36500, "info": "44.88 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2452."},
    "L2522": {"cat": "Τρακτέρ", "series": "Σειρά L2 - T2a", "hp": 50.86, "price": 37500, "info": "50.86 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2522."},
    "L2552": {"cat": "Τρακτέρ", "series": "Σειρά L2 - T2a", "hp": 54.54, "price": 50000, "info": "54.54 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2552."},
    "L2622": {"cat": "Τρακτέρ", "series": "Σειρά L2 - T2a", "hp": 61.34, "price": 58000, "info": "61.34 HP - T2a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2622."},

    "M4063R": {"cat": "Τρακτέρ", "series": "Σειρά M4 - T1a", "hp": 66.37, "price": 47500, "info": "66.37 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4063 R."},
    "M4063C": {"cat": "Τρακτέρ", "series": "Σειρά M4 - T1a", "hp": 66.37, "price": 50500, "info": "66.37 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4063 C."},
    "M4073R": {"cat": "Τρακτέρ", "series": "Σειρά M4 - T1a", "hp": 74.26, "price": 51500, "info": "74.26 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4073 R."},
    "M4073C": {"cat": "Τρακτέρ", "series": "Σειρά M4 - T1a", "hp": 74.26, "price": 54500, "info": "74.26 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4073 C."},

    "M5072NR": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 73.58, "price": 57500, "info": "73.58 HP - T2a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072N R."},
    "M5072NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 73.58, "price": 60500, "info": "73.58 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072N C."},
    "M5072NQ": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 73.58, "price": 60500, "info": "73.58 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072NQ."},
    "M5082NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 87.45, "price": 63500, "info": "87.45 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5082N C."},
    "M5092NR": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 93.30, "price": 67500, "info": "93.30 HP - T2a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092N R."},
    "M5092NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 94.38, "price": 70500, "info": "94.38 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092N C."},
    "M5010NR": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 104.31, "price": 74000, "info": "104.31 HP - T2a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5010N R."},
    "M5010NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 105.94, "price": 77000, "info": "105.94 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5010N C."},
    "M5112NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 114.78, "price": 80000, "info": "114.78 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112N C."},

    "M5092R": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 93.84, "price": 64500, "info": "93.84 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092 R."},
    "M5092C": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 96.42, "price": 67500, "info": "96.42 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092 C."},
    "M5112R": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 107.17, "price": 68500, "info": "107.17 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112 R."},
    "M5112C": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 114.78, "price": 72000, "info": "114.78 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112 C."},

    "M6121U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 123.49, "price": 89000, "info": "123.49 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6121 U."},
    "M6131U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 133.42, "price": 93000, "info": "133.42 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6131 U."},
    "M6141U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 143.48, "price": 97000, "info": "143.48 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6141 U."},

    "M6122": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 123.50, "price": 90000, "info": "123.50 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6122."},
    "M6132": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 133.40, "price": 94000, "info": "133.40 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6132."},
    "M6142": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 143.40, "price": 98000, "info": "143.40 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6142."},

    "RTV-X1110": {"cat": "Τρακτέρ", "series": "Utility - T1a", "hp": 21.62, "price": 22000, "info": "21.62 HP - T1a Utility", "desc": "Ένα καινούριο και αμεταχείριστό μηχάνημα KUBOTA RTV-X1110."},

    # --- 2. ΥΠΟΛΟΙΠΑ ΚΛΑΣΙΚΑ ΜΟΝΤΕΛΑ KUBOTA ---
    "B1181D-EC": {"cat": "Τρακτέρ", "series": "Σειρά B1 - Stage V", "hp": 17, "price": 14500, "info": "17 HP - Σειρά B1", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1181D-EC."},
    "B1241D-EC": {"cat": "Τρακτέρ", "series": "Σειρά B1 - Stage V", "hp": 22, "price": 15500, "info": "22 HP - Mid ROPS", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1241D-EC με αψίδα προστασίας εγκεκριμένου τύπου."},
    "B2261DB-M5-S5": {"cat": "Τρακτέρ", "series": "Σειρά B2 - Stage V", "hp": 25, "price": 17500, "info": "25 HP - Σειρά B2", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B2261DB-M5-S5."},
    "B2261 HDB-C-S5": {"cat": "Τρακτέρ", "series": "Σειρά B2 - Stage V", "hp": 25, "price": 27000, "info": "25 HP - Υδροστατικό, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA B2261 HDB-C-S5 με υδροστατικό κιβώτιο ταχυτήτων και εργοστασιακή καμπίνα."},
    "LX351-F-R": {"cat": "Τρακτέρ", "series": "Σειρά LX - Stage V", "hp": 35, "price": 33500, "info": "35 HP - Υδροστατικό κιβώτιο ταχυτήτων, ROPS", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX351-F-R με υδροστατικό κιβώτιο ταχυτήτων και ROPS."},
    "LX351-M": {"cat": "Τρακτέρ", "series": "Σειρά LX - Stage V", "hp": 35, "price": 29500, "info": "35 HP - 12/12 Mid ROPS", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX351-M 12/12."},
    "LX351-C-R": {"cat": "Τρακτέρ", "series": "Σειρά LX - Stage V", "hp": 35, "price": 40000, "info": "35 HP - Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX351-C-R με καμπίνα."},
    "LX401-F-R": {"cat": "Τρακτέρ", "series": "Σειρά LX - Stage V", "hp": 40, "price": 43500, "info": "40 HP - Υδροστατικό κιβώτιο ταχυτήτων, ROPS", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX401-F-R."},
    "LX401-C-R": {"cat": "Τρακτέρ", "series": "Σειρά LX - Stage V", "hp": 40, "price": 50000, "info": "40 HP - Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA LX401-C-R με καμπίνα."},
    "L2372DM": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 37, "price": 35500, "info": "37 HP - (16/16)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2372DM (16/16)."},
    "L2452DM": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 45, "price": 36500, "info": "45 HP - (16/16)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2452DM (16/16)."},
    "L2522DM": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 52, "price": 37500, "info": "52 HP - (16/16)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2522DM (16/16)."},
    "L2452DHC": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 47, "price": 45000, "info": "47 HP - Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2452DHC με καμπίνα."},
    "L2552DHC": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 54, "price": 50000, "info": "54 HP - Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2552DHC με καμπίνα."},
    "L2622DHC": {"cat": "Τρακτέρ", "series": "Νέα Σειρά L2 - Stage V", "hp": 62, "price": 58000, "info": "62 HP - Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA L2622DHC με καμπίνα."},
    "M5072N": {"cat": "Τρακτέρ", "series": "Σειρά M5002-NARROW - Stage V", "hp": 74, "price": 57500, "info": "74 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072N."},
    "M5-092N36-EC": {"cat": "Τρακτέρ", "series": "Σειρά M5002-NARROW - Stage V", "hp": 94, "price": 67500, "info": "94 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου M5092N36-EC με αψίδα προστασίας εγκεκριμένου τύπου."},
    "M5-112NQ-EC": {"cat": "Τρακτέρ", "series": "Σειρά M5002-NARROW - Stage V", "hp": 115, "price": 78000, "info": "115 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36 (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5-112NQ-EC."},
    "M4063 DTH": {"cat": "Τρακτέρ", "series": "Σειρά M4003 - Stage V", "hp": 66, "price": 47500, "info": "66 HP - Ηλεκτρο-υδραυλική ρεβέρσα 18/18", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4063 DTH."},
    "M4073 DTH": {"cat": "Τρακτέρ", "series": "Σειρά M4003 - Stage V", "hp": 74, "price": 51500, "info": "74 HP - Ηλεκτρο-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M4073 DTH."},
    "M5-092 DTH": {"cat": "Τρακτέρ", "series": "Σειρά M5002 - Stage V", "hp": 94, "price": 64500, "info": "94 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5-092 DTH."},
    "M5-112 DTH": {"cat": "Τρακτέρ", "series": "Σειρά M5002 - Stage V", "hp": 107, "price": 65500, "info": "107 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5-112 DTH."},
    "M6-121-DTC": {"cat": "Τρακτέρ", "series": "Σειρά M6 - Stage V", "hp": 131, "price": 89000, "info": "131 HP - Κιβώτιο Powershift, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6-121-DTC."},
    "M6-141-DTC": {"cat": "Τρακτέρ", "series": "Σειρά M6 - Stage V", "hp": 142, "price": 96000, "info": "142 HP - Κιβώτιο Powershift, Καμπίνα", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6-141-DTC."},

    # --- 3. ΧΩΜΑΤΟΥΡΓΙΚΑ ---
    "K008-5 VHG": {"cat": "Χωματουργικό", "series": "Μικροί Εκσκαφείς", "weight": "975 kg", "price": 15700, "info": "Βασική Αξία Εκσκαφέα 975 kg", "desc": "Ένα καινούριο και αμεταχείριστό χωματουργικό μηχάνημα KUBOTA K008-5."},
    "U10-5 VHG": {"cat": "Χωματουργικό", "series": "Μικροί Εκσκαφείς", "weight": "1050 kg", "price": 17600, "info": "Βασική Αξία Εκσκαφέα 1050 kg", "desc": "Ένα καινούριο και αμεταχείριστό χωματουργικό μηχάνημα KUBOTA U10-5."},
    "U27-4 HGL": {"cat": "Χωματουργικό", "series": "Εκσκαφείς Μεσαίας Κατηγορίας", "weight": "2490 kg", "price": 32800, "info": "Σκέπαστρο 2490 kg", "desc": "Ένα καινούριο και αμεταχείριστό χωματουργικό μηχάνημα KUBOTA U27-4."},
    "KX060-5": {"cat": "Χωματουργικό", "series": "Εκσκαφείς Μεσαίας Κατηγορίας", "weight": "5555 kg", "price": 62000, "info": "5555 kg - Καμπίνα, Υδραυλική Ταχυσύνδεση", "desc": "Ένα καινούριο και αμεταχείριστό χωματουργικό μηχάνημα KUBOTA KX060-5."},

    # --- 4. ΜΑΝΕΖ ΛΟΖΑΝΟ ---
    "NTW10S/4": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S4-S5", "price": 15400, "info": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 820 — 1000 λίτρα", "desc": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 820 — 1000 λίτρα."},
    "NTW15S/5": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S4-S5", "price": 17700, "info": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 1500 λίτρα", "desc": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 1500 λίτρα."},
    "NTW20S/5": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S4-S5", "price": 18600, "info": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 2000 λίτρα", "desc": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 2000 λίτρα."},
    "NTW30S/5": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S4-S5", "price": 21900, "info": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 3000 λίτρα", "desc": "Ψεκαστικό NARROW TW S4-S5 — Φτερωτή Ø 920 — 3000 λίτρα."},
    "NTW15S/6": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S6", "price": 18600, "info": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 1500 λίτρα", "desc": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 1500 λίτρα."},
    "NTW20S/6": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S6", "price": 19600, "info": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 2000 λίτρα", "desc": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 2000 λίτρα."},
    "NTW30S/6": {"cat": "Μανέζ Λοζάνο", "series": "NARROW TW S6", "price": 22800, "info": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 3000 λίτρα", "desc": "Ψεκαστικό NARROW TW S6 (NORMAL) — Φτερωτή Ø 920 — 3000 λίτρα."},
    "RANT720": {"cat": "Μανέζ Λοζάνο", "series": "Παρελκόμενα & Αξεσουάρ", "price": 390, "info": "Πλέγμα προστασίας από D720", "desc": "Πλέγμα προστασίας από D720."},
    "KITFRENR": {"cat": "Μανέζ Λοζάνο", "series": "Παρελκόμενα & Αξεσουάρ", "price": 770, "info": "Υδραυλικά φρένα με ρυθμιστική βαλβίδα", "desc": "Υδραυλικά φρένα με ρυθμιστική βαλβίδα."},

    # --- 5. ΚΑΤΑΣΤΡΟΦΕΙΣ NIUBO ---
    "TLG120": {"cat": "Νιούμπο", "series": "LIGHT", "hp": "25-35", "price": 4150, "info": "Πλάτος 1200mm — 25-35 Hp", "desc": "Καταστροφέας LIGHT 1200mm."},
    "TLG140": {"cat": "Νιούμπο", "series": "LIGHT", "hp": "25-35", "price": 4200, "info": "Πλάτος 1400mm — 25-35 Hp", "desc": "Καταστροφέας LIGHT 1400mm."},
    "TLG160": {"cat": "Νιούμπο", "series": "LIGHT", "hp": "30-40", "price": 4300, "info": "Πλάτος 1600mm — 30-40 Hp", "desc": "Καταστροφέας LIGHT 1600mm."},
    "TLG180": {"cat": "Νιούμπο", "series": "LIGHT", "hp": "35-50", "price": 4400, "info": "Πλάτος 1800mm — 35-50 Hp", "desc": "Καταστροφέας LIGHT 1800mm."},
    "TGD130": {"cat": "Νιούμπο", "series": "GLIDER", "hp": "28-38", "price": 5100, "info": "Πλάτος 1300mm — 28-38 Hp", "desc": "Καταστροφέας GLIDER 1300mm."},
    "TGD160": {"cat": "Νιούμπο", "series": "GLIDER", "hp": "48-58", "price": 5300, "info": "Πλάτος 1600mm — 48-58 Hp", "desc": "Καταστροφέας GLIDER 1600mm."},
    "TGD180": {"cat": "Νιούμπο", "series": "GLIDER", "hp": "50-60", "price": 5500, "info": "Πλάτος 1800mm — 50-60 Hp", "desc": "Καταστροφέας GLIDER 1800mm."},
    "TGD200": {"cat": "Νιούμπο", "series": "GLIDER", "hp": "55-65", "price": 5700, "info": "Πλάτος 2000mm — 55-65 Hp", "desc": "Καταστροφέας GLIDER 2000mm."},
    "TSP150": {"cat": "Νιούμπο", "series": "SPEED", "hp": "38-48", "price": 5550, "info": "Πλάτος 1500mm — 38-48 Hp", "desc": "Καταστροφέας SPEED 1500mm."},
    "TSP180": {"cat": "Νιούμπο", "series": "SPEED", "hp": "55-68", "price": 5780, "info": "Πλάτος 1800mm — 55-68 Hp", "desc": "Καταστροφέας SPEED 1800mm."},
    "TSP200": {"cat": "Νιούμπο", "series": "SPEED", "hp": "65-70", "price": 5890, "info": "Πλάτος 2000mm — 65-70 Hp", "desc": "Καταστροφέας SPEED 2000mm."},
    "TSP220": {"cat": "Νιούμπο", "series": "SPEED", "hp": "75-85", "price": 6220, "info": "Πλάτος 2200mm — 75-85 Hp", "desc": "Καταστροφέας SPEED 2200mm."},
    "TDP140": {"cat": "Νιούμπο", "series": "DRAGON PLUS", "hp": "40-60", "price": 5800, "info": "Πλάτος 1400mm — 40-60 Hp", "desc": "Καταστροφέας DRAGON PLUS 1400mm."},
    "TDP160": {"cat": "Νιούμπο", "series": "DRAGON PLUS", "hp": "40-60", "price": 6000, "info": "Πλάτος 1600mm — 40-60 Hp", "desc": "Καταστροφέας DRAGON PLUS 1600mm."},
    "TDP180": {"cat": "Νιούμπο", "series": "DRAGON PLUS", "hp": "40-60", "price": 6200, "info": "Πλάτος 1800mm — 40-60 Hp", "desc": "Καταστροφέας DRAGON PLUS 1800mm."},
    "TKM130": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "38-48", "price": 7800, "info": "Πλάτος 1300mm — 38-48 Hp", "desc": "Καταστροφέας KOMPACT 1300mm."},
    "TKM150": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "48-58", "price": 7900, "info": "Πλάτος 1500mm — 48-58 Hp", "desc": "Καταστροφέας KOMPACT 1500mm."},
    "TKM160": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "55-68", "price": 7950, "info": "Πλάτος 1600mm — 55-68 Hp", "desc": "Καταστροφέας KOMPACT 1600mm."},
    "TKM180": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "65-70", "price": 8200, "info": "Πλάτος 1800mm — 65-70 Hp", "desc": "Καταστροφέας KOMPACT 1800mm."},
    "TKM200": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "70-85", "price": 8400, "info": "Πλάτος 2000mm — 70-85 Hp", "desc": "Καταστροφέας KOMPACT 2000mm."},
    "TKM220": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "85-90", "price": 8700, "info": "Πλάτος 2200mm — 85-90 Hp", "desc": "Καταστροφέας KOMPACT 2200mm."},
    "TKM250": {"cat": "Νιούμπο", "series": "KOMPACT", "hp": "90-95", "price": 8900, "info": "Πλάτος 2500mm — 90-95 Hp", "desc": "Καταστροφέας KOMPACT 2500mm."},
    "TXM150": {"cat": "Νιούμπο", "series": "MAX FRUIT", "hp": "70-100", "price": 15200, "info": "Πλάτος 1500mm — 70-100 Hp", "desc": "Καταστροφέας MAX FRUIT 1500mm."},
    "TXM175": {"cat": "Νιούμπο", "series": "MAX FRUIT", "hp": "90-100", "price": 15900, "info": "Πλάτος 1750mm — 90-100 Hp", "desc": "Καταστροφέας MAX FRUIT 1750mm."},
    "TXM200": {"cat": "Νιούμπο", "series": "MAX FRUIT", "hp": "90-110", "price": 16600, "info": "Πλάτος 2000mm — 90-110 Hp", "desc": "Καταστροφέας MAX FRUIT 2000mm."},
    "TJE160": {"cat": "Νιούμπο", "series": "JOLLY-E", "hp": "40-90", "price": 8850, "info": "Πλάτος 1600mm — 40-90 Hp", "desc": "Πλευρικός καταστροφέας JOLLY-E 1600mm."},
    "TJE180": {"cat": "Νιούμπο", "series": "JOLLY-E", "hp": "40-90", "price": 8960, "info": "Πλάτος 1800mm — 40-90 Hp", "desc": "Πλευρικός καταστροφέας JOLLY-E 1800mm."},
    "TJE200": {"cat": "Νιούμπο", "series": "JOLLY-E", "hp": "50-100", "price": 9630, "info": "Πλάτος 2000mm — 50-100 Hp", "desc": "Πλευρικός καταστροφέας JOLLY-E 2000mm."},

    # --- 6. ΚΟΠΡΟΔΙΑΝΟΜΕΙΣ ID DAVID ---
    "DES-2525-T": {"cat": "Κοπροδιανομείς ID DAVID", "series": "SURFEED", "price": 13700, "info": "Κοπροδιανομέας SURFEED 2.5m³", "desc": "Κοπροδιανομέας SURFEED 2.5m³ — Πλάτος 1.46m — 40 HP."},
    "DES-4535-T": {"cat": "Κοπροδιανομείς ID DAVID", "series": "SURFEED", "price": 15200, "info": "Κοπροδιανομέας SURFEED 3.5m³", "desc": "Κοπροδιανομέας SURFEED 3.5m³ — Πλάτος 1.50m — 50 HP."},
    "DES-5540-T": {"cat": "Κοπροδιανομείς ID DAVID", "series": "SURFEED", "price": 16800, "info": "Κοπροδιανομέας SURFEED 4.0m³", "desc": "Κοπροδιανομέας SURFEED 4.0m³ — Πλάτος 1.80m — 55 HP."},
    "DES-7560-T": {"cat": "Κοπροδιανομείς ID DAVID", "series": "SURFEED", "price": 21800, "info": "Κοπροδιανομέας SURFEED 6.0m³", "desc": "Κοπροδιανομέας SURFEED 6.0m³ — Πλάτος 2.04m — 75 HP."},
    "ID_TOUCHSCREEN": {"cat": "Κοπροδιανομείς ID DAVID", "series": "Εξοπλισμός / Χειριστήρια", "price": 1500, "info": "Touchscreen 7\"", "desc": "Touchscreen Οθόνη Αφής 7\" με υπολογιστή επεξεργασίας δεδομένων."},

    # --- 7. ΤΡΥΓΗΤΙΚΕΣ ΜΗΧΑΝΕΣ GREGOIRE ---
    "GT1": {
        "cat": "Τρυγητικές Μηχανές",
        "series": "GREGOIRE GT",
        "price": 84070.80,
        "info": "Συρόμενη Τρυγητική Αμπέλων — 2x1650L (3300L), 2x800cm3",
        "desc": (
            "Μία καινούργια και αμεταχείριστη συρόμενη μηχανή συγκομιδής αμπέλων (τρυγητική) "
            "εργοστασίου κατασκευής GREGOIRE Γαλλίας, τύπου GT1 με 2 υδραυλικούς κινητήρες "
            "στους τροχούς 800cm3, δύο δεξαμενές των 1650λίτρων (3300l σύνολο), 2 φυσητήρες "
            "αφαίρεσης φύλλων και 2 κάθετους εκτροπείς αφαίρεσης ξυλοειδών, υδραυλική μονάδα "
            "προσαρμόσιμη στα 3 σημεία ζεύξης του ελκυστήρα και σπαστή υδραυλική κοτσαδούρα. "
            "Όλες οι λειτουργίες και ρυθμίσεις ταχύτητας λειτουργειών πραγματοποιούνται από ένα "
            "Joystick και έγχρωμη οθόνη μέσα από τον ελκυστήρα.\n"
            "Περιλαμβάνει:\n"
            "- Αυτόματη ρύθμιση ύψους (αναλόγως μορφολογία εδάφους)\n"
            "- Τροχούς (360/70R20)\n"
            "- 14 δάκτυλα συλλογής\n"
            "- 2 ταινίες πλάτους 320mm με 15 «κουβαδάκια» έκαστη\n"
            "- Κοχλίες με μοτέρ και στους δύο κάδους για κατανομή σταφυλιών στον κάδο\n"
            "- Πλατφόρμα με σκάλα στο πάνω μέρος της μηχανής"
        )
    },

    # --- 8. ΚΑΤΑΣΤΡΟΦΕΙΣ ASTRAS (ΕΙΚΟΝΕΣ 1-16) ---
    "FEET -0.80/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2460.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 0.8m (Ολικό 0.95m) — 18-20 HP — 8 Σφυριά — 170 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -0.80/S-B."},
    "FEET -0.90/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2537.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 0.9m (Ολικό 1.05m) — 18-20 HP — 8 Σφυριά — 180 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -0.90/S-B."},
    "FEET -1.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2614.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.0m (Ολικό 1.15m) — 18-20 HP — 12 Σφυριά — 190 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.00/S-B."},
    "FEET -1.10/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "20-24", "price": 2691.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.1m (Ολικό 1.25m) — 20-24 HP — 12 Σφυριά — 200 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.10/S-B."},
    "FEET -1.20/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "20-24", "price": 2768.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.2m (Ολικό 1.35m) — 20-24 HP — 12 Σφυριά — 210 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.20/S-B."},
    "FEET -1.30/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2845.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.3m (Ολικό 1.45m) — 24-30 HP — 12 Σφυριά — 220 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.30/S-B."},
    "FEET -1.40/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2922.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.4m (Ολικό 1.55m) — 24-30 HP — 16 Σφυριά — 240 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.40/S-B."},
    "FEET -1.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2999.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.5m (Ολικό 1.65m) — 24-30 HP — 16 Σφυριά — 250 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.50/S-B."},

    "FETE -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "24-26", "price": 3462.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.30/M-B."},
    "FETE -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "26-30", "price": 3562.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 12 Σφυριά — 320 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.40/M-B."},
    "FETE -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "30-35", "price": 3647.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 16 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.50/M-B."},
    "FETE-1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "35-40", "price": 3732.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 360 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE-1.60/M-B."},
    "FETE -1.70/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "40-45", "price": 3817.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 16 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.70/M-B."},
    "FETE -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "45-50", "price": 3902.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 18 Σφυριά — 400 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.80/M-B."},
    "FETE-2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-B)", "hp": "50-55", "price": 4056.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-55 HP — 18 Σφυριά — 440 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE-2.00/M-B."},

    "FETE -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "24-26", "price": 3616.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.30/M-L."},
    "FETE -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "26-30", "price": 3716.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 320 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.40/M-L."},
    "FETE -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "30-35", "price": 3801.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.50/M-L."},
    "FETE-1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "35-40", "price": 3886.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 360 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE-1.60/M-L."},
    "FETE -1.70/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "40-45", "price": 3971.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 30 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.70/M-L."},
    "FETE -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "45-50", "price": 4056.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 30 Σφυριά — 400 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE -1.80/M-L."},
    "FETE-2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός Economy (FETE M-L)", "hp": "50-55", "price": 4210.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-55 HP — 32 Σφυριά — 440 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός Economy ASTRAS FETE-2.00/M-L."},

    "FETE -1.30/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "24-26", "price": 3230.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.30/S-B."},
    "FETE -1.40/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "26-30", "price": 3310.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 12 Σφυριά — 320 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.40/S-B."},
    "FETE -1.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "30-35", "price": 3390.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 16 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.50/S-B."},
    "FETE-1.60/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "35-40", "price": 3470.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 360 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE-1.60/S-B."},
    "FETE -1.70/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "40-45", "price": 3550.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 16 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.70/S-B."},
    "FETE -1.80/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "45-50", "price": 3630.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 16 Σφυριά — 400 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.80/S-B."},
    "FETE-2.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-B)", "hp": "50-55", "price": 3750.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-55 HP — 18 Σφυριά — 440 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE-2.00/S-B."},

    "FETE -1.30/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "24-26", "price": 3539.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.30/S-L."},
    "FETE -1.40/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "26-30", "price": 3624.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 320 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.40/S-L."},
    "FETE -1.50/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "30-35", "price": 3709.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.50/S-L."},
    "FETE-1.60/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "35-40", "price": 3794.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 360 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE-1.60/S-L."},
    "FETE -1.70/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "40-45", "price": 3879.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 28 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.70/S-L."},
    "FETE -1.80/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "45-50", "price": 3964.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 28 Σφυριά — 400 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE -1.80/S-L."},
    "FETE-2.00/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός Economy (FETE S-L)", "hp": "50-55", "price": 4084.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-55 HP — 32 Σφυριά — 440 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός Economy ASTRAS FETE-2.00/S-L."},

    "FET -1.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "18-20", "price": 3630.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 12 Σφυριά — 270 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.00/M-B."},
    "FET -1.10/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "20-22", "price": 3745.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 12 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.10/M-B."},
    "FET -1.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "22-24", "price": 3860.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 12 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.20/M-B."},
    "FET -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "24-26", "price": 3975.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.30/M-B."},
    "FET -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "26-30", "price": 4090.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 16 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.40/M-B."},
    "FET -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "30-35", "price": 4205.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 16 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.50/M-B."},
    "FET -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "35-40", "price": 4320.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.60/M-B."},
    "FET -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "45-50", "price": 4550.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 18 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.80/M-B."},
    "FET -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "50-60", "price": 4780.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 20 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -2.00/M-B."},

    "FET -1.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "18-20", "price": 3812.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 16 Σφυριά — 270 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.00/M-L."},
    "FET -1.10/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "20-22", "price": 3927.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 16 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.10/M-L."},
    "FET -1.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "22-24", "price": 4042.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 18 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.20/M-L."},
    "FET -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "24-26", "price": 4157.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.30/M-L."},
    "FET -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "26-30", "price": 4292.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.40/M-L."},
    "FET -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "30-35", "price": 4407.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.50/M-L."},
    "FET -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "35-40", "price": 4522.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.60/M-L."},
    "FET -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "45-50", "price": 4782.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 30 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.80/M-L."},
    "FET -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "50-60", "price": 5012.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 32 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -2.00/M-L."},

    "FETO -1.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "18-20", "price": 4245.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 8 Σφυριά — 270 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.00/M-B."},
    "FETO -1.10/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "20-22", "price": 4360.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 8 Σφυριά — 300 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.10/M-B."},
    "FETO -1.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "22-24", "price": 4475.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 8 Σφυριά — 340 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.20/M-B."},
    "FETO -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "24-26", "price": 4590.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 390 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.30/M-B."},
    "FETO -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "26-30", "price": 5013.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 12 Σφυριά — 420 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.40/M-B."},
    "FETO -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "30-35", "price": 5128.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 12 Σφυριά — 460 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.50/M-B."},
    "FETO -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "35-40", "price": 5243.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 500 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.60/M-B."},
    "FETO -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "45-50", "price": 5473.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 16 Σφυριά — 530 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.80/M-B."},
    "FETO -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-B)", "hp": "50-60", "price": 5703.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 18 Σφυριά — 580 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -2.00/M-B."},

    "FETO -1.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "18-20", "price": 4335.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 16 Σφυριά — 270 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.00/M-L."},
    "FETO -1.10/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "20-22", "price": 4450.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 16 Σφυριά — 300 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.10/M-L."},
    "FETO -1.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "22-24", "price": 4565.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 18 Σφυριά — 340 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.20/M-L."},
    "FETO -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "24-26", "price": 4680.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 390 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.30/M-L."},
    "FETO -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "26-30", "price": 5123.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 420 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.40/M-L."},
    "FETO -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "30-35", "price": 5238.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 460 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.50/M-L."},
    "FETO -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "35-40", "price": 5353.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 500 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.60/M-L."},
    "FETO -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "45-50", "price": 5613.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 30 Σφυριά — 530 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -1.80/M-L."},
    "FETO -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "50-60", "price": 5843.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.75m (Ολικό 2.15m) — 50-60 HP — 32 Σφυριά — 580 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -2.00/M-L."},

    "FET -1.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "18-20", "price": 3399.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 8 Σφυριά — 270 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.00/S-B."},
    "FET -1.10/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "20-22", "price": 3514.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 8 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.10/S-B."},
    "FET -1.20/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "22-24", "price": 3629.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 8 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.20/S-B."},
    "FET -1.30/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "24-26", "price": 3744.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.30/S-B."},
    "FET -1.40/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "26-30", "price": 3859.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 12 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.40/S-B."},
    "FET -1.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "30-35", "price": 3974.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 16 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.50/S-B."},
    "FET -1.60/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "35-40", "price": 4089.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.60/S-B."},
    "FET -1.80/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "45-50", "price": 4319.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 18 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.80/S-B."},
    "FET -2.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-B)", "hp": "50-60", "price": 4549.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 18 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -2.00/S-B."},

    "FET -1.00/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "18-20", "price": 3581.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.00m (Ολικό 1.15m) — 18-20 HP — 16 Σφυριά — 270 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.00/S-L."},
    "FET -1.10/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "20-22", "price": 3696.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.10m (Ολικό 1.25m) — 20-22 HP — 16 Σφυριά — 300 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.10/S-L."},
    "FET -1.20/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "22-24", "price": 3811.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 22-24 HP — 18 Σφυριά — 340 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.20/S-L."},
    "FET -1.30/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "24-26", "price": 3926.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.30/S-L."},
    "FET -1.40/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "26-30", "price": 4061.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.40/S-L."},
    "FET -1.50/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "30-35", "price": 4176.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.50/S-L."},
    "FET -1.60/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "35-40", "price": 4291.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.60/S-L."},
    "FET -1.80/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "45-50", "price": 4551.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 30 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -1.80/S-L."},
    "FET -2.00/S-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Σταθερός (FET S-L)", "hp": "50-60", "price": 4781.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 32 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου σταθερός ASTRAS FET -2.00/S-L."},

    "FBT -1.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "25-30", "price": 4792.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 12 Σφυριά — 410 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.20/M-B."},
    "FBT -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "30-35", "price": 4862.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 12 Σφυριά — 460 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.30/M-B."},
    "FBT -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "30-40", "price": 4932.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 12 Σφυριά — 500 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.40/M-B."},
    "FBT -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "40-50", "price": 5007.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 16 Σφυριά — 540 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.50/M-B."},
    "FBT -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "50-60", "price": 5082.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 16 Σφυριά — 570 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.60/M-B."},
    "FBT -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "60-70", "price": 5312.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 18 Σφυριά — 620 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.80/M-B."},
    "FBT -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "70-80", "price": 5542.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 20 Σφυριά — 690 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.00/M-B."},
    "FBT -2.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "80-90", "price": 5852.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 20 Σφυριά — 740 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.20/M-B."},
    "FBT -2.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-B)", "hp": "90-100", "price": 6615.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 24 Σφυριά — 840 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.50/M-B."},

    "FBT -1.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "25-30", "price": 5100.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 18 Σφυριά — 410 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.20/M-L."},
    "FBT -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "30-35", "price": 5170.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 20 Σφυριά — 460 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.30/M-L."},
    "FBT -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "30-40", "price": 5240.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 20 Σφυριά — 500 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.40/M-L."},
    "FBT -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "40-50", "price": 5315.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 24 Σφυριά — 540 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.50/M-L."},
    "FBT -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "50-60", "price": 5390.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 24 Σφυριά — 570 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.60/M-L."},
    "FBT -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "60-70", "price": 5620.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 28 Σφυριά — 620 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -1.80/M-L."},
    "FBT -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "70-80", "price": 5850.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 30 Σφυριά — 690 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.00/M-L."},
    "FBT -2.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "80-90", "price": 6160.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 36 Σφυριά — 740 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.20/M-L."},
    "FBT -2.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός (FBT M-L)", "hp": "90-100", "price": 6923.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 40 Σφυριά — 840 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός ASTRAS FBT -2.50/M-L."},

    "FBTO -1.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "25-30", "price": 5562.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 12 Σφυριά — 410 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.20/M-B."},
    "FBTO -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "30-35", "price": 5632.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 12 Σφυριά — 460 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.30/M-B."},
    "FBTO -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "30-40", "price": 5701.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 12 Σφυριά — 500 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.40/M-B."},
    "FBTO -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "40-50", "price": 5852.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 16 Σφυριά — 540 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.50/M-B."},
    "FBTO -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "50-60", "price": 6082.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 16 Σφυριά — 570 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.60/M-B."},
    "FBTO -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "60-70", "price": 6218.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 18 Σφυριά — 620 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.80/M-B."},
    "FBTO -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "70-80", "price": 6388.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 20 Σφυριά — 690 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.00/M-B."},
    "FBTO -2.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "80-90", "price": 6852.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 20 Σφυριά — 740 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.20/M-B."},
    "FBTO -2.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-B)", "hp": "90-100", "price": 7615.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 24 Σφυριά — 840 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.50/M-B."},

    "FBTO -1.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "25-30", "price": 5715.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 18 Σφυριά — 410 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.20/M-L."},
    "FBTO -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "30-35", "price": 5785.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 20 Σφυριά — 460 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.30/M-L."},
    "FBTO -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "30-40", "price": 5855.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 20 Σφυριά — 500 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.40/M-L."},
    "FBTO -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "40-50", "price": 6162.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 24 Σφυριά — 540 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.50/M-L."},
    "FBTO -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "50-60", "price": 6236.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 24 Σφυριά — 570 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.60/M-L."},
    "FBTO -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "60-70", "price": 6462.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 28 Σφυριά — 620 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -1.80/M-L."},
    "FBTO -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "70-80", "price": 6697.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 32 Σφυριά — 690 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.00/M-L."},
    "FBTO -2.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "80-90", "price": 7006.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 36 Σφυριά — 740 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.20/M-L."},
    "FBTO -2.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Υδραυλικός με Υδρ. Πόρτα (FBTO M-L)", "hp": "90-100", "price": 7692.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 40 Σφυριά — 840 kg — Υδραυλική πόρτα, Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FBTO -2.50/M-L."},

    "FBTD -1.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "25-30", "price": 6558.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 12 Σφυριά — 460 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.20/M-B."},
    "FBTD -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "30-35", "price": 6628.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 12 Σφυριά — 500 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.30/M-B."},
    "FBTD -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "30-40", "price": 6698.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 12 Σφυριά — 550 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.40/M-B."},
    "FBTD -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "40-50", "price": 6772.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 16 Σφυριά — 600 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.50/M-B."},
    "FBTD -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "50-60", "price": 6848.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 16 Σφυριά — 640 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.60/M-B."},
    "FBTD -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "60-70", "price": 7078.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 18 Σφυριά — 700 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.80/M-B."},
    "FBTD -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "70-80", "price": 7308.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 20 Σφυριά — 780 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.00/M-B."},
    "FBTD -2.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "80-90", "price": 7618.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 20 Σφυριά — 830 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.20/M-B."},
    "FBTD -2.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-B)", "hp": "90-100", "price": 8380.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 24 Σφυριά — 910 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.50/M-B."},

    "FBTD -1.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "25-30", "price": 6942.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 18 Σφυριά — 460 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.20/M-L."},
    "FBTD -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "30-35", "price": 7012.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 20 Σφυριά — 500 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.30/M-L."},
    "FBTD -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "30-40", "price": 7082.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 24 Σφυριά — 550 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.40/M-L."},
    "FBTD -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "40-50", "price": 7157.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 24 Σφυριά — 600 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.50/M-L."},
    "FBTD -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "50-60", "price": 7232.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 28 Σφυριά — 640 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.60/M-L."},
    "FBTD -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "60-70", "price": 7462.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 30 Σφυριά — 700 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -1.80/M-L."},
    "FBTD -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "70-80", "price": 7692.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 32 Σφυριά — 780 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.00/M-L."},
    "FBTD -2.20/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "80-90", "price": 8002.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 36 Σφυριά — 830 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.20/M-L."},
    "FBTD -2.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Β.Τ Υδραυλικός Διπλής Ζεύξης (FBTD M-L)", "hp": "90-100", "price": 8765.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 42 Σφυριά — 910 kg — Διπλής ζεύξης, Στροφέιο 160mm, Group Comer T312 Ιταλικό 500 ή 1000 PTO, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου υδραυλικός διπλής ζεύξης ASTRAS FBTD -2.50/M-L."},

    "FBT -1.20/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "25-30", "price": 4253.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 12 Σφυριά — 410 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.20/S-B."},
    "FBT -1.30/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "30-35", "price": 4323.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 12 Σφυριά — 460 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.30/S-B."},
    "FBT -1.40/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "30-40", "price": 4393.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 12 Σφυριά — 500 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.40/S-B."},
    "FBT -1.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "40-50", "price": 4468.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 16 Σφυριά — 540 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.50/S-B."},
    "FBT -1.60/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "50-60", "price": 4543.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 16 Σφυριά — 570 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.60/S-B."},
    "FBT -1.80/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "60-70", "price": 4773.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 18 Σφυριά — 620 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.80/S-B."},
    "FBT -2.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "70-80", "price": 5003.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 20 Σφυριά — 690 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.00/S-B."},
    "FBT -2.20/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "80-90", "price": 5313.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 20 Σφυριά — 740 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.20/S-B."},
    "FBT -2.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-B)", "hp": "90-100", "price": 5846.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 24 Σφυριά — 840 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.50/S-B."},

    "FBT -1.20/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "25-30", "price": 4638.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.20m (Ολικό 1.35m) — 25-30 HP — 18 Σφυριά — 410 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.20/S-L."},
    "FBT -1.30/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "30-35", "price": 4708.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 30-35 HP — 20 Σφυριά — 460 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.30/S-L."},
    "FBT -1.40/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "30-40", "price": 4778.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 30-40 HP — 20 Σφυριά — 500 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.40/S-L."},
    "FBT -1.50/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "40-50", "price": 4863.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 24 Σφυριά — 540 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.50/S-L."},
    "FBT -1.60/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "50-60", "price": 4928.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 24 Σφυριά — 570 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.60/S-L."},
    "FBT -1.80/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "60-70", "price": 5158.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 28 Σφυριά — 620 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -1.80/S-L."},
    "FBT -2.00/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "70-80", "price": 5388.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 30 Σφυριά — 690 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.00/S-L."},
    "FBT -2.20/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "80-90", "price": 5698.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 36 Σφυριά — 740 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.20/S-L."},
    "FBT -2.50/S-L": {"cat": "Καταστροφείς Astras", "series": "Βαρέου Τύπου Σταθερός (FBT S-L)", "hp": "90-100", "price": 6077.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 40 Σφυριά — 840 kg — Στροφέιο 160mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας βαρέου τύπου σταθερός ASTRAS FBT -2.50/S-L."},

    "FYBT -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "40-50", "price": 5539.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 40-50 HP — 12 Σφυριά — 640 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -1.50/M-B."},
    "FYBT -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "50-60", "price": 5692.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 50-60 HP — 16 Σφυριά — 680 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -1.60/M-B."},
    "FYBT -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "60-70", "price": 6000.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 60-70 HP — 18 Σφυριά — 750 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -1.80/M-B."},
    "FYBT -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "70-80", "price": 6308.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 70-80 HP — 20 Σφυριά — 790 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -2.00/M-B."},
    "FYBT -2.20/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "80-90", "price": 6616.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.20m (Ολικό 2.35m) — 80-90 HP — 20 Σφυριά — 840 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -2.20/M-B."},
    "FYBT -2.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "90-100", "price": 7385.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.50m (Ολικό 2.65m) — 90-100 HP — 24 Σφυριά — 910 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -2.50/M-B."},
    "FYBT -2.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "100-110", "price": 8000.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.80m (Ολικό 2.95m) — 100-110 HP — 24 Σφυριά — 990 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -2.80/M-B."},
    "FYBT -3.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Υπέρ Βαρέου Τύπου Υδραυλικός (FYBT M-B)", "hp": "110-120", "price": 8615.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 3.00m (Ολικό 3.15m) — 110-120 HP — 28 Σφυριά — 1100 kg — Στροφέιο 203mm, Group Comer T312 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας υπέρ βαρέου τύπου υδραυλικός ASTRAS FYBT -3.00/M-B."},
}

# ΣΥΝΕΡΓΑΤΕΣ / ΕΤΑΙΡΕΙΕΣ ΑΝΑ ΠΕΡΙΟΧΗ
ATHENS_COMPANIES = ["Πετρόπουλος", "Φίλης", "Σούρτζης"]
THESSALONIKI_PARTNERS = ["Τσιόγκα Αικατερίνη", "Μιμιλίδης Χρήστος", "Γεωργούλης Ιωάννης"]

PARTNER_ASSETS_CONFIG = {
    "Τσιόγκα Αικατερίνη": {
        "slug": "tsiogka",
        "logo_pos": "top_left",
        "logo_candidates": ["tsiogka_logo.png", "tsiogka_logo.jpg", "tsiogka logo.png", "tsiogka logo.jpg"],
        "sig_candidates": ["tsiogka_sig.png", "tsiogka_sig.jpg", "tsiogka_ypografh.png", "tsiogka_ypografh.jpg"],
        "footer_gr": "Τσιόγκα Αικατερίνη — ΒΙΠΕ Οδός 10, 45500 Ιωάννινα | ΑΦΜ: 065061827",
        "footer_en": "Katerina Tsiogka — VIPE St. 10, 45500 Ioannina | VAT: 065061827",
        "color_rgb": (0.10, 0.36, 0.28),
        "accent_rgb": (0.16, 0.52, 0.40),
        "outline_style": "left_bar"
    },
    "Μιμιλίδης Χρήστος": {
        "slug": "mimilidis",
        "logo_pos": "top_center",
        "logo_candidates": ["mimilidis_logo.png", "mimilidis_logo.jpg", "mimilidis logo.png", "mimilidis logo.jpg"],
        "sig_candidates": ["mimilidis_sig.png", "mimilidis_sig.jpg", "mimilidis_ypografh.png", "mimilidis_ypografh.jpg"],
        "footer_gr": "Χρήστος Μιμιλίδης — 7ης Νοεμβρίου 20, Φλώρινα | ΑΦΜ: 108216656",
        "footer_en": "Christos Mimilidis — 7is Noemvriou 20, Florina | VAT: 108216656",
        "color_rgb": (0.48, 0.22, 0.08),
        "accent_rgb": (0.72, 0.36, 0.14),
        "outline_style": "dashed_box"
    },
    "Γεωργούλης Ιωάννης": {
        "slug": "georgoulis",
        "logo_pos": "top_right",
        "logo_candidates": ["georgoulis_logo.png", "georgoulis_logo.jpg", "georgoulis logo.png", "georgoulis logo.jpg"],
        "sig_candidates": ["georgoulis_sig.png", "georgoulis_sig.jpg", "georgoulis_ypografh.png", "georgoulis_ypografh.jpg"],
        "footer_gr": "Γεωργούλης Ιωάννης — Ελασσόνα 40200 | ΑΦΜ: 110834171",
        "footer_en": "Ioannis Georgoulis — Elassona 40200 | VAT: 110834171",
        "color_rgb": (0.28, 0.16, 0.46),
        "accent_rgb": (0.45, 0.28, 0.68),
        "outline_style": "double_line"
    }
}

def get_company_offer_date(base_date, region_gr, company_gr):
    if region_gr == "Αθήνα":
        offset = ATHENS_COMPANY_PRESETS.get(company_gr, {}).get("day_offset", 0)
        return base_date + timedelta(days=offset)
    return base_date

def apply_petropoulos_numbering(text, is_en=False):
    if is_en:
        return text
    return re.sub(
        r"\bΈνα\s+(καινούριο\s+και\s+αμεταχείριστο\w*)",
        r"Ένα (1) \1",
        text,
        count=1
    )

def resolve_partner_asset(uploaded_file, candidates):
    if uploaded_file is not None:
        temp_path = f"uploaded_{uploaded_file.name}"
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return temp_path
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    return None

def is_narrow_tractor(model_key, item_data):
    if item_data.get("cat") != "Τρακτέρ":
        return False
    combined = f"{model_key} {item_data.get('series', '')} {item_data.get('info', '')}".upper()
    return ("NARROW" in combined) or ("NQ" in model_key.upper()) or ("NR" in model_key.upper()) or ("NC" in model_key.upper()) or (model_key.upper().endswith("N"))

def is_cab_model(model_key, item_data):
    combined = f"{model_key} {item_data.get('info', '')}".upper()
    return ("CAB" in combined) or ("ΚΑΜΠΙΝ" in combined) or ("NQ" in model_key.upper()) or (model_key.upper().endswith("C"))

def format_hp_gr(hp_val):
    if isinstance(hp_val, float):
        return f"{hp_val:.2f}".replace(".", ",") + "hp"
    return f"{hp_val}hp"

def _extract_astras_specs(model_key, series_name, info_text, hp_val):
    work_m = re.search(r"Πλάτος Εργασίας\s*([\d.,]+m)", info_text or "", re.IGNORECASE)
    overall_m = re.search(r"Ολικό\s*([\d.,]+m)", info_text or "", re.IGNORECASE)
    hammers_m = re.search(r"(\d+\s*Σφυριά)", info_text or "", re.IGNORECASE)
    weight_m = re.search(r"(\d+\s*kg)", info_text or "", re.IGNORECASE)
    rotor_m = re.search(r"Στροφέιο\s*(\d+mm)", info_text or "", re.IGNORECASE)
    group_m = re.search(r"(Group Comer\s*[^,—\n]+)", info_text or "", re.IGNORECASE)

    work_w = work_m.group(1) if work_m else ""
    overall_w = overall_m.group(1) if overall_m else ""
    hammers = hammers_m.group(1) if hammers_m else ""
    weight = weight_m.group(1) if weight_m else ""
    rotor = rotor_m.group(1) if rotor_m else ""
    group_txt = group_m.group(1).strip() if group_m else ""

    hp_raw = str(hp_val or "").strip()
    hp_str = f"{hp_raw} HP" if hp_raw and not hp_raw.upper().endswith("HP") else hp_raw

    combined_low = f"{series_name} {info_text}".lower()
    is_hyd_shift = "υδραυλικός" in combined_low and "σταθερός" not in combined_low
    is_hyd_door = "υδραυλική πόρτα" in combined_low
    is_double_hitch = "διπλής ζεύξης" in combined_low
    is_economy = "economy" in combined_low

    if "ελαφρού τύπου" in combined_low:
        duty_gr = "ελαφρού τύπου σταθερός"
        duty_en = "fixed light-duty"
    elif "υπέρ βαρέου τύπου" in combined_low:
        duty_gr = "υπέρ βαρέου τύπου υδραυλικός" if is_hyd_shift else "υπέρ βαρέου τύπου"
        duty_en = "hydraulic super heavy-duty" if is_hyd_shift else "super heavy-duty"
    elif "βαρέου τύπου" in combined_low or "β.τ" in combined_low:
        duty_gr = "βαρέου τύπου υδραυλικός" if is_hyd_shift else "βαρέου τύπου σταθερός"
        duty_en = "hydraulic heavy-duty" if is_hyd_shift else "fixed heavy-duty"
    else:
        if is_hyd_shift and is_hyd_door:
            duty_gr = "ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα"
            duty_en = "hydraulic semi-heavy-duty with hydraulic rear door"
        elif is_hyd_shift:
            duty_gr = "ημιβαρέου τύπου υδραυλικός"
            duty_en = "hydraulic semi-heavy-duty"
        else:
            duty_gr = "ημιβαρέου τύπου σταθερός"
            duty_en = "fixed semi-heavy-duty"

    return {
        "work_w": work_w,
        "overall_w": overall_w,
        "hammers": hammers,
        "weight": weight,
        "rotor": rotor,
        "group_txt": group_txt,
        "hp_str": hp_str,
        "duty_gr": duty_gr,
        "duty_en": duty_en,
        "is_hyd_shift": is_hyd_shift,
        "is_hyd_door": is_hyd_door,
        "is_double_hitch": is_double_hitch,
        "is_economy": is_economy,
    }

def _build_astras_text_by_style(style_key, model_key, series_name, info_text, hp_val, is_en=False):
    s = _extract_astras_specs(model_key, series_name, info_text, hp_val)

    if is_en:
        econ_en = " (Economy version)" if s["is_economy"] else ""
        dims_en = []
        if s["work_w"]:
            dims_en.append(f"working width {s['work_w']}")
        if s["overall_w"]:
            dims_en.append(f"overall width {s['overall_w']}")
        dims_str = f" with {', '.join(dims_en)}" if dims_en else ""

        mech_en = []
        if s["rotor"]:
            mech_en.append(f"rotor diameter {s['rotor']}")
        if s["group_txt"]:
            mech_en.append(s["group_txt"])
        mech_en.append("belt drive")
        if s["hammers"]:
            hammers_en = s["hammers"].replace("Σφυριά", "hammers")
            mech_en.append(hammers_en)
        if s["hp_str"]:
            mech_en.append(f"power requirement {s['hp_str']}")
        if s["weight"]:
            mech_en.append(f"weight {s['weight']}")
        mech_str = ", ".join(mech_en)

        extras_en = []
        if s["is_double_hitch"]:
            extras_en.append("double linkage")
        if s["is_hyd_shift"]:
            extras_en.append("hydraulic side shift")
        if s["is_hyd_door"]:
            extras_en.append("hydraulically opening rear door")
        extras_str = f" Includes {', '.join(extras_en)}." if extras_en else ""

        if style_key == "petropoulos":
            return (
                f"A brand new and unused {s['duty_en']} mulcher/shredder manufactured by ASTRAS{econ_en}, "
                f"model {model_key}{dims_str}. Equipped with {mech_str}, three-point linkage and protective guards.{extras_str}"
            )
        if style_key == "filis":
            return (
                f"Brand new and unused ASTRAS {model_key} {s['duty_en']} flail mulcher{econ_en}{dims_str}, "
                f"featuring {mech_str}.{extras_str}"
            )
        if style_key == "sourtzis":
            return (
                f"New and unused ASTRAS shredder model {model_key} ({s['duty_en']}{econ_en}){dims_str}, "
                f"supplied with {mech_str}.{extras_str}"
            )
        return (
            f"Brand new and unused ASTRAS {model_key} {s['duty_en']} mulcher{econ_en}{dims_str}, "
            f"with {mech_str}.{extras_str}"
        )

    econ_gr = " έκδοσης Economy" if s["is_economy"] else ""
    dims_parts = []
    if s["work_w"]:
        dims_parts.append(f"πλάτος εργασίας {s['work_w']}")
    if s["overall_w"]:
        dims_parts.append(f"ολικό πλάτος {s['overall_w']}")
    dims_txt = f" με {', '.join(dims_parts)}" if dims_parts else ""

    tech_parts = []
    if s["rotor"]:
        tech_parts.append(f"διάμετρο στροφείου {s['rotor']}")
    if s["group_txt"]:
        tech_parts.append(s["group_txt"])
    tech_parts.append("μετάδοση κίνησης με ιμάντες")
    if s["hammers"]:
        tech_parts.append(s["hammers"].lower())
    if s["hp_str"]:
        tech_parts.append(f"απαιτούμενη ισχύς {s['hp_str']}")
    if s["weight"]:
        tech_parts.append(f"βάρος {s['weight']}")
    tech_txt = ", ".join(tech_parts)

    feat_parts = []
    if s["is_double_hitch"]:
        feat_parts.append("διπλή ζεύξη")
    if s["is_hyd_shift"]:
        feat_parts.append("υδραυλική μετατόπιση")
    if s["is_hyd_door"]:
        feat_parts.append("υδραυλικά ανοιγόμενη πίσω πόρτα")

    if style_key == "petropoulos":
        extra_txt = f" Διαθέτει {', '.join(feat_parts)}." if feat_parts else ""
        return apply_petropoulos_numbering(
            f"Ένα καινούριο και αμεταχείριστο μηχάνημα καταστροφής φυτικού υπολείμματος (καταστροφέας) "
            f"εργοστασίου ASTRAS, {s['duty_gr']}{econ_gr}, τύπου {model_key}{dims_txt}. "
            f"Φέρει {tech_txt}, τριών σημείων ζεύξη και προστατευτικά στοιχεία ασφαλείας.{extra_txt}",
            is_en=False
        )

    if style_key == "filis":
        extra_txt = f" Με {', '.join(feat_parts)}." if feat_parts else ""
        return (
            f"Καινούργιος και αμεταχείριστος καταστροφέας ASTRAS τύπου {model_key}, {s['duty_gr']}{econ_gr}{dims_txt}, "
            f"με {tech_txt}.{extra_txt}"
        )

    if style_key == "sourtzis":
        extra_txt = f" Περιλαμβάνει {', '.join(feat_parts)}." if feat_parts else ""
        return (
            f"Καινούργιος καταστροφέας ASTRAS {model_key} ({s['duty_gr']}{econ_gr}){dims_txt}, "
            f"εφοδιασμένος με {tech_txt}.{extra_txt}"
        )

    extra_txt = f" Με {', '.join(feat_parts)}." if feat_parts else ""
    return (
        f"Καινούργιος και αμεταχείριστος καταστροφέας ASTRAS τύπου {model_key}, {s['duty_gr']}{econ_gr}{dims_txt}, "
        f"με {tech_txt}.{extra_txt}"
    )

def _extract_niubo_specs(model_key, series_name, info_text, hp_val):
    width_match = re.search(r"(\d+\s*mm)", info_text or "", re.IGNORECASE)
    work_width = width_match.group(1).replace(" ", "") if width_match else ""

    hp_raw = str(hp_val or "").strip()
    if "-" in hp_raw:
        min_hp_num = hp_raw.split("-")[0].strip()
    else:
        min_hp_num = hp_raw
    min_hp_str = f"{min_hp_num}hp" if min_hp_num and not min_hp_num.lower().endswith("hp") else min_hp_num

    full_type = f"{series_name} {model_key}".strip() if series_name else model_key
    return full_type, work_width, min_hp_str

def _build_niubo_text_by_style(style_key, model_key, series_name, info_text, hp_val, is_en=False):
    full_type, work_width, min_hp_str = _extract_niubo_specs(model_key, series_name, info_text, hp_val)

    if is_en:
        width_en = f" Working width {work_width}." if work_width else ""
        hp_en = f" Minimum required tractor power {min_hp_str}." if min_hp_str else ""

        if style_key == "petropoulos":
            return (
                f"A brand new and unused shredder manufactured by Niubo Spain, type {full_type} with "
                f"hydraulically opening rear door.{width_en}{hp_en}"
            )
        if style_key == "filis":
            return (
                f"A brand new and unused Niubo {full_type} flail shredder with hydraulically opening rear door."
                f"{width_en}{hp_en}"
            )
        if style_key == "sourtzis":
            return (
                f"Brand new and unused Niubo {full_type} shredder with hydraulically opening rear door,"
                f"{f' working width {work_width}' if work_width else ''}"
                f"{f' and minimum tractor power {min_hp_str}' if min_hp_str else ''}."
            )
        if style_key == "tsiogka":
            return (
                f"Brand new and unused Niubo shredder from Spain, model {full_type}, equipped with a "
                f"hydraulically operated rear door.{width_en}{hp_en}"
            )
        if style_key == "mimilidis":
            return (
                f"New and unused Niubo {full_type} shredder with hydraulic rear door opening."
                f"{f' Cutting/working width: {work_width}.' if work_width else ''}"
                f"{f' Min. tractor output: {min_hp_str}.' if min_hp_str else ''}"
            )
        return (
            f"Brand new Niubo {full_type} agricultural shredder with hydraulically opening rear door."
            f"{width_en}{hp_en}"
        )

    width_gr = f" Πλάτος εργασίας {work_width}." if work_width else ""
    hp_gr_req = f" Ελάχιστη απαιτούμενη ισχύς κινητήρα ελκυστήρα {min_hp_str}." if min_hp_str else ""

    if style_key == "petropoulos":
        return (
            f"Ένας καινούργιος και αμεταχείριστος καταστροφέας εργοστασίου κατασκευής Niubo Ισπανίας, "
            f"τύπου {full_type} με υδραυλικά ανοιγόμενη πίσω πόρτα.{width_gr}{hp_gr_req}"
        )

    if style_key == "filis":
        return (
            f"Καινούργιος και αμεταχείριστος καταστροφέας Niubo τύπου {full_type} με υδραυλικά "
            f"ανοιγόμενη πίσω πόρτα.{width_gr}{hp_gr_req}"
        )

    if style_key == "sourtzis":
        parts_s = []
        if work_width:
            parts_s.append(f"πλάτος εργασίας {work_width}")
        if min_hp_str:
            parts_s.append(f"ελάχιστη απαιτούμενη ισχύς {min_hp_str}")
        specs_suffix = f", {', '.join(parts_s)}" if parts_s else ""
        return (
            f"Καινούργιος και αμεταχείριστος καταστροφέας Niubo {full_type} με υδραυλικά "
            f"ανοιγόμενη πίσω πόρτα{specs_suffix}."
        )

    if style_key == "tsiogka":
        return (
            f"Καινούργιος και αμεταχείριστος καταστροφέας Niubo Ισπανίας, μοντέλο {full_type}, "
            f"με υδραυλικά ανοιγόμενη πίσω πόρτα.{width_gr}{hp_gr_req}"
        )

    if style_key == "mimilidis":
        return (
            f"Ένας καινούργιος καταστροφέας Niubo τύπου {full_type} εξοπλισμένος με υδραυλικά "
            f"ανοιγόμενη πίσω πόρτα.{width_gr}{hp_gr_req}"
        )

    return (
        f"Καινούργιος και αμεταχείριστος καταστροφέας εργοστασίου Niubo τύπου {full_type} με "
        f"υδραυλικά ανοιγόμενη πίσω πόρτα.{width_gr}{hp_gr_req}"
    )

def get_front_linkage_text(company_gr, is_en=False):
    if is_en:
        if company_gr == "Πετρόπουλος":
            return "With 3-stage front linkage."
        elif company_gr == "Φίλης":
            return "With front linkage."
        elif company_gr == "Σούρτζης":
            return "With adjustable front linkage."
        elif company_gr == "Τσιόγκα Αικατερίνη":
            return "Equipped with factory front linkage and front hydraulic connections."
        elif company_gr == "Μιμιλίδης Χρήστος":
            return "With front three-point linkage ready for front implements."
        else:
            return "Fitted with heavy-duty front linkage for orchard/vineyard work."
    else:
        if company_gr == "Πετρόπουλος":
            return "Με εμπρόσθια ανάρτηση 3ων σταδίων."
        elif company_gr == "Φίλης":
            return "Με εμπρόσθια ανάρτηση."
        elif company_gr == "Σούρτζης":
            return "Με ρυθμιζόμενη εμπρόσθια ανάρτηση."
        elif company_gr == "Τσιόγκα Αικατερίνη":
            return "Με εμπρόσθια ανάρτηση και υδραυλικές παροχές εμπρός για συνδυαστικές εργασίες."
        elif company_gr == "Μιμιλίδης Χρήστος":
            return "Διαθέτει εμπρόσθια ανάρτηση για ταυτόχρονη χρήση εμπρόσθιου και οπίσθιου παρελκομένου."
        else:
            return "Εξοπλισμένο με εμπρόσθια ανάρτηση βαρέος τύπου για άμεση εργασία με παρελκόμενα."

def get_includes_block_text(has_cab, is_en=False):
    if is_en:
        lines = [
            "Includes:",
            "- One (1) complete set of front and rear wheel ballast weights",
            "- One (1) hydraulic radar",
            "- Three (3) sets of double-acting hydraulic valves with flow control",
            "- One (1) fender control for hydraulic lift height adjustment",
            "- One (1) seat with adjustable suspension"
        ]
        if has_cab:
            lines.append("- Dust and charcoal cabin filters")
        return "\n".join(lines)
    else:
        lines = [
            "Περιλαμβάνει:",
            "- Ένα (1) πλήρες σετ αντιβάρων εμπρός και στους πίσω τροχούς",
            "- Ένα (1) υδραυλικό ραντάρ",
            "- Τρία (3) σετ υδραυλικά χειριστήρια διπλής παροχής με ελεγχόμενη ροή",
            "- Ένα (1) χειριστήριο στο φτερό για ρύθμιση ύψους των υδραυλικών (μπράτσων)",
            "- Ένα (1) κάθισμα με ρυθμιζόμενη ανάρτηση"
        ]
        if has_cab:
            lines.append("- Φίλτρα σκόνης και άνθρακα για την καμπίνα")
        return "\n".join(lines)

def _build_narrow_text_by_style(style_key, model_key, hp_val, hp_gr, has_cab, is_en=False):
    if is_en:
        if style_key == "petropoulos":
            if has_cab:
                return (
                    f"A brand new and unused agricultural tractor manufactured by KUBOTA Japan type {model_key} with safety cabin. "
                    f"Features twin differential, four-cylinder Stage V liquid-cooled diesel engine with {hp_val} HP, "
                    f"6-speed transmission with 3 ranges and Hi-Lo for 36/36 total speeds (forward/reverse). "
                    f"Electro-hydraulic shuttle, electro-hydraulic front differential lock and electro-hydraulic PTO engagement. "
                    f"2 engine speed memories and engine speed stabilization system. With safety cabin with A/C, Bluetooth radio."
                )
            return (
                f"A brand new and unused agricultural tractor manufactured by KUBOTA Japan type {model_key}. "
                f"Features twin differential, four-cylinder Stage V liquid-cooled diesel engine with {hp_val} HP, "
                f"6-speed gearbox with 3 ranges and Hi-Lo for 36/36 total speeds (forward/reverse). "
                f"Electro-hydraulic shuttle, electro-hydraulic front differential lock and electro-hydraulic PTO engagement. "
                f"2 engine speed memories and engine speed stabilization system. With approved type safety roll-bar."
            )

        if style_key == "filis":
            if has_cab:
                return (
                    f"A brand new and unused KUBOTA agricultural tractor {model_key}, {hp_val} HP. "
                    f"With electro-hydraulic shuttle and PTO engagement. 36/36 speeds gearbox, "
                    f"with approved type safety cabin with Air Condition."
                )
            return (
                f"A brand new and unused KUBOTA agricultural tractor {model_key} with safety roll-bar, {hp_val} HP. "
                f"With electro-hydraulic shuttle and PTO engagement. 36/36 speeds gearbox."
            )

        if style_key == "sourtzis":
            if has_cab:
                return (
                    f"Brand new and unused KUBOTA tractor type {model_key} with {hp_val} HP engine, 36/36 speeds gearbox. "
                    f"With cabin and air-condition."
                )
            return (
                f"Brand new and unused KUBOTA tractor type {model_key} with {hp_val} HP engine, 36/36 speeds gearbox. "
                f"With approved safety bar."
            )

        if style_key == "tsiogka":
            cab_part = (
                "factory safety cabin with air conditioning, Bluetooth audio and high filtration"
                if has_cab else
                "approved folding safety roll-bar and ergonomic operator station"
            )
            return (
                f"Brand new and unused KUBOTA {model_key} narrow tractor manufactured in Japan, powered by a {hp_val} HP "
                f"4-cylinder Stage V liquid-cooled diesel engine with twin differential. Equipped with 6x3xHi-Lo (36F/36R) "
                f"transmission, electro-hydraulic reverser, electro-hydraulic front differential lock and PTO engagement, "
                f"2 RPM memories, engine speed stabilization and {cab_part}."
            )

        if style_key == "mimilidis":
            cab_part = (
                "cab with A/C and Bluetooth radio"
                if has_cab else
                "approved safety roll-bar"
            )
            return (
                f"New and unused KUBOTA {model_key} specialty narrow tractor ({hp_val} HP, 4-cylinder Stage V liquid-cooled engine, "
                f"twin differential) with 36/36 gearbox (6 gears x 3 ranges x Hi-Lo), electro-hydraulic shuttle, "
                f"electro-hydraulic PTO & front diff-lock, 2 engine RPM memories, RPM stabilization and {cab_part}."
            )

        cab_part = (
            "air-conditioned safety cabin with Bluetooth radio"
            if has_cab else
            "approved type-tested safety roll-bar"
        )
        return (
            f"Brand new KUBOTA {model_key} narrow agricultural tractor from Japan featuring a {hp_val} HP Stage V "
            f"4-cylinder diesel engine, twin differential and 36/36 transmission (3 ranges, 6 speeds, Hi-Lo). "
            f"Includes electro-hydraulic shuttle, electro-hydraulic PTO and front differential lock, dual engine speed "
            f"memories, speed stabilization and {cab_part}."
        )

    if style_key == "petropoulos":
        if has_cab:
            return apply_petropoulos_numbering(
                f"Ένα καινούριο και αμεταχείριστο γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου {model_key} με θάλαμο ασφαλείας. "
                f"Διαθέτει διπλό διαφορικό, τετρακύλινδρο κινητήρα diesel κατηγορίας ρύπων φάση V, υδρόψυκτο, με ισχύ κινητήρα {hp_gr}, "
                f"σασμάν 6 ταχυτήτων με 3 ομάδες και Hi-Lo συνολικών ταχυτήτων 36/36 (εμπρός/πίσω). "
                f"Ηλεκτρο-υδραυλική ρεβέρσα, ηλεκτρο-υδραυλική εμπλοκή μπροστινού διαφορικού και ηλεκτρο-υδραυλική ενεργοποίηση δυναμοδότη (PTO). "
                f"2 μνήμες στροφών και σύστημα σταθεροποίησης στροφών. Με θάλαμο ασφαλείας με A/C, ραδιόφωνο με Bluetooth.",
                is_en=False
            )
        return apply_petropoulos_numbering(
            f"Ένα καινούριο και αμεταχείριστο γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου {model_key}. "
            f"Διαθέτει διπλό διαφορικό, τετρακύλινδρο κινητήρα diesel κατηγορίας ρύπων φάση V, υδρόψυκτο, με ισχύ κινητήρα {hp_gr}, "
            f"κιβώτιο 6 ταχυτήτων με 3 ομάδες και Hi-Lo συνολικών ταχυτήτων 36/36 (εμπρός/πίσω). "
            f"Ηλεκτρο-υδραυλική ρεβέρσα, ηλεκτρο-υδραυλική εμπλοκή μπροστινού διαφορικού και ηλεκτρο-υδραυλική ενεργοποίηση δυναμοδότη (PTO). "
            f"2 μνήμες στροφών και σύστημα σταθεροποίησης στροφών. Με αψίδα προστασίας εγκεκριμένου τύπου.",
            is_en=False
        )

    if style_key == "filis":
        if has_cab:
            return (
                f"Ένα καινούριο και αμεταχείριστο γεωργικό ελκυστήρα KUBOTA {model_key}, ισχύος {hp_gr}. "
                f"Με ηλεκτροϋδραυλική αλλαγή κατεύθυνσης (ρεβέρσα) και εμπλοκή PTO. Σασμάν 36/36 ταχυτήτων, "
                f"Με καμπίνα ασφαλείας εγκεκριμένου τύπου με Air Condition."
            )
        return (
            f"Ένα καινούριο και αμεταχείριστο γεωργικό ελκυστήρα KUBOTA {model_key} με αψίδα προστασίας, ισχύος {hp_gr}. "
            f"Με ηλεκτροϋδραυλική αλλαγή κατεύθυνσης (ρεβέρσα) και εμπλοκή PTO. Σασμάν 36/36 ταχυτήτων."
        )

    if style_key == "sourtzis":
        if has_cab:
            return (
                f"Καινούργιο και αμεταχείριστο τρακτέρ KUBOTA τύπου {model_key} με κινητήρα ισχύος {hp_gr}, σασμάν 36/36 ταχυτήτων. "
                f"Με καμπίνα με air-condition."
            )
        return (
            f"Καινούργιο και αμεταχείριστο τρακτέρ KUBOTA τύπου {model_key} με κινητήρα ισχύος {hp_gr}, σασμάν 36/36 ταχυτήτων. "
            f"Με εγκεκριμένη μπάρα ασφαλείας."
        )

    if style_key == "tsiogka":
        cab_part = (
            "εργοστασιακή καμπίνα με κλιματισμό (A/C), ραδιόφωνο Bluetooth και ενισχυμένο φιλτράρισμα"
            if has_cab else
            "εγκεκριμένη αψίδα ασφαλείας και εργονομική θέση χειριστή"
        )
        return (
            f"Καινούργιος και αμεταχείριστος στενός γεωργικός ελκυστήρας KUBOTA {model_key} κατασκευής Ιαπωνίας, "
            f"με τετρακύλινδρο υδρόψυκτο κινητήρα diesel Stage V ισχύος {hp_gr} και διπλό διαφορικό. "
            f"Φέρει κιβώτιο 36/36 ταχυτήτων (6 σχέσεις x 3 ομάδες και Hi-Lo), ηλεκτρο-υδραυλική ρεβέρσα, "
            f"ηλεκτρο-υδραυλική εμπλοκή μπροστινού διαφορικού και PTO, 2 μνήμες στροφών κινητήρα, "
            f"σύστημα σταθεροποίησης στροφών και {cab_part}."
        )

    if style_key == "mimilidis":
        cab_part = (
            "καμπίνα με A/C και Bluetooth"
            if has_cab else
            "εγκεκριμένη μπάρα ασφαλείας"
        )
        return (
            f"Ένας καινούργιος και αμεταχείριστος ελκυστήρας στενού τύπου KUBOTA {model_key} ({hp_gr}), "
            f"με τετρακύλινδρο υδρόψυκτο κινητήρα φάσης V, διπλό διαφορικό και κιβώτιο ταχυτήτων 36/36 "
            f"(6 ταχύτητες, 3 ομάδες, Hi-Lo). Διαθέτει ηλεκτρο-υδραυλική ρεβέρσα, ηλεκτρο-υδραυλική ενεργοποίηση "
            f"PTO και εμπλοκή μπροστινού διαφορικού, 2 μνήμες στροφών, σταθεροποίηση στροφών και {cab_part}."
        )

    cab_part = (
        "καμπίνα ασφαλείας με κλιματισμό και ραδιόφωνο Bluetooth"
        if has_cab else
        "αψίδα ασφαλείας εγκεκριμένου τύπου"
    )
    return (
        f"Καινούργιος και αμεταχείριστος γεωργικός ελκυστήρα KUBOTA τύπου {model_key} Ιαπωνίας, ισχύος {hp_gr}, "
        f"με τετρακύλινδρο υδρόψυκτο πετρελαιοκινητήρα Stage V και διπλό διαφορικό. Εξοπλίζεται με σασμάν 36/36 "
        f"(3 ομάδες x 6 ταχύτητες και Hi-Lo), ηλεκτρο-υδραυλική ρεβέρσα, ηλεκτρο-υδραυλικό PTO και εμπλοκή "
        f"εμπρόσθιου διαφορικού, 2 μνήμες στροφών, σύστημα σταθεροποίησης στροφών και {cab_part}."
    )

# --- ΕΞΥΠΝΗ ΑΥΤΟΜΑΤΗ ΔΗΜΙΟΥΡΓΙΑ ΠΕΡΙΓΡΑΦΗΣ ---
def generate_auto_description(model_key, item_data, company_gr="Πετρόπουλος", has_front_linkage=False, include_extras_block=False, is_en=False, region_gr="Αθήνα"):
    cat_name = item_data.get("cat", "Μηχάνημα")
    series_name = item_data.get("series", "")
    info_text = item_data.get("info", "")
    hp_val = item_data.get("hp", "")

    t_category = ""
    full_search_text = f"{series_name} {info_text}".upper()
    if "T1A" in full_search_text:
        t_category = "T1a"
    elif "T2A" in full_search_text:
        t_category = "T2a"

    if region_gr == "Θεσσαλονίκη":
        style_key = PARTNER_ASSETS_CONFIG.get(company_gr, {}).get("slug", "tsiogka")
    else:
        if company_gr == "Πετρόπουλος":
            style_key = "petropoulos"
        elif company_gr == "Φίλης":
            style_key = "filis"
        else:
            style_key = "sourtzis"

    harvester_includes_gr = (
        "Περιλαμβάνει:\n"
        "- Αυτόματη ρύθμιση ύψους (αναλόγως μορφολογία εδάφους)\n"
        "- Τροχούς (360/70R20)\n"
        "- 14 δάκτυλα συλλογής\n"
        "- 2 ταινίες πλάτους 320mm με 15 «κουβαδάκια» έκαστη\n"
        "- Κοχλίες με μοτέρ και στους δύο κάδους για κατανομή σταφυλιών στον κάδο\n"
        "- Πλατφόρμα με σκάλα στο πάνω μέρος της μηχανής"
    )
    harvester_includes_en = (
        "Includes:\n"
        "- Automatic height adjustment (according to ground morphology)\n"
        "- Wheels (360/70R20)\n"
        "- 14 harvesting fingers\n"
        "- 2 conveyors 320mm wide with 15 buckets each\n"
        "- Motorized augers in both hoppers for grape distribution\n"
        "- Upper platform with ladder"
    )

    if cat_name == "Τρυγητικές Μηχανές":
        if is_en:
            if style_key == "petropoulos":
                base = (
                    f"A brand new and unused trailed vineyard harvester manufactured by GREGOIRE France, type {model_key}, "
                    f"with 2 hydraulic wheel motors of 800cm3, two tanks of 1650 liters (3300l total), "
                    f"2 leaf removal blowers and 2 vertical wood/cane deflectors, hydraulic unit adaptable to the "
                    f"3-point linkage of the tractor and folding hydraulic drawbar. All functions and operating speed "
                    f"adjustments are carried out from a Joystick and color screen inside the tractor.\n{harvester_includes_en}"
                )
            elif style_key == "filis":
                base = (
                    f"A brand new and unused GREGOIRE {model_key} trailed grape harvester with dual 800cm3 wheel hydraulic drive, "
                    f"total tank capacity of 3300 liters (2x1650l), cleaning system with 2 leaf blowers and 2 vertical "
                    f"wood deflectors, 3-point hydraulic unit and folding hydraulic drawbar, operated via Joystick and "
                    f"color display inside the tractor cab.\n{harvester_includes_en}"
                )
            elif style_key == "tsiogka":
                base = (
                    f"Brand new and unused GREGOIRE {model_key} trailed grape harvester from France with twin 800cm3 "
                    f"wheel hydraulic motors, two 1650L tanks (3300L total), 2 leaf blowers, 2 vertical cane deflectors, "
                    f"3-point hydraulic unit, folding hydraulic drawbar and Joystick + color monitor speed/function control.\n{harvester_includes_en}"
                )
            elif style_key == "mimilidis":
                base = (
                    f"New and unused GREGOIRE {model_key} trailed vineyard harvester equipped with 800cm3 wheel motors, "
                    f"3300L capacity (2x1650L), leaf removal blowers, vertical wood deflectors, 3-point hitch hydraulic "
                    f"unit, folding hydraulic drawbar and full control from Joystick and color display inside the cab.\n{harvester_includes_en}"
                )
            else:
                base = (
                    f"Brand new GREGOIRE {model_key} trailed harvester with dual 800cm3 wheel motors, 2x1650L tanks "
                    f"(3300L), 2 leaf blowers and 2 vertical deflectors, 3-point hydraulic group, folding hydraulic drawbar "
                    f"and Joystick + color screen operation from inside the tractor.\n{harvester_includes_en}"
                )
        else:
            if style_key == "petropoulos":
                base = (
                    f"Μία καινούργια και αμεταχείριστη συρόμενη μηχανή συγκομιδής αμπέλων (τρυγητική) "
                    f"εργοστασίου κατασκευής GREGOIRE Γαλλίας, τύπου {model_key} με 2 υδραυλικούς κινητήρες "
                    f"στους τροχούς 800cm3, δύο δεξαμενές των 1650λίτρων (3300l σύνολο), 2 φυσητήρες "
                    f"αφαίρεσης φύλλων και 2 κάθετους εκτροπείς αφαίρεσης ξυλοειδών, υδραυλική μονάδα "
                    f"προσαρμόσιμη στα 3 σημεία ζεύξης του ελκυστήρα και σπαστή υδραυλική κοτσαδούρα. "
                    f"Όλες οι λειτουργίες και ρυθμίσεις ταχύτητας λειτουργειών πραγματοποιούνται από ένα "
                    f"Joystick και έγχρωμη οθόνη μέσα από τον ελκυστήρα.\n{harvester_includes_gr}"
                )
            elif style_key == "filis":
                base = (
                    f"Καινούργια και αμεταχείριστη συρόμενη τρυγητική μηχανή αμπέλων GREGOIRE {model_key} "
                    f"με υδραυλική κίνηση τροχών 800cm3, συνολική χωρητικότητα δεξαμενών 3300 λίτρων (2x1650l), "
                    f"σύστημα καθαρισμού με 2 φυσητήρες αφαίρεσης φύλλων και 2 κάθετους εκτροπείς ξυλοειδών, "
                    f"υδραυλική μονάδα τριών σημείων και σπαστή υδραυλική κοτσαδούρα, με χειριστήριο Joystick "
                    f"και έγχρωμη οθόνη ελέγχου μέσα από τον ελκυστήρα.\n{harvester_includes_gr}"
                )
            elif style_key == "tsiogka":
                base = (
                    f"Καινούργια και αμεταχείριστη συρόμενη τρυγητική αμπέλων GREGOIRE Γαλλίας τύπου {model_key} "
                    f"με 2 υδραυλικούς κινητήρες τροχών 800cm3, δύο δεξαμενές 1650l (3300l σύνολο), 2 φυσητήρες "
                    f"αφαίρεσης φύλλων, 2 κάθετους εκτροπείς ξυλοειδών, υδραυλική μονάδα 3 σημείων, σπαστή υδραυλική "
                    f"κοτσαδούρα και ρύθμιση/έλεγχο λειτουργιών από Joystick και έγχρωμη οθόνη από το τρακτέρ.\n{harvester_includes_gr}"
                )
            elif style_key == "mimilidis":
                base = (
                    f"Καινούργια συρόμενη μηχανή συγκομιδής αμπέλων GREGOIRE {model_key} με υδραυλικούς κινητήρες "
                    f"800cm3 στους τροχούς, χωρητικότητα 2x1650l (3300l), φυσητήρες αποφυλλώσεως, κάθετους "
                    f"εκτροπείς ξυλοειδών, υδραυλική μονάδα στα 3 σημεία, σπαστή υδραυλική κοτσαδούρα και χειρισμό "
                    f"από Joystick και έγχρωμη οθόνη μέσα από την καμπίνα.\n{harvester_includes_gr}"
                )
            else:
                base = (
                    f"Καινούργια συρόμενη τρυγητική αμπέλων GREGOIRE τύπου {model_key} με υδραυλικούς κινητήρες "
                    f"800cm3 στους τροχούς, δεξαμενές 2x1650l (3300l), 2 φυσητήρες φύλλων και 2 κάθετους "
                    f"εκτροπείς ξυλοειδών, υδραυλική μονάδα 3 σημείων, σπαστή υδραυλική κοτσαδούρα και "
                    f"χειρισμό/ρύθμιση ταχύτητας λειτουργειών από Joystick και έγχρωμη οθόνη μέσα από το τρακτέρ.\n{harvester_includes_gr}"
                )

        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Καταστροφείς Astras":
        base = _build_astras_text_by_style(style_key, model_key, series_name, info_text, hp_val, is_en=is_en)
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Νιούμπο":
        base = _build_niubo_text_by_style(style_key, model_key, series_name, info_text, hp_val, is_en=is_en)
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Τρακτέρ" and is_narrow_tractor(model_key, item_data):
        has_cab = is_cab_model(model_key, item_data)
        hp_gr = format_hp_gr(hp_val) if hp_val != "" else ""
        base = _build_narrow_text_by_style(style_key, model_key, hp_val, hp_gr, has_cab, is_en=is_en)

        if t_category:
            base += (f" It is category {t_category}." if is_en else f" Είναι κατηγορίας {t_category}.")
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(has_cab, is_en=is_en)}"
        return base

    # --- ΓΕΝΙΚΗ ΑΥΤΟΜΑΤΗ ΠΕΡΙΓΡΑΦΗ ΓΙΑ ΤΑ ΥΠΟΛΟΙΠΑ ΜΟΝΤΕΛΑ ---
    if is_en:
        if cat_name == "Τρακτέρ":
            hp_str = f"with a diesel engine stage V, power of {hp_val} HP" if hp_val else ""
            text = f"A brand new and unused agricultural tractor manufactured by KUBOTA Japan type {model_key} {hp_str}, equipped with an approved safety roll-bar. "
            text += f"It features standard equipment of series {series_name}."
            if t_category:
                text += f" It is category {t_category}."
        elif cat_name == "Χωματουργικό":
            text = f"A brand new and unused KUBOTA excavation machine type {model_key} ({info_text})."
        elif cat_name == "Μανέζ Λοζάνο":
            text = f"A brand new and unused Manez Lozano sprayer type {model_key} ({info_text})."
        elif cat_name == "Κοπροδιανομείς ID DAVID":
            text = f"A brand new and unused ID DAVID manure spreader type {model_key} ({info_text})."
        else:
            text = f"Machine {model_key} ({info_text})."
        if has_front_linkage:
            text += f" {get_front_linkage_text(company_gr, is_en=True)}"
        if include_extras_block:
            text += f"\n{get_includes_block_text(is_cab_model(model_key, item_data), is_en=True)}"
    else:
        if cat_name == "Τρακτέρ":
            hp_str = f"με κινητήρα diesel stage V, ισχύος {hp_val} HP" if hp_val else ""
            text = f"Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου {model_key} {hp_str} και αψίδα προστασίας εγκεκριμένου τύπου. "
            text += f"Διαθέτει βασικό εξοπλισμό σειράς {series_name}."
            if t_category:
                text += f" Είναι κατηγορίας {t_category}."
        elif cat_name == "Χωματουργικό":
            text = f"Ένα καινούριο και αμεταχείριστό χωματουργικό μηχάνημα KUBOTA τύπου {model_key} ({info_text})."
        elif cat_name == "Μανέζ Λοζάνο":
            text = f"Ψεκαστικό μηχάνημα Manez Lozano τύπου {model_key} ({info_text})."
        elif cat_name == "Κοπροδιανομείς ID DAVID":
            text = f"Κοπροδιανομέας ID DAVID τύπου {model_key} ({info_text})."
        else:
            text = f"Μηχάνημα {model_key} ({info_text})."
        if has_front_linkage:
            text += f" {get_front_linkage_text(company_gr, is_en=False)}"
        if include_extras_block:
            text += f"\n{get_includes_block_text(is_cab_model(model_key, item_data), is_en=False)}"
        if style_key == "petropoulos":
            text = apply_petropoulos_numbering(text, is_en=False)

    return text

optional_equipment_translations = {
    "Υδραυλική τιράντα": "Hydraulic top link",
    "Υδραυλικό ραντάρ": "Hydraulic radar",
    "Αντίβαρα στους πίσω τροχούς": "Rear wheel ballast weights",
    "Εμπρόσθια ανάρτηση": "Front linkage",
    "Εμπρόσθια Υδραυλικά": "Front linkage",
    "Αεροκάθισμα με ανάρτηση": "Air suspension seat",
    "Αεροκάθισμα": "Air suspension seat",
    "Επιπλέον υδραυλικές παροχές διπλής ενέργειας": "Additional double-acting hydraulic valves",
    "Φίλτρα ενεργού άνθρακα καμπίνας": "Activated charcoal cabin filters",
    "Ζεύγος τροχών": "Pair of wheels"
}

def translate_optional_equipment(text, is_en):
    if not is_en:
        return text
    lines = text.split('\n')
    translated_lines = []
    for line in lines:
        clean_line = line.strip()
        if clean_line in optional_equipment_translations:
            translated_lines.append(optional_equipment_translations[clean_line])
        else:
            translated_lines.append(clean_line)
    return '\n'.join(translated_lines)

def translate_info(text, is_en):
    if not is_en:
        return text
    translations_map = {
        "Υδροστατικό κιβώτιο ταχυτήτων, Καμπίνα": "Hydrostatic transmission, Cabin",
        "Υδροστατικό κιβώτιο ταχυτήτων, ROPS": "Hydrostatic transmission, ROPS",
        "Μικροί Εκσκαφείς": "Mini Excavators",
        "Εκσκαφείς Μεσαίας Κατηγορίας": "Mid-Size Excavators",
        "Παρελκόμενα & Αξεσουάρ": "Accessories & Options",
        "Καταστροφείς Astras": "Astras Mulchers",
    }
    for gr_term, en_term in translations_map.items():
        text = text.replace(gr_term, en_term)
    return text

def register_fonts():
    registered = pdfmetrics.getRegisteredFontNames()
    if 'WinTimes' not in registered:
        for f, fb in [("times.ttf", "timesbd.ttf"), ("TIMES.TTF", "TIMESBD.TTF"), ("Times.ttf", "Timesbd.ttf")]:
            if os.path.exists(f) and os.path.exists(fb):
                pdfmetrics.registerFont(TTFont('WinTimes', f))
                pdfmetrics.registerFont(TTFont('WinTimes-Bold', fb))
                break
        else:
            if os.path.exists("C:/Windows/Fonts/times.ttf"):
                pdfmetrics.registerFont(TTFont('WinTimes', 'C:/Windows/Fonts/times.ttf'))
                pdfmetrics.registerFont(TTFont('WinTimes-Bold', 'C:/Windows/Fonts/timesbd.ttf'))

    if 'WinArial' not in registered:
        for f, fb in [("arial.ttf", "arialbd.ttf"), ("ARIAL.TTF", "ARIALBD.TTF"), ("Arial.ttf", "Arialbd.ttf")]:
            if os.path.exists(f) and os.path.exists(fb):
                pdfmetrics.registerFont(TTFont('WinArial', f))
                pdfmetrics.registerFont(TTFont('WinArial-Bold', fb))
                break
        else:
            if os.path.exists("C:/Windows/Fonts/arial.ttf"):
                pdfmetrics.registerFont(TTFont('WinArial', 'C:/Windows/Fonts/arial.ttf'))
                pdfmetrics.registerFont(TTFont('WinArial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))

    if 'WinVerdana' not in registered:
        for f, fb in [("verdana.ttf", "verdanab.ttf"), ("VERDANA.TTF", "VERDANAB.TTF"), ("Verdana.ttf", "Verdanab.ttf")]:
            if os.path.exists(f) and os.path.exists(fb):
                pdfmetrics.registerFont(TTFont('WinVerdana', f))
                pdfmetrics.registerFont(TTFont('WinVerdana-Bold', fb))
                break
        else:
            if os.path.exists("C:/Windows/Fonts/verdana.ttf"):
                pdfmetrics.registerFont(TTFont('WinVerdana', 'C:/Windows/Fonts/verdana.ttf'))
                pdfmetrics.registerFont(TTFont('WinVerdana-Bold', 'C:/Windows/Fonts/verdanab.ttf'))

def get_company_fonts(company):
    register_fonts()
    registered = pdfmetrics.getRegisteredFontNames()
    if company in ["Πετρόπουλος", "Petropoulos", "Γεωργούλης Ιωάννης"]:
        reg = 'WinTimes' if 'WinTimes' in registered else 'WinArial'
        bld = 'WinTimes-Bold' if 'WinTimes-Bold' in registered else 'WinArial-Bold'
    elif company in ["Φίλης", "Filis", "Τσιόγκα Αικατερίνη"]:
        reg = 'WinArial' if 'WinArial' in registered else 'WinTimes'
        bld = 'WinArial-Bold' if 'WinArial-Bold' in registered else 'WinTimes-Bold'
    else:
        reg = 'WinVerdana' if 'WinVerdana' in registered else ('WinArial' if 'WinArial' in registered else 'WinTimes')
        bld = 'WinVerdana-Bold' if 'WinVerdana-Bold' in registered else ('WinArial-Bold' if 'WinArial-Bold' in registered else 'WinTimes-Bold')
    return reg, bld

if "cart" not in st.session_state:
    st.session_state.cart = []

# ==============================================================================
# ΓΕΝΝΗΤΡΙΑ PDF ΜΕ ΞΕΧΩΡΙΣΤΟ OUTLINE / LAYOUT ΑΝΑ ΕΤΑΙΡΕΙΑ & ΣΥΝΕΡΓΑΤΗ
# ==============================================================================
def generate_pdf_bytes(client_data, seller_data, cart_items, region, company, is_english, offer_date, partner_assets=None, petropoulos_stamp_path=None):
    pdf_filename = "temp_profora.pdf"
    font_reg, font_bld = get_company_fonts(company)
    partner_assets = partner_assets or {}

    c = canvas.Canvas(pdf_filename, pagesize=letter)
    width, height = letter

    page_num = 1
    is_thessaloniki = (region == "Θεσσαλονίκη")
    p_cfg = PARTNER_ASSETS_CONFIG.get(company, {})
    p_logo = partner_assets.get("logo")
    p_sig = partner_assets.get("sig")
    company_afm = seller_data.get("afm", "") or ATHENS_COMPANY_PRESETS.get(company, {}).get("seller_afm", "")

    def draw_company_divider(x1, y_pos, x2):
        c.saveState()
        if is_thessaloniki and p_cfg:
            r, g, b = p_cfg["color_rgb"]
            c.setStrokeColorRGB(r, g, b)
            if p_cfg["outline_style"] == "left_bar":
                c.setLineWidth(1.4)
                c.line(x1, y_pos, x2, y_pos)
            elif p_cfg["outline_style"] == "dashed_box":
                c.setLineWidth(1.0)
                c.setDash(4, 3)
                c.line(x1, y_pos, x2, y_pos)
            else:
                c.setLineWidth(1.1)
                c.line(x1, y_pos + 1.5, x2, y_pos + 1.5)
                ar, ag, ab = p_cfg["accent_rgb"]
                c.setStrokeColorRGB(ar, ag, ab)
                c.setLineWidth(0.6)
                c.line(x1, y_pos - 1.5, x2, y_pos - 1.5)
        else:
            if company == "Φίλης":
                c.setStrokeColorRGB(0.08, 0.24, 0.48)
                c.setLineWidth(1.3)
                c.line(x1, y_pos, x2, y_pos)
            elif company == "Σούρτζης":
                c.setStrokeColorRGB(0.80, 0.15, 0.05)
                c.setLineWidth(0.9)
                c.line(x1, y_pos, x2, y_pos)
            else:
                c.setStrokeColorRGB(0.35, 0.42, 0.52)
                c.setLineWidth(0.75)
                c.line(x1, y_pos, x2, y_pos)
        c.restoreState()

    def draw_header_footer():
        nonlocal page_num

        if page_num == 1:
            if is_thessaloniki and p_cfg:
                r, g, b = p_cfg["color_rgb"]
                logo_pos = p_cfg.get("logo_pos", "top_left")
                formatted_date_str = offer_date.strftime("%d/%m/%Y")

                if logo_pos == "top_left":
                    if p_logo and os.path.exists(p_logo):
                        c.drawImage(p_logo, 50, height - 74, width=215, height=46, preserveAspectRatio=True, mask='auto')
                    else:
                        c.setFont(font_bld, 11)
                        c.setFillColorRGB(r, g, b)
                        c.drawString(50, height - 48, company.upper())
                        c.setFillColorRGB(0, 0, 0)

                    c.setFont(font_reg, 8.5)
                    c.drawRightString(width - 50, height - 38, f"{'Ημερομηνία' if not is_english else 'Date'}: {formatted_date_str}")
                    if seller_data['phone']:
                        c.drawRightString(width - 50, height - 50, f"{'Τηλ' if not is_english else 'Tel'}: {seller_data['phone']}")
                    if seller_data['email']:
                        c.drawRightString(width - 50, height - 62, f"Email: {seller_data['email']}")

                elif logo_pos == "top_center":
                    if p_logo and os.path.exists(p_logo):
                        banner_w = 240
                        banner_h = 48
                        c.drawImage(p_logo, (width - banner_w) / 2.0, height - 74, width=banner_w, height=banner_h, preserveAspectRatio=True, mask='auto')
                    else:
                        c.setFont(font_bld, 11)
                        c.setFillColorRGB(r, g, b)
                        c.drawCentredString(width / 2.0, height - 48, company.upper())
                        c.setFillColorRGB(0, 0, 0)

                    c.setFont(font_reg, 8)
                    c.drawRightString(width - 50, height - 79, f"{'Ημερομηνία' if not is_english else 'Date'}: {formatted_date_str}")

                else:
                    if p_logo and os.path.exists(p_logo):
                        banner_w = 245
                        banner_h = 46
                        c.drawImage(p_logo, width - 50 - banner_w, height - 74, width=banner_w, height=banner_h, preserveAspectRatio=True, mask='auto')
                    else:
                        c.setFont(font_bld, 11)
                        c.setFillColorRGB(r, g, b)
                        c.drawRightString(width - 50, height - 48, company.upper())
                        c.setFillColorRGB(0, 0, 0)

                    c.setFont(font_reg, 8.5)
                    c.drawString(50, height - 38, f"{'Ημερομηνία' if not is_english else 'Date'}: {formatted_date_str}")
                    if seller_data['phone']:
                        c.drawString(50, height - 50, f"{'Τηλ' if not is_english else 'Tel'}: {seller_data['phone']}")
                    if seller_data['email']:
                        c.drawString(50, height - 62, f"Email: {seller_data['email']}")

                draw_company_divider(50, height - 84, width - 50)

            elif company == "Πετρόπουλος":
                logo2_path = "PETROPOULOS_GROUP_Logo_Colour-1.jpg"
                if os.path.exists(logo2_path):
                    c.drawImage(logo2_path, 50, height - 60, width=120, height=35, preserveAspectRatio=True, mask='auto')

                logo1_path = "ΕΛΞΙΣ-03.png"
                if os.path.exists(logo1_path):
                    c.drawImage(logo1_path, width - 145, height - 70, width=95, height=45, preserveAspectRatio=True, mask='auto')

                c.setFont(font_reg, 9)
                c.drawRightString(width - 155, height - 30, f"Τηλ / Κινητό : {seller_data['phone']}")
                c.drawRightString(width - 155, height - 43, f"E-mail : {seller_data['email']}")
                formatted_date_str = offer_date.strftime("Αθήνα, %d %B %Y") if not is_english else offer_date.strftime("Athens, %B %d, %Y")
                c.drawRightString(width - 155, height - 56, formatted_date_str)

                draw_company_divider(50, height - 78, width - 50)

            elif company == "Φίλης":
                c.setFont(font_bld, 13)
                c.setFillColorRGB(0.08, 0.24, 0.48)
                c.drawString(50, height - 42, "ΦΙΛΗΣ - ΓΕΩΡΓΙΚΟΣ ΕΞΟΠΛΙΣΜΟΣ" if not is_english else "FILIS - AGRICULTURAL EQUIPMENT")
                c.setFillColorRGB(0, 0, 0)

                c.setFont(font_reg, 8.8)
                formatted_date_str = offer_date.strftime("%d/%m/%Y")
                c.drawRightString(width - 50, height - 32, f"{'Ημερομηνία' if not is_english else 'Date'}: {formatted_date_str}")
                if seller_data['phone']:
                    c.drawRightString(width - 50, height - 44, f"{'Τηλ' if not is_english else 'Tel'}: {seller_data['phone']}")
                if seller_data['email']:
                    c.drawRightString(width - 50, height - 56, f"Email: {seller_data['email']}")
                if company_afm:
                    c.drawRightString(width - 50, height - 68, f"{'ΑΦΜ' if not is_english else 'VAT'}: {company_afm}")

                draw_company_divider(50, height - 76, width - 50)

            else:  # Σούρτζης
                sourtzis_top_logo = None
                for candidate_top in [
                    "sourtzis banner.jpg", "sourtzis banner.jpeg", "sourtzis banner.png",
                    "sourtzis_banner.jpg", "sourtzis_banner.png",
                    "sourtzis_header.png", "sourtzis_header.jpg", "image_7335d5.png"
                ]:
                    if os.path.exists(candidate_top):
                        sourtzis_top_logo = candidate_top
                        break

                if sourtzis_top_logo:
                    c.drawImage(sourtzis_top_logo, 50, height - 72, width=width - 100, height=48, preserveAspectRatio=True, mask='auto')
                else:
                    c.setFont(font_bld, 12)
                    c.setFillColorRGB(0.8, 0.15, 0.05)
                    c.drawString(50, height - 42, "ΤΡΑΚΤΕΜΠΟΡΙΚΗ ΣΟΥΡΤΖΗΣ Μον. Ι.Κ.Ε." if not is_english else "TRACTEBORIKI SOURTZIS Single Member I.K.E.")
                    c.setFillColorRGB(0, 0, 0)

                formatted_date_str = offer_date.strftime("%d/%m/%Y")
                c.setFont(font_reg, 8)
                parts_top = [f"{'Ημερομηνία' if not is_english else 'Date'}: {formatted_date_str}"]
                if seller_data['phone']:
                    parts_top.append(f"{'Τηλ' if not is_english else 'Tel'}: {seller_data['phone']}")
                if seller_data['email']:
                    parts_top.append(f"Email: {seller_data['email']}")
                if company_afm:
                    parts_top.append(f"{'ΑΦΜ' if not is_english else 'VAT'}: {company_afm}")
                c.drawRightString(width - 50, height - 83, "   |   ".join(parts_top))

                draw_company_divider(50, height - 88, width - 50)
        else:
            draw_company_divider(50, height - 40, width - 50)

        if company == "Σούρτζης":
            sourtzis_sig_logo = None
            for candidate_sig in [
                "sourtzis ypografh.jpg", "sourtzis ypografh.jpeg", "sourtzis ypografh.png",
                "sourtzis_ypografh.jpg", "sourtzis_ypografh.png",
                "sourtzis_signature.jpg", "sourtzis_signature.png"
            ]:
                if os.path.exists(candidate_sig):
                    sourtzis_sig_logo = candidate_sig
                    break

            draw_company_divider(50, 82, width - 50)

            if sourtzis_sig_logo:
                c.drawImage(sourtzis_sig_logo, 50, 22, width=210, height=55, preserveAspectRatio=True, mask='auto')
            else:
                c.setFont(font_reg, 7)
                c.drawString(50, 32, f"ΤΡΑΚΤΕΜΠΟΡΙΚΗ ΣΟΥΡΤΖΗΣ ΜΟΝ ΙΚΕ — ΑΦΜ: {company_afm or '999352130'} — ΑΝΤΙΠΡΟΣΩΠΟΙ: KUBOTA")

            c.setFont(font_reg, 7)
            c.drawRightString(width - 50, 32, f"Σελίδα {page_num}" if not is_english else f"Page {page_num}")
        else:
            draw_company_divider(50, 45, width - 50)
            c.setFont(font_reg, 7)

            if is_thessaloniki and p_cfg:
                footer_txt = p_cfg["footer_en"] if is_english else p_cfg["footer_gr"]
                c.drawString(50, 32, footer_txt)
            elif company == "Πετρόπουλος":
                c.drawString(50, 32, "Πέτρος Πετρόπουλος ΑΕΒΕ   |   Ιερά Οδός 96-104, 10447 Αθήνα   |   Τηλ: 2103499200   |   ΑΦΜ: 094043269")
            elif company == "Φίλης":
                afm_txt = f" | ΑΦΜ: {company_afm}" if company_afm else ""
                c.drawString(50, 32, (f"Φίλης Βασίλειος — Εμπορία Αγροτικού Εξοπλισμού{afm_txt}" if not is_english else f"Vasileios Filis — Agricultural Equipment{afm_txt}"))

            c.drawRightString(width - 50, 32, f"Σελίδα {page_num}" if not is_english else f"Page {page_num}")

    draw_header_footer()

    if is_thessaloniki and p_cfg:
        r, g, b = p_cfg["color_rgb"]
        ar, ag, ab = p_cfg["accent_rgb"]
        style_mode = p_cfg["outline_style"]

        if style_mode == "left_bar":
            c.saveState()
            c.setFillColorRGB(r, g, b)
            c.rect(50, height - 154, 5, 56, stroke=0, fill=1)
            c.setStrokeColorRGB(ar, ag, ab)
            c.setLineWidth(0.9)
            c.rect(55, height - 154, width - 105, 56, stroke=1, fill=0)
            c.restoreState()
        elif style_mode == "dashed_box":
            c.saveState()
            c.setFillColorRGB(0.99, 0.96, 0.93)
            c.rect(50, height - 154, width - 100, 56, stroke=0, fill=1)
            c.setStrokeColorRGB(r, g, b)
            c.setLineWidth(0.9)
            c.setDash(5, 3)
            c.rect(50, height - 154, width - 100, 56, stroke=1, fill=0)
            c.restoreState()
        else:
            c.saveState()
            c.setFillColorRGB(0.96, 0.94, 0.99)
            c.rect(50, height - 154, width - 100, 56, stroke=0, fill=1)
            c.setStrokeColorRGB(r, g, b)
            c.setLineWidth(1.1)
            c.line(50, height - 98, width - 50, height - 98)
            c.line(50, height - 154, width - 50, height - 154)
            c.restoreState()

        c.setFont(font_bld, 9.5)
        c.drawString(62, height - 110, "ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ" if not is_english else "CLIENT DETAILS")
        c.setFont(font_reg, 8.8)
        c.drawString(62, height - 124, f"{'Πελάτης' if not is_english else 'Client'}: {client_data['name'].upper()}")
        c.drawString(62, height - 137, f"{'Διεύθυνση' if not is_english else 'Address'}: {client_data['address'].upper()}")
        c.drawString(320, height - 124, f"{'ΑΦΜ' if not is_english else 'VAT'}: {client_data['afm']}")
        c.drawString(320, height - 137, f"{'Τηλ' if not is_english else 'Tel'}: {client_data['phone_client']} | {'Επ.' if not is_english else 'Prof.'}: {client_data['profession'].upper()}")

        y = height - 172
        c.saveState()
        c.setFont(font_bld, 11.5)
        c.setFillColorRGB(r, g, b)
        c.drawString(50, y, "ΠΡΟΤΑΣΗ ΕΞΟΠΛΙΣΜΟΥ" if not is_english else "EQUIPMENT PROPOSAL")
        c.restoreState()
        y -= 17
        c.setFont(font_reg, 9)
        c.drawString(50, y, f"Αξιότιμε/η κ. {client_data['name']}," if not is_english else f"Dear {client_data['name']},")
        y -= 13
        c.drawString(50, y, "Παρακάτω σας παρουσιάζουμε την πρόταση εξοπλισμού:" if not is_english else "Below is our equipment proposal:")
        y -= 16

    elif company == "Σούρτζης":
        c.setFont(font_bld, 10)
        c.drawString(50, height - 104, "ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ" if not is_english else "CLIENT DETAILS")
        c.setFont(font_reg, 9)
        c.drawString(50, height - 120, f"Πελάτης: {client_data['name'].upper()}" if not is_english else f"Client: {client_data['name'].upper()}")
        c.drawString(50, height - 134, f"Διεύθυνση: {client_data['address'].upper()}" if not is_english else f"Address: {client_data['address'].upper()}")
        c.drawString(310, height - 120, f"ΑΦΜ: {client_data['afm']}" if not is_english else f"VAT: {client_data['afm']}")
        c.drawString(310, height - 134, f"Τηλ: {client_data['phone_client']}  |  Επάγγελμα: {client_data['profession'].upper()}" if not is_english else f"Tel: {client_data['phone_client']}  |  Prof.: {client_data['profession'].upper()}")

        c.saveState()
        c.setStrokeColorRGB(0.80, 0.15, 0.05)
        c.setLineWidth(1)
        c.line(50, height - 144, width - 50, height - 144)
        c.restoreState()

        y = height - 162
        c.setFont(font_bld, 11)
        c.drawString(50, y, "ΠΡΟΣΦΟΡΑ ΜΗΧΑΝΗΜΑΤΟΣ" if not is_english else "EQUIPMENT QUOTATION")
        y -= 18
        c.setFont(font_reg, 9)
        c.drawString(50, y, f"Αξιότιμε/η κ. {client_data['name']}," if not is_english else f"Dear {client_data['name']},")
        y -= 14
        c.drawString(50, y, "Σας ευχαριστούμε για το ενδιαφέρον σας και σας υποβάλλουμε την προσφορά μας:" if not is_english else "Thank you for your interest. Please find our offer below:")
        y -= 16

    elif company == "Φίλης":
        c.saveState()
        c.setFillColorRGB(0.95, 0.97, 1.0)
        c.rect(50, height - 148, width - 100, 56, stroke=0, fill=1)
        c.setStrokeColorRGB(0.08, 0.24, 0.48)
        c.setLineWidth(1)
        c.rect(50, height - 148, width - 100, 56, stroke=1, fill=0)
        c.restoreState()

        c.setFont(font_bld, 9.5)
        c.drawString(60, height - 104, "ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ" if not is_english else "CLIENT DETAILS")
        c.setFont(font_reg, 8.8)
        c.drawString(60, height - 118, f"{'Πελάτης' if not is_english else 'Client'}: {client_data['name'].upper()}")
        c.drawString(60, height - 131, f"{'Διεύθυνση' if not is_english else 'Address'}: {client_data['address'].upper()}")
        c.drawString(320, height - 118, f"{'ΑΦΜ' if not is_english else 'VAT'}: {client_data['afm']}")
        c.drawString(320, height - 131, f"{'Τηλ' if not is_english else 'Tel'}: {client_data['phone_client']} | {'Επ.' if not is_english else 'Prof.'}: {client_data['profession'].upper()}")

        y = height - 166
        c.setFont(font_bld, 11.5)
        c.drawString(50, y, "ΟΙΚΟΝΟΜΙΚΗ ΠΡΟΣΦΟΡΑ" if not is_english else "COMMERCIAL OFFER")
        y -= 17
        c.setFont(font_reg, 9)
        c.drawString(50, y, f"Αξιότιμε/η κ. {client_data['name']}," if not is_english else f"Dear {client_data['name']},")
        y -= 13
        c.drawString(50, y, "Παρακάτω ακολουθεί η αναλυτική προσφορά μας:" if not is_english else "Please find our detailed offer below:")
        y -= 16

    else:  # Πετρόπουλος
        c.setFont(font_reg, 9)
        c.drawString(50, height - 100, f"ΠΡΟΣ: {client_data['name'].upper()}" if not is_english else f"TO: {client_data['name'].upper()}")
        c.drawString(50, height - 114, f"ΔΙΕΥΘΥΝΣΗ: {client_data['address'].upper()}" if not is_english else f"ADDRESS: {client_data['address'].upper()}")
        c.drawString(50, height - 128, f"Α.Φ.Μ.: {client_data['afm']}" if not is_english else f"VAT No.: {client_data['afm']}")
        c.drawString(300, height - 114, f"ΤΗΛΕΦΩΝΟ: {client_data['phone_client']}" if not is_english else f"PHONE: {client_data['phone_client']}")
        c.drawString(300, height - 128, f"ΕΠΑΓΓΕΛΜΑ: {client_data['profession'].upper()}" if not is_english else f"PROFESSION: {client_data['profession'].upper()}")

        y = height - 150
        c.setFont(font_bld, 12)
        c.drawString(50, y, "ΠΡΟΣΦΟΡΑ" if not is_english else "OFFER")
        y -= 18
        c.setFont(font_reg, 9)
        c.drawString(50, y, f"Αξιότιμε/η κύριε/κυρία {client_data['name']}," if not is_english else f"Dear {client_data['name']},")
        y -= 14
        c.drawString(50, y, "Σε συνέχεια της επικοινωνίας μας, σας υποβάλλουμε την παρακάτω προσφορά:" if not is_english else "Following our communication, we submit the following offer:")
        y -= 16

    bottom_limit = 92 if company == "Σούρτζης" else 56

    style_desc = ParagraphStyle(
        name="DescStyle",
        fontName=font_reg,
        fontSize=9,
        leading=12,
        alignment=TA_LEFT
    )

    style_opt = ParagraphStyle(
        name="OptStyle",
        fontName=font_reg,
        fontSize=8.5,
        leading=11,
        alignment=TA_LEFT
    )

    total_net_value = 0.0

    for idx, item in enumerate(cart_items):
        m_key = item["model"]
        data = item["data"]
        qty = item["qty"]
        unit_price = item["unit_price"]
        custom_desc = item["custom_desc"]
        optional_eq = item["optional_eq"]
        opt_price = item["opt_price"]

        line_net = (unit_price + opt_price) * qty
        total_net_value += line_net

        needed_h = 44
        if custom_desc:
            p_temp = Paragraph(custom_desc.replace("\n", "<br/>"), style_desc)
            _, h_desc = p_temp.wrap(width - 100, height)
            needed_h += h_desc + 10

        if optional_eq:
            opt_title_txt = ("<b>Προαιρετικός εξοπλισμός:</b><br/>" if not is_english else "<b>Optional equipment:</b><br/>") + optional_eq.replace("\n", "<br/>")
            p_opt_temp = Paragraph(opt_title_txt, style_opt)
            _, h_opt = p_opt_temp.wrap(width - 110, height)
            needed_h += h_opt + 14

        if y - needed_h < bottom_limit:
            c.showPage()
            page_num += 1
            draw_header_footer()
            y = height - 56

        if is_thessaloniki and p_cfg:
            r, g, b = p_cfg["color_rgb"]
            c.saveState()
            c.setFillColorRGB(r, g, b)
            c.rect(50, y - 13, width - 100, 17, stroke=0, fill=1)
            c.setFillColorRGB(1, 1, 1)
            c.setFont(font_bld, 9)
            title_line = f"{idx + 1}. {data['cat']} — {m_key}  |  {'Ποσότητα' if not is_english else 'Qty'}: {qty}  |  {'Τιμή Μον.' if not is_english else 'Unit Price'}: {unit_price:,.2f} €"
            c.drawString(56, y - 8, title_line)
            c.restoreState()
            y -= 22
        elif company == "Σούρτζης":
            c.saveState()
            c.setFillColorRGB(0.98, 0.94, 0.93)
            c.rect(50, y - 13, width - 100, 17, stroke=0, fill=1)
            c.setStrokeColorRGB(0.80, 0.15, 0.05)
            c.setLineWidth(0.7)
            c.rect(50, y - 13, width - 100, 17, stroke=1, fill=0)
            c.setFillColorRGB(0.65, 0.10, 0.03)
            c.setFont(font_bld, 9)
            title_line = f"{idx + 1}. {data['cat']} — {m_key}  |  {'Ποσότητα' if not is_english else 'Qty'}: {qty}  |  {'Τιμή Μον.' if not is_english else 'Unit Price'}: {unit_price:,.2f} €"
            c.drawString(56, y - 8, title_line)
            c.restoreState()
            y -= 22
        elif company == "Φίλης":
            c.saveState()
            c.setFillColorRGB(0.91, 0.94, 0.98)
            c.rect(50, y - 13, width - 100, 17, stroke=0, fill=1)
            c.setFillColorRGB(0.08, 0.24, 0.48)
            c.setFont(font_bld, 9)
            title_line = f"{idx + 1}. {data['cat']} — {m_key}  |  {'Ποσότητα' if not is_english else 'Qty'}: {qty}  |  {'Τιμή Μον.' if not is_english else 'Unit Price'}: {unit_price:,.2f} €"
            c.drawString(56, y - 8, title_line)
            c.restoreState()
            y -= 22
        else:
            c.setFont(font_bld, 9.5)
            title_line = f"{idx + 1}. {data['cat']} — {m_key}  |  {'Ποσότητα' if not is_english else 'Qty'}: {qty}  |  {'Τιμή Μον.' if not is_english else 'Unit Price'}: {unit_price:,.2f} €"
            c.drawString(50, y, title_line)
            y -= 14

        if custom_desc:
            p = Paragraph(custom_desc.replace("\n", "<br/>"), style_desc)
            w_p, h_p = p.wrap(width - 100, height)
            if y - h_p < bottom_limit:
                c.showPage()
                page_num += 1
                draw_header_footer()
                y = height - 56
            p.drawOn(c, 50, y - h_p)
            y -= (h_p + 6)

        if optional_eq:
            opt_title_txt = ("<b>Προαιρετικός εξοπλισμός:</b><br/>" if not is_english else "<b>Optional equipment:</b><br/>") + optional_eq.replace("\n", "<br/>")
            p_opt = Paragraph(opt_title_txt, style_opt)
            w_o, h_o = p_opt.wrap(width - 110, height)
            if y - h_o - 8 < bottom_limit:
                c.showPage()
                page_num += 1
                draw_header_footer()
                y = height - 56
            p_opt.drawOn(c, 56, y - h_o)
            y -= (h_o + 4)

            if opt_price > 0:
                c.setFont(font_bld, 8.5)
                opt_cost_txt = (
                    f"Κόστος προαιρετικού εξοπλισμού: {opt_price:,.2f} €"
                    if not is_english else
                    f"Optional equipment cost: {opt_price:,.2f} €"
                )
                c.drawString(56, y - 10, opt_cost_txt)
                y -= 14

        c.setFont(font_bld, 9)
        sub_txt = (
            f"Σύνολο γραμμής (καθαρή αξία): {line_net:,.2f} €"
            if not is_english else
            f"Line total (net amount): {line_net:,.2f} €"
        )
        c.drawRightString(width - 50, y - 10, sub_txt)
        y -= 22
        draw_company_divider(50, y + 6, width - 50)
        y -= 8

    vat_rate = 0.24
    vat_amount = total_net_value * vat_rate
    total_gross_value = total_net_value + vat_amount

    summary_needed = 115
    if y - summary_needed < bottom_limit:
        c.showPage()
        page_num += 1
        draw_header_footer()
        y = height - 56

    y -= 6
    c.setFont(font_bld, 9.5)
    if not is_english:
        c.drawRightString(width - 50, y, f"Καθαρή Αξία: {total_net_value:,.2f} €")
        y -= 14
        c.drawRightString(width - 50, y, f"Φ.Π.Α. (24%): {vat_amount:,.2f} €")
        y -= 15
        c.setFont(font_bld, 10.5)
        c.drawRightString(width - 50, y, f"Συνολική Αξία (με Φ.Π.Α.): {total_gross_value:,.2f} €")
    else:
        c.drawRightString(width - 50, y, f"Net Amount: {total_net_value:,.2f} €")
        y -= 14
        c.drawRightString(width - 50, y, f"VAT (24%): {vat_amount:,.2f} €")
        y -= 15
        c.setFont(font_bld, 10.5)
        c.drawRightString(width - 50, y, f"Total Amount (incl. VAT): {total_gross_value:,.2f} €")

    y -= 24

    c.setFont(font_reg, 8.5)
    terms_lines = (
        [
            "Όροι Προσφοράς:",
            "- Ισχύς προσφοράς: 15 ημέρες.",
            "- Οι αναγραφόμενες τιμές δεν περιλαμβάνουν Φ.Π.Α. (εκτός όπου αναφέρεται το τελικό σύνολο με Φ.Π.Α.).",
            "- Χρόνος παράδοσης: κατόπιν συνεννόησης / διαθεσιμότητας."
        ]
        if not is_english else
        [
            "Offer Terms:",
            "- Offer validity: 15 days.",
            "- Prices exclude VAT (except where total including VAT is explicitly stated).",
            "- Delivery time: upon arrangement / stock availability."
        ]
    )

    for t_line in terms_lines:
        if y - 12 < bottom_limit:
            c.showPage()
            page_num += 1
            draw_header_footer()
            y = height - 56
        c.drawString(50, y, t_line)
        y -= 12

    y -= 14
    if y - 55 < bottom_limit:
        c.showPage()
        page_num += 1
        draw_header_footer()
        y = height - 56

    c.setFont(font_reg, 9)
    c.drawString(50, y, "Με εκτίμηση," if not is_english else "Sincerely,")
    y -= 14

    if seller_data.get("name"):
        c.setFont(font_bld, 9)
        c.drawString(50, y, seller_data["name"])
        y -= 13
    if seller_data.get("title"):
        c.setFont(font_reg, 8.5)
        c.drawString(50, y, seller_data["title"])
        y -= 13

    if is_thessaloniki and p_sig and os.path.exists(p_sig):
        c.drawImage(p_sig, 50, max(bottom_limit, y - 42), width=110, height=38, preserveAspectRatio=True, mask='auto')
    elif company == "Πετρόπουλος" and petropoulos_stamp_path and os.path.exists(petropoulos_stamp_path):
        c.drawImage(petropoulos_stamp_path, 50, max(bottom_limit, y - 42), width=110, height=38, preserveAspectRatio=True, mask='auto')

    c.save()

    with open(pdf_filename, "rb") as f:
        pdf_bytes = f.read()

    return pdf_bytes

# ==============================================================================
# UI ΕΦΑΡΜΟΓΗΣ STREAMLIT
# ==============================================================================
st.title("🚜 Σύστημα Δημιουργίας Προσφορών" if not is_english else "🚜 Quotation Generator System")

st.header("1. Περιοχή & Εταιρεία / Συνεργάτης" if not is_english else "1. Region & Company / Partner")
col_r1, col_r2 = st.columns(2)
with col_r1:
    region_choice = st.selectbox(
        "Περιοχή" if not is_english else "Region",
        ["Αθήνα", "Θεσσαλονίκη"]
    )
with col_r2:
    if region_choice == "Αθήνα":
        company_choice = st.selectbox(
            "Εταιρεία" if not is_english else "Company",
            ATHENS_COMPANIES
        )
    else:
        company_choice = st.selectbox(
            "Συνεργάτης" if not is_english else "Partner",
            THESSALONIKI_PARTNERS
        )

base_offer_date = st.date_input(
    "Ημερομηνία Προσφοράς (Βασική / Πετρόπουλος)" if not is_english else "Offer Date (Base / Petropoulos)",
    value=datetime.today().date()
)
effective_offer_date = get_company_offer_date(base_offer_date, region_choice, company_choice)
if region_choice == "Αθήνα" and company_choice != "Πετρόπουλος":
    offset_val = ATHENS_COMPANY_PRESETS.get(company_choice, {}).get("day_offset", 0)
    st.caption(
        f"Ημερομηνία προσφοράς για **{company_choice}**: **{effective_offer_date.strftime('%d/%m/%Y')}** "
        f"({offset_val:+d} ημέρες σε σχέση με Πετρόπουλο)"
    )

partner_assets_selected = {}
petropoulos_stamp_selected = None

if region_choice == "Θεσσαλονίκη":
    p_cfg_ui = PARTNER_ASSETS_CONFIG.get(company_choice, {})
    with st.expander("Λογότυπο & Υπογραφή Συνεργάτη" if not is_english else "Partner Logo & Signature", expanded=False):
        c_up1, c_up2 = st.columns(2)
        with c_up1:
            up_logo = st.file_uploader("Ανέβασμα Λογοτύπου" if not is_english else "Upload Logo", type=["png", "jpg", "jpeg"], key=f"logo_{company_choice}")
        with c_up2:
            up_sig = st.file_uploader("Ανέβασμα Υπογραφής" if not is_english else "Upload Signature", type=["png", "jpg", "jpeg"], key=f"sig_{company_choice}")
        partner_assets_selected["logo"] = resolve_partner_asset(up_logo, p_cfg_ui.get("logo_candidates", []))
        partner_assets_selected["sig"] = resolve_partner_asset(up_sig, p_cfg_ui.get("sig_candidates", []))

# --- ΣΤΟΙΧΕΙΑ ΠΩΛΗΤΗ ---
st.subheader("Στοιχεία Πωλητή" if not is_english else "Seller Details")
athens_preset = ATHENS_COMPANY_PRESETS.get(company_choice, {}) if region_choice == "Αθήνα" else {}

default_seller_email = athens_preset.get("seller_email", "")
default_seller_name = athens_preset.get("seller_name", "")
default_seller_title = athens_preset.get("seller_title", "")
default_seller_phone = athens_preset.get("seller_phone", "")
default_seller_afm = athens_preset.get("seller_afm", "")

if region_choice == "Αθήνα" and company_choice == "Πετρόπουλος":
    petro_emails = list(PETROPOULOS_SELLERS_BY_EMAIL.keys())
    selected_petro_email = st.selectbox(
        "Email Πωλητή Πετρόπουλου",
        options=[""] + petro_emails + ["Άλλο email..."],
        index=0
    )
    if selected_petro_email == "Άλλο email...":
        seller_email = st.text_input("Εισαγωγή Email Πωλητή", value="")
    else:
        seller_email = selected_petro_email

    if seller_email in PETROPOULOS_SELLERS_BY_EMAIL:
        s_info = PETROPOULOS_SELLERS_BY_EMAIL[seller_email]
        default_seller_name = s_info.get("name", "")
        default_seller_title = s_info.get("title", "")
        default_seller_phone = s_info.get("phone", "")

    up_petro_stamp = st.file_uploader(
        "Σφραγίδα / Υπογραφή Πωλητή Πετρόπουλου (προαιρετικό)",
        type=["png", "jpg", "jpeg"],
        key="petro_stamp_upload"
    )
    petropoulos_stamp_selected = resolve_petropoulos_seller_stamp(seller_email, up_petro_stamp)
else:
    seller_email = st.text_input("Email", value=default_seller_email, key=f"s_email_{region_choice}_{company_choice}")

c_s1, c_s2, c_s3 = st.columns(3)
with c_s1:
    seller_name = st.text_input("Ονοματεπώνυμο Πωλητή" if not is_english else "Seller Name", value=default_seller_name, key=f"s_name_{region_choice}_{company_choice}")
with c_s2:
    seller_title = st.text_input("Ιδιότητα / Τίτλος" if not is_english else "Title", value=default_seller_title, key=f"s_title_{region_choice}_{company_choice}")
with c_s3:
    seller_phone = st.text_input("Τηλέφωνο Πωλητή" if not is_english else "Seller Phone", value=default_seller_phone, key=f"s_phone_{region_choice}_{company_choice}")

seller_afm = st.text_input("ΑΦΜ Εταιρείας (αν απαιτείται)" if not is_english else "Company VAT", value=default_seller_afm, key=f"s_afm_{region_choice}_{company_choice}")

seller_data = {
    "name": seller_name,
    "title": seller_title,
    "email": seller_email,
    "phone": seller_phone,
    "afm": seller_afm,
}

# --- ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ ---
st.header("2. Στοιχεία Πελάτη" if not is_english else "2. Client Details")
c_c1, c_c2 = st.columns(2)
with c_c1:
    client_name = st.text_input("Ονοματεπώνυμο / Επωνυμία Πελάτη" if not is_english else "Client Name")
    client_address = st.text_input("Διεύθυνση" if not is_english else "Address")
    client_afm = st.text_input("Α.Φ.Μ." if not is_english else "VAT Number")
with c_c2:
    client_phone = st.text_input("Τηλέφωνο Πελάτη" if not is_english else "Client Phone")
    client_profession = st.text_input("Επάγγελμα" if not is_english else "Profession")

client_data = {
    "name": client_name,
    "address": client_address,
    "afm": client_afm,
    "phone_client": client_phone,
    "profession": client_profession,
}

# --- ΕΠΙΛΟΓΗ ΜΗΧΑΝΗΜΑΤΟΣ & ΠΡΟΣΘΗΚΗ ΣΤΗ ΛΙΣΤΑ ---
st.header("3. Επιλογή Μηχανήματος / Εξοπλισμού" if not is_english else "3. Select Machine / Equipment")

categories = sorted(list(set(v["cat"] for v in database.values())))
selected_cat = st.selectbox("Κατηγορία" if not is_english else "Category", categories)

filtered_models = [k for k, v in database.items() if v["cat"] == selected_cat]
selected_model = st.selectbox("Μοντέλο / Κωδικός" if not is_english else "Model / Code", filtered_models)

item_info = database[selected_model]
st.info(f"**{item_info.get('series', '')}** — {translate_info(item_info.get('info', ''), is_english)} | **Τιμή καταλόγου:** {item_info['price']:,.2f} €")

col_opt_flags1, col_opt_flags2 = st.columns(2)
with col_opt_flags1:
    add_front_linkage = st.checkbox("Προσθήκη αναφοράς εμπρόσθιας ανάρτησης" if not is_english else "Add front linkage note", value=False)
with col_opt_flags2:
    add_extras_block = st.checkbox("Προσθήκη λίστας βασικού εξοπλισμού" if not is_english else "Add included equipment list", value=False)

auto_desc_text = generate_auto_description(
    selected_model,
    item_info,
    company_gr=company_choice,
    has_front_linkage=add_front_linkage,
    include_extras_block=add_extras_block,
    is_en=is_english,
    region_gr=region_choice
)

custom_desc_input = st.text_area(
    "Περιγραφή Μηχανήματος (μπορείτε να την επεξεργαστείτε)" if not is_english else "Machine Description (editable)",
    value=auto_desc_text,
    height=150,
    key=f"desc_{selected_model}_{company_choice}_{region_choice}_{is_english}_{add_front_linkage}_{add_extras_block}"
)

# Διαθεσιμότητα επιλογής «Ζεύγος τροχών» ανάλογα με το μοντέλο ASTRAS
available_preset_keys = []
for preset_k in PRESET_OPTIONAL_EQUIPMENT.keys():
    if preset_k == "Ζεύγος τροχών" and item_info.get("cat") == "Καταστροφείς Astras":
        if not item_info.get("has_wheels_option", False):
            continue
    available_preset_keys.append(preset_k)

col_eq1, col_eq2, col_eq3 = st.columns([2, 2, 1])
with col_eq1:
    preset_choice = st.selectbox(
        "Έτοιμες Επιλογές Προαιρετικού Εξοπλισμού" if not is_english else "Optional Equipment Presets",
        available_preset_keys
    )
with col_eq2:
    default_opt_txt = ""
    if preset_choice != "Ελεύθερο κείμενο":
        raw_preset = PRESET_OPTIONAL_EQUIPMENT[preset_choice] or ""
        default_opt_txt = translate_optional_equipment(raw_preset, is_english)
    optional_eq_input = st.text_area(
        "Προαιρετικός Εξοπλισμός" if not is_english else "Optional Equipment",
        value=default_opt_txt,
        height=90,
        key=f"opt_eq_{selected_model}_{preset_choice}_{is_english}"
    )
with col_eq3:
    default_opt_price = 308.0 if (preset_choice == "Ζεύγος τροχών" or "Ζεύγος τροχών" in optional_eq_input or "Pair of wheels" in optional_eq_input) else 0.0
    opt_price_input = st.number_input(
        "Κόστος Προαιρετικού (€)" if not is_english else "Optional Cost (€)",
        min_value=0.0,
        value=default_opt_price,
        step=50.0,
        key=f"opt_price_{selected_model}_{preset_choice}"
    )

col_p1, col_p2, col_p3 = st.columns([1, 1, 1])
with col_p1:
    qty_input = st.number_input("Ποσότητα" if not is_english else "Quantity", min_value=1, value=1, step=1)
with col_p2:
    unit_price_input = st.number_input("Τιμή Μονάδας (€)" if not is_english else "Unit Price (€)", min_value=0.0, value=float(item_info["price"]), step=100.0)
with col_p3:
    st.write("")
    st.write("")
    if st.button("➕ Προσθήκη στην Προσφορά" if not is_english else "➕ Add to Offer", use_container_width=True):
        st.session_state.cart.append({
            "model": selected_model,
            "data": item_info,
            "qty": int(qty_input),
            "unit_price": float(unit_price_input),
            "custom_desc": custom_desc_input.strip(),
            "optional_eq": optional_eq_input.strip(),
            "opt_price": float(opt_price_input),
        })
        st.success(f"Προστέθηκε το {selected_model}" if not is_english else f"Added {selected_model}")

# --- ΛΙΣΤΑ ΕΠΙΛΕΓΜΕΝΩΝ ΕΙΔΩΝ ---
st.header("4. Επιλεγμένα Είδη Προσφοράς" if not is_english else "4. Selected Offer Items")

if not st.session_state.cart:
    st.warning("Δεν έχετε προσθέσει ακόμη κάποιο μηχάνημα στη λίστα." if not is_english else "No items added to the offer yet.")
else:
    for i, c_item in enumerate(st.session_state.cart):
        line_total = (c_item["unit_price"] + c_item["opt_price"]) * c_item["qty"]
        col_i1, col_i2 = st.columns([5, 1])
        with col_i1:
            st.markdown(
                f"**{i + 1}. {c_item['model']}** ({c_item['data']['cat']}) — "
                f"Ποσότητα: **{c_item['qty']}** | Τιμή μον.: **{c_item['unit_price']:,.2f} €** | "
                f"Προαιρετικά: **{c_item['opt_price']:,.2f} €** | Σύνολο: **{line_total:,.2f} €**"
            )
            if c_item["optional_eq"]:
                st.caption(f"Προαιρετικός εξοπλισμός: {c_item['optional_eq'].replace(chr(10), ', ')}")
        with col_i2:
            if st.button("🗑️", key=f"del_{i}", help="Αφαίρεση" if not is_english else "Remove"):
                st.session_state.cart.pop(i)
                st.rerun()

    if st.button("🧹 Καθαρισμός Λίστας" if not is_english else "🧹 Clear Cart"):
        st.session_state.cart = []
        st.rerun()

    st.divider()

    if st.button("📄 Δημιουργία PDF Προσφοράς" if not is_english else "📄 Generate Offer PDF", type="primary", use_container_width=True):
        pdf_bytes = generate_pdf_bytes(
            client_data=client_data,
            seller_data=seller_data,
            cart_items=st.session_state.cart,
            region=region_choice,
            company=company_choice,
            is_english=is_english,
            offer_date=effective_offer_date,
            partner_assets=partner_assets_selected,
            petropoulos_stamp_path=petropoulos_stamp_selected,
        )
        safe_client = re.sub(r"[^A-Za-z0-9α-ωΑ-Ω_-]", "_", (client_name or "Pelatis").strip())
        file_name_out = f"Prosfora_{company_choice}_{safe_client}_{effective_offer_date.strftime('%Y%m%d')}.pdf"
        st.download_button(
            label="⬇️ Λήψη PDF Προσφοράς" if not is_english else "⬇️ Download Offer PDF",
            data=pdf_bytes,
            file_name=file_name_out,
            mime="application/pdf",
            use_container_width=True
        )
        