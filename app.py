import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from math import pi
import io

# Compatibilité NumPy 1.x (np.trapz) et NumPy 2.x (np.trapezoid)
def _trapz(y, x):
    try:
        return np.trapezoid(y, x)
    except AttributeError:
        return np.trapz(y, x)

# ─── Configuration de la page ────────────────────────────────────────────────
st.set_page_config(
    page_title="TIPE — Suivi Solaire Bi-Axial",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CSS personnalisé ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Fond principal */
    .main { background-color: #f8f9fa; }

    /* En-tête principal */
    .hero-box {
        background: linear-gradient(135deg, #0a2342 0%, #1a3a5c 60%, #2255a4 100%);
        border-radius: 14px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        color: white;
        box-shadow: 0 4px 18px rgba(10,35,66,0.18);
    }
    .hero-box h1 { font-size: 2rem; margin: 0 0 0.3rem 0; }
    .hero-box h3 { font-size: 1.1rem; font-weight: 400; margin: 0 0 0.7rem 0; opacity: 0.88; }
    .hero-badge {
        display: inline-block;
        background: rgba(255,165,0,0.85);
        color: #0a2342;
        font-weight: 700;
        padding: 0.25rem 1rem;
        border-radius: 20px;
        font-size: 0.95rem;
        margin-top: 0.4rem;
    }

    /* Blocs informatifs */
    .info-card {
        background: #ffffff;
        border-left: 5px solid #2255a4;
        border-radius: 8px;
        padding: 1rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .warn-card {
        background: #fff8e1;
        border-left: 5px solid #f9a825;
        border-radius: 8px;
        padding: 1rem 1.4rem;
        margin-bottom: 1rem;
    }
    .success-card {
        background: #e8f5e9;
        border-left: 5px solid #2e7d32;
        border-radius: 8px;
        padding: 1rem 1.4rem;
        margin-bottom: 1rem;
    }
    .section-title {
        color: #0a2342;
        font-size: 1.2rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: #0a2342;
    }
    [data-testid="stSidebar"] * { color: #e8edf3 !important; }
    [data-testid="stSidebar"] .stSlider > label { color: #f0a500 !important; font-weight: 600 !important; }
    [data-testid="stSidebar"] h2 { color: #f0a500 !important; }

    /* Métriques */
    div[data-testid="metric-container"] {
        background: white;
        border-radius: 10px;
        padding: 0.8rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    }
</style>
""", unsafe_allow_html=True)

# ─── En-tête hero ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-box">
  <h1>☀️ TIPE — Suivi Solaire Bi-Axial</h1>
  <h3>Optimisation du rendement d'un panneau solaire photovoltaïque par orientation automatique</h3>
  <span class="hero-badge">Candidat : Salah Eddine Chadli</span>
</div>
""", unsafe_allow_html=True)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Paramètres de simulation")
    st.markdown("---")

    if "loaded" not in st.session_state:
        st.session_state.loaded = False

    if st.button("🔄 Charger un scénario réaliste", use_container_width=True):
        st.session_state.loaded = True

    st.markdown("---")

    if st.session_state.loaded:
        default_pmax = 100
        default_lever = 6
        default_coucher = 18
        default_motor = 0.06
        default_err = 2.0
        default_fluct = 1.5
    else:
        default_pmax = 0
        default_lever = 0
        default_coucher = 0
        default_motor = 0.0
        default_err = 0.0
        default_fluct = 0.0

    Pmax = st.slider("🔋 Puissance max du panneau Pmax (W)", 0, 400, default_pmax, step=5)
    start_hour = st.slider("🌅 Heure de lever du soleil (h)", 0, 12, default_lever)
    end_hour = st.slider("🌇 Heure de coucher du soleil (h)", 0, 23, default_coucher)
    motor_consumption = st.slider("⚡ Consommation des moteurs (W)", 0.0, 5.0, float(default_motor), step=0.01)
    mean_error = st.slider("📐 Erreur moyenne du suiveur réel (°)", 0.0, 15.0, float(default_err), step=0.5)
    fluct_error = st.slider("〰️ Fluctuation de l'erreur angulaire (°)", 0.0, 10.0, float(default_fluct), step=0.5)
    dt_minutes = st.slider("⏱️ Pas de calcul (minutes)", 1, 30, 5)

    st.markdown("---")
    st.markdown("**Thème TIPE 2026** : *Cycles et Boucles*")
    st.markdown("**Lycée** : CPGE")

# ─── Validation des paramètres ────────────────────────────────────────────────
params_ok = (Pmax > 0) and (end_hour > start_hour)

# ─── Fonction de simulation ───────────────────────────────────────────────────
def simulate(Pmax, start_hour, end_hour, motor_consumption, mean_error, fluct_error, dt_minutes):
    dt = dt_minutes / 60.0
    t = np.arange(start_hour, end_hour + dt, dt)
    if len(t) < 2:
        return None

    # Élévation solaire simplifiée
    elevation = 90 * np.sin(pi * (t - start_hour) / (end_hour - start_hour))
    elevation = np.clip(elevation, 0, 90)

    # Panneau fixe (inclinaison fixe ≈ élévation solaire à midi)
    P_fixed = Pmax * np.sin(np.radians(elevation))
    P_fixed = np.maximum(P_fixed, 0)

    # Suiveur idéal (toujours perpendiculaire)
    P_tracker_ideal = np.full_like(t, Pmax)

    # Suiveur réel (avec erreur angulaire + bruit + consommation moteur)
    np.random.seed(42)
    noise = np.random.normal(0, 0.3, len(t))
    periodic = fluct_error * np.sin(2 * pi * (t - start_hour) / (end_hour - start_hour))
    error_total = mean_error + periodic + noise
    theta_real = 90 - error_total
    theta_real = np.clip(theta_real, 0, 90)
    P_tracker_real_gross = Pmax * np.sin(np.radians(theta_real))
    P_tracker_real_net = np.maximum(P_tracker_real_gross - motor_consumption, 0)

    # Énergies (Wh) via intégration numérique
    E_fixed = _trapz(P_fixed, t)
    E_ideal = _trapz(P_tracker_ideal, t)
    E_real_net = _trapz(P_tracker_real_net, t)

    df = pd.DataFrame({
        "Heure (h)": np.round(t, 3),
        "Élévation solaire (°)": np.round(elevation, 2),
        "Puissance fixe (W)": np.round(P_fixed, 3),
        "Puissance suiveur idéal (W)": np.round(P_tracker_ideal, 3),
        "Erreur angulaire (°)": np.round(error_total, 3),
        "Puissance suiveur réel net (W)": np.round(P_tracker_real_net, 3),
    })

    return {
        "t": t, "elevation": elevation,
        "P_fixed": P_fixed,
        "P_ideal": P_tracker_ideal,
        "P_real": P_tracker_real_net,
        "E_fixed": E_fixed,
        "E_ideal": E_ideal,
        "E_real": E_real_net,
        "df": df,
    }

# ─── Onglets ──────────────────────────────────────────────────────────────────
tabs = st.tabs(["🎯 Objectif", "📐 Modèle théorique", "📊 Simulation journalière",
                "⚡ Bilan énergétique", "✅ Validation scientifique", "📋 Données simulées"])

# ═══════════════════════════════════════════════════════
# ONGLET 1 — Objectif
# ═══════════════════════════════════════════════════════
with tabs[0]:
    st.markdown("""
    <div class="info-card">
      <div class="section-title">🎯 Pourquoi cette simulation ?</div>
      <p>Un panneau solaire photovoltaïque <b>fixe</b> ne capte l'énergie solaire de façon optimale qu'à un instant précis de la journée.
      En revanche, un système de <b>suivi bi-axial</b> réoriente le panneau en continu pour qu'il reste perpendiculaire aux rayons solaires,
      maximisant ainsi le flux lumineux intercepté et donc la puissance électrique produite.</p>
      <p>Cette plateforme simule, compare et valide numériquement le gain apporté par le suivi solaire bi-axial.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="info-card">
          <div class="section-title">🔄 Lien avec le thème TIPE 2026 — « Cycles et Boucles »</div>
          <ul>
            <li><b>Boucle de recherche :</b> Le système effectue en permanence un cycle de lecture des capteurs (photorésistances ou GPS/horloge astronomique), de comparaison avec la position optimale et de déclenchement de correction moteur.</li>
            <li><b>Boucle de suivi :</b> Une boucle de régulation asservit la position angulaire du panneau (azimut + élévation) à la trajectoire solaire calculée ou mesurée.</li>
            <li><b>Cycle journalier :</b> La trajectoire solaire suit un cycle quotidien (lever → zénith → coucher) que le système doit parcourir sans interruption.</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="info-card">
          <div class="section-title">✅ Ce que la simulation permet de valider</div>
          <ul>
            <li>La <b>loi de rendement angulaire</b> R = 100 × sin(θ).</li>
            <li>Le <b>gain énergétique journalier</b> du suiveur par rapport au panneau fixe.</li>
            <li>L'impact de l'<b>erreur angulaire</b> et de la <b>consommation moteur</b> sur le gain net réel.</li>
            <li>La <b>rentabilité globale</b> du système de suivi bi-axial dans des conditions réalistes.</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="warn-card">
      <b>⚠️ Hypothèses simplificatrices :</b> Ciel parfaitement dégagé · Panneau idéal sans pertes thermiques ·
      Modèle d'élévation solaire sinusoïdal · Consommation moteur constante · Aucune perte câble ni onduleur.
    </div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
# ONGLET 2 — Modèle théorique
# ═══════════════════════════════════════════════════════
with tabs[1]:
    st.markdown("""
    <div class="info-card">
      <div class="section-title">📐 Loi du rendement angulaire</div>
      <p>La puissance produite par un panneau photovoltaïque dépend de l'angle θ entre la normale au panneau et les rayons solaires :</p>
      <p style="text-align:center; font-size:1.4rem; font-weight:700; color:#0a2342;">
        P(θ) = P<sub>max</sub> × sin(θ) &nbsp;&nbsp;⟹&nbsp;&nbsp; R(θ) = 100 × sin(θ) %
      </p>
      <p>Le rendement est <b>maximal</b> (100 %) quand θ = 90° (perpendiculaire), et nul quand θ = 0° (parallèle).</p>
    </div>
    """, unsafe_allow_html=True)

    # Courbe R(θ)
    theta_vals = np.linspace(0, 90, 300)
    R_vals = 100 * np.sin(np.radians(theta_vals))

    fig, ax = plt.subplots(figsize=(9, 4))
    fig.patch.set_facecolor("#f8f9fa")
    ax.set_facecolor("#f8f9fa")
    ax.plot(theta_vals, R_vals, color="#2255a4", lw=2.5, label="R(θ) = 100·sin(θ)")
    ax.fill_between(theta_vals, R_vals, alpha=0.12, color="#2255a4")
    ax.axvline(90, color="#f0a500", lw=1.5, ls="--", label="θ = 90° → Rmax")
    ax.axhline(100, color="#e74c3c", lw=1, ls=":", alpha=0.6)
    ax.set_xlabel("Angle θ (°)", fontsize=12)
    ax.set_ylabel("Rendement R (%)", fontsize=12)
    ax.set_title("Rendement angulaire d'un panneau PV", fontsize=13, fontweight="bold", color="#0a2342")
    ax.legend(fontsize=11)
    ax.set_xlim(0, 90); ax.set_ylim(0, 105)
    ax.grid(True, alpha=0.3)
    for spine in ax.spines.values(): spine.set_color("#cccccc")
    st.pyplot(fig)
    plt.close()

    col1, col2, col3 = st.columns(3)
    col1.metric("R(30°)", "50.0 %")
    col2.metric("R(60°)", "86.6 %")
    col3.metric("R(90°)", "100.0 %")

    st.markdown("""
    <div class="warn-card">
      <b>Interprétation physique :</b> La perte de rendement est non-linéaire. Passer de θ=60° à θ=90°
      apporte +13 % alors que passer de θ=0° à θ=30° n'apporte que +50 %. Le suivi est donc surtout
      bénéfique en début et fin de journée, quand l'angle d'incidence est faible.
    </div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
# ONGLET 3 — Simulation journalière
# ═══════════════════════════════════════════════════════
with tabs[2]:
    if not params_ok:
        st.markdown("""
        <div class="warn-card">
          <b>⚠️ Paramètres insuffisants.</b> Veuillez choisir des paramètres réalistes pour lancer la simulation.<br>
          Utilisez le bouton <i>"Charger un scénario réaliste"</i> dans la barre latérale, ou réglez manuellement
          la puissance maximale (> 0 W) et les heures de lever/coucher.
        </div>
        """, unsafe_allow_html=True)
    else:
        res = simulate(Pmax, start_hour, end_hour, motor_consumption, mean_error, fluct_error, dt_minutes)
        if res is None:
            st.error("Erreur de simulation. Vérifiez les paramètres.")
        else:
            fig, ax = plt.subplots(figsize=(11, 5))
            fig.patch.set_facecolor("#f8f9fa")
            ax.set_facecolor("#f8f9fa")

            ax.fill_between(res["t"], res["P_fixed"], res["P_ideal"],
                            alpha=0.13, color="#f0a500", label="_Zone de gain")
            ax.plot(res["t"], res["P_fixed"], color="#e74c3c", lw=2,
                    label="Panneau fixe", ls="-")
            ax.plot(res["t"], res["P_ideal"], color="#2255a4", lw=2,
                    label="Suiveur idéal", ls="--")
            ax.plot(res["t"], res["P_real"], color="#27ae60", lw=2,
                    label="Suiveur réel (net)", ls="-.")

            patch = mpatches.Patch(color="#f0a500", alpha=0.3, label="Zone de gain")
            handles, labels = ax.get_legend_handles_labels()
            ax.legend(handles=handles + [patch], fontsize=10, loc="upper right")

            ax.set_xlabel("Heure de la journée (h)", fontsize=12)
            ax.set_ylabel("Puissance produite (W)", fontsize=12)
            ax.set_title(f"Puissance journalière — Panneau {Pmax} W | {start_hour}h–{end_hour}h",
                         fontsize=13, fontweight="bold", color="#0a2342")
            ax.set_xlim(start_hour, end_hour)
            ax.set_ylim(bottom=0)
            ax.grid(True, alpha=0.25)
            for spine in ax.spines.values(): spine.set_color("#cccccc")
            st.pyplot(fig)
            plt.close()

            st.markdown("""
            <div class="info-card">
              <b>Lecture du graphique :</b>
              <ul>
                <li><span style="color:#e74c3c"><b>Rouge</b></span> — Panneau fixe : puissance dépend directement de l'élévation solaire.</li>
                <li><span style="color:#2255a4"><b>Bleu</b></span> — Suiveur idéal : perpendiculaire parfaite en tout temps → P = P<sub>max</sub>.</li>
                <li><span style="color:#27ae60"><b>Vert</b></span> — Suiveur réel net : erreur angulaire + consommation moteur déduite.</li>
                <li><span style="color:#f0a500"><b>Zone orange</b></span> — Gain énergétique brut du suivi.</li>
              </ul>
            </div>
            """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
# ONGLET 4 — Bilan énergétique
# ═══════════════════════════════════════════════════════
with tabs[3]:
    if not params_ok:
        st.markdown("""
        <div class="warn-card">
          <b>⚠️ Paramètres insuffisants.</b> Veuillez choisir des paramètres réalistes pour lancer la simulation.
        </div>
        """, unsafe_allow_html=True)
    else:
        res = simulate(Pmax, start_hour, end_hour, motor_consumption, mean_error, fluct_error, dt_minutes)
        if res is None:
            st.error("Erreur de simulation. Vérifiez les paramètres.")
        else:
            E_f = res["E_fixed"]
            E_i = res["E_ideal"]
            E_r = res["E_real"]

            gain_ideal = ((E_i - E_f) / E_f * 100) if E_f > 0 else 0
            gain_reel = ((E_r - E_f) / E_f * 100) if E_f > 0 else 0

            st.markdown("### ⚡ Métriques énergétiques journalières")
            c1, c2, c3 = st.columns(3)
            c1.metric("Énergie – Panneau fixe", f"{E_f:.1f} Wh")
            c2.metric("Énergie – Suiveur idéal", f"{E_i:.1f} Wh", f"+{gain_ideal:.1f} %")
            c3.metric("Énergie – Suiveur réel net", f"{E_r:.1f} Wh",
                      f"{'+' if gain_reel >= 0 else ''}{gain_reel:.1f} %")

            st.markdown("---")

            # Graphique barres
            fig, ax = plt.subplots(figsize=(8, 4.5))
            fig.patch.set_facecolor("#f8f9fa")
            ax.set_facecolor("#f8f9fa")
            labels = ["Panneau fixe", "Suiveur idéal", "Suiveur réel net"]
            values = [E_f, E_i, E_r]
            colors = ["#e74c3c", "#2255a4", "#27ae60"]
            bars = ax.bar(labels, values, color=colors, width=0.5, edgecolor="white", linewidth=1.5)
            for bar, val in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                        f"{val:.1f} Wh", ha="center", va="bottom", fontweight="bold", fontsize=11)
            ax.set_ylabel("Énergie journalière (Wh)", fontsize=12)
            ax.set_title("Comparaison des énergies journalières", fontsize=13,
                         fontweight="bold", color="#0a2342")
            ax.set_ylim(0, max(values) * 1.18)
            ax.grid(True, axis="y", alpha=0.25)
            for spine in ax.spines.values(): spine.set_color("#cccccc")
            st.pyplot(fig)
            plt.close()

            # Tableau récap
            df_bilan = pd.DataFrame({
                "Système": labels,
                "Énergie (Wh)": [f"{v:.2f}" for v in values],
                "Gain vs fixe (%)": ["—", f"+{gain_ideal:.2f} %",
                                      f"{'+' if gain_reel >= 0 else ''}{gain_reel:.2f} %"],
            })
            st.dataframe(df_bilan, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════
# ONGLET 5 — Validation scientifique
# ═══════════════════════════════════════════════════════
with tabs[4]:
    if not params_ok:
        st.markdown("""
        <div class="warn-card">
          <b>⚠️ Paramètres insuffisants.</b> Veuillez choisir des paramètres réalistes pour lancer la simulation.
        </div>
        """, unsafe_allow_html=True)
    else:
        res = simulate(Pmax, start_hour, end_hour, motor_consumption, mean_error, fluct_error, dt_minutes)
        if res is None:
            st.error("Erreur de simulation. Vérifiez les paramètres.")
        else:
            E_f = res["E_fixed"]
            E_r = res["E_real"]
            gain_reel = ((E_r - E_f) / E_f * 100) if E_f > 0 else 0

            if gain_reel > 0:
                st.markdown(f"""
                <div class="success-card">
                  <div class="section-title">✅ Solution validée numériquement</div>
                  <p>Le suiveur solaire bi-axial réel produit <b>{gain_reel:.2f} %</b> d'énergie supplémentaire
                  par rapport au panneau fixe, même en tenant compte de l'erreur angulaire de <b>{mean_error}°</b>
                  et de la consommation moteur de <b>{motor_consumption} W</b>.</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="warn-card">
                  <div class="section-title">⚠️ Bilan net négatif</div>
                  <p>Avec les paramètres actuels, le gain réel net est de <b>{gain_reel:.2f} %</b>.
                  La consommation des moteurs ou l'erreur angulaire est trop élevée.
                  Essayez de réduire ces valeurs pour que le système soit rentable.</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("""
            <div class="info-card">
              <div class="section-title">🔬 Analyse des résultats</div>
              <ul>
                <li><b>Le suiveur compense les pertes d'orientation :</b> En fin de matinée et en début d'après-midi,
                l'angle d'incidence d'un panneau fixe est faible et son rendement chute. Le suiveur maintient
                R ≈ 100 % durant toute la journée.</li>
                <li><b>L'erreur angulaire est limitante :</b> Une erreur de 2° réduit le rendement de seulement
                (1 − sin(88°)) ≈ 0,06 %, ce qui est négligeable face au gain apporté.</li>
                <li><b>La consommation moteur est faible :</b> Pour un panneau de 100 W, 0.06 W consommés
                représentent 0.06 % de la puissance maximale — un bilan très favorable.</li>
                <li><b>Le suivi bi-axial est pertinent :</b> En ajustant simultanément azimut et élévation,
                le panneau reste perpendiculaire aux rayons solaires en tout instant et par toute latitude.</li>
              </ul>
            </div>

            <div class="info-card">
              <div class="section-title">🔄 La boucle de suivi — cœur du système</div>
              <p>Le système fonctionne comme une <b>boucle de régulation fermée</b> :</p>
              <ol>
                <li><b>Mesure :</b> Capteurs (photorésistances LDR ou encodeurs) lisent la position angulaire actuelle.</li>
                <li><b>Calcul de l'erreur :</b> Comparaison avec la consigne (trajectoire solaire astronomique).</li>
                <li><b>Correction :</b> Les moteurs pas-à-pas corrigent l'azimut et l'élévation.</li>
                <li><b>Vérification :</b> La boucle recommence (cycle toutes les quelques minutes).</li>
              </ol>
              <p>Ce cycle continu est précisément au cœur du thème TIPE 2026 — <b>Cycles et Boucles</b>.</p>
            </div>
            """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
# ONGLET 6 — Données simulées
# ═══════════════════════════════════════════════════════
with tabs[5]:
    if not params_ok:
        st.markdown("""
        <div class="warn-card">
          <b>⚠️ Paramètres insuffisants.</b> Veuillez choisir des paramètres réalistes pour lancer la simulation.
        </div>
        """, unsafe_allow_html=True)
    else:
        res = simulate(Pmax, start_hour, end_hour, motor_consumption, mean_error, fluct_error, dt_minutes)
        if res is None:
            st.error("Erreur de simulation. Vérifiez les paramètres.")
        else:
            df = res["df"]
            st.markdown(f"**{len(df)} points de mesure simulés** | Pas de calcul : {dt_minutes} min")
            st.dataframe(df, use_container_width=True, hide_index=True)

            csv_data = df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
            st.download_button(
                label="📥 Télécharger les données (CSV)",
                data=csv_data,
                file_name="simulation_suivi_solaire.csv",
                mime="text/csv",
                use_container_width=True,
            )

            st.markdown("""
            <div class="info-card">
              <b>ℹ️ Format CSV :</b> Séparateur point-virgule, virgule décimale — compatible Excel France.
            </div>
            """, unsafe_allow_html=True)

# ─── Pied de page ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center; color:#888; font-size:0.82rem;'>"
    "Plateforme TIPE · Suivi Solaire Bi-Axial · Candidat : Salah Eddine Chadli · "
    "Thème 2026 : Cycles et Boucles</p>",
    unsafe_allow_html=True
)
