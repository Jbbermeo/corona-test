import os
import logging
from typing import Dict, Any, Optional

import uvicorn
import google.auth
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent, SQLDatabaseToolkit

# --- 1. CONFIGURACIÓN DEL SISTEMA DE LOGS ---
# Configuración para que los logs se vean correctamente en Cloud Run
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("corona-agent")

# Esto detecta la identidad del robot de Cloud Run automáticamente
credentials, project_id = google.auth.default()

# --- 2. VARIABLES DE ENTORNO Y CONFIGURACIÓN ---
# Usamos os.getenv para permitir sobreescritura en despliegue, con defaults seguros para dev.
PROJECT_ID = os.getenv("GCP_PROJECT", "project-bfc9c50d-5991-4192-95a")
DATASET_ID = os.getenv("BIGQUERY_DATASET", "ecommerce_oficial")
MODEL_NAME = "gemini-2.0-flash-lite-001"
LOCATION = "us-central1"

# --- 3. MODELOS DE DATOS (PYDANTIC) ---
class QueryRequest(BaseModel):
    """Modelo de entrada para la solicitud de consulta."""
    question: str = Field(
        ..., 
        description="Pregunta de negocio en lenguaje natural.",
        example="¿Cuál fue la categoría más vendida en 2023?"
    )

class QueryResponse(BaseModel):
    """Modelo de respuesta estructurada."""
    question: str
    answer: str
    status: str = "success"

# --- 4. INICIALIZACIÓN DE LA APP ---
app = FastAPI(
    title="Corona Challenge AI Agent API",
    description="API para consultar datos de Ecommerce usando Agentes LangChain y BigQuery.",
    version="1.0.0"
)

# --- 5. LÓGICA DEL AGENTE ---
def get_sql_agent() -> Any:
    """
    Inicializa y configura el Agente SQL con LangChain.
    
    Esta función crea una nueva instancia del agente. En un entorno de producción
    de alta concurrencia, se podrían cachear ciertos componentes, pero para
    Cloud Run (Stateless), este enfoque asegura un estado limpio por petición.

    Returns:
        AgentExecutor: El ejecutor del agente listo para invocar.
    
    Raises:
        Exception: Si falla la conexión a BigQuery o la inicialización del LLM.
    """
    try:
        logger.info(f"Inicializando agente para Project: {PROJECT_ID}, Dataset: {DATASET_ID}")

        # A. Configuración del LLM (Cerebro)
        llm = ChatGoogleGenerativeAI(
            model=MODEL_NAME,
            vertexai=True,              # <--- LA SOLUCIÓN: Forzamos Vertex AI
            project=PROJECT_ID,         # Requerido para modo Vertex
            location="us-central1",     # Requerido para modo Vertex
            credentials=credentials,    # Usa la identidad de Cloud Run
            temperature=0,
            convert_system_message_to_human=True 
        )

        # B. Conexión a Base de Datos (BigQuery)
        # SQLAlchemy-BigQuery requiere el formato: bigquery://project/dataset
        bq_uri = f"bigquery://{PROJECT_ID}/{DATASET_ID}"
        db = SQLDatabase.from_uri(bq_uri, sample_rows_in_table_info=2)

        # C. Toolkit (Herramientas SQL)
        toolkit = SQLDatabaseToolkit(db=db, llm=llm)

        # D. Prompt del Sistema (Reglas de Negocio)
        system_prompt = """
        Eres un experto analista de datos de Ecommerce para la empresa Corona.
        Tu objetivo es responder preguntas de negocio consultando la base de datos `ecommerce_oficial`.

        REGLAS DE NEGOCIO CRÍTICAS:
        1. **Ingresos (Revenue):** Se calculan SIEMPRE como `SUM(sale_price)` de la tabla `order_items`.
        2. **Ventas Válidas:** Solo considera registros donde `status = 'Complete'`. Ignora 'Cancelled' o 'Returned' a menos que se pida explícitamente.
        3. **Relaciones:**
           - `users.id` <-> `orders.user_id`
           - `orders.order_id` <-> `order_items.order_id`
           - `products.id` <-> `order_items.product_id`
        4. **Formato:** Usa Standard SQL de Google BigQuery.

        Si no puedes responder la pregunta con los datos disponibles, indícalo claramente.
        """

        # E. Construcción del Agente (Zero-Shot ReAct)
        agent_executor = create_sql_agent(
            llm=llm,
            toolkit=toolkit,
            verbose=True, # Permite ver el razonamiento en los logs de Cloud Run
            prefix=system_prompt,
            agent_type="zero-shot-react-description",
            handle_parsing_errors=True # Auto-corrección si el LLM falla al parsear su propia salida
        )
        
        return agent_executor

    except Exception as e:
        logger.error(f"Error fatal inicializando el agente: {str(e)}")
        raise

# --- 6. ENDPOINTS ---

@app.get("/", tags=["Health"])
def health_check() -> Dict[str, str]:
    """Endpoint de verificación de estado (Health Check)."""
    return {"status": "running", "service": "Corona SQL Agent", "version": "1.0.0"}

@app.post("/query", response_model=QueryResponse, tags=["Inferencia"])
def run_query(request: QueryRequest) -> QueryResponse:
    """
    Procesa una pregunta en lenguaje natural y devuelve la respuesta basada en datos.
    
    Args:
        request (QueryRequest): Objeto con la pregunta del usuario.

    Returns:
        QueryResponse: Respuesta generada por el agente y metadatos.
    """
    logger.info(f"Recibida pregunta: {request.question}")
    
    try:
        # 1. Obtener agente
        agent = get_sql_agent()
        
        # 2. Ejecutar razonamiento
        # invoke devuelve un diccionario {'input': ..., 'output': ...}
        result = agent.invoke(request.question)
        answer_text = result.get("output", "No se pudo generar una respuesta.")
        
        logger.info("Respuesta generada exitosamente.")
        
        return QueryResponse(
            question=request.question,
            answer=answer_text
        )

    except Exception as e:
        logger.error(f"Error procesando la consulta: {str(e)}", exc_info=True)
        # Devolvemos un 500 genérico pero logueamos el detalle
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor procesando la consulta: {str(e)}"
        )

# Bloque para ejecución local (Development)
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)