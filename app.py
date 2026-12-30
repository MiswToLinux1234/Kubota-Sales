import os
import re
from datetime import datetime, timedelta
import streamlit as st
import io
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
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

PETROPOULOS_COMMON_AFM = "094043269"

# --- ΠΡΟΕΠΙΛΟΓΕΣ ΕΤΑΙΡΕΙΩΝ ΑΘΗΝΑΣ (ΣΤΟΙΧΕΙΑ ΠΩΛΗΤΗ, ΑΦΜ & ΗΜΕΡΟΜΗΝΙΑ ΣΕ ΣΧΕΣΗ ΜΕ ΠΕΤΡΟΠΟΥΛΟ) ---
ATHENS_COMPANY_PRESETS = {
    "Πετρόπουλος": {
        "seller_name": "",
        "seller_title": "",
        "seller_email": "",
        "seller_phone": "",
        "seller_afm": PETROPOULOS_COMMON_AFM,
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
        "seller_name": "Στάθης Σούρτζης",
        "seller_title": "",
        "seller_email": "stsourtzis@hotmail.com",
        "seller_phone": "22310 93045",
        "seller_afm": "999352130",
        "day_offset": -1,  # 1 ημέρα νωρίτερα από Πετρόπουλο
    },

}

# --- ΠΩΛΗΤΕΣ ΠΕΤΡΟΠΟΥΛΟΥ ΑΝΑ EMAIL ---
PETROPOULOS_SELLERS_BY_EMAIL = {
    "nikolaosp@petropoulos.com": {
        "name": "ΝΙΚΟΛΑΣ ΠΑΝΤΕΛΕΗΜΟΝΙΤΗΣ",
        "title": "ΔΙΕΥΘΥΝΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "6955187302",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "nikolaosp_sig.jpg", "nikolaosp_sig.png",
            "nikolaosp_stamp.png", "nikolaosp_stamp.jpg",
            "stamp_nikolaosp.png", "stamp_nikolaosp.jpg",
            "nikolaosp.png", "nikolaosp.jpg"
        ],
    },
    "nikitasb@petropoulos.com": {
        "name": "ΝΙΚΗΤΑΣ ΜΠΑΡΛΑΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "6947310772",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "nikitasb_sig.jpg", "nikitasb_sig.jpeg", "nikitasb_sig.png",
            "nikitasb_stamp.jpg", "nikitasb_stamp.png", "nikitasb.jpg", "nikitasb.png"
        ],
    },
    "georgex@petropoulos.com": {
        "name": "ΓΙΩΡΓΟΣ ΞΕΝΟΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "6949653238",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "georgex_sig.jpg", "georgex_sig.jpeg", "georgex_sig.png",
            "georgex_stamp.jpg", "georgex_stamp.png", "georgex.jpg", "georgex.png"
        ],
    },
    "th.tsapralis@petropoulos.com": {
        "name": "Θάνος Τσαπραλης",
        "title": "ΥΠΟΣΤΗΡΙΞΗ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "6940564995",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "th.tsapralis_sig.jpg", "th.tsapralis_sig.jpeg", "th.tsapralis_sig.png",
            "th_tsapralis_sig.jpg", "th_tsapralis_sig.png",
            "th.tsapralis_stamp.jpg", "th.tsapralis_stamp.png",
            "th.tsapralis.jpg", "th.tsapralis.png"
        ],
    },
}

PETROPOULOS_THESS_SELLERS_BY_EMAIL = {
    "georgege@petropoulos.com": {
        "name": "ΓΙΩΡΓΟΣ ΓΕΩΡΓΙΑΔΗΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "23160 120 80",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "georgege_sig.jpg", "georgege_sig.jpeg", "George_sig.png",
            "georgege_stamp.jpg", "georgege_stamp.png", "georgege.jpg", "georgege.png"
        ],
    },
    "anastasiost@petropoulos.com": {
        "name": "ΑΝΑΣΤΑΣΙΟΣ ΤΟΡΠΟΥΖΙΔΗΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "23160 120 80",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "tasos_sig.jpg", "tasos_sig.jpeg", "Tasos_sig.png",
            "tasos_stamp.jpg", "tasos_stamp.png", "tasos.jpg", "tasos.png"
        ],
    },
    "dimitrisv@petropoulos.com": {
        "name": "ΔΗΜΗΤΡΗΣ ΒΙΤΤΗΣ",
        "title": "ΕΠΙΘΕΩΡΗΤΗΣ ΠΩΛΗΣΕΩΝ - ΤΜΗΜΑ ΕΛΞΙΣ ΠΕΤΡΟΠΟΥΛΟΣ",
        "phone": "23160 120 80",
        "afm": PETROPOULOS_COMMON_AFM,
        "stamps": [
            "dimitris_sig.jpg", "dimitris_sig.jpeg", "Dimitris_sig.png",
            "dimitris_stamp.jpg", "dimitris_stamp.png", "dimitris.jpg", "dimitris.png"
        ],
    },
}

