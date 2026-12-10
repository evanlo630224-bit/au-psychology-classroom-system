import base64
import io
import os
import smtplib
import ssl
import re
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import pandas as pd
import streamlit as st

from database import *

BASE_DIR = Path(__file__).parent
PSY_LOGO = BASE_DIR / "assets" / "psychology_logo.jpg"
AU_LOGO = BASE_DIR / "assets" / "asia_university_logo.png"
ROOMS = ["M502", "M506", "M507", "M510", "800A"]
SLOTS = [
    ("08:10", "09:00"), ("09:10", "10:00"), ("10:10", "11:00"),
    ("11:10", "12:00"), ("12:10", "13:00"), ("13:10", "14:00"),
    ("14:10", "15:00"), ("15:10", "16:00"), ("16:10", "17:00"),
    ("17:10", "18:00"), ("18:25", "19:10"), ("19:10", "19:55"),
    ("20:00", "20:45"), ("20:50", "21:35"), ("21:35", "22:20"),
]
TXT = {
    "中文": {
        "faculty": "教師", "student": "學生", "admin": "管理員",
        "home": "首頁", "reserve": "我要借教室", "query": "教室查詢",
        "myres": "我的借用紀錄",
        "adminp": "管理員後台", "logout": "登出",
    },
    "English": {
        "faculty": "Faculty", "student": "Student", "admin": "Administrator",
        "home": "Home", "reserve": "Reserve a Classroom", "query": "Check Availability",
        "myres": "My Reservations",
        "adminp": "Admin Panel", "logout": "Log Out",
    },
}

PORTAL_TEXT = {
    "中文": {
        "dept":"亞洲大學心理學系","system":"專業教室借用及查詢系統","subtitle":"AU Psychology Classroom Reservation System",
        "description":"提供教師、學生與管理者進行教室借用、查詢與行政管理之整合平台。",
        "reserve_title":"教室借用","reserve_sub":"線上申請與衝堂檢核","query_title":"借用查詢","query_sub":"即時查看教室使用狀態",
        "admin_title":"行政管理","admin_sub":"名冊、課表與借用管理","login_title":"系統登入","login_caption":"請選擇身分並輸入登入資料",
        "role":"身分 / Role","faculty":"教師","student":"學生","admin":"管理員","account_label":"教師職編／學生學號",
        "account_placeholder":"請輸入教師職編或學生學號","admin_password":"管理員密碼","admin_password_placeholder":"請輸入管理員密碼",
        "remember":"記住我的帳號","login":"登入 Login","contact":"☎ 聯絡系辦","privacy":"本系統僅供亞洲大學心理學系教師與學生使用。",
        "public_label":"公開資訊與快速入口","schedule_title":"教室課表","schedule_sub":"查看課表與使用狀況","notice_title":"系統公告",
        "notice_sub":"重要通知與公告","guide_title":"使用說明","guide_sub":"操作手冊與指南","news_title":"最新消息","news_sub":"系統更新資訊",
        "reserve_message":"請先選擇教師或學生身分登入，再進行教室借用。","admin_message":"請選擇管理員身分並輸入管理員密碼。",
        "empty":"請輸入登入資料。","bad_admin":"管理員密碼錯誤。","bad_user":"身分驗證失敗，僅限心理學系教師及學生使用。",
        "back":"← 返回系統登入","date":"查詢日期","room":"教室","available":"可借用","course":"已排課","reserved":"已借用",
        "time_col":"時間","status_col":"狀態","detail_col":"說明","schedule_page":"教室課表與使用查詢","schedule_page_sub":"Classroom Schedule & Availability",
        "notice_page":"系統公告","notice_page_sub":"System Announcements","guide_page":"使用說明","guide_page_sub":"User Guide",
        "news_page":"最新消息","news_page_sub":"System Updates"
    },
    "English": {
        "dept":"Department of Psychology, Asia University","system":"Classroom Reservation and Inquiry System","subtitle":"AU Psychology Classroom Reservation System",
        "description":"An integrated platform for classroom reservations, availability inquiries, and administrative management.",
        "reserve_title":"Reserve a Classroom","reserve_sub":"Online request and conflict checking","query_title":"Availability Inquiry","query_sub":"View classroom availability instantly",
        "admin_title":"Administration","admin_sub":"Manage rosters, schedules, and reservations","login_title":"System Login","login_caption":"Select your role and enter your login information.",
        "role":"Role","faculty":"Faculty","student":"Student","admin":"Administrator","account_label":"Employee ID / Student ID",
        "account_placeholder":"Enter your employee ID or student ID","admin_password":"Administrator Password","admin_password_placeholder":"Enter the administrator password",
        "remember":"Remember my account","login":"Log In","contact":"☎ Contact Department Office","privacy":"This system is available only to Department of Psychology faculty and students.",
        "public_label":"Public Information and Quick Access","schedule_title":"Classroom Schedule","schedule_sub":"View schedules and room usage","notice_title":"System Announcements",
        "notice_sub":"Important notices and announcements","guide_title":"User Guide","guide_sub":"Instructions and operating guide","news_title":"Latest Updates","news_sub":"System release information",
        "reserve_message":"Please log in as faculty or student before submitting a classroom reservation.","admin_message":"Please select Administrator and enter the administrator password.",
        "empty":"Please enter your login information.","bad_admin":"Incorrect administrator password.","bad_user":"Identity verification failed. Access is limited to Department of Psychology faculty and students.",
        "back":"← Back to System Login","date":"Date","room":"Classroom","available":"Available","course":"Scheduled Course","reserved":"Reserved",
        "time_col":"Time","status_col":"Status","detail_col":"Details","schedule_page":"Classroom Schedule and Availability","schedule_page_sub":"Check course and reservation status by date and room.",
        "notice_page":"System Announcements","notice_page_sub":"Important notices and reservation policies","guide_page":"User Guide","guide_page_sub":"Instructions for faculty, students, and administrators",
        "news_page":"Latest Updates","news_page_sub":"System release notes and improvements"
    }
}


SVG = {
    "calendar": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2v3M17 2v3M3.5 9h17M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/><path d="M7 13h3M14 13h3M7 17h3M14 17h3"/></svg>',
    "search": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4.2-4.2"/></svg>',
    "settings": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06A1.7 1.7 0 0 0 15 19.4a1.7 1.7 0 0 0-1 .6 1.7 1.7 0 0 0-.4 1.1V21h-4v-.1A1.7 1.7 0 0 0 8.6 19.4a1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.6 15a1.7 1.7 0 0 0-.6-1 1.7 1.7 0 0 0-1.1-.4H3v-4h.1A1.7 1.7 0 0 0 4.6 8.6a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-.6 1.7 1.7 0 0 0 .4-1.1V3h4v.1A1.7 1.7 0 0 0 15.4 4.6a1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.4 9c.2.36.6.73 1 .9.3.13.66.2 1.1.2h.1v4h-.1c-.44 0-.8.07-1.1.2-.4.17-.8.54-1 .9Z"/></svg>',
    "notice": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11v2a2 2 0 0 0 2 2h2l3 4h2l-1.5-4H14l6 3V6l-6 3H6a2 2 0 0 0-2 2Z"/></svg>',
    "book": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H11v16H6.5A2.5 2.5 0 0 0 4 21.5v-16ZM20 5.5A2.5 2.5 0 0 0 17.5 3H13v16h4.5A2.5 2.5 0 0 1 20 21.5v-16Z"/></svg>',
    "news": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h14a2 2 0 0 1 2 2v13H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/><path d="M7 8h7M7 12h10M7 16h10"/></svg>',
}


def admin_password():
    try:
        if "ADMIN_PASSWORD" in st.secrets:
            return str(st.secrets["ADMIN_PASSWORD"])
        if "admin" in st.secrets and "password" in st.secrets["admin"]:
            return str(st.secrets["admin"]["password"])
    except Exception:
        pass
    return os.getenv("ADMIN_PASSWORD", "Asiapsy5712!")


