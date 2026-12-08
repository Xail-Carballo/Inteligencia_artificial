import unittest

from app.chunk import chunk_text


class ChunkTextTests(unittest.TestCase):
    def test_career_chunks_keep_the_career_and_campus_context(self):
        text = """# Oferta UADY

## CAMPUS DE ARTE Y DISEÑO

### Licenciatura en Artes Visuales

#### Perfil de egreso

- Crea propuestas artísticas personales y multidisciplinares.
- Gestiona proyectos artísticos.
- Investiga producciones artísticas.

#### Campo de trabajo

- Estudios de arte y diseño.
- Industria editorial y artes gráficas.

### Licenciatura en Arquitectura

#### Perfil de egreso

- Diseña espacios con representación gráfica.
"""

        chunks = chunk_text(text, chunk_size=25, overlap=5)
        art_chunks = [chunk for chunk in chunks if "Artes Visuales" in chunk]

        self.assertGreater(len(art_chunks), 1)
        self.assertTrue(
            all("CAMPUS DE ARTE Y DISEÑO" in chunk for chunk in art_chunks)
        )
        self.assertTrue(all("Arquitectura" not in chunk for chunk in art_chunks))
        self.assertTrue(any("Industria editorial" in chunk for chunk in art_chunks))

    def test_duration_remains_attached_to_the_career(self):
        text = """## CAMPUS DE CIENCIAS DE LA SALUD

### Licenciatura en Trabajo Social

#### Perfil de egreso

Intervención social y comunitaria. """ + "proyectos comunitarios " * 35 + """

#### Duración

- 8 semestres

### Licenciatura en Psicología

- 10 semestres
"""

        chunks = chunk_text(text, chunk_size=20, overlap=5)
        social_work_chunks = [
            chunk for chunk in chunks if "Licenciatura en Trabajo Social" in chunk
        ]

        self.assertTrue(social_work_chunks)
        self.assertTrue(
            any("8 semestres" in chunk for chunk in social_work_chunks)
        )
        self.assertTrue(
            all("Licenciatura en Psicología" not in chunk for chunk in social_work_chunks)
        )

    def test_generic_documents_keep_word_based_chunking(self):
        self.assertEqual(
            chunk_text(
                "Primer párrafo.\n\nSegundo párrafo.",
                chunk_size=5,
                overlap=1,
            ),
            ["Primer párrafo. Segundo párrafo."],
        )

    def test_overlap_preserves_complete_words(self):
        text = "uno dos tres cuatro cinco seis siete"
        chunks = chunk_text(text, chunk_size=4, overlap=2)
        chunk_words = {word for chunk in chunks for word in chunk.split()}

        self.assertEqual(chunk_words, set(text.split()))
        self.assertEqual(
            set(chunks[0].split()) & set(chunks[1].split()),
            {"tres", "cuatro"},
        )

    def test_invalid_overlap_is_rejected(self):
        with self.assertRaises(ValueError):
            chunk_text("contenido", chunk_size=4, overlap=4)


if __name__ == "__main__":
    unittest.main()
