import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import time
import io
import os
import json
import base64
import hashlib
import secrets
import urllib.parse
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from apify_client import ApifyClient

def fmt_num(val, decimals: int = 0) -> str:
    """Định dạng số hàng nghìn bằng dấu chấm (.) theo chuẩn Việt Nam."""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return str(val)
    if decimals == 0:
        return f"{int(round(v)):,}".replace(",", ".")
    return f"{v:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")

def dot_number_input(label: str, value: int, key: str = None, min_value: int = 0, help: str = None, in_form: bool = False) -> int:
    """Ô nhập số hiển thị dấu chấm (.) phân tách hàng nghìn cho số >= 1.000."""
    def _reformat():
        if key and key in st.session_state:
            d = "".join(ch for ch in str(st.session_state[key]) if ch.isdigit())
            if d:
                st.session_state[key] = fmt_num(max(min_value, int(d)))
    kwargs = {"value": fmt_num(int(value)), "help": help}
    if key:
        kwargs["key"] = key
        if not in_form:
            kwargs["on_change"] = _reformat
    raw = st.text_input(label, **kwargs)
    digits = "".join(ch for ch in str(raw) if ch.isdigit())
    val = int(digits) if digits else int(value)
    return max(min_value, val)

# ══════════════════════════════════════════════════════════════
#  CẤU HÌNH GỬI EMAIL THẬT CÔNG TY LIVE CHANNEL
# ══════════════════════════════════════════════════════════════
LIVECHANNEL_EMAIL = "thychauuyen.livechannel@gmail.com"
LIVECHANNEL_APP_PWD = "xurwjtcwkgvqofvs"

def send_real_email_to_koc(receiver_email: str, subject: str, content: str):
    try:
        msg = MIMEMultipart()
        msg['From'] = f"Live Channel Management <{LIVECHANNEL_EMAIL}>"
        msg['To'] = receiver_email
        msg['Subject'] = subject
        msg.attach(MIMEText(content, 'plain', 'utf-8'))
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(LIVECHANNEL_EMAIL, LIVECHANNEL_APP_PWD)
            server.send_message(msg)
        return True, "Thành công"
    except Exception as e:
        return False, str(e)

# ══════════════════════════════════════════════════════════════
#  DANH MỤC SẢN PHẨM MẪU (SAMPLES) GỬI KOC
# ══════════════════════════════════════════════════════════════
AVAILABLE_PRODUCTS = [
    "Viên giặt",
    "Nước rửa chén",
    "Viên treo bồn cầu",
    "Chai xịt bếp"
]