def valid_email(value):
    return re.fullmatch(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", value.strip()) is not None


def valid_phone(value):
    return len(re.sub(r"\D", "", value)) >= 8


def xlsx(rows, sheet="資料"):
    """
    Export records safely to Excel.

    PostgreSQL TIMESTAMPTZ values are timezone-aware, while Excel does not
    support timezone-aware datetimes. Convert datetime columns to timezone-
    naive local values before calling DataFrame.to_excel().
    """
    buffer = io.BytesIO()
    frame = pd.DataFrame(rows).copy()

    for column in frame.columns:
        series = frame[column]

        # Handle pandas datetime dtypes, including datetime64[ns, tz].
        if pd.api.types.is_datetime64_any_dtype(series):
            try:
                if getattr(series.dt, "tz", None) is not None:
                    frame[column] = series.dt.tz_localize(None)
            except (AttributeError, TypeError):
                pass
            continue

        # Handle object columns containing Python datetime values returned
        # by SQLAlchemy / psycopg.
        if series.dtype == "object":
            def normalize_excel_value(value):
                if isinstance(value, datetime):
                    if value.tzinfo is not None and value.utcoffset() is not None:
                        return value.replace(tzinfo=None)
                    return value
                return value

            frame[column] = series.map(normalize_excel_value)

    safe_sheet = re.sub(r"[:\\/?*\[\]]", "_", str(sheet))[:31] or "資料"
    frame.to_excel(
        buffer,
        index=False,
        sheet_name=safe_sheet,
        engine="openpyxl",
    )
    return buffer.getvalue()


def image_data_uri(path: Path):
    if not path.exists():
        return ""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def feature(icon, title, subtitle):
    return f'<div class="feature"><div class="icon">{SVG[icon]}</div><div><b>{title}</b><span>{subtitle}</span></div></div>'


def quick(icon, title, subtitle):
    return f'<div class="quick"><div class="quick-icon">{SVG[icon]}</div><div><b>{title}</b><p>{subtitle}</p></div><span class="arrow">›</span></div>'


def style(login_mode=False):
    login_css = """
    [data-testid="stSidebar"], [data-testid="collapsedControl"]{display:none!important}
    .block-container{padding-left:2.1rem!important;padding-right:2.1rem!important}
    """ if login_mode else ""
    st.markdown(f'''<style>
    :root{{--p:#35148f;--v:#5d32dc;--v2:#7446eb;--l:#f5f2ff;--b:#e5def8;--i:#252536;--m:#747287}}
    html,body,[class*=css]{{font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif}}
    .stApp{{background:radial-gradient(circle at 4% 82%,rgba(90,48,220,.075),transparent 23%),radial-gradient(circle at 96% 8%,rgba(90,48,220,.095),transparent 26%),linear-gradient(180deg,#fcfbff,#fff 72%)}}
    header[data-testid=stHeader]{{background:transparent;height:0}}
    #MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],.stAppDeployButton{{display:none!important;visibility:hidden!important}}
    .block-container{{max-width:1430px;padding-top:1.25rem;padding-bottom:.9rem}}
    [data-testid=stSidebar]{{background:linear-gradient(180deg,#28106f 0%,#4720bd 54%,#6638df 100%);border-right:0}}
    [data-testid=stSidebar] h1,
    [data-testid=stSidebar] h2,
    [data-testid=stSidebar] h3,
    [data-testid=stSidebar] label[data-testid="stWidgetLabel"] p,
    [data-testid=stSidebar] [data-testid="stCaptionContainer"],
    [data-testid=stSidebar] hr{{color:white!important}}
    [data-testid=stSidebar] [data-testid="stImage"] img{{
        border-radius:20px!important;
        background:rgba(255,255,255,.96)!important;
        padding:7px!important;
        box-shadow:0 12px 30px rgba(20,7,70,.24)!important;
    }}
    [data-testid=stSidebar] [data-baseweb="select"]>div{{
        background:#fff!important;
        border:1px solid rgba(255,255,255,.58)!important;
        border-radius:12px!important;
        min-height:48px!important;
    }}
    [data-testid=stSidebar] [data-baseweb="select"] span,
    [data-testid=stSidebar] [data-baseweb="select"] input,
    [data-testid=stSidebar] [data-baseweb="select"] svg{{
        color:#2f176e!important;
        -webkit-text-fill-color:#2f176e!important;
        fill:#2f176e!important;
        font-weight:800!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"]{{
        display:flex!important;
        flex-direction:column!important;
        gap:9px!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"] label{{
        width:100%!important;
        min-height:48px!important;
        display:flex!important;
        align-items:center!important;
        background:rgba(255,255,255,.97)!important;
        border:1px solid rgba(255,255,255,.65)!important;
        border-radius:13px!important;
        padding:10px 13px!important;
        margin:0!important;
        box-shadow:0 6px 18px rgba(25,8,82,.10)!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"] label p,
    [data-testid=stSidebar] div[role="radiogroup"] label span{{
        color:#2e176c!important;
        -webkit-text-fill-color:#2e176c!important;
        font-weight:800!important;
        opacity:1!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"] label:has(input:checked),
    [data-testid=stSidebar] div[role="radiogroup"] label[data-checked="true"]{{
        background:linear-gradient(100deg,#efe9ff,#ffffff)!important;
        border:2px solid #bba8ff!important;
        box-shadow:0 8px 22px rgba(66,31,168,.18)!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"] label:has(input:checked) p,
    [data-testid=stSidebar] div[role="radiogroup"] label:has(input:checked) span{{
        color:#4c22bd!important;
        -webkit-text-fill-color:#4c22bd!important;
    }}
    [data-testid=stSidebar] div[role="radiogroup"] input[type="radio"]{{
        accent-color:#6337dc!important;
    }}
    [data-testid=stSidebar] .stButton>button{{
        background:rgba(255,255,255,.97)!important;
        color:#3a1a91!important;
        border:1px solid rgba(255,255,255,.65)!important;
        min-height:46px!important;
        box-shadow:0 7px 18px rgba(24,7,77,.12)!important;
    }}
    [data-baseweb="popover"] *{{color:#252536!important}}
    .topbar{{display:flex;justify-content:space-between;align-items:center;padding:12px 20px;border-radius:17px;background:linear-gradient(110deg,#2e117f,#6033da);color:#fff;box-shadow:0 12px 32px rgba(55,25,145,.17);margin-bottom:18px}}
    .brand{{font-weight:850;font-size:1.02rem}}.brand span{{display:block;font-size:.72rem;font-weight:500;opacity:.82;margin-top:2px}}
    .language-row{{display:flex;align-items:center;gap:12px}}.lang-caption{{font-size:.74rem;opacity:.8}}
    .hero{{padding:8px 8px 0}}
    .logo-wrap{{height:132px;display:flex;align-items:center;margin-bottom:3px}}
    .brand-logo{{width:138px;max-height:128px;object-fit:contain;mix-blend-mode:multiply;filter:contrast(1.04)}}
    .logo-fallback{{width:104px;height:104px;border-radius:28px;background:linear-gradient(140deg,#4b21c5,#7849ed);display:flex;align-items:center;justify-content:center;color:#fff;font:800 3rem Georgia,serif;box-shadow:0 14px 34px rgba(69,31,175,.18)}}
    .eyebrow{{color:var(--v);font-weight:850;letter-spacing:.13em;font-size:.72rem}}
    .t1{{font-size:clamp(2rem,3.45vw,3.32rem);font-weight:900;color:var(--p);line-height:1.12;margin:10px 0 7px}}
    .t2{{font-size:clamp(1.42rem,2.25vw,2.2rem);font-weight:850;color:var(--i);line-height:1.25}}
    .sub{{font-size:1rem;color:#6e6b80;margin-top:12px}}
    .desc{{font-size:.96rem;color:#464456;line-height:1.75;margin:19px 0 15px;max-width:720px}}
    .features{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
    .feature{{display:flex;align-items:center;gap:11px;background:rgba(255,255,255,.94);border:1px solid var(--b);border-radius:15px;padding:12px 13px;box-shadow:0 8px 20px rgba(67,34,160,.055)}}
    .feature .icon,.quick-icon{{width:35px;height:35px;min-width:35px;border-radius:11px;background:#f0ebff;display:flex;align-items:center;justify-content:center;color:var(--v)}}
    .feature svg,.quick svg{{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}}
    .feature b{{display:block;margin-bottom:2px;color:#302c3e;font-size:.91rem}}.feature span,.quick p{{font-size:.72rem;color:var(--m);margin:0}}
    div[data-testid="stVerticalBlockBorderWrapper"]{{border:1px solid var(--b)!important;border-radius:25px!important;background:rgba(255,255,255,.97)!important;box-shadow:0 22px 54px rgba(55,25,145,.13)!important;padding:0!important}}
    div[data-testid="stVerticalBlockBorderWrapper"]>div{{padding:24px 27px 19px!important}}
    .login-title{{font-size:1.82rem;font-weight:900;color:var(--p);margin-bottom:2px}}.login-caption{{font-size:.82rem;color:var(--m)}}
    .rule{{width:42px;height:3px;border-radius:99px;background:linear-gradient(90deg,#7547ed,#3d1aa6);margin:9px 0 13px}}
    div[role=radiogroup]{{gap:0!important}}
    div[role=radiogroup] label{{border:1px solid #ded8f2;padding:.38rem .82rem;border-radius:10px;background:#fff;margin-right:4px}}
    .stTextInput input,.stTextArea textarea,.stDateInput input{{border-radius:11px!important;border:1px solid #ddd7ef!important;background:#fcfbff!important}}
    .stButton>button,.stFormSubmitButton>button,.stDownloadButton>button{{border-radius:11px!important;font-weight:800!important}}
    .stFormSubmitButton>button{{min-height:2.75rem;background:linear-gradient(100deg,#6736dd,#3d19ad)!important;color:#fff!important;border:0!important;box-shadow:0 9px 22px rgba(76,37,190,.2)}}
    div[data-testid=stMetric]{{border:1px solid var(--b);border-radius:18px;padding:15px;background:#fff;box-shadow:0 10px 24px rgba(66,34,157,.07)}}
    .login-links{{display:flex;justify-content:space-around;color:#777287;font-size:.75rem;padding-top:1px}}
    .privacy{{color:#8b8697;font-size:.72rem;text-align:center;margin-top:11px}}
    .quick-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:16px}}
    .quick{{position:relative;display:flex;align-items:center;gap:12px;background:#fff;border:1px solid var(--b);border-radius:16px;padding:13px 15px;box-shadow:0 7px 20px rgba(67,34,160,.05)}}
    .quick b{{font-size:.92rem;color:#302c3e}}.quick .arrow{{position:absolute;right:14px;color:#77718b;font-size:1.45rem}}
    .portal-label{{font-size:.72rem;color:#7a748a;margin-top:-4px;margin-bottom:5px;text-align:center}}
    div[data-testid="stButton"]>button[kind="secondary"]{{
        min-height:70px!important;
        background:#fff!important;
        border:1px solid var(--b)!important;
        color:#332d43!important;
        box-shadow:0 8px 22px rgba(67,34,160,.065)!important;
        text-align:left!important;
        justify-content:flex-start!important;
        padding:12px 16px!important;
        font-size:.93rem!important;
    }}
    div[data-testid="stButton"]>button[kind="secondary"]:hover{{
        border-color:#ad96f2!important;
        background:linear-gradient(100deg,#faf8ff,#f2edff)!important;
        color:#4d24bf!important;
        transform:translateY(-1px);
    }}
    .public-shell{{border:1px solid var(--b);border-radius:22px;background:rgba(255,255,255,.97);box-shadow:0 18px 44px rgba(55,25,145,.10);padding:22px 24px;margin-top:4px}}
    .public-title{{font-size:1.8rem;font-weight:900;color:var(--p);margin-bottom:5px}}
    .public-sub{{color:var(--m);margin-bottom:16px}}
    .notice-card{{border:1px solid var(--b);border-radius:16px;padding:15px 17px;background:#fff;margin:9px 0;box-shadow:0 6px 18px rgba(67,34,160,.045)}}
    .notice-card b{{color:#3c1aa5}}.notice-card p{{margin:6px 0 0;color:#666174;line-height:1.65}}
    .footer-note{{text-align:center;color:#827e92;font-size:.72rem;margin-top:14px}}
    @media(max-width:900px){{.features,.quick-grid{{grid-template-columns:1fr}}.logo-wrap{{height:auto}}.block-container{{padding-left:1rem!important;padding-right:1rem!important}}}}

    .mobile-nav-card{{
        border:1px solid var(--b);
        border-radius:18px;
        background:rgba(255,255,255,.97);
        box-shadow:0 10px 26px rgba(55,25,145,.08);
        padding:10px 13px 6px;
        margin:2px 0 18px;
    }}
    .mobile-nav-title{{
        font-size:.78rem;
        color:#6f6980;
        font-weight:800;
        margin:0 0 7px;
    }}
    @media(max-width:900px){{
        .features,.quick-grid{{grid-template-columns:1fr}}
        .logo-wrap{{height:auto}}
        .block-container{{padding-left:1rem!important;padding-right:1rem!important;padding-top:.8rem!important}}
        [data-testid="stSidebar"]{{display:none!important}}
        [data-testid="collapsedControl"]{{display:none!important}}
        .topbar{{padding:12px 16px}}
        .brand{{font-size:.96rem}}
        .brand span{{font-size:.69rem}}
        div[data-testid="stRadio"] div[role="radiogroup"]{{
            display:grid!important;
            grid-template-columns:1fr!important;
            gap:8px!important;
        }}
        div[data-testid="stRadio"] div[role="radiogroup"] label{{
            width:100%!important;
            margin:0!important;
            min-height:46px!important;
            display:flex!important;
            align-items:center!important;
            justify-content:flex-start!important;
            padding:.55rem .8rem!important;
        }}
    }}

    @media(max-width:900px){{
        h1{{font-size:2rem!important;line-height:1.15!important}}
        h2{{font-size:1.65rem!important;line-height:1.2!important}}
        [data-testid="stMetric"]{{padding:.65rem!important}}
        [data-testid="stMetricValue"]{{font-size:2rem!important}}
        .block-container{{padding-top:.5rem!important}}
    }}

    .review-selector-title{{
        font-size:1.35rem;
        font-weight:900;
        line-height:1.35;
        color:#292536;
        margin:1.15rem 0 .55rem;
        letter-spacing:.01em;
    }}
    @media(max-width:900px){{
        .review-selector-title{{
            font-size:1.25rem;
            margin-top:1rem;
        }}
    }}
    {login_css}
    </style>''', unsafe_allow_html=True)


def topbar(language_selector=False):
    c1, c2 = st.columns([5.4, 1.15], vertical_alignment="center")
    with c1:
        st.markdown('''<div class="topbar" style="margin-bottom:0"><div class="brand">亞洲大學心理學系<span>Department of Psychology, Asia University</span></div><div class="language-row"><span class="lang-caption">AU-PCRS</span></div></div>''', unsafe_allow_html=True)
    with c2:
        if language_selector:
            st.markdown(
                '<div style="font-size:0.95rem;font-weight:600;color:#3b3746;margin:0 0 0.35rem 0.15rem;line-height:1.2">語言選擇 / <strong>Select Language</strong></div>',
                unsafe_allow_html=True,
            )
            language = st.selectbox("語言 / Language", ["中文", "English"], index=0 if st.session_state.language == "中文" else 1, label_visibility="collapsed")
            if language != st.session_state.language:
                st.session_state.language = language
                st.rerun()
        else:
            st.markdown('<div style="height:47px;display:flex;align-items:center;justify-content:center;border:1px solid #e5def8;border-radius:14px;background:#fff;color:#3c1aa5;font-weight:800">中文 / English</div>', unsafe_allow_html=True)
    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)


