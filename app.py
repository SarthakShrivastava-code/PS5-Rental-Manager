import base64
import io
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import streamlit as st
from supabase import create_client, Client

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="PS5 Fleet & Rental Manager",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- IST TIMEZONE HELPER ---
IST = timezone(timedelta(hours=5, minutes=30))

def now_ist() -> datetime:
    return datetime.now(IST)

# --- PASSWORD GATE ---
def check_password():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if st.session_state.authenticated:
        return True

    controller_image = base64.b64encode(
        (Path(__file__).resolve().parent / "assets" / "controller-reference.png").read_bytes()
    ).decode("ascii")
    login_css = """
        <style>
        #MainMenu, header, footer { display: none !important; }
        .stApp {
            position: relative;
            isolation: isolate;
            min-height: 100vh;
            color: #111;
            background: transparent !important;
            overflow: hidden;
        }
        .stApp::before {
            content: "";
            position: fixed;
            inset: -4%;
            z-index: -1;
            background-image:
                linear-gradient(rgba(0, 0, 0, 0.08), rgba(0, 0, 0, 0.12)),
                url("data:image/png;base64,IMAGE_DATA");
            background-size: cover;
            background-position: center 50%;
            background-repeat: no-repeat;
            animation: backgroundDrift 24s ease-in-out infinite alternate;
        }
        .block-container {
            max-width: 100vw !important;
            min-height: 100vh;
            padding: 0 !important;
        }
        @keyframes backgroundDrift {
            from { transform: scale(1.02) translateY(0); }
            to { transform: scale(1.08) translateY(-1vh); }
        }
        @keyframes loginBoxIn {
            from { opacity: 0; transform: translate(-50%, calc(-50% + 28px)) scale(0.97); }
            to { opacity: 1; transform: translate(-50%, -50%) scale(1); }
        }
        @keyframes loginBoxFloat {
            0%, 100% { transform: translate(-50%, -50%); }
            50% { transform: translate(-50%, calc(-50% - 6px)); }
        }
        @keyframes buttonPulse {
            0%, 100% { box-shadow: 0 0 16px rgba(255, 255, 255, 0.2); }
            50% { box-shadow: 0 0 28px rgba(255, 255, 255, 0.55); }
        }
        @keyframes glassPulse {
            0%, 100% { box-shadow: 0 18px 46px rgba(0, 0, 0, 0.32), inset 0 0 18px rgba(255, 255, 255, 0.04); }
            50% { box-shadow: 0 22px 56px rgba(0, 0, 0, 0.42), inset 0 0 24px rgba(255, 255, 255, 0.1); }
        }
        div[data-testid="stForm"] {
            position: fixed !important;
            z-index: 5;
            left: 50%;
            top: min(65vh, calc(100vh - 170px));
            width: min(430px, calc(100vw - 28px));
            height: auto !important;
            min-height: 0 !important;
            box-sizing: border-box;
            padding: 28px 30px 24px;
            color: #fff !important;
            background: rgba(10, 12, 24, 0.38) !important;
            border: 1.5px solid rgba(255, 255, 255, 0.58);
            border-radius: 24px;
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            animation: loginBoxIn 0.85s ease-out both, loginBoxFloat 6s ease-in-out 1s infinite, glassPulse 4s ease-in-out infinite;
        }
        div[data-testid="stForm"] > [data-testid="stVerticalBlock"] {
            height: auto !important;
            min-height: 0 !important;
        }
        div[data-testid="stForm"] h2 {
            color: #fff !important;
            text-align: center;
            text-shadow: 0 2px 12px rgba(0, 0, 0, 0.4);
        }
        div[data-testid="stForm"] p {
            color: rgba(255, 255, 255, 0.88) !important;
            text-align: center;
            text-shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
        }
        div[data-testid="stTextInput"] label {
            color: rgba(255, 255, 255, 0.94) !important;
            font-weight: 700 !important;
        }
        div[data-testid="stTextInputRootElement"] {
            background: transparent !important;
            border: 0 !important;
            border-bottom: 1.5px solid rgba(255, 255, 255, 0.86) !important;
            border-radius: 0 !important;
        }
        div[data-testid="stTextInput"] input {
            color: #fff !important;
            background: transparent !important;
            border: 0 !important;
            border-radius: 0 !important;
        }
        div[data-testid="stTextInput"] input:focus {
            box-shadow: none !important;
        }
        div[data-testid="stTextInput"] input::placeholder {
            color: rgba(255, 255, 255, 0.72) !important;
            opacity: 1;
        }
        div[data-testid="stTextInput"] button {
            color: #fff !important;
            background: transparent !important;
            border: 0 !important;
        }
        div[data-testid="stFormSubmitButton"] button {
            color: #111 !important;
            background: #fff !important;
            border: 1.5px solid #111 !important;
            border-radius: 999px !important;
            font-weight: 800 !important;
            transition: color 0.2s ease, background 0.2s ease, transform 0.2s ease !important;
            animation: buttonPulse 2.8s ease-in-out infinite;
        }
        div[data-testid="stFormSubmitButton"] p {
            color: #111 !important;
            text-shadow: none !important;
        }
        div[data-testid="stFormSubmitButton"] button:hover {
            color: #fff !important;
            background: #111 !important;
            transform: translateY(-2px);
            animation-play-state: paused;
        }
        div[data-testid="stFormSubmitButton"] button:hover p {
            color: #fff !important;
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                scroll-behavior: auto !important;
            }
        }
        </style>
    """.replace("IMAGE_DATA", controller_image)
    st.markdown(login_css, unsafe_allow_html=True)

    with st.form("admin_login_form", clear_on_submit=False):
        st.markdown(
            """
            <div style="margin-bottom: 14px; text-align: center;">
                <h2 style="margin: 4px 0 6px 0; font-size: 27px; font-weight: 800; color: #fff;">
                    Login
                </h2>
                <p style="margin: 0; font-size: 14px; color: rgba(255, 255, 255, 0.88);">
                    Sign in to manage consoles, rentals & revenue.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pwd = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )
        submitted = st.form_submit_button("Log in", use_container_width=True)

        if submitted:
            if pwd == st.secrets["APP_PASSWORD"]:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Access Denied: Invalid admin password.")

    return False

if not check_password():
    st.stop()

st.markdown(
    """
    <style>
    /* Deep Obsidian & Crimson Dark Theme */
    :root {
        color-scheme: dark;
    }
    [data-testid="stAppViewContainer"], .stApp {
        color: #f8fafc !important;
        background: radial-gradient(circle at 12% 10%, #2d040c 0%, #120206 38%, #070305 100%) !important;
    }
    [data-testid="stHeader"] {
        background: rgba(12, 3, 6, 0.85) !important;
        backdrop-filter: blur(14px);
    }
    .block-container {
        max-width: 1440px;
        padding: 1.6rem 2rem 3rem;
    }
    h1, h2, h3, h4 {
        color: #ffffff !important;
    }
    p, span, label, li, div {
        color: #e2e8f0;
    }

    /* Navigation Tabs Pill Bar */
    [data-testid="stTabs"] [role="tablist"] {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        width: fit-content;
        max-width: 100%;
        padding: 7px;
        background: rgba(20, 4, 8, 0.92) !important;
        border: 1px solid rgba(225, 29, 72, 0.25);
        border-radius: 999px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
    }
    [data-testid="stTabs"] [role="tab"] {
        min-height: 40px;
        padding: 0 16px;
        color: #cbd5e1 !important;
        background: transparent;
        border: 0;
        border-radius: 999px;
        transition: color 0.2s ease, background 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }
    [data-testid="stTabs"] [role="tab"] p,
    [data-testid="stTabs"] [role="tab"] span {
        color: #cbd5e1 !important;
    }
    [data-testid="stTabs"] [role="tab"]:hover {
        color: #ffffff !important;
        background: rgba(225, 29, 72, 0.16);
        transform: none;
    }
    [data-testid="stTabs"] [role="tab"]:hover p,
    [data-testid="stTabs"] [role="tab"]:hover span {
        color: #ffffff !important;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: #ffffff !important;
        background: linear-gradient(135deg, #e11d48, #9f1239) !important;
        box-shadow: 0 6px 18px rgba(225, 29, 72, 0.42);
        transform: none;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] p,
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] span {
        color: #ffffff !important;
    }
    /* Force-hide the bottom active tab highlight line everywhere */
    [data-testid="stTabs"] [data-baseweb="tab-highlight"],
    [data-testid="stTabs"] [data-baseweb="tab-border"],
    [data-testid="stTabs"] [role="tablist"] > div[style*="background"],
    [data-testid="stTabs"] [role="tablist"]::after,
    [data-testid="stTabs"] [role="tab"]::after,
    [data-testid="stTabs"] [role="tab"]::before,
    [data-testid="stTabs"] .react-aria-SelectionIndicator {
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        height: 0px !important;
        max-height: 0px !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    
    /* Ensure the pill itself has zero bottom border or outline */
    [data-testid="stTabs"] [role="tab"],
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        border: none !important;
        border-bottom: none !important;
        outline: none !important;
        box-shadow: none !important;
    }

    /* Metric Cards (Tab 4) */
    [data-testid="stMetric"] {
        padding: 16px;
        background: linear-gradient(160deg, rgba(36, 7, 14, 0.88) 0%, rgba(16, 4, 8, 0.94) 100%) !important;
        border: 1px solid rgba(225, 29, 72, 0.26) !important;
        border-radius: 16px;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] label {
        color: #cbd5e1 !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
        color: #ffffff !important;
        font-weight: 800 !important;
    }

    /* Cards & Expanders */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: rgba(225, 29, 72, 0.22) !important;
        border-radius: 16px !important;
        background: linear-gradient(180deg, rgba(28, 6, 12, 0.86) 0%, rgba(14, 4, 7, 0.92) 100%) !important;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }
    [data-testid="stExpander"] {
        background: rgba(18, 4, 8, 0.88) !important;
        border: 1px solid rgba(225, 29, 72, 0.22) !important;
        border-radius: 12px !important;
    }
    [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {
        color: #f8fafc !important;
        font-weight: 600 !important;
    }

    /* Widget Labels, Radio & Checkboxes */
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
    [data-testid="stRadio"] label, [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] label, [data-testid="stCheckbox"] p {
        color: #f1f5f9 !important;
        font-weight: 600 !important;
    }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
        color: #94a3b8 !important;
    }

    /* Inputs, Textareas & Selectboxes */
    input, textarea {
        color: #ffffff !important;
        background: rgba(15, 4, 8, 0.95) !important;
        border-color: rgba(225, 29, 72, 0.28) !important;
        border-radius: 10px !important;
    }
    input:focus, textarea:focus {
        border-color: #f43f5e !important;
        box-shadow: 0 0 0 3px rgba(244, 63, 94, 0.22) !important;
    }
    div[data-baseweb="select"] > div {
        background-color: rgba(15, 4, 8, 0.95) !important;
        color: #ffffff !important;
        border-color: rgba(225, 29, 72, 0.28) !important;
        border-radius: 10px !important;
    }
    div[data-baseweb="select"] span, div[data-baseweb="select"] div {
        color: #ffffff !important;
    }

    /* Secondary Buttons (Refresh Data, Save, Update, Add Console) */
    button[kind="secondary"],
    div[data-testid="stFormSubmitButton"] button[kind="secondary"] {
        color: #f8fafc !important;
        background: rgba(38, 9, 16, 0.95) !important;
        border: 1px solid rgba(225, 29, 72, 0.35) !important;
        border-radius: 10px !important;
    }
    button[kind="secondary"] p, button[kind="secondary"] span,
    div[data-testid="stFormSubmitButton"] button[kind="secondary"] p {
        color: #f8fafc !important;
    }
    button[kind="secondary"]:hover {
        background: rgba(225, 29, 72, 0.24) !important;
        border-color: #f43f5e !important;
    }

    /* Primary & Action Link Buttons (WhatsApp, Email, Confirm, Excel) */
    button[kind="primary"], a[data-testid="stLinkButton"] {
        color: #ffffff !important;
        background: linear-gradient(135deg, #e11d48, #be123c) !important;
        border: 1px solid #f43f5e !important;
        border-radius: 10px !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    button[kind="primary"] p, button[kind="primary"] span,
    a[data-testid="stLinkButton"] p, a[data-testid="stLinkButton"] span {
        color: #ffffff !important;
    }
    button[kind="primary"]:hover, a[data-testid="stLinkButton"]:hover {
        background: linear-gradient(135deg, #f43f5e, #e11d48) !important;
        box-shadow: 0 6px 18px rgba(225, 29, 72, 0.38);
        transform: translateY(-1px);
    }

    /* Inline Code Badges (Dates, Phone Numbers) */
    code {
        color: #fda4af !important;
        background: rgba(225, 29, 72, 0.18) !important;
        border: 1px solid rgba(225, 29, 72, 0.28) !important;
        padding: 2px 6px !important;
        border-radius: 6px !important;
    }

    /* Divider Line */
    hr {
        border-color: rgba(225, 29, 72, 0.2) !important;
    }

    /* Alerts (Busy, Available, Info) */
    [data-testid="stAlert"] { border-radius: 12px; }
    [data-testid="stAlert"] p { color: #f8fafc !important; }

    a { color: #fb7185; }

    /* Kill BaseWeb active tab bottom highlight bar unconditionally */
    div[data-baseweb="tab-highlight"],
    div[data-baseweb="tab-border"],
    [role="tablist"] > div:not([role="tab"]),
    button[role="tab"]::after,
    button[role="tab"]::before {
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        height: 0 !important;
        width: 0 !important;
        background: transparent !important;
        border: none !important;
    }

    /* Make active pill completely clean with no bottom stripe */
    button[role="tab"][aria-selected="true"] {
        border: none !important;
        border-bottom: 0px solid transparent !important;
        box-shadow: none !important;
        overflow: hidden !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- SUPABASE CONNECTION ---
def init_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"].strip(), st.secrets["SUPABASE_KEY"].strip())

supabase = init_supabase()

# --- DATA LOADERS ---
def fetch_table(query):
    res = query.execute()
    if isinstance(res.data, str):
        st.error(f"Supabase API Error: {res.data}")
        st.stop()
    return res.data or []


def load_data():
    consoles = fetch_table(supabase.table("consoles").select("*").order("id"))
    if not consoles:
        supabase.table("consoles").insert(
            [
                {"name": "PS5 #1", "status": "Available", "notes": "Standard Disc Edition"},
                {"name": "PS5 #2", "status": "Available", "notes": "Standard Disc Edition"},
                {"name": "PS5 #3", "status": "Available", "notes": "Standard Disc Edition"},
                {"name": "PS5 #4", "status": "Available", "notes": "Standard Disc Edition"},
            ]
        ).execute()
        consoles = fetch_table(supabase.table("consoles").select("*").order("id"))

    packages = fetch_table(supabase.table("packages").select("*").order("days"))
    if not packages:
        supabase.table("packages").insert(
            [
                {"category": "console", "label": "1 Day (Includes Games)", "days": 1, "default_price": 800},
                {"category": "console", "label": "3 Days (Includes Games)", "days": 3, "default_price": 1500},
                {"category": "console", "label": "7 Days (Includes Games)", "days": 7, "default_price": 2500},
                {"category": "console", "label": "15 Days (Includes Games)", "days": 15, "default_price": 3500},
                {"category": "controller", "label": "No Extra Controller", "days": 0, "default_price": 0},
                {"category": "controller", "label": "Extra Controller - 3 Days", "days": 3, "default_price": 150},
                {"category": "controller", "label": "Extra Controller - 7 Days", "days": 7, "default_price": 250},
                {"category": "controller", "label": "Extra Controller - 15 Days", "days": 15, "default_price": 450},
                {"category": "controller", "label": "Extra Controller - 30 Days", "days": 30, "default_price": 750},
            ]
        ).execute()
        packages = fetch_table(supabase.table("packages").select("*").order("days"))

    clients = fetch_table(supabase.table("clients").select("*").order("full_name"))
    bookings = fetch_table(
        supabase.table("bookings")
        .select("*, consoles(name), clients(full_name, phone, email, digital_id_verified)")
        .order("start_datetime", desc=True)
    )
    expenses = fetch_table(
        supabase.table("expenses").select("*").order("expense_date", desc=True)
    )
    settings_raw = fetch_table(supabase.table("app_settings").select("*"))
    if not settings_raw:
        supabase.table("app_settings").insert(
            [
                {"key": "default_deposit", "value": "2500"},
                {
                    "key": "terms_and_conditions",
                    "value": "• Digital ID (first-time renters)\n• Home delivery included\n• Refundable security deposit: ₹2,500\n• Signed rental agreement & handover photo with console required",
                },
                {
                    "key": "whatsapp_booking_template",
                    "value": "Hi {name}, your {console} booking ({package}) is confirmed! Rental: ₹{rent} + Refundable Deposit: ₹{deposit}. Return date: {end_date}. Terms: {terms}",
                },
                {
                    "key": "whatsapp_reminder_template",
                    "value": "Hi {name}, friendly reminder that your {console} rental ends on {end_date}. Please keep the console & controllers ready for pickup. Your ₹{deposit} security deposit will be refunded upon inspection!",
                },
            ]
        ).execute()
        settings_raw = fetch_table(supabase.table("app_settings").select("*"))

    settings = {row["key"]: row["value"] for row in settings_raw if isinstance(row, dict)}
    return consoles, packages, clients, bookings, expenses, settings

consoles, packages, clients, bookings, expenses, settings = load_data()

# --- HELPER FUNCTIONS ---
def format_wa_link(phone: str, message: str) -> str:
    clean_phone = "".join(filter(str.isdigit, str(phone)))
    if len(clean_phone) == 10:
        clean_phone = "91" + clean_phone
    encoded_msg = urllib.parse.quote(message)
    return f"https://wa.me/{clean_phone}?text={encoded_msg}"

def format_mailto_link(email: str, subject: str, body: str) -> str:
    if not email:
        return ""
    return f"mailto:{email}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"

def generate_excel_backup(consoles, clients, bookings, expenses) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # Flatten bookings for clean Excel export
        flat_bookings = []
        for b in bookings:
            flat_bookings.append(
                {
                    "Booking ID": b["id"],
                    "Console": b["consoles"]["name"] if b.get("consoles") else b["console_id"],
                    "Client": b["clients"]["full_name"] if b.get("clients") else b["client_id"],
                    "Phone": b["clients"]["phone"] if b.get("clients") else "",
                    "Package": b["package_label"],
                    "Extra Controller": f"{b['extra_controller_label']} (x{b['extra_controller_qty']})",
                    "Start": b["start_datetime"],
                    "End (Free Date)": b["end_datetime"],
                    "Standard Price (₹)": b["standard_price"],
                    "Final Price (₹)": b["final_rental_price"],
                    "Discount Given (₹)": float(b["standard_price"]) - float(b["final_rental_price"]),
                    "Discount Reason": b.get("discount_reason", ""),
                    "Security Deposit (₹)": b["security_deposit"],
                    "Deposit Status": b["deposit_status"],
                    "Payment Status": b["payment_status"],
                    "Booking Status": b["booking_status"],
                }
            )
        pd.DataFrame(flat_bookings).to_excel(writer, sheet_name="Bookings", index=False)
        pd.DataFrame(expenses).to_excel(writer, sheet_name="Expenses", index=False)
        pd.DataFrame(clients).to_excel(writer, sheet_name="Clients", index=False)
        pd.DataFrame(consoles).to_excel(writer, sheet_name="Consoles", index=False)
    return output.getvalue()

# --- HEADER & TOP BAR ---
col_title, col_refresh = st.columns([4, 1])
with col_title:
    st.title("🎮 PS5 Fleet & Rental Manager")
with col_refresh:
    st.write("")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()

# --- MAIN NAVIGATION TABS ---
tab_fleet, tab_book, tab_clients, tab_finance, tab_analytics, tab_settings = st.tabs(
    [
        "🟢 Live Fleet & Schedule",
        "➕ New Booking",
        "👥 Clients & Outreach",
        "💰 Profit, Expenses & Excel",
        "📊 Past Clients & Analytics",
        "⚙️ Settings (No-Code)",
    ]
)

# ==========================================
# TAB 1: LIVE FLEET & SCHEDULE
# ==========================================
with tab_fleet:
    st.subheader("Live Console Status (4 Units)")
    active_bookings = [b for b in bookings if b["booking_status"] == "Active"]
    upcoming_bookings = [b for b in bookings if b["booking_status"] == "Upcoming"]

    cols = st.columns(len(consoles) if consoles else 4)
    current_time = now_ist()

    for idx, console in enumerate(consoles):
        with cols[idx % len(cols)]:
            c_id = console["id"]
            c_active = [b for b in active_bookings if b["console_id"] == c_id]

            with st.container(border=True):
                st.markdown(f"### {console['name']}")
                if console["status"] == "Maintenance":
                    st.warning("🛠️ UNDER MAINTENANCE")
                    st.caption(console.get("notes") or "Check settings to re-enable")
                elif c_active:
                    b = c_active[0]
                    end_dt = datetime.fromisoformat(b["end_datetime"]).astimezone(IST)
                    time_left = end_dt - current_time
                    hours_left = round(time_left.total_seconds() / 3600, 1)

                    if hours_left < 0:
                        st.error(f"🔴 OVERDUE by {abs(hours_left)} hrs!")
                    else:
                        st.error(f"🔴 BUSY (Free in {hours_left} hrs)")

                    client_name = b["clients"]["full_name"] if b.get("clients") else "Unknown"
                    client_phone = b["clients"]["phone"] if b.get("clients") else ""
                    client_email = b["clients"]["email"] if b.get("clients") else ""

                    st.markdown(f"**Client:** {client_name}")
                    st.markdown(f"**Gets Free:** `{end_dt.strftime('%d %b %Y, %I:%M %p')}`")
                    st.markdown(
                        f"**Rent:** ₹{b['final_rental_price']} ({b['payment_status']}) | "
                        f"**Deposit:** ₹{b['security_deposit']} ({b['deposit_status']})"
                    )

                    # Quick WhatsApp & Email Reminder
                    rem_msg = settings.get("whatsapp_reminder_template", "").format(
                        name=client_name,
                        console=console["name"],
                        end_date=end_dt.strftime("%d %b %Y, %I:%M %p"),
                        deposit=b["security_deposit"],
                    )
                    wa_url = format_wa_link(client_phone, rem_msg)
                    st.link_button("📲 WhatsApp Reminder", wa_url, use_container_width=True)

                    if client_email:
                        mail_url = format_mailto_link(
                            client_email,
                            f"PS5 Rental Return Reminder - {console['name']}",
                            rem_msg,
                        )
                        st.link_button("✉️ Email Client", mail_url, use_container_width=True)

                    # Return / Complete Console Action
                    with st.expander("✅ Mark Returned & Refund Deposit"):
                        dep_action = st.selectbox(
                            "Deposit Action",
                            ["Refunded", "Deducted (Damage/Late)", "Collected"],
                            key=f"dep_{b['id']}",
                        )
                        pay_action = st.selectbox(
                            "Rental Payment Status",
                            ["Paid", "Pending", "Partial"],
                            index=["Paid", "Pending", "Partial"].index(b["payment_status"]),
                            key=f"pay_{b['id']}",
                        )
                        if st.button("Complete Booking & Free PS5", key=f"done_{b['id']}", type="primary"):
                            supabase.table("bookings").update(
                                {
                                    "booking_status": "Completed",
                                    "deposit_status": dep_action,
                                    "payment_status": pay_action,
                                }
                            ).eq("id", b["id"]).execute()
                            supabase.table("consoles").update({"status": "Available"}).eq(
                                "id", c_id
                            ).execute()
                            st.success(f"{console['name']} is now Available!")
                            st.rerun()
                else:
                    st.success("🟢 AVAILABLE NOW")
                    st.caption("Ready for immediate delivery")
                    # Check next upcoming booking for this console
                    c_up = [b for b in upcoming_bookings if b["console_id"] == c_id]
                    if c_up:
                        next_start = datetime.fromisoformat(c_up[-1]["start_datetime"]).astimezone(IST)
                        st.info(f"Next booked: {next_start.strftime('%d %b, %I:%M %p')}")

    st.divider()
    st.subheader("📅 Active & Upcoming Schedule")
    sched_rows = []
    for b in active_bookings + upcoming_bookings:
        s_dt = datetime.fromisoformat(b["start_datetime"]).astimezone(IST)
        e_dt = datetime.fromisoformat(b["end_datetime"]).astimezone(IST)
        sched_rows.append(
            {
                "ID": b["id"],
                "Console": b["consoles"]["name"] if b.get("consoles") else "",
                "Status": b["booking_status"],
                "Client": b["clients"]["full_name"] if b.get("clients") else "",
                "Phone": b["clients"]["phone"] if b.get("clients") else "",
                "Package": b["package_label"],
                "Start": s_dt.strftime("%d %b %Y, %I:%M %p"),
                "Free Date": e_dt.strftime("%d %b %Y, %I:%M %p"),
                "Final Rent (₹)": b["final_rental_price"],
                "Payment": b["payment_status"],
            }
        )
    if sched_rows:
        st.dataframe(pd.DataFrame(sched_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No active or upcoming bookings right now.")

    st.divider()
    st.subheader("Booking Cancellation & Cleanup")
    st.caption("Cancel first, then permanently delete only that booking. The client profile and other bookings are kept.")

    active_and_upcoming = active_bookings + upcoming_bookings
    if active_and_upcoming:
        st.markdown("#### Mark a booking as cancelled")
        for booking in active_and_upcoming:
            client_name = booking["clients"]["full_name"] if booking.get("clients") else f"Client #{booking['client_id']}"
            console_name = booking["consoles"]["name"] if booking.get("consoles") else f"Console #{booking['console_id']}"
            with st.expander(f"{client_name} — {console_name} — Booking #{booking['id']} ({booking['booking_status']})"):
                st.warning("Use this only after the customer has cancelled. Active rentals will be freed if no other active booking uses the console.")
                confirm_cancel = st.checkbox(
                    "I confirm this booking was cancelled by the customer.",
                    key=f"confirm_cancel_{booking['id']}",
                )
                if st.button(
                    "Mark Booking Cancelled",
                    key=f"cancel_booking_{booking['id']}",
                    disabled=not confirm_cancel,
                ):
                    supabase.table("bookings").update(
                        {"booking_status": "Cancelled"}
                    ).eq("id", booking["id"]).execute()

                    other_active = any(
                        other["id"] != booking["id"]
                        and other["console_id"] == booking["console_id"]
                        and other["booking_status"] == "Active"
                        for other in bookings
                    )
                    console = next(
                        (item for item in consoles if item["id"] == booking["console_id"]),
                        None,
                    )
                    if (
                        booking["booking_status"] == "Active"
                        and not other_active
                        and console
                        and console["status"] != "Maintenance"
                    ):
                        supabase.table("consoles").update(
                            {"status": "Available"}
                        ).eq("id", booking["console_id"]).execute()
                    st.rerun()

    cancelled_bookings = [
        booking for booking in bookings if booking["booking_status"] == "Cancelled"
    ]
    if cancelled_bookings:
        st.markdown("#### Permanently delete a cancelled booking")
        for booking in cancelled_bookings:
            client_name = booking["clients"]["full_name"] if booking.get("clients") else f"Client #{booking['client_id']}"
            console_name = booking["consoles"]["name"] if booking.get("consoles") else f"Console #{booking['console_id']}"
            with st.expander(f"{client_name} — {console_name} — Booking #{booking['id']}"):
                st.error("This permanently removes only the booking record. The client profile and other bookings will remain.")
                confirm_delete = st.checkbox(
                    "I understand this booking cannot be restored.",
                    key=f"confirm_delete_booking_{booking['id']}",
                )
                if st.button(
                    "Delete Cancelled Booking",
                    key=f"delete_cancelled_booking_{booking['id']}",
                    type="primary",
                    disabled=not confirm_delete,
                ):
                    supabase.table("bookings").delete().eq("id", booking["id"]).execute()
                    st.rerun()
    else:
        st.info("No cancelled bookings are available to delete.")

# ==========================================
# TAB 2: NEW BOOKING (AUTO-PRICE + DISCOUNT)
# ==========================================
with tab_book:
    st.subheader("➕ Create New PS5 Rental Booking")

    client_mode = st.radio(
        "Client Type", ["Existing Client", "New First-Time Client"], horizontal=True
    )

    selected_client_id = None
    new_client_data = {}

    if client_mode == "Existing Client":
        if not clients:
            st.warning("No existing clients yet. Switch to 'New First-Time Client'.")
        else:
            client_map = {f"{c['full_name']} ({c['phone']})": c for c in clients}
            chosen_c_label = st.selectbox("Select Client", list(client_map.keys()))
            chosen_c = client_map[chosen_c_label]
            selected_client_id = chosen_c["id"]
            if chosen_c.get("digital_id_verified"):
                st.success("✅ Digital ID already verified on file.")
            else:
                st.warning("⚠️ Digital ID NOT verified yet for this client!")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            new_name = st.text_input("Full Name *")
        with c2:
            new_phone = st.text_input("WhatsApp Phone Number *")
        with c3:
            new_email = st.text_input("Email Address (Optional)")
        new_address = st.text_input("Home Delivery Address *")
        new_id_verified = st.checkbox(
            "Digital ID Collected & Verified (Mandatory for first-time renters)"
        )
        new_client_data = {
            "full_name": new_name,
            "phone": new_phone,
            "email": new_email,
            "address": new_address,
            "digital_id_verified": new_id_verified,
        }

    st.markdown("---")
    console_pkgs = [p for p in packages if p["category"] == "console"]
    ctrl_pkgs = [p for p in packages if p["category"] == "controller"]

    col1, col2, col3 = st.columns(3)
    with col1:
        avail_consoles = {
            f"{c['name']} ({c['status']})": c for c in consoles if c["status"] != "Maintenance"
        }
        chosen_console_label = st.selectbox("Select PS5 Unit", list(avail_consoles.keys()))
        chosen_console = avail_consoles[chosen_console_label]

    with col2:
        c_pkg_map = {f"{p['label']} — ₹{int(p['default_price'])}": p for p in console_pkgs}
        chosen_cpkg_label = st.selectbox("PS5 Rental Package", list(c_pkg_map.keys()))
        chosen_cpkg = c_pkg_map[chosen_cpkg_label]

    with col3:
        ctrl_pkg_map = {f"{p['label']} — ₹{int(p['default_price'])}": p for p in ctrl_pkgs}
        chosen_ctrl_label = st.selectbox("Extra Controller Package", list(ctrl_pkg_map.keys()))
        chosen_ctrl = ctrl_pkg_map[chosen_ctrl_label]
        ctrl_qty = st.number_input("Extra Controller Qty", min_value=0, max_value=4, value=0 if chosen_ctrl["days"] == 0 else 1)

    # Auto Price Calculation + Manual Discount Override
    standard_total = float(chosen_cpkg["default_price"]) + (
        float(chosen_ctrl["default_price"]) * ctrl_qty
    )

    p1, p2, p3 = st.columns(3)
    with p1:
        st.metric("Standard Package Price", f"₹{int(standard_total)}")
    with p2:
        final_price = st.number_input(
            "Final Rental Price (₹) [Edit for Discount]",
            min_value=0.0,
            value=standard_total,
            step=50.0,
        )
    with p3:
        discount_reason = st.text_input(
            "Discount Note (if edited)",
            placeholder="e.g., Repeat customer / Festive offer",
        )

    # Dates & Deposit
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        start_date = st.date_input("Delivery Date", value=now_ist().date())
    with d2:
        start_time = st.time_input("Delivery Time", value=now_ist().time().replace(second=0, microsecond=0))
    with d3:
        default_end = datetime.combine(start_date, start_time) + timedelta(days=int(chosen_cpkg["days"]))
        end_date = st.date_input("Return Date (Gets Free)", value=default_end.date())
    with d4:
        end_time = st.time_input("Return Time", value=default_end.time())

    f1, f2, f3 = st.columns(3)
    with f1:
        sec_deposit = st.number_input(
            "Refundable Security Deposit (₹)",
            min_value=0.0,
            value=float(settings.get("default_deposit", 2500)),
            step=500.0,
        )
    with f2:
        pay_status = st.selectbox("Rental Payment Status", ["Paid", "Pending", "Partial"])
    with f3:
        b_status = st.selectbox("Booking Status", ["Active", "Upcoming"])

    st.markdown("**Mandatory Handover Checklist (T&Cs):**")
    chk1, chk2 = st.columns(2)
    with chk1:
        doc_signed = st.checkbox("✍️ Rental Document Signed")
    with chk2:
        photo_clicked = st.checkbox("📸 Handover Photo Clicked with Product")

    if st.button("🚀 Confirm & Save Booking", type="primary", use_container_width=True):
        # 1. Create client if new, or validate existing selection
        if client_mode == "New First-Time Client":
            if not new_client_data["full_name"] or not new_client_data["phone"]:
                st.error("Please enter client's Full Name and Phone Number.")
                st.stop()
            res = supabase.table("clients").insert(new_client_data).execute()
            selected_client_id = res.data[0]["id"]
            c_name_for_msg = new_client_data["full_name"]
            c_phone_for_msg = new_client_data["phone"]
        else:
            if not clients or not selected_client_id:
                st.error("No existing client selected. Switch to 'New First-Time Client' above.")
                st.stop()
            c_name_for_msg = chosen_c["full_name"]
            c_phone_for_msg = chosen_c["phone"]

        start_dt = datetime.combine(start_date, start_time, tzinfo=IST)
        end_dt = datetime.combine(end_date, end_time, tzinfo=IST)

        booking_payload = {
            "console_id": chosen_console["id"],
            "client_id": selected_client_id,
            "package_label": chosen_cpkg["label"],
            "extra_controller_label": chosen_ctrl["label"],
            "extra_controller_qty": ctrl_qty,
            "start_datetime": start_dt.isoformat(),
            "end_datetime": end_dt.isoformat(),
            "standard_price": standard_total,
            "final_rental_price": final_price,
            "discount_reason": discount_reason,
            "security_deposit": sec_deposit,
            "deposit_status": "Collected",
            "payment_status": pay_status,
            "agreement_signed": doc_signed,
            "handover_photo_taken": photo_clicked,
            "booking_status": b_status,
        }
        supabase.table("bookings").insert(booking_payload).execute()

        if b_status == "Active":
            supabase.table("consoles").update({"status": "Rented"}).eq(
                "id", chosen_console["id"]
            ).execute()

        st.success(f"Booking confirmed for {chosen_console['name']}!")

        # Generate instant WhatsApp confirmation link
        conf_msg = settings.get("whatsapp_booking_template", "").format(
            name=c_name_for_msg,
            console=chosen_console["name"],
            package=chosen_cpkg["label"],
            rent=int(final_price),
            deposit=int(sec_deposit),
            end_date=end_dt.strftime("%d %b %Y, %I:%M %p"),
            terms=settings.get("terms_and_conditions", ""),
        )
        st.link_button(
            "📲 Send WhatsApp Confirmation & T&Cs Now",
            format_wa_link(c_phone_for_msg, conf_msg),
            type="primary",
        )

# ==========================================
# TAB 3: CLIENTS CRM & DIRECT OUTREACH
# ==========================================
with tab_clients:
    st.subheader("👥 Client Database & 1-Click Messaging")

    search_q = st.text_input("🔍 Search Client by Name or Phone")
    filtered_clients = [
        c
        for c in clients
        if search_q.lower() in c["full_name"].lower() or search_q in c["phone"]
    ]

    for c in filtered_clients:
        with st.container(border=True):
            c_col1, c_col2, c_col3 = st.columns([3, 2, 2])
            with c_col1:
                id_badge = "✅ Digital ID Verified" if c.get("digital_id_verified") else "⚠️ ID Pending"
                st.markdown(f"**{c['full_name']}** — `{c['phone']}` ({id_badge})")
                st.caption(f"Email: {c.get('email') or 'N/A'} | Address: {c.get('address') or 'N/A'}")
            with c_col2:
                custom_msg = f"Hi {c['full_name']}, hope you're enjoying gaming! Let us know if you'd like to book a PS5 again."
                st.link_button(
                    "📲 WhatsApp Message",
                    format_wa_link(c["phone"], custom_msg),
                    use_container_width=True,
                )
            with c_col3:
                if c.get("email"):
                    st.link_button(
                        "✉️ Send Email",
                        format_mailto_link(c["email"], "PS5 Rental Update", custom_msg),
                        use_container_width=True,
                    )

            with st.expander("✏️ Edit Client Details"):
                with st.form(f"edit_client_{c['id']}"):
                    e_name = st.text_input("Name", value=c["full_name"])
                    e_phone = st.text_input("Phone", value=c["phone"])
                    e_email = st.text_input("Email", value=c.get("email") or "")
                    e_addr = st.text_input("Address", value=c.get("address") or "")
                    e_id = st.checkbox("Digital ID Verified", value=bool(c.get("digital_id_verified")))
                    if st.form_submit_button("Save Changes"):
                        supabase.table("clients").update(
                            {
                                "full_name": e_name,
                                "phone": e_phone,
                                "email": e_email,
                                "address": e_addr,
                                "digital_id_verified": e_id,
                            }
                        ).eq("id", c["id"]).execute()
                        st.success("Client updated!")
                        st.rerun()

    st.markdown("---")
    with st.expander("🗑️ Delete Existing Client"):
        if not clients:
            st.info("No clients found.")
        else:
            client_options = {
                f"{client.get('full_name') or 'Unknown'} ({client.get('phone') or 'N/A'}) — ID: {client['id']}": client["id"]
                for client in clients
            }
            selected_client_label = st.selectbox(
                "Select client to delete",
                list(client_options.keys()),
                key="delete_client_select",
            )
            selected_client_id = client_options[selected_client_label]
            selected_client_bookings = [
                booking
                for booking in bookings
                if booking.get("client_id") == selected_client_id
            ]
            delete_their_bookings = st.checkbox(
                f"Also permanently delete all {len(selected_client_bookings)} linked booking(s)",
                value=False,
                key=f"delete_client_bookings_{selected_client_id}",
            )
            if selected_client_bookings and not delete_their_bookings:
                st.warning(
                    "This client has linked bookings. Select the option above to delete "
                    "the bookings too; otherwise the client cannot be deleted."
                )
            confirm_client_delete = st.checkbox(
                "I understand this permanently deletes the selected client and cannot be undone.",
                key=f"confirm_client_delete_{selected_client_id}",
            )
            if st.button(
                "🚨 Permanently Delete Client",
                type="primary",
                key=f"btn_delete_client_{selected_client_id}",
                disabled=(
                    not confirm_client_delete
                    or (bool(selected_client_bookings) and not delete_their_bookings)
                ),
            ):
                if selected_client_bookings:
                    active_console_ids = {
                        booking["console_id"]
                        for booking in selected_client_bookings
                        if booking.get("booking_status") == "Active"
                    }
                    supabase.table("bookings").delete().eq(
                        "client_id", selected_client_id
                    ).execute()
                    for console_id in active_console_ids:
                        other_active_booking = any(
                            booking.get("client_id") != selected_client_id
                            and booking.get("console_id") == console_id
                            and booking.get("booking_status") == "Active"
                            for booking in bookings
                        )
                        console = next(
                            (item for item in consoles if item["id"] == console_id),
                            None,
                        )
                        if (
                            console
                            and console["status"] == "Rented"
                            and not other_active_booking
                        ):
                            supabase.table("consoles").update(
                                {"status": "Available"}
                            ).eq("id", console_id).execute()
                supabase.table("clients").delete().eq(
                    "id", selected_client_id
                ).execute()
                st.cache_data.clear()
                st.rerun()

# ==========================================
# TAB 4: FINANCE, PROFIT & EXCEL EXPORT
# ==========================================
with tab_finance:
    st.subheader("💰 Earnings, Expenses & Net Profit")

    df_b = pd.DataFrame(bookings) if bookings else pd.DataFrame()
    df_e = pd.DataFrame(expenses) if expenses else pd.DataFrame()

    # Month filter
    all_months = ["All Time"]
    if not df_b.empty:
        df_b["month"] = pd.to_datetime(df_b["start_datetime"]).dt.strftime("%Y-%m")
        all_months += sorted(df_b["month"].unique().tolist(), reverse=True)
    if not df_e.empty:
        df_e["month"] = pd.to_datetime(df_e["expense_date"]).dt.strftime("%Y-%m")
        for m in df_e["month"].unique():
            if m not in all_months:
                all_months.append(m)

    selected_month = st.selectbox("Filter Period", all_months)

    if selected_month != "All Time":
        if not df_b.empty:
            df_b = df_b[df_b["month"] == selected_month]
        if not df_e.empty:
            df_e = df_e[df_e["month"] == selected_month]

    # Exclude cancelled bookings from earnings
    valid_b = df_b[df_b["booking_status"] != "Cancelled"] if not df_b.empty else pd.DataFrame()

    total_earnings = float(valid_b["final_rental_price"].sum()) if not valid_b.empty else 0.0
    total_discounts = (
        float((valid_b["standard_price"] - valid_b["final_rental_price"]).sum())
        if not valid_b.empty
        else 0.0
    )
    held_deposits = (
        float(valid_b[valid_b["deposit_status"] == "Collected"]["security_deposit"].sum())
        if not valid_b.empty
        else 0.0
    )
    total_expenses = float(df_e["amount"].sum()) if not df_e.empty else 0.0
    net_profit = total_earnings - total_expenses

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Gross Rental Earnings", f"₹{int(total_earnings):,}")
    m2.metric("Total Expenses", f"₹{int(total_expenses):,}")
    m3.metric("Net Profit", f"₹{int(net_profit):,}")
    m4.metric("Deposits Held (Refundable)", f"₹{int(held_deposits):,}")
    m5.metric("Discounts Given", f"₹{int(total_discounts):,}")

    st.divider()
    col_exp_form, col_exp_list = st.columns([1, 2])

    with col_exp_form:
        st.markdown("#### 🧾 Log New Expense")
        with st.form("add_expense_form"):
            exp_date = st.date_input("Date", value=now_ist().date())
            exp_cat = st.selectbox(
                "Category",
                ["New Games / Discs", "Controller / Console Repair", "PS Plus Subscription", "Delivery Fuel / Porter", "Marketing", "Other"],
            )
            exp_amt = st.number_input("Amount (₹)", min_value=1.0, step=50.0)
            exp_desc = st.text_input("Description", placeholder="e.g., FC 26 disc / analog stick fix")
            if st.form_submit_button("Add Expense", type="primary", use_container_width=True):
                supabase.table("expenses").insert(
                    {
                        "expense_date": str(exp_date),
                        "category": exp_cat,
                        "amount": exp_amt,
                        "description": exp_desc,
                    }
                ).execute()
                st.success("Expense logged!")
                st.rerun()

    with col_exp_list:
        st.markdown("#### Recent Expenses")
        if not df_e.empty:
            st.dataframe(
                df_e[["expense_date", "category", "amount", "description"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No expenses recorded for this period.")

        with st.expander("🗑️ Delete an Expense"):
            if not expenses:
                st.info("No expenses are available to delete.")
            else:
                expense_options = {
                    f"#{expense['id']} | {expense.get('expense_date', '')} | "
                    f"{expense.get('category', '')} | ₹{float(expense.get('amount') or 0):,.0f} | "
                    f"{expense.get('description') or ''}": expense["id"]
                    for expense in expenses
                }
                selected_expense_label = st.selectbox(
                    "Select expense to delete",
                    list(expense_options.keys()),
                    key="delete_expense_select",
                )
                selected_expense_id = expense_options[selected_expense_label]
                confirm_expense_delete = st.checkbox(
                    "I understand this permanently removes the expense from Net Profit.",
                    key=f"confirm_expense_delete_{selected_expense_id}",
                )
                if st.button(
                    "Permanently Delete Expense",
                    type="primary",
                    key=f"btn_delete_expense_{selected_expense_id}",
                    disabled=not confirm_expense_delete,
                ):
                    supabase.table("expenses").delete().eq(
                        "id", selected_expense_id
                    ).execute()
                    st.cache_data.clear()
                    st.rerun()

    st.divider()
    st.subheader("🛠️ Manage, Edit or Delete Bookings")
    if not bookings:
        st.info("No bookings are available to manage.")
    else:
        booking_options = {}
        booking_by_id = {booking["id"]: booking for booking in bookings}
        for booking in bookings:
            client_info = booking.get("clients") or {}
            console_info = booking.get("consoles") or {}
            booking_options[
                f"#{booking['id']} | {client_info.get('full_name') or 'Unknown'} | "
                f"{console_info.get('name') or ''} | "
                f"₹{float(booking.get('final_rental_price') or 0):,.0f} | "
                f"{booking.get('booking_status') or 'Unknown'}"
            ] = booking["id"]
        selected_booking_label = st.selectbox(
            "Select a booking to edit or delete",
            list(booking_options.keys()),
            key="manage_booking_select",
        )
        selected_booking_id = booking_options[selected_booking_label]
        selected_booking = booking_by_id[selected_booking_id]

        col_edit_booking, col_delete_booking = st.columns([2, 1])
        with col_edit_booking:
            current_standard_price = float(selected_booking.get("standard_price") or 0)
            current_final_price = float(selected_booking.get("final_rental_price") or 0)
            current_discount = max(
                0.0, current_standard_price - current_final_price
            )
            current_status = selected_booking.get("booking_status") or "Active"
            status_options = ["Active", "Upcoming", "Completed", "Cancelled"]
            if current_status not in status_options:
                status_options.insert(0, current_status)

            with st.form(f"edit_booking_finance_{selected_booking_id}"):
                new_standard_price = st.number_input(
                    "Standard Price (₹)",
                    min_value=0.0,
                    value=current_standard_price,
                    step=100.0,
                )
                new_discount = st.number_input(
                    "Discount Given (₹)",
                    min_value=0.0,
                    value=current_discount,
                    step=50.0,
                )
                new_final_price = max(0.0, new_standard_price - new_discount)
                st.caption(f"Final rental price after discount: ₹{new_final_price:,.0f}")
                new_discount_reason = st.text_input(
                    "Discount Reason",
                    value=selected_booking.get("discount_reason") or "",
                )
                new_booking_status = st.selectbox(
                    "Booking Status",
                    status_options,
                    index=status_options.index(current_status),
                )
                if st.form_submit_button("💾 Save Booking Changes"):
                    if new_discount > new_standard_price:
                        st.error("Discount cannot exceed the standard price.")
                    else:
                        supabase.table("bookings").update(
                            {
                                "standard_price": new_standard_price,
                                "final_rental_price": new_final_price,
                                "discount_reason": new_discount_reason,
                                "booking_status": new_booking_status,
                            }
                        ).eq("id", selected_booking_id).execute()

                        if current_status == "Active" and new_booking_status != "Active":
                            other_active_booking = any(
                                booking["id"] != selected_booking_id
                                and booking.get("console_id")
                                == selected_booking.get("console_id")
                                and booking.get("booking_status") == "Active"
                                for booking in bookings
                            )
                            console = next(
                                (
                                    item
                                    for item in consoles
                                    if item["id"] == selected_booking.get("console_id")
                                ),
                                None,
                            )
                            if (
                                console
                                and console["status"] == "Rented"
                                and not other_active_booking
                            ):
                                supabase.table("consoles").update(
                                    {"status": "Available"}
                                ).eq("id", console["id"]).execute()
                        elif (
                            current_status != "Active"
                            and new_booking_status == "Active"
                        ):
                            console = next(
                                (
                                    item
                                    for item in consoles
                                    if item["id"] == selected_booking.get("console_id")
                                ),
                                None,
                            )
                            if console and console["status"] != "Maintenance":
                                supabase.table("consoles").update(
                                    {"status": "Rented"}
                                ).eq("id", console["id"]).execute()

                        st.cache_data.clear()
                        st.rerun()

        with col_delete_booking:
            st.warning(
                "Deleting permanently removes this booking from rental earnings."
            )
            confirm_booking_delete = st.checkbox(
                "I understand this booking cannot be restored.",
                key=f"confirm_booking_delete_{selected_booking_id}",
            )
            if st.button(
                "🗑️ Delete This Booking",
                type="primary",
                key=f"btn_delete_booking_{selected_booking_id}",
                disabled=not confirm_booking_delete,
            ):
                supabase.table("bookings").delete().eq(
                    "id", selected_booking_id
                ).execute()
                if selected_booking.get("booking_status") == "Active":
                    other_active_booking = any(
                        booking["id"] != selected_booking_id
                        and booking.get("console_id")
                        == selected_booking.get("console_id")
                        and booking.get("booking_status") == "Active"
                        for booking in bookings
                    )
                    console = next(
                        (
                            item
                            for item in consoles
                            if item["id"] == selected_booking.get("console_id")
                        ),
                        None,
                    )
                    if (
                        console
                        and console["status"] == "Rented"
                        and not other_active_booking
                    ):
                        supabase.table("consoles").update(
                            {"status": "Available"}
                        ).eq("id", console["id"]).execute()
                st.cache_data.clear()
                st.rerun()

    st.divider()
    st.markdown("#### 📥 Download Complete Business Data (Excel)")
    excel_bytes = generate_excel_backup(consoles, clients, bookings, expenses)
    st.download_button(
        label="📊 Download Excel Report (.xlsx)",
        data=excel_bytes,
        file_name=f"PS5_Rental_Report_{now_ist().strftime('%Y_%m_%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )

# ==========================================
# TAB 5: PAST CLIENTS & ANALYTICS
# ==========================================
with tab_analytics:
    st.header("📊 Past Clients & Monthly Revenue Analytics")

    if not bookings:
        st.info("No booking history found yet.")
    else:
        history_rows = []
        for booking in bookings:
            client_info = booking.get("clients") or {}
            console_info = booking.get("consoles") or {}
            history_rows.append(
                {
                    "Booking ID": booking.get("id"),
                    "Client ID": booking.get("client_id"),
                    "Client Name": client_info.get("full_name")
                    or f"Client #{booking.get('client_id', 'Unknown')}",
                    "Phone": client_info.get("phone") or "",
                    "Console": console_info.get("name") or "",
                    "Package": booking.get("package_label") or "",
                    "Start Date": booking.get("start_datetime") or "",
                    "Return Date": booking.get("end_datetime") or "",
                    "Final Rent (₹)": booking.get("final_rental_price") or 0,
                    "Booking Status": booking.get("booking_status") or "Unknown",
                    "Payment Status": booking.get("payment_status") or "",
                }
            )

        history_df = pd.DataFrame(history_rows)
        parsed_dates = pd.to_datetime(
            history_df["Start Date"], errors="coerce", utc=True
        ).dt.tz_convert(IST)
        history_df["Month"] = parsed_dates.dt.strftime("%Y-%m")

        filter_month, filter_status, filter_search = st.columns(3)
        months = ["All"] + sorted(
            history_df["Month"].dropna().unique().tolist(),
            reverse=True,
        )
        with filter_month:
            selected_history_month = st.selectbox(
                "Filter by Month",
                months,
                key="history_month_filter",
            )
        statuses = ["All"] + sorted(
            history_df["Booking Status"].dropna().unique().tolist()
        )
        with filter_status:
            selected_history_status = st.selectbox(
                "Filter by Status",
                statuses,
                key="history_status_filter",
            )
        with filter_search:
            history_search = st.text_input(
                "Search Client / Phone",
                placeholder="Type name or number...",
                key="history_search",
            )

        filtered_history = history_df.copy()
        if selected_history_month != "All":
            filtered_history = filtered_history[
                filtered_history["Month"] == selected_history_month
            ]
        if selected_history_status != "All":
            filtered_history = filtered_history[
                filtered_history["Booking Status"] == selected_history_status
            ]
        if history_search:
            name_match = filtered_history["Client Name"].astype(str).str.contains(
                history_search,
                case=False,
                na=False,
                regex=False,
            )
            phone_match = filtered_history["Phone"].astype(str).str.contains(
                history_search,
                case=False,
                na=False,
                regex=False,
            )
            filtered_history = filtered_history[name_match | phone_match]

        revenue_bookings = filtered_history[
            filtered_history["Booking Status"] != "Cancelled"
        ]
        revenue_values = pd.to_numeric(
            revenue_bookings["Final Rent (₹)"], errors="coerce"
        ).fillna(0)
        total_revenue = float(revenue_values.sum())
        total_bookings = len(filtered_history)
        unique_clients = filtered_history["Client ID"].nunique()
        average_booking_value = (
            total_revenue / len(revenue_bookings) if not revenue_bookings.empty else 0.0
        )

        metric_revenue, metric_bookings, metric_clients, metric_average = st.columns(4)
        metric_revenue.metric("Total Revenue (Filtered)", f"₹{total_revenue:,.0f}")
        metric_bookings.metric("Total Bookings", f"{total_bookings}")
        metric_clients.metric("Unique Clients", f"{unique_clients}")
        metric_average.metric("Avg. Booking Value", f"₹{average_booking_value:,.0f}")
        st.caption("Cancelled bookings are excluded from revenue and average-value metrics.")

        st.markdown("---")
        st.subheader("📈 Monthly Revenue Trend")
        monthly_source = history_df[
            history_df["Booking Status"] != "Cancelled"
        ].copy()
        monthly_source["Final Rent (₹)"] = pd.to_numeric(
            monthly_source["Final Rent (₹)"], errors="coerce"
        ).fillna(0)
        monthly_revenue = (
            monthly_source.dropna(subset=["Month"])
            .groupby("Month", as_index=False)["Final Rent (₹)"]
            .sum()
        )
        if monthly_revenue.empty:
            st.info("Not enough valid booking dates for a monthly revenue chart.")
        else:
            st.bar_chart(
                monthly_revenue.set_index("Month")["Final Rent (₹)"],
                color="#e11d48",
            )

        st.subheader(f"📋 Past Clients & Booking History ({len(filtered_history)} records)")
        st.dataframe(filtered_history, use_container_width=True, hide_index=True)

        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            filtered_history.to_excel(
                writer,
                index=False,
                sheet_name="Past_Clients",
            )
        excel_buffer.seek(0)
        st.download_button(
            label="📥 Download Filtered History as Excel (.xlsx)",
            data=excel_buffer,
            file_name=f"PS5_Past_Clients_{selected_history_month.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )

# ==========================================
# TAB 6: NO-CODE SETTINGS (FOR YOUR FRIEND)
# ==========================================
with tab_settings:
    st.subheader("⚙️ Business Settings (Edit Without Any Code)")

    st.markdown("#### 1. Edit Rental Rates & Extra Controller Prices")
    for pkg in packages:
        with st.form(f"pkg_{pkg['id']}"):
            c1, c2, c3, c4 = st.columns([3, 1, 2, 1])
            with c1:
                p_label = st.text_input("Package Label", value=pkg["label"])
            with c2:
                p_days = st.number_input("Days", value=int(pkg["days"]), min_value=0)
            with c3:
                p_price = st.number_input("Price (₹)", value=float(pkg["default_price"]), min_value=0.0, step=50.0)
            with c4:
                st.write("")
                st.write("")
                if st.form_submit_button("Save"):
                    supabase.table("packages").update(
                        {"label": p_label, "days": p_days, "default_price": p_price}
                    ).eq("id", pkg["id"]).execute()
                    st.success("Updated!")
                    st.rerun()

    st.divider()
    st.markdown("#### 2. Manage PS5 Units (Add 5th PS5 or Toggle Maintenance)")
    for c in consoles:
        with st.form(f"con_{c['id']}"):
            cc1, cc2, cc3, cc4 = st.columns([2, 2, 3, 1])
            with cc1:
                cn_name = st.text_input("Console Name", value=c["name"])
            with cc2:
                cn_status = st.selectbox(
                    "Status",
                    ["Available", "Rented", "Maintenance"],
                    index=["Available", "Rented", "Maintenance"].index(c["status"]),
                )
            with cc3:
                cn_notes = st.text_input("Notes", value=c.get("notes") or "")
            with cc4:
                st.write("")
                st.write("")
                if st.form_submit_button("Update"):
                    supabase.table("consoles").update(
                        {"name": cn_name, "status": cn_status, "notes": cn_notes}
                    ).eq("id", c["id"]).execute()
                    st.success("Console updated!")
                    st.rerun()

    with st.form("add_new_console"):
        nc1, nc2 = st.columns([3, 1])
        with nc1:
            new_con_name = st.text_input("Add New Console (e.g., PS5 #5)")
        with nc2:
            st.write("")
            st.write("")
            if st.form_submit_button("➕ Add Console"):
                if new_con_name:
                    supabase.table("consoles").insert({"name": new_con_name, "status": "Available"}).execute()
                    st.success(f"Added {new_con_name}!")
                    st.rerun()

    st.divider()
    st.markdown("#### 3. Edit Security Deposit, T&Cs & WhatsApp Templates")
    with st.form("settings_form"):
        s_dep = st.text_input("Default Security Deposit (₹)", value=settings.get("default_deposit", "2500"))
        s_terms = st.text_area("Terms & Conditions", value=settings.get("terms_and_conditions", ""), height=120)
        s_book_tpl = st.text_area(
            "WhatsApp Booking Confirmation Template (Variables: {name}, {console}, {package}, {rent}, {deposit}, {end_date}, {terms})",
            value=settings.get("whatsapp_booking_template", ""),
            height=100,
        )
        s_rem_tpl = st.text_area(
            "WhatsApp Return Reminder Template (Variables: {name}, {console}, {end_date}, {deposit})",
            value=settings.get("whatsapp_reminder_template", ""),
            height=100,
        )
        if st.form_submit_button("💾 Save All Templates & Rules", type="primary"):
            updates = [
                {"key": "default_deposit", "value": s_dep},
                {"key": "terms_and_conditions", "value": s_terms},
                {"key": "whatsapp_booking_template", "value": s_book_tpl},
                {"key": "whatsapp_reminder_template", "value": s_rem_tpl},
            ]
            for item in updates:
                supabase.table("app_settings").upsert(item).execute()
            st.success("Settings saved!")
            st.rerun()
