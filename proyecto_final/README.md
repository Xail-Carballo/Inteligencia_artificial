## INTEGRANTES
-Xail del Carmen Carballo Rosas
-Javier Armando Vazquez Pech
-Derek Pravia Luna

# Chatbot RAG UADY

Un chatbot académico basado en RAG (Retrieval Augmented Generation)
para consultar información sobre las carreras de la UADY.

Utiliza:

- FastAPI
- ChromaDB
- Gemini Embeddings
- Google Gemini
- Streamlit

---

## Instalación

Crear entorno virtual:

Windows

python -m venv venv
venv\Scripts\activate

Instalar dependencias:

pip install -r requirements.txt

---

## Configuración

Crear un archivo:

.env

Agregar:

GOOGLE_API_KEY=TU_API_KEY

Obtener una API Key en:

https://aistudio.google.com/apikey

---

## Documentos

Los documentos que serán procesados deben colocarse en:

data/


## Inicio rápido

Para iniciar todo el proyecto:

iniciar.bat

El archivo abrirá automáticamente:

- FastAPI
- Streamlit

---


## Acceso a la aplicación

Swagger:

http://localhost:8000/docs

Chat:

http://localhost:8501

---

## Ejemplos de preguntas

¿Cuánto dura Ingeniería en Computación?

¿Qué carreras ofrece la UADY?

¿Cuál es el campo laboral de Medicina?

¿Qué diferencia hay entre Ingeniería en Computación y Ciencias de la Computación?

¿Qué carrera dura más?

---

## Características

- Recuperación semántica mediante embeddings.
- Base vectorial con ChromaDB.
- Respuestas generadas con Gemini.
- Memoria temporal durante la sesión de chat.
- Abstención cuando no existe información suficiente.
- Interfaz conversacional con Streamlit.

---

## Arquitectura

Usuario
↓
Streamlit
↓
FastAPI
↓
Gemini Embeddings
↓
ChromaDB
↓
Gemini
↓
Respuesta

---

## Finalizar la aplicación

Cerrar las ventanas abiertas por:

iniciar.bat

o presionar:

Ctrl + C

## VIDEO

https://youtu.be/fTgp4RmIu6Y