def _set_public_page(page_name, message=""):
    st.session_state.public_page = page_name
    st.session_state.portal_message = message
    st.rerun()


def _availability_rows(query_date, query_room, language="中文"):
    course_blocks = get_course_blocks(str(query_date), query_room)
    bookings = get_bookings_by_date_room(
        str(query_date),
        query_room,
        status=None,
    )

    result = []
    for start_time, end_time in SLOTS:
        status_zh = "可借用"
        status_en = "Available"
        detail = ""

        # Formal course schedules have the highest priority.
        for item in course_blocks:
            course_start = str(item["start_time"])[:5]
            course_end = str(item["end_time"])[:5]
            if start_time < course_end and end_time > course_start:
                status_zh = "課程使用中"
                status_en = "Class Scheduled"
                detail = item.get("course_name") or "正式課程"
                break

        # Only check reservations if no course occupies the slot.
        if status_zh == "可借用":
            for item in bookings:
                booking_start = str(item["start_time"])[:5]
                booking_end = str(item["end_time"])[:5]
                if start_time < booking_end and end_time > booking_start:
                    booking_status = item.get("status")

                    if booking_status == "待審核":
                        status_zh = "借用審核中"
                        status_en = "Pending Review"
                        detail = "申請已送出，等待管理員審核"
                    elif booking_status == "已核准":
                        status_zh = "已借用"
                        status_en = "Reserved"
                        detail = item.get("reason") or "教室借用"
                    else:
                        # 已退回、已取消或其他非有效狀態不占用時段。
                        continue
                    break

        result.append({
            "時間" if language == "中文" else "Time": f"{start_time}–{end_time}",
            "狀態" if language == "中文" else "Status":
                status_zh if language == "中文" else status_en,
            "說明" if language == "中文" else "Details": detail,
        })

    return result



def _secret_value(key, default=""):
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return str(os.getenv(key, default))


def email_notification_enabled():
    return _secret_value("EMAIL_ENABLED", "false").strip().lower() in {"1","true","yes","on"}


def send_system_email(recipient, subject, body):
    if not recipient or not valid_email(recipient):
        return False, "申請者未提供有效電子郵件。"
    if not email_notification_enabled():
        return False, "電子郵件通知尚未啟用。"

    host = _secret_value("EMAIL_SMTP_HOST", "smtp.gmail.com")
    port = int(_secret_value("EMAIL_SMTP_PORT", "587"))
    username = _secret_value("EMAIL_USERNAME")
    password = _secret_value("EMAIL_PASSWORD")
    sender = _secret_value("EMAIL_FROM", username)
    sender_name = _secret_value("EMAIL_FROM_NAME", "亞洲大學心理學系專業教室借用系統")
    use_ssl = _secret_value("EMAIL_USE_SSL", "false").lower() in {"1","true","yes","on"}

    msg = EmailMessage()
    msg["From"] = f"{sender_name} <{sender}>"
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        context = ssl.create_default_context()
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=20) as smtp:
                if username:
                    smtp.login(username, password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=20) as smtp:
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
                if username:
                    smtp.login(username, password)
                smtp.send_message(msg)
        return True, "電子郵件已寄出。"
    except Exception as exc:
        return False, f"電子郵件寄送失敗：{exc}"


def build_review_email(booking, decision, review_note=""):
    approved = decision == "已核准"
    subject = (
        f"【AU-PCRS】教室借用申請已核准／Reservation Approved ({booking['booking_id']})"
        if approved else
        f"【AU-PCRS】教室借用申請未核准／Reservation Not Approved ({booking['booking_id']})"
    )
    zh = "已核准" if approved else "未核准／已退回"
    en = "Approved" if approved else "Not Approved / Returned"
    note = review_note.strip() or "無／None"
    body = f"""您好 {booking['applicant_name']}：

您的專業教室借用申請審查結果如下：
申請編號：{booking['booking_id']}
審查結果：{zh}
借用日期：{booking['booking_date']}
借用教室：{booking['room']}
借用時間：{str(booking['start_time'])[:5]}–{str(booking['end_time'])[:5]}
借用事由：{booking['reason']}
審核備註：{note}

Dear {booking['applicant_name']},

Application No.: {booking['booking_id']}
Review Result: {en}
Date: {booking['booking_date']}
Room: {booking['room']}
Time: {str(booking['start_time'])[:5]}–{str(booking['end_time'])[:5]}
Purpose: {booking['reason']}
Review Note: {note}

亞洲大學心理學系
Department of Psychology, Asia University
AU-PCRS
"""
    return subject, body



def build_cancel_email(booking, cancel_reason=""):
    subject = (
        f"【AU-PCRS】教室借用已取消／Reservation Cancelled "
        f"({booking['booking_id']})"
    )
    reason = cancel_reason.strip() or "無／None"
    body = f"""您好 {booking['applicant_name']}：

您的專業教室借用已由您本人取消：

申請編號：{booking['booking_id']}
借用日期：{booking['booking_date']}
借用教室：{booking['room']}
借用時間：{str(booking['start_time'])[:5]}–{str(booking['end_time'])[:5]}
借用事由：{booking['reason']}
取消原因：{reason}

Dear {booking['applicant_name']},

Your classroom reservation has been cancelled by you:

Application No.: {booking['booking_id']}
Date: {booking['booking_date']}
Room: {booking['room']}
Time: {str(booking['start_time'])[:5]}–{str(booking['end_time'])[:5]}
Purpose: {booking['reason']}
Cancellation Reason: {reason}

亞洲大學心理學系
Department of Psychology, Asia University
AU-PCRS
"""
    return subject, body


def notify_booking_cancelled(booking_id, cancel_reason=""):
    booking = get_booking_by_id(booking_id)
    if not booking:
        return False, "找不到借用申請資料。"
    subject, body = build_cancel_email(booking, cancel_reason)
    return send_system_email(booking.get("email"), subject, body)



def notify_booking_review(booking_id, decision, review_note=""):
    booking = get_booking_by_id(booking_id)
    if not booking:
        return False, "找不到借用申請資料。"
    subject, body = build_review_email(booking, decision, review_note)
    return send_system_email(booking.get("email"), subject, body)


@st.cache_resource(show_spinner=False)
def cached_initialize_database():
    return initialize_database_once()


@st.cache_resource(show_spinner=False)
def cached_ensure_admin_schema():
    return ensure_admin_schema_once()


@st.cache_data(ttl=60, show_spinner=False)
def cached_dashboard_counts():
    return get_dashboard_counts()


@st.cache_data(ttl=120, show_spinner=False)
def cached_database_health():
    return database_health_check()


@st.cache_data(ttl=120, show_spinner=False)
def cached_active_period():
    return get_active_open_period()


@st.cache_data(ttl=120, show_spinner=False)
def cached_active_periods():
    return get_active_open_periods()


@st.cache_data(ttl=120, show_spinner=False)
def cached_active_period_for_date(booking_date):
    return get_active_period_for_date(booking_date)

@st.cache_data(ttl=60, show_spinner=False)
def cached_course_blocks_by_semester(semester):
    return get_course_blocks_by_semester(semester)



@st.cache_data(ttl=120, show_spinner=False)
def cached_all_open_periods():
    return get_all_open_periods()


@st.cache_data(ttl=60, show_spinner=False)
def cached_course_semesters():
    return get_course_semesters()


@st.cache_data(ttl=45, show_spinner=False)
def cached_authorized_users():
    return get_all_authorized_users()


@st.cache_data(ttl=30, show_spinner=False)
def cached_recent_bookings(limit=300):
    return get_recent_bookings(limit)


@st.cache_data(ttl=30, show_spinner=False)
def cached_my_bookings(identification_code, limit=500):
    return get_bookings_by_applicant(identification_code, limit)


@st.cache_data(ttl=30, show_spinner=False)
def cached_my_booking_counts(identification_code):
    return get_applicant_booking_counts(identification_code)


@st.cache_data(ttl=30, show_spinner=False)
def cached_audit_logs(limit=300):
    return get_audit_logs(limit)


@st.cache_data(ttl=120, show_spinner=False)
def cached_announcements(active_only=True):
    if active_only:
        return get_active_announcements(limit=100)
    return get_all_announcements(limit=500)


@st.cache_data(ttl=120, show_spinner=False)
def cached_announcement_counts():
    return get_announcement_counts()


@st.cache_data(ttl=15, show_spinner=False)
def cached_pending_bookings(limit=500):
    return get_pending_bookings(limit)


@st.cache_data(ttl=60, show_spinner=False)
def cached_auto_approve_setting():
    return get_setting_bool("auto_approve_bookings", False)


def clear_data_cache():
    st.cache_data.clear()


def clear_announcement_cache():
    """Clear only announcement-related cached functions."""
    cached_announcements.clear()
    cached_announcement_counts.clear()


