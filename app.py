import json, os
import streamlit as st
from groq import Groq
from ddgs import DDGS

# ---------- IMPOSTAZIONI ----------
MODELLO = "llama-3.3-70b-versatile"   # se smette di funzionare, sostituiscilo con un modello elencato su console.groq.com
FILE_MEMORIA = "memoria.json"
PERSONALITA = ("Sei JARVIS, un assistente personale elegante, ironico e molto preciso. "
               "Rispondi in italiano. Usa i fatti della memoria e i risultati web quando servono.")

st.set_page_config(page_title="JARVIS", page_icon="🤖")

# ---------- PASSWORD (così solo tu puoi usarlo) ----------
if st.session_state.get("ok") is not True:
    pw = st.text_input("Password", type="password")
    if pw and pw == st.secrets["PASSWORD"]:
        st.session_state.ok = True
        st.rerun()
    st.stop()

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# ---------- MEMORIA ----------
def carica_memoria():
    if os.path.exists(FILE_MEMORIA):
        with open(FILE_MEMORIA, encoding="utf-8") as f:
            return json.load(f)
    return []

def salva_memoria(fatti):
    with open(FILE_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(fatti, f, ensure_ascii=False, indent=2)

memoria = carica_memoria()

# ---------- RICERCA ONLINE ----------
def cerca_web(domanda):
    try:
        risultati = DDGS().text(domanda, max_results=5)
        return "\n".join(f"- {r['title']}: {r['body']} ({r['href']})" for r in risultati)
    except Exception:
        return "Ricerca non disponibile."

def serve_ricerca(domanda):
    r = client.chat.completions.create(model=MODELLO, messages=[
        {"role": "system", "content": "Rispondi solo SI o NO: questa domanda richiede informazioni aggiornate da internet?"},
        {"role": "user", "content": domanda}])
    return "SI" in r.choices[0].message.content.upper()

def estrai_fatto(domanda):
    r = client.chat.completions.create(model=MODELLO, messages=[
        {"role": "system", "content": "Se il messaggio contiene un fatto personale utile da ricordare sull'utente "
                                      "(nome, gusti, impegni...), riscrivilo in una frase breve. Altrimenti rispondi solo: NIENTE"},
        {"role": "user", "content": domanda}])
    t = r.choices[0].message.content.strip()
    return None if "NIENTE" in t.upper() else t

# ---------- INTERFACCIA ----------
st.title("🤖 J.A.R.V.I.S.")
with st.sidebar:
    st.subheader("🧠 Memoria")
    for f in memoria:
        st.write("•", f)
    if st.button("Cancella memoria"):
        salva_memoria([]); st.rerun()

if "chat" not in st.session_state:
    st.session_state.chat = []
for m in st.session_state.chat:
    st.chat_message(m["role"]).write(m["content"])

domanda = st.chat_input("Come posso aiutarla, signore?")
if domanda:
    st.chat_message("user").write(domanda)
    contesto = "Memoria sull'utente:\n" + "\n".join(memoria)
    if serve_ricerca(domanda):
        with st.spinner("Cerco online..."):
            contesto += "\n\nRisultati web:\n" + cerca_web(domanda)
    messaggi = [{"role": "system", "content": PERSONALITA + "\n\n" + contesto}] + \
               st.session_state.chat[-10:] + [{"role": "user", "content": domanda}]
    risposta = client.chat.completions.create(model=MODELLO, messages=messaggi).choices[0].message.content
    st.chat_message("assistant").write(risposta)
    st.session_state.chat += [{"role": "user", "content": domanda}, {"role": "assistant", "content": risposta}]
    fatto = estrai_fatto(domanda)
    if fatto:
        memoria.append(fatto); salva_memoria(memoria)