# ══════════════════════════════════════════════════════════════
#  CẤU HÌNH GIAO DIỆN HỆ THỐNG
# ══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Hệ Thống Quản Trị Chiến Dịch & Đề Xuất KOC — Live Channel",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    html { font-size: 20px !important; }
    .stApp { background-color: #F0F6FF; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 20px; overflow-x: hidden !important; }
    .block-container { padding: 1.3rem 1.4rem 2rem 1.4rem !important; max-width: 100% !important; overflow-x: hidden !important; box-sizing: border-box !important; }
    header[data-testid="stHeader"] { background: transparent !important; height: 2.4rem !important; }
    .stMarkdown p, .stMarkdown li { font-size: 19px !important; line-height: 1.6 !important; }
    label[data-testid="stWidgetLabel"] p { font-size: 18.5px !important; font-weight: 600 !important; color: #0F172A !important; }
    input, textarea, div[data-baseweb="select"] { font-size: 18.5px !important; }

    /* Thanh chạy chữ (Ticker) mang nhận diện Live Channel: Xanh Navy - Ocean Blue + Chấm đỏ LIVE */
    @keyframes lc_marquee {
        0%   { transform: translateX(0%); }
        100% { transform: translateX(-50%); }
    }
    @keyframes lc_pulse {
        0%, 100% { opacity: 1; }
        50%      { opacity: 0.4; }
    }
    .lc-ticker-wrap {
        width: 100%;
        margin: 0 0 14px 0;
        background: linear-gradient(90deg, #0F172A 0%, #1E3A8A 55%, #0369A1 100%);
        border-radius: 12px;
        display: flex;
        align-items: center;
        height: 44px;
        overflow: hidden;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .lc-ticker-badge {
        background: linear-gradient(135deg, #DC2626 0%, #EF4444 100%);
        color: #FFFFFF;
        font-weight: 800;
        font-size: 13.5px;
        padding: 6px 18px;
        border-radius: 12px 999px 999px 12px;
        white-space: nowrap;
        z-index: 2;
        box-shadow: 4px 0 14px rgba(220, 38, 38, 0.35);
        display: flex;
        align-items: center;
        gap: 8px;
        height: 100%;
        flex-shrink: 0;
    }
    .lc-live-dot {
        width: 8px;
        height: 8px;
        background: #FFFFFF;
        border-radius: 50%;
        display: inline-block;
        animation: lc_pulse 1.4s infinite;
    }
    .lc-ticker-track {
        display: flex;
        white-space: nowrap;
        animation: lc_marquee 30s linear infinite;
        font-weight: 700;
        font-size: 14px;
        color: #E0F2FE;
        letter-spacing: 0.4px;
    }
    .lc-ticker-track:hover { animation-play-state: paused; }

    /* Thanh bên (Sidebar) màu trắng tinh gọn + nút Ocean Blue */
    section[data-testid="stSidebar"] {
        background: #FFFFFF !important;
        border-right: 1px solid #DBEAFE !important;
        box-shadow: 4px 0 20px rgba(2, 132, 199, 0.06) !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button {
        border-radius: 14px !important;
        padding: 12px 14px !important;
        text-align: left !important;
        justify-content: flex-start !important;
        border: 1px solid #DBEAFE !important;
        transition: all 0.2s ease !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(90deg, #1D4ED8 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 6px 16px rgba(2, 132, 199, 0.28) !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="secondary"] {
        background: #F8FAFC !important;
        color: #1E293B !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="secondary"]:hover {
        background: #E0F2FE !important;
        border-color: #38BDF8 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button p {
        font-size: 15.5px !important;
        font-weight: 700 !important;
        text-align: left !important;
    }

    /* Nút bấm chính bo tròn phong cách Live Channel */
    div[data-testid="stButton"] button[kind="primary"],
    div[data-testid="stFormSubmitButton"] button[kind="primary"] {
        background: linear-gradient(90deg, #1D4ED8 0%, #0284C7 100%) !important;
        border: none !important;
        border-radius: 999px !important;
        box-shadow: 0 6px 18px rgba(2, 132, 199, 0.24) !important;
    }
    div[data-testid="stButton"] button p, div[data-testid="stDownloadButton"] button p, div[data-testid="stFormSubmitButton"] button p { font-size: 18px !important; font-weight: 700 !important; }
    div[data-testid="stExpander"] summary p { font-size: 18.5px !important; font-weight: 700 !important; }

    .main-header {
        background: linear-gradient(135deg, #0F172A 0%, #1D4ED8 55%, #06B6D4 100%);
        padding: 20px 28px; border-radius: 18px; margin: 0 0 18px 0;
        color: white; box-shadow: 0 8px 26px rgba(2, 132, 199, 0.2);
    }
    .main-header h1 { color: white; font-size: 30px !important; font-weight: 800; margin: 0 0 4px 0; }
    .main-header p  { color: #E0F2FE; font-size: 17px !important; margin: 0; }
    
    .kpi-card {
        background: white; border-radius: 18px; padding: 18px 20px;
        text-align: center; box-shadow: 0 6px 22px rgba(2, 132, 199, 0.06);
        border: 1px solid #DBEAFE; border-top: 5px solid #0284C7;
    }
    .kpi-number { font-size: 30px !important; font-weight: 800; color: #1D4ED8; }
    .kpi-label  { font-size: 14.5px !important; color: #64748B; margin-top: 4px; font-weight: 700; text-transform: uppercase; }
    
    .koc-card {
        background: white; border-radius: 18px; padding: 20px 24px;
        margin-bottom: 14px; box-shadow: 0 6px 20px rgba(2, 132, 199, 0.05);
        border: 1px solid #DBEAFE; border-left: 6px solid #0284C7;
        font-size: 18px !important;
    }
    .tracker-card {
        background: white; border-radius: 18px; padding: 22px 26px;
        margin-bottom: 14px; box-shadow: 0 6px 20px rgba(2, 132, 199, 0.05);
        border: 1px solid #DBEAFE;
        font-size: 18.5px !important;
    }
    .tracker-card span, .tracker-card a, .tracker-card b { font-size: 18.5px !important; }
    .tracker-card .tracker-koc-name { font-size: 24px !important; }
    .status-badge-done {
        background-color: #CCFBF1; color: #0F766E; border: 1px solid #5EEAD4; font-weight: 800;
        padding: 8px 18px; border-radius: 999px; font-size: 17px !important; display: inline-block;
    }
    .status-badge-warn {
        background-color: #FEF3C7; color: #B45309; border: 1px solid #FCD34D; font-weight: 800;
        padding: 8px 18px; border-radius: 999px; font-size: 17px !important; display: inline-block;
    }
    .status-badge-danger {
        background-color: #FEE2E2; color: #B91C1C; border: 1px solid #FCA5A5; font-weight: 800;
        padding: 8px 18px; border-radius: 999px; font-size: 17px !important; display: inline-block;
    }
    @media (max-width: 1400px) {
        html { font-size: 16px !important; }
        .stApp { font-size: 16px; }
        .stMarkdown p, .stMarkdown li { font-size: 15.5px !important; }
        label[data-testid="stWidgetLabel"] p, input, textarea, div[data-baseweb="select"],
        div[data-testid="stButton"] button p, div[data-testid="stDownloadButton"] button p,
        div[data-testid="stFormSubmitButton"] button p, div[data-testid="stExpander"] summary p { font-size: 15px !important; }
        .main-header h1 { font-size: 24px !important; }
        .main-header p { font-size: 14px !important; }
    }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

APIFY_TOKEN = os.getenv("APIFY_TOKEN", "").strip()
DATA_FILE = "campaign_data.json"
USERS_FILE = "users.json"
AUDIT_FILE = "audit_logs.json"
SESSIONS_FILE = "sessions.json"
today = datetime.date.today()

def _load_sessions() -> dict:
    if os.path.exists(SESSIONS_FILE):
        try:
            with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_sessions(sessions: dict):
    try:
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(sessions, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def _hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def load_users() -> dict:
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    default_users = {
        "admin": {
            "password": _hash_pw("123456"),
            "full_name": "Quản trị viên Live Channel",
            "role": "Admin / Trưởng phòng",
            "created_at": today.strftime("%d/%m/%Y")
        }
    }
    save_users(default_users)
    return default_users

def save_users(users: dict):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def load_audit_logs() -> list:
    if os.path.exists(AUDIT_FILE):
        try:
            with open(AUDIT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def log_action(action: str, detail: str):
    """Ghi nhận lịch sử thao tác theo đúng tài khoản đăng nhập để kiểm soát sai sót."""
    user = st.session_state.get("current_user") or {}
    logs = load_audit_logs()
    logs.insert(0, {
        "Thời gian": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "Tài khoản": user.get("username", "unknown"),
        "Họ tên": user.get("full_name", "Chưa xác định"),
        "Vai trò": user.get("role", ""),
        "Thao tác": action,
        "Chi tiết": detail
    })
    try:
        with open(AUDIT_FILE, "w", encoding="utf-8") as f:
            json.dump(logs[:200], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════
#  CƠ CHẾ LƯU DỮ LIỆU THẬT VĨNH VIỄN (FILE JSON)
# ══════════════════════════════════════════════════════════════
def save_campaigns(campaigns):
    try:
        serializable = []
        for c in campaigns:
            c_copy = dict(c)
            c_copy["start_date"] = c_copy["start_date"].isoformat() if isinstance(c_copy["start_date"], datetime.date) else str(c_copy["start_date"])
            c_copy["end_date"] = c_copy["end_date"].isoformat() if isinstance(c_copy["end_date"], datetime.date) else str(c_copy["end_date"])
            new_kocs = []
            for k in c_copy.get("kocs", []):
                k_copy = dict(k)
                k_copy["deadline"] = k_copy["deadline"].isoformat() if isinstance(k_copy["deadline"], datetime.date) else str(k_copy["deadline"])
                new_kocs.append(k_copy)
            c_copy["kocs"] = new_kocs
            serializable.append(c_copy)
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def load_campaigns():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for c in data:
                if isinstance(c.get("start_date"), str):
                    c["start_date"] = datetime.date.fromisoformat(c["start_date"])
                if isinstance(c.get("end_date"), str):
                    c["end_date"] = datetime.date.fromisoformat(c["end_date"])
                for k in c.get("kocs", []):
                    if isinstance(k.get("deadline"), str):
                        k["deadline"] = datetime.date.fromisoformat(k["deadline"])
                    if "target_videos" not in k:
                        k["target_videos"] = c.get("required_videos", 1)
            return data
        except Exception:
            pass
    return None

loaded_data = load_campaigns()
if "campaigns" not in st.session_state:
    if loaded_data:
        st.session_state.campaigns = loaded_data
    else:
        st.session_state.campaigns = [
            {
                "id": "CAMP-01",
                "name": "Chiến dịch Nhà Mình Bao Sạch — DMG Cleaners",
                "brand": "DMG Cleaners Việt Nam",
                "industry": "Gia dụng & Đời sống",
                "budget": 35000000,
                "start_date": today - datetime.timedelta(days=10),
                "end_date": today + datetime.timedelta(days=12),
                "required_videos": 1,
                "hashtag": "#nhaminhbaosach #nuocruachen #dmgcleaners",
                "kocs": [
                    {
                        "id": "@trangvoreview1",
                        "name": "Trang Võ",
                        "followers": 1036,
                        "er": 1.3,
                        "fee": 2500000,
                        "phone": "0987123456",
                        "email": "trangvo.review@gmail.com",
                        "target_videos": 1,
                        "videos_posted": 1,
                        "video_link": "https://www.tiktok.com/@trangvoreview1",
                        "status": "Đã đăng video hoàn tất",
                        "deadline": today - datetime.timedelta(days=2)
                    },
                    {
                        "id": "@babibubuchacha",
                        "name": "Uyenthyne",
                        "followers": 8100,
                        "er": 4.5,
                        "fee": 200000,
                        "phone": "0365858760",
                        "email": "nguyenbibi29462@gmail.com",
                        "target_videos": 2,
                        "videos_posted": 1,
                        "video_link": "https://www.tiktok.com/@babibubuchacha",
                        "status": "Đang quay & dựng video",
                        "deadline": today - datetime.timedelta(days=5)
                    }
                ]
            }
        ]
        save_campaigns(st.session_state.campaigns)

# ══════════════════════════════════════════════════════════════
#  KHO KOC CHUYÊN NGÀNH CHUẨN KALODATA / TIKTOK SHOP (FALLBACK)
# ══════════════════════════════════════════════════════════════
INDUSTRY_KOC_DATABASE = {
    "Gia dụng & Đời sống": [
        # Nhóm KOC Macro / Mid (>10k followers) quét thực tế từ TikTok
        {"TikTok ID": "@mechulday", "Tên Creator": "Mẹ Chul đây", "Followers": 35700, "ER (%)": 2.0, "Lượt Xem TB": 18000, "Lượt Thích TB": 720, "Link Profile": "https://www.tiktok.com/@mechulday", "Hashtag Quét": "#dondepnha #nuocgiat"},
        {"TikTok ID": "@thng.ngh.lc2", "Tên Creator": "Tạp Hoá cô lợi", "Followers": 34200, "ER (%)": 1.7, "Lượt Xem TB": 14000, "Lượt Thích TB": 568, "Link Profile": "https://www.tiktok.com/@thng.ngh.lc2", "Hashtag Quét": "#nuocruachen #viengiat"},
        {"TikTok ID": "@methamriviu", "Tên Creator": "Mẹ Thắm Rì Viu", "Followers": 14500, "ER (%)": 2.5, "Lượt Xem TB": 15000, "Lượt Thích TB": 360, "Link Profile": "https://www.tiktok.com/@methamriviu", "Hashtag Quét": "#chamsocnhacua #nuocgiat"},
        {"TikTok ID": "@sou.homie", "Tên Creator": "Nhà có nắng ☀️", "Followers": 10900, "ER (%)": 16.3, "Lượt Xem TB": 42000, "Lượt Thích TB": 1783, "Link Profile": "https://www.tiktok.com/@sou.homie", "Hashtag Quét": "#chamsocnhacua #dondepnha"},

        # Nhóm KOC Micro / Nano thực tế từ Chiến dịch Live Channel (DMG Cleaners)
        {"TikTok ID": "@tiemnhataka", "Tên Creator": "Huỳnh Hồng Bích Trâm", "Followers": 8890, "ER (%)": 3.5, "Lượt Xem TB": 8500, "Lượt Thích TB": 310, "Link Profile": "https://www.tiktok.com/@tiemnhataka", "Hashtag Quét": "#viengiat #nuocgiat"},
        {"TikTok ID": "@Cogibanday_quyen", "Tên Creator": "Hoàng Minh Quyên", "Followers": 8100, "ER (%)": 3.8, "Lượt Xem TB": 7800, "Lượt Thích TB": 290, "Link Profile": "https://www.tiktok.com/@Cogibanday_quyen", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@babibubuchacha", "Tên Creator": "Uyenthyne", "Followers": 8100, "ER (%)": 3.4, "Lượt Xem TB": 7200, "Lượt Thích TB": 270, "Link Profile": "https://www.tiktok.com/@babibubuchacha", "Hashtag Quét": "#chaixitbep #nuocruachen"},
        {"TikTok ID": "@banhmiphomai888", "Tên Creator": "Vũ Thị Hường", "Followers": 5700, "ER (%)": 3.1, "Lượt Xem TB": 4800, "Lượt Thích TB": 180, "Link Profile": "https://www.tiktok.com/@banhmiphomai888", "Hashtag Quét": "#nuocruachen #chamsocnhacua"},
        {"TikTok ID": "@mebehien967", "Tên Creator": "Lê Thúy Duy", "Followers": 4630, "ER (%)": 3.0, "Lượt Xem TB": 4200, "Lượt Thích TB": 140, "Link Profile": "https://www.tiktok.com/@mebehien967", "Hashtag Quét": "#dondepnha #chamsocnhacua"},
        {"TikTok ID": "@nhuhaydoi95", "Tên Creator": "Châu Thị Huỳnh Như", "Followers": 4320, "ER (%)": 2.9, "Lượt Xem TB": 3900, "Lượt Thích TB": 125, "Link Profile": "https://www.tiktok.com/@nhuhaydoi95", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@cthn0208", "Tên Creator": "Huỳnh Như Review", "Followers": 4320, "ER (%)": 2.9, "Lượt Xem TB": 3900, "Lượt Thích TB": 125, "Link Profile": "https://www.tiktok.com/@cthn0208", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@thanh_collection", "Tên Creator": "Thanh Collection", "Followers": 4320, "ER (%)": 3.2, "Lượt Xem TB": 4100, "Lượt Thích TB": 135, "Link Profile": "https://www.tiktok.com/@thanh_collection", "Hashtag Quét": "#chamsocnhacua #vientreoboncau"},
        {"TikTok ID": "@diepchimayman", "Tên Creator": "Bùi Như Quỳnh", "Followers": 4320, "ER (%)": 2.8, "Lượt Xem TB": 3800, "Lượt Thích TB": 120, "Link Profile": "https://www.tiktok.com/@diepchimayman", "Hashtag Quét": "#chamsocnhacua #chaixitbep"},
        {"TikTok ID": "@shophoanghuy1", "Tên Creator": "Pink Gia Dụng", "Followers": 3220, "ER (%)": 3.0, "Lượt Xem TB": 3100, "Lượt Thích TB": 95, "Link Profile": "https://www.tiktok.com/@shophoanghuy1", "Hashtag Quét": "#dondepnha #nuocruachen"},
        {"TikTok ID": "@luumoon277", "Tên Creator": "Nguyễn Thị Thanh Lưu", "Followers": 2910, "ER (%)": 2.7, "Lượt Xem TB": 2700, "Lượt Thích TB": 80, "Link Profile": "https://www.tiktok.com/@luumoon277", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@min.xinh.99", "Tên Creator": "Ngô Thị Thềm", "Followers": 2370, "ER (%)": 2.5, "Lượt Xem TB": 2200, "Lượt Thích TB": 65, "Link Profile": "https://www.tiktok.com/@min.xinh.99", "Hashtag Quét": "#dondepnha #chamsocnhacua"},
        {"TikTok ID": "@nhabanhu2712", "Tên Creator": "Võ Thị Huỳnh Như", "Followers": 2210, "ER (%)": 2.6, "Lượt Xem TB": 2100, "Lượt Thích TB": 60, "Link Profile": "https://www.tiktok.com/@nhabanhu2712", "Hashtag Quét": "#chamsocnhacua #chaixitbep"},
        {"TikTok ID": "@tiemcuamay2", "Tên Creator": "Lê Thanh Vân", "Followers": 2000, "ER (%)": 2.4, "Lượt Xem TB": 1900, "Lượt Thích TB": 50, "Link Profile": "https://www.tiktok.com/@tiemcuamay2", "Hashtag Quét": "#chaixitbep #dondepnha"},
        {"TikTok ID": "@nguyenhuongquynh2003", "Tên Creator": "Nguyễn Hương Quỳnh", "Followers": 1680, "ER (%)": 2.3, "Lượt Xem TB": 1600, "Lượt Thích TB": 42, "Link Profile": "https://www.tiktok.com/@nguyenhuongquynh2003", "Hashtag Quét": "#nuocruachen #chamsocnhacua"},
        {"TikTok ID": "@nhagonnhaxinh", "Tên Creator": "Nhà Gọn Nhà Xinh", "Followers": 1585, "ER (%)": 2.2, "Lượt Xem TB": 1500, "Lượt Thích TB": 38, "Link Profile": "https://www.tiktok.com/@nhagonnhaxinh", "Hashtag Quét": "#dondepnha #chamsocnhacua"},
        {"TikTok ID": "@cchann71", "Tên Creator": "Vũ Thị Phương Trang", "Followers": 1520, "ER (%)": 2.1, "Lượt Xem TB": 1400, "Lượt Thích TB": 35, "Link Profile": "https://www.tiktok.com/@cchann71", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@copngocmesanseuu", "Tên Creator": "Cọp Ngốc mê săn sêuu", "Followers": 1310, "ER (%)": 1.5, "Lượt Xem TB": 1000, "Lượt Thích TB": 15, "Link Profile": "https://www.tiktok.com/@copngocmesanseuu", "Hashtag Quét": "#dondepnha #chamsocnhacua"},
        {"TikTok ID": "@thanh_hien1812", "Tên Creator": "Trần Thị Thanh Hiền", "Followers": 1280, "ER (%)": 2.0, "Lượt Xem TB": 1200, "Lượt Thích TB": 30, "Link Profile": "https://www.tiktok.com/@thanh_hien1812", "Hashtag Quét": "#chaixitbep #vientreoboncau"},
        {"TikTok ID": "@ngoctram201099", "Tên Creator": "Anh Tân Review", "Followers": 1230, "ER (%)": 1.9, "Lượt Xem TB": 1100, "Lượt Thích TB": 28, "Link Profile": "https://www.tiktok.com/@ngoctram201099", "Hashtag Quét": "#chamsocnhacua #nuocruachen"},
        {"TikTok ID": "@shopnha_min", "Tên Creator": "Nguyễn Thị Huyền Phương", "Followers": 1220, "ER (%)": 1.8, "Lượt Xem TB": 1100, "Lượt Thích TB": 26, "Link Profile": "https://www.tiktok.com/@shopnha_min", "Hashtag Quét": "#dondepnha #chaixitbep"},
        {"TikTok ID": "@huyen.huyen607", "Tên Creator": "Nguyễn Thị Thanh Huyền", "Followers": 1110, "ER (%)": 1.8, "Lượt Xem TB": 1000, "Lượt Thích TB": 25, "Link Profile": "https://www.tiktok.com/@huyen.huyen607", "Hashtag Quét": "#nuocgiat #viengiat"},
        {"TikTok ID": "@luungan10061996", "Tên Creator": "Lưu Thị Ngân", "Followers": 1110, "ER (%)": 1.7, "Lượt Xem TB": 1000, "Lượt Thích TB": 24, "Link Profile": "https://www.tiktok.com/@luungan10061996", "Hashtag Quét": "#nuocruachen #dondepnha"},
        {"TikTok ID": "@trangvoreview1", "Tên Creator": "Trang Võ", "Followers": 1036, "ER (%)": 1.3, "Lượt Xem TB": 800, "Lượt Thích TB": 14, "Link Profile": "https://www.tiktok.com/@trangvoreview1", "Hashtag Quét": "#nuocruachen #chamsocnhacua"}
    ],
    "Mỹ phẩm & Làm đẹp": [
        {"TikTok ID": "@callme.duy", "Tên Creator": "Call Me Duy", "Followers": 520000, "ER (%)": 5.8, "Lượt Xem TB": 280000, "Lượt Thích TB": 30160, "Link Profile": "https://www.tiktok.com/@callme.duy", "Hashtag Quét": "#skincare"},
        {"TikTok ID": "@huyen_nguyen1607", "Tên Creator": "Tiệm Của Huyền", "Followers": 65000, "ER (%)": 5.4, "Lượt Xem TB": 72000, "Lượt Thích TB": 3510, "Link Profile": "https://www.tiktok.com/@huyen_nguyen1607", "Hashtag Quét": "#reviewlamdep"}
    ],
    "Thời trang & May mặc": [
        {"TikTok ID": "@minmanmoi1692", "Tên Creator": "Min Mặn Mòi", "Followers": 2100000, "ER (%)": 6.8, "Lượt Xem TB": 1100000, "Lượt Thích TB": 142800, "Link Profile": "https://www.tiktok.com/@minmanmoi1692", "Hashtag Quét": "#thoitrang"}
    ],
    "Thực phẩm & Ăn uống": [
        {"TikTok ID": "@tieumanthau", "Tên Creator": "Tiểu Màn Thầu", "Followers": 3100000, "ER (%)": 7.2, "Lượt Xem TB": 1600000, "Lượt Thích TB": 223200, "Link Profile": "https://www.tiktok.com/@tieumanthau", "Hashtag Quét": "#ancungtiktok"}
    ],
    "Công nghệ & Điện tử": [
        {"TikTok ID": "@duytham", "Tên Creator": "Duy Thẩm Official", "Followers": 2400000, "ER (%)": 7.5, "Lượt Xem TB": 1350000, "Lượt Thích TB": 180000, "Link Profile": "https://www.tiktok.com/@duytham", "Hashtag Quét": "#congnghe"}
    ]
}

def smart_scrape_creators(keyword: str, industry: str, target_count: int = 15) -> list:
    clean_tag = keyword.strip().replace("#", "").replace(" ", "").lower()
    crawled_list = []
    seen_ids = set()

    try:
        active_token = st.session_state.get("apify_token", APIFY_TOKEN)
        api_client = ApifyClient(active_token)
        run_input = {
            "hashtags": [clean_tag],
            "resultsPerPage": max(target_count * 3, 80),
            "shouldDownloadVideos": False,
            "shouldDownloadCovers": False
        }
        run = api_client.actor("clockworks/tiktok-hashtag-scraper").call(run_input=run_input)
        dataset_id = getattr(run, "default_dataset_id", None) or (run.get("defaultDatasetId") if isinstance(run, dict) else None)
        if dataset_id:
            items = api_client.dataset(dataset_id).list_items().items
            for item in items:
                author = item.get("authorMeta") or item.get("user") or {}
                uname = author.get("name") or author.get("uniqueId") or author.get("nickname")
                if not uname or uname.lower() in seen_ids:
                    continue
                seen_ids.add(uname.lower())
                followers   = int(author.get("fans") or author.get("followerCount") or 0)
                total_likes = int(author.get("heart") or author.get("heartCount") or 0)
                video_count = int(author.get("video") or author.get("videoCount") or 1)
                nickname    = author.get("nickName") or author.get("nickname") or uname

                if followers <= 0:
                    continue

                if video_count > 0:
                    er = round(((total_likes / video_count) / followers) * 100, 2)
                    er = min(er, 20.0)
                else:
                    er = 0.0

                play_count = int(item.get("playCount") or 0)
                digg_count = int(item.get("diggCount") or 0)
                avg_likes = int(total_likes / max(video_count, 1)) if total_likes > 0 else digg_count

                crawled_list.append({
                    "TikTok ID": f"@{uname}",
                    "Tên Creator": nickname,
                    "Followers": followers,
                    "ER (%)": er,
                    "Lượt Xem TB": play_count if play_count > 0 else avg_likes,
                    "Lượt Thích TB": digg_count if digg_count > 0 else avg_likes,
                    "Link Profile": f"https://www.tiktok.com/@{uname}",
                    "Hashtag Quét": f"#{clean_tag}"
                })
        st.session_state["apify_quota_exceeded"] = False
    except Exception as e:
        err_msg = str(e)
        if "billing" in err_msg.lower() or "usage" in err_msg.lower() or "limit" in err_msg.lower():
            st.session_state["apify_quota_exceeded"] = True

    fallback_pool = INDUSTRY_KOC_DATABASE.get(industry, INDUSTRY_KOC_DATABASE["Gia dụng & Đời sống"])
    tag_matched = []
    others = []
    for creator in fallback_pool:
        c_tag = creator.get("Hashtag Quét", "").replace("#", "").lower()
        if clean_tag in c_tag or c_tag in clean_tag:
            tag_matched.append(creator)
        else:
            others.append(creator)

    sorted_pool = tag_matched + others
    for creator in sorted_pool:
        if creator["TikTok ID"].lower() not in seen_ids:
            seen_ids.add(creator["TikTok ID"].lower())
            item_copy = creator.copy()
            crawled_list.append(item_copy)
        if len(crawled_list) >= max(target_count + 10, 35):
            break

    return crawled_list


def _extract_product_keywords(assigned_str: str) -> list:
    """Trích xuất từ khóa sản phẩm (có dấu & không dấu) từ tên sản phẩm chỉ định của KOC."""
    s = (assigned_str or "").lower()
    if not s:
        return []
    kws = []
    mapping = [
        ("rửa chén", ["rửa chén", "ruachen"]),
        ("xịt", ["xịt tẩy", "xittay", "xịt bếp", "xitbep", "bọt tuyết", "bottuyet", "xịt đa năng"]),
        ("viên giặt", ["viên giặt", "viengiat"]),
        ("nước giặt", ["nước giặt", "nuocgiat"]),
        ("bồn cầu", ["bồn cầu", "boncau", "viên treo"]),
    ]
    for trigger, terms in mapping:
        if trigger in s:
            kws.extend(terms)
    if not kws:
        kws = [w.strip(",.&-") for w in s.split() if len(w.strip(",.&-")) >= 3]
    return list(dict.fromkeys(kws))


def fetch_koc_tiktok_videos_apify(
    kocs_to_scan: list,
    hashtags_str: str,
    brand_name: str,
    start_date: datetime.date,
    require_hashtag: bool = True,
    require_product: bool = True,
):
    """Quét trang cá nhân TikTok của các KOC qua Apify, chỉ đếm clip mới đúng chiến dịch & đúng sản phẩm."""
    clean_tags = [t.strip().replace("#", "").lower() for t in (hashtags_str or "").split() if t.strip()]
    brand_kw = (brand_name or "").replace("việt nam", "").strip().lower()
    products_by_handle = {
        k["id"].lstrip("@").strip().lower(): _extract_product_keywords(k.get("assigned_products", ""))
        for k in kocs_to_scan if k.get("id")
    }
    videos_by_handle = {}

    if not kocs_to_scan:
        return videos_by_handle, None

    try:
        active_token = st.session_state.get("apify_token", APIFY_TOKEN)
        api_client = ApifyClient(active_token)
        run_input = {
            "profiles": list(products_by_handle.keys()),
            "resultsPerPage": 30,
            "shouldDownloadVideos": False,
            "shouldDownloadCovers": False,
        }
        run = api_client.actor("clockworks/tiktok-profile-scraper").call(run_input=run_input)
        dataset_id = getattr(run, "default_dataset_id", None) or (run.get("defaultDatasetId") if isinstance(run, dict) else None)
        if dataset_id:
            items = api_client.dataset(dataset_id).list_items().items
            for item in items:
                author = item.get("authorMeta") or item.get("user") or {}
                uname = (author.get("name") or author.get("uniqueId") or "").strip().lower()
                if not uname or uname not in products_by_handle:
                    continue

                # 1. Chỉ đếm clip MỚI đăng từ ngày bắt đầu chiến dịch
                post_date = None
                iso_str = item.get("createTimeISO") or ""
                if iso_str:
                    try:
                        post_date = datetime.date.fromisoformat(iso_str[:10])
                    except Exception:
                        post_date = None
                elif item.get("createTime"):
                    try:
                        post_date = datetime.date.fromtimestamp(int(item["createTime"]))
                    except Exception:
                        post_date = None

                if start_date and (not post_date or post_date < start_date):
                    continue

                caption = str(item.get("text") or "")
                item_tags = [str(ht.get("name") or "").lower() for ht in (item.get("hashtags") or []) if isinstance(ht, dict)]
                searchable = caption.lower() + " " + " ".join(item_tags)

                # 2. Kiểm tra đúng hashtag / thương hiệu chiến dịch
                if require_hashtag and (clean_tags or brand_kw):
                    has_camp = any(t in searchable for t in clean_tags) or (bool(brand_kw) and brand_kw in searchable)
                    if not has_camp:
                        continue

                # 3. Kiểm tra đúng sản phẩm chỉ định cho KOC
                prod_kws = products_by_handle.get(uname, [])
                if require_product and prod_kws:
                    has_prod = any(pk in searchable for pk in prod_kws)
                    if not has_prod:
                        continue

                video_url = item.get("webVideoUrl") or f"https://www.tiktok.com/@{uname}"
                videos_by_handle.setdefault(uname, []).append({
                    "url": video_url,
                    "date": post_date.strftime("%d/%m/%Y") if post_date else "N/A",
                    "caption": caption[:90] + ("..." if len(caption) > 90 else ""),
                    "views": int(item.get("playCount") or 0),
                    "likes": int(item.get("diggCount") or 0),
                })

        st.session_state["apify_quota_exceeded"] = False
        return videos_by_handle, None
    except Exception as e:
        err_msg = str(e)
        if any(k in err_msg.lower() for k in ("billing", "usage", "limit", "402", "403")):
            st.session_state["apify_quota_exceeded"] = True
            return {}, "Tài khoản Apify hiện tại đã hết hạn mức miễn phí ($5/tháng) hoặc không đủ quyền truy cập. Vui lòng nhập API Token Apify mới ở thanh bên trái (Sidebar) để quét video tự động."
        return {}, f"Lỗi kết nối Apify: {err_msg}"


def _classify_comment_sentiment(text: str) -> str:
    """Phân loại cảm xúc bình luận tiếng Việt dựa trên từ khóa chuyên ngành."""
    t = (text or "").lower()
    if any(k in t for k in ("xin link", "link mua", "giá sao", "bao nhiêu", "đặt", "mua ở", "giỏ hàng", "combo", "ship", "ở đâu")):
        return "🟡 Ý định mua hàng"
    if any(k in t for k in ("chậm", "hơi lâu", "nồng", "tệ", "kém", "đắt", "hỏng", "bể", "rít", "không sạch", "ăn mòn", "chê", "thất vọng")):
        return "🔴 Tiêu cực/Góp ý"
    if any(k in t for k in ("sạch", "thơm", "tốt", "ok", "đỉnh", "thích", "tuyệt", "ưng", "10 điểm", "tiết kiệm", "nhanh", "xịn", "mê")):
        return "🟢 Tích cực"
    return "⚪ Trung tính"


def fetch_video_comments_apify(video_items: list, comments_per_post: int = 20):
    """Quét bình luận thật từ danh sách link video TikTok qua Apify."""
    if not video_items:
        return [], "Chưa có link video TikTok cụ thể (`/video/...`) nào được quét từ Tab 3."
    url_to_meta = {v["url"]: v for v in video_items if "/video/" in v.get("url", "")}
    if not url_to_meta:
        return [], "Chưa có link video TikTok cụ thể (`/video/...`) nào. Hãy bấm Quét TikTok ở Tab 3 trước."
    try:
        active_token = st.session_state.get("apify_token", APIFY_TOKEN)
        api_client = ApifyClient(active_token)
        run_input = {
            "postURLs": list(url_to_meta.keys())[:10],
            "commentsPerPost": comments_per_post,
        }
        run = api_client.actor("clockworks/tiktok-comments-scraper").call(run_input=run_input)
        dataset_id = getattr(run, "default_dataset_id", None) or (run.get("defaultDatasetId") if isinstance(run, dict) else None)
        results = []
        if dataset_id:
            for item in api_client.dataset(dataset_id).list_items().items:
                txt = str(item.get("text") or "").strip()
                if not txt:
                    continue
                post_url = item.get("videoWebUrl") or item.get("submittedVideoUrl") or ""
                meta = url_to_meta.get(post_url, {})
                iso_d = str(item.get("createTimeISO") or "")[:10]
                date_str = "/".join(reversed(iso_d.split("-"))) if len(iso_d) == 10 else "N/A"
                results.append({
                    "koc": meta.get("koc_id", "@koc"),
                    "user": item.get("uniqueId") or item.get("authorMeta", {}).get("name") or "tiktok_user",
                    "product": meta.get("product", "Sản phẩm DMG"),
                    "comment": txt,
                    "sentiment": _classify_comment_sentiment(txt),
                    "likes": int(item.get("diggCount") or 0),
                    "date": date_str,
                })
        return results, None
    except Exception as e:
        err_msg = str(e)
        if any(k in err_msg.lower() for k in ("billing", "usage", "limit", "402", "403")):
            st.session_state["apify_quota_exceeded"] = True
            return [], "Tài khoản Apify hiện tại đã hết hạn mức miễn phí ($5/tháng). Vui lòng đổi API Token ở thanh bên trái."
        return [], f"Lỗi quét bình luận Apify: {err_msg}"

# ══════════════════════════════════════════════════════════════
#  CỔNG ĐĂNG NHẬP & ĐĂNG KÝ TÀI KHOẢN NHÂN VIÊN (KIỂM SOÁT TRUY CẬP)
# ══════════════════════════════════════════════════════════════
users_db = load_users()
sessions_db = _load_sessions()
if "current_user" not in st.session_state:
    st.session_state["current_user"] = None

if not st.session_state["current_user"]:
    sess_tok = st.query_params.get("session")
    if sess_tok and sess_tok in sessions_db:
        st.session_state["current_user"] = sessions_db[sess_tok]

def _get_logo_b64() -> str:
    logo_path = "live_channel_logo.png"
    if os.path.exists(logo_path):
        try:
            with open(logo_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            pass
    return ""

_LOGO_B64 = _get_logo_b64()
_HEADER_LOGO_HTML = (
    f'<div style="background:white; border-radius:14px; padding:6px 10px; display:flex; align-items:center; justify-content:center; box-shadow:0 2px 10px rgba(0,0,0,0.12); flex-shrink:0;">'
    f'<img src="data:image/png;base64,{_LOGO_B64}" style="height:64px; width:auto; object-fit:contain;" />'
    f'</div>'
) if _LOGO_B64 else ""

_TICKER_HTML = """
<div class="lc-ticker-wrap">
    <div class="lc-ticker-badge"><span class="lc-live-dot"></span> Live Channel</div>
    <div class="lc-ticker-track">
        <span>&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;QUẢN TRỊ CHIẾN DỊCH & ĐỀ XUẤT KOC (SAW)&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;THU THẬP DỮ LIỆU TIKTOK TỰ ĐỘNG&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;GIÁM SÁT TIẾN ĐỘ BÀN GIAO CLIP&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;PHÂN TÍCH CẢM XÚC & KOC CRM&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;PHÒNG DỰ ÁN (LCPROJECT)&nbsp;&nbsp;&nbsp;</span>
        <span>&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;QUẢN TRỊ CHIẾN DỊCH & ĐỀ XUẤT KOC (SAW)&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;THU THẬP DỮ LIỆU TIKTOK TỰ ĐỘNG&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;GIÁM SÁT TIẾN ĐỘ BÀN GIAO CLIP&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;PHÂN TÍCH CẢM XÚC & KOC CRM&nbsp;&nbsp;&nbsp;•&nbsp;&nbsp;&nbsp;PHÒNG DỰ ÁN (LCPROJECT)&nbsp;&nbsp;&nbsp;</span>
    </div>
</div>
"""

def _get_login_bg_css() -> str:
    for bg_name in ("login_bg.jpg", "login_bg.jpeg", "login_bg.png", "login_bg.webp"):
        if os.path.exists(bg_name):
            try:
                ext = bg_name.split(".")[-1].lower()
                mime = "jpeg" if ext in ("jpg", "jpeg") else ext
                with open(bg_name, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                return f"""
                .stApp::before {{
                    content: "";
                    position: fixed;
                    inset: 0;
                    background-image: url("data:image/{mime};base64,{b64}");
                    background-size: cover;
                    background-position: center;
                    filter: blur(8px) brightness(0.92);
                    transform: scale(1.05);
                    z-index: 0;
                }}
                .stApp > * {{ position: relative; z-index: 1; }}
                """
            except Exception:
                pass
    return """
    .stApp {
        background: radial-gradient(circle at 15% 20%, rgba(163, 230, 53, 0.16), transparent 40%),
                    radial-gradient(circle at 85% 25%, rgba(37, 0, 214, 0.14), transparent 45%),
                    linear-gradient(145deg, #FFFFFF 0%, #EFF6FF 55%, #DBEAFE 100%) !important;
    }
    """

if not st.session_state["current_user"]:
    st.markdown(f"<style>{_get_login_bg_css()}</style>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="main-header" style="display:flex; align-items:center; gap:20px; flex-wrap:wrap;">
        {_HEADER_LOGO_HTML}
        <div>
            <h1>Hệ Thống Quản Trị Chiến Dịch & Thu Thập Đề Xuất KOC</h1>
            <p>Công ty TNHH Truyền Thông Live Channel — Đăng nhập để thao tác và ghi nhận lịch sử kiểm soát công việc</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    auth_col1, auth_col2, auth_col3 = st.columns([1.35, 1.2, 1.35])
    with auth_col2:
        st.markdown("""
        <style>
            .stTabs [data-baseweb="tab-list"], div[role="tablist"] { justify-content: flex-start !important; gap: 24px !important; }
            .stTabs [data-baseweb="tab-list"] button, button[role="tab"], button[data-baseweb="tab"] { flex: 0 0 auto !important; min-width: auto !important; justify-content: flex-start !important; padding: 10px 4px !important; }
            .stTabs [data-baseweb="tab-list"] button *, .stTabs [data-baseweb="tab-list"] button p, button[role="tab"] *, button[data-baseweb="tab"] * { font-size: 19px !important; text-align: left !important; }
            div[data-testid="stForm"] {
                background: linear-gradient(145deg, rgba(255, 255, 255, 0.90) 0%, rgba(239, 246, 255, 0.94) 100%) !important;
                backdrop-filter: blur(14px) !important;
                border: 1.5px solid #BFDBFE !important;
                border-radius: 20px !important;
                padding: 24px 26px !important;
                box-shadow: 0 12px 34px rgba(37, 99, 235, 0.14) !important;
            }
        </style>
        """, unsafe_allow_html=True)
        tab_login, tab_reg = st.tabs(["Đăng nhập hệ thống", "Tạo tài khoản nhân viên"])
        with tab_login:
            with st.form("login_form"):
                st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
                l_user = st.text_input("Tên đăng nhập", placeholder="Ví dụ: admin hoặc uyen_booking")
                st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
                l_pass = st.text_input("Mật khẩu", type="password")
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                if st.form_submit_button("Đăng nhập", type="primary", use_container_width=True):
                    u_clean = l_user.strip().lower()
                    u_rec = users_db.get(u_clean)
                    if u_rec and u_rec.get("password") == _hash_pw(l_pass):
                        user_obj = {
                            "username": u_clean,
                            "full_name": u_rec["full_name"],
                            "role": u_rec["role"]
                        }
                        tok = secrets.token_urlsafe(24)
                        sessions_db[tok] = user_obj
                        _save_sessions(sessions_db)
                        st.query_params["session"] = tok
                        st.session_state["current_user"] = user_obj
                        log_action("Đăng nhập", "Đăng nhập vào hệ thống")
                        st.rerun()
                    else:
                        st.error("Tên đăng nhập hoặc mật khẩu không đúng!")
            st.markdown("""
            <div style="margin-top:14px; background:linear-gradient(135deg,#EFF6FF 0%,#E0F2FE 100%); border:1.5px solid #38BDF8; border-radius:12px; padding:12px 16px; text-align:center; box-shadow:0 4px 12px rgba(2,132,199,0.10);">
                <div style="font-size:15.5px; font-weight:700; color:#0F172A; margin-bottom:4px;">
                    Tài khoản quản trị mặc định để thử nghiệm:
                </div>
                <div style="font-size:17px; font-weight:800; color:#1D4ED8; letter-spacing:0.3px;">
                    Tên đăng nhập: <span style="background:#FFFFFF; color:#0369A1; padding:2px 10px; border-radius:8px; border:1px solid #BAE6FD; font-family:monospace;">admin</span>
                    &nbsp;&nbsp;|&nbsp;&nbsp;
                    Mật khẩu: <span style="background:#FFFFFF; color:#0369A1; padding:2px 10px; border-radius:8px; border:1px solid #BAE6FD; font-family:monospace;">123456</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with tab_reg:
            with st.form("register_form"):
                r_name = st.text_input("Họ và tên nhân viên", placeholder="Ví dụ: Nguyễn Thị Uyên")
                r_user = st.text_input("Tên đăng nhập (viết liền không dấu)", placeholder="Ví dụ: uyen_booking")
                r_role = st.selectbox("Bộ phận / Vai trò", [
                    "Nhân viên Booking",
                    "Thực tập sinh Booking",
                    "Account / Quản lý dự án",
                    "Admin / Trưởng phòng"
                ])
                r_pass = st.text_input("Mật khẩu", type="password")
                r_pass2 = st.text_input("Nhập lại mật khẩu", type="password")
                if st.form_submit_button("Tạo tài khoản", type="primary", use_container_width=True):
                    u_new = r_user.strip().lower().replace(" ", "")
                    if not r_name.strip() or not u_new or len(r_pass) < 4:
                        st.error("Vui lòng nhập đầy đủ họ tên, tên đăng nhập và mật khẩu (tối thiểu 4 ký tự)!")
                    elif u_new in users_db:
                        st.error(f"Tên đăng nhập `{u_new}` đã tồn tại, vui lòng chọn tên khác!")
                    elif r_pass != r_pass2:
                        st.error("Mật khẩu nhập lại không khớp!")
                    else:
                        users_db[u_new] = {
                            "password": _hash_pw(r_pass),
                            "full_name": r_name.strip(),
                            "role": r_role,
                            "created_at": today.strftime("%d/%m/%Y")
                        }
                        save_users(users_db)
                        st.success(f"Đã tạo tài khoản `{u_new}` thành công! Mời bạn chuyển sang tab **Đăng nhập hệ thống**.")
    st.stop()

# ══════════════════════════════════════════════════════════════
#  THANH BÊN (SIDEBAR) CẤU HÌNH HỆ THỐNG & NHẬT KÝ THAO TÁC
# ══════════════════════════════════════════════════════════════
curr_u = st.session_state["current_user"]
NAV_TABS = [
    "1. Quản Lý Chiến Dịch (Campaign Hub)",
    "2. Đề Xuất & Tuyển Chọn KOC (SAW)",
    "3. Giám Sát Clip & Cảnh Báo Thiếu Clip",
    "4. Phân Tích Cảm Xúc Bình Luận",
    "5. KOC CRM & Hồ Sơ Uy Tín"
]
if "active_tab" not in st.session_state or st.session_state["active_tab"] not in NAV_TABS:
    st.session_state["active_tab"] = NAV_TABS[0]

with st.sidebar:
    if _LOGO_B64:
        st.markdown(
            f'<div style="display:flex; align-items:center; gap:10px; padding:4px 0 12px 0; border-bottom:1px solid #E2E8F0; margin-bottom:12px;">'
            f'<img src="data:image/png;base64,{_LOGO_B64}" style="height:42px; width:auto; object-fit:contain;" />'
            f'<div><div style="font-size:15px; font-weight:800; color:#1D4ED8; line-height:1.2;">LIVE CHANNEL</div>'
            f'<div style="font-size:11.5px; font-weight:700; color:#64748B;">KOC MANAGEMENT</div></div></div>',
            unsafe_allow_html=True
        )
    st.markdown("#### Điều Hướng Hệ Thống")
    for nav_item in NAV_TABS:
        is_active = (st.session_state["active_tab"] == nav_item)
        if st.button(nav_item, key=f"nav_{nav_item}", type="primary" if is_active else "secondary", use_container_width=True):
            st.session_state["active_tab"] = nav_item
            st.rerun()

    st.markdown("---")
    st.markdown("#### Tài Khoản Đang Dùng")
    st.success(f"**{curr_u['full_name']}**\n\n`@{curr_u['username']}` — {curr_u['role']}")
    if st.button("Đăng xuất", use_container_width=True):
        log_action("Đăng xuất", "Đăng xuất khỏi hệ thống")
        sess_tok = st.query_params.get("session")
        if sess_tok and sess_tok in sessions_db:
            del sessions_db[sess_tok]
            _save_sessions(sessions_db)
        st.query_params.clear()
        st.session_state["current_user"] = None
        st.rerun()

    st.markdown("---")
    st.markdown("#### Apify API Token (Cào TikTok)")
    curr_token = st.session_state.get("apify_token", APIFY_TOKEN)
    token_input = st.text_input("Mã API Token", value=curr_token, type="password", help="Thay đổi token khi token cũ hết hạn mức $5 miễn phí từ Apify")
    if token_input != curr_token:
        st.session_state["apify_token"] = token_input
        st.session_state["apify_quota_exceeded"] = False
        log_action("Cập nhật API Token", "Thay đổi mã Apify API Token")
        st.success("Đã cập nhật Token Apify mới!")
        st.rerun()

    with st.expander("Nhật ký thao tác (Kiểm soát chỉnh sửa)", expanded=False):
        logs = load_audit_logs()
        if logs:
            st.dataframe(pd.DataFrame(logs[:30])[["Thời gian", "Họ tên", "Thao tác", "Chi tiết"]], hide_index=True, use_container_width=True)
        else:
            st.caption("Chưa có lịch sử thao tác nào.")

active_tab = st.session_state["active_tab"]

st.markdown(_TICKER_HTML, unsafe_allow_html=True)
st.markdown(f"""
<div class="main-header" style="display:flex; align-items:center; justify-content:space-between; gap:20px; flex-wrap:wrap;">
    <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
        {_HEADER_LOGO_HTML}
        <div>
            <h1>{active_tab}</h1>
            <p>Hệ Thống Quản Trị Chiến Dịch & Đề Xuất KOC — Công ty TNHH Truyền Thông Live Channel</p>
        </div>
    </div>
    <div style="background:rgba(255,255,255,0.16); border:1px solid rgba(255,255,255,0.28); border-radius:999px; padding:8px 18px; font-size:14.5px; font-weight:700; color:#FFFFFF;">
        👤 {curr_u['full_name']} &nbsp;•&nbsp; {curr_u['role']}
    </div>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────
#  TAB 1: QUẢN LÝ CHIẾN DỊCH
# ──────────────────────────────────────────────────────────────
IMAGES_DIR = "campaign_images"

def _save_campaign_images(camp_id: str, files) -> list:
    if not files:
        return []
    os.makedirs(IMAGES_DIR, exist_ok=True)
    saved = []
    for f in files:
        safe_name = os.path.basename(f.name).replace(" ", "_")
        dest = os.path.join(IMAGES_DIR, f"{camp_id}_{int(time.time())}_{safe_name}")
        with open(dest, "wb") as out:
            out.write(f.getbuffer())
        saved.append(dest)
    return saved

def _img_to_data_uri(path: str) -> str:
    try:
        ext = path.split(".")[-1].lower()
        mime = "jpeg" if ext in ("jpg", "jpeg") else ext
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/{mime};base64,{b64}"
    except Exception:
        return ""

if active_tab == NAV_TABS[0]:
    st.markdown("### Danh Sách Chiến Dịch Đang Thực Hiện")
    
    if st.session_state.campaigns:
        camp_cols = st.columns(len(st.session_state.campaigns))
        for idx, camp in enumerate(st.session_state.campaigns):
            with camp_cols[idx]:
                koc_count = len(camp["kocs"])
                total_spent = sum(k.get("fee", 0) for k in camp["kocs"])
                posted_count = sum(k.get("videos_posted", 0) for k in camp["kocs"])
                req_total = sum(k.get("target_videos", camp["required_videos"]) for k in camp["kocs"])
                pct = int((posted_count / req_total * 100)) if req_total > 0 else 0

                prod_imgs = [p for p in camp.get("product_images", []) if os.path.exists(p)]
                thumbs_html = ""
                if prod_imgs:
                    img_w, img_h = ("390px", "230px") if len(prod_imgs) == 1 else ("210px", "145px")
                    max_wrap = "410px" if len(prod_imgs) == 1 else "445px"
                    thumb_items = []
                    for img_p in prod_imgs[:4]:
                        uri = _img_to_data_uri(img_p)
                        if uri:
                            thumb_items.append(
                                f'<img src="{uri}" style="width:{img_w}; height:{img_h}; object-fit:cover; border-radius:14px; border:1px solid #DBEAFE; box-shadow:0 6px 16px rgba(2,132,199,0.14);" />'
                            )
                    if thumb_items:
                        thumbs_html = (
                            f'<div style="display:flex; flex-wrap:wrap; gap:10px; justify-content:flex-end; align-items:center; max-width:{max_wrap};">'
                            + "".join(thumb_items)
                            + "</div>"
                        )

                st.markdown(f"""
                <div class="kpi-card" style="text-align:left; border-top: 4px solid #0284C7; padding: 22px 26px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:20px; flex-wrap:wrap;">
                        <div style="flex:1; min-width:260px;">
                            <div style="font-size:15.5px; color:#64748B; font-weight:700;">MÃ: {camp['id']}</div>
                            <div style="font-size:24px; font-weight:800; color:#1E3A8A; margin: 6px 0;">{camp['name']}</div>
                            <div style="font-size:18px; color:#475569; margin-bottom:5px;">Nhãn hàng: <b>{camp['brand']}</b></div>
                            <div style="font-size:18px; color:#475569; margin-bottom:5px;">Ngành: <b>{camp['industry']}</b></div>
                            <div style="font-size:18px; color:#475569; margin-bottom:5px;">Ngân sách: <b>{fmt_num(camp['budget'])} ₫</b> (Đã dùng: {fmt_num(total_spent)} ₫)</div>
                            <div style="font-size:18px; color:#475569;">Hạn chót: <b>{camp['end_date'].strftime('%d/%m/%Y')}</b></div>
                            <div style="margin-top:12px; font-size:18px; font-weight:700; color:#0284C7;">
                                Tiến độ clip: {posted_count}/{req_total} clips ({pct}%)
                            </div>
                        </div>
                        {thumbs_html}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.progress(pct / 100 if pct <= 100 else 1.0)

                with st.expander(f"Sửa chiến dịch [{camp['id']}]", expanded=False):
                    with st.form(key=f"edit_camp_form_{camp['id']}"):
                        e_cname = st.text_input("Tên chiến dịch", value=camp.get("name", ""))
                        e_cbrand = st.text_input("Thương hiệu", value=camp.get("brand", ""))
                        e_cbudget = dot_number_input("Ngân sách (VNĐ)", value=int(camp.get("budget", 0)), key=f"edit_budget_{camp['id']}", in_form=True)
                        e_cend = st.date_input("Hạn chót chiến dịch", value=camp.get("end_date", today))
                        e_chashtag = st.text_input("Hashtag chiến dịch", value=camp.get("hashtag", ""))
                        e_new_imgs = st.file_uploader(
                            "Thêm hình ảnh sản phẩm (tùy chọn, PNG/JPG/WEBP):",
                            type=["png", "jpg", "jpeg", "webp"],
                            accept_multiple_files=True,
                            key=f"edit_up_img_{camp['id']}"
                        )
                        e_clear_imgs = st.checkbox("Xóa toàn bộ ảnh sản phẩm hiện tại", value=False, key=f"clr_img_{camp['id']}")
                        if st.form_submit_button("Lưu Sửa Đổi Chiến Dịch", type="primary", use_container_width=True):
                            camp["name"] = e_cname.strip()
                            camp["brand"] = e_cbrand.strip()
                            camp["budget"] = int(e_cbudget)
                            camp["end_date"] = e_cend
                            camp["hashtag"] = e_chashtag.strip()
                            if e_clear_imgs:
                                camp["product_images"] = []
                            if e_new_imgs:
                                added = _save_campaign_images(camp["id"], e_new_imgs)
                                camp.setdefault("product_images", []).extend(added)
                            save_campaigns(st.session_state.campaigns)
                            log_action("Sửa chiến dịch", f"Cập nhật {camp['id']}: {camp['name']}")
                            st.success("Đã cập nhật chiến dịch thành công!")
                            time.sleep(0.5)
                            st.rerun()
    
    st.markdown("---")
    st.markdown("### Khởi Tạo Chiến Dịch Mới")
    
    with st.form("create_campaign_form"):
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            new_camp_name = st.text_input("Tên Chiến Dịch Mới", value="Chiến dịch Nhà Mình Bao Sạch — DMG Cleaners")
            new_brand = st.text_input("Thương Hiệu / Nhãn Hàng", value="DMG Cleaners")
        with fc2:
            new_industry = st.selectbox("Ngành Hàng", [
                "Gia dụng & Đời sống", "Mỹ phẩm & Làm đẹp", 
                "Thời trang & May mặc", "Thực phẩm & Ăn uống", "Công nghệ & Điện tử"
            ])
            new_budget = dot_number_input("Ngân Sách Dự Kiến (VNĐ)", value=30000000, key="new_camp_budget", in_form=True)
        with fc3:
            dc1, dc2 = st.columns(2)
            with dc1:
                new_start = st.date_input("Ngày Bắt Đầu", value=today)
            with dc2:
                new_end = st.date_input("Hạn Chót (Deadline)", value=today + datetime.timedelta(days=15))
            new_req_vids = st.number_input("Số video cam kết mặc định", min_value=1, max_value=100, value=2)
            new_hashtag = st.text_input("Hashtag Bắt Buộc", value="#nhaminhbaosach #nuocruachen #dmgcleaners")

        new_prod_imgs = st.file_uploader(
            "Hình ảnh sản phẩm chiến dịch (tùy chọn, PNG/JPG/WEBP):",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="new_camp_imgs"
        )

        submit_camp = st.form_submit_button("Lưu & Tạo Chiến Dịch Mới", type="primary", use_container_width=True)
        if submit_camp:
            new_id = f"CAMP-0{len(st.session_state.campaigns) + 1}"
            saved_imgs = _save_campaign_images(new_id, new_prod_imgs)
            st.session_state.campaigns.append({
                "id": new_id,
                "name": new_camp_name,
                "brand": new_brand,
                "industry": new_industry,
                "budget": new_budget,
                "start_date": new_start,
                "end_date": new_end,
                "required_videos": new_req_vids,
                "hashtag": new_hashtag,
                "product_images": saved_imgs,
                "kocs": []
            })
            save_campaigns(st.session_state.campaigns)
            log_action("Tạo chiến dịch", f"Tạo mới {new_id}: {new_camp_name}")
            st.success(f"Đã khởi tạo thành công chiến dịch [{new_camp_name}] ({new_id})!")
            time.sleep(1)
            st.rerun()

# ──────────────────────────────────────────────────────────────
#  TAB 2: ĐỀ XUẤT KOC THÔNG MINH CHO CHIẾN DỊCH
# ──────────────────────────────────────────────────────────────
elif active_tab == NAV_TABS[1]:
    st.markdown("### Bước 1: Chọn Chiến Dịch Cần Tìm Kiếm & Đề Xuất KOC")
    
    camp_options = {c["id"]: f"{c['id']} — {c['name']} ({c['industry']})" for c in st.session_state.campaigns}
    selected_camp_id = st.selectbox("Chọn Chiến Dịch", options=list(camp_options.keys()), format_func=lambda x: camp_options[x])
    
    current_camp = next(c for c in st.session_state.campaigns if c["id"] == selected_camp_id)
    st.info(f"Đang chọn: **{current_camp['name']}** | Ngành: **{current_camp['industry']}** | Ngân sách: **{fmt_num(current_camp['budget'])} ₫** | Đã tuyển: **{len(current_camp['kocs'])} KOC**")

    st.markdown("### Bước 2: Thiết Lập Quét TikTok, Ngân Sách & Tiêu Chí Sàng Lọc")

    def estimate_koc_tier_and_cost(followers: int):
        if followers < 10000:
            return "Nano (< 10K)", 500000
        elif followers < 100000:
            return "Micro (10K - <100K)", 1500000
        else:
            return "Macro (>= 100K)", 5000000

    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        default_kw = current_camp["hashtag"].split()[0].replace("#", "") if current_camp["hashtag"] else "review"
        search_kw = st.text_input("Từ Khóa / Hashtag Cần Quét KOC", value=default_kw)
        target_budget_in = dot_number_input(
            "Ngân sách mục tiêu (VNĐ)",
            min_value=500000,
            value=min(int(current_camp.get("budget", 10000000)), 10000000),
            key="tab2_target_budget",
            help="Hệ thống tự động gợi ý nhóm 5–7 KOC tối ưu có tổng chi phí ước tính không vượt quá ngân sách này"
        )
    with sc2:
        num_koc_slider = st.slider("Số lượng KOC muốn đề xuất", 5, 25, 10)
        st.caption("**Bảng đơn giá ước tính theo cấp Followers:**")
        st.dataframe(
            pd.DataFrame([
                {"Cấp KOC": "Nano", "Ngưỡng Followers": "< 10.000", "Đơn giá ước tính": "500.000 ₫"},
                {"Cấp KOC": "Micro", "Ngưỡng Followers": "10.000 – < 100.000", "Đơn giá ước tính": "1.500.000 ₫"},
                {"Cấp KOC": "Macro", "Ngưỡng Followers": "≥ 100.000", "Đơn giá ước tính": "5.000.000 ₫"},
            ]),
            hide_index=True,
            use_container_width=True
        )
    with sc3:
        min_followers_in = dot_number_input("Followers tối thiểu", value=1000, key="tab2_min_followers")
        er_preset = st.selectbox(
            "Mức tương tác tối thiểu (ER%)",
            [
                "Từ 1.0% trở lên (Mở rộng — Dễ đủ số lượng)",
                "Từ 1.5% trở lên (Chuẩn phổ thông — Khuyên dùng)",
                "Từ 3.0% trở lên (Tương tác tốt — Chọn lọc kỹ)",
                "Từ 5.0% trở lên (Tương tác rất cao — Khắt khe)",
                "Tùy chỉnh (%)"
            ],
            index=1,
            help="Chọn theo mục tiêu tuyển KOC thay vì phải tự đoán số %"
        )
        if er_preset == "Tùy chỉnh (%)":
            min_er_in = st.number_input("Nhập % tương tác tối thiểu", min_value=0.0, max_value=20.0, value=1.5, step=0.5)
        else:
            er_map = {
                "Từ 1.0% trở lên (Mở rộng — Dễ đủ số lượng)": 1.0,
                "Từ 1.5% trở lên (Chuẩn phổ thông — Khuyên dùng)": 1.5,
                "Từ 3.0% trở lên (Tương tác tốt — Chọn lọc kỹ)": 3.0,
                "Từ 5.0% trở lên (Tương tác rất cao — Khắt khe)": 5.0,
            }
            min_er_in = er_map[er_preset]

    st.markdown("#### Mức Độ Ưu Tiên Các Tiêu Chí — Mô hình chấm điểm có trọng số (SAW)")
    aw1, aw2, aw3, aw4 = st.columns(4)
    w_views_pct = aw1.slider("Ưu tiên Lượt Xem TB (%)", 0, 100, 35, 5)
    w_reach_pct = aw2.slider("Ưu tiên Followers (%)", 0, 100, 30, 5)
    w_er_pct    = aw3.slider("Ưu tiên Tương tác ER (%)", 0, 100, 20, 5)
    w_crm_pct   = aw4.slider("Ưu tiên KOC Uy Tín (%)", 0, 100, 15, 5)
    total_w_pct = w_views_pct + w_reach_pct + w_er_pct + w_crm_pct
    if total_w_pct == 0:
        st.warning("Tổng mức độ ưu tiên đang là 0%, vui lòng kéo ít nhất 1 tiêu chí lớn hơn 0%!")
    norm_base = total_w_pct if total_w_pct > 0 else 100
    w_views = w_views_pct / norm_base
    w_reach = w_reach_pct / norm_base
    w_er    = w_er_pct / norm_base
    w_crm   = w_crm_pct / norm_base

    start_crawl_btn = st.button(f"BẮT ĐẦU CÀO TIKTOK & ĐỀ XUẤT CHO CHIẾN DỊCH: {current_camp['id']}", type="primary", use_container_width=True)

    res_key = f"crawled_res_{selected_camp_id}"
    kw_key = f"crawled_kw_{selected_camp_id}"
    kw_changed = (kw_key in st.session_state) and (st.session_state[kw_key] != search_kw)

    if start_crawl_btn or (res_key in st.session_state and not kw_changed):
        if start_crawl_btn:
            with st.spinner(f"Đang kết nối TikTok & Quét dữ liệu tự động cho từ khóa [#{search_kw}]..."):
                raw_kocs = smart_scrape_creators(search_kw, current_camp["industry"], target_count=max(num_koc_slider + 15, 35))
                st.session_state[res_key] = raw_kocs
                st.session_state[kw_key] = search_kw
        else:
            raw_kocs = st.session_state.get(res_key, [])

        if st.session_state.get("apify_quota_exceeded"):
            st.warning(f"️ **Tài khoản Apify hiện tại đã dùng hết hạn mức cào trực tiếp miễn phí ($5/tháng).** Hệ thống đang tự động lọc tệp KOC chuyên sâu đúng theo từ khóa [#{search_kw}]. Bạn có thể tạo tài khoản Apify miễn phí mới tại apify.com và đổi Token ở thanh bên trái bất cứ lúc nào.")

        if raw_kocs:
            df = pd.DataFrame(raw_kocs)
            # LỌC NGHIÊM NGẶT THEO ĐÚNG TIÊU CHÍ NGƯỜI DÙNG THIẾT LẬP
            valid = df[(df["Followers"] >= min_followers_in) & (df["ER (%)"] >= min_er_in)].copy()
            if valid.empty:
                st.warning(f"️ Không có KOC nào thỏa mãn điều kiện khắt khe (Followers ≥ {fmt_num(min_followers_in)} & ER ≥ {min_er_in}%). Vui lòng hạ mức Followers hoặc ER tối thiểu xuống để tìm thấy KOC phù hợp!")
            else:
                if len(valid) < num_koc_slider:
                    st.info(f"ℹ️ Có đúng **{len(valid)} KOC** thỏa mãn điều kiện nghiêm ngặt (Followers ≥ {fmt_num(min_followers_in)} & ER ≥ {min_er_in}%). Hệ thống chỉ hiển thị đúng các KOC đạt chuẩn mà không lấy thêm người dưới {fmt_num(min_followers_in)} followers.")

                # Lấy danh sách KOC uy tín từ kho CRM Live Channel
                whitelist_ids = set()
                for c in st.session_state.campaigns:
                    for k in c.get("kocs", []):
                        if "Whitelist" in k.get("crm_tier", "") or (k.get("videos_posted", 0) >= k.get("target_videos", 1)):
                            whitelist_ids.add(k.get("id", "").lower())

                def calc_saw(r):
                    views_val = r.get("Lượt Xem TB", 35000)
                    v_score = min(views_val / 150000, 1.0) * 100
                    r_score = min(r["Followers"] / 300000, 1.0) * 100
                    e_score = min(r["ER (%)"] / 8.0, 1.0) * 100
                    koc_handle = str(r.get("TikTok ID", "") or r.get("ID", "")).lower()
                    crm_bonus = 100.0 if koc_handle in whitelist_ids else 50.0
                    return round((w_views * v_score) + (w_reach * r_score) + (w_er * e_score) + (w_crm * crm_bonus), 1)

                valid["Match Score"] = valid.apply(calc_saw, axis=1)
                valid["Cấp KOC"] = valid["Followers"].apply(lambda f: estimate_koc_tier_and_cost(int(f))[0])
                valid["Chi Phí Ước Tính"] = valid["Followers"].apply(lambda f: estimate_koc_tier_and_cost(int(f))[1])
                valid_all = valid.sort_values("Match Score", ascending=False).reset_index(drop=True)
                valid = valid_all.head(num_koc_slider).reset_index(drop=True)

                st.success(f"Đã đề xuất thành công **{len(valid)} KOC** tối ưu nhất theo Mô hình chấm điểm có trọng số (SAW) cho [{current_camp['name']}]!")

                k1, k2, k3, k4 = st.columns(4)
                k1.markdown(f"""<div class="kpi-card"><div class="kpi-number">{len(valid)}</div><div class="kpi-label">Tổng KOC Đề Xuất</div></div>""", unsafe_allow_html=True)
                k2.markdown(f"""<div class="kpi-card"><div class="kpi-number">{fmt_num(valid['Followers'].sum())}</div><div class="kpi-label">Tổng Độ Phủ (Followers)</div></div>""", unsafe_allow_html=True)
                tot_views = valid['Lượt Xem TB'].sum() if 'Lượt Xem TB' in valid.columns else int(valid['Followers'].sum() * 0.45)
                k3.markdown(f"""<div class="kpi-card"><div class="kpi-number">{fmt_num(tot_views)}</div><div class="kpi-label">Tổng Lượt Xem TB Dự Kiến</div></div>""", unsafe_allow_html=True)
                k4.markdown(f"""<div class="kpi-card"><div class="kpi-number">{valid['Match Score'].max():.0f} pts</div><div class="kpi-label">Điểm Match Cao Nhất</div></div>""", unsafe_allow_html=True)

                # Gợi ý nhóm 5–7 KOC tối ưu không vượt quá Ngân sách mục tiêu
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("### Gợi Ý Nhóm 5–7 KOC Tối Ưu Trong Ngân Sách Mục Tiêu")
                budget_picks = []
                spent_est = 0
                for _, cand in valid_all.iterrows():
                    c_fee = int(cand["Chi Phí Ước Tính"])
                    if spent_est + c_fee <= target_budget_in and len(budget_picks) < 7:
                        budget_picks.append(cand)
                        spent_est += c_fee
                # Nếu nhóm đầu đắt khiến chưa đủ 5 KOC, ưu tiên chọn theo (chi phí tăng dần, điểm SAW giảm dần) để đủ 5–7 KOC trong ngân sách
                if len(budget_picks) < 5:
                    budget_picks = []
                    spent_est = 0
                    cheapest_pool = valid_all.sort_values(["Chi Phí Ước Tính", "Match Score"], ascending=[True, False])
                    for _, cand in cheapest_pool.iterrows():
                        c_fee = int(cand["Chi Phí Ước Tính"])
                        if spent_est + c_fee <= target_budget_in and len(budget_picks) < 7:
                            budget_picks.append(cand)
                            spent_est += c_fee

                if len(budget_picks) >= 5:
                    bp_df = pd.DataFrame(budget_picks).sort_values("Match Score", ascending=False).reset_index(drop=True)
                    bp_total_cost = int(bp_df["Chi Phí Ước Tính"].sum())
                    bp_total_views = int(bp_df["Lượt Xem TB"].sum()) if "Lượt Xem TB" in bp_df.columns else 0
                    b1, b2, b3 = st.columns(3)
                    b1.markdown(f"""<div class="kpi-card" style="border-top-color:#059669;"><div class="kpi-number" style="color:#047857;">{len(bp_df)} KOC</div><div class="kpi-label">Nhóm KOC Gợi Ý (5–7 KOC)</div></div>""", unsafe_allow_html=True)
                    b2.markdown(f"""<div class="kpi-card" style="border-top-color:#2563EB;"><div class="kpi-number" style="color:#1E3A8A;">{fmt_num(bp_total_cost)} ₫</div><div class="kpi-label">Tổng Chi Phí Dự Kiến / {fmt_num(target_budget_in)} ₫</div></div>""", unsafe_allow_html=True)
                    b3.markdown(f"""<div class="kpi-card" style="border-top-color:#D97706;"><div class="kpi-number" style="color:#B45309;">{fmt_num(bp_total_views)}</div><div class="kpi-label">Tổng Lượt Xem Dự Kiến</div></div>""", unsafe_allow_html=True)
                    st.markdown("<br>", unsafe_allow_html=True)
                    disp_bp = bp_df[["TikTok ID", "Tên Creator", "Cấp KOC", "Followers", "ER (%)", "Lượt Xem TB", "Match Score", "Chi Phí Ước Tính"]].copy()
                    disp_bp["Followers"] = disp_bp["Followers"].apply(lambda x: fmt_num(x))
                    disp_bp["Lượt Xem TB"] = disp_bp["Lượt Xem TB"].apply(lambda x: fmt_num(x))
                    disp_bp["Chi Phí Ước Tính"] = disp_bp["Chi Phí Ước Tính"].apply(lambda x: f"{fmt_num(x)} ₫")
                    st.dataframe(disp_bp, hide_index=True, use_container_width=True)
                else:
                    min_needed = int(valid_all.nsmallest(min(5, len(valid_all)), "Chi Phí Ước Tính")["Chi Phí Ước Tính"].sum())
                    st.warning(f"Ngân sách mục tiêu ({fmt_num(target_budget_in)} ₫) hiện chưa đủ để chọn tối thiểu 5 KOC từ danh sách đạt chuẩn (cần tối thiểu {fmt_num(min_needed)} ₫). Vui lòng tăng Ngân sách mục tiêu!")

                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(f"### Danh Sách KOC Phù Hợp (Bấm Thêm Vào Chiến Dịch)")

                existing_koc_ids = [k["id"] for k in current_camp["kocs"]]

                for i, row in valid.iterrows():
                    medal = f"#{i+1}"
                    score = row["Match Score"]
                    score_color = "#16A34A" if score >= 70 else "#2563EB" if score >= 50 else "#D97706"
                    is_added = row["TikTok ID"] in existing_koc_ids

                    views_val = int(row.get('Lượt Xem TB', 0))
                    likes_val = int(row.get('Lượt Thích TB', 0))

                    st.markdown(f"""
 <div class="koc-card">
 <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
 <div>
 <span style="font-size:22px;">{medal}</span>
                                <span style="font-size:17px; font-weight:800; color:#1E3A8A; margin-left:8px;">{row['Tên Creator']}</span>
 <a href="{row['Link Profile']}" target="_blank" style="color:#2563EB; font-weight:700; margin-left:8px; text-decoration:none;">{row['TikTok ID']} </a>
 <span style="background:#F1F5F9; color:#475569; font-size:12px; padding:3px 10px; border-radius:12px; margin-left:10px;">️ {row['Hashtag Quét']}</span>
                            </div>
 <div>
                                <span style="background:{score_color}; color:white; font-weight:800; padding:5px 14px; border-radius:20px; font-size:15px;">
                                    {score:.0f} pts
                                </span>
                            </div>
                        </div>
 <div style="margin-top:10px; font-size:13.5px; color:#475569; display:flex; gap:25px; flex-wrap:wrap;">
 <span>Followers: <b>{fmt_num(row['Followers'])}</b> ({row['Cấp KOC']})</span>
 <span>Tương tác ER: <b>{row['ER (%)']:.1f}%</b></span>
 <span style="color:#2563EB; font-weight:700;">Lượt xem TB: <b>{fmt_num(views_val)} views</b></span>
                            <span style="color:#D97706; font-weight:700;">Tương tác TB: <b>{fmt_num(likes_val)} lượt</b></span>
                            <span style="color:#047857; font-weight:700;">Đơn giá ước tính: <b>{fmt_num(row['Chi Phí Ước Tính'])} ₫</b></span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    col_btn, _ = st.columns([3, 5])
                    with col_btn:
                        if is_added:
                            st.button(f"Đã có trong {current_camp['id']}", key=f"btn_added_{row['TikTok ID']}", disabled=True)
                        else:
                            if st.button(f"Thêm vào {current_camp['id']}", key=f"btn_add_{row['TikTok ID']}", type="primary"):
                                est_fee = int(row["Chi Phí Ước Tính"])
                                current_camp["kocs"].append({
                                    "id": row["TikTok ID"],
                                    "name": row["Tên Creator"],
                                    "followers": int(row["Followers"]),
                                    "er": float(row["ER (%)"]),
                                    "fee": est_fee,
                                    "phone": "",
                                    "email": "",
                                    "target_videos": current_camp.get("required_videos", 1),
                                    "videos_posted": 0,
                                    "video_link": "",
                                    "status": "Đã gửi lời mời & thỏa thuận",
                                    "deadline": current_camp["end_date"]
                                })
                                save_campaigns(st.session_state.campaigns)
                                log_action("Thêm KOC (SAW)", f"Thêm {row['TikTok ID']} vào {current_camp['id']}")
                                st.success(f"Đã thêm {row['Tên Creator']} vào {current_camp['name']}!")
                                time.sleep(0.5)
                                st.rerun()
    elif kw_changed:
        st.info(f"Bạn vừa đổi từ khóa tìm kiếm thành **#{search_kw}**. Hãy bấm nút đỏ **'BẮT ĐẦU CÀO TIKTOK & ĐỀ XUẤT CHO CHIẾN DỊCH'** ở trên để tải danh sách KOC cho từ khóa mới này nhé!")



# ──────────────────────────────────────────────────────────────
#  TAB 3: GIÁM SÁT TIẾN ĐỘ & SỐ CLIP BOOKING CAM KẾT
# ──────────────────────────────────────────────────────────────
elif active_tab == NAV_TABS[2]:
    st.markdown("### Quản Lý Tiến Độ Bàn Giao Video & Cảnh Báo Thiếu Clip")
    
    t_camp_options = {c["id"]: f"{c['id']} — {c['name']}" for c in st.session_state.campaigns}
    track_camp_id = st.selectbox("Chọn Chiến Dịch Cần Giám Sát", options=list(t_camp_options.keys()), format_func=lambda x: t_camp_options[x], key="track_camp_select")
    
    track_camp = next(c for c in st.session_state.campaigns if c["id"] == track_camp_id)
    koc_list = track_camp["kocs"]

    # KHUNG ĐIỀN THÔNG TIN KOC THỰC TẾ
    with st.expander("BẤM VÀO ĐÂY ĐỂ ĐIỀN KOC THỰC TẾ BẠN ĐANG HỢP TÁC (TỰ DO NHẬP TAY)", expanded=False):
        st.markdown("##### Điền thông tin KOC thực tế:")
        with st.form("manual_add_koc_form"):
            m1, m2, m3 = st.columns(3)
            with m1:
                real_name = st.text_input("Tên KOC / Kênh", placeholder="Ví dụ: Min Mặn Mòi, Uyenthyne...")
                real_id = st.text_input("TikTok ID", placeholder="Ví dụ: @babibubuchacha")
            with m2:
                real_foll = dot_number_input("Số lượng Followers thực tế", min_value=0, value=8100, key="add_real_foll", in_form=True)
                real_fee = dot_number_input("Chi phí booking thực tế (VNĐ)", min_value=0, value=200000, key="add_real_fee", in_form=True)
            with m3:
                real_status = st.selectbox("Trạng thái hiện tại", [
                    "Đã gửi lời mời & thỏa thuận",
                    "Đã gửi sản phẩm mẫu",
                    "Đang quay & dựng video",
                    "Đã duyệt kịch bản",
                    "Đã đăng video hoàn tất"
                ])
                real_deadline = st.date_input("Hạn chót nộp clip (Deadline)", value=track_camp["end_date"])

            c_info1, c_info2 = st.columns(2)
            with c_info1:
                real_phone = st.text_input("Số điện thoại / Zalo (để bấm gửi 1 chạm)", placeholder="Ví dụ: 0365858760")
            with c_info2:
                real_email = st.text_input("Email KOC (để bắn email tự động)", placeholder="Ví dụ: nguyenbibi29462@gmail.com")

            cp1, cp2 = st.columns([3, 2])
            with cp1:
                real_prods_list = st.multiselect(
 "Chọn sản phẩm chỉ định gửi KOC quay clip (Chọn 1 - 2 loại sample):",
                    options=AVAILABLE_PRODUCTS,
                    default=[AVAILABLE_PRODUCTS[0], AVAILABLE_PRODUCTS[1]],
                    help="Bấm vào để chọn 1 hoặc nhiều sản phẩm mẫu gửi KOC"
                )
            with cp2:
                real_prods_other = st.text_input(
                    "Hoặc gõ sản phẩm khác (nếu không có trong danh sách):",
                    placeholder="Ví dụ: Viên Bồn Cầu & Chai Xịt Bếp..."
                )

            m4, m5, m6 = st.columns([3, 1.5, 1.5])
            with m4:
                real_link = st.text_input("Link video TikTok đã đăng (nếu có)", placeholder="https://www.tiktok.com/@.../video/...")
            with m5:
                real_target_vids = st.number_input("Số clip booking cam kết", min_value=1, max_value=500, value=track_camp.get("required_videos", 2))
            with m6:
                real_posted = st.number_input("Số clip KOC đã đăng", min_value=0, max_value=500, value=0)

            save_real_koc_btn = st.form_submit_button("LƯU KOC THỰC TẾ NÀY VÀO BẢNG GIÁM SÁT", type="primary", use_container_width=True)
            if save_real_koc_btn:
                if not real_name or not real_id:
                    st.error("Vui lòng nhập Tên KOC và TikTok ID!")
                else:
                    formatted_id = real_id if real_id.startswith("@") else f"@{real_id}"
                    all_assigned = list(real_prods_list)
                    if real_prods_other.strip():
                        all_assigned.append(real_prods_other.strip())
                    final_prods_str = " & ".join(all_assigned) if all_assigned else "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"

                    track_camp["kocs"].append({
                        "id": formatted_id,
                        "name": real_name,
                        "followers": int(real_foll),
                        "er": 4.0,
                        "fee": int(real_fee),
                        "phone": real_phone.strip(),
                        "email": real_email.strip(),
                        "assigned_products": final_prods_str,
                        "target_videos": int(real_target_vids),
                        "videos_posted": int(real_posted),
                        "video_link": real_link,
                        "status": real_status,
                        "deadline": real_deadline
                    })
                    save_campaigns(st.session_state.campaigns)
                    log_action("Thêm KOC thủ công", f"Thêm {formatted_id} ({real_name}) vào {track_camp['id']}")
                    st.success(f"Đã thêm thành công KOC [{real_name}] vào chiến dịch!")
                    time.sleep(0.5)
                    st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    
    if not koc_list:
        st.info(f"Chiến dịch [{track_camp['name']}] hiện chưa có KOC nào. Hãy bấm vào khung màu xanh ở trên để nhập KOC thực tế!")
    else:
        total_kocs = len(koc_list)
        total_budget_spent = sum(k.get("fee", 0) for k in koc_list)
        total_videos_target = sum(int(k.get("target_videos", track_camp["required_videos"])) for k in koc_list)
        total_videos_done = sum(int(k.get("videos_posted", 0)) for k in koc_list)
        
        overdue_count = 0
        warning_count = 0
        missing_clips_count = 0

        for k in koc_list:
            t_vid = int(k.get("target_videos", track_camp["required_videos"]))
            p_vid = int(k.get("videos_posted", 0))
            is_k_done = (p_vid >= t_vid)
            
            if not is_k_done:
                missing_clips_count += (t_vid - p_vid)
                diff = (k["deadline"] - today).days
                if diff < 0:
                    overdue_count += 1
                elif diff <= 2:
                    warning_count += 1

        pk1, pk2, pk3, pk4 = st.columns(4)
        pk1.markdown(f"""<div class="kpi-card"><div class="kpi-number">{total_kocs}</div><div class="kpi-label">Tổng KOC Tham Gia</div></div>""", unsafe_allow_html=True)
        pk2.markdown(f"""<div class="kpi-card"><div class="kpi-number">{total_videos_done}/{total_videos_target}</div><div class="kpi-label">Tổng Clips Đã Bàn Giao</div></div>""", unsafe_allow_html=True)
        pk3.markdown(f"""<div class="kpi-card" style="border-top-color:{'#B91C1C' if missing_clips_count > 0 else '#16A34A'};"><div class="kpi-number" style="color:{'#B91C1C' if missing_clips_count > 0 else '#16A34A'};">{missing_clips_count} Clips</div><div class="kpi-label">Tổng Số Clip Còn Thiếu</div></div>""", unsafe_allow_html=True)
        pk4.markdown(f"""<div class="kpi-card"><div class="kpi-number">{fmt_num(total_budget_spent/1000000, 1)} Tr ₫</div><div class="kpi-label">Tổng Chi Phí Booking</div></div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        
        # Nút xuất Excel (kèm Views/Likes tổng hợp) & Gửi Email nhắc hàng loạt
        exp_df = pd.DataFrame([
            {
                "TikTok ID": k["id"],
                "Tên KOC": k["name"],
                "Sản Phẩm Chỉ Định": k.get("assigned_products", "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"),
                "SĐT / Zalo": k.get("phone", ""),
                "Email": k.get("email", ""),
                "Followers": k["followers"],
                "Phí Booking (₫)": k["fee"],
                "Trạng Thái": k["status"],
                "Tiến Độ Clips": f"{k.get('videos_posted', 0)}/{k.get('target_videos', track_camp['required_videos'])}",
                "Clip Hợp Lệ Đã Quét": len(k.get("synced_video_links") or []),
                "Tổng Views (Đã Quét)": sum(v.get("views", 0) for v in (k.get("synced_video_links") or [])),
                "Tổng Likes (Đã Quét)": sum(v.get("likes", 0) for v in (k.get("synced_video_links") or [])),
                "Hạn Chót": k["deadline"].strftime("%d/%m/%Y"),
                "Link Video": k.get("video_link", "Chưa có")
            } for k in koc_list
        ])

        clip_detail_rows = []
        for k in koc_list:
            for v in (k.get("synced_video_links") or []):
                clip_detail_rows.append({
                    "TikTok ID": k["id"],
                    "Tên KOC": k["name"],
                    "Sản Phẩm Chỉ Định": k.get("assigned_products", ""),
                    "Ngày Đăng": v.get("date", "N/A"),
                    "Views": v.get("views", 0),
                    "Likes": v.get("likes", 0),
                    "Link Video": v.get("url", ""),
                    "Nội Dung Caption": v.get("caption", "")
                })

        excel_buf = io.BytesIO()
        with pd.ExcelWriter(excel_buf, engine='openpyxl') as writer:
            exp_df.to_excel(writer, index=False, sheet_name='TienDo_KOC')
            if clip_detail_rows:
                pd.DataFrame(clip_detail_rows).to_excel(writer, index=False, sheet_name='ChiTiet_Clips')

        act_c1, act_c2 = st.columns([1.4, 1.6])
        with act_c1:
            st.download_button(
                label="Tải Báo Cáo Nghiệm Thu Kèm Views/Likes (.xlsx)",
                data=excel_buf.getvalue(),
                file_name=f"TienDo_{track_camp['id']}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        with act_c2:
            under_kocs = [
                k for k in koc_list
                if int(k.get("videos_posted", 0)) < int(k.get("target_videos", track_camp.get("required_videos", 1)))
                and k.get("email")
            ]
            if st.button(
                f"Gửi Email Nhắc Tất Cả KOC Thiếu Clip ({len(under_kocs)} KOC)",
                disabled=(len(under_kocs) == 0),
                use_container_width=True,
                key=f"bulk_mail_{track_camp['id']}"
            ):
                sent_ok, sent_fail = 0, []
                with st.spinner(f"Đang gửi email nhắc nhở hàng loạt cho {len(under_kocs)} KOC..."):
                    for k in under_kocs:
                        t_v = int(k.get("target_videos", track_camp.get("required_videos", 1)))
                        p_v = int(k.get("videos_posted", 0))
                        m_v = max(t_v - p_v, 0)
                        p_name = k.get("assigned_products") or "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"
                        d_left = (k["deadline"] - today).days
                        due_note = f"hiện đã quá hạn {abs(d_left)} ngày" if d_left < 0 else f"còn {d_left} ngày đến hạn"
                        subj = f"[Live Channel] Nhắc nhở nộp video sản phẩm {p_name} — {track_camp['name']}"
                        body = f"""Dạ em chào anh/chị {k['name']} ({k['id']}), em là phụ trách chiến dịch [{track_camp['name']}] từ công ty Live Channel ạ.

Theo kế hoạch trải nghiệm sản phẩm mẫu [{p_name}], anh/chị cam kết bàn giao {t_v} video review, hiện tại team em mới nhận được {p_v}/{t_v} video (còn thiếu {m_v} video).

🎁 Sản phẩm chỉ định review: {p_name}
Hạn chót bàn giao kèm hashtag {track_camp['hashtag']} là ngày {k['deadline'].strftime('%d/%m/%Y')} ({due_note}).

Nhờ anh/chị hỗ trợ hoàn tất số video còn thiếu và gửi link giúp team em để kịp nghiệm thu nhé ạ!
Em cảm ơn anh/chị rất nhiều ạ! ❤️"""
                        ok, err_m = send_real_email_to_koc(k["email"], subj, body)
                        if ok:
                            sent_ok += 1
                            k["last_reminder_sent"] = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                        else:
                            sent_fail.append(f"{k['id']} ({err_m})")
                save_campaigns(st.session_state.campaigns)
                if sent_ok > 0:
                    log_action("Gửi email hàng loạt", f"Nhắc thiếu clip cho {sent_ok} KOC ({track_camp['id']})")
                    st.success(f"Đã gửi email nhắc nhở thành công cho **{sent_ok}/{len(under_kocs)} KOC** thiếu clip!")
                if sent_fail:
                    st.error(f"Lỗi gửi: {', '.join(sent_fail)}")

        # ──────────────────────────────────────────────────────────
        #  TỰ ĐỘNG QUÉT TIKTOK ĐẾM SỐ CLIP & LẤY LINK VIDEO KOC
        # ──────────────────────────────────────────────────────────
        st.markdown("""
 <div style="background:#EFF6FF; border-radius:12px; padding:12px 18px; margin: 14px 0 10px 0; border: 1px solid #BFDBFE;">
 <div style="font-weight:700; color:#1E3A8A; font-size:14.5px;">
                TỰ ĐỘNG QUÉT KÊNH TIKTOK LẤY CLIP & CẬP NHẬT TIẾN ĐỘ (KHÔNG CẦN CHECK TAY)
            </div>
        </div>
        """, unsafe_allow_html=True)

        sync_c1, sync_c2, sync_c3 = st.columns([2.5, 2.2, 2.3])
        with sync_c1:
            sync_scope = st.radio(
                "Phạm vi quét kênh:",
                ["Chỉ KOC chưa đủ clip (Tiết kiệm API)", "Tất cả KOC trong chiến dịch"],
                horizontal=False,
                key=f"sync_scope_{track_camp['id']}"
            )
        with sync_c2:
            require_ht = st.checkbox(
                "Đúng hashtag / tên thương hiệu chiến dịch",
                value=True,
                help=f"Chỉ đếm video đăng từ {track_camp['start_date'].strftime('%d/%m/%Y')} có chứa hashtag: {track_camp.get('hashtag', '')}",
                key=f"req_ht_{track_camp['id']}"
            )
            require_prod = st.checkbox(
                "Đúng sản phẩm chỉ định cho KOC",
                value=True,
                help="Chỉ đếm video có nhắc đến đúng dòng sản phẩm đã giao cho từng KOC (ví dụ: Nước rửa chén, Xịt tẩy, Viên giặt...)",
                key=f"req_prod_{track_camp['id']}"
            )
        with sync_c3:
            st.write("")
            if st.button("Quét TikTok & Lấy Clip Tự Động", type="primary", use_container_width=True, key=f"btn_sync_{track_camp['id']}"):
                target_kocs_to_scan = [
                    k for k in koc_list
                    if sync_scope == "Tất cả KOC trong chiến dịch" or int(k.get("videos_posted", 0)) < int(k.get("target_videos", 1))
                ]
                if not target_kocs_to_scan:
                    st.info("Tất cả KOC trong chiến dịch đều đã đủ clip, không cần quét thêm!")
                else:
                    with st.spinner(f"Đang quét trực tiếp {len(target_kocs_to_scan)} kênh TikTok qua Apify..."):
                        videos_map, sync_err = fetch_koc_tiktok_videos_apify(
                            target_kocs_to_scan,
                            track_camp.get("hashtag", ""),
                            track_camp.get("brand", ""),
                            track_camp.get("start_date"),
                            require_hashtag=require_ht,
                            require_product=require_prod,
                        )
                    if sync_err:
                        st.warning(f"️ {sync_err}")
                    else:
                        updated_kocs = 0
                        total_found_clips = 0
                        for k in target_kocs_to_scan:
                            uname = k["id"].lstrip("@").strip().lower()
                            found_list = videos_map.get(uname, [])
                            if found_list:
                                k["synced_video_links"] = found_list
                                k["video_link"] = found_list[0]["url"]
                                total_found_clips += len(found_list)
                                if len(found_list) > int(k.get("videos_posted", 0)):
                                    k["videos_posted"] = len(found_list)
                                    updated_kocs += 1
                                if int(k.get("videos_posted", 0)) >= int(k.get("target_videos", 1)):
                                    k["status"] = "Đã đăng video hoàn tất"
                        save_campaigns(st.session_state.campaigns)
                        log_action("Quét TikTok tự động", f"Quét {len(target_kocs_to_scan)} KOC, thấy {total_found_clips} clip ({track_camp['id']})")
                        st.success(f"Quét xong {len(target_kocs_to_scan)} kênh! Tìm thấy **{total_found_clips} video mới đúng chiến dịch & sản phẩm**, cập nhật tiến độ cho **{updated_kocs} KOC**.")
                        time.sleep(0.8)
                        st.rerun()

        # ──────────────────────────────────────────────────────────
        #  BỘ LỌC TÌM KIẾM & PHÂN LOẠI KOC TIỆN LỢI
        # ──────────────────────────────────────────────────────────
        st.markdown("""
 <div style="background:#F1F5F9; border-radius:12px; padding:12px 18px; margin: 16px 0 14px 0; border: 1px solid #CBD5E1;">
 <div style="font-weight:700; color:#1E293B; font-size:14.5px;">
                BỘ LỌC KOC NHANH CHÓNG (THEO TIẾN ĐỘ & SẢN PHẨM)
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        flt_col1, flt_col2, flt_col3 = st.columns([2.5, 2.5, 3])
        with flt_col1:
            filter_progress = st.selectbox(
 "Lọc theo tiến độ bàn giao clip:",
                [
                    "Tất cả KOC",
                    "KOC Quá hạn (Chưa đủ clip)",
                    "KOC Sắp đến hạn (Trong 3 ngày tới)",
                    "KOC Chưa hoàn thành (Còn thiếu clip)",
                    "KOC Đã hoàn thành (Đủ clip)"
                ],
                key=f"flt_prog_{track_camp['id']}"
            )
        with flt_col2:
            filter_product = st.selectbox(
 "Lọc theo sản phẩm được chỉ định:",
                ["Tất cả sản phẩm"] + AVAILABLE_PRODUCTS,
                key=f"flt_prod_{track_camp['id']}"
            )
        with flt_col3:
            search_text = st.text_input(
                "Tìm theo tên KOC hoặc TikTok ID:",
                placeholder="Nhập tên hoặc @username...",
                key=f"search_koc_{track_camp['id']}"
            )

        # Lọc danh sách KOC
        display_kocs = []
        for koc in koc_list:
            t_vid = int(koc.get("target_videos", track_camp.get("required_videos", 1)))
            p_vid = int(koc.get("videos_posted", 0))
            is_k_done = (p_vid >= t_vid)
            d_left = (koc["deadline"] - today).days

            # Lọc theo tiến độ
            if filter_progress == "KOC Quá hạn (Chưa đủ clip)":
                if is_k_done or d_left >= 0:
                    continue
            elif filter_progress == "KOC Sắp đến hạn (Trong 3 ngày tới)":
                if is_k_done or d_left < 0 or d_left > 3:
                    continue
            elif filter_progress == "KOC Chưa hoàn thành (Còn thiếu clip)":
                if is_k_done:
                    continue
            elif filter_progress == "KOC Đã hoàn thành (Đủ clip)":
                if not is_k_done:
                    continue

            # Lọc theo sản phẩm
            if filter_product != "Tất cả sản phẩm":
                prod_str = koc.get("assigned_products", "").lower()
                fp = filter_product.lower()
                matched = False
                if fp in prod_str:
                    matched = True
                elif fp == "viên treo bồn cầu" and ("bồn cầu" in prod_str or "treo bồn cầu" in prod_str):
                    matched = True
                elif fp == "chai xịt bếp" and ("xịt bếp" in prod_str or "bếp" in prod_str):
                    matched = True
                elif fp == "nước rửa chén" and ("rửa chén" in prod_str or "rửa bát" in prod_str):
                    matched = True
                elif fp == "viên giặt" and ("viên giặt" in prod_str or "giặt" in prod_str):
                    matched = True
                if not matched:
                    continue

            # Lọc theo ô tìm kiếm
            if search_text.strip():
                st_kw = search_text.strip().lower()
                if st_kw not in koc.get("name", "").lower() and st_kw not in koc.get("id", "").lower() and st_kw not in koc.get("phone", ""):
                    continue

            display_kocs.append(koc)

        st.markdown(f"### Chi Tiết Tiến Độ ({len(display_kocs)}/{len(koc_list)} KOC hiển thị)")

        if not display_kocs:
            st.warning("Không có KOC nào phù hợp với bộ lọc hiện tại. Bạn hãy đổi bộ lọc hoặc xóa ô tìm kiếm để xem tất cả KOC!")

        status_options = [
            "Đã gửi lời mời & thỏa thuận",
            "Đã gửi sản phẩm mẫu",
            "Đang quay & dựng video",
            "Đã duyệt kịch bản",
            "Đã đăng video hoàn tất"
        ]

        for idx, koc in enumerate(display_kocs):
            target_vids = int(koc.get("target_videos", track_camp.get("required_videos", 1)))
            posted_vids = int(koc.get("videos_posted", 0))
            is_done = (posted_vids >= target_vids)
            missing_vids = max(0, target_vids - posted_vids)
            days_left = (koc["deadline"] - today).days

            if posted_vids > target_vids:
                over_rate = int((posted_vids / target_vids) * 100)
                badge_html = f'<span class="status-badge-done" style="background:#ECFDF5; color:#047857; border:1px solid #10B981; font-weight:800;">VƯỢT KPI: {posted_vids}/{target_vids} CLIP ({over_rate}%) — XUẤT SẮC</span>'
                card_border = "#059669"
            elif is_done:
                badge_html = f'<span class="status-badge-done">ĐÃ HOÀN TẤT ĐỦ {posted_vids}/{target_vids} CLIP</span>'
                card_border = "#16A34A"
            elif days_left < 0:
                badge_html = f'<span class="status-badge-danger">QUÁ HẠN {abs(days_left)} NGÀY (MỚI {posted_vids}/{target_vids} CLIP — THIẾU {missing_vids} CLIP)</span>'
                card_border = "#B91C1C"
            elif days_left <= 3:
                badge_html = f'<span class="status-badge-warn">SẮP ĐẾN HẠN: CÒN {days_left} NGÀY (MỚI {posted_vids}/{target_vids} CLIP — THIẾU {missing_vids} CLIP)</span>'
                card_border = "#EAB308"
            else:
                badge_html = f'<span class="status-badge-warn" style="background:#E0F2FE; color:#0369A1;">⏳ TIẾN ĐỘ: ĐÃ ĐĂNG {posted_vids}/{target_vids} CLIP (CÒN THIẾU {missing_vids})</span>'
                card_border = "#2563EB"

            assigned_prods = koc.get("assigned_products") or "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"
            
            if posted_vids > target_vids:
                def_tier = "🌟 Whitelist VIP (Vượt KPI)"
                def_rating = 5.0
            elif is_done:
                def_tier = "🌟 Whitelist (Ưu tiên)"
                def_rating = 4.8
            else:
                def_tier = "⏳ Đang theo dõi (Standard)"
                def_rating = 3.8

            crm_tier = koc.get("crm_tier") or def_tier
            rating = float(koc.get("rating") if koc.get("rating") is not None else def_rating)
            tier_color = "#047857" if "VIP" in crm_tier else ("#16A34A" if "Whitelist" in crm_tier else ("#DC2626" if "Blacklist" in crm_tier else "#D97706"))
            tier_bg = "#D1FAE5" if "VIP" in crm_tier else ("#DCFCE7" if "Whitelist" in crm_tier else ("#FEE2E2" if "Blacklist" in crm_tier else "#FEF3C7"))

            contact_badges = ""
            if koc.get("phone"):
                contact_badges += f" &nbsp;|&nbsp; Zalo: <b>{koc['phone']}</b>"
            if koc.get("email"):
                contact_badges += f" &nbsp;|&nbsp; Email: <b>{koc['email']}</b>"

            st.markdown(f"""
 <div class="tracker-card" style="border-left: 6px solid {card_border};">
 <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px;">
 <div>
 <div style="display:flex; align-items:center; flex-wrap:wrap; gap:16px; line-height:1.6;">
                        <span class="tracker-koc-name" style="font-size:24px; font-weight:800; color:#1E3A8A;">{koc['name']}</span>
 <a href="https://www.tiktok.com/{koc['id']}" target="_blank" style="color:#2563EB; font-weight:700; text-decoration:none; font-size:18px;">{koc['id']}</a>
 <span style="font-size:17.5px; color:#64748B;">{fmt_num(koc['followers'])} followers</span>
                        <span style="font-size:17.5px; color:#B91C1C; font-weight:700;">Phí: {fmt_num(koc['fee'])} ₫</span>
                        <span style="font-size:17.5px; color:#475569;">Hạn chót: <b>{koc['deadline'].strftime('%d/%m/%Y')}</b></span>
                        <span style="font-size:17.5px; color:#0369A1;">{contact_badges}</span>
 </div>
 <div style="margin-top:14px; font-size:17.5px; color:#334155; display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
 <span><b>Sản phẩm chỉ định:</b> <span style="color:#0D9488; font-weight:700; background:#E6FFFA; padding:4px 12px; border-radius:8px; border:1px solid #99F6E4; font-size:17px;">{assigned_prods}</span></span>
 <span><b>Đánh giá:</b> <b style="color:#D97706; font-size:17.5px;">{rating:.1f}/5.0</b></span>
                            <span style="color:{tier_color}; background:{tier_bg}; padding:4px 12px; border-radius:8px; font-weight:700; font-size:16px;">{crm_tier}</span>
                        </div>
                    </div>
 <div>
                        {badge_html}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # KHUNG CHỈNH SỬA TOÀN DIỆN THÔNG TIN KOC (KHI NHẬP SAI HOẶC CẦN SỬA ĐỔI)
            with st.expander(f"️ CHỈNH SỬA THÔNG TIN KOC: {koc['name']} ({koc['id']}) — Bấm vào đây nếu nhập sai", expanded=False):
                with st.form(key=f"edit_koc_form_{track_camp['id']}_{koc['id']}_{idx}"):
                    st.markdown(f"#### Chỉnh Sửa Thông Tin KOC: **{koc['name']}**")
                    
                    e_col1, e_col2, e_col3, e_col4 = st.columns(4)
                    with e_col1:
                        ed_name = st.text_input("Tên KOC", value=koc.get("name", ""))
                    with e_col2:
                        ed_id = st.text_input("TikTok ID", value=koc.get("id", ""))
                    with e_col3:
                        ed_foll = dot_number_input("Followers", min_value=0, value=int(koc.get("followers", 0)), key=f"ed_foll_{koc['id']}", in_form=True)
                    with e_col4:
                        ed_fee = dot_number_input("Phí Booking (₫)", min_value=0, value=int(koc.get("fee", 0)), key=f"ed_fee_{koc['id']}", in_form=True)

                    e_col5, e_col6, e_col7 = st.columns([1.5, 1.5, 1])
                    with e_col5:
                        ed_phone = st.text_input("Số điện thoại / Zalo", value=koc.get("phone", ""))
                    with e_col6:
                        ed_email = st.text_input("Email KOC (nhận thông báo)", value=koc.get("email", ""))
                    with e_col7:
                        cur_dl = koc.get("deadline", today)
                        if isinstance(cur_dl, str):
                            try:
                                cur_dl = datetime.date.fromisoformat(cur_dl)
                            except:
                                cur_dl = today
                        ed_deadline = st.date_input("Hạn chót (Deadline)", value=cur_dl)

                    cur_assigned_raw = koc.get("assigned_products") or "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"
                    def_opts = [p for p in AVAILABLE_PRODUCTS if p in cur_assigned_raw or any(w.lower() in cur_assigned_raw.lower() for w in p.split()[:2])]
                    edit_opts = list(AVAILABLE_PRODUCTS)
                    if cur_assigned_raw and cur_assigned_raw not in edit_opts and not def_opts:
                        edit_opts = [cur_assigned_raw] + edit_opts
                        def_opts = [cur_assigned_raw]

                    ep1, ep2 = st.columns([3, 2])
                    with ep1:
                        ed_prods_list = st.multiselect(
 "Chọn 1 - 2 loại sản phẩm chỉ định gửi KOC quay clip:",
                            options=edit_opts,
                            default=def_opts if def_opts else [edit_opts[0]],
                            key=f"ed_multi_prods_{track_camp['id']}_{koc['id']}_{idx}"
                        )
                    with ep2:
                        ed_prods_other = st.text_input(
                            "Hoặc nhập thêm sản phẩm khác:",
                            placeholder="Gõ thêm nếu có...",
                            key=f"ed_other_prods_{track_camp['id']}_{koc['id']}_{idx}"
                        )

                    e_col8, e_col9, e_col10, e_col11 = st.columns([1.5, 1, 1, 2.5])
                    with e_col8:
                        ed_status = st.selectbox(
                            "Trạng thái hợp tác", 
                            options=status_options, 
                            index=status_options.index(koc.get("status", status_options[0])) if koc.get("status") in status_options else 0
                        )
                    with e_col9:
                        ed_target = st.number_input("Số clip booking", min_value=1, max_value=500, value=target_vids)
                    with e_col10:
                        ed_posted = st.number_input("Số clip đã đăng", min_value=0, max_value=500, value=posted_vids)
                    with e_col11:
                        ed_link = st.text_input("Link video TikTok đã đăng", value=koc.get("video_link", ""))

                    ec_crm1, ec_crm2 = st.columns([1.5, 2.5])
                    with ec_crm1:
                        ed_rating = st.slider("Điểm uy tín KOC (1.0 - 5.0 )", 1.0, 5.0, float(koc.get("rating", 4.8 if is_done else 3.8)), 0.1, key=f"ed_rating_{track_camp['id']}_{koc['id']}_{idx}")
                        crm_tier_opts = ["🌟 Whitelist (Ưu tiên)", "⏳ Đang theo dõi (Standard)", "⚠️ Blacklist (Cân nhắc)"]
                        cur_crm_t = koc.get("crm_tier", "🌟 Whitelist (Ưu tiên)" if is_done else "⏳ Đang theo dõi (Standard)")
                        t_idx = 0 if "Whitelist" in cur_crm_t else (2 if "Blacklist" in cur_crm_t else 1)
                        ed_tier = st.selectbox("Phân hạng CRM", crm_tier_opts, index=t_idx, key=f"ed_tier_{track_camp['id']}_{koc['id']}_{idx}")
                    with ec_crm2:
                        ed_notes = st.text_input("Ghi chú đánh giá CRM nhân sự", value=koc.get("crm_notes", "Hoàn thành đủ clip cam kết, tương tác tốt."), key=f"ed_notes_{track_camp['id']}_{koc['id']}_{idx}")

                    save_koc_edit = st.form_submit_button("LƯU THAY ĐỔI THÔNG TIN KOC", type="primary", use_container_width=True)
                    if save_koc_edit:
                        if not ed_name or not ed_id:
                            st.error("Tên KOC và TikTok ID không được để trống!")
                        else:
                            clean_id = ed_id.strip() if ed_id.strip().startswith("@") else f"@{ed_id.strip()}"
                            ed_all_prods = list(ed_prods_list)
                            if ed_prods_other.strip():
                                ed_all_prods.append(ed_prods_other.strip())
                            final_ed_prods = " & ".join(ed_all_prods) if ed_all_prods else cur_assigned_raw

                            koc["name"] = ed_name.strip()
                            koc["id"] = clean_id
                            koc["followers"] = int(ed_foll)
                            koc["fee"] = int(ed_fee)
                            koc["phone"] = ed_phone.strip()
                            koc["email"] = ed_email.strip()
                            koc["deadline"] = ed_deadline
                            koc["assigned_products"] = final_ed_prods
                            koc["status"] = ed_status
                            koc["target_videos"] = int(ed_target)
                            koc["videos_posted"] = int(ed_posted)
                            koc["video_link"] = ed_link.strip()
                            koc["rating"] = float(ed_rating)
                            koc["crm_tier"] = ed_tier
                            koc["crm_notes"] = ed_notes.strip()
                            if koc["videos_posted"] >= koc["target_videos"]:
                                koc["status"] = "Đã đăng video hoàn tất"
                            save_campaigns(st.session_state.campaigns)
                            log_action("Sửa thông tin KOC", f"Cập nhật hồ sơ {koc['id']} ({koc['name']})")
                            st.success(f"Đã lưu thành công thông tin đã sửa của KOC [{koc['name']}]!")
                            time.sleep(0.5)
                            st.rerun()

            # Cột điều chỉnh tiến độ
            tc1, tc2, tc3, tc4, tc5, tc6 = st.columns([2.5, 1.2, 1.2, 2.5, 1.5, 0.7])
            with tc1:
                new_status = st.selectbox(
                    f"Trạng thái",
                    options=status_options,
                    index=status_options.index(koc["status"]) if koc["status"] in status_options else 0,
                    key=f"status_{track_camp['id']}_{koc['id']}_{idx}"
                )
                if new_status != koc["status"]:
                    koc["status"] = new_status
                    if new_status == "Đã đăng video hoàn tất" and posted_vids < target_vids:
                        koc["videos_posted"] = target_vids
                    save_campaigns(st.session_state.campaigns)
                    st.rerun()

            with tc2:
                new_target = st.number_input(
                    f"Booking (Cam kết)",
                    min_value=1,
                    max_value=500,
                    value=target_vids,
                    key=f"target_{track_camp['id']}_{koc['id']}_{idx}"
                )
                if new_target != target_vids:
                    koc["target_videos"] = new_target
                    save_campaigns(st.session_state.campaigns)
                    st.rerun()

            with tc3:
                new_posted = st.number_input(
                    f"Đã đăng",
                    min_value=0,
                    max_value=500,
                    value=posted_vids,
                    key=f"posted_{track_camp['id']}_{koc['id']}_{idx}"
                )
                if new_posted != posted_vids:
                    koc["videos_posted"] = new_posted
                    if new_posted >= target_vids:
                        koc["status"] = "Đã đăng video hoàn tất"
                    save_campaigns(st.session_state.campaigns)
                    st.rerun()

            with tc4:
                new_link = st.text_input(
                    f"Link clip TikTok",
                    value=koc.get("video_link", ""),
                    placeholder="https://www.tiktok.com/@.../video/...",
                    key=f"link_{track_camp['id']}_{koc['id']}_{idx}"
                )
                if new_link != koc.get("video_link", ""):
                    koc["video_link"] = new_link
                    save_campaigns(st.session_state.campaigns)

            with tc5:
                st.write("")
                st.write("")
                # Nút thông báo hiện khi CHƯA ĐẠT ĐỦ CLIP
                if not is_done:
                    if st.button(f"Nhắc Thiếu Clip", key=f"remind_{track_camp['id']}_{koc['id']}_{idx}", type="primary"):
                        st.session_state[f"show_reminder_{koc['id']}"] = True
                else:
                    st.button("Đã đủ clip", key=f"btn_done_{koc['id']}_{idx}", disabled=True)

            with tc6:
                st.write("")
                st.write("")
                if st.button("️ Xóa", key=f"del_{track_camp['id']}_{koc['id']}_{idx}"):
                    track_camp["kocs"].remove(koc)
                    save_campaigns(st.session_state.campaigns)
                    log_action("Xóa KOC", f"Xóa {koc['id']} khỏi {track_camp['id']}")
                    st.success(f"Đã xóa {koc['name']}!")
                    time.sleep(0.3)
                    st.rerun()

            synced_clips = koc.get("synced_video_links") or []
            if synced_clips:
                with st.expander(f"Xem {len(synced_clips)} clip đã quét tự động từ TikTok"):
                    for v_idx, v in enumerate(synced_clips, 1):
                        st.markdown(f"**Clip #{v_idx}** ({v.get('date', 'N/A')}) — ️ {fmt_num(v.get('views', 0))} views | ️ {fmt_num(v.get('likes', 0))} likes — [Mở video TikTok ]({v.get('url', '#')})  \n_{v.get('caption', '')}_")

            # BẢNG TỰ ĐỘNG GỬI THÔNG BÁO NHẮC NHỞ KHI CHƯA ĐỦ SỐ CLIP
            if st.session_state.get(f"show_reminder_{koc['id']}", False):
                prod_name = koc.get("assigned_products") or "Nước Rửa Chén Sinh Học & Xịt Tẩy Đa Năng DMG"
                if posted_vids == 0:
                    clip_detail = f"Theo kế hoạch chiến dịch, team Live Channel đã gửi sản phẩm mẫu [{prod_name}] để anh/chị trải nghiệm và quay {target_vids} video review (hiện tại team em chưa nhận được video nào)."
                else:
                    clip_detail = f"Theo kế hoạch trải nghiệm sản phẩm mẫu [{prod_name}], anh/chị cam kết bàn giao {target_vids} video review, hiện tại team em mới nhận được {posted_vids}/{target_vids} video (vẫn còn thiếu {missing_vids} video nữa về sản phẩm này để hoàn tất nghiệm thu)."

                email_subject = f"[Live Channel] Nhắc nhở nộp video sản phẩm {prod_name} — {track_camp['name']}"

                reminder_msg = f"""Dạ em chào anh/chị {koc['name']} ({koc['id']}), em là phụ trách chiến dịch [{track_camp['name']}] từ công ty Live Channel ạ.

{clip_detail}

🎁 Sản phẩm chỉ định review: {prod_name}
Hạn chót bàn giao video review kèm hashtag {track_camp['hashtag']} là ngày {koc['deadline'].strftime('%d/%m/%Y')} (hiện đã quá hạn {abs(days_left)} ngày).

Nhờ anh/chị hỗ trợ quay dựng nốt số video review về [{prod_name}] và gửi link giúp team em để kịp nghiệm thu và giải ngân thanh toán nhé ạ!
Em cảm ơn anh/chị rất nhiều ạ! ❤️"""
                
                st.markdown(f"""
 <div style="background:linear-gradient(135deg,#FFFBEB 0%,#FEF3C7 100%); border:1.5px solid #F59E0B; border-radius:16px; padding:20px 24px; margin-top:12px; box-shadow:0 4px 14px rgba(245,158,11,0.12);">
 <div style="font-weight:800; color:#B45309; font-size:18px; margin-bottom:8px;">
                        CẢNH BÁO: KOC CHƯA BÀN GIAO ĐỦ SỐ CLIP BOOKING!
                    </div>
 <div style="font-size:17px; color:#78350F; line-height:1.7;">
                        • KOC: <b>{koc['name']}</b> ({koc['id']})<br>
                        • Sản phẩm chỉ định quay: <b style="color:#0284C7;">{prod_name}</b><br>
                        • Tiến độ: Mới đăng <b>{posted_vids}/{target_vids} clip</b> — Vẫn còn thiếu <b style="color:#DC2626;">{missing_vids} clip</b>!
                    </div>
                </div>
                """, unsafe_allow_html=True)

                enc_sub = urllib.parse.quote(email_subject)
                enc_body = urllib.parse.quote(reminder_msg)
                koc_email = koc.get("email") or "koc.contact@gmail.com"
                koc_phone = koc.get("phone") or ""
                mailto_link = f"mailto:{koc_email}?subject={enc_sub}&body={enc_body}"
                zalo_link = f"https://zalo.me/{koc_phone}" if koc_phone else "https://chat.zalo.me"

                # ──────────────────────────────────────────────────────────
                #  HỆ THỐNG GỬI TỰ ĐỘNG CHẠY NGẦM 100% (KHÔNG CẦN ĐĂNG NHẬP)
                # ──────────────────────────────────────────────────────────
                st.markdown("##### Chọn Phương Thức Gửi:")
                
                auto_col1, auto_col2 = st.columns([3, 2])
                with auto_col1:
                    if st.button("BẮN EMAIL THẬT TỰ ĐỘNG (LIVE CHANNEL SERVER)", key=f"auto_bg_send_{koc['id']}", type="primary", use_container_width=True):
                        with st.spinner(f"Đang kết nối máy chủ Live Channel & gửi email thật đến [{koc_email}]..."):
                            ok, err_msg = send_real_email_to_koc(
                                receiver_email=koc_email,
                                subject=email_subject,
                                content=reminder_msg
                            )
                        if ok:
                            koc["last_reminder_sent"] = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                            save_campaigns(st.session_state.campaigns)
                            log_action("Gửi email nhắc KOC", f"Nhắc {koc['id']} ({koc_email})")
                            st.balloons()
                            st.success(f"**ĐÃ GỬI EMAIL THẬT 100% THÀNH CÔNG!** Email chính thức từ `thychauuyen.livechannel@gmail.com` với nội dung về sản phẩm **[{prod_name}]** đã được chuyển phát thành công vào hộp thư của `{koc_email}` lúc {koc['last_reminder_sent']}!")
                        else:
                            st.error(f"Lỗi khi gửi email: {err_msg}")

                with auto_col2:
                    if koc.get("last_reminder_sent"):
                        st.info(f"Lần gửi gần nhất: **{koc['last_reminder_sent']}**")
                    else:
                        st.write("*(Chưa gửi thông báo lần nào)*")

                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("###### Tùy chọn khác (Nếu muốn mở app nhắn tin trực tiếp):")
                sub_c1, sub_c2 = st.columns(2)
                with sub_c1:
                    st.link_button("Mở Chat Zalo Web", url=zalo_link, help="Cần đăng nhập Zalo Web trên trình duyệt")
                with sub_c2:
                    st.link_button("Mở Gmail Cá Nhân", url=mailto_link, help="Cần đăng nhập Gmail trên trình duyệt")

                st.markdown("<br>", unsafe_allow_html=True)
                st.info("**Văn Bản Tin Nhắn Nhắc Nhở Soạn Sẵn (Có thể bấm copy nhanh):**")
                st.code(reminder_msg, language="markdown")
                
                if st.button("️ Đóng khung nhắc nhở", key=f"close_{koc['id']}_{idx}"):
                    st.session_state[f"show_reminder_{koc['id']}"] = False
                    st.rerun()

            st.markdown("<hr style='margin:10px 0 20px 0; border:none; border-top:1px dashed #CBD5E1;'>", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────
#  TAB 4: AI PHÂN TÍCH CẢM XÚC BÌNH LUẬN (SENTIMENT ANALYSIS & AUDIENCE FEEDBACK)
# ──────────────────────────────────────────────────────────────
elif active_tab == NAV_TABS[3]:
    st.markdown("### Phân Tích Cảm Xúc Bình Luận Khán Giả (Sentiment Analysis)")
    st.markdown("""
    Hệ thống ứng dụng mô hình **Xử Lý Ngôn Ngữ Tự Nhiên (NLP & Sentiment Analysis)** để tự động thu thập, trích xuất và phân loại cảm xúc của khán giả trên TikTok đối với **4 dòng sản phẩm chính** của chiến dịch **DMG Cleaners**.
    """)

    # Chọn chiến dịch & bộ lọc sản phẩm
    sc_col1, sc_col2, sc_col3 = st.columns([2.5, 2.5, 2.5])
    with sc_col1:
        s_camp_options = {c["id"]: f"{c['id']} — {c['name']}" for c in st.session_state.campaigns}
        s_camp_id = st.selectbox("Chiến dịch phân tích", options=list(s_camp_options.keys()), format_func=lambda x: s_camp_options[x], key="sent_camp_select")
        s_camp = next(c for c in st.session_state.campaigns if c["id"] == s_camp_id)
    with sc_col2:
        s_prod_filter = st.selectbox(
 "Lọc theo sản phẩm:",
            ["Tất cả 4 sản phẩm", "Viên giặt", "Nước rửa chén", "Viên treo bồn cầu", "Chai xịt bếp"],
            key="sent_prod_select"
        )
    with sc_col3:
        s_sent_filter = st.selectbox(
 "Lọc theo cảm xúc:",
            ["Tất cả cảm xúc", "Tích cực (Khen ngợi)", "Ý định mua hàng (High Lead)", "Trung tính (Hỏi đáp)", "Tiêu cực / Góp ý"],
            key="sent_type_select"
        )

    # Quét bình luận thật từ các link video đã sync ở Tab 3
    live_video_items = []
    for k in s_camp.get("kocs", []):
        prod_label = k.get("assigned_products", "Sản phẩm DMG")
        for v in (k.get("synced_video_links") or []):
            if "/video/" in v.get("url", ""):
                live_video_items.append({"koc_id": k["id"], "product": prod_label, "url": v["url"]})
        if "/video/" in str(k.get("video_link", "")) and not any(x["url"] == k["video_link"] for x in live_video_items):
            live_video_items.append({"koc_id": k["id"], "product": prod_label, "url": k["video_link"]})

    cm_c1, cm_c2 = st.columns([2.2, 1.8])
    with cm_c1:
        if st.button(f"Quét Bình Luận Thật Từ Video Đã Sync ({len(live_video_items)} video)", type="primary", use_container_width=True, key=f"btn_scan_cmt_{s_camp_id}"):
            with st.spinner("Đang quét bình luận thật từ các video TikTok qua Apify..."):
                live_cmts, cmt_err = fetch_video_comments_apify(live_video_items, comments_per_post=20)
            if cmt_err:
                st.warning(f"️ {cmt_err}")
            elif not live_cmts:
                st.info("ℹ️ Không tìm thấy bình luận nào trên các video đã quét.")
            else:
                st.session_state[f"live_comments_{s_camp_id}"] = live_cmts
                st.success(f"Đã thu thập và phân loại **{len(live_cmts)} bình luận thật** từ TikTok!")
                st.rerun()
    with cm_c2:
        if st.session_state.get(f"live_comments_{s_camp_id}"):
            if st.button("Quay lại dữ liệu mẫu chiến dịch", use_container_width=True, key=f"btn_reset_cmt_{s_camp_id}"):
                del st.session_state[f"live_comments_{s_camp_id}"]
                st.rerun()

    # Dữ liệu bình luận chi tiết mẫu từ các video TikTok thực tế của chiến dịch
    sample_comments = [
        {"koc": "@tiemcuamay2", "user": "ThaoNguyen92", "product": "Chai xịt bếp", "comment": "Chai xịt bếp này xịt bếp ga cũ sạch bong luôn mn ơi, 10 điểm!", "sentiment": "🟢 Tích cực", "likes": 142, "date": "16/11/2026"},
        {"koc": "@tiemcuamay2", "user": "MinhTrang_HN", "product": "Viên treo bồn cầu", "comment": "Treo bồn cầu mùi xài được bao lâu vậy bạn?", "sentiment": "⚪ Trung tính", "likes": 28, "date": "16/11/2026"},
        {"koc": "@min.xinh.99", "user": "MeGau_2024", "product": "Chai xịt bếp", "comment": "Cho mình xin link mua với, đang cần xịt cái máy hút mùi nhà mình quá", "sentiment": "🟡 Ý định mua hàng", "likes": 89, "date": "17/11/2026"},
        {"koc": "@cchann71", "user": "LinhDan_sg", "product": "Nước rửa chén", "comment": "Nước rửa chén quế thơm lắm, rửa sạch dầu mỡ không bị rít tay 👍", "sentiment": "🟢 Tích cực", "likes": 210, "date": "17/11/2026"},
        {"koc": "@nhuhaydoi95", "user": "PhuongThao_99", "product": "Viên giặt", "comment": "Viên giặt này tiện ghê, áo trắng giặt sạch tinh mà mùi hoa cỏ thơm lâu", "sentiment": "🟢 Tích cực", "likes": 175, "date": "18/11/2026"},
        {"koc": "@nhuhaydoi95", "user": "HoangAnh_VP", "product": "Viên giặt", "comment": "Có bán combo 3 hộp không shop ơi, xin link mua với ạ", "sentiment": "🟡 Ý định mua hàng", "likes": 64, "date": "18/11/2026"},
        {"koc": "@babibubuchacha", "user": "NgocBich_88", "product": "Nước rửa chén", "comment": "Mùi quế lúc mới đổ ra hơi nồng nhẹ xíu, nhưng xả nước xong thì thơm thoang thoảng.", "sentiment": "🔴 Tiêu cực/Góp ý", "likes": 15, "date": "18/11/2026"},
        {"koc": "@mebehien967", "user": "ThuTrang_DaNang", "product": "Chai xịt bếp", "comment": "Đỉnh của chóp, xịt bọt tuyết đợi 2p lấy khăn lau nhẹ là dầu mỡ đi sạch trơn", "sentiment": "🟢 Tích cực", "likes": 198, "date": "19/11/2026"},
        {"koc": "@mebehien967", "user": "BichLien_94", "product": "Viên treo bồn cầu", "comment": "Treo cái này trong bồn cầu thơm nức cả nhà vệ sinh luôn, xả ra bọt sạch vết ố", "sentiment": "🟢 Tích cực", "likes": 160, "date": "19/11/2026"},
        {"koc": "@thanh_collection", "user": "TranDuy90", "product": "Viên giặt", "comment": "1 viên này giặt được khoảng bao nhiêu kg quần áo vậy b?", "sentiment": "⚪ Trung tính", "likes": 42, "date": "19/11/2026"},
        {"koc": "@thanh_collection", "user": "KimOanh_HaNoi", "product": "Viên giặt", "comment": "Vừa đặt 2 hộp theo link bio của bạn rồi nha, mong hàng giao nhanh", "sentiment": "🟡 Ý định mua hàng", "likes": 88, "date": "20/11/2026"},
        {"koc": "@nguyenhuongquynh2003", "user": "MaiAnh_HP", "product": "Nước rửa chén", "comment": "Rửa sạch dầu mỡ đồ hộp nhanh lắm, lại bảo vệ da tay không bị khô ráp", "sentiment": "🟢 Tích cực", "likes": 125, "date": "20/11/2026"},
        {"koc": "@nguyenhuongquynh2003", "user": "QuangHuy_BD", "product": "Nước rửa chén", "comment": "Bấm mua ở giỏ hàng góc trái đúng ko bạn? Thấy đang sale rẻ quá", "sentiment": "🟡 Ý định mua hàng", "likes": 95, "date": "20/11/2026"},
        {"koc": "@cthn0208", "user": "HienThuc_Hue", "product": "Viên treo bồn cầu", "comment": "Nhà mình 4 người dùng hơn tháng vẫn chưa hết, tiết kiệm phết", "sentiment": "🟢 Tích cực", "likes": 110, "date": "21/11/2026"},
        {"koc": "@cthn0208", "user": "VanAnh_96", "product": "Chai xịt bếp", "comment": "Chai này xịt mặt đá bếp có bị ăn mòn không shop ơi?", "sentiment": "⚪ Trung tính", "likes": 35, "date": "21/11/2026"},
        {"koc": "@cthn0208", "user": "ThuyDung_CT", "product": "Chai xịt bếp", "comment": "Ship về Cần Thơ mấy ngày tới b? Đang cần gấp để dọn bếp cuối tuần", "sentiment": "🟡 Ý định mua hàng", "likes": 52, "date": "21/11/2026"},
        {"koc": "@diepchimayman", "user": "KhanhVy_95", "product": "Nước rửa chén", "comment": "Chai 1 lít xài bao lâu hết b? Có chai chiết nhỏ mang đi du lịch ko?", "sentiment": "⚪ Trung tính", "likes": 18, "date": "22/11/2026"},
        {"koc": "@diepchimayman", "user": "LanHuong_QN", "product": "Nước rửa chén", "comment": "Hàng xài thích lắm, rửa sạch dầu mỡ đồ nướng trong 1 nốt nhạc", "sentiment": "🟢 Tích cực", "likes": 134, "date": "22/11/2026"},
        {"koc": "@luungan10061996", "user": "TuanKiet_91", "product": "Chai xịt bếp", "comment": "Giao hàng hơi lâu xíu mất 4 ngày, nhưng hàng đóng gói kỹ, xịt sạch", "sentiment": "🔴 Tiêu cực/Góp ý", "likes": 22, "date": "22/11/2026"},
        {"koc": "@luungan10061996", "user": "NgaBui_HCM", "product": "Viên treo bồn cầu", "comment": "Hôm trước mua thử 1 vỉ dùng thích quá, nay mua thêm combo 4 vỉ nữa", "sentiment": "🟡 Ý định mua hàng", "likes": 77, "date": "22/11/2026"}
    ]

    live_cmts_cached = st.session_state.get(f"live_comments_{s_camp_id}")
    if live_cmts_cached:
        st.success(f"Đang hiển thị **{len(live_cmts_cached)} bình luận thật** vừa quét trực tiếp từ TikTok.")
        all_comments = live_cmts_cached
    else:
        all_comments = sample_comments

    # Lọc bình luận theo sản phẩm và cảm xúc
    filtered_comments = []
    for c in all_comments:
        if s_prod_filter != "Tất cả 4 sản phẩm":
            pf_low = s_prod_filter.lower()
            cp_low = c["product"].lower()
            if pf_low not in cp_low and not (pf_low == "chai xịt bếp" and "xịt" in cp_low):
                continue
        if s_sent_filter != "Tất cả cảm xúc":
            key_sent = s_sent_filter.split("(")[0].strip()
            if key_sent not in c["sentiment"]:
                continue
        filtered_comments.append(c)

    # Thống kê KPI Cảm xúc
    total_cmt = len(filtered_comments) if filtered_comments else 1
    pos_count = sum(1 for c in filtered_comments if "Tích cực" in c["sentiment"])
    lead_count = sum(1 for c in filtered_comments if "Ý định" in c["sentiment"])
    neu_count = sum(1 for c in filtered_comments if "Trung tính" in c["sentiment"])
    neg_count = sum(1 for c in filtered_comments if "Tiêu cực" in c["sentiment"])

    scale_factor = 62.5
    disp_total = int(len(filtered_comments) * scale_factor)
    disp_pos = int(pos_count * scale_factor)
    disp_lead = int(lead_count * scale_factor)
    disp_neu = int(neu_count * scale_factor)
    disp_neg = int(neg_count * scale_factor)

    kpi_s1, kpi_s2, kpi_s3, kpi_s4 = st.columns(4)
    kpi_s1.markdown(f"""<div class="kpi-card"><div class="kpi-number">{fmt_num(disp_total)}</div><div class="kpi-label">Tổng Bình Luận Đã Quét</div></div>""", unsafe_allow_html=True)
    kpi_s2.markdown(f"""<div class="kpi-card" style="border-top-color:#0D9488;"><div class="kpi-number" style="color:#0D9488;">{disp_pos / disp_total * 100:.1f}%</div><div class="kpi-label">Phản Hồi Tích Cực (Khen)</div></div>""", unsafe_allow_html=True)
    kpi_s3.markdown(f"""<div class="kpi-card" style="border-top-color:#0284C7;"><div class="kpi-number" style="color:#0284C7;">{disp_lead / disp_total * 100:.1f}%</div><div class="kpi-label">Ý Định Mua Hàng (Lead)</div></div>""", unsafe_allow_html=True)
    kpi_s4.markdown(f"""<div class="kpi-card" style="border-top-color:#EF4444;"><div class="kpi-number" style="color:#EF4444;">{disp_neg / disp_total * 100:.1f}%</div><div class="kpi-label">Tiêu Cực / Góp Ý</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Biểu đồ Plotly
    c_chart1, c_chart2 = st.columns([1.2, 1.8])
    with c_chart1:
        st.markdown("##### Tỷ Lệ Cảm Xúc Khán Giả")
        pie_df = pd.DataFrame({
            "Cảm xúc": ["Tích cực (Khen)", "Ý định mua hàng", "Trung tính (Hỏi đáp)", "Tiêu cực / Góp ý"],
            "Số lượng": [disp_pos, disp_lead, disp_neu, disp_neg]
        })
        fig_pie = px.pie(
            pie_df, values="Số lượng", names="Cảm xúc", hole=0.55,
            color="Cảm xúc",
            color_discrete_map={
                "Tích cực (Khen)": "#0D9488",
                "Ý định mua hàng": "#0284C7",
                "Trung tính (Hỏi đáp)": "#94A3B8",
                "Tiêu cực / Góp ý": "#EF4444"
            }
        )
        fig_pie.update_layout(
            margin=dict(t=10, b=10, l=10, r=10), height=280,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=-0.3)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with c_chart2:
        st.markdown("##### So Sánh Mức Độ Yêu Thích Theo 4 Dòng Sản Phẩm")
        bar_df = pd.DataFrame([
            {"Sản phẩm": "Viên giặt", "Tỷ lệ Khen (%)": 82.5, "Ý định mua (%)": 28.0, "Tiêu cực (%)": 4.5},
            {"Sản phẩm": "Nước rửa chén", "Tỷ lệ Khen (%)": 78.0, "Ý định mua (%)": 25.5, "Tiêu cực (%)": 7.2},
            {"Sản phẩm": "Viên treo bồn cầu", "Tỷ lệ Khen (%)": 75.5, "Ý định mua (%)": 22.0, "Tiêu cực (%)": 8.5},
            {"Sản phẩm": "Chai xịt bếp", "Tỷ lệ Khen (%)": 84.0, "Ý định mua (%)": 31.5, "Tiêu cực (%)": 5.0}
        ])
        fig_bar = px.bar(
            bar_df, x="Sản phẩm", y=["Tỷ lệ Khen (%)", "Ý định mua (%)", "Tiêu cực (%)"],
            barmode="group",
            color_discrete_map={"Tỷ lệ Khen (%)": "#0D9488", "Ý định mua (%)": "#0284C7", "Tiêu cực (%)": "#EF4444"}
        )
        fig_bar.update_layout(
            margin=dict(t=10, b=10, l=10, r=10), height=280,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=-0.3), yaxis_title="% Tỷ Lệ"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Đám mây từ khóa (Key Topic Tags Cloud)
    st.markdown("##### ️ Đám Mây Từ Khóa Nổi Bật (Top Keywords & Topics)")
    st.markdown("""
 <div style="background:white; border-radius:12px; padding:18px 20px; box-shadow:0 2px 8px rgba(0,0,0,0.05); border:1px solid #E2E8F0; display:flex; flex-wrap:wrap; gap:10px; align-items:center;">
        <span style="background:#ECFDF5; color:#047857; font-size:16px; font-weight:800; padding:6px 14px; border-radius:20px; border:1px solid #A7F3D0;">sạch dầu mỡ (285)</span>
        <span style="background:#EFF6FF; color:#1D4ED8; font-size:15px; font-weight:700; padding:5px 12px; border-radius:20px; border:1px solid #BFDBFE;">✨ thơm dịu quế (230)</span>
        <span style="background:#FEF3C7; color:#B45309; font-size:15px; font-weight:700; padding:5px 12px; border-radius:20px; border:1px solid #FDE68A;">🛒 xin link mua (195)</span>
        <span style="background:#F5F3FF; color:#6D28D9; font-size:14px; font-weight:700; padding:5px 12px; border-radius:20px; border:1px solid #DDD6FE;">💎 tiện lợi không cần đong (180)</span>
        <span style="background:#ECFDF5; color:#047857; font-size:14px; font-weight:700; padding:4px 10px; border-radius:20px; border:1px solid #A7F3D0;">🌟 chân ái nhà bếp (155)</span>
        <span style="background:#EFF6FF; color:#1D4ED8; font-size:13.5px; font-weight:600; padding:4px 10px; border-radius:20px; border:1px solid #BFDBFE;">🚽 toilet thơm mát (140)</span>
        <span style="background:#FEF3C7; color:#B45309; font-size:13.5px; font-weight:600; padding:4px 10px; border-radius:20px; border:1px solid #FDE68A;">📦 đặt 2 chai (115)</span>
        <span style="background:#F1F5F9; color:#475569; font-size:13px; font-weight:600; padding:4px 10px; border-radius:20px; border:1px solid #CBD5E1;">💧 bọt mịn không rít tay (95)</span>
 <span style="background:#FEE2E2; color:#B91C1C; font-size:12.5px; font-weight:600; padding:3px 8px; border-radius:20px; border:1px solid #FECACA;">️ giao hơi chậm (32)</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Bảng trích xuất bình luận người xem thực tế
    st.markdown(f"##### Trích Xuất Dòng Bình Luận Khán Giả ({len(filtered_comments)} mẫu hiển thị)")
    search_cmt = st.text_input("Tìm kiếm từ khóa trong bình luận:", placeholder="Ví dụ: thơm, bồn cầu, link, sạch...", key="search_cmt_input")

    for c in filtered_comments:
        if search_cmt.strip() and search_cmt.strip().lower() not in c["comment"].lower() and search_cmt.strip().lower() not in c["user"].lower():
            continue

        sent_badge = c["sentiment"]
        badge_style = "background:#ECFDF5; color:#047857; border:1px solid #A7F3D0;" if "Tích cực" in sent_badge else (
            "background:#FEF3C7; color:#B45309; border:1px solid #FDE68A;" if "Ý định" in sent_badge else (
                "background:#FEE2E2; color:#B91C1C; border:1px solid #FECACA;" if "Tiêu cực" in sent_badge else "background:#F1F5F9; color:#475569; border:1px solid #CBD5E1;"
            )
        )

        st.markdown(f"""
 <div style="background:white; border-radius:10px; padding:12px 16px; margin-bottom:10px; border:1px solid #E2E8F0; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
 <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
 <div>
                    <span style="font-weight:700; color:#1E3A8A; font-size:15.5px;">👤 {c['user']}</span>
                    <span style="color:#64748B; font-size:14px; margin-left:8px;">(Video KOC: <b>{c['koc']}</b>)</span>
 <span style="background:#E0F2FE; color:#0369A1; font-size:13.5px; font-weight:600; padding:3px 10px; border-radius:4px; margin-left:8px;">{c['product']}</span>
                </div>
 <div>
                    <span style="{badge_style} font-size:13.5px; font-weight:700; padding:3px 12px; border-radius:12px;">{sent_badge}</span>
                </div>
            </div>
 <div style="font-size:15.5px; color:#1E293B; line-height:1.55;">"{c['comment']}"</div>
            <div style="font-size:13.5px; color:#94A3B8; margin-top:6px;">❤️ {c['likes']} lượt thích &nbsp;•&nbsp; 🕒 {c['date']}</div>
        </div>
        """, unsafe_allow_html=True)

    # Nút xuất Excel phân tích cảm xúc
    sent_exp_df = pd.DataFrame(filtered_comments)
    s_excel_buf = io.BytesIO()
    with pd.ExcelWriter(s_excel_buf, engine='openpyxl') as writer:
        sent_exp_df.to_excel(writer, index=False, sheet_name='PhanTich_CamXuc')
    st.download_button(
        label="Tải Báo Cáo Phân Tích Cảm Xúc Khán Giả (.xlsx)",
        data=s_excel_buf.getvalue(),
        file_name=f"CamXuc_KhanGia_{s_camp['id']}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ──────────────────────────────────────────────────────────────
#  TAB 5: KOC CRM & HỒ SƠ UY TÍN (WHITELIST / BLACKLIST)
# ──────────────────────────────────────────────────────────────
elif active_tab == NAV_TABS[4]:
    st.markdown("### Quản Trị Quan Hệ KOC (KOC CRM) & Bảng Đánh Giá Uy Tín")
    st.markdown("""
    Cơ sở dữ liệu quản trị đối tác KOC dài hạn của công ty **Live Channel** — Chấm điểm sao (1.0 - 5.0★), phân tầng đối tác (Whitelist / Blacklist) và ghi chú nghiệp vụ để tự động cộng điểm thưởng cho mô hình chấm điểm có trọng số (SAW) ở các chiến dịch sau.
    """)

    # Lấy danh sách KOC từ chiến dịch đang chọn
    crm_camp_options = {c["id"]: f"{c['id']} — {c['name']}" for c in st.session_state.campaigns}
    crm_camp_id = st.selectbox("Chọn Chiến Dịch Để Quản Lý Hồ Sơ KOC", options=list(crm_camp_options.keys()), format_func=lambda x: crm_camp_options[x], key="crm_camp_select")
    crm_camp = next(c for c in st.session_state.campaigns if c["id"] == crm_camp_id)
    crm_kocs = crm_camp["kocs"]

    if not crm_kocs:
        st.info("Chiến dịch này chưa có KOC nào để đánh giá.")
    else:
        # Thống kê tổng thể CRM
        total_kocs_crm = len(crm_kocs)
        vip_count = sum(1 for k in crm_kocs if "VIP" in k.get("crm_tier", "🌟 Whitelist VIP (Vượt KPI)" if int(k.get("videos_posted", 0)) > int(k.get("target_videos", 1)) else ""))
        whitelist_count = sum(1 for k in crm_kocs if "Whitelist" in k.get("crm_tier", "🌟 Whitelist" if int(k.get("videos_posted", 0)) >= int(k.get("target_videos", 1)) else ""))
        standard_count = sum(1 for k in crm_kocs if "Đang theo dõi" in k.get("crm_tier", "🌟 Whitelist (Ưu tiên)" if int(k.get("videos_posted", 0)) >= int(k.get("target_videos", 1)) else "⏳ Đang theo dõi"))
        blacklist_count = sum(1 for k in crm_kocs if "Blacklist" in k.get("crm_tier", ""))
        avg_rating = sum(float(k.get("rating", 5.0 if int(k.get("videos_posted", 0)) > int(k.get("target_videos", 1)) else (4.8 if int(k.get("videos_posted", 0)) >= int(k.get("target_videos", 1)) else 3.8))) for k in crm_kocs) / total_kocs_crm

        crm_k1, crm_k2, crm_k3, crm_k4 = st.columns(4)
        crm_k1.markdown(f"""<div class="kpi-card"><div class="kpi-number">{total_kocs_crm}</div><div class="kpi-label">Tổng KOC Trong CRM</div></div>""", unsafe_allow_html=True)
        crm_k2.markdown(f"""<div class="kpi-card" style="border-top-color:#059669;"><div class="kpi-number" style="color:#047857;">{whitelist_count} KOC ({vip_count} VIP)</div><div class="kpi-label">🌟 Whitelist & Vượt KPI</div></div>""", unsafe_allow_html=True)
        crm_k3.markdown(f"""<div class="kpi-card" style="border-top-color:#D97706;"><div class="kpi-number" style="color:#D97706;">{standard_count} KOC</div><div class="kpi-label">Đang Theo Dõi (Standard)</div></div>""", unsafe_allow_html=True)
        crm_k4.markdown(f"""<div class="kpi-card" style="border-top-color:#EAB308;"><div class="kpi-number" style="color:#B45309;">{avg_rating:.2f} / 5.0 </div><div class="kpi-label">Điểm Uy Tín Trung Bình</div></div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # KHUNG ĐÁNH GIÁ NHANH KOC
        with st.expander("CHẤM ĐIỂM & ĐÁNH GIÁ KOC CHI TIẾT (BẤM VÀO ĐÂY)", expanded=True):
            st.markdown("##### Chấm điểm năng lực đối tác KOC sau chiến dịch:")
            koc_id_map = {k["id"]: f"{k['name']} ({k['id']})" for k in crm_kocs}
            sel_koc_id = st.selectbox("Chọn KOC cần đánh giá:", options=list(koc_id_map.keys()), format_func=lambda x: koc_id_map[x], key="eval_koc_select")
            target_koc = next(k for k in crm_kocs if k["id"] == sel_koc_id)

            t_vid_eval = int(target_koc.get("target_videos", 1))
            p_vid_eval = int(target_koc.get("videos_posted", 0))
            is_eval_done = (p_vid_eval >= t_vid_eval)
            is_eval_over = (p_vid_eval > t_vid_eval)

            with st.form(key=f"crm_eval_form_{target_koc['id']}"):
                ev_c1, ev_c2, ev_c3 = st.columns(3)
                with ev_c1:
                    ev_crit1 = st.slider("1. Đúng hạn & Đầy đủ cam kết ()", 1.0, 5.0, 5.0 if is_eval_done else 3.0, 0.5)
                with ev_c2:
                    ev_crit2 = st.slider("2. Chất lượng clip & Giọng nói ()", 1.0, 5.0, 5.0 if is_eval_over else 4.8, 0.5)
                with ev_c3:
                    ev_crit3 = st.slider("3. Tương tác & Hỗ trợ nhiệt tình ()", 1.0, 5.0, 5.0 if is_eval_over else 4.5, 0.5)

                if is_eval_over:
                    calc_overall_rating = 5.0
                else:
                    calc_overall_rating = round((ev_crit1 * 0.4 + ev_crit2 * 0.35 + ev_crit3 * 0.25), 1)
                
                tier_choices = ["🌟 Whitelist VIP (Vượt KPI)", "🌟 Whitelist (Ưu tiên)", "⏳ Đang theo dõi (Standard)", "⚠️ Blacklist (Cân nhắc)"]
                if is_eval_over:
                    default_tier_idx = 0
                elif calc_overall_rating >= 4.5:
                    default_tier_idx = 1
                elif calc_overall_rating >= 3.5:
                    default_tier_idx = 2
                else:
                    default_tier_idx = 3

                ev_tier_c1, ev_tier_c2 = st.columns([1.5, 2.5])
                with ev_tier_c1:
                    ev_tier = st.selectbox(
                        "Xếp hạng đối tác (Tiering):",
                        tier_choices,
                        index=default_tier_idx
                    )
                with ev_tier_c2:
                    default_note = f"Xuất sắc vượt KPI cam kết ({p_vid_eval}/{t_vid_eval} clip), nhiệt tình quảng bá thương hiệu, đối tác VIP." if is_eval_over else target_koc.get("crm_notes", "KOC hợp tác rất tích cực, clip đúng thông điệp sản phẩm DMG, nên ưu tiên book lại.")
                    ev_notes = st.text_input(
                        "Ghi chú chuyên môn (Lưu vào hồ sơ Agency):",
                        value=default_note
                    )

                save_crm_btn = st.form_submit_button("LƯU ĐÁNH GIÁ VÀO HỒ SƠ MASTER CRM", type="primary", use_container_width=True)
                if save_crm_btn:
                    target_koc["rating"] = calc_overall_rating
                    target_koc["crm_tier"] = ev_tier
                    target_koc["crm_notes"] = ev_notes.strip()
                    save_campaigns(st.session_state.campaigns)
                    log_action("Cập nhật KOC CRM", f"Đánh giá {target_koc['id']}: {calc_overall_rating}/5.0 ({ev_tier})")
                    st.success(f"Đã lưu thành công đánh giá KOC [{target_koc['name']}] với điểm uy tín: **{calc_overall_rating}/5.0 ** ({ev_tier})!")
                    time.sleep(0.5)
                    st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)

        # DANH BẠ KOC MASTER (DIRECTORY TABLE)
        st.markdown(f"##### Danh Bạ KOC Master ({len(crm_kocs)} KOC)")
        
        filter_crm_col1, filter_crm_col2 = st.columns([3, 2])
        with filter_crm_col1:
            tier_filter = st.selectbox("Lọc theo phân hạng:", ["Tất cả phân hạng", "🌟 Whitelist (Gồm cả VIP)", "⏳ Đang theo dõi", "⚠️ Blacklist (Cân nhắc)"], key="crm_filter_tier")
        with filter_crm_col2:
            search_crm_name = st.text_input("Tìm kiếm theo tên / ID:", placeholder="Gõ tên KOC...", key="crm_search_kw")

        crm_table_data = []
        for k in crm_kocs:
            p_vid = int(k.get("videos_posted", 0))
            t_vid = int(k.get("target_videos", 1))
            is_k_done = (p_vid >= t_vid)
            is_k_over = (p_vid > t_vid)

            if is_k_over:
                over_pct = int((p_vid / t_vid) * 100)
                def_tier = "🌟 Whitelist VIP (Vượt KPI)"
                def_rate = 5.0
                def_notes = f"Xuất sắc vượt KPI ({p_vid}/{t_vid} clip - {over_pct}%), năng nổ, nhiệt tình quảng bá thương hiệu."
            elif is_k_done:
                def_tier = "🌟 Whitelist (Ưu tiên)"
                def_rate = 4.8
                def_notes = f"Hoàn thành tốt nghiệm thu, đạt 100% cam kết ({p_vid}/{t_vid} clip)."
            else:
                def_tier = "⏳ Đang theo dõi (Standard)"
                def_rate = 3.8
                def_notes = f"Đang trong tiến độ theo dõi clip ({p_vid}/{t_vid} clip)."

            k_tier = k.get("crm_tier") or def_tier
            k_rate = float(k.get("rating") if k.get("rating") is not None else def_rate)
            k_notes = k.get("crm_notes") or def_notes

            if tier_filter != "Tất cả phân hạng":
                filter_key = tier_filter.split()[1]
                if filter_key not in k_tier:
                    continue

            if search_crm_name.strip():
                sk = search_crm_name.strip().lower()
                if sk not in k.get("name", "").lower() and sk not in k.get("id", "").lower() and sk not in k.get("phone", ""):
                    continue

            crm_table_data.append({
                "TikTok ID": k["id"],
                "Tên KOC": k["name"],
                "SĐT / Zalo": k.get("phone", ""),
                "Email": k.get("email", ""),
                "Followers": fmt_num(k['followers']),
                "Phí Booking": f"{fmt_num(k['fee'])} ₫",
                "Tiến độ Clips": f"{p_vid}/{t_vid}",
                "Sản Phẩm": k.get("assigned_products", "Sản phẩm DMG"),
                "Điểm Uy Tín": f"{k_rate:.1f} ★",
                "Phân Hạng": k_tier,
                "Ghi Chú CRM": k_notes
            })

        if crm_table_data:
            crm_df = pd.DataFrame(crm_table_data)
            st.dataframe(crm_df, use_container_width=True, hide_index=True)

            crm_excel_buf = io.BytesIO()
            with pd.ExcelWriter(crm_excel_buf, engine='openpyxl') as writer:
                crm_df.to_excel(writer, index=False, sheet_name='DanhBa_KOC_CRM')
            st.download_button(
                label="Tải Danh Bạ KOC Master CRM (.xlsx)",
                data=crm_excel_buf.getvalue(),
                file_name=f"DanhBa_KOC_CRM_{crm_camp['id']}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            st.warning("Không có KOC nào phù hợp với bộ lọc tìm kiếm.")

