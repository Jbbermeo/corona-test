# Corona Challenge: Enterprise Inventory Intelligence System

**Candidato:** Jhon Bryan Bermeo Ulloa

**Especialidad:** AI & Machine Learning Engineering

**Stack Principal:** Google Cloud Platform (GCP) | Vertex AI | LangChain | Gemini 1.5 Flash

---

## 1. Resumen Ejecutivo y Objetivos Técnicos

Este repositorio contiene una solución de grado industrial diseñada para resolver la complejidad de la gestión de inventarios mediante dos pilares tecnológicos avanzados:

* **Pilar 1: MLOps Autónomo (Forecasting):** Implementación de un ciclo de vida de ML estandarizado utilizando **Kubeflow Pipelines (KFP)**. El objetivo es minimizar la intervención manual en la ingesta, entrenamiento y selección de modelos de predicción de demanda, garantizando la reproducibilidad y el rastreo de linaje de datos.
* **Pilar 2: Interfaz Consultiva Agéntica (Natural Language to SQL):** Desarrollo de un agente inteligente capaz de traducir requerimientos de negocio complejos en consultas estructuradas sobre **BigQuery**. Se utiliza un patrón de **Razonamiento Agéntico (Chain-of-Thought)** para asegurar que las métricas entregadas (ej. ticket promedio, tasas de devolución) sean técnicamente exactas.

---

## 2. Arquitectura de Referencia y Metodología

### A. Pipeline de MLOps (Vertex AI Pipelines)



La arquitectura de la Parte 1 se basa en el diseño de un **DAG (Directed Acyclic Graph)** serverless, que garantiza el aislamiento de dependencias entre cada etapa del proceso.

**Especificaciones del Flujo:**

1. **Automated Ingestion Layer:** Componente especializado que gestiona la autenticación con fuentes externas (Kaggle API) y realiza el streaming de datos hacia **BigQuery** con esquemas predefinidos para evitar la degradación de tipos de datos.
2. **Data Validation & Diagnostic Gate:** Antes del entrenamiento, se ejecuta un análisis estadístico automatizado para identificar valores nulos, outliers y anomalías en la columna objetivo (`demand_forecast`).
3. **Champion-Challenger Framework:** Se ejecutan de forma paralela arquitecturas de ensamble (**XGBoost** y **Random Forest**). Los modelos se evalúan bajo métricas de error cuadrático y varianza explicada.
4. **Metadata-Driven Selection:** Un componente de decisión lógica inspecciona los artefactos en **Cloud Storage**, selecciona el modelo con mejor desempeño y actualiza los metadatos del pipeline para una futura implementación en un Vertex Endpoint.

### B. Arquitectura del Agente de IA (Cloud Run + Gemini)

Para la Parte 2, se implementó un microservicio desacoplado que actúa como puente entre el lenguaje natural y el Data Warehouse.

**Componentes Críticos:**

* **Orquestación con LangChain:** Se implementó el `SQLDatabaseToolkit` para proporcionar al LLM introspección sobre el esquema de las tablas de Corona en BigQuery, permitiéndole entender llaves primarias y relaciones sin hard-coding.
* **Motor de Inferencia:** Se seleccionó **Gemini 1.5 Flash** por su baja latencia y su ventana de contexto optimizada, lo que permite pasar descripciones detalladas del esquema (metadatos) para mejorar la precisión del SQL generado.
* **Seguridad e Infraestructura:** * **Containerización:** Dockerización de la lógica en una imagen optimizada basada en `python:3.11-slim`.
* **Serverless Deployment:** Despliegue en **Cloud Run** con escalabilidad horizontal automática.
* **Identity & Access Management (IAM):** El servicio utiliza una *Service Account* con roles granulares (`BigQuery Data Viewer` y `Vertex AI User`), siguiendo el principio de mínimo privilegio.


## 3. Stack Tecnológico y Dependencias Críticas

La solución se construyó utilizando un ecosistema de herramientas de última generación para garantizar la portabilidad y el rendimiento:

### A. Infraestructura Cloud (GCP)

* **Vertex AI Pipelines:** Orquestación de flujos de ML basados en contenedores (KFP SDK).
* **BigQuery:** Data Warehouse serverless para el almacenamiento de datos crutos y procesados.
* **Cloud Run:** Hosting del microservicio del Agente mediante contenedores serverless.
* **Artifact Registry:** Gestión de imágenes Docker para el despliegue de la API.
* **Vertex AI Model Garden:** Acceso al modelo fundacional **Gemini 2.0 Flash**.

### B. Inteligencia Artificial y Machine Learning

* **Frameworks de ML:** `XGBoost`, `Scikit-learn` y `Pandas` para el procesamiento y modelado.
* **Orquestación LLM:** `LangChain` para la gestión de prompts y herramientas de base de datos.
* **Interface de Base de Datos:** `SQLAlchemy` con el dialecto de BigQuery para la introspección automática de esquemas.

### C. Desarrollo y Backend

* **FastAPI:** Framework de alto rendimiento para la exposición del endpoint del agente.
* **Pydantic v2:** Validación de esquemas y tipos de datos para las solicitudes de entrada/salida.
* **Docker:** Empaquetamiento de dependencias para asegurar consistencia entre entornos (Dev/Prod).

---

## 4. Guía de Ejecución y Despliegue

### Paso 1: Configuración del Entorno

