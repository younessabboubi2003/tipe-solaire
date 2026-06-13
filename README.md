# ☀️ TIPE — Suivi Solaire Bi-Axial

**Optimisation du rendement d'un panneau solaire photovoltaïque par orientation automatique**

**Candidat :** Salah Eddine Chadli  
**Thème TIPE 2026 :** Cycles et Boucles

---

## Description

Plateforme Streamlit pédagogique et scientifique permettant de simuler, comparer et valider
l'intérêt d'un suiveur solaire bi-axial par rapport à un panneau photovoltaïque fixe.

### Ce que la plateforme permet de faire

- Visualiser la **loi de rendement angulaire** R = 100 × sin(θ)
- Simuler la **puissance journalière** pour trois systèmes :
  - Panneau fixe
  - Suiveur solaire idéal
  - Suiveur solaire réel avec erreur angulaire et consommation moteur
- Calculer le **gain énergétique journalier** (Wh) et le **gain net réel** (%)
- Valider numériquement la **pertinence du suivi bi-axial**
- Exporter les données simulées en **CSV**

---

## Installation

### Prérequis

- Python 3.8 ou supérieur
- pip

### Étapes

```bash
# 1. Cloner ou télécharger le projet
cd tipe_solaire

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Lancer l'application
streamlit run app.py
```

L'application s'ouvre automatiquement dans votre navigateur à l'adresse :
`http://localhost:8501`

---

## Structure des fichiers

```
tipe_solaire/
├── app.py              # Application Streamlit principale
├── requirements.txt    # Dépendances Python
└── README.md           # Ce fichier
```

---

## Utilisation

1. **Au démarrage**, tous les paramètres sont à zéro. L'application affiche un message d'avertissement.
2. **Cliquez sur "Charger un scénario réaliste"** dans la barre latérale pour initialiser des paramètres typiques.
3. **Ajustez les paramètres** selon votre configuration :
   - Puissance maximale du panneau (W)
   - Heures de lever/coucher du soleil
   - Consommation des moteurs (W)
   - Erreur angulaire moyenne et fluctuation (°)
   - Pas de calcul (minutes)
4. **Naviguez entre les 6 onglets** pour explorer objectif, modèle, simulation, bilan, validation et données.

---

## Modèle physique

### Élévation solaire
```
elevation(t) = 90 × sin(π × (t - t_lever) / (t_coucher - t_lever))
```

### Puissance panneau fixe
```
P_fixe(t) = Pmax × sin(elevation(t))
```

### Puissance suiveur idéal
```
P_ideal(t) = Pmax  (toujours perpendiculaire)
```

### Puissance suiveur réel net
```
erreur(t) = erreur_moy + fluctuation × sin(2π(t−t_lever)/(t_coucher−t_lever)) + bruit
P_reel(t) = max(0, Pmax × sin(90° − erreur(t)) − consommation_moteur)
```

### Énergie journalière
```
E = ∫ P(t) dt  [calculé par np.trapz]
```

---

## Dépendances

| Bibliothèque | Version | Usage |
|---|---|---|
| streamlit | ≥ 1.20 | Interface web |
| numpy | ≥ 1.22 | Calcul numérique |
| pandas | ≥ 1.4 | Tableaux de données |
| matplotlib | ≥ 3.5 | Graphiques |

---

## Lien avec le thème TIPE 2026 — Cycles et Boucles

Le système de suivi bi-axial repose sur une **boucle de régulation fermée** :

1. **Mesure** des angles actuels (capteurs LDR ou encodeurs)
2. **Calcul de l'erreur** par rapport à la trajectoire solaire
3. **Correction** par les moteurs pas-à-pas (azimut + élévation)
4. **Répétition** du cycle toutes les quelques minutes

Ce cycle continu constitue le cœur technologique du système et illustre parfaitement le thème.

---

*Plateforme générée pour un TIPE CPGE — Usage pédagogique et scientifique*
