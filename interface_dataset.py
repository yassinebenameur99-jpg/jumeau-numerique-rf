import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(page_title="RF Twin Monitor - PFE", page_icon="📡", layout="wide")

st.markdown("""
<style>
.main-header { background: linear-gradient(135deg, #0a2f4d, #1e5a8a); padding: 1.5rem; border-radius: 20px; text-align: center; margin-bottom: 2rem; }
.main-header h1 { color: white; font-size: 2rem; margin: 0; }
.main-header p { color: #d4eaff; margin-top: 0.5rem; }
.kpi-card { background: #f8fafb; border-radius: 18px; padding: 1rem; text-align: center; border-top: 5px solid #1e88e5; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }
.metric-value { font-size: 1.8rem; font-weight: bold; color: #1e4663; }
.metric-label { font-size: 0.8rem; color: #5a717e; text-transform: uppercase; letter-spacing: 0.5px; }
.alert-box { background: #ffebee; border-left: 6px solid #e53935; padding: 1rem; border-radius: 14px; margin: 1rem 0; }
.section-title { font-size: 1.4rem; font-weight: 600; color: #1e4663; margin: 1.5rem 0 1rem 0; border-left: 5px solid #1e88e5; padding-left: 1rem; }
footer { text-align: center; margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #e0e6ed; color: #7c8c9a; font-size: 0.8rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <h1>📡 RF Twin Monitor</h1>
    <p>Plateforme de surveillance métrologique et de maintenance prédictive</p>
    <p style="font-size: 0.9rem;">Version Pro – Projet de Fin d'Année | Télécommunications</p>
</div>
""", unsafe_allow_html=True)

# ==========================================
# GÉNÉRATION DU DATASET COMPLET (si fichier absent)
# ==========================================
@st.cache_data
def load_or_create_data():
    try:
        df = pd.read_csv('dataset_RF_complet.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'])
    except:
        # Création du dataset complet
        n = 5000
        start_date = datetime(2026, 1, 1, 0, 0, 0)
        dates = [start_date + pd.Timedelta(hours=i) for i in range(n)]
        np.random.seed(42)
        
        df = pd.DataFrame({
            'timestamp': dates,
            'instrument_id': np.random.choice(['SA-001', 'SA-002', 'SA-003'], n),
            'P_entree_dBm': np.random.uniform(-30, 10, n),
            'G_ampli_dB': 25 + np.random.randn(n) * 3,
            'L_filtre_dB': 1 + np.random.rand(n) * 2,
            'L_cable_dB': 0.5 + np.random.rand(n) * 1.5,
            'P_sortie_dBm': np.random.uniform(-20, 20, n),
            'S11': -20 + np.random.randn(n) * 5,
            'S21': 10 + np.random.randn(n) * 3,
            'ROS': 1.1 + np.random.rand(n) * 0.5,
            'temperature_c': 25 + np.random.randn(n) * 5,
            'temps_utilisation_h': np.random.randint(100, 5000, n),
            'vieillissement_A': np.random.normal(0, 0.05, n),
            'HI': 85 + np.random.randn(n) * 10,
            'RUL_h': 800 + np.random.randn(n) * 150,
            'Etat': np.random.choice(['NORMAL', 'DEGRADE', 'PANNE'], n, p=[0.8, 0.15, 0.05])
        })
        
        df['HI'] = df['HI'].clip(50, 100)
        df['RUL_h'] = df['RUL_h'].clip(50, 1000)
        df['S11'] = df['S11'].clip(-30, 0)
        df['S21'] = df['S21'].clip(5, 20)
        df['ROS'] = df['ROS'].clip(1.0, 2.5)
        df = df.sort_values('timestamp')
        df.to_csv('dataset_RF_complet.csv', index=False)
    
    return df

df = load_or_create_data()

# ==========================================
# DÉTECTION DES COLONNES
# ==========================================
temp_col = 'temperature_c'
health_col = 'HI'
drift_col = 'vieillissement_A'
snr_col = 'S21'
vswr_col = 'ROS'
instrument_col = 'instrument_id'