def render_public_schedule():
    topbar(language_selector=True)
    p = PORTAL_TEXT[st.session_state.language]
    st.markdown(f'<div class="public-shell"><div class="public-title">{p["schedule_page"]}</div><div class="public-sub">{p["schedule_page_sub"]}</div></div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left: query_date = st.date_input(p["date"], value=date.today(), key="public_schedule_date")
    with right: query_room = st.selectbox(p["room"], ROOMS, key="public_schedule_room")
    frame = pd.DataFrame(_availability_rows(query_date, query_room, st.session_state.language))
    st.dataframe(frame, use_container_width=True, hide_index=True)
    status_col = p["status_col"]
    a,b,c = st.columns(3)
    a.metric(p["available"], int((frame[status_col] == p["available"]).sum()))
    b.metric(p["course"], int((frame[status_col] == p["course"]).sum()))
    c.metric(p["reserved"], int((frame[status_col] == p["reserved"]).sum()))
    if st.button(p["back"], use_container_width=True, key="back_schedule"):
        _set_public_page("login")
    return None


def render_public_announcements():
    topbar(language_selector=True)
    lang = st.session_state.language
    p = PORTAL_TEXT[lang]
    st.markdown(
        f'<div class="public-shell"><div class="public-title">{p["notice_page"]}</div>'
        f'<div class="public-sub">{p["notice_page_sub"]}</div></div>',
        unsafe_allow_html=True,
    )

    active_periods = cached_active_periods()
    if active_periods:
        active_text = "；".join(
            f"{period['semester']}｜"
            f"{period['start_date']}～{period['end_date']}"
            for period in active_periods
        )
        if lang == "English":
            st.success(f"Active Periods: {active_text}")
        else:
            st.success(f"目前啟用期間：{active_text}")
    else:
        if lang == "English":
            st.warning("No classroom reservation period is currently active.")
        else:
            st.warning("目前沒有啟用中的教室借用期間。")

    notices = cached_announcements(True)
    if notices:
        for item in notices:
            title = item.get("title_en") if lang == "English" else item.get("title_zh")
            content = item.get("content_en") if lang == "English" else item.get("content_zh")
            title = title or item.get("title_zh") or "Announcement"
            content = content or item.get("content_zh") or ""
            category = item.get("category") or ""
            st.markdown(
                f'<div class="notice-card"><b>{category}｜{title}</b>'
                f'<p>{content}</p></div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("No current announcements." if lang == "English" else "目前沒有其他公告。")

    if lang == "English":
        st.markdown(
            '<div class="notice-card"><b>Reservation Date Rule</b>'
            '<p>Faculty and students may reserve classrooms from the day after the application date (N+1).</p></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="notice-card"><b>借用日期規則</b>'
            '<p>教師及學生僅能申請送出當日 N+1 日起的教室時段。</p></div>',
            unsafe_allow_html=True,
        )

    if st.button(p["back"], use_container_width=True, key="back_notice"):
        _set_public_page("login")
    return None


def render_public_guide():
    topbar(language_selector=True)
    lang = st.session_state.language
    p = PORTAL_TEXT[lang]
    st.markdown(
        f'<div class="public-shell"><div class="public-title">{p["guide_page"]}</div>'
        f'<div class="public-sub">{p["guide_page_sub"]}</div></div>',
        unsafe_allow_html=True,
    )
    if lang == "English":
        tab1, tab2, tab3 = st.tabs(["Faculty / Students", "Administrators", "FAQ"])
        with tab1:
            st.markdown("""
### Reservation Steps
1. Select Faculty or Student and enter your employee ID or student ID.
2. Select a date, classroom, start time, and end time.
3. Enter your phone number, email, and purpose.
4. The system checks course and reservation conflicts automatically.
5. Save the reservation number after submission.
            """)
        with tab2:
            st.markdown("""
### Administrative Functions
- Import authorized rosters.
- Configure reservation periods.
- Import course schedules.
- View, export, modify, and cancel reservations.
- Review audit logs and database status.
            """)
        with tab3:
            st.markdown("""
**Unable to log in?**  
Confirm the role and check that your ID is in the authorized roster.

**Administrator password issue?**  
Contact psychology@asia.edu.tw.
            """)
    else:
        tab1, tab2, tab3 = st.tabs(["教師／學生", "管理員", "常見問題"])
        with tab1:
            st.markdown("""
### 教室借用步驟
1. 選擇教師或學生身分並輸入職編／學號。
2. 選擇日期、教室及起訖時間。
3. 填寫聯絡資訊與借用事由。
4. 系統自動檢查衝堂。
5. 保存申請完成後的借用編號。
            """)
        with tab2:
            st.markdown("""
### 管理端主要功能
- 匯入授權名冊。
- 設定借用期間。
- 匯入正式課表。
- 查看、匯出、修改及取消借用。
- 查閱操作紀錄。
            """)
        with tab3:
            st.markdown("""
**無法登入怎麼辦？**  
請確認身分與職編／學號是否已匯入授權名冊。

**管理員密碼問題？**  
請聯絡 psychology@asia.edu.tw。
            """)
    if st.button(p["back"], use_container_width=True, key="back_guide"):
        _set_public_page("login")
    return None


def render_public_news():
    topbar(language_selector=True)
    lang=st.session_state.language; p=PORTAL_TEXT[lang]
    st.markdown(f'<div class="public-shell"><div class="public-title">{p["news_page"]}</div><div class="public-sub">{p["news_page_sub"]}</div></div>', unsafe_allow_html=True)
    html = '<div class="notice-card"><b>V8.9 Full Bilingual Portal Edition</b><p>Complete English localization for homepage actions, login controls, and public pages. Updated the department contact email and removed the forgot-password option.</p></div>' if lang == "English" else '<div class="notice-card"><b>V8.9 Full Bilingual Portal Edition</b><p>首頁功能、登入表單與公開資訊頁面完整支援英文切換；更新系辦聯絡信箱並移除忘記密碼選項。</p></div>'
    st.markdown(html, unsafe_allow_html=True)
    if st.button(p["back"], use_container_width=True, key="back_news"):
        _set_public_page("login")
    return None


def login_page():
    topbar(language_selector=True)
    lang=st.session_state.language; p=PORTAL_TEXT[lang]
    portal_message=st.session_state.pop("portal_message", "")
    if portal_message:
        st.info(portal_message)
    left,right=st.columns([1.2,.86], gap="large", vertical_alignment="top")
    with left:
        logo_uri=image_data_uri(PSY_LOGO)
        logo_html=f'<div class="logo-wrap"><img class="brand-logo" src="{logo_uri}" alt="Department of Psychology logo"></div>' if logo_uri else '<div class="logo-wrap"><div class="logo-fallback">Ψ</div></div>'
        st.markdown(logo_html+f'<div class="hero"><div class="eyebrow">AU-PCRS · PROFESSIONAL ADMINISTRATIVE PORTAL</div><div class="t1">{p["dept"]}</div><div class="t2">{p["system"]}</div><div class="sub">{p["subtitle"]}</div><div class="desc">{p["description"]}</div></div>', unsafe_allow_html=True)
        f1,f2,f3=st.columns(3)
        with f1:
            if st.button(f'▣  {p["reserve_title"]}\n\n{p["reserve_sub"]}', use_container_width=True, key="feature_reserve"): _set_public_page("login",p["reserve_message"])
        with f2:
            if st.button(f'⌕  {p["query_title"]}\n\n{p["query_sub"]}', use_container_width=True, key="feature_query"): _set_public_page("schedule")
        with f3:
            if st.button(f'⚙  {p["admin_title"]}\n\n{p["admin_sub"]}', use_container_width=True, key="feature_admin"):
                st.session_state.preferred_role="管理員"; _set_public_page("login",p["admin_message"])
    with right:
        with st.container(border=True):
            st.markdown(f'<div class="login-title">{p["login_title"]}</div><div class="login-caption">{p["login_caption"]}</div><div class="rule"></div>', unsafe_allow_html=True)
            internal_roles=["教師","學生","管理員"]; display_roles=[p["faculty"],p["student"],p["admin"]]
            preferred=st.session_state.pop("preferred_role","教師"); default_index=internal_roles.index(preferred) if preferred in internal_roles else 0
            with st.form("login", clear_on_submit=False):
                display_role=st.radio(p["role"],display_roles,horizontal=True,index=default_index)
                role=internal_roles[display_roles.index(display_role)]; is_admin=role=="管理員"
                cred=st.text_input(p["admin_password"] if is_admin else p["account_label"], type="password" if is_admin else "default", placeholder=p["admin_password_placeholder"] if is_admin else p["account_placeholder"])
                st.checkbox(p["remember"])
                submitted=st.form_submit_button(p["login"], use_container_width=True)
            st.link_button(p["contact"], "mailto:psychology@asia.edu.tw?subject=AU-PCRS%20System%20Support", use_container_width=True)
            if submitted:
                if not cred.strip(): st.error(p["empty"])
                elif is_admin:
                    if cred==admin_password():
                        st.session_state.user={"user_type":"管理員","name":"Administrator","identification_code":"ADMIN","email":""}; st.session_state.admin=True; st.rerun()
                    else: st.error(p["bad_admin"])
                else:
                    user=verify_authorized_user_by_code(role,cred)
                    if user: st.session_state.user=user; st.session_state.admin=False; st.rerun()
                    else: st.error(p["bad_user"])
            st.markdown(f'<div class="privacy">{p["privacy"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="portal-label">{p["public_label"]}</div>', unsafe_allow_html=True)
    q1,q2,q3,q4=st.columns(4)
    with q1:
        if st.button(f'▦  {p["schedule_title"]}\n\n{p["schedule_sub"]}', use_container_width=True, key="quick_schedule"): _set_public_page("schedule")
    with q2:
        if st.button(f'◉  {p["notice_title"]}\n\n{p["notice_sub"]}', use_container_width=True, key="quick_notice"): _set_public_page("announcements")
    with q3:
        if st.button(f'▤  {p["guide_title"]}\n\n{p["guide_sub"]}', use_container_width=True, key="quick_guide"): _set_public_page("guide")
    with q4:
        if st.button(f'▥  {p["news_title"]}\n\n{p["news_sub"]}', use_container_width=True, key="quick_news"): _set_public_page("news")
    copyright_text="© 2026 Department of Psychology, Asia University" if lang=="English" else "© 2026 亞洲大學心理學系"
    st.markdown(f'<div class="footer-note">AU-PCRS V10.29 Active Periods Banner Fix Edition ｜ {copyright_text}</div>', unsafe_allow_html=True)
    return None



def render_dashboard() -> None:
    """Mobile-first dashboard with optional statistics."""
    lang = st.session_state.language
    is_english = lang == "English"

    st.markdown("## Smart Dashboard" if is_english else "## 智慧儀表板 / Dashboard")
    st.info(
        "Use the function menu to reserve or check a classroom. "
        "Statistics are loaded only when requested."
        if is_english else
        "請使用功能選單進行教室借用或查詢。為縮短手機等待時間，統計資料改為需要時再載入。"
    )

    active_periods = cached_active_periods()
    if active_periods:
        active_text = "；".join(
            f"{period['semester']}｜"
            f"{period['start_date']}～{period['end_date']}"
            for period in active_periods
        )
        st.success(
            f"Active Periods: {active_text}"
            if is_english else
            f"目前啟用期間：{active_text}"
        )

    load_stats = st.toggle(
        "Load dashboard statistics" if is_english else "載入儀表板統計資料",
        value=False,
        key="load_dashboard_stats",
    )
    if not load_stats:
        return None

    with st.spinner("Loading..." if is_english else "正在載入統計資料…"):
        counts = cached_dashboard_counts()

    a, b = st.columns(2)
    a.metric("Faculty" if is_english else "教師 Faculty", counts["teachers"])
    b.metric("Students" if is_english else "學生 Students", counts["students"])
    c, d = st.columns(2)
    c.metric(
        "Active Reservations" if is_english else "進行中借用 Active",
        counts["active_bookings"],
    )
    d.metric("Rooms" if is_english else "專業教室 Rooms", len(ROOMS))
    return None


def reserve():
    user = st.session_state.user
    lang = st.session_state.language
    is_english = lang == "English"

    # Build valid date windows from every active period.
    windows = reservation_date_windows()
    if not windows:
        st.warning(
            "There is currently no active reservation period available."
            if is_english else
            "目前沒有可借用的開放期間。"
        )
        return None

    earliest_date = min(w["earliest_date"] for w in windows)
    latest_date = max(w["end_date"] for w in windows)

    conflict_notice = st.session_state.pop("booking_conflict_notice", None)
    if conflict_notice:
        st.error(conflict_notice)

    receipt = st.session_state.pop("booking_receipt", None)
    if receipt:
        if receipt["status"] == "已核准":
            st.success(
                f"Application approved. Reservation No.: {receipt['booking_id']}"
                if is_english else
                f"申請已成功核准，借用編號：{receipt['booking_id']}"
            )
        else:
            st.success(
                f"Application submitted and pending review. Application No.: {receipt['booking_id']}"
                if is_english else
                f"申請已成功送出，待管理員審核。申請編號：{receipt['booking_id']}"
            )

    st.markdown("## Reserve a Classroom" if is_english else "## 我要借教室 / Reserve")
    st.info(
        f"Applicant: {user['name']} ({user['user_type']})"
        if is_english else
        f"登入者：{user['name']}（{user['user_type']}）"
    )
    period_lines = []
    for window in windows:
        rule_text = (
            "system opening date"
            if window["rule"] == "opening_date" and is_english
            else "系統開放起始日"
            if window["rule"] == "opening_date"
            else "N+1"
        )
        period_lines.append(
            f"{window['semester']}："
            f"{window['earliest_date']}～{window['end_date']}（{rule_text}）"
        )

    st.caption(
        ("Available periods: " if is_english else "可借用期間：")
        + "；".join(period_lines)
    )

    with st.form("booking"):
        left, right = st.columns(2)
        with left:
            booking_date = st.date_input(
                "Reservation Date" if is_english else "借用日期",
                value=earliest_date,
                min_value=earliest_date,
                max_value=latest_date,
            )
            room = st.selectbox("Classroom" if is_english else "教室", ROOMS)
            start_time = st.selectbox("Start Time" if is_english else "開始時間", [x for x, _ in SLOTS])
            end_time = st.selectbox("End Time" if is_english else "結束時間", [x for _, x in SLOTS])
        with right:
            phone = st.text_input("Mobile Phone" if is_english else "聯絡手機")
            email = st.text_input("Email", value=user.get("email") or "")
            reason = st.text_area("Purpose" if is_english else "借用事由", height=160)
        submitted = st.form_submit_button(
            "Submit Application" if is_english else "送出申請",
            use_container_width=True,
        )

    if submitted:
        st.session_state.pop("booking_receipt", None)
        st.session_state.pop("booking_conflict_notice", None)
        matched_window = match_reservation_window(booking_date)
        if not matched_window:
            st.error(
                "The selected date is outside all active reservation periods, "
                "or is earlier than that period's earliest reservable date."
                if is_english else
                "所選日期不在任何已啟用的借用期間，或尚未達該期間最早可借用日期。"
            )
            return
        if not phone.strip() or not email.strip() or not reason.strip():
            st.error("Please complete all required fields." if is_english else "請完整填寫必填欄位。")
            return
        if not valid_phone(phone) or not valid_email(email) or start_time >= end_time:
            st.error("Invalid input format." if is_english else "輸入格式不正確。")
            return

        course_conflict = get_course_conflict(
            str(booking_date),
            room,
            start_time,
            end_time,
        )
        if course_conflict:
            st.error(
                (
                    f"Course schedule conflict: {course_conflict['detail']}. "
                    "This classroom is occupied by a scheduled course and cannot be reserved."
                )
                if is_english else
                (
                    f"正式課程時段衝突：{course_conflict['detail']}。"
                    "此時段已有匯入之正式課程，不開放借用。"
                )
            )
            return

        conflict = check_booking_conflict(
            str(booking_date),
            room,
            start_time,
            end_time,
        )
        if conflict:
            st.session_state["booking_conflict_notice"] = (
                f"Duplicate reservation / Time conflict: {conflict['detail']}. "
                "This time slot is already reserved. Please choose another date or time."
                if is_english else
                f"重複借用／時段衝突：{conflict['detail']}。"
                "此時段已有待審核或已核准案件，請選擇其他日期或時間。"
            )
            st.rerun()

        try:
            booking_id, booking_status, was_existing = create_booking(
                str(booking_date),
                room,
                start_time,
                end_time,
                user["user_type"],
                user["name"],
                user["identification_code"],
                phone,
                email,
                reason,
            )
        except ValueError as exc:
            st.session_state["booking_conflict_notice"] = (
                f"Duplicate reservation / Time conflict: {exc}. "
                "Please choose another date or time."
                if is_english else
                f"重複借用／時段衝突：{exc}。"
                "此時段已有待審核或已核准案件，請選擇其他日期或時間。"
            )
            st.rerun()

        clear_data_cache()
        st.session_state.pop("booking_conflict_notice", None)
        st.session_state["booking_receipt"] = {
            "booking_id": booking_id,
            "status": booking_status,
        }
        st.rerun()



def my_reservations():
    user = st.session_state.user
    lang = st.session_state.language
    is_english = lang == "English"
    identification_code = user.get("identification_code")

    if "my_booking_cancel_notice" in st.session_state:
        st.success(st.session_state.pop("my_booking_cancel_notice"))
    if "my_booking_cancel_email_warning" in st.session_state:
        st.warning(st.session_state.pop("my_booking_cancel_email_warning"))

    st.markdown(
        "## My Reservations"
        if is_english else
        "## 我的借用紀錄 / My Reservations"
    )
    st.caption(
        f"Applicant: {user['name']}｜ID: {identification_code}"
        if is_english else
        f"申請人：{user['name']}｜識別碼：{identification_code}"
    )

    counts = cached_my_booking_counts(identification_code)
    c1, c2 = st.columns(2)
    c1.metric("Pending Review" if is_english else "待審核", counts["pending"])
    c2.metric("Approved" if is_english else "已核准", counts["approved"])
    c3, c4 = st.columns(2)
    c3.metric("Returned" if is_english else "已退回", counts["returned"])
    c4.metric("Cancelled" if is_english else "已取消", counts["cancelled"])

    rows = cached_my_bookings(identification_code, 500)
    if not rows:
        st.info(
            "No reservation records were found."
            if is_english else
            "目前查無個人借用紀錄。"
        )
        return None

    today = date.today()
    cancellable_rows = []
    for record in rows:
        record_date = record.get("booking_date")
        if isinstance(record_date, str):
            try:
                record_date = date.fromisoformat(record_date[:10])
            except Exception:
                record_date = None

        if (
            record.get("status") in {"待審核", "已核准"}
            and (record_date is None or record_date >= today)
        ):
            cancellable_rows.append(record)

    st.markdown(
        "### Cancellable Reservations"
        if is_english else
        "### 可取消借用案件 / Cancellable Reservations"
    )

    if not cancellable_rows:
        st.info(
            "There are currently no reservations that can be cancelled."
            if is_english else
            "目前沒有可自行取消的借用案件。"
        )
    else:
        cancel_labels = {
            record["booking_id"]: (
                f'{record["booking_date"]}｜{record["room"]}｜'
                f'{str(record["start_time"])[:5]}–{str(record["end_time"])[:5]}｜'
                f'{"Pending Review" if record["status"] == "待審核" else "Reserved"}'
                if is_english else
                f'{record["booking_date"]}｜{record["room"]}｜'
                f'{str(record["start_time"])[:5]}–{str(record["end_time"])[:5]}｜'
                f'{"借用審核中" if record["status"] == "待審核" else "已借用"}'
            )
            for record in cancellable_rows
        }

        cancel_booking_id = st.selectbox(
            "Select a reservation to cancel"
            if is_english else
            "選擇要取消的借用案件",
            list(cancel_labels.keys()),
            format_func=lambda value: cancel_labels[value],
            key="visible_cancel_booking_selector",
        )
        cancel_record = next(
            record for record in cancellable_rows
            if record["booking_id"] == cancel_booking_id
        )

        st.caption(
            f"Application No.: {cancel_booking_id}"
            if is_english else
            f"申請編號：{cancel_booking_id}"
        )

        cancel_reason_quick = st.text_area(
            "Cancellation Reason"
            if is_english else
            "取消原因",
            key=f"visible_cancel_reason_{cancel_booking_id}",
        )
        confirm_cancel_quick = st.checkbox(
            "I confirm that I want to cancel this reservation."
            if is_english else
            "我確認要取消此筆借用申請",
            key=f"visible_cancel_confirm_{cancel_booking_id}",
        )

        if st.button(
            "Cancel Reservation"
            if is_english else
            "確認取消借用",
            type="primary",
            use_container_width=True,
            key=f"visible_cancel_button_{cancel_booking_id}",
        ):
            if not cancel_reason_quick.strip():
                st.error(
                    "Please enter a cancellation reason."
                    if is_english else
                    "請填寫取消原因。"
                )
                return None
            if not confirm_cancel_quick:
                st.error(
                    "Please confirm cancellation first."
                    if is_english else
                    "請先勾選取消確認。"
                )
                return None

            try:
                cancel_booking_by_applicant(
                    cancel_booking_id,
                    identification_code,
                    cancel_reason_quick.strip(),
                )
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))
                return None

            if email_notification_enabled():
                email_ok, email_message = notify_booking_cancelled(
                    cancel_booking_id,
                    cancel_reason_quick.strip(),
                )
                if not email_ok:
                    st.session_state["my_booking_cancel_email_warning"] = email_message

            clear_data_cache()
            st.session_state["my_booking_cancel_notice"] = (
                "Reservation cancelled successfully."
                if is_english else
                "借用已成功取消，該時段已重新釋放。"
            )
            st.rerun()

    st.divider()

    status_options = (
        ["All", "Pending Review", "Approved", "Returned", "Cancelled"]
        if is_english else
        ["全部", "待審核", "已核准", "已退回", "已取消"]
    )
    selected_status = st.selectbox(
        "Status" if is_english else "狀態篩選",
        status_options,
        key="my_booking_status_filter",
    )

    date_filter = st.radio(
        "Date Range" if is_english else "日期範圍",
        (
            ["All", "Upcoming", "Past"]
            if is_english else
            ["全部", "未來借用", "過去紀錄"]
        ),
        horizontal=True,
        key="my_booking_date_filter",
    )

    status_map = {
        "Pending Review": "待審核",
        "Approved": "已核准",
        "Returned": "已退回",
        "Cancelled": "已取消",
    }
    selected_db_status = status_map.get(selected_status, selected_status)

    filtered = []
    today = date.today()
    for item in rows:
        item_date = item.get("booking_date")
        if isinstance(item_date, str):
            try:
                item_date = date.fromisoformat(item_date[:10])
            except Exception:
                item_date = None

        if selected_status not in {"全部", "All"}:
            if item.get("status") != selected_db_status:
                continue

        if date_filter in {"未來借用", "Upcoming"}:
            if not item_date or item_date < today:
                continue
        elif date_filter in {"過去紀錄", "Past"}:
            if not item_date or item_date >= today:
                continue

        filtered.append(item)

    if not filtered:
        st.info(
            "No records match the selected filters."
            if is_english else
            "目前沒有符合篩選條件的紀錄。"
        )
        return None

    display_rows = []
    status_label = {
        "待審核": "借用審核中" if not is_english else "Pending Review",
        "已核准": "已借用" if not is_english else "Reserved",
        "已退回": "已退回" if not is_english else "Returned",
        "已取消": "已取消" if not is_english else "Cancelled",
    }

    for item in filtered:
        display_rows.append({
            "申請編號" if not is_english else "Application No.":
                item.get("booking_id"),
            "日期" if not is_english else "Date":
                item.get("booking_date"),
            "時間" if not is_english else "Time":
                f"{str(item.get('start_time'))[:5]}–{str(item.get('end_time'))[:5]}",
            "教室" if not is_english else "Room":
                item.get("room"),
            "狀態" if not is_english else "Status":
                status_label.get(item.get("status"), item.get("status")),
            "借用事由" if not is_english else "Purpose":
                item.get("reason"),
            "審核備註" if not is_english else "Review Note":
                item.get("review_note") or "",
            "審核時間" if not is_english else "Reviewed At":
                item.get("reviewed_at") or "",
        })

    st.dataframe(
        pd.DataFrame(display_rows),
        use_container_width=True,
        hide_index=True,
    )

    selectable = {
        item["booking_id"]: item
        for item in filtered
        if item.get("booking_id")
    }
    selected_id = st.selectbox(
        "查看詳細資料" if not is_english else "View Details",
        list(selectable.keys()),
        key="my_booking_detail",
    )
    item = selectable[selected_id]

    with st.expander(
        "借用申請詳細資料" if not is_english else "Reservation Details",
        expanded=False,
    ):
        st.markdown(
            f"**{'申請編號' if not is_english else 'Application No.'}：** "
            f"{item.get('booking_id')}  \n"
            f"**{'申請日期' if not is_english else 'Submitted At'}：** "
            f"{item.get('created_at')}  \n"
            f"**{'借用日期' if not is_english else 'Reservation Date'}：** "
            f"{item.get('booking_date')}  \n"
            f"**{'教室' if not is_english else 'Room'}：** "
            f"{item.get('room')}  \n"
            f"**{'時間' if not is_english else 'Time'}：** "
            f"{str(item.get('start_time'))[:5]}–{str(item.get('end_time'))[:5]}  \n"
            f"**{'狀態' if not is_english else 'Status'}：** "
            f"{status_label.get(item.get('status'), item.get('status'))}  \n"
            f"**{'借用事由' if not is_english else 'Purpose'}：** "
            f"{item.get('reason')}  \n"
            f"**{'審核備註' if not is_english else 'Review Note'}：** "
            f"{item.get('review_note') or '—'}"
        )


    st.download_button(
        "下載個人借用紀錄 Excel"
        if not is_english else
        "Download My Reservations",
        xlsx(display_rows, "我的借用紀錄"),
        f"my_reservations_{identification_code}.xlsx",
        use_container_width=True,
    )
    return None


