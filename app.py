"""Interface Streamlit : generateur de QR "Scanne pour payer" (style Simple).

Lancer :  streamlit run app.py
Mot de passe optionnel : variable d'environnement APP_PASSWORD
ou .streamlit/secrets.toml  ->  APP_PASSWORD = "..."
"""
import base64
import hmac
import os
from pathlib import Path

import streamlit as st

import qr_simple as backend

DEFAULT_LOGO = Path(__file__).parent / "assets" / "logo_simple.png"

st.set_page_config(
    page_title="Generateur QR de paiement",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ------------------------------------------------------------------ Style SaaS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', system-ui, sans-serif; }
.stApp { background: #F6F7FB; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1120px; }

.hero { display:flex; align-items:center; gap:14px; margin-bottom: 6px; }
.hero .logo { width:44px; height:44px; border-radius:12px;
  background: linear-gradient(135deg,#7C0AEA,#A855F7); color:#fff;
  display:flex; align-items:center; justify-content:center; font-weight:700; font-size:22px;
  box-shadow: 0 6px 16px rgba(124,10,234,.35); }
.hero h1 { font-size: 1.55rem; font-weight: 700; color:#11151C; margin:0; letter-spacing:-.02em; }
.sub { color:#6B7280; font-size:.95rem; margin: 0 0 1.4rem 58px; }

div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] .card-marker) {
  background:#fff; border:1px solid #E7E9F0; border-radius:16px; padding: 1.1rem 1.2rem;
  box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(16,24,40,.05);
}
.card-title { font-weight:600; color:#11151C; font-size:1.02rem; margin-bottom:.15rem; }
.card-sub { color:#6B7280; font-size:.85rem; margin-bottom:.6rem; }

.stTextInput label p { font-weight:500; color:#374151; font-size:.85rem; }
.stTextInput input { border-radius:10px; border:1px solid #D9DCE6; background:#FBFBFD; }
.stTextInput input:focus { border-color:#7C0AEA; box-shadow:0 0 0 3px rgba(124,10,234,.15); }

div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button {
  background: linear-gradient(135deg,#7C0AEA,#9333EA); color:#fff; border:0;
  border-radius:10px; padding:.6rem 1rem; font-weight:600;
  box-shadow:0 4px 12px rgba(124,10,234,.3); }
div[data-testid="stFormSubmitButton"] > button:hover { filter:brightness(1.07); color:#fff; }
div[data-testid="stDownloadButton"] > button {
  border-radius:10px; border:1px solid #D9DCE6; background:#fff; color:#11151C; font-weight:600; }
div[data-testid="stDownloadButton"] > button:hover { border-color:#7C0AEA; color:#7C0AEA; }

.empty { text-align:center; color:#9AA1B2; padding: 4rem 1rem; border:1.5px dashed #D9DCE6;
  border-radius:14px; background:#FBFBFD; }
.chip { display:inline-block; padding:2px 10px; border-radius:999px; background:#F3E8FF;
  color:#6D0FD0; font-size:.78rem; font-weight:600; }
.kv { display:flex; justify-content:space-between; padding:.45rem 0; border-bottom:1px solid #EEF0F5;
  font-size:.9rem; }
.kv span:first-child { color:#6B7280; } .kv span:last-child { color:#11151C; font-weight:600; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ Acces
def _expected_password():
    try:
        pwd = st.secrets.get("APP_PASSWORD")
    except Exception:
        pwd = None
    return pwd or os.environ.get("APP_PASSWORD")


def require_login():
    expected = _expected_password()
    if not expected or st.session_state.get("auth_ok"):
        return
    _, mid, _ = st.columns([1, 1, 1])
    with mid:
        st.markdown('<div class="hero"><div class="logo">S</div><h1>Acces equipe</h1></div>',
                    unsafe_allow_html=True)
        with st.form("login"):
            pwd = st.text_input("Mot de passe", type="password")
            ok = st.form_submit_button("Se connecter", width="stretch")
        if ok:
            if hmac.compare_digest(pwd.encode(), expected.encode()):
                st.session_state["auth_ok"] = True
                st.rerun()
            else:
                st.error("Mot de passe incorrect.")
    st.stop()


require_login()


# ------------------------------------------------------------------ Helpers
def format_rib(rib):
    return f"{rib[:3]} {rib[3:6]} {rib[6:22]} {rib[22:]}"


def print_button(png_bytes):
    b64 = base64.b64encode(png_bytes).decode()
    html = (
        f"""
        <style>
          body {{ margin:0; font-family: Inter, system-ui, sans-serif; }}
          button {{ width:100%; padding:.55rem 1rem; border-radius:10px; border:1px solid #D9DCE6;
                   background:#fff; font-weight:600; font-size:14px; cursor:pointer; color:#11151C; }}
          button:hover {{ border-color:#7C0AEA; color:#7C0AEA; }}
          img {{ display:none; }}
          @media print {{ button {{ display:none; }} img {{ display:block; width:11cm; margin:2cm auto; }} }}
        </style>
        <button onclick="window.print()">Imprimer directement</button>
        <img src="data:image/png;base64,{b64}">
        """
    )
    if hasattr(st, "iframe"):
        st.iframe(html, height=48)
    else:  # anciennes versions de Streamlit
        import streamlit.components.v1 as components
        components.html(html, height=48)


# ------------------------------------------------------------------ En-tete
st.markdown(
    '<div class="hero"><div class="logo">S</div><h1>Generateur de QR de paiement</h1></div>'
    '<p class="sub">Saisissez les informations du beneficiaire, le QR est pret a imprimer.</p>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("**Parametres**")
    uploaded_logo = st.file_uploader("Logo au centre du QR (PNG)", type=["png"])
    st.caption("Sans fichier, le logo par defaut est utilise s'il existe dans assets/, "
               "sinon un S violet.")

logo_src = uploaded_logo if uploaded_logo else (DEFAULT_LOGO if DEFAULT_LOGO.exists() else None)

left, right = st.columns([5, 6], gap="large")

# ------------------------------------------------------------------ Formulaire
with left:
    with st.container(border=True):
        st.markdown('<div class="card-marker"></div><div class="card-title">Beneficiaire</div>'
                    '<div class="card-sub">Ces informations seront encodees dans le QR.</div>',
                    unsafe_allow_html=True)
        with st.form("qr_form", border=False):
            c1, c2 = st.columns(2)
            prenom = c1.text_input("Prenom", placeholder="Prenom du beneficiaire")
            nom = c2.text_input("Nom", placeholder="Nom du beneficiaire")
            rib = st.text_input("RIB (24 chiffres)", placeholder="24 chiffres, commence par 007",
                                max_chars=40)
            submitted = st.form_submit_button("Generer le QR code", width="stretch")

        if submitted:
            try:
                if not prenom.strip() or not nom.strip():
                    raise ValueError("Le prenom et le nom sont obligatoires.")
                payload = backend.build_payload(prenom, nom, rib)
                rib_clean = backend.clean_rib(rib)
                name = backend.clean_name(prenom, nom)
                label = name
                card = backend.render(payload, logo_path=logo_src, label=label)
                if hasattr(logo_src, "seek"):
                    logo_src.seek(0)
                pdf = backend.payload_to_print_pdf(payload, logo_path=logo_src, label=label)
                st.session_state["result"] = {
                    "payload": payload,
                    "name": name,
                    "rib": rib_clean,
                    "png": backend.card_to_png_bytes(card),
                    "pdf": pdf,
                    "truncated": len(f"{prenom} {nom}".strip()) > 25,
                }
            except ValueError as e:
                st.session_state.pop("result", None)
                st.error(str(e))

# ------------------------------------------------------------------ Resultat
with right:
    with st.container(border=True):
        st.markdown('<div class="card-marker"></div><div class="card-title">Apercu</div>',
                    unsafe_allow_html=True)
        res = st.session_state.get("result")
        if not res:
            st.markdown('<div class="empty">Le QR code apparaitra ici<br>apres generation.</div>',
                        unsafe_allow_html=True)
        else:
            _, mid, _ = st.columns([1, 6, 1])
            mid.image(res["png"], width="stretch")

            st.markdown(
                f'<span class="chip">QR genere</span>'
                f'<div class="kv"><span>Beneficiaire</span><span>{res["name"]}</span></div>'
                f'<div class="kv"><span>RIB</span><span>{format_rib(res["rib"])}</span></div>',
                unsafe_allow_html=True,
            )
            if res["truncated"]:
                st.warning("Le nom depasse 25 caracteres : il a ete tronque dans le QR.")

            st.write("")
            d1, d2 = st.columns(2)
            slug = res["name"].replace(" ", "_")
            d1.download_button("Telecharger PNG", res["png"], f"qr_{slug}.png", "image/png",
                               width="stretch")
            d2.download_button("Telecharger PDF (A5)", res["pdf"], f"qr_{slug}.pdf",
                               "application/pdf", width="stretch")
            print_button(res["png"])

            with st.expander("Details techniques"):
                st.code(res["payload"], language=None)

st.caption("Les donnees saisies ne sont ni enregistrees ni envoyees a un tiers : "
           "elles restent dans la session du navigateur.")