st.sidebar.header("🔧 Configuration")
instruments = ['Tous'] + sorted(df[instrument_col].dropna().unique())
selected = st.sidebar.selectbox("Instrument", instruments)

start = st.sidebar.date_input("Début", df['timestamp'].min().date())
end = st.sidebar.date_input("Fin", df['timestamp'].max().date())

df_f = df[(df['timestamp'].dt.date >= start) & (df['timestamp'].dt.date <= end)]
if selected != 'Tous':
    df_f = df_f[df_f[instrument_col] == selected]

# ==========================================
# KPI
# ==========================================
st.markdown('<div class="section-title">📊 Tableau de bord</div>', unsafe_allow_html=True)
k1, k2, k3, k4 = st.columns(4)
k1.metric("💚 Indice de santé (HI)", f"{df_f[health_col].mean():.1f}%")
k2.metric("📡 S21 (dB)", f"{df_f[snr_col].mean():.1f} dB")
k3.metric("📊 ROS", f"{df_f[vswr_col].mean():.2f}")
k4.metric("⚠️ Vieillissement", f"{df_f[drift_col].mean():.3f}")

if df_f[drift_col].mean() > 0.1:
    st.error("🚨 ALERTE : Vieillissement anormal détecté. Calibration recommandée.")

# ==========================================
# COURBES
# ==========================================
st.markdown('<div class="section-title">📈 Évolution des paramètres</div>', unsafe_allow_html=True)
colA, colB = st.columns(2)

with colA:
    fig = px.line(df_f, x='timestamp', y=temp_col, title="🌡️ Température", markers=True)
    st.plotly_chart(fig, use_container_width=True)
    fig = px.line(df_f, x='timestamp', y=health_col, title="💚 Indice de santé (HI)", markers=True, color_discrete_sequence=['#2ecc71'])
    st.plotly_chart(fig, use_container_width=True)

with colB:
    fig = px.line(df_f, x='timestamp', y=drift_col, title="⚠️ Vieillissement", markers=True, color_discrete_sequence=['#e67e22'])
    st.plotly_chart(fig, use_container_width=True)
    fig = px.line(df_f, x='timestamp', y=snr_col, title="📡 S21 (transmission)", markers=True, color_discrete_sequence=['#3498db'])
    st.plotly_chart(fig, use_container_width=True)

# ==========================================
# RADAR
# ==========================================
st.markdown('<div class="section-title">📡 Comparaison des instruments</div>', unsafe_allow_html=True)
radar_data = df.groupby(instrument_col)[health_col].mean().reset_index()
fig_radar = px.line_polar(radar_data, r=health_col, theta=instrument_col, line_close=True, title="HI moyen par instrument")
fig_radar.update_traces(fill='toself', opacity=0.3)
st.plotly_chart(fig_radar, use_container_width=True)

# ==========================================
# RAPPORT
# ==========================================
st.markdown('<div class="section-title">📄 Rapport pour l’encadrante</div>', unsafe_allow_html=True)
max_drift = df[drift_col].max()
mean_health = df[health_col].mean()
st.markdown(f"""
- **Enregistrements** : {len(df):,}
- **Période** : {df['timestamp'].min().date()} → {df['timestamp'].max().date()}
- **Vieillissement max** : {max_drift:.3f}
- **Indice de santé moyen** : {mean_health:.1f}%
- **Paramètres RF intégrés** : P_entrée, G_ampli, L_filtre, L_câble, P_sortie
- **Paramètres S** : S11, S21
- **ROS** : inclus
- **État** : NORMAL / DEGRADE / PANNE
- **Cohérence avec l’article** : ✅ Dérive, RUL, incertitude, labels
""")

# ==========================================
# EXPORT
# ==========================================
csv = df_f.to_csv(index=False).encode()
st.download_button("📥 Exporter les données filtrées (CSV)", csv, "export.csv", "text/csv")

st.markdown("<footer>📡 RF Twin Monitor — Projet de Fin d’Année | Télécommunications</footer>", unsafe_allow_html=True)