def resolve_petropoulos_seller_stamp(seller_email, uploaded_file):
    if uploaded_file is not None:
        os.makedirs("temp_assets", exist_ok=True)
        temp_path = os.path.join("temp_assets", uploaded_file.name)
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return temp_path

    seller_info = (
        PETROPOULOS_SELLERS_BY_EMAIL.get(seller_email)
        or PETROPOULOS_THESS_SELLERS_BY_EMAIL.get(seller_email)
        or {}
    )
    for cand in seller_info.get("stamps", []):
        found = find_asset_file(cand)
        if found:
            return found

    prefix = seller_email.split("@")[0].strip().lower() if seller_email else ""
    for ext in [".png", ".jpg", ".jpeg"]:
        for name in [f"{prefix}_sig{ext}", f"stamp_{prefix}{ext}", f"{prefix}_stamp{ext}", f"{prefix}{ext}"]:
            found = find_asset_file(name)
            if found:
                return found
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
    "M5072N-LP CAB": {"cat": "Τρακτέρ","series": "M5002 Narrow","price": 46500.00,"info": "74 HP — Low Profile Καμπίνα — 4WD","desc": "Καινούργιος γεωργικός ελκυστήρας KUBOTA M5072N-LP CAB, 74 HP, τετρακίνητος (4WD), με χαμηλού προφίλ θάλαμο ασφαλείας (Low Profile)."},
    "M5072NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 73.58, "price": 60500, "info": "73.58 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072N C."},
    "M5072NQ": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 73.58, "price": 60500, "info": "73.58 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5072NQ."},
    "M5082NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 87.45, "price": 63500, "info": "87.45 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5082N C."},
    "M5092NR": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 93.30, "price": 67500, "info": "93.30 HP - T2a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092N R."},
    "M5092NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 94.38, "price": 70500, "info": "94.38 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092N C."},
    "M5010NR": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 104.31, "price": 74000, "info": "104.31 HP - T2a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5010N R."},
    "M5010NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 105.94, "price": 77000, "info": "105.94 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5010N C."},
    "M5112NC": {"cat": "Τρακτέρ", "series": "Σειρά M5 Narrow - T2a", "hp": 114.78, "price": 80000, "info": "114.78 HP - T2a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112N C."},

    "M5092R": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 93.84, "price": 64500, "info": "93.84 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092 R."},
    "M5092Q": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 96.42, "price": 67500, "info": "96.42 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5092 C."},
    "M5112R": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 107.17, "price": 68500, "info": "107.17 HP - T1a (ROPS)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112 R."},
    "M5112Q": {"cat": "Τρακτέρ", "series": "Σειρά M5 - T1a", "hp": 114.78, "price": 72000, "info": "114.78 HP - T1a (Cab)", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M5112 C."},

    "M6121U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 123.49, "price": 89000, "info": "123.49 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6121 U."},
    "M6131U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 133.42, "price": 93000, "info": "133.42 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6131 U."},
    "M6141U": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 143.48, "price": 97000, "info": "143.48 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6141 U."},

    "M6122": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 123.50, "price": 90000, "info": "123.50 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6122."},
    "M6132": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 133.40, "price": 94000, "info": "133.40 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6132."},
    "M6142": {"cat": "Τρακτέρ", "series": "Σειρά M6 - T1a", "hp": 143.40, "price": 98000, "info": "143.40 HP - T1a", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα KUBOTA M6142."},

    "RTV-X1110": {"cat": "Τρακτέρ", "series": "Utility - T1a", "hp": 21.62, "price": 22000, "info": "21.62 HP - T1a Utility", "desc": "Ένα καινούριο και αμεταχείριστό μηχάνημα KUBOTA RTV-X1110."},

    # --- 2. ΥΠΟΛΟΙΠΑ ΚΛΑΣΙΚΑ ΜΟΝΤΕΛΑ KUBOTA ---
    "B1181D-EC": {"cat": "Τρακτέρ", "series": "Σειρά B1 - Stage V", "hp": 17, "price": 14500, "info": "17 HP - Σειρά B1", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1181D-EC."},
    "B1241D-EC": {"cat": "Τρακτέρ", "series": "Σειρά B1 - Stage V", "hp": 22, "price": 15500, "info": "22 HP - Mid ROPS", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου B1241D-EC με θάλαμο ασφαλείας εγκεκριμένου τύπου."},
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
    "M5-092N36-EC": {"cat": "Τρακτέρ", "series": "Σειρά M5002-NARROW - Stage V", "hp": 94, "price": 67500, "info": "94 HP - Ηλεκτρό-υδραυλική ρεβέρσα 36/36", "desc": "Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου M5092N36-EC με θάλαμο ασφαλείας εγκεκριμένου τύπου."},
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

    # --- 8. ΚΑΤΑΣΤΡΟΦΕΙΣ ASTRAS ---
    "FEET -0.80/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2460.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 0.8m (Ολικό 0.95m) — 18-20 HP — 8 Σφυριά — 170 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -0.80/S-B."},
    "FEET -0.90/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2537.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 0.9m (Ολικό 1.05m) — 18-20 HP — 8 Σφυριά — 180 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -0.90/S-B."},
    "FEET -1.00/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "18-20", "price": 2614.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.0m (Ολικό 1.15m) — 18-20 HP — 12 Σφυριά — 190 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.00/S-B."},
    "FEET -1.10/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "20-24", "price": 2691.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.1m (Ολικό 1.25m) — 20-24 HP — 12 Σφυριά — 200 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.10/S-B."},
    "FEET -1.20/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "20-24", "price": 2768.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.2m (Ολικό 1.35m) — 20-24 HP — 12 Σφυριά — 210 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.20/S-B."},
    "FEET -1.30/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2845.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.3m (Ολικό 1.45m) — 24-30 HP — 12 Σφυριά — 220 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.30/S-B."},
    "FEET -1.40/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2922.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.4m (Ολικό 1.55m) — 24-30 HP — 16 Σφυριά — 240 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.40/S-B."},
    "FEET -1.50/S-B": {"cat": "Καταστροφείς Astras", "series": "Ελαφρού Τύπου Σταθερός (FEET S-B)", "hp": "24-30", "price": 2999.00, "has_wheels_option": False, "info": "Πλάτος Εργασίας 1.5m (Ολικό 1.65m) — 24-30 HP — 16 Σφυριά — 250 kg — Στροφέιο 102mm, Group Comer T310, Ιμάντες", "desc": "Καταστροφέας ελαφρού τύπου σταθερός ASTRAS FEET -1.50/S-B."},

    "FET -1.30/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "24-26", "price": 3975.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 12 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.30/M-B."},
    "FET -1.40/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "26-30", "price": 4090.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 16 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.40/M-B."},
    "FET -1.50/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "30-35", "price": 4205.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 16 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.50/M-B."},
    "FET -1.60/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "35-40", "price": 4320.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 16 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.60/M-B."},
    "FET -1.70/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "40-45", "price": 3817.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 16 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.70/M-B."},
    "FET -1.80/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "45-50", "price": 4550.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 18 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.80/M-B."},
    "FET -2.00/M-B": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-B)", "hp": "50-60", "price": 4780.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 20 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -2.00/M-B."},

    "FET -1.30/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "24-26", "price": 4157.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.30m (Ολικό 1.45m) — 24-26 HP — 20 Σφυριά — 390 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.30/M-L."},
    "FET -1.40/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "26-30", "price": 4292.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.40m (Ολικό 1.55m) — 26-30 HP — 24 Σφυριά — 420 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.40/M-L."},
    "FET -1.50/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "30-35", "price": 4407.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.50m (Ολικό 1.65m) — 30-35 HP — 24 Σφυριά — 460 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.50/M-L."},
    "FET -1.60/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "35-40", "price": 4522.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.60m (Ολικό 1.75m) — 35-40 HP — 28 Σφυριά — 500 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.60/M-L."},
    "FET -1.70/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "40-45", "price": 3971.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.70m (Ολικό 1.85m) — 40-45 HP — 30 Σφυριά — 380 kg — Στροφέιο 133mm, Group Comer T311, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.70/M-L."},
    "FET -1.80/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "45-50", "price": 4782.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 1.80m (Ολικό 1.95m) — 45-50 HP — 30 Σφυριά — 530 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -1.80/M-L."},
    "FET -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός (FET M-L)", "hp": "50-60", "price": 5012.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 32 Σφυριά — 580 kg — Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός ASTRAS FET -2.00/M-L."},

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
    "FETO -2.00/M-L": {"cat": "Καταστροφείς Astras", "series": "Ημιβαρέου Υδραυλικός με Υδρ. Πόρτα (FETO M-L)", "hp": "50-60", "price": 5843.00, "has_wheels_option": True, "info": "Πλάτος Εργασίας 2.00m (Ολικό 2.15m) — 50-60 HP — 32 Σφυριά — 580 kg — Υδραυλική πόρτα, Στροφέιο 133mm, Group Comer T311 Ιταλικό, Ιμάντες", "desc": "Καταστροφέας ημιβαρέου τύπου υδραυλικός με υδραυλική πόρτα ASTRAS FETO -2.00/M-L."},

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

    # --- 9. ΦΟΡΤΩΤΕΣ TENIAS & ΕΝΣΙΡΟΔΙΑΝΟΜΕΙΣ STRAUTMANN ---
    "TENIAS TE10": {
        "cat": "Φορτωτές Tenias",
        "series": "Αναρτώμενοι Φορτωτές",
        "price": 13000.00,
        "info": "Κουβάς 2.00μ — Για Kubota M5092",
        "desc": "Ένα καινούργιο και αμεταχείριστο αναρτώμενο φορτωτή TENIAS TE10 με κουβά 2.00μ για το Kubota M5092."
    },
    "STRAUTMANN VERTI-MIX 1401": {
        "cat": "Ενσιροδιανομείς Strautmann",
        "series": "VERTI-MIX",
        "price": 58500.00,
        "info": "12 m³ — Πόρτα αδειάσματος & κανόνι στρωσίματος",
        "desc": "Ένα καινούργιο και αμεταχείριστο ενσιροδιανομέα STRAUTMANN VERTI-MIX 1401, δώδεκα κυβικών με πόρτα αδειάσματος και κανόνι στρωσίματος."
    },

     # 10. ARCADIATERRA 2026 (ΑΡΧΙΚΕΣ ΤΙΜΕΣ ΚΑΤΑΛΟΓΟΥ ΧΩΡΙΣ ΦΠΑ)
    # ==========================================================================
    # --- ΑΝΑΡΤΩΜΕΝΑ ΨΕΚΑΣΤΙΚΑ DIAS ---
    "DIAS 300L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 730.00, "info": "300L Πολυαιθυλενίου — Χωρίς χειριστήριο", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 300L με δεξαμενή πολυαιθυλενίου, πλαίσιο ηλεκτροστατικής βαφής, δοχείο πλυσίματος χεριών και φιλτράρισμα 3 σταδίων."},
    "DIAS 400L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 770.00, "info": "400L Πολυαιθυλενίου — Χωρίς χειριστήριο", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 400L με δεξαμενή πολυαιθυλενίου, πλαίσιο ηλεκτροστατικής βαφής, δοχείο πλυσίματος χεριών και φιλτράρισμα 3 σταδίων."},
    "DIAS 500L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 860.00, "info": "500L Πολυαιθυλενίου — Χωρίς χειριστήριο", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 500L με δεξαμενή πολυαιθυλενίου, πλαίσιο ηλεκτροστατικής βαφής, δοχείο πλυσίματος χεριών και φιλτράρισμα 3 σταδίων."},
    "DIAS 600L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 980.00, "info": "600L Πολυαιθυλενίου — Δοχείο πλύσης κυκλώματος", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 600L με δεξαμενή πολυαιθυλενίου, ενσωματωμένο δοχείο πλύσης κυκλώματος και φιλτράρισμα 3 σταδίων."},
    "DIAS 800L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 1350.00, "info": "800L Πολυαιθυλενίου — Δοχείο πλύσης κυκλώματος", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 800L βαρέως πλαισίου με δεξαμενή πολυαιθυλενίου, δοχείο πλύσης κυκλώματος και χεριών."},
    "DIAS 1000L (ΠΟΛ/ΝΙΟ)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Αναρτώμενα", "price": 1440.00, "info": "1000L Πολυαιθυλενίου — Δοχείο πλύσης κυκλώματος", "desc": "Αναρτώμενο ψεκαστικό μηχάνημα ARCADIATERRA DIAS 1000L βαρέως πλαισίου με δεξαμενή πολυαιθυλενίου, δοχείο πλύσης κυκλώματος και χεριών."},
    "DIAS 600L ΠΛΗΡΕΣ (ZETA 85)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Πλήρη Σετ", "price": 1730.00, "info": "600L — Αντλία UDOR ZETA 85 — Χειριστήριο 3 εξόδων", "desc": "Πλήρες αναρτώμενο ψεκαστικό ARCADIATERRA DIAS 600L με ιταλική αντλία UDOR ZETA 85 (85 lt/min, 20 bar) και χειριστήριο 3 εξόδων."},
    "DIAS 800L ΠΛΗΡΕΣ (ZETA 85)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Πλήρη Σετ", "price": 2120.00, "info": "800L — Αντλία UDOR ZETA 85 — Χειριστήριο 3 εξόδων", "desc": "Πλήρες αναρτώμενο ψεκαστικό ARCADIATERRA DIAS 800L με ιταλική αντλία UDOR ZETA 85 (85 lt/min, 20 bar) και χειριστήριο 3 εξόδων."},
    "DIAS 1000L ΠΛΗΡΕΣ (ZETA 100)": {"cat": "Ψεκαστικά ArcadiaTerra", "series": "DIAS Πλήρη Σετ", "price": 2250.00, "info": "1000L — Αντλία UDOR ZETA 100 — Χειριστήριο 3 εξόδων", "desc": "Πλήρες αναρτώμενο ψεκαστικό ARCADIATERRA DIAS 1000L με ιταλική αντλία UDOR ZETA 100 (100 lt/min, 20 bar) και χειριστήριο 3 εξόδων."},

    # --- ΑΝΑΡΤΩΜΕΝΑ ΝΕΦΕΛΟΨΕΚΑΣΤΙΚΑ CRONOS ---
    "CRONOS 300L (Φ600 / KAPPA 43)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 2700.00, "info": "300L — Φτερωτή Ø600mm — Αντλία UDOR KAPPA 43 — 8 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 300L με φτερωτή Ø600mm, ιταλική αντλία UDOR KAPPA 43 (40 bar) και 8 ορειχάλκινα διπλά αντισταγονικά μπεκ."},
    "CRONOS 400L (Φ600 / KAPPA 43)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 2760.00, "info": "400L — Φτερωτή Ø600mm — Αντλία UDOR KAPPA 43 — 8 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 400L με φτερωτή Ø600mm, ιταλική αντλία UDOR KAPPA 43 (40 bar) και 8 ορειχάλκινα διπλά αντισταγονικά μπεκ."},
    "CRONOS 500L (Φ700 / KAPPA 55)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 3040.00, "info": "500L — Φτερωτή Ø700mm — Αντλία UDOR KAPPA 55 — 10 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 500L με φτερωτή Ø700mm, αντλία UDOR KAPPA 55 (40 bar) και 10 ορειχάλκινα διπλά αντισταγονικά μπεκ."},
    "CRONOS 600L (Φ700 / KAPPA 55)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 3290.00, "info": "600L — Φτερωτή Ø700mm — Αντλία UDOR KAPPA 55 — 10 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 600L με φτερωτή Ø700mm, αντλία UDOR KAPPA 55 (40 bar), δοχείο πλύσης κυκλώματος και 10 διπλά μπεκ."},
    "CRONOS 800L (Φ800 / KAPPA 75)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 4140.00, "info": "800L — Φτερωτή Ø800mm (2 ταχ.) — Αντλία UDOR KAPPA 75 — 12 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 800L βαρέως τύπου με φτερωτή Ø800mm 2 ταχυτήτων, αντλία UDOR KAPPA 75 (40 bar) και 12 διπλά μπεκ."},
    "CRONOS 1000L (Φ800 / KAPPA 75)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "CRONOS Αναρτώμενα", "price": 4240.00, "info": "1000L — Φτερωτή Ø800mm (2 ταχ.) — Αντλία UDOR KAPPA 75 — 12 διπλά μπεκ", "desc": "Αναρτώμενο νεφελοψεκαστικό ARCADIATERRA CRONOS 1000L βαρέως τύπου με φτερωτή Ø800mm 2 ταχυτήτων, αντλία UDOR KAPPA 75 (40 bar) και 12 διπλά μπεκ."},

    # --- ΣΥΡΟΜΕΝΑ ΝΕΦΕΛΟΨΕΚΑΣΤΙΚΑ HELIOS ---
    "HELIOS 1000L (Φ800 / KAPPA 75)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "HELIOS Συρόμενα", "price": 5690.00, "info": "1000L — Γαλβανισμένο σασί — Φτερωτή Ø800mm (2 ταχ.) — Αντλία UDOR KAPPA 75", "desc": "Συρόμενο νεφελοψεκαστικό ARCADIATERRA HELIOS 1000L με γαλβανισμένο εν θερμώ σασί, φτερωτή Ø800mm 2 ταχυτήτων, αντλία UDOR KAPPA 75 και 12 διπλά μπεκ."},
    "HELIOS 1500L (Φ800 / KAPPA 100)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "HELIOS Συρόμενα", "price": 6670.00, "info": "1500L — Γαλβανισμένο σασί — Φτερωτή Ø800mm (2 ταχ.) — Αντλία UDOR KAPPA 100", "desc": "Συρόμενο νεφελοψεκαστικό ARCADIATERRA HELIOS 1500L με γαλβανισμένο εν θερμώ σασί, φτερωτή Ø800mm 2 ταχυτήτων, αντλία UDOR KAPPA 100 και 14 διπλά μπεκ."},
    "HELIOS 2000L (Φ800 / KAPPA 125)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "HELIOS Συρόμενα", "price": 7680.00, "info": "2000L — Γαλβανισμένο σασί — Υδραυλικά φρένα — Φτερωτή Ø800mm — KAPPA 125", "desc": "Συρόμενο νεφελοψεκαστικό ARCADIATERRA HELIOS 2000L με γαλβανισμένο σασί, υδραυλικά φρένα, φτερωτή Ø800mm 2 ταχυτήτων και αντλία UDOR KAPPA 125."},
    "HELIOS 2500L (Φ900 / KAPPA 150)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "HELIOS Συρόμενα", "price": 9140.00, "info": "2500L — Γαλβανισμένο σασί — Υδραυλικά φρένα — Φτερωτή Ø900mm — KAPPA 150", "desc": "Συρόμενο νεφελοψεκαστικό ARCADIATERRA HELIOS 2500L βαρέως τύπου με γαλβανισμένο σασί, υδραυλικά φρένα, φτερωτή Ø900mm και αντλία UDOR KAPPA 150."},
    "HELIOS 3000L (Φ900 / KAPPA 150)": {"cat": "Νεφελοψεκαστικά ArcadiaTerra", "series": "HELIOS Συρόμενα", "price": 9950.00, "info": "3000L — Γαλβανισμένο σασί — Υδραυλικά φρένα — Φτερωτή Ø900mm — KAPPA 150", "desc": "Συρόμενο νεφελοψεκαστικό ARCADIATERRA HELIOS 3000L βαρέως τύπου με γαλβανισμένο σασί, υδραυλικά φρένα, φτερωτή Ø900mm και αντλία UDOR KAPPA 150."},

    # --- ΚΑΤΑΣΤΡΟΦΕΙΣ & ΘΡΥΜΜΑΤΙΣΤΕΣ ARCADIATERRA ---
    "AT ML120": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά ML (Ελαφρού)", "hp": "20-35", "price": 1720.00, "info": "Πλάτος 1.20m — 20-35 HP — 220 kg", "desc": "Καταστροφέας ελαφρού τύπου ARCADIATERRA ML120 πλάτους εργασίας 1.20m, ιδανικός για χόρτα και ελαφριά υπολείμματα."},
    "AT ML140": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά ML (Ελαφρού)", "hp": "25-40", "price": 1840.00, "info": "Πλάτος 1.40m — 25-40 HP — 245 kg", "desc": "Καταστροφέας ελαφρού τύπου ARCADIATERRA ML140 πλάτους εργασίας 1.40m, ιδανικός για χόρτα και ελαφριά υπολείμματα."},
    "AT ML160": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά ML (Ελαφρού)", "hp": "30-45", "price": 1960.00, "info": "Πλάτος 1.60m — 30-45 HP — 270 kg", "desc": "Καταστροφέας ελαφρού τύπου ARCADIATERRA ML160 πλάτους εργασίας 1.60m, ιδανικός για χόρτα και ελαφριά υπολείμματα."},
    "AT MGH140": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά MGH (Ημιβαρέου Υδρ.)", "hp": "35-55", "price": 2590.00, "info": "Πλάτος 1.40m — Υδραυλική μετατόπιση — 35-55 HP — 380 kg", "desc": "Καταστροφέας ημιβαρέου τύπου ARCADIATERRA MGH140 πλάτους 1.40m με υδραυλική μετατόπιση και σφυριά."},
    "AT MGH160": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά MGH (Ημιβαρέου Υδρ.)", "hp": "40-65", "price": 2740.00, "info": "Πλάτος 1.60m — Υδραυλική μετατόπιση — 40-65 HP — 415 kg", "desc": "Καταστροφέας ημιβαρέου τύπου ARCADIATERRA MGH160 πλάτους 1.60m με υδραυλική μετατόπιση και σφυριά."},
    "AT MGH180": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά MGH (Ημιβαρέου Υδρ.)", "hp": "45-75", "price": 2890.00, "info": "Πλάτος 1.80m — Υδραυλική μετατόπιση — 45-75 HP — 450 kg", "desc": "Καταστροφέας ημιβαρέου τύπου ARCADIATERRA MGH180 πλάτους 1.80m με υδραυλική μετατόπιση και σφυριά."},
    "AT MGH200": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά MGH (Ημιβαρέου Υδρ.)", "hp": "50-80", "price": 3080.00, "info": "Πλάτος 2.00m — Υδραυλική μετατόπιση — 50-80 HP — 485 kg", "desc": "Καταστροφέας ημιβαρέου τύπου ARCADIATERRA MGH200 πλάτους 2.00m με υδραυλική μετατόπιση και σφυριά."},
    "AT V200-160": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά V200 (Βαρέου Τύπου)", "hp": "50-80", "price": 3480.00, "info": "Πλάτος 1.60m — Βαρέου τύπου υδραυλικός — 560 kg", "desc": "Καταστροφέας βαρέου τύπου ARCADIATERRA V200-160 πλάτους 1.60m με υδραυλική μετατόπιση, για κλαδιά ελιάς και αμπελιού."},
    "AT V200-180": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά V200 (Βαρέου Τύπου)", "hp": "60-90", "price": 3690.00, "info": "Πλάτος 1.80m — Βαρέου τύπου υδραυλικός — 610 kg", "desc": "Καταστροφέας βαρέου τύπου ARCADIATERRA V200-180 πλάτους 1.80m με υδραυλική μετατόπιση, για κλαδιά ελιάς και αμπελιού."},
    "AT V200-200": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά V200 (Βαρέου Τύπου)", "hp": "70-100", "price": 3920.00, "info": "Πλάτος 2.00m — Βαρέου τύπου υδραυλικός — 660 kg", "desc": "Καταστροφέας βαρέου τύπου ARCADIATERRA V200-200 πλάτους 2.00m με υδραυλική μετατόπιση, για κλαδιά ελιάς και αμπελιού."},
    "AT V200-220": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά V200 (Βαρέου Τύπου)", "hp": "80-110", "price": 4190.00, "info": "Πλάτος 2.20m — Βαρέου τύπου υδραυλικός — 710 kg", "desc": "Καταστροφέας βαρέου τύπου ARCADIATERRA V200-220 πλάτους 2.20m με υδραυλική μετατόπιση, για κλαδιά ελιάς και αμπελιού."},
    "AT D200-220": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά D200 (Υπερβαρέου)", "hp": "90-140", "price": 5150.00, "info": "Πλάτος 2.20m — Υπερβαρέου τύπου υδραυλικός — 880 kg", "desc": "Καταστροφέας υπερβαρέου τύπου ARCADIATERRA D200-220 πλάτους 2.20m για κλαδιά έως 8 εκ."},
    "AT D200-250": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά D200 (Υπερβαρέου)", "hp": "100-160", "price": 5580.00, "info": "Πλάτος 2.50m — Υπερβαρέου τύπου υδραυλικός — 960 kg", "desc": "Καταστροφέας υπερβαρέου τύπου ARCADIATERRA D200-250 πλάτους 2.50m για κλαδιά έως 8 εκ."},
    "AT B140 (ΠΡΑΝΩΝ)": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά B (Πρανών)", "hp": "45-75", "price": 4250.00, "info": "Πλάτος 1.40m — Πλευρικός μπράτσου για πρανή", "desc": "Πλευρικός καταστροφέας μπράτσου ARCADIATERRA B140 πλάτους 1.40m για πρανή, χαντάκια και αναχώματα."},
    "AT B160 (ΠΡΑΝΩΝ)": {"cat": "Καταστροφείς ArcadiaTerra", "series": "Σειρά B (Πρανών)", "hp": "55-85", "price": 4490.00, "info": "Πλάτος 1.60m — Πλευρικός μπράτσου για πρανή", "desc": "Πλευρικός καταστροφέας μπράτσου ARCADIATERRA B160 πλάτους 1.60m για πρανή, χαντάκια και αναχώματα."},
    "AT BT100 (ΘΡΥΜΜΑΤΙΣΤΗΣ)": {"cat": "Θρυμματιστές ArcadiaTerra", "series": "Σειρά BT", "hp": "35-65", "price": 4850.00, "info": "Διάμετρος κλαδιών έως 10cm — Υδραυλική τροφοδοσία", "desc": "Θρυμματιστής κλαδιών ARCADIATERRA BT100 για ξύλο διαμέτρου έως 10 εκ., με υδραυλικά ράουλα τροφοδοσίας και βαλβίδα αντιστροφής."},
    "AT BT130 (ΘΡΥΜΜΑΤΙΣΤΗΣ)": {"cat": "Θρυμματιστές ArcadiaTerra", "series": "Σειρά BT", "hp": "50-90", "price": 7500.00, "info": "Διάμετρος κλαδιών έως 13cm — Υδραυλική τροφοδοσία", "desc": "Βαρέως τύπου θρυμματιστής κλαδιών ARCADIATERRA BT130 για ξύλο διαμέτρου έως 13 εκ., με υδραυλική τροφοδοσία και ρύθμιση ταχύτητας."},

    # --- ΛΙΠΑΣΜΑΤΟΔΙΑΝΟΜΕΙΣ & ΘΕΙΩΤΗΡΕΣ ARCADIATERRA ---
    "AT ΛΙΠ/ΣΗΣ 300L (ΜΟΝΟΔΙΣΚΟΣ)": {"cat": "Λιπασματοδιανομείς ArcadiaTerra", "series": "Μονόδισκοι", "price": 470.00, "info": "300L — Κωνική χοάνη", "desc": "Αναρτώμενος μονόδισκος λιπασματοδιανομέας ARCADIATERRA 300L."},
    "AT ΛΙΠ/ΣΗΣ 500L (ΜΟΝΟΔΙΣΚΟΣ)": {"cat": "Λιπασματοδιανομείς ArcadiaTerra", "series": "Μονόδισκοι", "price": 530.00, "info": "500L — Κωνική χοάνη", "desc": "Αναρτώμενος μονόδισκος λιπασματοδιανομέας ARCADIATERRA 500L."},
    "AT IN-OX 600L (ΔΙΔΙΣΚΟΣ)": {"cat": "Λιπασματοδιανομείς ArcadiaTerra", "series": "Δίδισκοι Ανοξείδωτοι", "price": 2380.00, "info": "600L — Δίδισκος ανοξείδωτος — Υδραυλικό άνοιγμα", "desc": "Δίδισκος λιπασματοδιανομέας ARCADIATERRA IN-OX 600L με ανοξείδωτα πτερύγια/δίσκους και υδραυλικό άνοιγμα."},
    "AT IN-OX 1000L (ΔΙΔΙΣΚΟΣ)": {"cat": "Λιπασματοδιανομείς ArcadiaTerra", "series": "Δίδισκοι Ανοξείδωτοι", "price": 2690.00, "info": "1000L — Δίδισκος ανοξείδωτος — Υδραυλικό άνοιγμα", "desc": "Δίδισκος λιπασματοδιανομέας ARCADIATERRA IN-OX 1000L με ανοξείδωτα πτερύγια/δίσκους και υδραυλικό άνοιγμα."},
    "AT IN-OX 1500L (ΔΙΔΙΣΚΟΣ)": {"cat": "Λιπασματοδιανομείς ArcadiaTerra", "series": "Δίδισκοι Ανοξείδωτοι", "price": 3150.00, "info": "1500L — Δίδισκος ανοξείδωτος — Υδραυλικό άνοιγμα", "desc": "Δίδισκος λιπασματοδιανομέας ARCADIATERRA IN-OX 1500L με ανοξείδωτα πτερύγια/δίσκους και υδραυλικό άνοιγμα."},
    "AT PULVO 100KG (ΘΕΙΩΤΗΡΑΣ)": {"cat": "Θειωτήρες ArcadiaTerra", "series": "PULVO Αναρτώμενοι", "price": 1090.00, "info": "100 kg — Αναρτώμενος θειωτήρας σκόνης", "desc": "Αναρτώμενος θειωτήρας σκόνης ARCADIATERRA PULVO 100kg για αμπελώνες και κηπευτικά."},
    "AT PULVO 200KG (ΘΕΙΩΤΗΡΑΣ)": {"cat": "Θειωτήρες ArcadiaTerra", "series": "PULVO Αναρτώμενοι", "price": 1240.00, "info": "200 kg — Αναρτώμενος θειωτήρας σκόνης", "desc": "Αναρτώμενος θειωτήρας σκόνης ARCADIATERRA PULVO 200kg για αμπελώνες και δενδρώδεις καλλιέργειες."},
    "AT TEYME 400KG (ΘΕΙΩΤΗΡΑΣ)": {"cat": "Θειωτήρες ArcadiaTerra", "series": "TEYME Επαγγελματικοί", "price": 2980.00, "info": "400 kg — Αναρτώμενος θειωτήρας υψηλής απόδοσης", "desc": "Επαγγελματικός θειωτήρας ARCADIATERRA TEYME 400kg υψηλής πίεσης αέρα."},

    # --- ΧΟΡΤΟΣΥΛΛΕΚΤΕΣ, ΚΑΛΛΙΕΡΓΗΤΕΣ, RIPPER & ΛΟΙΠΑ ARCADIATERRA ---
    "AT ΧΟΡΤΟΣΥΛΛΕΚΤΗΣ 4-ΑΣΤΕΡΟΣ": {"cat": "Χορτοσυλλέκτες ArcadiaTerra", "series": "Αστεροειδείς", "price": 900.00, "info": "4 τροχοί — Δόντια 7mm", "desc": "Αναρτώμενος αστεροειδής χορτοσυλλέκτης ARCADIATERRA 4 τροχών με ενισχυμένα δόντια 7mm."},
    "AT ΧΟΡΤΟΣΥΛΛΕΚΤΗΣ 5-ΑΣΤΕΡΟΣ": {"cat": "Χορτοσυλλέκτες ArcadiaTerra", "series": "Αστεροειδείς", "price": 1080.00, "info": "5 τροχοί — Δόντια 7mm", "desc": "Αναρτώμενος αστεροειδής χορτοσυλλέκτης ARCADIATERRA 5 τροχών με ενισχυμένα δόντια 7mm."},
    "AT ΧΟΡΤΟΣΥΛΛΕΚΤΗΣ ΚΕΝΤΡΟΦΟΡΟΣ 3.20M": {"cat": "Χορτοσυλλέκτες ArcadiaTerra", "series": "Κεντροφόροι", "price": 2260.00, "info": "Πλάτος εργασίας 3.20m — Κεντροφόρος", "desc": "Κεντροφόρος χορτοσυλλέκτης ARCADIATERRA πλάτους εργασίας 3.20m για ομοιόμορφη συγκέντρωση χορτονομής."},
    "AT ΚΑΛΛΙΕΡΓΗΤΗΣ 9 ΣΤΑΒΑΡΙΩΝ": {"cat": "Καλλιεργητές & Ripper ArcadiaTerra", "series": "Καλλιεργητές Ελατηρίων", "hp": "45-65", "price": 1490.00, "info": "9 σταβάρια — Πλάτος 2.10m", "desc": "Αναρτώμενος καλλιεργητής ARCADIATERRA 9 σταβαριών με διπλά ελατήρια."},
    "AT ΚΑΛΛΙΕΡΓΗΤΗΣ 11 ΣΤΑΒΑΡΙΩΝ": {"cat": "Καλλιεργητές & Ripper ArcadiaTerra", "series": "Καλλιεργητές Ελατηρίων", "hp": "60-85", "price": 1750.00, "info": "11 σταβάρια — Πλάτος 2.50m", "desc": "Αναρτώμενος καλλιεργητής ARCADIATERRA 11 σταβαριών με διπλά ελατήρια."},
    "AT RIPPER 5 ΣΤΑΒΑΡΙΩΝ": {"cat": "Καλλιεργητές & Ripper ArcadiaTerra", "series": "Υπεδάφια Ripper", "hp": "75-110", "price": 2450.00, "info": "5 σταβάρια — Βίδα ασφαλείας", "desc": "Υπεδάφιος καλλιεργητής (Ripper) ARCADIATERRA 5 σταβαριών βαρέως τύπου."},
    "AT RIPPER 7 ΣΤΑΒΑΡΙΩΝ": {"cat": "Καλλιεργητές & Ripper ArcadiaTerra", "series": "Υπεδάφια Ripper", "hp": "100-140", "price": 3180.00, "info": "7 σταβάρια — Βίδα ασφαλείας", "desc": "Υπεδάφιος καλλιεργητής (Ripper) ARCADIATERRA 7 σταβαριών βαρέως τύπου."},
    "AT ΠΕΤΡΟΣΥΛΛΕΚΤΗΣ 1.60M": {"cat": "Ειδικά Μηχανήματα ArcadiaTerra", "series": "Πετροσυλλέκτες", "hp": "65-95", "price": 6450.00, "info": "Πλάτος 1.60m — Υδραυλική ανατροπή κάδου", "desc": "Αναρτώμενος/συρόμενος πετροσυλλέκτης ARCADIATERRA 1.60m με υδραυλική εκκένωση κάδου."},
    "AT ΠΑΤΑΤΟΕΞΑΓΩΓΕΑΣ 1 ΣΕΙΡΑΣ": {"cat": "Ειδικά Μηχανήματα ArcadiaTerra", "series": "Πατατοεξαγωγείς", "hp": "30-50", "price": 1450.00, "info": "1 σειράς — Δονητικό κόσκινο", "desc": "Αναρτώμενος πατατοεξαγωγέας 1 σειράς ARCADIATERRA με δονητικό κόσκινο καθαρισμού."},

    # ==========================================================================
    # 11. ΦΡΕΖΕΣ MASCHIO (ΤΙΜΕΣ ΚΑΤΑΛΟΓΟΥ ΧΩΡΙΣ ΦΠΑ)
    # ==========================================================================
    "MASCHIO SILVA 105": {"cat": "Φρέζες Maschio", "series": "SILVA (Ελαφρού Τύπου)", "hp": "15-30", "price": 1750.00, "info": "Πλάτος 105cm — 15-30 HP — 125 kg — 1 ταχ. 540 rpm", "desc": "Ελαφρού τύπου φρέζα MASCHIO SILVA 105 πλάτους εργασίας 105cm, βάρος 125 kg, για τρακτέρ 15-30 HP."},
    "MASCHIO SILVA 125": {"cat": "Φρέζες Maschio", "series": "SILVA (Ελαφρού Τύπου)", "hp": "15-30", "price": 1800.00, "info": "Πλάτος 125cm — 15-30 HP — 140 kg — 1 ταχ. 540 rpm", "desc": "Ελαφρού τύπου φρέζα MASCHIO SILVA 125 πλάτους εργασίας 125cm, βάρος 140 kg, για τρακτέρ 15-30 HP."},
    "MASCHIO SILVA 145": {"cat": "Φρέζες Maschio", "series": "SILVA (Ελαφρού Τύπου)", "hp": "20-30", "price": 1850.00, "info": "Πλάτος 145cm — 20-30 HP — 155 kg — 1 ταχ. 540 rpm", "desc": "Ελαφρού τύπου φρέζα MASCHIO SILVA 145 πλάτους εργασίας 145cm, βάρος 155 kg, για τρακτέρ 20-30 HP."},
    "MASCHIO B 155": {"cat": "Φρέζες Maschio", "series": "B (Μεσαίου Τύπου)", "hp": "30-65", "price": 3250.00, "info": "Πλάτος 155cm — 30-65 HP — 405 kg — Κιβώτιο 1 ταχ. 540 rpm", "desc": "Μεσαίου τύπου φρέζα MASCHIO B 155 πλάτους εργασίας 155cm (405 kg) για τρακτέρ 30-65 HP, με πλευρική μετάδοση γραναζιών σε λουτρό λαδιού."},
    "MASCHIO B 180": {"cat": "Φρέζες Maschio", "series": "B (Μεσαίου Τύπου)", "hp": "35-65", "price": 3450.00, "info": "Πλάτος 180cm — 35-65 HP — 445 kg — Κιβώτιο 1 ταχ. 540 rpm", "desc": "Μεσαίου τύπου φρέζα MASCHIO B 180 πλάτους εργασίας 180cm (445 kg) για τρακτέρ 35-65 HP, με πλευρική μετάδοση γραναζιών σε λουτρό λαδιού."},
    "MASCHIO B 205": {"cat": "Φρέζες Maschio", "series": "B (Μεσαίου Τύπου)", "hp": "40-65", "price": 3600.00, "info": "Πλάτος 205cm — 40-65 HP — 480 kg — Κιβώτιο 1 ταχ. 540 rpm", "desc": "Μεσαίου τύπου φρέζα MASCHIO B 205 πλάτους εργασίας 205cm (480 kg) για τρακτέρ 40-65 HP, με πλευρική μετάδοση γραναζιών σε λουτρό λαδιού."},
    "MASCHIO B 230": {"cat": "Φρέζες Maschio", "series": "B (Μεσαίου Τύπου)", "hp": "45-65", "price": 3750.00, "info": "Πλάτος 230cm — 45-65 HP — 512 kg — Κιβώτιο 1 ταχ. 540 rpm", "desc": "Μεσαίου τύπου φρέζα MASCHIO B 230 πλάτους εργασίας 230cm (512 kg) για τρακτέρ 45-65 HP, με πλευρική μετάδοση γραναζιών σε λουτρό λαδιού."},
    "MASCHIO SUPER B 180": {"cat": "Φρέζες Maschio", "series": "SUPER B (Ενισχυμένη)", "hp": "45-80", "price": 4750.00, "info": "Πλάτος 180cm — 45-80 HP — 550 kg — Κιβώτιο 4 ταχ.", "desc": "Ενισχυμένη φρέζα MASCHIO SUPER B 180 πλάτους 180cm (550 kg) για τρακτέρ 45-80 HP, με κιβώτιο 4 ταχυτήτων και στεγανοποιήσεις Amphibious."},
    "MASCHIO SUPER B 205": {"cat": "Φρέζες Maschio", "series": "SUPER B (Ενισχυμένη)", "hp": "50-80", "price": 4950.00, "info": "Πλάτος 205cm — 50-80 HP — 595 kg — Κιβώτιο 4 ταχ.", "desc": "Ενισχυμένη φρέζα MASCHIO SUPER B 205 πλάτους 205cm (595 kg) για τρακτέρ 50-80 HP, με κιβώτιο 4 ταχυτήτων και στεγανοποιήσεις Amphibious."},
    "MASCHIO SUPER B 230": {"cat": "Φρέζες Maschio", "series": "SUPER B (Ενισχυμένη)", "hp": "55-80", "price": 5200.00, "info": "Πλάτος 230cm — 55-80 HP — 645 kg — Κιβώτιο 4 ταχ.", "desc": "Ενισχυμένη φρέζα MASCHIO SUPER B 230 πλάτους 230cm (645 kg) για τρακτέρ 55-80 HP, με κιβώτιο 4 ταχυτήτων και στεγανοποιήσεις Amphibious."},
    "MASCHIO C 205": {"cat": "Φρέζες Maschio", "series": "C (Βαρέως Τύπου)", "hp": "55-110", "price": 6650.00, "info": "Πλάτος 205cm — 55-110 HP — 715 kg — Κιβώτιο 4 ταχ.", "desc": "Βαρέως τύπου φρέζα MASCHIO C 205 πλάτους 205cm (715 kg) για τρακτέρ 55-110 HP, με κιβώτιο 4 ταχυτήτων και 6 μαχαίρια ανά φλάντζα."},
    "MASCHIO C 230": {"cat": "Φρέζες Maschio", "series": "C (Βαρέως Τύπου)", "hp": "65-110", "price": 7100.00, "info": "Πλάτος 230cm — 65-110 HP — 765 kg — Κιβώτιο 4 ταχ.", "desc": "Βαρέως τύπου φρέζα MASCHIO C 230 πλάτους 230cm (765 kg) για τρακτέρ 65-110 HP, με κιβώτιο 4 ταχυτήτων και 6 μαχαίρια ανά φλάντζα."},
    "MASCHIO C 250": {"cat": "Φρέζες Maschio", "series": "C (Βαρέως Τύπου)", "hp": "75-110", "price": 7500.00, "info": "Πλάτος 250cm — 75-110 HP — 815 kg — Κιβώτιο 4 ταχ.", "desc": "Βαρέως τύπου φρέζα MASCHIO C 250 πλάτους 250cm (815 kg) για τρακτέρ 75-110 HP, με κιβώτιο 4 ταχυτήτων και 6 μαχαίρια ανά φλάντζα."},
    "MASCHIO SUPER C 250": {"cat": "Φρέζες Maschio", "series": "SUPER C (Υπερβαρέως)", "hp": "80-130", "price": 8350.00, "info": "Πλάτος 250cm — 80-130 HP — 945 kg — Ρότορας Ø520mm", "desc": "Υπερβαρέως τύπου φρέζα MASCHIO SUPER C 250 πλάτους 250cm (945 kg) για τρακτέρ 80-130 HP, με ενισχυμένο ρότορα Ø520mm και κιβώτιο 4 ταχυτήτων."},
    "MASCHIO SUPER C 300": {"cat": "Φρέζες Maschio", "series": "SUPER C (Υπερβαρέως)", "hp": "100-130", "price": 9600.00, "info": "Πλάτος 300cm — 100-130 HP — 1070 kg — Ρότορας Ø520mm", "desc": "Υπερβαρέως τύπου φρέζα MASCHIO SUPER C 300 πλάτους 300cm (1070 kg) για τρακτέρ 100-130 HP, με ενισχυμένο ρότορα Ø520mm και κιβώτιο 4 ταχυτήτων."},

    # ==========================================================================
    # 12. ΦΡΕΖΕΣ ASTRAS (ΑΡΧΙΚΕΣ ΤΙΜΕΣ ΚΑΤΑΛΟΓΟΥ 2026 ΧΩΡΙΣ ΦΠΑ)
    # ==========================================================================
    "ASTRAS ΦΡΕΖΑ ΕΛΑΦΡΟΥ 1.25M": {"cat": "Φρέζες Astras", "series": "Ελαφρού Τύπου", "hp": "18-30", "price": 2250.00, "info": "Πλάτος 1.25m — 18-30 HP — Κιβώτιο 1 ταχ.", "desc": "Φρέζα ελαφρού τύπου ASTRAS πλάτους εργασίας 1.25m για τρακτέρ 18-30 HP, με πλευρική μετάδοση γραναζιών."},
    "ASTRAS ΦΡΕΖΑ ΕΛΑΦΡΟΥ 1.45M": {"cat": "Φρέζες Astras", "series": "Ελαφρού Τύπου", "hp": "25-35", "price": 2420.00, "info": "Πλάτος 1.45m — 25-35 HP — Κιβώτιο 1 ταχ.", "desc": "Φρέζα ελαφρού τύπου ASTRAS πλάτους εργασίας 1.45m για τρακτέρ 25-35 HP, με πλευρική μετάδοση γραναζιών."},
    "ASTRAS ΦΡΕΖΑ ΜΕΣΑΙΟΥ 1.65M": {"cat": "Φρέζες Astras", "series": "Μεσαίου Τύπου", "hp": "35-55", "price": 3480.00, "info": "Πλάτος 1.65m — 35-55 HP — Κιβώτιο 1 ταχ.", "desc": "Φρέζα μεσαίου τύπου ASTRAS πλάτους εργασίας 1.65m για τρακτέρ 35-55 HP, με ενισχυμένο σασί και γρανάζια σε λουτρό λαδιού."},
    "ASTRAS ΦΡΕΖΑ ΜΕΣΑΙΟΥ 1.85M": {"cat": "Φρέζες Astras", "series": "Μεσαίου Τύπου", "hp": "45-65", "price": 3790.00, "info": "Πλάτος 1.85m — 45-65 HP — Κιβώτιο 1 ταχ.", "desc": "Φρέζα μεσαίου τύπου ASTRAS πλάτους εργασίας 1.85m για τρακτέρ 45-65 HP, με ενισχυμένο σασί και γρανάζια σε λουτρό λαδιού."},
    "ASTRAS ΦΡΕΖΑ ΜΕΣΑΙΟΥ ΥΔΡ. 1.65M": {"cat": "Φρέζες Astras", "series": "Μεσαίου Υδραυλική", "hp": "35-55", "price": 4150.00, "info": "Πλάτος 1.65m — Υδραυλική μετατόπιση — 35-55 HP", "desc": "Φρέζα μεσαίου τύπου ASTRAS πλάτους 1.65m με υδραυλική μετατόπιση για δενδρώδεις καλλιέργειες."},
    "ASTRAS ΦΡΕΖΑ ΜΕΣΑΙΟΥ ΥΔΡ. 1.85M": {"cat": "Φρέζες Astras", "series": "Μεσαίου Υδραυλική", "hp": "45-65", "price": 4460.00, "info": "Πλάτος 1.85m — Υδραυλική μετατόπιση — 45-65 HP", "desc": "Φρέζα μεσαίου τύπου ASTRAS πλάτους 1.85m με υδραυλική μετατόπιση για δενδρώδεις καλλιέργειες."},
    "ASTRAS ΦΡΕΖΑ ΒΑΡΕΟΥ 2.05M (4 ΤΑΧ.)": {"cat": "Φρέζες Astras", "series": "Βαρέου Τύπου 4 Ταχυτήτων", "hp": "65-100", "price": 5890.00, "info": "Πλάτος 2.05m — 65-100 HP — Κιβώτιο 4 ταχ.", "desc": "Βαρέως τύπου φρέζα ASTRAS πλάτους εργασίας 2.05m με σασμάν 4 ταχυτήτων, 6 μαχαίρια ανά φλάντζα και ενισχυμένο ρότορα."},
    "ASTRAS ΦΡΕΖΑ ΒΑΡΕΟΥ 2.30M (4 ΤΑΧ.)": {"cat": "Φρέζες Astras", "series": "Βαρέου Τύπου 4 Ταχυτήτων", "hp": "75-115", "price": 6350.00, "info": "Πλάτος 2.30m — 75-115 HP — Κιβώτιο 4 ταχ.", "desc": "Βαρέως τύπου φρέζα ASTRAS πλάτους εργασίας 2.30m με σασμάν 4 ταχυτήτων, 6 μαχαίρια ανά φλάντζα και ενισχυμένο ρότορα."},
    "ASTRAS ΦΡΕΖΑ ΥΨΗΛΗΣ ΙΣΧΥΟΣ 2.50M": {"cat": "Φρέζες Astras", "series": "Υψηλής Ισχύος", "hp": "90-140", "price": 7250.00, "info": "Πλάτος 2.50m — 90-140 HP — Κιβώτιο 4 ταχ.", "desc": "Υπερβαρέως τύπου φρέζα υψηλής ισχύος ASTRAS πλάτους 2.50m με σασμάν 4 ταχυτήτων για απαιτητικές εδαφικές συνθήκες."},
    "ASTRAS ΦΡΕΖΑ ΥΨΗΛΗΣ ΙΣΧΥΟΣ 2.80M": {"cat": "Φρέζες Astras", "series": "Υψηλής Ισχύος", "hp": "110-150", "price": 7900.00, "info": "Πλάτος 2.80m — 110-150 HP — Κιβώτιο 4 ταχ.", "desc": "Υπερβαρέως τύπου φρέζα υψηλής ισχύος ASTRAS πλάτους 2.80m με σασμάν 4 ταχυτήτων για απαιτητικές εδαφικές συνθήκες."},

    # ==========================================================================
    # 13. GEOTRACK (ΧΩΡΙΣ ΤΙΜΗ ΚΑΤΑΛΟΓΟΥ -> 0.00€ ΓΙΑ ΣΥΜΠΛΗΡΩΣΗ ΣΤΗΝ ΠΡΟΣΦΟΡΑ)
    # ==========================================================================
    "GEOTRACK LIGHT (7-13 ΣΤΑΒΑΡΙΑ)": {"cat": "Geotrack", "series": "Καλλιεργητές Light", "hp": "35-65", "price": 0.00, "info": "Πλάτος 1.40m–2.60m — 35-65 HP — Σταθερός", "desc": "Αναρτώμενος καλλιεργητής ελαφρού τύπου GEOTRACK LIGHT (7 έως 13 σταβάρια, πλάτος 1.40m–2.60m) με σπειροειδή ελατήρια."},
    "GEOTRACK V-SIR (9-15 ΣΤΑΒΑΡΙΑ)": {"cat": "Geotrack", "series": "Καλλιεργητές V-SIR", "hp": "55-95", "price": 0.00, "info": "Πλάτος 2.00m–3.30m — 55-95 HP — Διπλό ελατήριο", "desc": "Καλλιεργητής μεσαίου-βαρέου τύπου GEOTRACK V-SIR (9 έως 15 σταβάρια, πλάτος 2.00m–3.30m) με σύστημα διπλού ελατηρίου."},
    "GEOTRACK HERCULES (11-21 ΣΤΑΒΑΡΙΑ)": {"cat": "Geotrack", "series": "Καλλιεργητές Hercules", "hp": "85-180", "price": 0.00, "info": "Πλάτος 2.50m–4.80m — Σταθερός ή Υδρ. Αναδιπλούμενος", "desc": "Βαρέως τύπου καλλιεργητής GEOTRACK HERCULES (11 έως 21 σταβάρια, πλάτος 2.50m–4.80m) με διπλά ελατήρια και οδοντωτό κύλινδρο."},
    "GEOTRACK POWER (15-29 ΣΤΑΒΑΡΙΑ)": {"cat": "Geotrack", "series": "Καλλιεργητές Power", "hp": "130-300", "price": 0.00, "info": "Πλάτος 3.50m–6.20m — Υδραυλικά αναδιπλούμενος", "desc": "Υπερβαρέως τύπου υδραυλικά αναδιπλούμενος καλλιεργητής GEOTRACK POWER (15 έως 29 σταβάρια, πλάτος 3.50m–6.20m)."},
    "GEOTRACK RIPPER PTK (5-9 ΣΤΑΒΑΡΙΑ)": {"cat": "Geotrack", "series": "Υπεδάφια Ripper PTK", "hp": "90-280", "price": 0.00, "info": "5–9 σταβάρια — Βάθος έως 60cm — Υδρ. διπλός κύλινδρος", "desc": "Υπεδάφιος καλλιεργητής (Ripper) βαρέως τύπου GEOTRACK PTK (5 έως 9 σταβάρια) με βάθος εργασίας έως 60 εκ. και υδραυλικό διπλό οδοντωτό κύλινδρο."},
    "GEOTRACK SH-TR (3.50M-6.00M)": {"cat": "Geotrack", "series": "Προετοιμαστές Εδάφους SH-TR", "hp": "110-240", "price": 0.00, "info": "Πλάτος 3.50m–6.00m — Υδραυλικά αναδιπλούμενος", "desc": "Συνδυαστικός προετοιμαστής σποροκλίνης GEOTRACK SH-TR πλάτους 3.50m–6.00m με πολλαπλές σειρές ελατηρίων, ισοπεδωτικά ελάσματα και κυλίνδρους."},
    "GEOTRACK ΚΥΛΙΝΔΡΟΣ CAMBRIDGE": {"cat": "Geotrack", "series": "Κύλινδροι Εδάφους", "hp": "60-180", "price": 0.00, "info": "Πλάτος 2.50m–6.40m — Σταθερός ή Αναδιπλούμενος", "desc": "Κύλινδρος διάσπασης βώλων και συμπίεσης εδάφους GEOTRACK (οδοντωτός ή Cambridge) πλάτους 2.50m–6.40m."},
    "GEOTRACK ΙΣΟΠΕΔΩΤΗΣ (2.00M-3.50M)": {"cat": "Geotrack", "series": "Ισοπεδωτές Χώματος", "hp": "50-130", "price": 0.00, "info": "Πλάτος 2.00m–3.50m — Υδραυλική κλίση/περιστροφή", "desc": "Αναρτώμενος ισοπεδωτής χώματος βαρέως τύπου GEOTRACK πλάτους 2.00m–3.50m με υδραυλική ρύθμιση κλίσης και γωνίας."},
    "GEOTRACK ΑΝΑΡΤΩΜΕΝΟΣ ΚΟΥΒΑΣ": {"cat": "Geotrack", "series": "Κουβάδες & Πλατφόρμες", "hp": "35-100", "price": 0.00, "info": "Πλάτος 1.50m–2.20m — Υδραυλική ανατροπή", "desc": "Αναρτώμενος κουβάς μεταφοράς/φόρτωσης GEOTRACK πλάτους 1.50m–2.20m με υδραυλικό έμβολο ανατροπής."},
    "GEOTRACK ΠΛΑΤΦΟΡΜΑ ΜΕΤΑΦΟΡΑΣ": {"cat": "Geotrack", "series": "Κουβάδες & Πλατφόρμες", "hp": "40-100", "price": 0.00, "info": "Πλάτος 2.00m–3.00m — Ωφέλιμο φορτίο 1.200 kg", "desc": "Αναρτώμενη πλατφόρμα μεταφοράς κιβωτίων και αγροτικών εφοδίων GEOTRACK 2.00m–3.00m (φορτίο έως 1.200 kg)."},
    "GEOTRACK ΣΤΕΛΕΧΟΚΟΠΤΗΣ + ΠΛΕΥΡΙΚΟ": {"cat": "Geotrack", "series": "Στελεχοκόπτες", "hp": "40-90", "price": 0.00, "info": "Πλάτος 1.40m–1.95m — Υδραυλικό πλευρικό στροφείο", "desc": "Στελεχοκόπτης βαρέως τύπου GEOTRACK (1.40m–1.95m) με υδραυλικό πλευρικό στροφείο και αισθητήρα αποφυγής κορμών."},
    "GEOTRACK ΠΕΤΡΟΣΥΛΛΕΚΤΗΣ (1.40M-1.80M)": {"cat": "Geotrack", "series": "Πετροσυλλέκτες & Κλαδοσυλλέκτες", "hp": "65-110", "price": 0.00, "info": "Πλάτος 1.40m–1.80m — Υδραυλική εκκένωση", "desc": "Πετροσυλλέκτης αγρών GEOTRACK πλάτους 1.40m–1.80m με υδραυλικό κάδο εκφόρτωσης."},
    "GEOTRACK ΚΛΑΔΟΣΥΛΛΕΚΤΗΣ (1.50M-1.90M)": {"cat": "Geotrack", "series": "Πετροσυλλέκτες & Κλαδοσυλλέκτες", "hp": "45-85", "price": 0.00, "info": "Πλάτος 1.50m–1.90m — Υδραυλική εκκένωση", "desc": "Αναρτώμενος κλαδοσυλλέκτης GEOTRACK πλάτους 1.50m–1.90m για συγκέντρωση και απομάκρυνση κλαδιών."},
    "GEOTRACK ΑΝΑΡΤΩΜΕΝΟ ΠΕΡΟΝΟΦΟΡΟ": {"cat": "Geotrack", "series": "Περονοφόρα", "hp": "45-100", "price": 0.00, "info": "Ανύψωση 1.500 kg — Ύψος 2.80m–3.50m", "desc": "Αναρτώμενο υδραυλικό περονοφόρο (κλαρκ) τρακτέρ GEOTRACK ανυψωτικής ικανότητας 1.500 kg και ύψους 2.80m–3.50m."},
    
    "VT00 CLASSIC (DGA80 - Z10)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 47000.00, "info": "Πλατφόρμα DGA80 μ.Αποφλοιωτές — Κεφαλή Z10 — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής ελιάς & καρπών AGROMELCA VT00 CLASSIC (πίσω τοποθέτησης) με πλατφόρμα DGA80 με αποφλοιωτές, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VT00 CLASSIC (DGA100 - Z10)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 47500.00, "info": "Πλατφόρμα DGA100 μ.Αποφλοιωτές — Κεφαλή Z10 — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής ελιάς & καρπών AGROMELCA VT00 CLASSIC (πίσω τοποθέτησης) με πλατφόρμα DGA100 με αποφλοιωτές, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VT00 CLASSIC (PNA80 - Z10)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 43000.00, "info": "Πλατφόρμα PNA80 — Κεφαλή Z10 — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής ελιάς & καρπών AGROMELCA VT00 CLASSIC (πίσω τοποθέτησης) με πλατφόρμα PNA80, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VT00 CLASSIC ΕΚΔΟΣΗ ΓΙΑ ΕΛΙΕΣ": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 45500.00, "info": "Πλατφόρμα PNA80 — +Turbo δόνηση +Τηλεσκοπικό — Κεφαλή Z10 — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής AGROMELCA VT00 CLASSIC Ειδική Έκδοση για Ελιές (+Turbo δόνηση +Τηλεσκοπικό), πλατφόρμα PNA80, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VTL (ΠΛΑΪΝΟ - Z10)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 44000.00, "info": "Πλαϊνό — Κεφαλή Z10 — Joystick Cobra", "desc": "Πλαϊνό δονητικό μηχάνημα συγκομιδής AGROMELCA VTL (πίσω τοποθέτησης) με κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VTL (ΠΛΑΪΝΟ ΜΕ ΥΔΡ. ΣΤΡΙΨΙΜΟ ΤΡΟΧΩΝ)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 41000.00, "info": "Πλαϊνό με υδραυλικό στρίψιμο τροχών — Κεφαλή Z10 — Joystick Cobra", "desc": "Πλαϊνό δονητικό μηχάνημα συγκομιδής AGROMELCA VTL με υδραυλικό στρίψιμο τροχών, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VTS (DGA80 - 3ΩΝ Σ.)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 35000.00, "info": "Πλατφόρμα DGA80 μ.Αποφλοιωτές — Κεφαλή 3ων σημείων — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής AGROMELCA VTS (πίσω τοποθέτησης) με πλατφόρμα DGA80 με αποφλοιωτές, κεφαλή 3ων σημείων και χειριστήριο Joystick Cobra."},
    "VTS (DGA80 - Z10X)": {"cat": "Agromelca", "series": "Πίσω Τοποθέτηση", "price": 36000.00, "info": "Πλατφόρμα DGA80 μ.Αποφλοιωτές — Κεφαλή Z10X — Joystick Cobra", "desc": "Δονητικό μηχάνημα συγκομιδής AGROMELCA VTS (πίσω τοποθέτησης) με πλατφόρμα DGA80 με αποφλοιωτές, κεφαλή δόνησης Z10X και χειριστήριο Joystick Cobra."},
    "VM1 (PGA100 - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 44500.00, "info": "Πλατφόρμα PGA100 — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM1 (τοποθέτηση σε φορτωτή 4 σημείων) με πλατφόρμα PGA100, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VM1 (ΧΩΡΙΣ ΠΛΑΤΦΟΡΜΑ - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 33500.00, "info": "Χωρίς πλατφόρμα — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM1 (τοποθέτηση σε φορτωτή 4 σημείων) με κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VM1 (DGA100 - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 49500.00, "info": "Πλατφόρμα DGA100 μ.Αποφλοιωτές — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM1 (τοποθέτηση σε φορτωτή 4 σημείων) με πλατφόρμα DGA100 με αποφλοιωτές, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VM2 (PGA100 - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 48500.00, "info": "Πλατφόρμα PGA100 — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM2 (τοποθέτηση σε φορτωτή 4 σημείων) με πλατφόρμα PGA100, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VM2 (ΧΩΡΙΣ ΠΛΑΤΦΟΡΜΑ - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 37500.00, "info": "Χωρίς πλατφόρμα — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM2 (τοποθέτηση σε φορτωτή 4 σημείων) με κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "VM2 (DGA100 - Z10)": {"cat": "Agromelca", "series": "Μπροστά σε φορτωτή (4 σημεία)", "price": 53500.00, "info": "Πλατφόρμα DGA100 μ.Αποφλοιωτές — Κεφαλή Z10 — Joystick Cobra", "desc": "Εμπρόσθιο δονητικό μηχάνημα συγκομιδής AGROMELCA VM2 (τοποθέτηση σε φορτωτή 4 σημείων) με πλατφόρμα DGA100 με αποφλοιωτές, κεφαλή δόνησης Z10 και χειριστήριο Joystick Cobra."},
    "ΣΚΕΤΗ ΟΜΠΡΕΛΑ ΓΙΑ ΕΛΙΕΣ": {"cat": "Agromelca", "series": "Παρελκόμενα Agromelca", "price": 14000.00, "info": "Ομπρέλα συλλογής ελιάς — Joystick Cobra", "desc": "Ομπρέλα συλλογής ελιάς AGROMELCA με υδραυλικό άνοιγμα/κλείσιμο και χειριστήριο Joystick Cobra."},
    
    #----ID DAVID ----#
     "cat": "ID-DAVID",
        "model": "ID-REX (5 δίσκοι)",
        "desc": (
            "Καινούργιο υδραυλικό περιστροφικό κλαδευτικό μηχάνημα δέντρων με 5 δίσκους ID-DAVID τύπου ID-REX, "
            "περιλαμβάνει αυτόνομη υδραυλική μονάδα με ψυγείο λαδιού και βάση προσαρμογής.\n"
            "Το μηχάνημα διαθέτει πιστοποίηση CE και είναι σύμφωνο με όλες τις ευρωπαϊκές και ελληνικές διατάξεις."
        ),
         "cat": "ID-DAVID",
        "model": "ID-REX (6 δίσκοι)",
        "desc": (
            "Καινούργιο υδραυλικό περιστροφικό κλαδευτικό μηχάνημα δέντρων με 6 δίσκους ID-DAVID τύπου ID-REX, "
            "περιλαμβάνει αυτόνομη υδραυλική μονάδα με ψυγείο λαδιού και βάση προσαρμογής.\n"
            "Το μηχάνημα διαθέτει πιστοποίηση CE και είναι σύμφωνο με όλες τις ευρωπαϊκές και ελληνικές διατάξεις."
        ),
            "cat": "ID-DAVID",
        "model": "ID-V1 (5 δίσκοι)",
        "desc": (
            "Καινούργιο υδραυλικό περιστροφικό κλαδευτικό μηχάνημα δέντρων με 5 δίσκους ID-DAVID τύπου ID-V1, "
            "περιλαμβάνει αυτόνομη υδραυλική μονάδα με ψυγείο λαδιού και βάση προσαρμογής.\n"
            "Το μηχάνημα διαθέτει πιστοποίηση CE και είναι σύμφωνο με όλες τις ευρωπαϊκές και ελληνικές διατάξεις."
        ),
          "cat": "ID-DAVID",
        "model": "ID-V1 (6 δίσκοι)",
        "desc": (
            "Καινούργιο υδραυλικό περιστροφικό κλαδευτικό μηχάνημα δέντρων με 6 δίσκους ID-DAVID τύπου ID-V1, "
            "περιλαμβάνει αυτόνομη υδραυλική μονάδα με ψυγείο λαδιού και βάση προσαρμογής.\n"
            "Το μηχάνημα διαθέτει πιστοποίηση CE και είναι σύμφωνο με όλες τις ευρωπαϊκές και ελληνικές διατάξεις."
        ),
    "ID-DAVID ID-NAMIC CR-XS-14-D": {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-XS-14-D), μονό, γραμμή ≥ 1,50 m, 420 kg, 30 hp."},
    "ID-DAVID ID-NAMIC CR-S-14-D":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-S-14-D), μονό, γραμμή ≥ 1,85 m, 470 kg, 40 hp."},
    "ID-DAVID ID-NAMIC CR-M-14-D":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-M-14-D), μονό, γραμμή ≥ 2,45 m, 480 kg, 40 hp."},
    "ID-DAVID ID-NAMIC CR-L-14-D":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-L-14-D), μονό, γραμμή ≥ 2,90 m, 520 kg, 45 hp."},
    "ID-DAVID ID-NAMIC CR-XXS-14-P":{"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-XXS-14-P), διπλό, γραμμή 1,40–1,70 m, 500 kg, 35 hp."},
    "ID-DAVID ID-NAMIC CR-XS-14-P": {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-XS-14-P), διπλό, γραμμή 1,60–2,05 m, 520 kg, 35 hp."},
    "ID-DAVID ID-NAMIC CR-S-14-P":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-S-14-P), διπλό, γραμμή 1,95–2,60 m, 550 kg, 40 hp."},
    "ID-DAVID ID-NAMIC CR-M-14-P":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-M-14-P), διπλό, γραμμή 2,55–3,20 m, 560 kg, 45 hp."},
    "ID-DAVID ID-NAMIC CR-L-14-P":  {"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-L-14-P), διπλό, γραμμή 3,00–4,00 m, 600 kg, 50 hp."},
    "ID-DAVID ID-NAMIC CR-MAX-14-P":{"cat": "ID-DAVID", "desc": "Αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID DAVID (CR-MAX-14-P), διπλό, γραμμή 3,60–5,10 m, 720 kg, 50 hp."},      
}
    


