# ============================================================
# Simulation File d'attente M/M/c
# Théorie + Simulation + Interface Streamlit
# ============================================================

import simpy
import random
import numpy as np
import matplotlib.pyplot as plt
import math
import streamlit as st

# ============================================================
# FONCTIONS THÉORIQUES M/M/c
# ============================================================
def mm_c_metrics(lam, mu, c):
    rho = lam / (c * mu)
    if rho >= 1:
        return None

    r = lam / mu
    sum1 = sum((r**k) / math.factorial(k) for k in range(c))
    term2 = (r**c) / (math.factorial(c) * (1 - rho))
    P0 = 1 / (sum1 + term2)

    Lq = P0 * (r**c) * rho / (math.factorial(c) * (1 - rho)**2)
    Wq = Lq / lam
    W = Wq + 1 / mu
    L = lam * W

    return rho, Wq, W, Lq, L


# ============================================================
# SIMULATION SIMPY
# ============================================================
def run_simulation(lam, mu, c, sim_time):

    env = simpy.Environment()
    serveur = simpy.Resource(env, capacity=c)

    temps_attente = []
    temps_systeme = []
    taille_file = []
    temps = []
    temps_occupation = 0

    def client(env, serveur):
        nonlocal temps_occupation
        arrivee = env.now

        with serveur.request() as req:
            yield req
            debut_service = env.now
            attente = debut_service - arrivee
            temps_attente.append(attente)

            service_time = random.expovariate(mu)
            temps_occupation += service_time
            yield env.timeout(service_time)

            temps_systeme.append(env.now - arrivee)

    def arrivees(env, serveur):
        while True:
            yield env.timeout(random.expovariate(lam))
            env.process(client(env, serveur))

    def suivi_file(env, serveur):
        while True:
            taille_file.append(len(serveur.queue))
            temps.append(env.now)
            yield env.timeout(1)

    env.process(arrivees(env, serveur))
    env.process(suivi_file(env, serveur))
    env.run(until=sim_time)

    Wq_sim = np.mean(temps_attente)
    W_sim = np.mean(temps_systeme)
    Lq_sim = np.mean(taille_file)
    occupation = temps_occupation / (sim_time * c)
    L_sim = Lq_sim + occupation * c

    pourcentage_servis = 100 * len(temps_systeme) / (len(temps_systeme) + len(serveur.queue))

    return {
        "Wq_sim": Wq_sim,
        "W_sim": W_sim,
        "Lq_sim": Lq_sim,
        "L_sim": L_sim,
        "occupation": occupation,
        "pourcentage_servis": pourcentage_servis,
        "temps_attente": temps_attente,
        "temps": temps,
        "taille_file": taille_file
    }


# ============================================================
# INTERFACE STREAMLIT
# ============================================================
st.set_page_config(page_title="File d'attente M/M/c", layout="wide")

st.title("🏦 Simulation d'un guichet de banque – File d'attente M/M/c")

st.sidebar.header("Paramètres du système")

LAMBDA = st.sidebar.slider("Taux d'arrivée λ (clients/min)", 0.5, 10.0, 4.0)
MU = st.sidebar.slider("Taux de service μ (clients/min)", 0.5, 10.0, 5.0)
C = st.sidebar.slider("Nombre de serveurs (c)", 1, 5, 1)
SIM_TIME = st.sidebar.slider("Durée de simulation (min)", 100, 3000, 1000)

if LAMBDA >= C * MU:
    st.error("⚠️ Système instable : λ ≥ cμ")
    st.stop()

if st.button("▶️ Lancer la simulation"):

    # --- Théorie ---
    rho, Wq_theo, W_theo, Lq_theo, L_theo = mm_c_metrics(LAMBDA, MU, C)

    # --- Simulation ---
    result = run_simulation(LAMBDA, MU, C, SIM_TIME)

    st.subheader("📊 Résultats théoriques (M/M/c)")
    st.write(f"ρ (occupation) = {rho:.3f}")
    st.write(f"Wq = {Wq_theo:.3f} min")
    st.write(f"W = {W_theo:.3f} min")
    st.write(f"Lq = {Lq_theo:.3f}")
    st.write(f"L = {L_theo:.3f}")

    st.subheader("📈 Résultats simulés")
    st.write(f"Temps d'attente moyen : {result['Wq_sim']:.3f} min")
    st.write(f"Temps moyen dans le système : {result['W_sim']:.3f} min")
    st.write(f"Taille moyenne de la file : {result['Lq_sim']:.3f}")
    st.write(f"Occupation serveur : {result['occupation']:.3f}")
    st.write(f"Pourcentage clients servis : {result['pourcentage_servis']:.1f} %")
    st.write(f"Nombre moyen clients système : {result['L_sim']:.3f}")

    # --- GRAPHIQUES ---
    st.subheader("📉 Graphiques")

    fig1, ax1 = plt.subplots()
    ax1.plot(result["temps_attente"])
    ax1.set_title("Temps d'attente des clients")
    ax1.set_xlabel("Client")
    ax1.set_ylabel("Temps (min)")
    st.pyplot(fig1)

    fig2, ax2 = plt.subplots()
    ax2.plot(result["temps"], result["taille_file"], label="Taille instantanée")
    ax2.axhline(y=Lq_theo, linestyle="--", label="Lq théorique")
    ax2.set_title("Évolution de la taille de la file")
    ax2.set_xlabel("Temps (min)")
    ax2.set_ylabel("Clients")
    ax2.legend()
    st.pyplot(fig2)

    st.success("✅ Simulation terminée avec succès")
