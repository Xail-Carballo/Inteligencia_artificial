# ChatBot Vocacional — Orientación vocacional UADY

Aplicación RAG con FastAPI, ChromaDB, Google AI y una interfaz de chat en
Streamlit. La interfaz se comunica únicamente con la API; los embeddings,
la recuperación y la generación se realizan en el backend.

## Requisitos

- Python 3.10 o posterior.
- Una clave de Google AI Studio.
- Dependencias instaladas con `pip install -r requirements.txt`.

Crea un archivo `.env` en la raíz y configura `GOOGLE_API_KEY`. Puedes usar
`.env.example` como plantilla. No subas la clave al repositorio.

## Iniciar la aplicación

Desde la raíz del proyecto, abre dos terminales:

```powershell
uvicorn app.main:app --reload --port 8000
```

```powershell
streamlit run ui/streamlit_app.py
```

La interfaz queda en `http://localhost:8501` y la documentación de la API en
`http://localhost:8000/docs`. Si la API usa otra dirección, cámbiala en el
panel lateral o define `CHATBOT_API_URL`.

## Usar el chat

1. Comprueba en el panel lateral que la API está conectada.
2. Sube archivos `.md` o `.txt` UTF-8 y pulsa **Indexar archivos seleccionados**,
   o pulsa **Indexar documentos de data/** para usar el corpus del proyecto.
3. Escribe una pregunta. ChatBot Vocacional conserva el historial durante la sesión,
   muestra la respuesta y permite desplegar los fragmentos citados y su
   distancia de Chroma (una distancia menor indica mayor cercanía).

ChromaDB persiste el índice en `chroma/`. La ingesta omite documentos sin
cambios y reemplaza los fragmentos de una fuente cuando su contenido cambia.
La carga desde Streamlit admite Markdown y texto; el procesamiento de PDF no
está implementado todavía.