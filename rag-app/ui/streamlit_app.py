import os

import requests
import streamlit as st


DEFAULT_API_URL = os.getenv(
    "CHATBOT_API_URL",
    os.getenv("ATENEA_API_URL", "http://localhost:8000"),
)
REQUEST_TIMEOUT = (5, 300)


def normalize_api_url(url: str) -> str:
    url = url.strip().rstrip("/")
    if url.endswith("/query"):
        return url[:-6]
    return url


def read_api_response(response: requests.Response) -> dict:
    if not response.ok:
        try:
            error_body = response.json()
        except ValueError:
            error_body = response.text
        if isinstance(error_body, dict):
            error_body = error_body.get("detail", error_body)
        raise requests.HTTPError(
            f"{response.status_code}: {error_body}",
            response=response,
        )

    try:
        result = response.json()
    except ValueError as error:
        raise ValueError("La API devolvió una respuesta JSON inválida.") from error

    if not isinstance(result, dict):
        raise ValueError("La API devolvió una respuesta con formato inválido.")
    return result


def get_api_status(api_url: str) -> tuple[dict | None, str | None]:
    try:
        response = requests.get(f"{api_url}/health", timeout=5)
        status = read_api_response(response)
    except requests.RequestException as error:
        return None, str(error)
    except ValueError as error:
        return None, str(error)

    if status.get("status") != "ok":
        return None, "La API respondió, pero no confirmó que está disponible."
    return status, None


def render_citations(citations: list[dict]) -> None:
    if not citations:
        return

    with st.expander(f"Ver evidencia y citas ({len(citations)} fragmentos)"):
        for index, citation in enumerate(citations, start=1):
            if not isinstance(citation, dict):
                continue

            source = citation.get("source", "Documento")
            chunk = citation.get("chunk", "desconocido")
            score = citation.get("score")
            st.markdown(f"**[{index}] {source} · fragmento {chunk}**")
            if isinstance(score, (int, float)):
                st.caption(f"Distancia Chroma: {score:.4f} (menor = más cercano)")

            text = citation.get("text", "")
            if text:
                st.text(text)


def show_ingest_result(result: dict) -> None:
    if not result.get("success", False):
        st.error(result.get("message", "La API no pudo indexar los documentos."))
        return

    indexed = result.get("indexed_documents", 0)
    unchanged = result.get("unchanged_documents", 0)
    chunks = result.get("chunks", 0)
    st.success(
        f"Indexación lista: {indexed} documento(s) nuevo(s) o actualizado(s), "
        f"{unchanged} sin cambios y {chunks} fragmento(s) procesado(s)."
    )