# ΣΥΝΕΡΓΑΤΕΣ / ΕΤΑΙΡΕΙΕΣ ΑΝΑ ΠΕΡΙΟΧΗ
ATHENS_COMPANIES = ["Πετρόπουλος", "Φίλης", "Σούρτζης"]
THESSALONIKI_PARTNERS = [ 
    "Πετρόπουλος",
    "Τσιόγκα Αικατερίνη",
    "Μιμιλίδης Χρήστος",
    "Γεωργούλης Ιωάννης",
    "Τσότση Π. Χρυσάνθη",
    "Κουτζιάρης Γεώργιος & Υιοί Ο.Ε.",
    "Ταραλίδης Παντελής",]

PARTNER_ASSETS_CONFIG = {
    "Τσιόγκα Αικατερίνη": {
        "slug": "tsiogka",
        "pdf_prefix": "Tsiogka",
        "header_title": "ΤΣΙΟΓΚΑ ΑΙΚΑΤΕΡΙΝΗ",
        "header_subtitle": "ΕΜΠΟΡΙΑ ΓΕΩΡΓΙΚΩΝ ΜΗΧΑΝΗΜΑΤΩΝ",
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
        "pdf_prefix": "Mimilidis",
        "header_title": "ΜΙΜΙΛΙΔΗΣ ΧΡΗΣΤΟΣ",
        "header_subtitle": "ΕΜΠΟΡΙΑ ΓΕΩΡΓΙΚΩΝ ΜΗΧΑΝΗΜΑΤΩΝ",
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
        "pdf_prefix": "Georgoulis",
        "header_title": "ΓΕΩΡΓΟΥΛΗΣ ΙΩΑΝΝΗΣ",
        "header_subtitle": "ΓΕΩΡΓΙΚΑ ΜΗΧΑΝΗΜΑΤΑ & ΑΝΤΑΛΛΑΚΤΙΚΑ",
        "city": "ΘΕΣΣΑΛΟΝΙΚΗ",
        "logo_candidates": ["georgoulis_logo.png", "georgoulis_logo.jpg", "georgoulis logo.png"],
        "sig_candidates": ["georgoulis_sig.png", "georgoulis_sig.jpg", "georgoulis_ypografh.png", "georgoulis_ypografh.jpg"],
        "footer_gr": "Γεωργούλης Ιωάννης — Εμπόριο Γεωργικών Μηχανημάτων | Θεσσαλονίκη",
        "footer_en": "Ioannis Georgoulis — Agricultural Machinery Trade | Thessaloniki, Greece",
        "color_rgb": (0.20, 0.25, 0.35),
        "accent_rgb": (0.35, 0.42, 0.55),
        "outline_style": "double_line"
    },
        "Τσότση Π. Χρυσάνθη": {
        "slug": "tsotsis",
        "pdf_prefix": "Tsotsi",
        "template_mode": "table_tsotsis",
        "logo_candidates": [
            "Tsotsi_logo.png", "Tsotsi_logo.jpg", "Tsotsi_logo.jpeg",
            "Tsotsis_logo.png", "Tsotsis_logo.jpg", "Tsotsis_logo.jpeg",
            "Τσοτση_logo.png", "Τσωτση_logo.png",
        ],
        "sig_candidates": [
            "Tsotsi_sig.png", "Tsotsi_sig.jpg", "Tsotsi_sig.jpeg",
            "Tsotsis_sig.png", "Tsotsis_sig.jpg", "Tsotsis_sig.jpeg",
            "Τσοτση_σφραγιδα.png", "Τσοτση_σφραγιδα.jpg",
            "Τσωτση_σφραγιδα.png", "Τσωτση_σφραγιδα.jpg",
        ],
        "header_title": "ΤΣΟΤΣΗ Π. ΧΡΥΣΑΝΘΗ",
        "header_subtitle": "ΑΡΔΕΥΤΙΚΑ - ΥΔΡΑΥΛΙΚΑ - ΘΕΡΜΑΝΣΗ",
        "address_line": "ΕΔΕΣΣΑ",
        "afm_doy": "069924120 - Δ.Ο.Υ. ΕΔΕΣΣΑΣ",
        "phones": "ΤΗΛ. 2381031203 - ΚΙΝ. 6974096873",
        "city": "ΕΔΕΣΣΑ",
        "doc_type_gr": "ΠΡΟΣΦΟΡΑ",
        "doc_type_en": "OFFER",
        "footer_gr": "ΤΣΟΤΣΗ Π. ΧΡΥΣΑΝΘΗ  |  ΑΡΔΕΥΤΙΚΑ - ΥΔΡΑΥΛΙΚΑ - ΘΕΡΜΑΝΣΗ  |  ΑΦΜ: 069924120 - ΔΟΥ ΕΔΕΣΣΑΣ  |  ΤΗΛ. 2381031203",
        "footer_en": "TSOTSI P. CHRYSANTHI  |  IRRIGATION - PLUMBING - HEATING  |  VAT: 069924120  |  TEL. 2381031203",
    },
    "Κουτζιάρης Γεώργιος & Υιοί Ο.Ε.": {
        "slug": "koutziaris",
        "pdf_prefix": "Koutziaris",
        "template_mode": "table_koutziaris",
        "header_title": "ΚΟΥΤΖΙΑΡΗΣ ΓΕΩΡΓΙΟΣ & ΥΙΟΙ Ο.Ε.",
        "header_subtitle": "ΕΙΣΑΓΩΓΕΣ ΤΡΑΚΤΕΡ & ΓΕΩΡΓΙΚΩΝ ΜΗΧΑΝΗΜΑΤΩΝ - SERVICE - ΑΝΤΑΛΛΑΚΤΙΚΑ",
        "address_line": "ΓΑΛΑΤΙΣΤΑ ΧΑΛΚΙΔΙΚΗΣ, Τ.Κ. 63073",
        "afm_doy": "801521597 - Δ.Ο.Υ.: ΠΟΛΥΓΥΡΟΥ",
        "phones": "ΤΗΛ.: 23710 31225, 23710 31249 - ΚΙΝ.: 6944 638708",
        "city": "ΓΑΛΑΤΙΣΤΑ",
        "doc_type_gr": "ΠΡΟΤΙΜΟΛΟΓΙΟ",
        "doc_type_en": "PROFORMA INVOICE",
        "logo_candidates": ["koutziaris_logo.png", "koutziaris_logo.jpg", "koutziaris logo.png"],
        "kubota_logo_candidates": ["kubota_logo.png", "kubota_logo.jpg", "KUBOTA ICON.png"],
        "sig_candidates": ["koutziaris_sig.png", "koutziaris_sig.jpg", "koutziaris_ypografh.png", "koutziaris_ypografh.jpg"],
        "footer_gr": "Κουτζιάρης Γεώργιος & Υιοί Ο.Ε. — Γαλάτιστα Χαλκιδικής 63073 | ΑΦΜ: 801521597",
        "footer_en": "Georgios Koutziaris & Sons G.P. — Galatista Halkidiki 63073 | VAT: 801521597",
        "color_rgb": (0.12, 0.42, 0.20),
        "accent_rgb": (0.90, 0.35, 0.05),
        "outline_style": "left_bar"
    },
    "Ταραλίδης Παντελής": {
        "slug": "taralidis",
        "pdf_prefix": "Taralidis",
        "template_mode": "table_taralidis",
        "header_title": "ΤΑΡΑΛΙΔΗΣ ΠΑΝΤΕΛΗΣ",
        "header_subtitle": "ΕΜΠΟΡΙΑ ΓΕΩΡΓΙΚΩΝ ΜΗΧΑΝΗΜΑΤΩΝ",
        "address_line": "ΕΔΡΑ: ΛΕΩΦ. ΞΕΝΙΤΙΔΗ 3 - ΑΡΙΔΑΙΑ",
        "afm_doy": "029456490 - Δ.Ο.Υ. ΑΡΙΔΑΙΑΣ",
        "phones": "ΤΗΛ.: 2384022269",
        "city": "ΑΡΙΔΑΙΑ",
        "doc_type_gr": "ΠΡΟΤΙΜΟΛΟΓΙΟ",
        "doc_type_en": "PROFORMA INVOICE",
        "logo_candidates": ["taralidis_logo.png", "taralidis_logo.jpg", "taralidis logo.png"],
        "sig_candidates": ["taralidis_sig.png", "taralidis_sig.jpg", "taralidis_ypografh.png", "taralidis_ypografh.jpg"],
        "footer_gr": "Ταραλίδης Παντελής — Λεωφ. Ξενιτίδη 3, Αριδαία | ΑΦΜ: 029456490",
        "footer_en": "Pantelis Taralidis — 3 Xenitidi Ave., Aridaia | VAT: 029456490",
        "color_rgb": (0.18, 0.24, 0.38),
        "accent_rgb": (0.35, 0.42, 0.58),
        "outline_style": "double_line"
    },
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
    return ("CAB" in combined) or ("ΚΑΜΠΙΝ" in combined) or ("NQ" in model_key.upper()) or (model_key.upper().endswith("Q"))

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
            f"2 μνήμες στροφών και σύστημα σταθεροποίησης στροφών. Με θάλαμο ασφαλείας εγκεκριμένου τύπου.",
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
            f"Ένα καινούριο και αμεταχείριστο γεωργικό ελκυστήρα KUBOTA {model_key} με θάλαμο ασφαλείας, ισχύος {hp_gr}. "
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
def _build_implements_text_by_style(style_key, model_key, item_data, is_en=False):
    cat = item_data.get("cat", "")
    series = item_data.get("series", "")
    hp = item_data.get("hp", "")
    info = item_data.get("info", "")
    base_desc = item_data.get("desc", "").rstrip(".")

    is_sprayer = ("Ψεκαστικ" in cat) or ("Νεφελοψεκαστικ" in cat) or ("Θειωτήρ" in cat)
    is_trailed = ("Συρόμεν" in series) or ("Συρόμεν" in base_desc)

    # 1. ΠΕΤΡΟΠΟΥΛΟΣ (Επίσημο, αναλυτικό & τεχνικά ακριβές στυλ)
    if style_key == "petropoulos":
        if is_en:
            lines = [
                f"A brand new and unused agricultural machine {model_key} ({cat} — {series}).",
                f"• Technical Configuration: {info}.",
            ]
            if hp:
                lines.append(f"• Required Tractor Power: {hp} HP.")
            if is_sprayer:
                hitch_txt = "Trailed drawbar hitch with heavy-duty galvanized chassis" if is_trailed else "Three-point linkage frame with electrostatic powder coating"
                lines.append(f"• Chassis & Application System: {hitch_txt}, multi-stage filtration, and precision pressure/flow control.")
            else:
                lines.append("• Structure & Drivetrain: Reinforced heavy-duty steel frame, 3-point hitch linkage (Cat. I/II), and precision power transmission.")
            lines.append(f"• Description & Use: {base_desc}. Complies with all European CE safety directives.")
            return "\n".join(lines)
        else:
            intro = apply_petropoulos_numbering(
                f"Ένα καινούριο και αμεταχείριστο γεωργικό μηχάνημα {model_key} ({cat} — {series}).",
                is_en=False
            )
            lines = [
                intro,
                f"• Βασικά Τεχνικά Στοιχεία: {info}.",
            ]
            if hp:
                lines.append(f"• Απαιτούμενη Ισχύς Ελκυστήρα: {hp} HP.")
            if is_sprayer:
                chassis_txt = (
                    "Συρόμενο γαλβανισμένο σασί βαρέως τύπου με ρυθμιζόμενο άξονα και πλήρες κύκλωμα φιλτραρίσματος"
                    if is_trailed else
                    "Αναρτώμενο πλαίσιο ηλεκτροστατικής βαφής, δοχείο πλύσης χεριών και φιλτράρισμα πολλαπλών σταδίων"
                )
                lines.append(f"• Κατασκευή & Κύκλωμα Ψεκασμού: {chassis_txt}.")
            else:
                lines.append("• Κατασκευή & Μετάδοση: Ενισχυμένο πλαίσιο βαρέως τύπου, ζεύξη τριών σημείων (Κατ. Ι/ΙΙ) και προστατευτικά καλύμματα ασφαλείας.")
            lines.append(f"• Αναλυτική Περιγραφή: {base_desc}. Διαθέτει σήμανση CE και πλήρη συμμόρφωση με την ευρωπαϊκή νομοθεσία.")
            return "\n".join(lines)

    # 2. ΦΙΛΗΣ (Άμεσο, σύντομο & τεχνικό)
    if style_key == "filis":
        hp_txt = f" — Ισχύς: {hp} HP" if hp else ""
        if is_en:
            return f"Brand new and unused {model_key} ({series}), {info}{hp_txt}."
        return f"Ένα καινούριο και αμεταχείριστο {model_key} ({series}), {info}{hp_txt}."

    # 3. ΣΟΥΡΤΖΗΣ (Κλασικό, εμπορικό & περιεκτικό)
    if style_key == "sourtzis":
        hp_txt = f", για τρακτέρ {hp} HP" if hp else ""
        if is_en:
            return f"Brand new and unused agricultural machine {model_key} ({series}){hp_txt}. Specifications: {info}."
        return f"Καινούργιο και αμεταχείριστο γεωργικό μηχάνημα {model_key} της σειράς {series}{hp_txt}. Χαρακτηριστικά: {info}."

    # 4. ΤΣΙΟΓΚΑ (Δομημένο με παύλες & έμφαση στη λειτουργικότητα)
    if style_key == "tsiogka":
        hp_line = f"\n- Απαιτούμενη ισχύς: {hp} HP" if hp else ""
        if is_en:
            return (
                f"Brand new and unused {model_key} ({series}).\n"
                f"- Specifications: {info}{hp_line}\n"
                f"- Application: {base_desc}."
            )
        return (
            f"Καινούργιο και αμεταχείριστο {model_key} ({series}).\n"
            f"- Τεχνικά στοιχεία: {info}{hp_line}\n"
            f"- Εφαρμογή: {base_desc}."
        )

    # 5. ΜΙΜΙΛΙΔΗΣ (Ρέουσα παράγραφος απόδοσης & αξιοπιστίας)
    if style_key == "mimilidis":
        hp_txt = f" ({hp} HP)" if hp else ""
        if is_en:
            return f"New and unused {model_key} from the {series} series{hp_txt}, featuring {info}. {base_desc}."
        return f"Ένα καινούργιο και αμεταχείριστο {model_key} της σειράς {series}{hp_txt}, εξοπλισμένο με {info}. {base_desc}."

    # 6. ΓΕΩΡΓΟΥΛΗΣ (Διακριτό στυλ — έμφαση σε στιβαρή κατασκευή & ετοιμότητα εργασίας)
    hp_txt = f" (απαιτούμενη ισχύς {hp} HP)" if hp else ""
    if is_en:
        return f"Brand new {model_key} agricultural implement ({cat} - {series}){hp_txt}, equipped with {info}, ready for immediate field operation."
    return f"Καινούργιο γεωργικό μηχάνημα {model_key} ({cat} — {series}){hp_txt}, με εξοπλισμό {info}, έτοιμο για άμεση εργασία στο πεδίο."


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

    if company_gr == "Πετρόπουλος":
        style_key = "petropoulos"
    elif region_gr == "Θεσσαλονίκη":
        style_key = PARTNER_ASSETS_CONFIG.get(company_gr, {}).get("slug", "tsiogka")
    else:
        if company_gr == "Φίλης":
            style_key = "filis"
        else:
            style_key = "sourtzis"

    ID_NAMIC_SPECS = {
        "CR-XS-14-D": {"type_gr": "μονό", "blade": "49 cm", "row": "≥ 1,50 m", "kg": "420 kg", "hp": "30 hp", "dim": "1,20 × 0,90 × 1,30 m"},
        "CR-S-14-D":  {"type_gr": "μονό", "blade": "55 cm", "row": "≥ 1,85 m", "kg": "470 kg", "hp": "40 hp", "dim": "1,30 × 1,05 × 1,30 m"},
        "CR-M-14-D":  {"type_gr": "μονό", "blade": "55 cm", "row": "≥ 2,45 m", "kg": "480 kg", "hp": "40 hp", "dim": "1,15 × 1,60 × 1,30 m"},
        "CR-L-14-D":  {"type_gr": "μονό", "blade": "65 cm", "row": "≥ 2,90 m", "kg": "520 kg", "hp": "45 hp", "dim": "1,15 × 1,90 × 1,30 m"},
        "CR-XXS-14-P":{"type_gr": "διπλό", "blade": "49 cm", "row": "1,40–1,70 m", "kg": "500 kg", "hp": "35 hp", "dim": "1,45 × 0,80 × 1,30 m"},
        "CR-XS-14-P": {"type_gr": "διπλό", "blade": "49 cm", "row": "1,60–2,05 m", "kg": "520 kg", "hp": "35 hp", "dim": "1,20 × 1,00 × 1,30 m"},
        "CR-S-14-P":  {"type_gr": "διπλό", "blade": "55 cm", "row": "1,95–2,60 m", "kg": "550 kg", "hp": "40 hp", "dim": "1,30 × 1,35 × 1,30 m"},
        "CR-M-14-P":  {"type_gr": "διπλό", "blade": "55 cm", "row": "2,55–3,20 m", "kg": "560 kg", "hp": "45 hp", "dim": "1,15 × 1,90 × 1,30 m"},
        "CR-L-14-P":  {"type_gr": "διπλό", "blade": "65 cm", "row": "3,00–4,00 m", "kg": "600 kg", "hp": "50 hp", "dim": "1,15 × 2,20 × 1,30 m"},
        "CR-MAX-14-P":{"type_gr": "διπλό", "blade": "65 cm", "row": "3,60–5,10 m", "kg": "720 kg", "hp": "50 hp", "dim": "1,15 × 2,85 × 1,30 m"},
    }

    for code, sp in ID_NAMIC_SPECS.items():
        if code in str(model_key):
            if style_key == "petropoulos":
                base = (
                    f"Ένα καινούργιο και αμεταχείριστο αναρτώμενο πολυμηχάνημα μηχανικής ζιζανιοκτονίας "
                    f"εργοστασίου κατασκευής ID DAVID Ισπανίας. Τύπου ID NAMIC ({code}), {sp['type_gr']} για "
                    f"κατεργασία πάνω στην γραμμή, με σύστημα αυτόματης ευαισθησίας με επαγωγικό αισθητήρα. "
                    f"Ελάχιστη απαιτούμενη ισχύς {sp['hp']}."
                )
            elif style_key == "filis":
                base = (
                    f"Πολυμηχάνημα μηχανικής ζιζανιοκτονίας ID-DAVID, σειρά ID-NAMIC (κωδικός: {code}) — "
                    f"καινούργιο, αμεταχείριστο, ισπανικής κατασκευής. Αναρτώμενο {sp['type_gr']} για εργασία "
                    f"επί της γραμμής, εξοπλισμένο με σύστημα αυτόματης ευαισθησίας/επαγωγικό αισθητήρα και "
                    f"υδραυλική ρύθμιση (MyFlow).\n"
                    f"Πλάτος γραμμής: {sp['row']} | Λεπίδα: {sp['blade']} | Βάρος: {sp['kg']} | "
                    f"Διαστάσεις (Μ×Π×Υ): {sp['dim']} | Ελάχιστη ισχύς: {sp['hp']}."
                )
            elif style_key == "sourtzis":
                base = (
                    f"Καινούριο αναρτώμενο μηχάνημα μηχανικής καταπολέμησης ζιζανίων ID-DAVID ID-NAMIC {code} "
                    f"(Ισπανίας), {sp['type_gr']} για κατεργασία στη σειρά. Διαθέτει επαγωγικό αισθητήρα αυτόματης "
                    f"ευαισθησίας και προορίζεται για γραμμές {sp['row']} (ελάχιστη ισχύς τρακτέρ {sp['hp']}, βάρος {sp['kg']})."
                )
            else:
                base = item_data.get("desc", "")

            if has_front_linkage:
                base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
            if include_extras_block:
                base += f"\n{get_includes_block_text(False, is_en=is_en)}"
            return base        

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

    # --- ΝΕΕΣ ΚΑΤΗΓΟΡΙΕΣ (ARCADIATERRA, MASCHIO, ΦΡΕΖΕΣ ASTRAS, GEOTRACK) ---
    new_cats = {
        "Agromelca",
        "Ψεκαστικά ArcadiaTerra",
        "Νεφελοψεκαστικά ArcadiaTerra",
        "Καταστροφείς ArcadiaTerra",
        "Θρυμματιστές ArcadiaTerra",
        "Λιπασματοδιανομείς ArcadiaTerra",
        "Θειωτήρες ArcadiaTerra",
        "Χορτοσυλλέκτες ArcadiaTerra",
        "Καλλιεργητές & Ripper ArcadiaTerra",
        "Ειδικά Μηχανήματα ArcadiaTerra",
        "Φρέζες Maschio",
        "Φρέζες Astras",
        "Geotrack",
    }
    if cat_name in new_cats:
        base = _build_implements_text_by_style(style_key, model_key, item_data, is_en=is_en)
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Φορτωτές Tenias":
        if is_en:
            base = f"A brand new and unused mounted front loader TENIAS {model_key} with 2.00m bucket for Kubota M5092."
        else:
            base = f"Ένα καινούργιο και αμεταχείριστο αναρτώμενο φορτωτή TENIAS {model_key} με κουβά 2.00μ για το Kubota M5092."
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Ενσιροδιανομείς Strautmann":
        if is_en:
            base = f"A brand new and unused diet feeder / mixer wagon STRAUTMANN {model_key}, 12 cubic meters with discharge door and bedding blower."
        else:
            base = f"Ένα καινούργιο και αμεταχείριστο ενσιροδιανομέα STRAUTMANN {model_key}, δώδεκα κυβικών με πόρτα αδειάσματος και κανόνι στρωσίματος."
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(False, is_en=is_en)}"
        return base

    if cat_name == "Τρακτέρ" and is_narrow_tractor(model_key, item_data):
        has_cab = is_cab_model(model_key, item_data)
        hp_gr = format_hp_gr(hp_val) if hp_val != "" else ""
        base = _build_narrow_text_by_style(style_key, model_key, hp_val, hp_gr, has_cab, is_en=is_en)

        if "LP" in model_key.upper():
            if is_en:
                for old_cab in [
                    "equipped with an approved safety cabin with A/C",
                    "with an approved safety cabin",
                    "with safety cabin",
                    "with cab",
                ]:
                    if old_cab in base:
                        base = base.replace(old_cab, "equipped with a low-profile safety cab (Low Profile) with A/C", 1)
                        break
                else:
                    base = base.replace(model_key, f"{model_key} (with low-profile safety cab)", 1)
            else:
                for old_cab in [
                    "με θάλαμο ασφαλείας (καμπίνα) με A/C",
                    "με κλειστό θάλαμο ασφαλείας (καμπίνα)",
                    "με θάλαμο ασφαλείας (καμπίνα)",
                    "με θάλαμο ασφαλείας",
                    "με καμπίνα",
                ]:
                    if old_cab in base:
                        base = base.replace(old_cab, "με χαμηλού προφίλ θάλαμο ασφαλείας (Low Profile) με A/C", 1)
                        break
                else:
                    base = base.replace(model_key, f"{model_key} (με χαμηλού προφίλ θάλαμο ασφαλείας)", 1)

        if t_category:
            base += (f" It is category {t_category}." if is_en else f" Είναι κατηγορίας {t_category}.")
        if has_front_linkage:
            base += f" {get_front_linkage_text(company_gr, is_en=is_en)}"
        if include_extras_block:
            base += f"\n{get_includes_block_text(has_cab, is_en=is_en)}"
        return base

    # --- ΓΕΝΙΚΗ ΑΥΤΟΜΑΤΗ ΠΕΡΙΓΡΑΦΗ ΓΙΑ ΤΑ ΥΠΟΛΟΙΠΑ ΜΟΝΤΕΛΑ ---
    has_cab_general = is_cab_model(model_key, item_data)

    if is_en:
        if cat_name == "Τρακτέρ":
            hp_str = f"with a diesel engine stage V, power of {hp_val} HP" if hp_val else ""
            cab_or_rops_en = "equipped with an approved safety cabin with A/C" if has_cab_general else "equipped with an approved safety roll-bar"
            text = f"A brand new and unused agricultural tractor manufactured by KUBOTA Japan type {model_key} {hp_str}, {cab_or_rops_en}. "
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
            text += f"\n{get_includes_block_text(has_cab_general, is_en=True)}"
    else:
        if cat_name == "Τρακτέρ":
            hp_str = f"με κινητήρα diesel stage V, ισχύος {hp_val} HP" if hp_val else ""
            cab_or_rops_gr = "με θάλαμο ασφαλείας (καμπίνα) με A/C" if has_cab_general else "και θάλαμο ασφαλείας εγκεκριμένου τύπου"
            text = f"Ένα καινούριο και αμεταχείριστό γεωργικό ελκυστήρα εργοστασίου κατασκευής KUBOTA Ιαπωνίας τύπου {model_key} {hp_str} {cab_or_rops_gr}. "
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
            text += f"\n{get_includes_block_text(has_cab_general, is_en=False)}"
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
    fallback_reg, fallback_bld = get_greek_fonts()

    if company in ["Πετρόπουλος", "Petropoulos", "Γεωργούλης Ιωάννης"]:
        if 'WinTimes' in registered:
            return 'WinTimes', 'WinTimes-Bold'
        if 'WinArial' in registered:
            return 'WinArial', 'WinArial-Bold'
        return fallback_reg, fallback_bld
    elif company in ["Φίλης", "Filis", "Τσιόγκα Αικατερίνη"]:
        if 'WinArial' in registered:
            return 'WinArial', 'WinArial-Bold'
        if 'WinTimes' in registered:
            return 'WinTimes', 'WinTimes-Bold'
        return fallback_reg, fallback_bld
    else:
        if 'WinVerdana' in registered:
            return 'WinVerdana', 'WinVerdana-Bold'
        if 'WinArial' in registered:
            return 'WinArial', 'WinArial-Bold'
        if 'WinTimes' in registered:
            return 'WinTimes', 'WinTimes-Bold'
        return fallback_reg, fallback_bld

