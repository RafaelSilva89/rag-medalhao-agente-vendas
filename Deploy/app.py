# Deploy: API do agente (FastAPI) para rodar em Docker

# Imports
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import uvicorn
from agente_vendas import executar_agente, banco_vetorial  # Importando o agente do script principal

# Cria a aplicação FastAPI
app = FastAPI(title = "Agente de Vendas",
              description = "Perguntas em linguagem natural sobre a base de vendas (RAG + Multi-Agente)")


# Modelo de entrada
class PerguntaRequest(BaseModel):
    pergunta: str


# Página inicial: quem abrir http://localhost:8000 no navegador é levado para a documentação interativa (/docs)
@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse(url="/docs")


# Faz uma pergunta ao agente
@app.post("/perguntar")
def perguntar(request: PerguntaRequest):
    return executar_agente(request.pergunta)


# Verifica se a API está no ar e quantos documentos estão no banco vetorial
@app.get("/saude")
def saude():
    return {"status": "ok", "documentos_no_banco": banco_vetorial.vector_db.table.count_rows()}


# Execução local
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