st.set_page_config(
    page_title="ChatBot Vocacional · Orientación vocacional",
    page_icon="🧭",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --chatbot-ink: #17243b;
        --chatbot-muted: #63718a;
        --chatbot-blue: #3156a4;
        --chatbot-mint: #e8f4f1;
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 92% 0%, #e9f1ff 0, transparent 34rem),
            #f7f9fc;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e6eaf1;
    }

    .main .block-container {
        max-width: 1050px;
        padding-top: 2rem;
        padding-bottom: 7rem;
    }

    .chatbot-eyebrow {
        color: var(--chatbot-blue);
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }

    .chatbot-title {
        color: var(--chatbot-ink);
        font-size: clamp(2.2rem, 5vw, 3.5rem);
        font-weight: 750;
        letter-spacing: -0.045em;
        line-height: 1.05;
        margin: 0.5rem 0 0.75rem;
    }

    .chatbot-subtitle {
        color: var(--chatbot-muted);
        font-size: 1.08rem;
        max-width: 48rem;
    }

    div.stButton > button {
        border-radius: 0.8rem;
        border-color: #dce4f1;
        color: var(--chatbot-ink);
        min-height: 2.8rem;
    }

    div.stButton > button[kind="primary"] {
        background: var(--chatbot-blue);
        border-color: var(--chatbot-blue);
    }

    [data-testid="stChatMessage"] {
        border: 1px solid #e8edf5;
        border-radius: 1rem;
        box-shadow: 0 4px 18px rgba(28, 47, 82, 0.035);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "api_url" not in st.session_state:
    st.session_state.api_url = DEFAULT_API_URL

with st.sidebar:
    st.markdown("## 🧭 ChatBot Vocacional")
    st.caption("Orientación vocacional · UADY")
    api_url_input = st.text_input(
        "URL de FastAPI",
        value=st.session_state.api_url,
        help="Por defecto: http://localhost:8000",
    )
    api_url = normalize_api_url(api_url_input)
    st.session_state.api_url = api_url
    api_status, api_error = get_api_status(api_url)

    if api_status:
        st.success("API conectada")
        chunks_count = api_status.get("chunks", 0)
        st.metric("Fragmentos indexados", chunks_count)
        sources = api_status.get("sources", [])
        if isinstance(sources, list) and sources:
            st.caption("Fuentes en el índice")
            for source in sources:
                st.markdown(f"- `{source}`")
    else:
        st.error("API no disponible")
        st.caption(api_error)

    has_index = bool(api_status and api_status.get("chunks", 0))
    st.divider()
    st.markdown("### Documentos")
    st.caption("Sube archivos Markdown o texto UTF-8 para incorporarlos al índice.")
    uploaded_files = st.file_uploader(
        "Selecciona documentos",
        type=["md", "txt"],
        accept_multiple_files=True,
        disabled=api_status is None,
        help="La API conserva sus fragmentos en ChromaDB persistente.",
    )

    if st.button(
        "Indexar archivos seleccionados",
        type="primary",
        use_container_width=True,
        disabled=not uploaded_files or api_status is None,
    ):
        upload_payload = [
            (
                "files",
                (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    uploaded_file.type or "text/plain",
                ),
            )
            for uploaded_file in uploaded_files
        ]
        try:
            with st.spinner("Indexando archivos; esto puede tardar un momento..."):
                response = requests.post(
                    f"{api_url}/ingest/upload",
                    files=upload_payload,
                    timeout=REQUEST_TIMEOUT,
                )
                result = read_api_response(response)
            show_ingest_result(result)
            if result.get("success"):
                st.rerun()
        except requests.RequestException as error:
            st.error(f"No se pudieron indexar los archivos: {error}")
        except ValueError as error:
            st.error(str(error))

    if st.button(
        "Indexar documentos de data/",
        use_container_width=True,
        disabled=api_status is None,
        help="Indexa o actualiza los archivos .md que ya están en data/.",
    ):
        try:
            with st.spinner("Revisando e indexando documentos de data/..."):
                response = requests.post(
                    f"{api_url}/ingest",
                    timeout=REQUEST_TIMEOUT,
                )
                result = read_api_response(response)
            show_ingest_result(result)
            if result.get("success"):
                st.rerun()
        except requests.RequestException as error:
            st.error(f"No se pudo indexar data/: {error}")
        except ValueError as error:
            st.error(str(error))

    st.divider()
    top_k = st.slider(
        "Fragmentos de evidencia",
        min_value=2,
        max_value=5,
        value=3,
        help="Cantidad máxima de fragmentos que se muestran al modelo.",
    )
    if st.button("Nueva conversación", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.markdown('<div class="chatbot-eyebrow">Orientación vocacional · UADY</div>', unsafe_allow_html=True)
st.markdown(
    '<h1 class="chatbot-title">Tu próximo paso empieza con tus intereses.</h1>',
    unsafe_allow_html=True,
)
st.markdown(
    '<p class="chatbot-subtitle">Cuéntame qué disfrutas, qué se te da bien '
    'o qué te gustaría explorar. Lo iremos pensando juntos, con base en los '
    'documentos disponibles.</p>',
    unsafe_allow_html=True,
)

if not api_status:
    st.warning(
        "No puedo conectarme con FastAPI. Inicia la API y revisa la URL "
        "configurada en el panel lateral."
    )
elif not has_index:
    st.info(
        "El índice está vacío. Sube documentos o indexa los archivos de "
        "`data/` desde el panel lateral para comenzar."
    )

for message in st.session_state.messages:
    avatar = "🧭" if message["role"] == "assistant" else "🙂"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])
        render_citations(message.get("citations", []))

if not st.session_state.messages and api_status and has_index:
    st.markdown("### Para empezar")
    suggestion_columns = st.columns(3)
    suggestions = [
        "Me gusta ayudar a otras personas, ¿qué áreas podría explorar?",
        "Disfruto crear cosas y trabajar con mis manos.",
        "Me interesan la naturaleza y resolver problemas.",
    ]
    for column, suggestion in zip(suggestion_columns, suggestions):
        with column:
            if st.button(
                suggestion,
                key=f"suggestion-{suggestions.index(suggestion)}",
                use_container_width=True,
            ):
                st.session_state.pending_question = suggestion
                st.rerun()

question = st.chat_input(
    "Escribe tu pregunta o cuéntame qué te interesa...",
    disabled=not (api_status and has_index),
)
if question is None:
    question = st.session_state.pop("pending_question", None)

if question:
    history = [
        {"role": message["role"], "content": message["content"]}
        for message in st.session_state.messages
    ]
    st.session_state.messages.append(
        {"role": "user", "content": question}
    )

    with st.chat_message("user", avatar="🙂"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="🧭"):
        try:
            with st.spinner("Revisando tus intereses y los documentos..."):
                response = requests.post(
                    f"{api_url}/query",
                    params={"question": question, "top_k": top_k},
                    json={"history": history},
                    timeout=(5, 180),
                )
                result = read_api_response(response)

            answer = result.get("answer")
            citations = result.get("citations", [])
            if not isinstance(answer, str):
                raise ValueError("La API no devolvió una respuesta de texto.")
            if not isinstance(citations, list):
                raise ValueError("La API devolvió citas con formato inválido.")

            st.markdown(answer)
            render_citations(citations)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "citations": citations,
                }
            )
        except requests.RequestException as error:
            st.error(f"No se pudo consultar ChatBot: {error}")
        except ValueError as error:
            st.error(str(error))