def query():
    st.markdown("## 教室查詢 / Availability")
    left, right = st.columns(2)
    with left:
        query_date = st.date_input("日期", value=date.today(), key="qd")
    with right:
        query_room = st.selectbox("教室", ROOMS, key="qr")
    st.dataframe(
        pd.DataFrame(_availability_rows(query_date, query_room, st.session_state.language)),
        use_container_width=True,
        hide_index=True,
    )



def normalize_roster_record(record):
    data = dict(record or {})
    return {
        "user_type": data.get("user_type") or data.get("role") or "",
        "name": data.get("name") or data.get("full_name") or "",
        "identification_code": (
            data.get("identification_code")
            or data.get("student_id")
            or data.get("faculty_id")
            or data.get("staff_id")
            or ""
        ),
        "email": data.get("email") or data.get("Email") or "",
        "status": data.get("status") or "啟用",
    }


def roster_search_text(record):
    item = normalize_roster_record(record)
    return (
        f"{item['name']} "
        f"{item['identification_code']} "
        f"{item['email']}"
    ).lower()


def reservation_date_windows(today=None):
    """
    Return valid teacher/student date windows for all active periods.

    Before a period begins: earliest = that period's opening date.
    During a period: earliest = today + 1 day (N+1).
    Ended periods are ignored.
    """
    today = today or date.today()
    windows = []

    for period in cached_active_periods():
        start = period["start_date"]
        end = period["end_date"]

        if isinstance(start, str):
            start = date.fromisoformat(start[:10])
        if isinstance(end, str):
            end = date.fromisoformat(end[:10])

        if today > end:
            continue

        if today < start:
            earliest = start
            rule = "opening_date"
        else:
            earliest = today + timedelta(days=1)
            rule = "n_plus_1"

        if earliest <= end:
            windows.append({
                "semester": period["semester"],
                "start_date": start,
                "end_date": end,
                "earliest_date": earliest,
                "rule": rule,
            })

    return windows


