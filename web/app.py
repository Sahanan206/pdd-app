import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime
import os
import requests
from api_client import calculate as api_calculate

st.set_page_config(page_title="SmartLab Pro", page_icon="🧬", layout="wide")

# Keep one dark theme so Streamlit has no light/system theme choices.
_theme = "dark"
c = {"bg":"#090E12", "surface":"#111A20", "surface2":"#17232B", "text":"#F1F6F8", "muted":"#C2CDD2", "line":"#34434A", "accent":"#39C6A0", "accent2":"#1B8F76", "hero":"#10221F"}
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
:root{{--bg:{c['bg']};--surface:{c['surface']};--surface2:{c['surface2']};--text:{c['text']};--muted:{c['muted']};--line:{c['line']};--accent:{c['accent']};--accent2:{c['accent2']};--hero:{c['hero']};color-scheme:{_theme};}}
html,body,[class*='css']{{font-family:'DM Sans',sans-serif}}
.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:var(--bg);color:var(--text)}}
[data-testid='stHeader']{{
    background:var(--bg)!important;
    border-bottom:1px solid var(--line)!important;
    height:3.6rem!important;
    min-height:3.6rem!important;
    display:flex!important;
    align-items:center!important;
    z-index:999!important;
    padding:0 .5rem!important;
}}
[data-testid='stToolbar']{{
    top:0!important;
    right:.5rem!important;
    height:3.6rem!important;
    display:flex!important;
    align-items:center!important;
}}
[data-testid='stExpandSidebarButton'],
[data-testid='stSidebarCollapsedControl'] button,
[data-testid='stSidebarCollapseButton'] button{{
    background:var(--surface)!important;
    border:1px solid var(--line)!important;
    border-radius:10px!important;
    color:var(--text)!important;
    width:2.35rem!important;
    height:2.35rem!important;
    min-width:2.35rem!important;
    min-height:2.35rem!important;
    padding:0!important;
    display:inline-flex!important;
    align-items:center!important;
    justify-content:center!important;
    box-shadow:0 2px 8px rgba(0,0,0,.08)!important;
    transition:border-color .15s ease,background-color .15s ease!important;
}}
[data-testid='stExpandSidebarButton']:hover,
[data-testid='stSidebarCollapsedControl'] button:hover,
[data-testid='stSidebarCollapseButton'] button:hover{{
    border-color:var(--accent)!important;
    background:var(--surface2)!important;
}}
[data-testid='stExpandSidebarButton'] span,
[data-testid='stExpandSidebarButton'] svg,
[data-testid='stSidebarCollapsedControl'] button svg,
[data-testid='stSidebarCollapseButton'] button svg{{
    color:var(--text)!important;
    fill:var(--text)!important;
}}
[data-testid='stSidebarHeader']{{
    padding:.75rem 1rem .25rem!important;
    display:flex!important;
    align-items:center!important;
    justify-content:flex-end!important;
}}
[data-testid='stSidebar']{{background:var(--surface);border-right:1px solid var(--line)}}
.block-container{{max-width:1180px;padding-top:4.75rem!important;padding-bottom:2.5rem}}
h1,h2,h3,h4,p,li,label{{color:var(--text)}} h1,h2,h3{{font-family:'Manrope',sans-serif!important;letter-spacing:-.035em}}
h1{{font-size:clamp(1.8rem,4vw,2.55rem)!important;font-weight:800!important}}
.brand{{display:flex;align-items:center;gap:12px;padding:8px 0 20px;border-bottom:1px solid var(--line);margin-bottom:20px}}
.brand-icon{{width:46px;height:46px;border-radius:15px;background:var(--surface2);display:flex;align-items:center;justify-content:center;font-size:24px}}
.brand-name{{font-family:'Manrope',sans-serif;font-weight:800;font-size:21px;color:var(--text)}}
.brand-sub,.metric-label,.result-label{{color:var(--muted);font-size:10px;font-weight:800;letter-spacing:.14em;text-transform:uppercase}}
.eyebrow{{color:var(--accent);font-size:10px;font-weight:800;letter-spacing:.17em;text-transform:uppercase;margin-bottom:8px}}
.hero{{background:linear-gradient(120deg,var(--surface),var(--hero));border:1px solid var(--line);border-radius:22px;padding:clamp(22px,4vw,38px);margin:5px 0 24px}}
.hero p{{color:var(--muted);max-width:720px;line-height:1.75}}
.metric-card,.module-card,.panel{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:19px;margin-bottom:14px}}
.metric-value{{font-family:'Manrope',sans-serif;color:var(--text);font-size:25px;font-weight:800;margin-top:8px}}
.metric-note,.module-desc{{color:var(--muted);font-size:12px;line-height:1.65}}
.module-card{{min-height:150px}} .module-icon{{width:42px;height:42px;border-radius:13px;display:flex;align-items:center;justify-content:center;font-size:21px;margin-bottom:12px}}
.module-title{{font-family:'Manrope',sans-serif;font-size:16px;font-weight:800;color:var(--text)}}
.result-panel{{background:var(--surface2);border:1px solid var(--line);border-radius:15px;padding:18px;margin:8px 0}}
.result-value{{color:var(--accent);font-family:'Manrope',sans-serif;font-size:26px;font-weight:800;margin-top:6px}}
.note,.warning{{background:var(--surface2);border:1px solid var(--line);border-left:4px solid var(--accent);padding:12px 15px;border-radius:9px;color:var(--muted);font-size:12px;line-height:1.65;margin:12px 0}}