if "cart" not in st.session_state:
    st.session_state.cart = []

def find_asset_file(filename):
    if not filename:
        return None
    for folder in [".", "assets", "images", "logos", "stamps"]:
        candidate = os.path.join(folder, filename)
        if os.path.exists(candidate):
            return candidate
    return None

def get_greek_fonts():
    font_pairs = [
        ("DejaVuSans", "DejaVuSans.ttf", "DejaVuSans-Bold", "DejaVuSans-Bold.ttf"),
        ("Arial", "arial.ttf", "Arial-Bold", "arialbd.ttf"),
        ("Calibri", "calibri.ttf", "Calibri-Bold", "calibrib.ttf"),
    ]
    search_dirs = [".", "fonts", r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu"]
    for reg_name, reg_file, bld_name, bld_file in font_pairs:
        reg_path = None
        bld_path = None
        for d in search_dirs:
            r_cand = os.path.join(d, reg_file)
            b_cand = os.path.join(d, bld_file)
            if os.path.exists(r_cand):
                reg_path = r_cand
            if os.path.exists(b_cand):
                bld_path = b_cand
        if reg_path:
            try:
                if reg_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(reg_name, reg_path))
                if bld_path and bld_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(bld_name, bld_path))
                return reg_name, (bld_name if bld_path else reg_name)
            except Exception:
                pass
    return "Helvetica", "Helvetica-Bold"