def match_reservation_window(booking_date):
    booking_day = (
        booking_date
        if isinstance(booking_date, date)
        else date.fromisoformat(str(booking_date)[:10])
    )

    for window in reservation_date_windows():
        if window["earliest_date"] <= booking_day <= window["end_date"]:
            return window
    return None



def admin_page():
    st.markdown("## 管理員後台 / Administration")

    section = st.radio(
        "管理功能 / Administration Menu",
        ["儀表板", "公告管理", "名冊管理", "開放期間", "課表管理", "協助借用", "借用審核", "借用管理", "操作紀錄"],
        horizontal=True,
        key="admin_section",
    )

    schema_required_sections = {
        "公告管理", "名冊管理", "開放期間", "課表管理",
        "協助借用", "借用審核", "借用管理", "操作紀錄",
    }
    if section in schema_required_sections:
        try:
            with st.spinner("正在載入管理功能…"):
                cached_ensure_admin_schema()
        except Exception:
            st.error("管理功能初始化失敗，請稍後重新整理。")
            return None

    if section == "儀表板":
        st.caption("管理功能採延遲載入，僅讀取目前選擇的功能資料。")
        _ = render_dashboard()
        return None

    if section == "公告管理":
        st.markdown("### 系統公告管理 / Announcement Management")
        counts = cached_announcement_counts()
        c1, c2 = st.columns(2)
        c1.metric("公告總數", counts["total"])
        c2.metric("目前發布中", counts["active"])

        try:
            rows = cached_announcements(False)
        except Exception:
            st.error("公告資料讀取失敗，請重新啟動系統後再試。")
            return None

        mode = st.radio("作業", ["新增公告", "修改／刪除公告"], horizontal=True)
        categories = ["一般公告", "開放時間", "重要通知", "系統維護"]

        if mode == "新增公告":
            with st.form("announcement_create"):
                title_zh = st.text_input("中文標題")
                title_en = st.text_input("English Title")
                content_zh = st.text_area("中文內容", height=130)
                content_en = st.text_area("English Content", height=130)
                category = st.selectbox("公告類別", categories)
                c1, c2 = st.columns(2)
                with c1:
                    publish_start = st.date_input("公告開始日", value=date.today())
                with c2:
                    publish_end = st.date_input(
                        "公告結束日",
                        value=date.today() + timedelta(days=30),
                    )
                is_published = st.checkbox("立即發布", value=True)
                submitted = st.form_submit_button("新增公告", use_container_width=True)

            if submitted:
                if not title_zh.strip() or not content_zh.strip():
                    st.error("中文標題與中文內容為必填。")
                elif publish_start > publish_end:
                    st.error("公告結束日不得早於開始日。")
                else:
                    try:
                        announcement_id = create_announcement(
                            title_zh, content_zh, title_en, content_en,
                            category, publish_start, publish_end, is_published,
                        )
                        clear_announcement_cache()
                        st.success(f"公告已新增，編號：{announcement_id}")
                        st.rerun()
                    except Exception as exc:
                        st.error("公告新增失敗，請確認資料內容後再試；系統已使用新版公告資料表。")
                        st.caption(str(exc))
        else:
            if not rows:
                st.info("目前尚無公告。")
                return None

            labels = {
                row["id"]: f'#{row["id"]}｜{row.get("category","")}｜{row.get("title_zh","")}'
                for row in rows
            }
            selected_id = st.selectbox(
                "選擇公告",
                list(labels.keys()),
                format_func=lambda value: labels[value],
            )
            item = next(row for row in rows if row["id"] == selected_id)

            with st.form("announcement_edit"):
                title_zh = st.text_input("中文標題", value=item.get("title_zh") or "")
                title_en = st.text_input("English Title", value=item.get("title_en") or "")
                content_zh = st.text_area("中文內容", value=item.get("content_zh") or "", height=130)
                content_en = st.text_area("English Content", value=item.get("content_en") or "", height=130)
                category = st.selectbox(
                    "公告類別",
                    categories,
                    index=categories.index(item.get("category"))
                    if item.get("category") in categories else 0,
                )
                c1, c2 = st.columns(2)
                with c1:
                    publish_start = st.date_input(
                        "公告開始日",
                        value=item.get("publish_start") or date.today(),
                        key="edit_publish_start",
                    )
                with c2:
                    publish_end = st.date_input(
                        "公告結束日",
                        value=item.get("publish_end") or (date.today() + timedelta(days=30)),
                        key="edit_publish_end",
                    )
                is_published = st.checkbox(
                    "發布中",
                    value=bool(item.get("is_published")),
                )
                save = st.form_submit_button("儲存修改", use_container_width=True)

            if save:
                if not title_zh.strip() or not content_zh.strip():
                    st.error("中文標題與中文內容為必填。")
                elif publish_start > publish_end:
                    st.error("公告結束日不得早於開始日。")
                else:
                    update_announcement(
                        selected_id, title_zh, content_zh, title_en, content_en,
                        category, publish_start, publish_end, is_published,
                    )
                    clear_announcement_cache()
                    st.success("公告已更新。")
                    st.rerun()

            confirm_delete = st.checkbox("我確認要刪除此公告")
            if st.button("刪除公告", type="secondary", use_container_width=True):
                if not confirm_delete:
                    st.error("請先勾選刪除確認。")
                else:
                    delete_announcement(selected_id)
                    clear_announcement_cache()
                    st.warning("公告已刪除。")
                    st.rerun()

        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        return None

    if section == "名冊管理":
        if "roster_management_notice" in st.session_state:
            st.success(st.session_state.pop("roster_management_notice"))

        user_type = st.radio(
            "名冊類別",
            ["教師", "學生"],
            horizontal=True,
            key="roster_user_type",
        )

        upload = st.file_uploader(
            "Excel欄位：辨識碼、姓名、聯絡信箱、狀態",
            type=["xlsx"],
            key=f"roster_upload_{user_type}",
        )
        replace = st.checkbox(
            "覆蓋此類既有名冊",
            key=f"replace_roster_{user_type}",
        )

        if st.button(
            "匯入名冊",
            use_container_width=True,
            key=f"import_roster_{user_type}",
        ):
            if upload is None:
                st.error("請先選擇Excel檔案。")
            else:
                try:
                    result = import_authorized_users(
                        pd.read_excel(upload, dtype=str).fillna(""),
                        user_type,
                        replace,
                    )
                    clear_data_cache()
                    st.session_state["roster_management_notice"] = (
                        f"{user_type}名冊匯入完成：{result}"
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"匯入失敗：{exc}")

        all_rows = cached_authorized_users()
        rows = [
            row for row in all_rows
            if row.get("user_type") == user_type
        ]

        st.markdown(f"### 已匯入{user_type}名冊")
        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True,
            )
            st.caption(f"目前共 {len(rows)} 筆{user_type}名冊資料。")
        else:
            st.info(f"目前尚無已匯入的{user_type}名冊資料。")

        st.divider()
        st.markdown("### 刪除名冊資料")
        st.warning(
            "教師與學生名冊可分別刪除。"
            "刪除某一類名冊不會影響另一類名冊，也不會刪除借用紀錄、"
            "課表、公告或其他系統設定。"
        )

        delete_teacher_col, delete_student_col = st.columns(2)

        with delete_teacher_col:
            st.markdown("#### 教師名冊")
            confirm_delete_teachers = st.checkbox(
                "我確認要刪除所有教師名冊",
                key="confirm_delete_teacher_roster",
            )
            if st.button(
                "刪除所有教師名冊",
                use_container_width=True,
                key="delete_teacher_roster_button",
            ):
                if not confirm_delete_teachers:
                    st.error("請先勾選教師名冊刪除確認。")
                else:
                    deleted_count = delete_authorized_users_by_type("教師")
                    clear_data_cache()
                    st.session_state["roster_management_notice"] = (
                        f"已完成刪除教師名冊，共刪除 {deleted_count} 筆資料。"
                    )
                    st.rerun()

        with delete_student_col:
            st.markdown("#### 學生名冊")
            confirm_delete_students = st.checkbox(
                "我確認要刪除所有學生名冊",
                key="confirm_delete_student_roster",
            )
            if st.button(
                "刪除所有學生名冊",
                use_container_width=True,
                key="delete_student_roster_button",
            ):
                if not confirm_delete_students:
                    st.error("請先勾選學生名冊刪除確認。")
                else:
                    deleted_count = delete_authorized_users_by_type("學生")
                    clear_data_cache()
                    st.session_state["roster_management_notice"] = (
                        f"已完成刪除學生名冊，共刪除 {deleted_count} 筆資料。"
                    )
                    st.rerun()

        return None

    if section == "開放期間":
        if "open_period_notice" in st.session_state:
            st.success(st.session_state.pop("open_period_notice"))

        active_periods = cached_active_periods()
        if active_periods:
            active_text = "；".join(
                f"{p['semester']}｜{p['start_date']}～{p['end_date']}"
                for p in active_periods
            )
            st.info(f"目前啟用期間：{active_text}")
        else:
            st.warning("目前沒有啟用中的借用期間。")

        st.markdown("### 已設定借用期間")
        periods = cached_all_open_periods()

        if periods:
            period_display = [
                {
                    "名稱": row["semester"],
                    "開始日期": row["start_date"],
                    "結束日期": row["end_date"],
                    "狀態": "啟用" if row["is_active"] else "不啟用",
                }
                for row in periods
            ]
            st.dataframe(
                pd.DataFrame(period_display),
                use_container_width=True,
                hide_index=True,
            )

            period_map = {row["id"]: row for row in periods}
            selected_period_id = st.selectbox(
                "選擇借用期間",
                list(period_map.keys()),
                format_func=lambda pid: (
                    f"{period_map[pid]['semester']}｜"
                    f"{period_map[pid]['start_date']}～"
                    f"{period_map[pid]['end_date']}｜"
                    f"{'啟用' if period_map[pid]['is_active'] else '不啟用'}"
                ),
                key="open_period_selector",
            )

            col_a, col_b = st.columns(2)

            if col_a.button(
                "啟用選定期間",
                use_container_width=True,
                key="activate_selected_period",
            ):
                set_open_period_active(selected_period_id, True)
                clear_data_cache()
                st.session_state["open_period_notice"] = "已啟用選定借用期間。"
                st.rerun()

            if col_b.button(
                "設為不啟用",
                use_container_width=True,
                key="deactivate_selected_period",
            ):
                set_open_period_active(selected_period_id, False)
                clear_data_cache()
                st.session_state["open_period_notice"] = "已將選定借用期間設為不啟用。"
                st.rerun()

        st.caption(
            "115年寒假已預先建立：2027/01/11～2027/02/21，"
            "目前預設為「不啟用」。需要時可單獨啟用；啟用後可與 115-1 同時開放。"
        )

        st.divider()
        st.markdown("### 新增並啟用借用期間")

        left, right = st.columns(2)
        with left:
            start_date = st.date_input(
                "開始日期",
                value=date.today(),
                key="period_start",
            )
        with right:
            end_date = st.date_input(
                "結束日期",
                value=date.today(),
                key="period_end",
            )

        semester = st.text_input(
            "學期／期間名稱",
            value="115-1",
        )

        if st.button("儲存並啟用", use_container_width=True):
            if start_date > end_date:
                st.error("結束日期不得早於開始日期。")
            else:
                save_open_period(
                    semester,
                    str(start_date),
                    str(end_date),
                )
                clear_data_cache()
                st.session_state["open_period_notice"] = "開放期間已儲存並啟用。"
                st.rerun()

        st.divider()
        st.markdown("### 借用審核模式")
        current_auto = cached_auto_approve_setting()
        auto_approve = st.toggle(
            "符合規則且無衝突時自動核准",
            value=current_auto,
            help="關閉時，所有申請先進入待審核；開啟時，通過日期、開放期間及衝堂檢查後立即核准。",
        )
        if auto_approve != current_auto:
            set_setting(
                "auto_approve_bookings",
                str(bool(auto_approve)).lower(),
            )
            clear_data_cache()
            st.success("審核模式已更新。")
            st.rerun()

        st.caption(
            "系統開放時間的文字公告，可至「公告管理」新增或修改，"
            "公告類別選擇「開放時間」。"
        )
        return None

    if section == "課表管理":
        if "course_management_notice" in st.session_state:
            st.success(st.session_state.pop("course_management_notice"))

        st.markdown("### 課表／教室占用時段管理")

        periods = cached_all_open_periods()
        if not periods:
            st.warning("目前尚未設定任何借用期間。")
            return None

        period_names = [row["semester"] for row in periods]
        selected_semester = st.selectbox(
            "選擇要管理的借用期間",
            period_names,
            key="course_period_selector",
        )

        selected_period = next(
            row for row in periods
            if row["semester"] == selected_semester
        )

        st.info(
            f"目前管理期間：{selected_semester}｜"
            f"{selected_period['start_date']} ～ {selected_period['end_date']}｜"
            f"{'啟用' if selected_period['is_active'] else '不啟用'}"
        )

        if selected_semester == "115年寒假":
            st.caption(
                "可單獨匯入 115年寒假（116/1/11～116/2/21）的教室占用時段。"
                "寒假資料與 115-1 課表分開保存，不會互相覆蓋。"
            )

        upload = st.file_uploader(
            "匯入 Excel 課表／教室占用時段",
            type=["xlsx"],
            key=f"course_upload_{selected_semester}",
        )

        replace_existing = st.checkbox(
            f"覆蓋「{selected_semester}」既有課表／占用時段",
            value=False,
            key=f"replace_course_{selected_semester}",
        )

        st.caption(
            "Excel欄位：教室、星期、開始時間、結束時間、課程名稱、教師。"
        )

        if st.button(
            f"匯入「{selected_semester}」時段資料",
            use_container_width=True,
            key=f"import_course_{selected_semester}",
        ):
            if upload is None:
                st.error("請先選擇 Excel 檔案。")
            else:
                try:
                    frame = pd.read_excel(upload, dtype=str).fillna("")
                    result = add_course_blocks(
                        frame,
                        selected_semester,
                        replace=replace_existing,
                    )
                    clear_data_cache()
                    st.session_state["course_management_notice"] = (
                        f"{selected_semester} 時段資料匯入完成：{result}"
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"匯入失敗：{exc}")

        rows = cached_course_blocks_by_semester(selected_semester)

        st.markdown(f"### 已匯入「{selected_semester}」時段")
        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True,
            )
            st.caption(f"目前共 {len(rows)} 筆時段資料。")
        else:
            st.info(f"目前尚無「{selected_semester}」已匯入時段資料。")

        st.divider()
        st.markdown("### 刪除所選期間課表／占用時段")
        st.warning(
            f"此操作只會刪除「{selected_semester}」的時段資料，"
            "不會影響其他期間。"
        )

        confirm_delete = st.checkbox(
            f"我確認要刪除「{selected_semester}」全部時段資料",
            key=f"confirm_delete_course_{selected_semester}",
        )

        if st.button(
            f"刪除「{selected_semester}」全部時段",
            use_container_width=True,
            key=f"delete_course_{selected_semester}",
        ):
            if not confirm_delete:
                st.error("請先勾選刪除確認。")
            else:
                deleted_count = delete_course_blocks_by_semester(
                    selected_semester
                )
                clear_data_cache()
                st.session_state["course_management_notice"] = (
                    f"已刪除「{selected_semester}」時段資料，共 {deleted_count} 筆。"
                )
                st.rerun()

        return None

    if section == "協助借用":
        if "admin_assist_notice" in st.session_state:
            st.success(st.session_state.pop("admin_assist_notice"))

        st.markdown("### 管理員協助借用 / Assisted Reservation")
        st.info(
            "管理員可協助教師或學生建立借用；此功能不受 N+1 限制，"
            "可自當日起借用，但仍須符合系統開放期間、課表及時段衝突規則。"
        )

        raw_users = get_all_authorized_users()
        all_users = [
            normalize_roster_record(row)
            for row in raw_users
            if normalize_roster_record(row).get("status") == "啟用"
        ]
        if not all_users:
            st.warning("目前沒有啟用中的教師或學生名單。")
            return None

        applicant_type = st.radio(
            "申請人身分",
            ["教師", "學生"],
            horizontal=True,
            key="assist_applicant_type",
        )
        roster = [
            row for row in all_users
            if row.get("user_type") == applicant_type
        ]
        if not roster:
            st.warning(f"目前沒有啟用中的{applicant_type}名單。")
            return None

        search_keyword = st.text_input(
            "搜尋姓名或學號／職編",
            placeholder="輸入姓名、學號或教師職編",
            key="assist_roster_search",
        ).strip().lower()

        filtered_roster = roster
        if search_keyword:
            filtered_roster = [
                row for row in roster
                if search_keyword in roster_search_text(row)
            ]

        if not filtered_roster:
            st.warning("查無符合條件的人員，請重新輸入姓名或學號／職編。")
            return None

        roster_map = {
            row["identification_code"]: row
            for row in filtered_roster
            if row.get("identification_code")
        }
        selected_code = st.selectbox(
            "選擇申請人",
            list(roster_map.keys()),
            format_func=lambda code: (
                f"{roster_map[code]['name']}｜{code}"
                + (
                    f"｜{roster_map[code]['email']}"
                    if roster_map[code].get("email")
                    else ""
                )
            ),
            key="assist_applicant",
        )
        selected_user = roster_map[selected_code]

        st.info(
            f"已選擇：{selected_user['name']}｜"
            f"{selected_user['identification_code']}｜"
            f"{selected_user.get('email') or 'Email：待填寫'}"
        )

        active_periods = cached_active_periods()
        if not active_periods:
            st.error("目前尚未設定任何啟用中的借用期間。")
            return None

        today = date.today()
        admin_periods = []
        for p in active_periods:
            p_start = p["start_date"]
            p_end = p["end_date"]
            if isinstance(p_start, str):
                p_start = date.fromisoformat(p_start[:10])
            if isinstance(p_end, str):
                p_end = date.fromisoformat(p_end[:10])

            if today <= p_end:
                admin_periods.append({
                    **p,
                    "start_date": p_start,
                    "end_date": p_end,
                })

        if not admin_periods:
            st.error("目前所有啟用中的借用期間皆已結束。")
            return None

        admin_min_date = min(
            max(today, p["start_date"])
            for p in admin_periods
        )
        admin_max_date = max(p["end_date"] for p in admin_periods)

        with st.form("admin_assisted_booking_form"):
            left, right = st.columns(2)
            with left:
                assist_date = st.date_input(
                    "借用日期",
                    value=admin_min_date,
                    min_value=admin_min_date,
                    max_value=admin_max_date,
                    key="assist_date",
                )
                assist_room = st.selectbox(
                    "教室",
                    ROOMS,
                    key="assist_room",
                )
                assist_start = st.selectbox(
                    "開始時間",
                    [x for x, _ in SLOTS],
                    key="assist_start",
                )
                assist_end = st.selectbox(
                    "結束時間",
                    [x for _, x in SLOTS],
                    key="assist_end",
                )
            with right:
                assist_phone = st.text_input(
                    "聯絡手機",
                    key="assist_phone",
                )
                assist_email = st.text_input(
                    "Email",
                    value=selected_user.get("email") or "待填寫",
                    key=f"assist_email_{selected_user['identification_code']}",
                    help="名冊已有 Email 會自動帶入；若顯示「待填寫」，請輸入有效 Email。",
                )
                assist_reason = st.text_area(
                    "借用事由",
                    height=150,
                    key="assist_reason",
                )

            assist_submit = st.form_submit_button(
                "管理員確認借用",
                use_container_width=True,
            )

        if assist_submit:
            if not assist_phone.strip() or not assist_reason.strip():
                st.error("請完整填寫聯絡手機與借用事由。")
                return None
            if assist_email.strip() == "待填寫" or not valid_email(assist_email.strip()):
                st.error("請輸入有效的 Email。")
                return None
            if not valid_phone(assist_phone):
                st.error("聯絡手機格式不正確。")
                return None
            assist_email = assist_email.strip()
            if assist_start >= assist_end:
                st.error("結束時間必須晚於開始時間。")
                return None

            assist_period = cached_active_period_for_date(str(assist_date))
            if not assist_period:
                st.error("所選日期不在任何已啟用的借用期間。")
                return None

            course_conflict = get_course_conflict(
                str(assist_date),
                assist_room,
                assist_start,
                assist_end,
            )
            if course_conflict:
                st.error(
                    f"正式課程時段衝突：{course_conflict['detail']}。"
                    "此時段已有匯入之正式課程，不開放借用。"
                )
                return None

            conflict = check_booking_conflict(
                str(assist_date),
                assist_room,
                assist_start,
                assist_end,
            )
            if conflict:
                st.error(
                    f"時段衝突：{conflict['detail']}。"
                    "此時段已有待審核或已核准案件。"
                )
                return None

            try:
                booking_id, booking_status = create_admin_assisted_booking(
                    str(assist_date),
                    assist_room,
                    assist_start,
                    assist_end,
                    applicant_type,
                    selected_user["name"],
                    selected_user["identification_code"],
                    assist_phone,
                    assist_email,
                    assist_reason,
                    reviewer="Administrator",
                )
            except ValueError as exc:
                st.error(f"無法建立借用：{exc}")
                return None

            email_ok = False
            email_message = ""
            if email_notification_enabled():
                email_ok, email_message = notify_booking_review(
                    booking_id,
                    "已核准",
                    "管理員協助建立借用／Created by administrator",
                )

            clear_data_cache()
            st.session_state["admin_assist_notice"] = (
                f"管理員協助借用已完成。申請編號：{booking_id}"
                + ("；核准通知信已寄出。" if email_ok else "")
            )
            if email_notification_enabled() and not email_ok:
                st.session_state["review_result_notice"] = (
                    f"借用已建立，但{email_message}"
                )
            st.rerun()

        return None

    if section == "借用審核":
        st.markdown("### 借用申請審核 / Reservation Review")
        if "review_result_notice" in st.session_state:
            st.info(st.session_state.pop("review_result_notice"))
        auto_mode = cached_auto_approve_setting()
        if auto_mode:
            st.info("目前為自動核准模式；符合規則且無衝突的申請會立即核准。")
        else:
            st.warning("目前為人工審核模式；所有新申請將先列為待審核。")

        st.caption(
            "待審核案件已暫時保留該日期、教室及完整重疊時段；"
            "管理員無法核准另一筆相同或部分重疊的申請。"
        )

        pending = cached_pending_bookings(500)
        if not pending:
            st.success("目前沒有待審核申請。")
            return None

        st.dataframe(pd.DataFrame(pending), use_container_width=True, hide_index=True)
        labels = {
            row["booking_id"]: (
                f'{row["booking_id"]}｜{row["booking_date"]}｜'
                f'{row["room"]}｜{row["applicant_name"]}'
            )
            for row in pending
        }
        st.markdown(
            '<div class="review-selector-title">選擇待審核申請</div>',
            unsafe_allow_html=True,
        )
        booking_id = st.selectbox(
            "選擇待審核申請",
            list(labels.keys()),
            format_func=lambda value: labels[value],
            label_visibility="collapsed",
            key="pending_review_selector",
        )
        item = next(row for row in pending if row["booking_id"] == booking_id)
        st.markdown(
            f"**借用人：** {item['applicant_name']}（{item['applicant_type']}）  \n"
            f"**日期時間：** {item['booking_date']} "
            f"{str(item['start_time'])[:5]}–{str(item['end_time'])[:5]}  \n"
            f"**教室：** {item['room']}  \n"
            f"**事由：** {item['reason']}"
        )
        note = st.text_area("審核備註")
        approve_col, reject_col = st.columns(2)
        if approve_col.button("核准申請", use_container_width=True):
            try:
                review_booking(
                    booking_id,
                    "已核准",
                    "Administrator",
                    note,
                )
            except ValueError as exc:
                st.error(str(exc))
                return None

            email_ok, email_message = notify_booking_review(
                booking_id,
                "已核准",
                note,
            )
            clear_data_cache()
            st.session_state["review_result_notice"] = (
                "申請已核准，電子郵件已寄出。" if email_ok
                else f"申請已核准，但{email_message}"
            )
            st.rerun()

        if reject_col.button("退回申請", use_container_width=True):
            if not note.strip():
                st.error("退回申請時請填寫原因。")
            else:
                review_booking(booking_id, "已退回", "Administrator", note)
                email_ok, email_message = notify_booking_review(booking_id, "已退回", note)
                clear_data_cache()
                st.session_state["review_result_notice"] = (
                    "申請已退回，電子郵件已寄出。" if email_ok
                    else f"申請已退回，但{email_message}"
                )
                st.rerun()
        return None

    if section == "借用管理":
        if "booking_management_notice" in st.session_state:
            st.success(st.session_state.pop("booking_management_notice"))

        limit = st.selectbox("顯示最近紀錄", [100, 300, 500, 1000], index=1)
        rows = cached_recent_bookings(limit)
        if not rows:
            st.info("目前尚無借用紀錄。")
            return None

        frame = pd.DataFrame(rows)
        st.dataframe(frame, use_container_width=True, hide_index=True)
        st.download_button(
            "匯出 Excel",
            xlsx(rows, "借用紀錄"),
            f"bookings_{date.today()}.xlsx",
            use_container_width=True,
        )

        booking_id = st.selectbox("選擇借用編號", [r["booking_id"] for r in rows])
        item = get_booking_by_id(booking_id)

        if item:
            with st.expander("修改借用資料"):
                new_date = st.date_input("借用日期", value=item["booking_date"])
                new_room = st.selectbox("教室", ROOMS, index=ROOMS.index(item["room"]))
                starts = [s for s, _ in SLOTS]
                ends = [e for _, e in SLOTS]
                current_start = str(item["start_time"])[:5]
                current_end = str(item["end_time"])[:5]
                new_start = st.selectbox(
                    "開始時間",
                    starts,
                    index=starts.index(current_start) if current_start in starts else 0,
                )
                new_end = st.selectbox(
                    "結束時間",
                    ends,
                    index=ends.index(current_end) if current_end in ends else 0,
                )
                new_reason = st.text_area("借用事由", value=item["reason"])

                if st.button("儲存修改"):
                    course_conflict = get_course_conflict(
                        str(new_date),
                        new_room,
                        new_start,
                        new_end,
                    )
                    if course_conflict:
                        st.error(
                            f"正式課程時段衝突：{course_conflict['detail']}。"
                            "此時段已有匯入之正式課程，不可修改至此時段。"
                        )
                        return None

                    conflict = check_booking_conflict(
                        str(new_date),
                        new_room,
                        new_start,
                        new_end,
                        exclude_booking_id=booking_id,
                    )
                    if conflict:
                        st.error(f"時段衝突：{conflict['detail']}。此時段已被保留，請選擇其他日期或時間。")
                    else:
                        update_booking(
                            booking_id,
                            str(new_date),
                            new_room,
                            new_start,
                            new_end,
                            new_reason,
                        )
                        clear_data_cache()
                        st.session_state["booking_management_notice"] = (
                            f"借用資料修改已完成。申請編號：{booking_id}"
                        )
                        st.rerun()

            cancel_reason = st.text_input("取消原因")
            if st.button("取消借用"):
                if not cancel_reason.strip():
                    st.error("請填寫取消原因。")
                else:
                    cancel_booking(booking_id, cancel_reason.strip())
                    clear_data_cache()
                    st.session_state["booking_management_notice"] = (
                        f"取消借用已完成。申請編號：{booking_id}"
                    )
                    st.rerun()
        return None

    if section == "操作紀錄":
        limit = st.selectbox("顯示最近紀錄", [100, 300, 500, 1000], index=1, key="audit_limit")
        logs = cached_audit_logs(limit)
        if logs:
            st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
        else:
            st.info("目前尚無操作紀錄。")
        return None

    return None