.stButton>button,
.stDownloadButton>button {{
    background-color: #087F68 !important;
    color: #FFFFFF !important;
    border: 1px solid #087F68 !important;
    border-radius: 11px;
    font-weight: 800 !important;
    min-height: 42px;
    opacity: 1 !important;
}}

.stButton>button p,
.stDownloadButton>button p {{
    color: #FFFFFF !important;
    font-weight: 800 !important;
}}

.stButton>button:hover,
.stDownloadButton>button:hover {{
    background-color: #065F50 !important;
    color: #FFFFFF !important;
    border-color: #065F50 !important;
}}

.stButton>button:hover,.stDownloadButton>button:hover{{background:var(--accent);color:#07120F;border-color:var(--accent)}}
input,textarea,[data-baseweb='select']>div{{background:var(--surface)!important;color:var(--text)!important;border-color:var(--line)!important;border-radius:10px!important}}
[data-testid='stWidgetLabel'] label,[data-testid='stMarkdownContainer'] p,[data-testid='stCaptionContainer']{{color:var(--muted)}}
[data-testid='stDataFrame'],[data-testid='stTable']{{border:1px solid var(--line);border-radius:12px;overflow:hidden}}
.stAlert,[data-testid='stAlert']{{color:var(--text)!important}}
.stAlert p,[data-testid='stAlert'] p,[data-testid='stAlert'] li{{color:var(--text)!important;opacity:1!important}}
.stCaption,[data-testid='stCaptionContainer'] p{{color:var(--muted)!important;opacity:1!important}}
.stExpander summary,[data-testid='stExpander'] summary{{color:var(--text)!important}}
.stMarkdown,[data-testid='stMarkdownContainer']{{color:var(--text)}}
.footer{{border-top:1px solid var(--line);margin-top:30px;padding-top:18px;text-align:center;color:var(--muted);font-size:11px}}
.auth-wrap{{max-width:470px;margin:5vh auto 0;background:var(--surface);border:1px solid var(--line);border-radius:24px;padding:clamp(22px,5vw,38px);box-shadow:0 24px 70px rgba(0,0,0,.18)}}
.auth-mark{{font-size:12px;font-weight:800;letter-spacing:.18em;color:var(--accent);margin-bottom:18px}}
@media(max-width:700px){{.block-container{{padding:4.6rem .95rem 2rem!important}}.hero{{padding:22px 19px;border-radius:17px}}.module-card{{min-height:0}}}}
</style>
""", unsafe_allow_html=True)

MODULES = ["Overview", "Buffer Preparation", "Unit Converter", "Media Preparation", "Microbial Growth Simulator"]

for key, default in (("auth_user", None), ("auth_mode", "Sign in"),
                     ("password_recovery_session", False), ("auth_access_token", ""),
                     ("auth_refresh_token", ""), ("pending_calculation", None)):
    if key not in st.session_state:
        st.session_state[key] = default

auth_bypass = os.getenv("SMARTLAB_AUTH_DISABLED", "").lower() in {"1", "true", "yes"}

def get_supabase_client():
    """Create a Supabase client from Streamlit secrets or environment variables."""
    try:
        from supabase import create_client
        url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", ""))
        key = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))
        if not url or not key:
            return None
        client = create_client(url, key)
        access_token = st.session_state.get("auth_access_token")
        refresh_token = st.session_state.get("auth_refresh_token")
        if access_token and refresh_token:
            try:
                response = client.auth.set_session(access_token, refresh_token)
                session = getattr(response, "session", None)
                if session:
                    st.session_state.auth_access_token = session.access_token
                    st.session_state.auth_refresh_token = session.refresh_token
            except Exception:
                st.session_state.auth_user = None
                st.session_state.auth_access_token = ""
                st.session_state.auth_refresh_token = ""
        return client
    except Exception:
        return None

supabase = get_supabase_client()

# Supabase PKCE recovery links return an authorization code to the configured app URL.
if supabase is not None and st.query_params.get("code") and not st.session_state.password_recovery_session:
    try:
        recovery = supabase.auth.exchange_code_for_session(st.query_params.get("code"))
        st.session_state.auth_user = recovery.user
        st.session_state.auth_access_token = recovery.session.access_token
        st.session_state.auth_refresh_token = recovery.session.refresh_token
        st.session_state.password_recovery_session = True
        st.session_state.auth_mode = "Reset password"
    except Exception:
        st.session_state.auth_mode = "Reset password"

def render_auth():
    st.markdown('<div class="auth-wrap"><div class="auth-mark">🧬 &nbsp; SMARTLAB / BIOTECH WORKSPACE</div>', unsafe_allow_html=True)
    st.title({"Sign in":"Welcome back.","Create account":"Create your account.","Reset password":"Reset your password."}.get(st.session_state.auth_mode,"Welcome to SmartLab"))
    st.caption("A focused workspace for laboratory preparation and scientific calculations.")
    if supabase is None:
        st.error("Supabase is not configured. Add SUPABASE_URL and SUPABASE_ANON_KEY to Streamlit secrets or environment variables.")
        st.code('[general]\nSUPABASE_URL = "https://YOUR_PROJECT.supabase.co"\nSUPABASE_ANON_KEY = "YOUR_PUBLISHABLE_OR_ANON_KEY"', language="toml")
        st.markdown('</div>', unsafe_allow_html=True)
        return
    mode = st.session_state.auth_mode
    with st.form("smartlab_auth_form", clear_on_submit=False):
        recovery_update = mode == "Reset password" and st.session_state.password_recovery_session
        if mode == "Create account":
            full_name = st.text_input("Full name", placeholder="Your name")
        if mode != "Reset password" or not recovery_update:
            email = st.text_input("Email address", placeholder="name@example.com")
        if mode != "Reset password" or recovery_update:
            password = st.text_input("New password" if recovery_update else "Password", type="password", placeholder="At least 8 characters")
        if mode == "Create account" or recovery_update:
            confirm = st.text_input("Confirm password", type="password")
        button_label = "Update password" if recovery_update else {"Sign in":"Sign in","Create account":"Create account","Reset password":"Send reset link"}[mode]
        submitted = st.form_submit_button(button_label, use_container_width=True)
    if submitted:
        try:
            if recovery_update:
                if len(password) < 8:
                    st.error("Use a password with at least 8 characters.")
                elif password != confirm:
                    st.error("The passwords do not match.")
                else:
                    supabase.auth.update_user({"password": password})
                    st.session_state.password_recovery_session = False
                    st.session_state.auth_user = None
                    st.session_state.auth_access_token = ""
                    st.session_state.auth_refresh_token = ""
                    st.session_state.auth_mode = "Sign in"
                    st.query_params.clear()
                    st.success("Password updated. Sign in with your new password.")
                    st.rerun()
            elif not email.strip():
                st.error("Enter your email address.")
            elif mode == "Sign in":
                result = supabase.auth.sign_in_with_password({"email":email.strip(),"password":password})
                st.session_state.auth_user = result.user
                st.session_state.auth_access_token = result.session.access_token
                st.session_state.auth_refresh_token = result.session.refresh_token
                st.rerun()
            elif mode == "Create account":
                if len(password) < 8:
                    st.error("Use a password with at least 8 characters.")
                elif password != confirm:
                    st.error("The passwords do not match.")
                else:
                    result = supabase.auth.sign_up({"email":email.strip(),"password":password,"options":{"data":{"full_name":full_name.strip()}}})
                    if result.session is not None:
                        st.session_state.auth_user = result.user
                        st.session_state.auth_access_token = result.session.access_token
                        st.session_state.auth_refresh_token = result.session.refresh_token
                        st.success("Account created. You’re signed in.")
                        st.rerun()
                    else:
                        st.success("Account created. Sign in with your email and password.")
                        st.info("To sign in immediately without a confirmation email, turn off email confirmation in Supabase: Authentication → Sign In / Providers → Email → Confirm email.")
            else:
                supabase.auth.reset_password_for_email(email.strip())
                st.success("If an account exists for this address, Supabase will send password-reset instructions.")
        except Exception as exc:
            st.error(f"Authentication failed: {exc}")
    left,right=st.columns(2)
    with left:
        if mode != "Sign in" and st.button("Back to sign in", use_container_width=True):
            st.session_state.auth_mode="Sign in"; st.rerun()
    with right:
        if mode == "Sign in":
            if st.button("Create account", use_container_width=True):
                st.session_state.auth_mode="Create account"; st.rerun()
            if st.button("Forgot password?", use_container_width=True):
                st.session_state.auth_mode="Reset password"; st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)


if not auth_bypass and (st.session_state.auth_user is None or st.session_state.password_recovery_session):
    render_auth()
    st.stop()


def save_history_row(calculation_type, inputs, result):
    if supabase is None or st.session_state.auth_user is None:
        return False, "Sign in to Supabase before saving calculation history."
    row = {
        "owner_id": str(st.session_state.auth_user.id),
        "calculation_type": calculation_type,
        "inputs": inputs,
        "result": result,
    }
    try:
        supabase.table("calculation_history").insert(row).execute()
        return True, "Calculation saved to your Supabase history."
    except Exception as exc:
        return False, f"Could not save to Supabase history: {exc}"


def run_calculation(route, payload):
    try:
        return api_calculate(route, payload)
    except requests.RequestException as exc:
        st.error(f"SmartLab API is unavailable at {os.getenv('SMARTLAB_API_URL', 'http://127.0.0.1:8000')}. Start the API server and retry. Details: {exc}")
        return None


with st.sidebar:
    st.markdown("""<div class="brand"><div class="brand-icon">🧬</div><div><div class="brand-name">SMARTLAB</div><div class="brand-sub">Biotechnology workspace</div></div></div>""", unsafe_allow_html=True)
    st.markdown("**WORKSPACE**")
    selected = st.radio("Choose a module", MODULES, label_visibility="collapsed")
    st.divider()
    if auth_bypass:
        st.caption("GitHub Actions test mode · authentication bypassed")
    elif st.session_state.auth_user is not None:
        user_email = getattr(st.session_state.auth_user, "email", "Signed in")
        st.caption(user_email or "Signed in")
        if st.button("Sign out", use_container_width=True):
            try: supabase.auth.sign_out()
            except Exception: pass
            st.session_state.auth_user = None
            st.session_state.auth_access_token = ""
            st.session_state.auth_refresh_token = ""
            st.session_state.password_recovery_session = False
            st.session_state.pending_calculation = None
            st.rerun()
        with st.expander("Saved calculation history"):
            try:
                rows = (supabase.table("calculation_history")
                        .select("calculation_type,inputs,result,created_at")
                        .eq("owner_id", str(st.session_state.auth_user.id))
                        .order("created_at", desc=True).limit(50).execute().data)
                if rows:
                    for row in rows:
                        st.caption(f"{row['created_at'][:19]} · {row['calculation_type']}")
                        st.json(row["result"])
                else:
                    st.caption("No saved calculations yet.")
            except Exception as exc:
                st.caption(f"History is unavailable: {exc}")
        pending = st.session_state.get("pending_calculation")
        if pending and st.button("Save latest result to history", use_container_width=True):
            ok, message = save_history_row(pending["type"], pending["inputs"], pending["result"])
            if ok:
                st.session_state.pending_calculation = None
                st.success(message)
            else:
                st.error(message)
    st.caption("SMARTLAB · EDUCATIONAL EDITION")

def heading(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.write(subtitle)

def result_card(label, value, note=""):
    st.markdown(f'<div class="result-panel"><div class="result-label">{label}</div><div class="result-value">{value}</div><div style="font-size:11px;color:#6D887D;margin-top:4px">{note}</div></div>', unsafe_allow_html=True)

if selected == "Overview":
    st.markdown("""<div class="hero"><div class="eyebrow">BIOTECHNOLOGY · DIGITAL LABORATORY</div><h1>SmartLab Preparation System</h1><p>A digital workspace for laboratory preparation calculations, scientific unit conversions, culture media planning and theoretical microbial growth exploration.</p></div>""", unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">LABORATORY TOOLS</div>', unsafe_allow_html=True)
    card_data = [
        ("🧪","#DDF2EA","01 / FORMULATION","Buffer Preparation","Estimate acid and conjugate-base quantities using the Henderson–Hasselbalch relationship."),
        ("📐","#E7F0FA","02 / MEASUREMENTS","Unit Converter","Convert common mass, volume, length, amount and concentration units."),
        ("🧫","#FFF0E6","03 / CULTURE MEDIA","Media Preparation","Calculate dehydrated medium mass for a selected preparation volume."),
        ("📈","#F0ECFA","04 / MODELING","Microbial Growth Simulator","Explore a theoretical logistic growth curve and export time-series data.")
    ]
    for start in (0,2):
        c1,c2=st.columns(2)
        for col,item in zip((c1,c2),card_data[start:start+2]):
            icon,bg,tag,title,desc=item
            with col:
                st.markdown(f'<div class="module-card"><div class="module-icon" style="background:{bg}">{icon}</div><div class="eyebrow">{tag}</div><div class="module-title">{title}</div><div class="module-desc">{desc}</div></div>',unsafe_allow_html=True)
    st.markdown('<div class="note"><b>Scientific use:</b> These tools provide educational estimates. Confirm chemical forms, manufacturer instructions, laboratory SOPs and measured conditions before preparing materials or drawing biological conclusions.</div>',unsafe_allow_html=True)

elif selected == "Buffer Preparation":
    heading("MODULE 01 / FORMULATION","Buffer Preparation","Estimate acid and conjugate-base quantities for a monoprotic buffer.")
    a,b=st.columns(2)
    with a:
        ph=st.number_input("Target pH",0.0,14.0,7.4,0.1)
        pka=st.number_input("pKa of acid",0.0,14.0,7.2,0.1)
        conc=st.number_input("Total buffer concentration (mM)",0.01,10000.0,100.0,5.0)
    with b:
        vol=st.number_input("Final volume (mL)",0.1,100000.0,500.0,25.0)
        acid_mw=st.number_input("Acid-form molecular weight (g/mol)",0.01,10000.0,120.0,1.0)
        base_mw=st.number_input("Base-form molecular weight (g/mol)",0.01,10000.0,142.0,1.0)
    if st.button("Calculate buffer quantities"):
        inputs={"target_ph":ph,"pka":pka,"concentration_mm":conc,"volume_ml":vol,"acid_mw":acid_mw,"base_mw":base_mw}
        result=run_calculation("calculations/buffer",inputs)
        if result is None: st.stop()
        st.session_state.pending_calculation={"type":"buffer","inputs":inputs,"result":result}
        ratio=result["base_to_acid_ratio"]
        af=result["acid_fraction"]; bf=result["base_fraction"]
        am=result["acid_mass_g"]; bm=result["base_mass_g"]
        c1,c2,c3=st.columns(3)
        with c1: result_card("Base : acid molar ratio",f"{ratio:.4f} : 1")
        with c2: result_card("Acid-form mass",f"{am:.4f} g",f"{af*100:.2f}% of total moles")
        with c3: result_card("Base-form mass",f"{bm:.4f} g",f"{bf*100:.2f}% of total moles")
        df=pd.DataFrame({"Component":["Acid form","Conjugate-base form"],"Mole fraction (%)":[af*100,bf*100],"Amount (mmol)":[result["acid_amount_mmol"],result["base_amount_mmol"]],"Estimated mass (g)":[am,bm]})
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download buffer calculation CSV",df.to_csv(index=False).encode(), "smartlab_buffer_calculation.csv","text/csv")
    st.markdown('<div class="warning"><b>Preparation caution:</b> This simplified estimate assumes an ideal monoprotic pair. It does not account for activity coefficients, ionic strength, temperature, hydrate forms or pH adjustment. Verify the final pH experimentally and follow your approved SOP.</div>',unsafe_allow_html=True)

elif selected == "Unit Converter":
    heading("MODULE 02 / MEASUREMENTS","Scientific Unit Converter","Convert common units used in biotechnology and laboratory preparation.")
    conversions={
        "Mass":{"mg → g":("mg","g",.001),"g → mg":("g","mg",1000),"g → kg":("g","kg",.001),"kg → g":("kg","g",1000)},
        "Volume":{"µL → mL":("µL","mL",.001),"mL → µL":("mL","µL",1000),"mL → L":("mL","L",.001),"L → mL":("L","mL",1000)},
        "Length":{"mm → cm":("mm","cm",.1),"cm → mm":("cm","mm",10),"cm → m":("cm","m",.01),"m → cm":("m","cm",100)},
        "Amount":{"µmol → mmol":("µmol","mmol",.001),"mmol → µmol":("mmol","µmol",1000),"mmol → mol":("mmol","mol",.001),"mol → mmol":("mol","mmol",1000)},
        "Concentration":{"µM → mM":("µM","mM",.001),"mM → µM":("mM","µM",1000),"mM → M":("mM","M",.001),"M → mM":("M","mM",1000)}
    }
    c1,c2=st.columns(2)
    with c1:
        cat=st.selectbox("Measurement category",list(conversions))
        choice=st.selectbox("Conversion",list(conversions[cat]))
        source,target,factor=conversions[cat][choice]
        value=st.number_input(f"Value ({source})",value=1.0,step=.1,format="%.6f")
    conversion_result=run_calculation("conversions",{"category":cat,"conversion":choice,"value":value})
    if conversion_result is None: st.stop()
    converted=conversion_result["result"]
    with c2:
        result_card("Converted result",f"{converted:,.6g} {target}",f"Conversion factor: {conversion_result['factor']:g}")
        st.caption(f"{value:,.6g} {source} = {converted:,.6g} {target}")
    if st.button("Prepare conversion for history"):
        st.session_state.pending_calculation={"type":"conversion","inputs":{"category":cat,"conversion":choice,"value":value},"result":conversion_result}

elif selected == "Media Preparation":
    heading("MODULE 03 / CULTURE MEDIA","Media Preparation","Calculate dehydrated culture-medium powder required for a selected volume.")
    media={"LB Broth (illustrative)":25.0,"Nutrient Broth (illustrative)":13.0,"Nutrient Agar (illustrative)":28.0,"Custom medium":25.0}
    c1,c2=st.columns(2)
    with c1:
        medium=st.selectbox("Select medium",list(media))
        concentration=st.number_input("Required concentration (g/L)",min_value=.01,value=media[medium],step=.5)
    with c2:
        volume=st.number_input("Preparation volume (L)",min_value=.01,value=.5,step=.1)
        media_result=run_calculation("calculations/media",{"concentration_g_l":concentration,"volume_l":volume})
        if media_result is None: st.stop()
        mass=media_result["required_mass_g"]
        result_card("Required dehydrated medium",f"{mass:.3f} g",f"For {volume:g} L at {concentration:g} g/L")
    st.markdown('<div class="note"><b>Calculation:</b> Mass (g) = concentration (g/L) × volume (L).</div>',unsafe_allow_html=True)
    st.markdown('<div class="warning"><b>Important:</b> Named-medium concentrations are illustrative defaults. Follow the manufacturer label and laboratory SOP for formulation, pH, sterilization and storage.</div>',unsafe_allow_html=True)
    if st.button("Create media preparation record"):
        st.session_state.pending_calculation={"type":"media","inputs":{"medium":medium,"concentration_g_l":concentration,"volume_l":volume},"result":media_result}
        df=pd.DataFrame([{"Medium":medium,"Concentration (g/L)":concentration,"Volume (L)":volume,"Required mass (g)":mass,"Created":datetime.now().strftime("%Y-%m-%d %H:%M")}])
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download media record CSV",df.to_csv(index=False).encode(),"smartlab_media_preparation.csv","text/csv")

elif selected == "Microbial Growth Simulator":
    heading("MODULE 04 / THEORETICAL MODELING","Microbial Growth Simulator","Explore a theoretical logistic growth profile using adjustable model parameters.")
    c1,c2=st.columns(2)
    with c1:
        initial=st.number_input("Initial OD600",min_value=.001,value=.05,step=.01,format="%.3f")
        maximum=st.number_input("Maximum OD600 (carrying capacity)",min_value=.01,value=2.0,step=.1)
        rate=st.number_input("Specific growth rate (per hour)",min_value=.001,value=.5,step=.05)
    with c2:
        duration=st.number_input("Simulation duration (hours)",min_value=1,max_value=240,value=24,step=1)
        interval=st.number_input("Time interval (hours)",min_value=.25,max_value=24.0,value=1.0,step=.25)
        glucose=st.number_input("Glucose input (g/L)",min_value=0.0,value=10.0,step=1.0)
    if initial>=maximum:
        st.error("Initial OD600 must be lower than maximum OD600.")
    elif st.button("Simulate microbial growth"):
        inputs={"initial_od":initial,"maximum_od":maximum,"growth_rate":rate,"duration_hours":duration,"interval_hours":interval,"glucose_g_l":glucose}
        simulation=run_calculation("calculations/growth",inputs)
        if simulation is None: st.stop()
        st.session_state.pending_calculation={"type":"growth","inputs":inputs,"result":simulation}
        df=pd.DataFrame(simulation["points"]).rename(columns={"time_hours":"Time (hours)","od600":"Simulated OD600","glucose_g_l":"Glucose input (g/L)"})
        times=df["Time (hours)"].to_numpy()
        od=df["Simulated OD600"].to_numpy()
        c1,c2,c3=st.columns(3)
        with c1: result_card("Final simulated OD600",f"{od[-1]:.4f}",f"At {times[-1]:g} hours")
        with c2: result_card("Initial OD600",f"{initial:.3f}")
        with c3: result_card("Maximum OD600",f"{maximum:.3f}")
        fig=px.line(df,x="Time (hours)",y="Simulated OD600",markers=True,title="Theoretical logistic growth profile")
        fig.update_traces(line=dict(color=c["accent"],width=3),marker=dict(size=7,color=c["accent2"]))
        axis_style = {
            "title_font": {"family": "DM Sans", "size": 14, "color": c["text"]},
            "tickfont": {"family": "DM Sans", "size": 12, "color": c["text"]},
            "showline": True,
            "linecolor": c["muted"],
            "linewidth": 1,
            "showgrid": True,
            "gridcolor": c["line"],
            "zeroline": True,
            "zerolinecolor": c["line"],
            "automargin": True,
        }
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor=c["surface"],
            font=dict(family="DM Sans", size=13, color=c["text"]),
            title=dict(font=dict(family="Manrope", size=18, color=c["text"]), x=0.02, xanchor="left"),
            xaxis=dict(axis_style, title_text="Time (hours)", ticks="outside", tickcolor=c["muted"], ticklen=5, title_standoff=14),
            yaxis=dict(axis_style, title_text="Simulated OD600", ticks="outside", tickcolor=c["muted"], ticklen=5, title_standoff=14),
            hoverlabel=dict(bgcolor=c["surface2"], font=dict(family="DM Sans", color=c["text"])),
            margin=dict(l=85, r=30, t=65, b=75),
        )
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download simulation CSV",df.to_csv(index=False).encode(),"smartlab_growth_simulation.csv","text/csv")
        st.markdown('<div class="warning"><b>Model boundary:</b> This is a mathematical logistic simulation, not a trained machine-learning model or experimentally validated prediction. Glucose is recorded but does not change the curve in this version.</div>',unsafe_allow_html=True)

st.markdown('<div class="footer">🧬 SMARTLAB PRO &nbsp; | &nbsp; BIOTECHNOLOGY WORKSPACE<br><br>EDUCATIONAL USE ONLY · VERIFY WITH APPROVED LABORATORY PROCEDURES</div>',unsafe_allow_html=True)