def _generate_tabular_partner_pdf(
    pdf_filename,
    p_cfg,
    client_data,
    seller_data,
    cart_items,
    is_english,
    offer_date,
    partner_assets,
    vat_rate=0.13
):
    c = canvas.Canvas(pdf_filename, pagesize=A4)
    width, height = A4
    font_reg, font_bld = get_company_fonts(p_cfg["header_title"])
    mode = p_cfg["template_mode"]
    p_logo = partner_assets.get("logo")
    p_sig = partner_assets.get("sig")

    # Χρώματα ανά συνεργάτη
    TSOTSIS_GREEN = colors.HexColor("#0b6143")
    TSOTSIS_LIGHT = colors.HexColor("#e2eee9")
    TSOTSIS_LIGHT_ALT = colors.HexColor("#edf5f2")
    TSOTSIS_BORDER = colors.HexColor("#b5c9c1")

    KOUTZ_DARK = colors.HexColor("#1f2937")
    KOUTZ_ORANGE = colors.HexColor("#d9531e")
    KOUTZ_BG = colors.HexColor("#fff7ed")

    TARA_NAVY = colors.HexColor("#1e293b")
    TARA_SLATE = colors.HexColor("#475569")
    TARA_BG = colors.HexColor("#f1f5f9")

    def draw_box(x, y_top, w, h, fill_rgb=None, stroke_w=0.8, fill_color=None, stroke_color=None):
        c.saveState()
        c.setLineWidth(stroke_w)
        if stroke_color:
            c.setStrokeColor(stroke_color)
        else:
            c.setStrokeColorRGB(0.15, 0.15, 0.15)
        if fill_color:
            c.setFillColor(fill_color)
            c.rect(x, y_top - h, w, h, stroke=1, fill=1)
        elif fill_rgb:
            c.setFillColorRGB(*fill_rgb)
            c.rect(x, y_top - h, w, h, stroke=1, fill=1)
        else:
            c.rect(x, y_top - h, w, h, stroke=1, fill=0)
        c.restoreState()

    afm_doy_client = f"{client_data.get('afm', '')} / {client_data.get('doy', '')}".strip(" /")
    y = height - 38

    # ==========================================================================
    # 1. ΤΣΩΤΣΗΣ (Πράσινο Banner Κορυφής + 6στήλος Πίνακας)
    # ==========================================================================
    if mode == "table_tsotsis":
        banner_h = 46
        c.saveState()
        c.setFillColor(TSOTSIS_GREEN)
        c.rect(45, y - banner_h, width - 90, banner_h, stroke=0, fill=1)
        c.restoreState()

        if p_logo and os.path.exists(p_logo):
            c.drawImage(p_logo, 52, y - 42, width=105, height=38, preserveAspectRatio=True, mask='auto')
            x_hdr = 165
        else:
            x_hdr = 54

        c.saveState()
        c.setFillColor(colors.white)
        c.setFont(font_bld, 13.5)
        c.drawString(x_hdr, y - 20, p_cfg["header_title"])
        c.setFont(font_bld, 8.5)
        c.drawString(x_hdr, y - 34, p_cfg["header_subtitle"])
        c.restoreState()
        y -= (banner_h + 14)

        info_rows = [
            ("Διεύθυνση" if not is_english else "Address", p_cfg["address_line"]),
            ("Α.Φ.Μ. / Δ.Ο.Υ." if not is_english else "VAT / Tax Office", p_cfg["afm_doy"]),
            ("Τηλέφωνα" if not is_english else "Phones", seller_data.get("phone") or p_cfg["phones"]),
        ]
        for lbl, val in info_rows:
            c.saveState()
            c.setFillColor(TSOTSIS_GREEN)
            c.setFont(font_bld, 8.5)
            c.drawString(52, y - 10, lbl)
            c.setFillColor(colors.HexColor("#1a1a1a"))
            c.setFont(font_reg, 8.5)
            c.drawString(165, y - 10, val)
            c.restoreState()
            y -= 15
        y -= 18

        c.saveState()
        c.setFillColor(TSOTSIS_GREEN)
        c.setFont(font_bld, 16)
        c.drawString(52, y - 22, p_cfg["doc_type_en"] if is_english else p_cfg["doc_type_gr"])

        c.setFillColor(colors.HexColor("#1a1a1a"))
        lbl_date = "Ημερομηνία: " if not is_english else "Date: "
        lbl_place = "Τόπος: " if not is_english else "Place: "
        lbl_num = "Αρ. προσφοράς: " if not is_english else "Offer No.: "

        r_edge = width - 50
        c.setFont(font_reg, 8.5)
        c.drawRightString(r_edge, y - 6, offer_date.strftime('%d/%m/%Y'))
        w_d = c.stringWidth(offer_date.strftime('%d/%m/%Y'), font_reg, 8.5)
        c.setFont(font_bld, 8.5)
        c.drawRightString(r_edge - w_d, y - 6, lbl_date)

        c.setFont(font_reg, 8.5)
        c.drawRightString(r_edge, y - 18, p_cfg['city'])
        w_p = c.stringWidth(p_cfg['city'], font_reg, 8.5)
        c.setFont(font_bld, 8.5)
        c.drawRightString(r_edge - w_p, y - 18, lbl_place)

        c.setFont(font_reg, 8.5)
        c.drawRightString(r_edge, y - 30, "_______")
        w_n = c.stringWidth("_______", font_reg, 8.5)
        c.setFont(font_bld, 8.5)
        c.drawRightString(r_edge - w_n, y - 30, lbl_num)

        c.setStrokeColor(TSOTSIS_GREEN)
        c.setLineWidth(1.4)
        c.line(45, y - 37, width - 45, y - 37)
        c.restoreState()
        y -= 52

        c_rows = [
            ("Προς:" if not is_english else "To:", client_data.get("name", "")),
            ("Διεύθυνση:" if not is_english else "Address:", client_data.get("address", "")),
            ("Α.Φ.Μ. / Δ.Ο.Υ.:" if not is_english else "VAT / Tax Office:", afm_doy_client),
            ("Τηλέφωνο:" if not is_english else "Phone:", client_data.get("mobile", "")),
        ]
        for lbl, val in c_rows:
            draw_box(45, y, 105, 19, fill_color=TSOTSIS_LIGHT, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
            draw_box(150, y, width - 195, 19, fill_color=colors.white, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
            c.saveState()
            c.setFillColor(TSOTSIS_GREEN)
            c.setFont(font_bld, 8.5)
            c.drawString(52, y - 13, lbl)
            c.setFillColor(colors.HexColor("#1a1a1a"))
            c.setFont(font_reg, 8.5)
            c.drawString(157, y - 13, val)
            c.restoreState()
            y -= 19
        y -= 16

    # ==========================================================================
    # 2. ΚΟΥΤΖΙΑΡΗΣ (Κεντρικό Συμμετρικό Header + Πορτοκαλί Kubota + Δίπλα-δίπλα Κάρτες)
    # ==========================================================================
    elif mode == "table_koutziaris":
        if p_logo and os.path.exists(p_logo):
            c.drawImage(p_logo, 45, y - 54, width=65, height=54, preserveAspectRatio=True, mask='auto')
        kubota_logo = None
        for cand in p_cfg.get("kubota_logo_candidates", []):
            kubota_logo = find_asset_file(cand)
            if kubota_logo:
                break
        if kubota_logo:
            c.drawImage(kubota_logo, width - 105, y - 54, width=60, height=54, preserveAspectRatio=True, mask='auto')

        c.saveState()
        c.setFillColor(KOUTZ_DARK)
        c.setFont(font_bld, 13)
        c.drawCentredString(width / 2.0, y - 14, p_cfg["header_title"])
        c.setFillColor(KOUTZ_ORANGE)
        c.setFont(font_bld, 8.2)
        c.drawCentredString(width / 2.0, y - 27, p_cfg["header_subtitle"])
        c.setFillColor(colors.HexColor("#333333"))
        c.setFont(font_reg, 8.0)
        c.drawCentredString(width / 2.0, y - 39, f"{p_cfg['address_line']}  |  Α.Φ.Μ.: {p_cfg['afm_doy']}")
        c.drawCentredString(width / 2.0, y - 50, seller_data.get("phone") or p_cfg["phones"])

        c.setStrokeColor(KOUTZ_ORANGE)
        c.setLineWidth(2.0)
        c.line(45, y - 60, width - 45, y - 60)
        c.restoreState()
        y -= 72

        # Δίπλα-δίπλα κάρτες: Αριστερά Πελάτης (62%), Δεξιά Στοιχεία Εγγράφου (36%)
        left_w = 310
        right_w = (width - 90) - left_w - 10
        card_h = 64

        c.saveState()
        c.setFillColor(KOUTZ_BG)
        c.setStrokeColor(KOUTZ_ORANGE)
        c.setLineWidth(0.9)
        c.roundRect(45, y - card_h, left_w, card_h, 5, stroke=1, fill=1)

        c.setFillColor(colors.white)
        c.setStrokeColor(KOUTZ_DARK)
        c.roundRect(45 + left_w + 10, y - card_h, right_w, card_h, 5, stroke=1, fill=1)

        # Αριστερή κάρτα (Πελάτης)
        c.setFillColor(KOUTZ_ORANGE)
        c.setFont(font_bld, 8.5)
        c.drawString(53, y - 13, "ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ" if not is_english else "CUSTOMER DETAILS")
        c.setFillColor(colors.black)
        c.setFont(font_bld, 8.8)
        c.drawString(53, y - 26, client_data.get("name", ""))
        c.setFont(font_reg, 8.2)
        c.drawString(53, y - 38, f"{'Δ/νση' if not is_english else 'Addr.'}: {client_data.get('address', '')}")
        c.drawString(53, y - 50, f"{'ΑΦΜ / ΔΟΥ' if not is_english else 'VAT / Tax'}: {afm_doy_client}   |   {'Τηλ.' if not is_english else 'Tel.'}: {client_data.get('mobile', '')}")

        # Δεξιά κάρτα (Προτιμολόγιο)
        rx = 45 + left_w + 18
        c.setFillColor(KOUTZ_DARK)
        c.setFont(font_bld, 11)
        c.drawString(rx, y - 16, p_cfg["doc_type_en"] if is_english else p_cfg["doc_type_gr"])
        c.setFont(font_reg, 8.3)
        c.drawString(rx, y - 32, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")
        c.drawString(rx, y - 45, f"{'Τόπος' if not is_english else 'Place'}: {p_cfg['city']}")
        c.restoreState()
        y -= (card_h + 16)

    # ==========================================================================
    # 3. ΤΑΡΑΛΙΔΗΣ (Ατσάλινο Navy-Slate Header + Στρογγυλεμένο Πλαίσιο + Zebra Rows)
    # ==========================================================================
    else:
        if p_logo and os.path.exists(p_logo):
            c.drawImage(p_logo, 45, y - 52, width=85, height=52, preserveAspectRatio=True, mask='auto')
            x_hdr = 138
        else:
            x_hdr = 45

        c.saveState()
        c.setFillColor(TARA_NAVY)
        c.setFont(font_bld, 13.5)
        c.drawString(x_hdr, y - 14, p_cfg["header_title"])
        c.setFillColor(TARA_SLATE)
        c.setFont(font_bld, 8.8)
        c.drawString(x_hdr, y - 27, p_cfg["header_subtitle"])
        c.setFillColor(colors.HexColor("#222222"))
        c.setFont(font_reg, 8.2)
        c.drawString(x_hdr, y - 39, p_cfg["address_line"])
        c.drawString(x_hdr, y - 50, f"{seller_data.get('phone') or p_cfg['phones']}  |  Α.Φ.Μ. {p_cfg['afm_doy']}")

        # Δεξιά: Σκουρόχρωμο κουτί τίτλου εγγράφου & ημερομηνίας
        badge_w = 155
        badge_h = 52
        bx = width - 45 - badge_w
        c.setFillColor(TARA_NAVY)
        c.rect(bx, y - badge_h, badge_w, badge_h, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(font_bld, 11.5)
        c.drawCentredString(bx + badge_w / 2.0, y - 18, p_cfg["doc_type_en"] if is_english else p_cfg["doc_type_gr"])
        c.setFont(font_reg, 8.3)
        c.drawCentredString(bx + badge_w / 2.0, y - 32, f"{'Ημ/νία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")
        c.drawCentredString(bx + badge_w / 2.0, y - 44, f"{'Τόπος' if not is_english else 'Place'}: {p_cfg['city']}")
        c.restoreState()
        y -= 64

        # Πλαίσιο πελάτη με αριστερή navy μπάρα
        c_box_h = 46
        c.saveState()
        c.setFillColor(TARA_BG)
        c.rect(45, y - c_box_h, width - 90, c_box_h, stroke=0, fill=1)
        c.setFillColor(TARA_NAVY)
        c.rect(45, y - c_box_h, 4, c_box_h, stroke=0, fill=1)
        c.setFillColor(colors.black)
        c.setFont(font_bld, 9.0)
        c.drawString(56, y - 14, f"{'ΕΠΩΝΥΜΙΑ / ΠΕΛΑΤΗΣ' if not is_english else 'CUSTOMER'}: {client_data.get('name', '')}")
        c.setFont(font_reg, 8.4)
        c.drawString(56, y - 27, f"{'ΔΙΕΥΘΥΝΣΗ' if not is_english else 'ADDRESS'}: {client_data.get('address', '')}")
        c.drawString(56, y - 40, f"{'Α.Φ.Μ. / Δ.Ο.Υ.' if not is_english else 'VAT / TAX OFFICE'}: {afm_doy_client}     |     {'ΤΗΛ.' if not is_english else 'TEL.'}: {client_data.get('mobile', '')}")
        c.restoreState()
        y -= (c_box_h + 14)

    # ==========================================================================
    # ΣΤΗΛΕΣ ΠΙΝΑΚΑ ΑΝΑ ΠΡΟΤΥΠΟ
    # ==========================================================================
    if mode == "table_tsotsis":
        col_widths = [28, 224, 38, 62, 76, 77]
        headers = (
            ["Α/Α", "ΠΕΡΙΓΡΑΦΗ ΕΙΔΟΥΣ", "Μ/Μ", "ΠΟΣΟΤΗΤΑ", "ΤΙΜΗ ΜΟΝΑΔΑΣ €", "ΚΑΘΑΡΗ ΑΞΙΑ €"]
            if not is_english else
            ["No.", "ITEM DESCRIPTION", "Unit", "QTY", "UNIT PRICE €", "NET VALUE €"]
        )
    elif mode == "table_koutziaris":
        col_widths = [30, 232, 36, 52, 75, 80]
        headers = (
            ["Α/Α", "ΕΙΔΟΣ / ΤΕΧΝΙΚΗ ΠΕΡΙΓΡΑΦΗ", "Μ/Μ", "ΠΟΣ.", "ΤΙΜΗ ΜΟΝ. €", "ΑΞΙΑ ΕΥΡΩ"]
            if not is_english else
            ["No.", "ITEM / DESCRIPTION", "Unit", "QTY", "UNIT PRICE €", "VALUE €"]
        )
    else:
        col_widths = [28, 312, 36, 54, 75]
        headers = (
            ["Α/Α", "ΠΕΡΙΓΡΑΦΗ ΕΙΔΟΥΣ", "Μ/Μ", "ΠΟΣΟΤΗΤΑ", "ΚΑΘΑΡΗ ΑΞΙΑ ΣΕ ΕΥΡΩ"]
            if not is_english else
            ["No.", "ITEM DESCRIPTION", "Unit", "QTY", "NET VALUE IN EURO"]
        )

    def draw_table_header(curr_y):
        x_cur = 45
        for w_c, h_txt in zip(col_widths, headers):
            if mode == "table_tsotsis":
                draw_box(x_cur, curr_y, w_c, 22, fill_color=TSOTSIS_GREEN, stroke_color=TSOTSIS_GREEN, stroke_w=0.6)
                c.saveState()
                c.setFillColor(colors.white)
                c.setFont(font_bld, 7.6)
                c.drawCentredString(x_cur + w_c / 2.0, curr_y - 14, h_txt)
                c.restoreState()
            elif mode == "table_koutziaris":
                draw_box(x_cur, curr_y, w_c, 22, fill_color=KOUTZ_DARK, stroke_color=KOUTZ_DARK, stroke_w=0.6)
                c.saveState()
                c.setFillColor(colors.white)
                c.setFont(font_bld, 7.6)
                c.drawCentredString(x_cur + w_c / 2.0, curr_y - 14, h_txt)
                c.restoreState()
            else:
                draw_box(x_cur, curr_y, w_c, 22, fill_color=TARA_NAVY, stroke_color=TARA_NAVY, stroke_w=0.6)
                c.saveState()
                c.setFillColor(colors.white)
                c.setFont(font_bld, 7.6)
                c.drawCentredString(x_cur + w_c / 2.0, curr_y - 14, h_txt)
                c.restoreState()
            x_cur += w_c
        return curr_y - 22

    y = draw_table_header(y)
    total_net = 0.0

    for idx, item in enumerate(cart_items, start=1):
        qty = item["qty"]
        unit_p = item["price"]
        line_net = qty * unit_p
        total_net += line_net

        desc_full = f"<b>{item['model']}</b><br/>{item['desc'].replace(chr(10), '<br/>')}"
        if item.get("opt_eq"):
            opt_lbl = "Προαιρετικός Εξοπλισμός:" if not is_english else "Optional Equipment:"
            desc_full += f"<br/><b>{opt_lbl}</b><br/>{item['opt_eq'].replace(chr(10), '<br/>')}"

        style_p = ParagraphStyle(
            name=f'TblDesc_{idx}',
            fontName=font_reg,
            fontSize=8.2,
            leading=11.5,
            alignment=TA_LEFT,
        )
        para = Paragraph(desc_full, style_p)
        desc_col_w = col_widths[1] - 10
        _, p_h = para.wrap(desc_col_w, height)
        row_h = max(36, p_h + 14)

        if y - row_h < 155:
            c.showPage()
            y = height - 45
            y = draw_table_header(y)

        x_cur = 45
        for w_c in col_widths:
            if mode == "table_tsotsis":
                draw_box(x_cur, y, w_c, row_h, fill_color=colors.white, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
            elif mode == "table_koutziaris":
                row_bg = KOUTZ_BG if idx % 2 == 0 else colors.white
                draw_box(x_cur, y, w_c, row_h, fill_color=row_bg, stroke_color=colors.HexColor("#cbd5e1"), stroke_w=0.5)
            else:
                row_bg = TARA_BG if idx % 2 == 0 else colors.white
                draw_box(x_cur, y, w_c, row_h, fill_color=row_bg, stroke_color=colors.HexColor("#94a3b8"), stroke_w=0.6)
            x_cur += w_c

        c.setFont(font_reg, 8.5)
        c.drawCentredString(45 + col_widths[0] / 2.0, y - 16, str(idx))
        para.drawOn(c, 45 + col_widths[0] + 5, y - p_h - 7)

        x_mm = 45 + col_widths[0] + col_widths[1]
        c.drawCentredString(x_mm + col_widths[2] / 2.0, y - 16, "ΤΕΜ" if not is_english else "PCS")
        x_qty = x_mm + col_widths[2]
        c.drawCentredString(x_qty + col_widths[3] / 2.0, y - 16, str(qty))

        if mode in ("table_tsotsis", "table_koutziaris"):
            x_up = x_qty + col_widths[3]
            c.drawRightString(x_up + col_widths[4] - 6, y - 16, f"{unit_p:,.2f} €")
            x_net = x_up + col_widths[4]
            c.drawRightString(x_net + col_widths[5] - 6, y - 16, f"{line_net:,.2f} €")
        else:
            x_net = x_qty + col_widths[3]
            c.drawRightString(x_net + col_widths[4] - 5, y - 15, f"{line_net:,.2f} €")

        y -= row_h

    vat_pct_int = int(round(vat_rate * 100))
    total_vat = total_net * vat_rate
    total_gross = total_net + total_vat

    if y < 165:
        c.showPage()
        y = height - 45

    if mode == "table_tsotsis":
        y -= 10
        tot_rows = [
            ("Συνολική καθαρή αξία" if not is_english else "Total Net Value", f"{total_net:,.2f} €", False),
            (f"Φ.Π.Α. {vat_pct_int}%" if not is_english else f"VAT {vat_pct_int}%", f"{total_vat:,.2f} €", False),
            ("Συνολικό ποσό προσφοράς" if not is_english else "Total Offer Amount", f"{total_gross:,.2f} €", True),
        ]
        tot_lbl_w = 165
        tot_val_w = 95
        tot_x = width - 45 - (tot_lbl_w + tot_val_w)

        for idx_t, (t_lbl, t_val, is_final) in enumerate(tot_rows):
            if is_final:
                draw_box(tot_x, y, tot_lbl_w, 20, fill_color=TSOTSIS_GREEN, stroke_color=TSOTSIS_GREEN, stroke_w=0.6)
                draw_box(tot_x + tot_lbl_w, y, tot_val_w, 20, fill_color=TSOTSIS_LIGHT, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
                c.saveState()
                c.setFillColor(colors.white)
                c.setFont(font_bld, 8.8)
                c.drawRightString(tot_x + tot_lbl_w - 8, y - 13.5, t_lbl)
                c.setFillColor(TSOTSIS_GREEN)
                c.drawRightString(tot_x + tot_lbl_w + tot_val_w - 8, y - 13.5, t_val)
                c.restoreState()
            else:
                bg_c = TSOTSIS_LIGHT if idx_t == 0 else TSOTSIS_LIGHT_ALT
                draw_box(tot_x, y, tot_lbl_w, 19, fill_color=bg_c, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
                draw_box(tot_x + tot_lbl_w, y, tot_val_w, 19, fill_color=colors.white, stroke_color=TSOTSIS_BORDER, stroke_w=0.6)
                c.saveState()
                c.setFillColor(colors.HexColor("#1a1a1a"))
                c.setFont(font_reg, 8.5)
                c.drawRightString(tot_x + tot_lbl_w - 8, y - 13, t_lbl)
                c.drawRightString(tot_x + tot_lbl_w + tot_val_w - 8, y - 13, t_val)
                c.restoreState()
            y -= 20 if is_final else 19

    elif mode == "table_koutziaris":
        y -= 10
        tot_rows = [
            ("ΚΑΘΑΡΗ ΑΞΙΑ:" if not is_english else "NET VALUE:", f"{total_net:,.2f} €", False),
            (f"Φ.Π.Α. {vat_pct_int}%:" if not is_english else f"VAT {vat_pct_int}%:", f"{total_vat:,.2f} €", False),
            ("ΓΕΝΙΚΟ ΣΥΝΟΛΟ:" if not is_english else "GRAND TOTAL:", f"{total_gross:,.2f} €", True),
        ]
        tot_lbl_w = 155
        tot_val_w = 95
        tot_x = width - 45 - (tot_lbl_w + tot_val_w)
        for t_lbl, t_val, is_final in tot_rows:
            bg = KOUTZ_ORANGE if is_final else KOUTZ_BG
            draw_box(tot_x, y, tot_lbl_w, 20, fill_color=bg, stroke_color=KOUTZ_ORANGE, stroke_w=0.7)
            draw_box(tot_x + tot_lbl_w, y, tot_val_w, 20, fill_color=bg if is_final else colors.white, stroke_color=KOUTZ_ORANGE, stroke_w=0.7)
            c.saveState()
            c.setFillColor(colors.white if is_final else colors.black)
            c.setFont(font_bld if is_final else font_reg, 8.8)
            c.drawRightString(tot_x + tot_lbl_w - 8, y - 13.5, t_lbl)
            c.drawRightString(tot_x + tot_lbl_w + tot_val_w - 8, y - 13.5, t_val)
            c.restoreState()
            y -= 20

    else:
        tot_rows = [
            ("Συνολική καθαρή αξία:" if not is_english else "Total Net Value:", f"{total_net:,.2f} €", False),
            (f"Φ.Π.Α. {vat_pct_int}%:" if not is_english else f"VAT {vat_pct_int}%:", f"{total_vat:,.2f} €", False),
            ("Συνολική αξία σε ευρώ:" if not is_english else "Total Value in Euro:", f"{total_gross:,.2f} €", True),
        ]
        lbl_w = sum(col_widths[:-1])
        val_w = col_widths[-1]
        for t_lbl, t_val, is_bold in tot_rows:
            draw_box(45, y, lbl_w, 19, fill_color=TARA_NAVY if is_bold else TARA_BG, stroke_color=TARA_NAVY, stroke_w=0.6)
            draw_box(45 + lbl_w, y, val_w, 19, fill_color=TARA_NAVY if is_bold else colors.white, stroke_color=TARA_NAVY, stroke_w=0.6)
            c.saveState()
            c.setFillColor(colors.white if is_bold else colors.black)
            c.setFont(font_bld if is_bold else font_reg, 8.8)
            c.drawRightString(45 + lbl_w - 8, y - 13, t_lbl)
            c.drawRightString(45 + lbl_w + val_w - 5, y - 13, t_val)
            c.restoreState()
            y -= 19

    y -= 22

    if mode == "table_tsotsis":
        left_w = 305
        c.saveState()
        c.setFillColor(colors.HexColor("#1a1a1a"))
        c.setFont(font_bld, 8.8)
        c.drawString(48, y - 10, "ΟΡΟΙ ΠΡΟΣΦΟΡΑΣ" if not is_english else "OFFER TERMS")

        c.setFillColor(TSOTSIS_GREEN)
        c.setFont(font_bld, 8.0)
        c.drawString(48, y - 24, "Ισχύς προσφοράς:")
        c.drawString(48, y - 37, "Τρόπος πληρωμής:")
        c.drawString(48, y - 50, "Παράδοση:")

        c.setFillColor(colors.HexColor("#1a1a1a"))
        c.setFont(font_reg, 8.0)
        c.drawString(125, y - 24, "_______________________")
        c.drawString(128, y - 37, "_______________________")
        c.drawString(96, y - 50, "_______________________")
        c.restoreState()

        note_style = ParagraphStyle(
            name='TsotsisNote',
            fontName=font_reg,
            fontSize=7.2,
            leading=9.5,
            textColor=colors.HexColor("#333333")
        )
        note_p = Paragraph(
            "*Τα περιγραφόμενα επενδυτικά αγαθά είναι καινούρια και αμεταχείριστα και διαθέτουν σήμανση, "
            "πιστοποίηση και οτιδήποτε άλλο απαιτείται από την εθνική και ενωσιακή νομοθεσία.",
            note_style
        )
        _, h_note1 = note_p.wrap(left_w, 50)
        note_p.drawOn(c, 48, y - 56 - h_note1)

        has_tractor_ts = any(
            "τρακτ" in str(it.get("cat", "")).lower() or "ελκυστ" in str(it.get("cat", "")).lower()
            for it in cart_items
        )
        if has_tractor_ts:
            note_p2 = Paragraph(
                "*Ο περιγραφόμενος γεωργικός ελκυστήρας είναι σύγχρονος, νέας τεχνολογίας και με επίπεδο ρύπων κινητήρα φάσης V.",
                note_style
            )
            _, h_note2 = note_p2.wrap(left_w, 50)
            note_p2.drawOn(c, 48, y - 60 - h_note1 - h_note2)

        sig_w = 195
        rx = width - 45 - sig_w
        c.saveState()
        c.setFillColor(colors.HexColor("#1a1a1a"))
        c.setFont(font_reg, 8.2)
        c.drawCentredString(rx + sig_w / 2.0, y - 10, "ΣΦΡΑΓΙΔΑ - ΥΠΟΓΡΑΦΗ")

        c.setStrokeColor(TSOTSIS_GREEN)
        c.setLineWidth(1.0)
        c.line(rx, y - 36, rx + sig_w, y - 36)
        c.restoreState()

        if p_sig and os.path.exists(p_sig):
            c.drawImage(p_sig, rx + 12, y - 98, width=sig_w - 24, height=60, preserveAspectRatio=True, mask='auto')
        else:
            c.saveState()
            c.setFillColor(TSOTSIS_GREEN)
            c.setFont(font_bld, 7.8)
            c.drawCentredString(rx + sig_w / 2.0, y - 47, "ΤΣΟΤΣΗ Π. ΧΡΥΣΑΝΘΗ")
            c.setFillColor(colors.HexColor("#1a1a1a"))
            c.setFont(font_reg, 7.0)
            c.drawCentredString(rx + sig_w / 2.0, y - 57, "ΑΡΔΕΥΤΙΚΑ - ΥΔΡΑΥΛΙΚΑ")
            c.drawCentredString(rx + sig_w / 2.0, y - 66, "ΘΕΡΜΑΝΣΗ")
            c.drawCentredString(rx + sig_w / 2.0, y - 75, "ΑΦΜ 069924120 - ΔΟΥ ΕΔΕΣΣΑΣ")
            c.drawCentredString(rx + sig_w / 2.0, y - 84, "ΤΗΛ. 2381031203 - ΚΙΝ. 6974096873")
            c.restoreState()
    else:
        has_tractor = any(it.get("cat") == "Τρακτέρ" for it in cart_items)
        note_st = ParagraphStyle(name='PartnerFootNote', fontName=font_reg, fontSize=7.8, leading=10.5)

        p1 = Paragraph(
            "*Τα περιγραφόμενα επενδυτικά αγαθά είναι καινούρια και αμεταχείριστα και διαθέτουν σήμανση, "
            "πιστοποίηση και οτιδήποτε άλλο απαιτείται από την εθνική και ενωσιακή νομοθεσία.",
            note_st
        )
        _, h1 = p1.wrap(width - 90, 60)
        p1.drawOn(c, 45, y - h1)
        y -= (h1 + 5)

        if has_tractor:
            p2 = Paragraph(
                "*Ο περιγραφόμενος γεωργικός ελκυστήρας είναι σύγχρονος, νέας τεχνολογίας και με επίπεδο ρύπων κινητήρα φάσης V.",
                note_st
            )
            _, h2 = p2.wrap(width - 90, 60)
            p2.drawOn(c, 45, y - h2)
            y -= (h2 + 12)
        else:
            y -= 8

        sig_x = 45 if mode == "table_koutziaris" else (width - 255)
        c.setFont(font_bld, 8.5)
        c.drawCentredString(sig_x + 105, y - 12, "ΣΦΡΑΓΙΔΑ - ΥΠΟΓΡΑΦΗ")
        if p_sig and os.path.exists(p_sig):
            c.drawImage(p_sig, sig_x + 15, y - 82, width=180, height=64, preserveAspectRatio=True, mask='auto')
        else:
            c.setFont(font_bld, 7.5)
            c.drawCentredString(sig_x + 105, y - 30, p_cfg["header_title"])
            c.setFont(font_reg, 6.8)
            c.drawCentredString(sig_x + 105, y - 41, p_cfg["header_subtitle"][:52])
            c.drawCentredString(sig_x + 105, y - 52, p_cfg["address_line"])
            c.drawCentredString(sig_x + 105, y - 63, f"Α.Φ.Μ.: {p_cfg['afm_doy']}")

    c.save()
    with open(pdf_filename, "rb") as f:
        return f.read()


# ==============================================================================
# ΔΗΜΙΟΥΡΓΙΑ PDF (ΔΙΑΦΟΡΕΤΙΚΗ ΑΡΧΙΤΕΚΤΟΝΙΚΗ ΑΝΑ ΕΤΑΙΡΕΙΑ)
# ==============================================================================
def generate_pdf_bytes(
    client_data,
    seller_data,
    cart_items,
    region,
    company,
    is_english,
    offer_date,
    partner_assets=None,
    petropoulos_stamp_path=None,
    vat_rate=0.13
):
    partner_assets = partner_assets or {}
    is_thessaloniki = (region == "Θεσσαλονίκη" and company != "Πετρόπουλος")
    company_lookup = "Τσότση Π. Χρυσάνθη" if "Τσώτσ" in company or "Τσότσ" in company else company
    p_cfg = PARTNER_ASSETS_CONFIG.get(company_lookup) if is_thessaloniki else None
    p_logo = partner_assets.get("logo")
    p_sig = partner_assets.get("sig")

    if is_thessaloniki and p_cfg:
        prefix = p_cfg["pdf_prefix"]
    elif company == "Πετρόπουλος":
        prefix = "Petropoulos"
    elif company == "Φίλης":
        prefix = "Filis"
    else:
        prefix = "Sourtzis"

    pdf_filename = f"Prosfora_{prefix}_{offer_date.strftime('%Y%m%d')}.pdf"
    if is_thessaloniki and p_cfg and p_cfg.get("template_mode", "").startswith("table_"):
        return _generate_tabular_partner_pdf(
            pdf_filename, p_cfg, client_data, seller_data, cart_items, is_english, offer_date, partner_assets, vat_rate
        )

    c = canvas.Canvas(pdf_filename, pagesize=A4)
    width, height = A4
    font_reg, font_bld = get_company_fonts(company)
    page_num = 1

    company_afm = seller_data.get("afm", "").strip()
    if not company_afm and company == "Πετρόπουλος":
        company_afm = PETROPOULOS_COMMON_AFM

    def _find_first_asset(names_list):
        for n in names_list:
            p = find_asset_file(n)
            if p:
                return p
        return None

    # Προσδιορισμός εικαστικού στυλ ανά εταιρεία
    # "petropoulos": Επίσημη επιστολή με navy μπλε μπάρες & κουτί συνόλων
    # "filis": Κυπαρισσί δίκαρτο (split header) + Πίνακας ειδών με πράσινη κεφαλίδα
    # "sourtzis": Κόκκινο full-width banner + Ανοιχτός πίνακας με οριζόντιες γραμμές
    # "tsiogka": Μπορντό τιμολόγιο με αριστερή στήλη στοιχείων + 5στηλος πίνακας
    # "mimilidis": Γήινο καφέ με διακεκομμένα κουτιά + δίπλα-δίπλα στοιχεία
    # "georgoulis": Ατσάλινο μπλε με 2x2 grid πελάτη + διπλό περίγραμμα
    if is_thessaloniki and p_cfg:
        layout_id = p_cfg.get("slug", "tsiogka")
    elif company == "Φίλης":
        layout_id = "filis"
    elif company == "Σούρτζης":
        layout_id = "sourtzis"
    else:
        layout_id = "petropoulos"

    PALETTES = {
        "petropoulos": (colors.HexColor("#1b365d"), colors.HexColor("#eef2f6")),
        "filis":       (colors.HexColor("#14532d"), colors.HexColor("#ecfdf5")),
        "sourtzis":    (colors.HexColor("#b91c1c"), colors.HexColor("#fef2f2")),
        "tsiogka":     (colors.HexColor("#7f1d1d"), colors.HexColor("#fff1f2")),
        "mimilidis":   (colors.HexColor("#6b3410"), colors.HexColor("#fdf6ec")),
        "georgoulis":  (colors.HexColor("#1e40af"), colors.HexColor("#eff6ff")),
    }
    MAIN_COL, SOFT_BG = PALETTES.get(layout_id, PALETTES["petropoulos"])

    def draw_header_footer():
        nonlocal page_num
        if page_num == 1:
            if layout_id == "petropoulos":
                logo_path = _find_first_asset([
                    "PETROPOULOS_GROUP_Logo_Colour-1.png", "PETROPOULOS_GROUP_Logo_Colour-1.jpg",
                    "PETROPOULOS_GROUP_Logo_Colour-1.jpeg", "petropoulos_logo.jpeg", "petropoulos_logo.png", "logo.png"
                ])
                if logo_path:
                    c.drawImage(logo_path, 50, height - 85, width=215, height=55, preserveAspectRatio=True, mask='auto')
                else:
                    c.setFont(font_bld, 14)
                    c.drawString(50, height - 55, "ΠΕΤΡΟΣ ΠΕΤΡΟΠΟΥΛΟΣ ΑΕΒΕ")

                elxis_logo = _find_first_asset(["ΕΛΞΙΣ-03.png", "ΕΛΞΙΣ-03.jpg", "elxis.png"])
                if elxis_logo:
                    c.drawImage(elxis_logo, width - 210, height - 72, width=160, height=42, preserveAspectRatio=True, mask='auto')
                    hy = height - 86
                else:
                    hy = height - 45

                c.setFont(font_reg, 10.0)
                c.drawRightString(width - 50, hy, f"{'ΑΦΜ' if not is_english else 'VAT'}: {company_afm}")
                c.drawRightString(width - 50, hy - 14, f"Email: {seller_data['email']}")
                c.drawRightString(width - 50, hy - 28, f"{'Κιν.' if not is_english else 'Mob.'}: {seller_data['phone']}")
                c.setFont(font_bld, 10.5)
                c.drawRightString(width - 50, hy - 43, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")

            elif layout_id == "filis":
                # Πράσινη πάνω μπάρα
                c.saveState()
                c.setFillColor(MAIN_COL)
                c.rect(50, height - 34, width - 100, 6, stroke=0, fill=1)
                c.restoreState()

                filis_logo = _find_first_asset([
                    "Filis_logo.jpeg", "Filis_logo.jpg", "Filis_logo.png",
                    "filis_logo.jpeg", "filis_logo.jpg", "filis_logo.png", "logo_filis.png", "logo_filis.jpg"
                ])
                if filis_logo:
                    c.drawImage(filis_logo, 50, height - 92, width=54, height=54, preserveAspectRatio=True, mask='auto')
                    tx = 112
                else:
                    tx = 50
                c.saveState()
                c.setFillColor(MAIN_COL)
                c.setFont(font_bld, 13.5)
                c.drawString(tx, height - 54, "ΦΙΛΗΣ ΒΑΣΙΛΕΙΟΣ")
                c.setFillColor(colors.HexColor("#333333"))
                c.setFont(font_reg, 8.2)
                c.drawString(tx, height - 67, "ΕΜΠΟΡΙΑ ΑΓΡΟΤΙΚΩΝ ΜΗΧΑΝΗΜΑΤΩΝ & ΑΝΤΑΛΛΑΚΤΙΚΩΝ")
                c.drawString(tx, height - 79, f"ΑΦΜ: {company_afm}  |  Τηλ.: {seller_data['phone']}  |  {seller_data['email']}")
                c.restoreState()

            elif layout_id == "sourtzis":
                sourtzis_banner = _find_first_asset([
                    "sourtzis banner.jpg", "sourtzis_banner.jpg", "sourtzis banner.png",
                    "sourtzis_banner.png", "logo_sourtzis.png", "logo_sourtzis.jpg"
                ])
                if sourtzis_banner:
                    banner_w = width - 90
                    c.drawImage(sourtzis_banner, 45, height - 100, width=banner_w, height=82, preserveAspectRatio=True, mask='auto')
                else:
                    c.saveState()
                    c.setFillColor(MAIN_COL)
                    c.setFont(font_bld, 14)
                    c.drawCentredString(width / 2.0, height - 48, "ΤΡΑΚΤΕΜΠΟΡΙΚΗ ΣΟΥΡΤΖΗΣ Μον. Ι.Κ.Ε.")
                    c.setFont(font_reg, 8.5)
                    c.setFillColor(colors.black)
                    c.drawCentredString(width / 2.0, height - 62, "ΑΝΤΙΠΡΟΣΩΠΟΙ Kubota — ΕΙΣΑΓΩΓΕΣ - ΕΜΠΟΡΙΟ - ΣΥΝΕΡΓΕΙΟ")
                    c.drawCentredString(width / 2.0, height - 74, "7ο ΧΛΜ ΛΑΜΙΑΣ-ΑΘΗΝΩΝ ΑΝΘΗΛΗ  |  ΤΗΛ.: 22310 93045")
                    c.restoreState()

            elif layout_id == "tsiogka":
                # Αριστερά κάθετη μπορντό μπάρα σε όλο το ύψος του header
                c.saveState()
                c.setFillColor(MAIN_COL)
                c.rect(50, height - 92, 8, 58, stroke=0, fill=1)
                c.restoreState()
                if p_logo and os.path.exists(p_logo):
                    c.drawImage(p_logo, 66, height - 90, width=205, height=58, preserveAspectRatio=True, mask='auto')
                else:
                    c.saveState()
                    c.setFillColor(MAIN_COL)
                    c.setFont(font_bld, 15.0)
                    c.drawString(66, height - 54, p_cfg["header_title"])
                    c.setFillColor(colors.HexColor("#333333"))
                    c.setFont(font_reg, 9.5)
                    c.drawString(66, height - 70, p_cfg["header_subtitle"])
                    c.restoreState()

                c.setFont(font_reg, 9.8)
                c.drawRightString(width - 50, height - 46, f"{'ΑΦΜ' if not is_english else 'VAT'}: {company_afm}")
                if seller_data['phone']:
                    c.drawRightString(width - 50, height - 60, f"{'Τηλ.' if not is_english else 'Tel.'}: {seller_data['phone']}")
                c.setFont(font_bld, 10.5)
                c.drawRightString(width - 50, height - 76, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")

            elif layout_id == "mimilidis":
                # Κεντρικό λογότυπο & στοιχεία στο κέντρο
                if p_logo and os.path.exists(p_logo):
                    c.drawImage(p_logo, (width - 215) / 2.0, height - 78, width=215, height=56, preserveAspectRatio=True, mask='auto')
                else:
                    c.saveState()
                    c.setFillColor(MAIN_COL)
                    c.setFont(font_bld, 15.5)
                    c.drawCentredString(width / 2.0, height - 48, p_cfg["header_title"])
                    c.setFillColor(colors.HexColor("#444444"))
                    c.setFont(font_reg, 9.5)
                    c.drawCentredString(width / 2.0, height - 64, p_cfg["header_subtitle"])
                    c.restoreState()
                c.saveState()
                c.setStrokeColor(MAIN_COL)
                c.setDash(4, 3)
                c.line(50, height - 84, width - 50, height - 84)
                c.restoreState()

            else:  # georgoulis
                if p_logo and os.path.exists(p_logo):
                    c.drawImage(p_logo, 50, height - 86, width=205, height=58, preserveAspectRatio=True, mask='auto')
                else:
                    c.saveState()
                    c.setFillColor(MAIN_COL)
                    c.setFont(font_bld, 15.0)
                    c.drawString(50, height - 52, p_cfg["header_title"])
                    c.setFillColor(colors.HexColor("#333333"))
                    c.setFont(font_reg, 9.4)
                    c.drawString(50, height - 68, p_cfg["header_subtitle"])
                    c.restoreState()

                # Διπλή γραμμή κάτω από το header
                c.saveState()
                c.setStrokeColor(MAIN_COL)
                c.setLineWidth(1.6)
                c.line(50, height - 91, width - 50, height - 91)
                c.setLineWidth(0.6)
                c.line(50, height - 94, width - 50, height - 94)
                c.restoreState()

                c.setFont(font_bld, 10.5)
                c.drawRightString(width - 50, height - 52, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")
                c.setFont(font_reg, 9.8)
                c.drawRightString(width - 50, height - 67, f"{'Τόπος' if not is_english else 'Place'}: {p_cfg.get('city', 'ΘΕΣΣΑΛΟΝΙΚΗ')}")

        # --- FOOTER ---
        if company == "Σούρτζης":
            c.saveState()
            c.setStrokeColor(MAIN_COL)
            c.setLineWidth(0.9)
            c.line(50, 74, width - 50, 74)
            c.setFillColor(colors.HexColor("#222222"))
            c.setFont(font_bld, 7.3)
            c.drawString(50, 62, "ΤΡΑΚΤΕΜΠΟΡΙΚΗ ΣΟΥΡΤΖΗΣ Μον. Ι.Κ.Ε. — ΑΝΤΙΠΡΟΣΩΠΟΙ KUBOTA")
            c.setFont(font_reg, 6.8)
            c.drawString(50, 51, "7ο ΧΛΜ ΛΑΜΙΑΣ-ΑΘΗΝΩΝ (ΠΑΡΑΔΡΟΜΟΣ) Τ.Κ. 35014 ΑΝΘΗΛΗ  |  ΤΗΛ.: 22310 93045 / ΚΙΝ.: 6974422973")
            c.drawString(50, 41, "EMAIL: stsourtzis@hotmail.com  |  Α.Φ.Μ.: 999352130  |  Δ.Ο.Υ.: ΛΑΜΙΑΣ  |  ΑΡ. ΓΕΜΗ: 022625854000")
            c.drawRightString(width - 50, 41, f"Σελίδα {page_num}" if not is_english else f"Page {page_num}")
            c.restoreState()
        else:
            c.saveState()
            c.setStrokeColor(MAIN_COL)
            c.setLineWidth(0.6)
            c.line(50, 45, width - 50, 45)
            c.setFont(font_reg, 7.2)
            if is_thessaloniki and p_cfg:
                c.drawString(50, 32, p_cfg["footer_en"] if is_english else p_cfg["footer_gr"])
            elif company == "Πετρόπουλος":
                c.drawString(50, 32, f"Πέτρος Πετρόπουλος ΑΕΒΕ   |   Ιερά Οδός 96-104, 10447 Αθήνα   |   Τηλ: 2103499200   |   ΑΦΜ: {company_afm}")
            elif company == "Φίλης":
                c.drawString(50, 32, f"Φίλης Βασίλειος — Εμπορία Αγροτικού Εξοπλισμού | ΑΦΜ: {company_afm}")
            c.drawRightString(width - 50, 32, f"Σελίδα {page_num}" if not is_english else f"Page {page_num}")
            c.restoreState()

    draw_header_footer()

    # ==========================================================================
    # ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ (Περιλαμβάνει πλέον και Δ.Ο.Υ. σε ΟΛΑ τα σχέδια)
    # ==========================================================================
    afm_doy_str = ""
    if client_data.get("afm") and client_data.get("doy"):
        afm_doy_str = f"{'ΑΦΜ' if not is_english else 'VAT'}: {client_data['afm']}   |   {'Δ.Ο.Υ.' if not is_english else 'TAX OFFICE'}: {client_data['doy']}"
    elif client_data.get("afm"):
        afm_doy_str = f"{'ΑΦΜ' if not is_english else 'VAT'}: {client_data['afm']}"
    elif client_data.get("doy"):
        afm_doy_str = f"{'Δ.Ο.Υ.' if not is_english else 'TAX OFFICE'}: {client_data['doy']}"

    prof_mob_parts = []
    if client_data.get("profession"):
        prof_mob_parts.append(f"{'ΕΠΑΓΓΕΛΜΑ' if not is_english else 'PROFESSION'}: {client_data['profession']}")
    if client_data.get("mobile"):
        prof_mob_parts.append(f"{'ΚΙΝΗΤΟ' if not is_english else 'MOBILE'}: {client_data['mobile']}")
    prof_mob_line = "   |   ".join(prof_mob_parts)

    client_lines = [(font_bld, 9.5, f"{'ΠΡΟΣ' if not is_english else 'TO'}: {client_data['name']}")]
    if prof_mob_line:
        client_lines.append((font_reg, 8.6, prof_mob_line))
    if client_data.get("address"):
        client_lines.append((font_reg, 8.8, f"{'ΔΙΕΥΘΥΝΣΗ' if not is_english else 'ADDRESS'}: {client_data['address']}"))
    if afm_doy_str:
        client_lines.append((font_reg, 8.8, afm_doy_str))

    # --- 6 ΔΙΑΦΟΡΕΤΙΚΑ BLOCK ΠΕΛΑΤΗ & ΤΙΤΛΟΥ ---
    if layout_id == "filis":
        # Δίκαρτο: Αριστερά Τίτλος & Ημερομηνία, Δεξιά Κάρτα Πελάτη
        top_y = height - 102
        card_h = 74
        c.saveState()
        c.setFillColor(MAIN_COL)
        c.roundRect(50, top_y - card_h, 165, card_h, 6, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(font_bld, 13)
        c.drawCentredString(132.5, top_y - 26, "ΟΙΚΟΝΟΜΙΚΗ" if not is_english else "FINANCIAL")
        c.drawCentredString(132.5, top_y - 42, "ΠΡΟΣΦΟΡΑ" if not is_english else "OFFER")
        c.setFont(font_reg, 8.5)
        c.drawCentredString(132.5, top_y - 60, f"{'Ημ/νία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")

        c.setFillColor(SOFT_BG)
        c.setStrokeColor(MAIN_COL)
        c.setLineWidth(1.0)
        c.roundRect(225, top_y - card_h, width - 275, card_h, 6, stroke=1, fill=1)
        c.restoreState()

        ty = top_y - 15
        for f_n, f_s, txt_l in client_lines:
            c.setFont(f_n, f_s)
            c.drawString(235, ty, txt_l)
            ty -= 14
        y = top_y - card_h - 18

    elif layout_id == "sourtzis":
        # Κόκκινη μπάρα τίτλου full-width + 2 στήλες στοιχείων
        top_y = height - 108
        c.saveState()
        c.setFillColor(MAIN_COL)
        c.rect(50, top_y - 22, width - 100, 22, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(font_bld, 11)
        c.drawString(58, top_y - 15, "ΠΡΟΣΦΟΡΑ ΕΞΟΠΛΙΣΜΟΥ" if not is_english else "EQUIPMENT OFFER")
        c.drawRightString(width - 58, top_y - 15, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")
        c.restoreState()

        ty = top_y - 36
        for f_n, f_s, txt_l in client_lines:
            c.setFont(f_n, f_s)
            c.drawString(54, ty, txt_l)
            ty -= 14
        c.saveState()
        c.setStrokeColor(MAIN_COL)
        c.setLineWidth(1.0)
        c.line(50, ty + 4, width - 50, ty + 4)
        c.restoreState()
        y = ty - 12

    elif layout_id == "tsiogka":
        top_y = height - 98
        box_h = max(62, 14 + len(client_lines) * 14)
        c.saveState()
        c.setFillColor(SOFT_BG)
        c.rect(50, top_y - box_h, width - 100, box_h, stroke=0, fill=1)
        c.setFillColor(MAIN_COL)
        c.rect(50, top_y - box_h, 5, box_h, stroke=0, fill=1)
        c.restoreState()

        ty = top_y - 15
        for f_n, f_s, txt_l in client_lines:
            c.setFont(f_n, f_s)
            c.drawString(64, ty, txt_l)
            ty -= 14

        y = top_y - box_h - 22
        c.saveState()
        c.setFillColor(MAIN_COL)
        c.setFont(font_bld, 12.5)
        c.drawString(50, y, "ΠΡΟΣΦΟΡΑ" if not is_english else "OFFER")
        c.setStrokeColor(MAIN_COL)
        c.setLineWidth(1.2)
        c.line(50, y - 4, 155, y - 4)
        c.restoreState()
        y -= 20

    elif layout_id == "mimilidis":
        top_y = height - 88
        box_h = max(64, 14 + len(client_lines) * 14)
        c.saveState()
        c.setFillColor(SOFT_BG)
        c.rect(50, top_y - box_h, width - 100, box_h, stroke=0, fill=1)
        c.setStrokeColor(MAIN_COL)
        c.setDash(4, 3)
        c.rect(50, top_y - box_h, width - 100, box_h, stroke=1, fill=0)
        c.restoreState()

        ty = top_y - 15
        for f_n, f_s, txt_l in client_lines:
            c.setFont(f_n, f_s)
            c.drawString(60, ty, txt_l)
            ty -= 14
        c.setFont(font_bld, 8.8)
        c.drawRightString(width - 60, top_y - 15, f"{'Ημερομηνία' if not is_english else 'Date'}: {offer_date.strftime('%d/%m/%Y')}")

        y = top_y - box_h - 22
        c.saveState()
        c.setFillColor(MAIN_COL)
        c.setFont(font_bld, 12)
        c.drawCentredString(width / 2.0, y, "— ΠΡΟΣΦΟΡΑ —" if not is_english else "— OFFER —")
        c.restoreState()
        y -= 20

    elif layout_id == "georgoulis":
        # 2x2 Grid πελάτη
        afm_doy_client = f"{client_data.get('afm', '')} / {client_data.get('doy', '')}".strip(" /")
        # 2x2 Grid πελάτη
        top_y = height - 98
        half_w = (width - 100) / 2.0
        c.saveState()
        c.setStrokeColor(MAIN_COL)
        c.setLineWidth(0.9)
        c.rect(50, top_y - 44, half_w, 22, stroke=1, fill=0)
        c.rect(50 + half_w, top_y - 44, half_w, 22, stroke=1, fill=0)
        c.rect(50, top_y - 66, half_w, 22, stroke=1, fill=0)
        c.rect(50 + half_w, top_y - 66, half_w, 22, stroke=1, fill=0)

        c.setFillColor(SOFT_BG)
        c.rect(50, top_y - 22, width - 100, 22, stroke=1, fill=1)
        c.setFillColor(MAIN_COL)
        c.setFont(font_bld, 10.5)
        c.drawCentredString(width / 2.0, top_y - 15, "ΟΙΚΟΝΟΜΙΚΗ ΠΡΟΣΦΟΡΑ" if not is_english else "QUOTATION")

        c.setFillColor(colors.black)
        c.setFont(font_bld, 8.4)
        c.drawString(56, top_y - 36, f"{'Πελάτης' if not is_english else 'Client'}: {client_data.get('name', '')}")
        c.setFont(font_reg, 8.3)
        c.drawString(56 + half_w, top_y - 36, f"{'ΑΦΜ / ΔΟΥ' if not is_english else 'VAT / Tax'}: {afm_doy_client}")
        c.drawString(56, top_y - 58, f"{'Δ/νση' if not is_english else 'Addr.'}: {client_data.get('address', '')}")
        c.drawString(56 + half_w, top_y - 58, f"{'Τηλ. / Επάγγ.' if not is_english else 'Tel. / Prof.'}: {client_data.get('mobile', '')} {client_data.get('profession', '')}".strip())
        c.restoreState()
        y = top_y - 84

    else:  # petropoulos (Κλασικό εταιρικό επιστολικό στυλ)
        ty = height - 96
        box_top_p = ty + 11
        for f_n, f_s, txt_l in client_lines:
            c.setFont(f_n, f_s)
            c.drawString(60, ty, txt_l)
            ty -= 14
        box_bot_p = ty + 8
        c.saveState()
        c.setFillColor(MAIN_COL)
        c.rect(50, box_bot_p, 3.2, box_top_p - box_bot_p, stroke=0, fill=1)
        c.restoreState()
        y = ty - 12

        c.setFont(font_bld, 12)
        title_str = "ΠΡΟΣΦΟΡΑ" if not is_english else "OFFER"
        c.drawCentredString(width / 2.0, y, title_str)
        title_w = c.stringWidth(title_str, font_bld, 12)
        c.setLineWidth(1.0)
        c.line((width / 2.0) - (title_w / 2.0), y - 2, (width / 2.0) + (title_w / 2.0), y - 2)
        y -= 22

        intro_msg = (
            "Αξιότιμε κύριε/α, κατόπιν επιθυμίας σας για την αγορά γεωργικού εξοπλισμού σας προσφέρουμε τα εξής:"
            if not is_english else
            "Dear Sir/Madam, following your inquiry for the purchase of agricultural equipment, we are pleased to offer you the following:"
        )
        c.setFont(font_reg, 9.2)
        c.drawString(50, y, intro_msg)
        y -= 18

    bottom_limit = 90 if company == "Σούρτζης" else 62
    vat_pct_int = int(round(vat_rate * 100))

    def check_space(needed_h):
        nonlocal y, page_num
        if y - needed_h < bottom_limit:
            c.showPage()
            page_num += 1
            draw_header_footer()
            y = height - 60

    def draw_wrapped_paragraph(text_str, x_pos, width_avail, font_name, font_sz, leading_sz):
        nonlocal y, page_num
        for p_idx, p_text in enumerate(text_str.split('\n')):
            clean_p = p_text.strip()
            if not clean_p:
                y -= leading_sz * 0.6
                continue
            style = ParagraphStyle(
                name=f'CustomStyle_{font_name}_{font_sz}_{page_num}_{p_idx}',
                fontName=font_name,
                fontSize=font_sz,
                leading=leading_sz,
                alignment=TA_LEFT,
                textColor=colors.black
            )
            para = Paragraph(clean_p, style)
            _, h = para.wrap(width_avail, height)
            check_space(h + 8)
            para.drawOn(c, x_pos, y - h)
            y -= (h + 8)

    # ==========================================================================
    # ΑΠΟΔΟΣΗ ΕΙΔΩΝ: ΠΙΝΑΚΑΣ ΓΙΑ ΦΙΛΗ, ΣΟΥΡΤΖΗ, ΤΣΙΟΓΚΑ, ΜΙΜΙΛΙΔΗ, ΓΕΩΡΓΟΥΛΗ
    # ΚΑΙ ΕΠΙΣΤΟΛΙΚΗ ΜΟΡΦΗ ΓΙΑ ΠΕΤΡΟΠΟΥΛΟ (ώστε να μη μοιάζουν καθόλου!)
    # ==========================================================================
    if layout_id != "petropoulos":
        col_w = [26, 254, 42, 85, 88]  # Σύνολο 495pt (από x=50 έως x=545)
        t_headers = (
            ["Α/Α", "ΠΕΡΙΓΡΑΦΗ ΕΙΔΟΥΣ", "ΠΟΣ.", "ΤΙΜΗ ΜΟΝ. €", "ΚΑΘΑΡΗ ΑΞΙΑ €"]
            if not is_english else
            ["No.", "ITEM DESCRIPTION", "QTY", "UNIT PRICE €", "NET VALUE €"]
        )

        def draw_sub_table_header(curr_y):
            x_c = 50
            c.saveState()
            for wc, ht in zip(col_w, t_headers):
                if layout_id == "sourtzis":
                    # Ανοιχτός πίνακας μόνο με πάνω-κάτω κόκκινη γραμμή
                    c.setFillColor(SOFT_BG)
                    c.rect(x_c, curr_y - 20, wc, 20, stroke=0, fill=1)
                    c.setStrokeColor(MAIN_COL)
                    c.setLineWidth(1.0)
                    c.line(x_c, curr_y, x_c + wc, curr_y)
                    c.line(x_c, curr_y - 20, x_c + wc, curr_y - 20)
                    c.setFillColor(MAIN_COL)
                elif layout_id == "mimilidis":
                    c.setFillColor(SOFT_BG)
                    c.setStrokeColor(MAIN_COL)
                    c.setDash(3, 2)
                    c.rect(x_c, curr_y - 20, wc, 20, stroke=1, fill=1)
                    c.setFillColor(MAIN_COL)
                else:
                    c.setFillColor(MAIN_COL)
                    c.setStrokeColor(MAIN_COL)
                    c.rect(x_c, curr_y - 20, wc, 20, stroke=1, fill=1)
                    c.setFillColor(colors.white)
                c.setFont(font_bld, 7.8)
                c.drawCentredString(x_c + wc / 2.0, curr_y - 13, ht)
                x_c += wc
            c.restoreState()
            return curr_y - 20

        y = draw_sub_table_header(y)
        grand_net = 0.0

        for idx, item in enumerate(cart_items, start=1):
            qty = item["qty"]
            unit_p = item["price"]
            line_net = qty * unit_p
            grand_net += line_net

            desc_html = f"<b>{item['model']}</b><br/>{item['desc'].replace(chr(10), '<br/>')}"
            if item.get("opt_eq"):
                opt_lbl = "Προαιρετικός Εξοπλισμός:" if not is_english else "Optional Equipment:"
                desc_html += f"<br/><b>{opt_lbl}</b><br/>{item['opt_eq'].replace(chr(10), '<br/>')}"

            p_style = ParagraphStyle(name=f"TblP_{layout_id}_{idx}", fontName=font_reg, fontSize=8.3, leading=11.5)
            para = Paragraph(desc_html, p_style)
            _, p_h = para.wrap(col_w[1] - 10, height)
            row_h = max(34, p_h + 14)

            if y - row_h < bottom_limit + 95:
                c.showPage()
                page_num += 1
                draw_header_footer()
                y = height - 60
                y = draw_sub_table_header(y)

            c.saveState()
            x_c = 50
            for wc in col_w:
                if layout_id == "sourtzis":
                    if idx % 2 == 0:
                        c.setFillColor(SOFT_BG)
                        c.rect(x_c, y - row_h, wc, row_h, stroke=0, fill=1)
                    c.setStrokeColor(colors.HexColor("#fca5a5"))
                    c.setLineWidth(0.5)
                    c.line(x_c, y - row_h, x_c + wc, y - row_h)
                elif layout_id == "mimilidis":
                    c.setStrokeColor(MAIN_COL)
                    c.setDash(3, 2)
                    c.rect(x_c, y - row_h, wc, row_h, stroke=1, fill=0)
                else:
                    if idx % 2 == 0 and layout_id in ("filis", "georgoulis"):
                        c.setFillColor(SOFT_BG)
                        c.setStrokeColor(colors.HexColor("#cbd5e1"))
                        c.rect(x_c, y - row_h, wc, row_h, stroke=1, fill=1)
                    else:
                        c.setStrokeColor(colors.HexColor("#cbd5e1"))
                        c.rect(x_c, y - row_h, wc, row_h, stroke=1, fill=0)
                x_c += wc
            c.restoreState()

            c.setFont(font_reg, 8.5)
            c.drawCentredString(50 + col_w[0] / 2.0, y - 15, str(idx))
            para.drawOn(c, 50 + col_w[0] + 5, y - p_h - 7)
            c.drawCentredString(50 + col_w[0] + col_w[1] + col_w[2] / 2.0, y - 15, str(qty))
            c.drawRightString(50 + col_w[0] + col_w[1] + col_w[2] + col_w[3] - 6, y - 15, f"{unit_p:,.2f} €")
            c.drawRightString(545 - 6, y - 15, f"{line_net:,.2f} €")
            y -= row_h

        grand_vat = grand_net * vat_rate
        grand_gross = grand_net + grand_vat
        y -= 10
        check_space(80)

        # Κουτί Συνόλων δεξιά
        tot_w = 230
        tx = 545 - tot_w
        c.saveState()
        c.setFillColor(SOFT_BG)
        c.setStrokeColor(MAIN_COL)
        c.setLineWidth(0.9)
        c.rect(tx, y - 56, tot_w, 56, stroke=1, fill=1)
        c.setFillColor(colors.black)
        c.setFont(font_reg, 8.6)
        c.drawString(tx + 8, y - 14, "Καθαρή Αξία:" if not is_english else "Net Value:")
        c.drawRightString(545 - 8, y - 14, f"{grand_net:,.2f} €")
        c.drawString(tx + 8, y - 28, f"Φ.Π.Α. {vat_pct_int}%:" if not is_english else f"VAT {vat_pct_int}%:")
        c.drawRightString(545 - 8, y - 28, f"{grand_vat:,.2f} €")

        c.setFillColor(MAIN_COL)
        c.rect(tx, y - 56, tot_w, 20, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(font_bld, 9.2)
        c.drawString(tx + 8, y - 49, "ΤΕΛΙΚΟ ΣΥΝΟΛΟ:" if not is_english else "GRAND TOTAL:")
        c.drawRightString(545 - 8, y - 49, f"{grand_gross:,.2f} €")
        c.restoreState()
        y -= 72

    else:
        # --- ΠΕΤΡΟΠΟΥΛΟΣ: ΕΠΙΣΤΟΛΙΚΗ ΑΝΑΛΥΤΙΚΗ ΠΑΡΑΘΕΣΗ ΕΙΔΩΝ ---
        grand_net = 0.0
        for item in cart_items:
            qty = item["qty"]
            unit_price = item["price"]
            line_net = qty * unit_price
            grand_net += line_net
            line_vat = line_net * vat_rate
            line_gross = line_net + line_vat

            check_space(36)
            c.setFont(font_bld, 10)
            cat_label = item.get("cat", "")
            item_title = f"{cat_label} {item['model']}" if cat_label else item['model']
            c.drawString(50, y, item_title)
            c.drawRightString(width - 50, y, f"{qty} {'τεμ.' if not is_english else 'pcs'}")
            y -= 16

            draw_wrapped_paragraph(item["desc"], 50, width - 100, font_reg, 9, 13.5)

            if item.get("opt_eq"):
                y -= 4
                opt_title = "Προαιρετικός Εξοπλισμός:" if not is_english else "Optional Equipment:"
                check_space(18)
                c.setFont(font_bld, 9)
                c.drawString(50, y, opt_title)
                y -= 14
                for eq_line in item["opt_eq"].split('\n'):
                    if eq_line.strip():
                        draw_wrapped_paragraph(f"• {eq_line.strip()}", 62, width - 112, font_reg, 8.8, 12.5)

            y -= 8
            check_space(38)
            c.setFont(font_reg, 9)
            if not is_english:
                c.drawString(50, y, f"Τιμή Μονάδας: {unit_price:,.2f} €   |   Καθαρή Αξία: {line_net:,.2f} €")
                if vat_rate and vat_rate > 0:
                    c.drawRightString(width - 50, y, f"+ Φ.Π.Α. {vat_pct_int}%: {line_vat:,.2f} €")
                    y -= 15
                    c.setFont(font_bld, 9.8)
                    c.drawRightString(width - 50, y, f"Αξία Είδους (με Φ.Π.Α. {vat_pct_int}%): {line_gross:,.2f} €")
                else:
                    y -= 15
                    c.setFont(font_bld, 9.8)
                    c.drawRightString(width - 50, y, f"Αξία Είδους: {line_net:,.2f} €")
            else:
                c.drawString(50, y, f"Unit Price: {unit_price:,.2f} €   |   Net Value: {line_net:,.2f} €")
                if vat_rate and vat_rate > 0:
                    c.drawRightString(width - 50, y, f"+ VAT {vat_pct_int}%: {line_vat:,.2f} €")
                    y -= 15
                    c.setFont(font_bld, 9.8)
                    c.drawRightString(width - 50, y, f"Item Total (incl. {vat_pct_int}% VAT): {line_gross:,.2f} €")
                else:
                    y -= 15
                    c.setFont(font_bld, 9.8)
                    c.drawRightString(width - 50, y, f"Item Total: {line_net:,.2f} €")
            y -= 12

            c.saveState()
            c.setStrokeColor(MAIN_COL)
            c.setLineWidth(0.8)
            c.line(50, y, width - 50, y)
            c.restoreState()
            y -= 16

    y -= 4
    check_space(70)
    
    if layout_id == "petropoulos":
        petr_note_st = ParagraphStyle(
            name='PetropoulosFootNote',
            fontName=font_reg,
            fontSize=8.2,
            leading=11.0,
            textColor=colors.HexColor("#222222")
        )
        p_petr1 = Paragraph(
            "*Τα περιγραφόμενα επενδυτικά αγαθά είναι καινούρια και αμεταχείριστα και διαθέτουν σήμανση, "
            "πιστοποίηση και οτιδήποτε άλλο απαιτείται από την εθνική και ενωσιακή νομοθεσία.",
            petr_note_st
        )
        _, h_p1 = p_petr1.wrap(width - 100, 60)
        check_space(h_p1 + 14)
        p_petr1.drawOn(c, 50, y - h_p1)
        y -= (h_p1 + 6)

        has_tractor_petr = any(
            "τρακτ" in str(it.get("cat", "")).lower() or "ελκυστ" in str(it.get("cat", "")).lower()
            for it in cart_items
        )
        if has_tractor_petr:
            p_petr2 = Paragraph(
                "*Ο περιγραφόμενος γεωργικός ελκυστήρας είναι σύγχρονος, νέας τεχνολογίας και με επίπεδο ρύπων κινητήρα φάσης V.",
                petr_note_st
            )
            _, h_p2 = p_petr2.wrap(width - 100, 60)
            check_space(h_p2 + 14)
            p_petr2.drawOn(c, 50, y - h_p2)
            y -= (h_p2 + 10)

    compliance_line = (
        "Ο ελκυστήρας διαθέτει ελληνική και ευρωπαϊκή έγκριση τύπου και τα παρελκόμενα σήμανση CE. "
        "Όλα τα προσφερόμενα μηχανήματα είναι σύννομα με την ελληνική και ευρωπαϊκή νομοθεσία που τα διέπουν."
        if not is_english else
        "The tractor has Greek and European type approval and the implements carry CE marking. "
        "All offered machinery complies with applicable Greek and European legislation."
    )
    draw_wrapped_paragraph(compliance_line, 50, width - 100, font_reg, 8.5, 12.0)

    y -= 14
    check_space(85)

    if is_thessaloniki:
        if p_sig and os.path.exists(p_sig):
            c.drawImage(p_sig, width - 190, y - 55, width=140, height=52, preserveAspectRatio=True, mask='auto')
            y -= 60
        c.setFont(font_bld, 9.5)
        c.drawRightString(width - 50, y, seller_data['name'] or company)
        if seller_data['title']:
            y -= 12
            c.setFont(font_reg, 8.5)
            c.drawRightString(width - 50, y, seller_data['title'])
    elif company == "Σούρτζης":
        sourtzis_sig = _find_first_asset([
            "sourtzis ypografh.jpg", "sourtzis_ypografh.jpg", "sourtzis ypografh.png",
            "sourtzis_ypografh.png", "sig_sourtzis.png", "sig_sourtzis.jpg",
        ])
        if sourtzis_sig:
            c.drawImage(sourtzis_sig, 50, y - 62, width=185, height=62, preserveAspectRatio=True, mask='auto')
            y -= 66
        c.setFont(font_bld, 9.5)
        c.drawString(50, y, seller_data['name'] or "ΤΡΑΚΤΕΜΠΟΡΙΚΗ ΣΟΥΡΤΖΗΣ Μον. Ι.Κ.Ε.")
        if seller_data['title']:
            y -= 12
            c.setFont(font_reg, 8.5)
            c.drawString(50, y, seller_data['title'])
    elif company == "Φίλης":
        filis_sig = _find_first_asset([
            "filis_sig.png", "filis_sig.jpg", "filis_sig.jpeg",
            "filis_signature.png", "filis_ypografh.png", "filis_ypografh.jpg",
            "filis ypografh.png", "filis ypografh.jpg", "sig_filis.png", "sig_filis.jpg"
        ])
        if filis_sig and os.path.exists(filis_sig):
            c.drawImage(filis_sig, width - 220, y - 68, width=170, height=65, preserveAspectRatio=True, mask='auto')
            y -= 72
        c.setFont(font_bld, 9.5)
        c.drawRightString(width - 50, y, seller_data['name'] or "ΦΙΛΗΣ ΒΑΣΙΛΕΙΟΣ")
        if seller_data['title']:
            y -= 12
            c.setFont(font_reg, 8.5)
            c.drawRightString(width - 50, y, seller_data['title'])       
    else:
        if company == "Πετρόπουλος":
            if petropoulos_stamp_path and os.path.exists(petropoulos_stamp_path):
                c.drawImage(petropoulos_stamp_path, width - 195, y - 56, width=145, height=54, preserveAspectRatio=True, mask='auto')
                y -= 60
        c.setFont(font_bld, 9.5)
        c.drawRightString(width - 50, y, seller_data['name'] or "")
        if seller_data['title']:
            y -= 12
            c.setFont(font_reg, 8.5)
            c.drawRightString(width - 50, y, seller_data['title'])

    c.save()
    with open(pdf_filename, "rb") as f:
        return f.read()

def generate_word_bytes(
    seller_name, customer_name, customer_addr, customer_afm, customer_phone,
    offer_date, cart_items, vat_rate, custom_footer_notes=""
):
    doc = Document()

    # Τίτλος & Ημερομηνία
    title = doc.add_heading("ΠΡΟΣΦΟΡΑ", level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_meta = doc.add_paragraph()
    p_meta.add_run(f"Εταιρεία: {seller_name}\n").bold = True
    p_meta.add_run(f"Ημερομηνία: {offer_date.strftime('%d/%m/%Y')}\n")
    p_meta.add_run(f"Προς: {customer_name}\n")
    if customer_addr:
        p_meta.add_run(f"Διεύθυνση: {customer_addr}\n")
    if customer_afm:
        p_meta.add_run(f"ΑΦΜ / ΔΟΥ: {customer_afm}\n")
    if customer_phone:
        p_meta.add_run(f"Τηλέφωνο: {customer_phone}\n")

    # Πίνακας ειδών
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    headers = ["Α/Α", "ΠΕΡΙΓΡΑΦΗ ΕΙΔΟΥΣ", "ΠΟΣ.", "ΤΙΜΗ ΜΟΝ. €", "ΚΑΘΑΡΗ ΑΞΙΑ €"]
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True

    grand_net = 0.0
    for idx, item in enumerate(cart_items, start=1):
        qty = item["qty"]
        price = item["price"]
        line_net = qty * price
        grand_net += line_net

        row_cells = table.add_row().cells
        row_cells[0].text = str(idx)
        desc = f"{item.get('model', '')}\n{item.get('desc', '')}"
        if item.get("opt_eq"):
            desc += f"\nΠροαιρετικός Εξοπλισμός:\n{item['opt_eq']}"
        row_cells[1].text = desc
        row_cells[2].text = str(qty)
        row_cells[3].text = f"{price:,.2f} €"
        row_cells[4].text = f"{line_net:,.2f} €"

    # Σύνολα
    grand_vat = grand_net * vat_rate
    grand_gross = grand_net + grand_vat
    vat_pct = int(round(vat_rate * 100))

    doc.add_paragraph()
    p_tot = doc.add_paragraph()
    p_tot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_tot.add_run(f"Καθαρή Αξία: {grand_net:,.2f} €\n")
    p_tot.add_run(f"Φ.Π.Α. {vat_pct}%: {grand_vat:,.2f} €\n")
    r_gross = p_tot.add_run(f"ΤΕΛΙΚΟ ΣΥΝΟΛΟ: {grand_gross:,.2f} €")
    r_gross.bold = True
    r_gross.font.size = Pt(11.5)

    # Επεξεργάσιμες Βεβαιώσεις / Καταλληλότητα
    if custom_footer_notes.strip():
        doc.add_paragraph()
        p_note = doc.add_paragraph(custom_footer_notes.strip())
        for run in p_note.runs:
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()    
    
# ==============================================================================
# ΚΥΡΙΩΣ ΕΦΑΡΜΟΓΗ STREAMLIT (ΕΝΙΑΙΟ ΠΑΝΩ ΣΤΟΙΧΕΙΩΝ ΕΚΔΟΤΗ / ΠΩΛΗΤΗ)
# ==============================================================================
st.title("🚜 Σύστημα Δημιουργίας Προσφορών")
def _get_petropoulos_sellers_dict(region_val):
    if region_val == "Θεσσαλονίκη":
        return PETROPOULOS_THESS_SELLERS_BY_EMAIL
    return PETROPOULOS_SELLERS_BY_EMAIL

def _apply_seller_email_fields(email_value, region_val="Αθήνα"):
    sellers_map = _get_petropoulos_sellers_dict(region_val)
    info = sellers_map.get(email_value, {})
    st.session_state["seller_name"] = info.get("name", "")
    st.session_state["seller_title"] = info.get("title", "")
    st.session_state["seller_phone"] = info.get("phone", "")
    st.session_state["seller_afm"] = info.get("afm", PETROPOULOS_COMMON_AFM)

def _sync_publisher_defaults(region_val, company_val):
    if company_val == "Πετρόπουλος":
        sellers_map = _get_petropoulos_sellers_dict(region_val)
        st.session_state["seller_afm"] = PETROPOULOS_COMMON_AFM
        emails_list = list(sellers_map.keys())
        current_email = st.session_state.get("seller_email", "")
        if current_email not in emails_list and emails_list:
            st.session_state["seller_email"] = emails_list[0]
            current_email = emails_list[0]
        _apply_seller_email_fields(current_email, region_val)
    elif region_val == "Αθήνα":
        preset = ATHENS_COMPANY_PRESETS.get(company_val, ATHENS_COMPANY_PRESETS["Πετρόπουλος"])
        st.session_state["seller_afm"] = preset.get("seller_afm", "")
        st.session_state["seller_name"] = preset.get("seller_name", "")
        st.session_state["seller_title"] = preset.get("seller_title", "")
        st.session_state["seller_email"] = preset.get("seller_email", "")
        st.session_state["seller_phone"] = preset.get("seller_phone", "")
    else:
        p_cfg = PARTNER_ASSETS_CONFIG.get(company_val, {})
        st.session_state["seller_name"] = company_val
        st.session_state["seller_title"] = ""
        st.session_state["seller_email"] = ""
        st.session_state["seller_phone"] = ""
        footer_ref = p_cfg.get("footer_gr", "")
        afm_match = re.search(r"ΑΦΜ:\s*(\d+)", footer_ref)
        st.session_state["seller_afm"] = afm_match.group(1) if afm_match else ""

with st.container(border=True):
    st.subheader("🏢 Στοιχεία Εκδότη & Πωλητή")
    col_pub1, col_pub2, col_pub3 = st.columns(3)

    with col_pub1:
        region = st.selectbox("Περιοχή", ["Αθήνα", "Θεσσαλονίκη"], key="pub_region")

    with col_pub2:
        available_companies = ATHENS_COMPANIES if region == "Αθήνα" else THESSALONIKI_PARTNERS
        if st.session_state.get("pub_company") not in available_companies:
            st.session_state["pub_company"] = available_companies[0]
        company = st.selectbox(
            "Εταιρεία" if region == "Αθήνα" else "Συνεργάτης",
            available_companies,
            key="pub_company"
        )

    with col_pub3:
        base_offer_date = st.date_input("Ημερομηνία Προσφοράς", value=datetime.today(), key="base_offer_date")

    state_signature = f"{region}||{company}"
    if st.session_state.get("_last_pub_signature") != state_signature:
        st.session_state["_last_pub_signature"] = state_signature
        _sync_publisher_defaults(region, company)

    effective_offer_date = get_company_offer_date(base_offer_date, region, company)
    if region == "Αθήνα" and company != "Πετρόπουλος":
        st.caption(f"Ημερομηνία προσφοράς ({company}): {effective_offer_date.strftime('%d/%m/%Y')}")

    partner_assets = {}
    petropoulos_stamp_path = None

    if region == "Θεσσαλονίκη" and company != "Πετρόπουλος":
        p_cfg = PARTNER_ASSETS_CONFIG.get(company, {})
        col_up1, col_up2 = st.columns(2)
        with col_up1:
            up_logo = st.file_uploader(f"Λογότυπο ({company})", type=["png", "jpg", "jpeg"], key=f"logo_{company}")
        with col_up2:
            up_sig = st.file_uploader(f"Υπογραφή / Σφραγίδα ({company})", type=["png", "jpg", "jpeg"], key=f"sig_{company}")

        partner_assets["logo"] = resolve_partner_asset(up_logo, p_cfg.get("logo_candidates", []))
        partner_assets["sig"] = resolve_partner_asset(up_sig, p_cfg.get("sig_candidates", []))

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        if company == "Πετρόπουλος":
            sellers_map = _get_petropoulos_sellers_dict(region)
            petropoulos_emails = list(sellers_map.keys())
            if st.session_state.get("seller_email") not in petropoulos_emails and petropoulos_emails:
                st.session_state["seller_email"] = petropoulos_emails[0]
                _apply_seller_email_fields(petropoulos_emails[0], region)

            def _on_petropoulos_email_change():
                _apply_seller_email_fields(st.session_state["seller_email"], region)

            seller_email = st.selectbox(
                "Email Πωλητή",
                petropoulos_emails,
                key="seller_email",
                on_change=_on_petropoulos_email_change
            )
        else:
            seller_email = st.text_input("Email Πωλητή", key="seller_email")

    with col_s2:
        seller_name = st.text_input("Όνομα Πωλητή", key="seller_name")

    with col_s3:
        seller_title = st.text_input("Τίτλος Πωλητή", key="seller_title")

    col_s4, col_s5 = st.columns(2)
    with col_s4:
        seller_phone = st.text_input("Τηλέφωνο / Κινητό Πωλητή", key="seller_phone")
    with col_s5:
        seller_afm = st.text_input("ΑΦΜ Εταιρείας", key="seller_afm")

    if company == "Πετρόπουλος":
        up_petropoulos_stamp = st.file_uploader(
            "Σφραγίδα / Υπογραφή Πωλητή Πετρόπουλου (προαιρετικό — αν δεν υπάρχει ήδη αρχείο στον φάκελο)",
            type=["png", "jpg", "jpeg"],
            key=f"petropoulos_stamp_{region}_{seller_email}"
        )
        petropoulos_stamp_path = resolve_petropoulos_seller_stamp(seller_email, up_petropoulos_stamp)

# --- ΣΤΟΙΧΕΙΑ ΠΕΛΑΤΗ ---
with st.container(border=True):
    st.subheader("👤 Στοιχεία Πελάτη")
    c1, c2, c3 = st.columns([2, 1.2, 1.3])
    with c1:
        client_name = st.text_input("Ονοματεπώνυμο / Επωνυμία Πελάτη", placeholder="π.χ. ΓΕΩΡΓΙΟΣ ΠΑΠΑΔΟΠΟΥΛΟΣ")
    with c2:
        client_afm = st.text_input("ΑΦΜ Πελάτη", placeholder="π.χ. 123456789")
    with c3:
        client_doy = st.text_input("Δ.Ο.Υ. Πελάτη", placeholder="π.χ. ΛΑΜΙΑΣ / ΕΔΕΣΣΑΣ")

    c4, c5 = st.columns(2)
    with c4:
        client_profession = st.text_input("Επάγγελμα Πελάτη", placeholder="π.χ. Αγρότης / Κτηνοτρόφος")
    with c5:
        client_mobile = st.text_input("Κινητό Πελάτη", placeholder="π.χ. 69XXXXXXXX")

    client_address = st.text_input("Διεύθυνση Πελάτη", placeholder="π.χ. Λεωφόρος Αθηνών 120, ΤΚ 10442")
# --- ΕΠΙΛΟΓΗ ΕΙΔΟΥΣ & ΠΡΟΣΘΗΚΗ ΣΤΗ ΛΙΣΤΑ ---
with st.container(border=True):
    st.subheader("➕ Επιλογή Μηχανήματος / Είδους")

    categories = sorted(list(set(v["cat"] for v in database.values() if isinstance(v, dict) and "cat" in v)))
    selected_cat = st.selectbox("Κατηγορία", categories)

    cat_models = [k for k, v in database.items() if isinstance(v, dict) and v.get("cat") == selected_cat]
    selected_model = st.selectbox("Μοντέλο", cat_models)

    item_info = database[selected_model]
    st.info(f"**{selected_model}** — {translate_info(item_info.get('info', item_info.get('desc', '')), is_english)} | Ενδεικτική Τιμή: **{item_info.get('price', 0.0):,.2f} €**")

    col_q, col_p, col_fl, col_ex = st.columns([1, 1.3, 1.3, 1.4])
    with col_q:
        qty = st.number_input("Ποσότητα", min_value=1, value=1, step=1)
    with col_p:
        custom_price = st.number_input("Τιμή Μονάδας (€)", min_value=0.0, value=float(item_info.get("price", 0.0)), step=100.0, format="%.2f")
    with col_fl:
        has_front_linkage = st.checkbox("Εμπρόσθια ανάρτηση", value=False)
    with col_ex:
        include_extras_block = st.checkbox("Περιλαμβάνει επιπλέον εξοπλισμό", value=False)

    auto_desc = generate_auto_description(
        model_key=selected_model,
        item_data=item_info,
        company_gr=company,
        has_front_linkage=has_front_linkage,
        include_extras_block=include_extras_block,
        is_en=is_english,
        region_gr=region
    )

    desc_input = st.text_area("Περιγραφή Είδους", value=auto_desc, height=150)

    preset_choice = st.selectbox("Έτοιμες Επιλογές Προαιρετικού Εξοπλισμού", list(PRESET_OPTIONAL_EQUIPMENT.keys()))
    preset_text = PRESET_OPTIONAL_EQUIPMENT.get(preset_choice)
    default_opt = translate_optional_equipment(preset_text, is_english) if preset_text else ""

    opt_eq_input = st.text_area(
        "Προαιρετικός Εξοπλισμός (μία επιλογή ανά γραμμή)",
        value=default_opt,
        key=f"opt_eq_{selected_model}_{preset_choice}_{is_english}",
        height=90
    )

    if st.button("Προσθήκη στη Λίστα Προσφοράς", type="primary"):
        is_custom_desc = (desc_input.strip() != auto_desc.strip())
        st.session_state.cart.append({
            "cat": selected_cat,
            "model": selected_model,
            "qty": int(qty),
            "price": float(custom_price),
            "desc": desc_input,
            "opt_eq": opt_eq_input.strip(),
            "has_front_linkage": has_front_linkage,
            "include_extras_block": include_extras_block,
            "custom_desc": is_custom_desc,
        })
        st.success(f"Προστέθηκε το {selected_model} (x{qty}).")

# --- ΛΙΣΤΑ ΠΡΟΣΦΟΡΑΣ & ΕΞΑΓΩΓΗ PDF ---
with st.container(border=True):
    st.subheader("📋 Λίστα Προσφοράς")

    vat_choice = st.radio(
        "Συντελεστής Φ.Π.Α. ανά είδος",
        options=[13, 24, 0],
        format_func=lambda x: "Χωρίς Φ.Π.Α." if x == 0 else f"{x}%",
        index=0,
        horizontal=True,
        key="vat_rate_choice"
    )
    vat_rate = vat_choice / 100.0

    if not st.session_state.cart:
        st.write("Δεν έχουν προστεθεί είδη ακόμη.")
    else:
        for idx, c_item in enumerate(st.session_state.cart):
            item_net = c_item["qty"] * c_item["price"]
            item_vat = item_net * vat_rate
            item_gross = item_net + item_vat
            c_col1, c_col2, c_col3 = st.columns([5.5, 1.5, 1])
            with c_col1:
                if vat_rate > 0:
                    st.write(
                        f"**{idx + 1}. {c_item['model']}** — {c_item['qty']} τεμ. × {c_item['price']:,.2f} € = "
                        f"**{item_net:,.2f} €** + Φ.Π.Α. {vat_choice}% ({item_vat:,.2f} €) = **{item_gross:,.2f} €**"
                    )
                else:
                    st.write(
                        f"**{idx + 1}. {c_item['model']}** — {c_item['qty']} τεμ. × {c_item['price']:,.2f} € = **{item_net:,.2f} €** (Χωρίς Φ.Π.Α.)"
                    )
            with c_col2:
                st.caption(c_item["cat"])
            with c_col3:
                if st.button("Αφαίρεση", key=f"remove_item_{idx}"):
                    st.session_state.cart.pop(idx)
                    st.rerun()

        if st.button("Καθαρισμός Λίστας"):
            st.session_state.cart = []
            st.rerun()

        st.divider()
        with st.expander("📝 Βεβαιώσεις & Καταλληλότητα (Επεξεργάσιμα)", expanded=True):
            col_kat, col_vev = st.columns(2)
            with col_kat:
                kat_choice = st.selectbox(
                    "Καταλληλότητα",
                    [
                        "Κείμενο για παρελκόμενα και CE",
                        "Κείμενο για τρακτέρ & έγκριση τύπου",
                        "Κείμενο και για τα δύο",
                        "Κανένα",
                    ],
                    index=0,
                )
            with col_vev:
                vev_choice = st.selectbox(
                    "Βεβαιώσεις",
                    [
                        "Κανένα",
                        "Κείμενο για ψεκαστικά",
                        "Κείμενο για συρόμενα",
                        "Κείμενο και για τα δύο",
                    ],
                    index=0,
                )

            KAT_TEXTS = {
                "Κείμενο για παρελκόμενα και CE": (
                    "*Τα περιγραφόμενα επενδυτικά αγαθά είναι καινούρια και αμεταχείριστα και διαθέτουν σήμανση CE, "
                    "πιστοποίηση και οτιδήποτε άλλο απαιτείται από την εθνική και ενωσιακή νομοθεσία."
                ),
                "Κείμενο για τρακτέρ & έγκριση τύπου": (
                    "*Ο περιγραφόμενος γεωργικός ελκυστήρας είναι καινούριος, αμεταχείριστος, σύγχρονος, "
                    "νέας τεχνολογίας, με έγκριση τύπου και επίπεδο ρύπων κινητήρα φάσης V."
                ),
                "Κείμενο και για τα δύο": (
                    "*Τα περιγραφόμενα επενδυτικά αγαθά είναι καινούρια και αμεταχείριστα και διαθέτουν σήμανση CE, "
                    "πιστοποίηση και οτιδήποτε άλλο απαιτείται από την εθνική και ενωσιακή νομοθεσία.\n"
                    "*Ο περιγραφόμενος γεωργικός ελκυστήρας είναι σύγχρονος, νέας τεχνολογίας, με έγκριση τύπου και επίπεδο ρύπων κινητήρα φάσης V."
                ),
                "Κανένα": "",
            }

            VEV_TEXTS = {
                "Κανένα": "",
                "Κείμενο για ψεκαστικά": (
                    "*Το ψεκαστικό μηχάνημα συνοδεύεται από όλα τα απαραίτητα πιστοποιητικά και πληροί τις προδιαγραφές επιθεώρησης."
                ),
                "Κείμενο για συρόμενα": (
                    "*Το συρόμενο μηχάνημα διαθέτει έγκριση/πιστοποίηση και πληροί τις απαιτήσεις ασφαλείας."
                ),
                "Κείμενο και για τα δύο": (
                    "*Το ψεκαστικό μηχάνημα συνοδεύεται από όλα τα απαραίτητα πιστοποιητικά και πληροί τις προδιαγραφές επιθεώρησης.\n"
                    "*Το συρόμενο μηχάνημα διαθέτει έγκριση/πιστοποίηση και πληροί τις απαιτήσεις ασφαλείας."
                ),
            }

            default_notes = "\n".join(filter(None, [KAT_TEXTS[kat_choice], VEV_TEXTS[vev_choice]]))
            custom_footer_notes = st.text_area(
                "Τελικό κείμενο (μπορείτε να το τροποποιήσετε ελεύθερα πριν την εξαγωγή):",
                value=default_notes,
                height=115,
            )
        
        
         
        def _build_cart_for_target_company(target_comp):
            adapted = []
            for item in st.session_state.cart:
                copy_item = dict(item)
                m_key = copy_item.get("model")
                if not copy_item.get("custom_desc", False) and m_key in database:
                    copy_item["desc"] = generate_auto_description(
                        model_key=m_key,
                        item_data=database[m_key],
                        company_gr=target_comp,
                        has_front_linkage=copy_item.get("has_front_linkage", False),
                        include_extras_block=copy_item.get("include_extras_block", False),
                        is_en=is_english,
                        region_gr=region
                    )
                adapted.append(copy_item)
            return adapted

        client_payload = {
            "name": client_name.strip() or ("ΠΕΛΑΤΗΣ" if not is_english else "CUSTOMER"),
            "afm": client_afm.strip(),
            "doy": client_doy.strip(),
            "profession": client_profession.strip(),
            "mobile": client_mobile.strip(),
            "address": client_address.strip(),
        }
        
        seller_payload = {
            "name": seller_name.strip(),
            "title": seller_title.strip(),
            "email": seller_email.strip(),
            "phone": seller_phone.strip(),
            "afm": seller_afm.strip(),
        }

        single_cart = _build_cart_for_target_company(company)
        pdf_data = generate_pdf_bytes(
            client_data=client_payload,
            seller_data=seller_payload,
            cart_items=single_cart,
            region=region,
            company=company,
            is_english=is_english,
            offer_date=effective_offer_date,
            partner_assets=partner_assets,
            petropoulos_stamp_path=petropoulos_stamp_path,
            vat_rate=vat_rate
        )

        safe_client = re.sub(r"[^A-Za-z0-9Α-Ωα-ωάέήίόύώ_-]+", "_", client_payload["name"]).strip("_") or "Prosfora"
        file_name_out = f"Prosfora_{company}_{safe_client}_{effective_offer_date.strftime('%Y%m%d')}.pdf"

        import io
        import zipfile

        zip_buf = io.BytesIO()
        all_region_companies = ATHENS_COMPANIES if region == "Αθήνα" else THESSALONIKI_PARTNERS
        ordered_companies = (
            ["Πετρόπουλος"] + [c for c in all_region_companies if c != "Πετρόπουλος"]
            if "Πετρόπουλος" in all_region_companies
            else list(all_region_companies)
        )

        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            markup_step = 0
            for comp_iter in ordered_companies:
                if comp_iter == "Πετρόπουλος":
                    extra_amount = 0.0
                else:
                    markup_step += 1
                    extra_amount = 500.0 * markup_step

                # Δημιουργούμε το καλάθι για τη συγκεκριμένη εταιρεία με την προσαύξηση
                comp_cart = _build_cart_for_target_company(comp_iter)
                for it in comp_cart:
                    if extra_amount > 0:
                        it["price"] = float(it.get("price", 0.0)) + extra_amount
                    # Επαναϋπολογίζουμε το κείμενο ειδικά για την τρέχουσα εταιρεία (comp_iter)
                    m_key = it.get("model", "")
                    if m_key in database and isinstance(database[m_key], dict):
                        it["desc"] = generate_auto_description(
                            model_key=m_key,
                            item_data=database[m_key],
                            company_gr=comp_iter,
                            has_front_linkage=it.get("has_front_linkage", False),
                            include_extras_block=it.get("include_extras_block", False),
                            is_en=is_english,
                            region_gr=region
                        )

                if comp_iter == company:
                    c_seller = seller_payload
                    c_date = effective_offer_date
                    c_p_assets = partner_assets
                    c_stamp = petropoulos_stamp_path
                elif comp_iter == "Πετρόπουλος":
                    s_map = _get_petropoulos_sellers_dict(region)
                    first_em = list(s_map.keys())[0]
                    s_inf = s_map[first_em]
                    c_seller = {
                        "name": s_inf.get("name", ""),
                        "title": s_inf.get("title", ""),
                        "email": first_em,
                        "phone": s_inf.get("phone", ""),
                        "afm": s_inf.get("afm", PETROPOULOS_COMMON_AFM),
                    }
                    c_date = get_company_offer_date(base_offer_date, region, comp_iter)
                    c_p_assets = {}
                    c_stamp = resolve_petropoulos_seller_stamp(first_em, None)
                elif region == "Αθήνα":
                    pr = ATHENS_COMPANY_PRESETS.get(comp_iter, {})
                    c_seller = {
                        "name": pr.get("seller_name", ""),
                        "title": pr.get("seller_title", ""),
                        "email": pr.get("seller_email", ""),
                        "phone": pr.get("seller_phone", ""),
                        "afm": pr.get("seller_afm", ""),
                    }
                    c_date = get_company_offer_date(base_offer_date, region, comp_iter)
                    c_p_assets = {}
                    c_stamp = None
                else:
                    pc = PARTNER_ASSETS_CONFIG.get(comp_iter, {})
                    afm_m = re.search(r"ΑΦΜ:\s*(\d+)", pc.get("footer_gr", ""))
                    c_seller = {
                        "name": comp_iter,
                        "title": "",
                        "email": "",
                        "phone": "",
                        "afm": afm_m.group(1) if afm_m else "",
                    }
                    c_date = base_offer_date
                    c_p_assets = {
                        "logo": resolve_partner_asset(None, pc.get("logo_candidates", [])),
                        "sig": resolve_partner_asset(None, pc.get("sig_candidates", [])),
                    }
                    c_stamp = None

                comp_pdf = generate_pdf_bytes(
                    client_data=client_payload,
                    seller_data=c_seller,
                    cart_items=comp_cart,
                    region=region,
                    company=comp_iter,
                    is_english=is_english,
                    offer_date=c_date,
                    partner_assets=c_p_assets,
                    petropoulos_stamp_path=c_stamp,
                    vat_rate=vat_rate
                )
                zf.writestr(f"Prosfora_{comp_iter}_{safe_client}_{c_date.strftime('%Y%m%d')}.pdf", comp_pdf)

        word_bytes = generate_word_bytes(
            seller_name=seller_payload["name"] or company,
            customer_name=client_payload["name"],
            customer_addr=client_payload["address"],
            customer_afm=client_payload["afm"],
            customer_phone=client_payload["mobile"],
            offer_date=effective_offer_date,
            cart_items=single_cart,
            vat_rate=vat_rate,
            custom_footer_notes=custom_footer_notes,
        )
        word_file_name = f"Prosfora_{company}_{safe_client}_{effective_offer_date.strftime('%Y%m%d')}.docx"

        col_dl1, col_dl2, col_dl3 = st.columns(3)
        with col_dl1:
            st.download_button(
                label=f"📄 PDF ({company})",
                data=pdf_data,
                file_name=file_name_out,
                mime="application/pdf",
                use_container_width=True
            )
        with col_dl2:
            st.download_button(
                label=f"📝 Word ({company})",
                data=word_bytes,
                file_name=word_file_name,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )
        with col_dl3:
            st.download_button(
                label=f"📦 Όλα ({region}) ZIP",
                data=zip_buf.getvalue(),
                file_name=f"Prosfores_{region}_{safe_client}_{base_offer_date.strftime('%Y%m%d')}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True
            )
            