st.set_page_config(page_title="AU-PCRS V10.29", page_icon="🧠", layout="wide", initial_sidebar_state="expanded")
for key, value in {"language": "中文", "user": None, "admin": False, "public_page": "login", "portal_message": ""}.items():
    if key not in st.session_state:
        st.session_state[key] = value

try:
    cached_initialize_database()
except Exception as exc:
    style(login_mode=True)
    st.error("資料庫初始化失敗")
    st.caption(str(exc))
    st.stop()

if st.session_state.user is None:
    style(login_mode=True)
    public_page = st.session_state.get("public_page", "login")
    if public_page == "schedule":
        _ = render_public_schedule()
    elif public_page == "announcements":
        _ = render_public_announcements()
    elif public_page == "guide":
        _ = render_public_guide()
    elif public_page == "news":
        _ = render_public_news()
    else:
        _ = login_page()
    st.stop()

style(login_mode=False)

t = TXT[st.session_state.language]
if st.session_state.admin:
    pages = [t["home"], t["adminp"]]
else:
    pages = [t["home"], t["reserve"], t["query"], t.get("myres", "我的借用紀錄" if st.session_state.language == "中文" else "My Reservations")]

with st.sidebar:
    st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    if PSY_LOGO.exists():
        st.image(str(PSY_LOGO), width=92)
    st.markdown(f"### {st.session_state.user['name']}")
    st.caption(f"身分 / Role：{st.session_state.user['user_type']}")
    st.divider()

    selected_language = st.selectbox(
        "語言 / Language",
        ["中文", "English"],
        index=0 if st.session_state.language == "中文" else 1,
        key="sidebar_language",
    )
    if selected_language != st.session_state.language:
        st.session_state.language = selected_language
        st.rerun()

    st.caption("AU-PCRS V10.29")
    st.caption("Active Periods Banner Fix Edition")
    if st.button(t["logout"], use_container_width=True, key="sidebar_logout"):
        st.session_state.user = None
        st.session_state.admin = False
        st.session_state.pop("main_page", None)
        st.rerun()

topbar(language_selector=False)

if "main_page" not in st.session_state or st.session_state.main_page not in pages:
    st.session_state.main_page = pages[0]

page = st.selectbox(
    "功能選單 / Navigation",
    pages,
    index=pages.index(st.session_state.main_page),
    key="main_navigation_select",
)
st.session_state.main_page = page

with st.expander("帳號與語言 / Account & Language", expanded=False):
    mobile_language = st.selectbox(
        "語言 / Language",
        ["中文", "English"],
        index=0 if st.session_state.language == "中文" else 1,
        key="main_language",
    )
    if mobile_language != st.session_state.language:
        st.session_state.language = mobile_language
        st.rerun()

    if st.button(t["logout"], use_container_width=True, key="main_logout"):
        st.session_state.user = None
        st.session_state.admin = False
        st.session_state.pop("main_page", None)
        st.rerun()

st.divider()

if page == t["home"]:
    _ = render_dashboard()
elif page == t["reserve"]:
    _ = reserve()
elif page == t["query"]:
    _ = query()
elif page == t.get("myres", "我的借用紀錄" if st.session_state.language == "中文" else "My Reservations"):
    _ = my_reservations()
else:
    _ = admin_page()