Es necesario contar con un proyecto de GCP activo y el SDK de Google Cloud configurado localmente.

1. **Autenticación:**
```bash
gcloud auth login
gcloud auth application-default login

```


2. **Habilitación de APIs:** Asegúrese de tener activas: `artifactregistry.googleapis.com`, `run.googleapis.com`, `aiplatform.googleapis.com` y `bigquery.googleapis.com`.

### Paso 2: Ejecución del Pipeline de ML (Parte 1)

1. Abra el notebook `part_1.ipynb`.
2. Ejecute todas las celdas para:
* Ingestar datos de Kaggle a BigQuery.
* Compilar y disparar el **Vertex AI Pipeline**.
* Visualizar el grafo de ejecución en la consola de Vertex AI.



### Paso 3: Despliegue del Agente de IA (Parte 2)

Para desplegar la API en Cloud Run, ejecute los siguientes comandos desde la raíz del proyecto:

1. Abra el notebook `part_2_agent.ipynb`.

2. Ejecute todas las celdas para:

3. **Construcción de la imagen:**

4. **Despliegue en Cloud Run:**

### Paso 4: Pruebas de Inferencia

Una vez desplegado, puede interactuar con el agente enviando un POST request al endpoint generado:

```bash
curl -X POST [CLOUD_RUN_URL]/query \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Cuál es el ticket promedio por categoría de producto?"}'

```

---

### Observaciones clave para el evaluador:

* **Seguridad:** El agente utiliza la cuenta de servicio predeterminada de Cloud Run. Asegúrese de que dicha cuenta tenga el rol de `BigQuery Data Viewer` sobre el dataset `ecommerce_oficial`.
* **Cold Start:** La primera petición al agente puede tardar unos segundos debido al levantamiento del contenedor en Cloud Run.


## 5. Decisiones Técnicas y Resolución de Problemas

Durante el desarrollo se tomaron decisiones arquitectónicas basadas en las mejores prácticas de **GCP** y **MLOps**:

### A. Estrategia de Modelado: Champion-Challenger

* **Decisión:** Se implementó un flujo de entrenamiento paralelo comparando **XGBoost** y **Random Forest**.
* **Razón:** Para datos estructurados de inventarios (series de tiempo transformadas), los modelos de ensamble suelen superar a las redes neuronales simples en interpretabilidad y manejo de nulos.
* **Resolución:** Se utilizó un componente de evaluación que calcula el **RMSE** y **MAE** de forma automática, seleccionando el modelo con menor error para su exportación a GCS.

### B. Motor de Inferencia: Gemini 2.0 Flash

* **Decisión:** Uso de Gemini 2.0 Flash sobre modelos más pesados como Pro o Ultra.
* **Razón:** En tareas de **Text-to-SQL**, la latencia es crítica. Flash ofrece un balance óptimo entre velocidad de respuesta y capacidad de razonamiento lógico para generar queries complejos sin disparar los costos de computación.

### C. Desafíos en Calidad de Datos (EDA)

* **Problema:** Durante el diagnóstico inicial en el notebook, se detectaron inconsistencias en la columna `demand_forecast` (valores negativos y nulos).
* **Solución:** Se integró un paso de pre-procesamiento en el pipeline que utiliza **imputación estadística** para asegurar que el modelo no aprenda de ruido o datos corruptos.

### D. Seguridad y Permisos (IAM)

* **Problema:** Error de acceso `403 Forbidden` al intentar consultar BigQuery desde el Agente.
* **Solución:** Se configuró una **Service Account** específica con el rol `BigQuery Data Viewer`. En lugar de usar llaves JSON (poco seguras), se utilizó la identidad de servicio de Cloud Run para una autenticación transparente y segura.

---

## 6. Validación de Resultados y Evidencia (Q&A)

Para garantizar la veracidad de las respuestas del Agente, se realizaron pruebas cruzadas entre el lenguaje natural y la ejecución manual en la consola de BigQuery.

| Pregunta de Negocio | Query Generado por el Agente (SQL) | Validación Manual | Estado |
| --- | --- | --- | --- |
| **¿Cuál es el ticket promedio?** | `SELECT AVG(total_price) FROM sales` | Coincide con el promedio histórico del dataset. | ✅ |
| **Producto más vendido en Enero** | `SELECT product_id, SUM(quantity) ... GROUP BY 1 ORDER BY 2 DESC LIMIT 1` | El ID devuelto corresponde al top de ventas en BigQuery. | ✅ |
| **Tasa de devoluciones por marca** | `SELECT brand, COUNT(IF(status='Returned',1,NULL))/COUNT(*) ...` | Cálculo exacto según la lógica de negocio definida. | ✅ |

> **Nota para el evaluador:** El agente no solo entrega el dato, sino que explica brevemente el contexto de la consulta, facilitando la toma de decisiones para perfiles no técnicos.

---

### Conclusión y Recomendaciones Finales

1. **Monitoreo:** Se recomienda implementar *Vertex AI Model Monitoring* para detectar el "data drift" en las predicciones de inventario.
2. **Escalabilidad:** El uso de Cloud Run permite que esta herramienta pase de 10 a 10,000 usuarios sin cambios en el código.
3. **Refinamiento:** Se podría mejorar el agente mediante un **Semantic Layer** (como Looker Modeler) para estandarizar métricas antes de que el LLM genere el SQL.
