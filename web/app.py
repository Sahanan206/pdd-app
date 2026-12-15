import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime

st.set_page_config(page_title="SmartLab Pro", page_icon="🧬", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
:root{--ink:#183247;--muted:#657D8D;--paper:#F5F8F7;--line:#DDE7E3;--green:#277C68}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--ink)}
.stApp{background:var(--paper)}
[data-testid="stHeader"]{background:rgba(245,248,247,.95)}
[data-testid="stSidebar"]{background:#EAF3EF;border-right:1px solid var(--line)}
.block-container{max-width:1380px;padding-top:1.7rem;padding-bottom:3rem}
h1,h2,h3{font-family:'Manrope',sans-serif!important;color:var(--ink)!important;letter-spacing:-.03em}
h1{font-size:2.25rem!important;font-weight:800!important}
.brand{display:flex;align-items:center;gap:12px;padding:8px 0 22px;border-bottom:1px solid var(--line);margin-bottom:22px}
.brand-icon{width:48px;height:48px;border-radius:14px;background:#D9EBE5;display:flex;align-items:center;justify-content:center;font-size:25px}
.brand-name{font-family:'Manrope',sans-serif;font-weight:800;font-size:21px;color:#183247}
.brand-sub{color:#657D8D;font-size:10px;font-weight:700;letter-spacing:.15em;text-transform:uppercase}
.eyebrow{color:#477BBD;font-size:10px;font-weight:800;letter-spacing:.17em;text-transform:uppercase;margin-bottom:8px}
.hero{background:linear-gradient(115deg,#fff,#EDF5F1);border:1px solid var(--line);border-radius:18px;padding:30px 32px;margin:5px 0 24px}
.hero p{color:#657D8D;max-width:740px;line-height:1.7}
.metric-card,.module-card,.panel{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:14px}
.metric-card{min-height:108px}
.metric-label{color:#718594;font-size:10px;font-weight:800;letter-spacing:.12em}
.metric-value{font-family:'Manrope',sans-serif;color:#183247;font-size:25px;font-weight:800;margin-top:8px}
.metric-note,.module-desc{color:#718594;font-size:12px;line-height:1.6}
.module-card{min-height:165px}
.module-icon{width:42px;height:42px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:21px;margin-bottom:12px}
.module-title{font-family:'Manrope',sans-serif;font-size:16px;font-weight:800;color:#183247}
.result-panel{background:#EAF5F0;border:1px solid #D3E8DE;border-radius:14px;padding:18px;margin:8px 0}
.result-label{color:#527A6C;font-size:10px;font-weight:800;letter-spacing:.13em;text-transform:uppercase}
.result-value{color:#236B58;font-family:'Manrope',sans-serif;font-size:26px;font-weight:800;margin-top:6px}
.note{background:#F0F4F8;border-left:4px solid #477BBD;padding:12px 15px;border-radius:5px;color:#526D7C;font-size:12px;line-height:1.65;margin:12px 0}
.warning{background:#FFF5E9;border-left:4px solid #C87955;padding:12px 15px;border-radius:5px;color:#765A49;font-size:12px;line-height:1.65;margin:12px 0}
.stButton>button{background:#277C68;color:white;border:0;border-radius:9px;font-weight:700}
.stButton>button:hover{background:#1F6656;color:white}
.footer{border-top:1px solid var(--line);margin-top:32px;padding-top:18px;text-align:center;color:#8799A3;font-size:11px}

/* HIGH-CONTRAST ACCESSIBILITY OVERRIDES */
:root { color-scheme: light !important; }
html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stMain"], [data-testid="stMainBlockContainer"] {
    background: #F5F8F7 !important;
    color: #183247 !important;
}
.stApp, .stApp * {
    opacity: 1 !important;
}
h1, h2, h3, h4, h5, p, li, label,
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] label,
[data-testid="stCaptionContainer"],
.stCaption, small {
    color: #263F50 !important;
}
.eyebrow, .brand-sub, .metric-label, .result-label {
    color: #42695D !important;
    opacity: 1 !important;
}
.brand-name, .module-title, .metric-value, .result-value {
    color: #183247 !important;
    opacity: 1 !important;
}
[data-testid="stSidebar"] {
    background: #E7F2ED !important;
    color: #183D32 !important;
}
[data-testid="stSidebar"] *,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: #244438 !important;
    opacity: 1 !important;
}
[data-testid="stRadio"] label,
[data-testid="stRadio"] label p,
div[role="radiogroup"] label,
div[role="radiogroup"] label * {
    color: #244438 !important;
    opacity: 1 !important;
}
input, textarea,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    background: #FFFFFF !important;
    color: #183247 !important;
    -webkit-text-fill-color: #183247 !important;
    border-color: #A8C7BA !important;
    opacity: 1 !important;
}
[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #183247 !important;
    border-color: #A8C7BA !important;
}
[data-baseweb="select"] *,
[data-baseweb="popover"] *,
[role="option"] {
    color: #183247 !important;
    opacity: 1 !important;
}
.stNumberInput button,
[data-testid="stNumberInput"] button {
    background: #EAF3EF !important;
    color: #183247 !important;
}
.stButton > button, .stDownloadButton > button {
    background: #277C68 !important;
    color: #FFFFFF !important;
    border: 1px solid #277C68 !important;
    font-weight: 700 !important;
    opacity: 1 !important;
}
.stButton > button *,
.stDownloadButton > button * {
    color: #FFFFFF !important;
}
.metric-card, .module-card, .panel, .result-panel,
.hero, .note, .warning {
    opacity: 1 !important;
}
.hero p, .metric-note, .module-desc,
.note, .warning, .footer {
    color: #526B7B !important;
    opacity: 1 !important;
}

</style>
""", unsafe_allow_html=True)

MODULES = ["Overview", "Buffer Preparation", "Unit Converter", "Media Preparation", "Microbial Growth Simulator"]

with st.sidebar:
    st.markdown("""<div class="brand"><div class="brand-icon">🧬</div><div><div class="brand-name">SMARTLAB</div><div class="brand-sub">Biotechnology workspace</div></div></div>""", unsafe_allow_html=True)
    st.markdown("**WORKSPACE NAVIGATION**")
    selected = st.radio("Choose a module", MODULES, label_visibility="collapsed")
    st.markdown("---")
    st.caption("SMARTLAB PRO · EDUCATIONAL EDITION")

def heading(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.write(subtitle)

def result_card(label, value, note=""):
    st.markdown(f'<div class="result-panel"><div class="result-label">{label}</div><div class="result-value">{value}</div><div style="font-size:11px;color:#6D887D;margin-top:4px">{note}</div></div>', unsafe_allow_html=True)

if selected == "Overview":
    st.markdown("""<div class="hero"><div class="eyebrow">BIOTECHNOLOGY · DIGITAL LABORATORY</div><h1>SmartLab Preparation System</h1><p>A digital workspace for laboratory preparation calculations, scientific unit conversions, culture media planning and theoretical microbial growth exploration.</p></div>""", unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">WORKSPACE AT A GLANCE</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    for col, val, label, note in zip(cols, ["04","01","04","CSV"], ["CORE MODULES","BUFFER TOOL","MEDIA OPTIONS","DATA EXPORT"], ["Calculation and simulation tools","Henderson–Hasselbalch","Common preparation examples","Growth simulation records"]):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{val}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)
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
        ratio=10**(ph-pka)
        af=1/(1+ratio); bf=ratio/(1+ratio)
        total_mol=conc*vol/1_000_000
        am=total_mol*af*acid_mw; bm=total_mol*bf*base_mw
        c1,c2,c3=st.columns(3)
        with c1: result_card("Base : acid molar ratio",f"{ratio:.4f} : 1")
        with c2: result_card("Acid-form mass",f"{am:.4f} g",f"{af*100:.2f}% of total moles")
        with c3: result_card("Base-form mass",f"{bm:.4f} g",f"{bf*100:.2f}% of total moles")
        df=pd.DataFrame({"Component":["Acid form","Conjugate-base form"],"Mole fraction (%)":[af*100,bf*100],"Amount (mmol)":[total_mol*af*1000,total_mol*bf*1000],"Estimated mass (g)":[am,bm]})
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
    with c2:
        result_card("Converted result",f"{value*factor:,.6g} {target}",f"Conversion factor: {factor:g}")
        st.caption(f"{value:,.6g} {source} = {value*factor:,.6g} {target}")

elif selected == "Media Preparation":
    heading("MODULE 03 / CULTURE MEDIA","Media Preparation","Calculate dehydrated culture-medium powder required for a selected volume.")
    media={"LB Broth (illustrative)":25.0,"Nutrient Broth (illustrative)":13.0,"Nutrient Agar (illustrative)":28.0,"Custom medium":25.0}
    c1,c2=st.columns(2)
    with c1:
        medium=st.selectbox("Select medium",list(media))
        concentration=st.number_input("Required concentration (g/L)",min_value=.01,value=media[medium],step=.5)
    with c2:
        volume=st.number_input("Preparation volume (L)",min_value=.01,value=.5,step=.1)
        mass=concentration*volume
        result_card("Required dehydrated medium",f"{mass:.3f} g",f"For {volume:g} L at {concentration:g} g/L")
    st.markdown('<div class="note"><b>Calculation:</b> Mass (g) = concentration (g/L) × volume (L).</div>',unsafe_allow_html=True)
    st.markdown('<div class="warning"><b>Important:</b> Named-medium concentrations are illustrative defaults. Follow the manufacturer label and laboratory SOP for formulation, pH, sterilization and storage.</div>',unsafe_allow_html=True)
    if st.button("Create media preparation record"):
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
        times=np.arange(0,duration+interval/2,interval)
        times=times[times<=duration+1e-9]
        od=maximum/(1+((maximum-initial)/initial)*np.exp(-rate*times))
        df=pd.DataFrame({"Time (hours)":times,"Simulated OD600":od,"Glucose input (g/L)":glucose})
        c1,c2,c3=st.columns(3)
        with c1: result_card("Final simulated OD600",f"{od[-1]:.4f}",f"At {times[-1]:g} hours")
        with c2: result_card("Initial OD600",f"{initial:.3f}")
        with c3: result_card("Maximum OD600",f"{maximum:.3f}")
        fig=px.line(df,x="Time (hours)",y="Simulated OD600",markers=True,title="Theoretical logistic growth profile")
        fig.update_traces(line=dict(color="#277C68",width=3),marker=dict(size=6,color="#477BBD"))
        fig.update_layout(template="plotly_white",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="#FFFFFF",font=dict(family="DM Sans",color="#183247"),margin=dict(l=15,r=15,t=55,b=15))
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download simulation CSV",df.to_csv(index=False).encode(),"smartlab_growth_simulation.csv","text/csv")
        st.markdown('<div class="warning"><b>Model boundary:</b> This is a mathematical logistic simulation, not a trained machine-learning model or experimentally validated prediction. Glucose is recorded but does not change the curve in this version.</div>',unsafe_allow_html=True)

st.markdown('<div class="footer">🧬 SMARTLAB PRO &nbsp; | &nbsp; BIOTECHNOLOGY WORKSPACE<br><br>EDUCATIONAL USE ONLY · VERIFY WITH APPROVED LABORATORY PROCEDURES</div>',unsafe_allow_html=True)
