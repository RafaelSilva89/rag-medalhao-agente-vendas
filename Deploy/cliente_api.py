# Deploy: cliente que consome a API do agente

# Imports
import requests

print("\nO Agente de Vendas Está Processando Sua Pergunta. Aguarde...\n")

# URL da API
API_URL = "http://localhost:8000/perguntar"

# Pergunta a ser feita
data = {"pergunta": "Quais regiões tiveram queda de vendas em 2023?"}

# Faz a requisição POST à API
response = requests.post(API_URL, json=data)

# Verifica se a requisição foi bem-sucedida
if response.status_code == 200:
    resultado = response.json()

    print("*****Pergunta:*****")
    print(resultado["pergunta"])

    print("\n*****Resposta:*****")
    print(resultado["resposta"])

    print("\n*****Documentos usados (similaridade):*****")
    for doc in resultado["documentos"]:
        print(f'  {doc["similaridade"]:.3f}  {doc["id"]}')
else:
    print(f"Erro na requisição: {response.status_code} - {response.text}")
