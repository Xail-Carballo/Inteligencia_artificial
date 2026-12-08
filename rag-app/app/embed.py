import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai.errors import ClientError

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

EMBEDDING_MODEL = "gemini-embedding-001"


def get_embedding(text: str, retries: int = 3) -> list[float]:
    for attempt in range(retries):
        try:
            response = client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=text,
            )
            return response.embeddings[0].values
        except ClientError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(20)
                continue
            raise