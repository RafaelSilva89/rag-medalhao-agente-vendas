# Deploy: tela em Streamlit que consome a API do agente
# Executar: streamlit run app_streamlit.py   (no Docker: docker compose up -d --build)

# Imports
import os
import requests
import streamlit as st

# Endereço da API (no docker compose a API é encontrada pelo nome "api")
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Configuração da página do Streamlit
st.set_page_config(page_title = "Agente de Vendas", page_icon = "🔍", layout = "centered")

st.title("🔍 Agente de Vendas")
st.caption("Respostas baseadas somente nos documentos internos (camada Gold). RAG + Multi-Agente via API.")

# Barra lateral: status da API
with st.sidebar:
    st.subheader("Status da API")
    try:
        saude = requests.get(f"{API_URL}/saude", timeout=5).json()
        st.success(f"✅ API no ar: {saude['documentos_no_banco']} documentos no banco")
    except Exception:
        st.warning("⏳ API iniciando. Na 1ª vez o banco vetorial é criado (alguns minutos). Atualize a página.")

# Input do usuário
pergunta = st.text_area("📝 Faça sua pergunta sobre a base de vendas:",
                        "Quais regiões tiveram queda de vendas em 2023?")

if st.button("Perguntar"):
    with st.spinner("⏳ Buscando nos documentos e gerando a resposta. Aguarde..."):
        try:
            response = requests.post(f"{API_URL}/perguntar", json={"pergunta": pergunta}, timeout=180)
            resultado = response.json()

            st.markdown("### 📌 Resposta:")
            st.markdown(resultado["resposta"])

            # Transparência: documentos que o agente recebeu da busca
            with st.expander("📚 Documentos usados"):
                for doc in resultado["documentos"]:
                    st.markdown(f"**{doc['id']}** (similaridade {doc['similaridade']})")

        except Exception as e:
            st.error(f"Erro ao chamar a API: {e}")
