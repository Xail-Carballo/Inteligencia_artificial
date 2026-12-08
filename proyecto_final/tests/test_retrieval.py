import unittest

from app.main import build_retrieval_query, select_candidates


class RetrievalQueryTests(unittest.TestCase):
    def test_explicit_question_does_not_inherit_unrelated_chat_history(self):
        history = [
            {"role": "user", "content": "Me gustan los animales y la naturaleza."},
            {"role": "assistant", "content": "Podrías explorar biología."},
        ]

        query = build_retrieval_query(
            "¿Qué carreras relacionan dibujo y edición de fotos?",
            history,
        )

        self.assertTrue(
            query.startswith("¿Qué carreras relacionan dibujo y edición de fotos?")
        )
        self.assertIn("Carreras de la UADY", query)
        self.assertNotIn("animales", query)

    def test_follow_up_uses_only_the_most_recent_exchange(self):
        history = [
            {"role": "user", "content": "Me interesan los animales."},
            {"role": "assistant", "content": "Podrías explorar Biología."},
            {"role": "user", "content": "También disfruto pintar."},
            {"role": "assistant", "content": "Artes Visuales podría ser una opción."},
        ]

        query = build_retrieval_query("¿Y cuánto dura?", history)

        self.assertIn("Artes Visuales podría ser una opción.", query)
        self.assertIn("¿Y cuánto dura?", query)
        self.assertNotIn("animales", query)

    def test_follow_up_about_a_career_keeps_its_name_for_detail_retrieval(self):
        history = [
            {"role": "user", "content": "Me interesa la intervención comunitaria."},
            {
                "role": "assistant",
                "content": (
                    "La Licenciatura en Trabajo Social podría ser una opción "
                    "para explorar."
                ),
            },
        ]
        question = (
            "Si esa carrera me gusta, dame sus datos: duración y temas que abarca."
        )

        query = build_retrieval_query(question, history)

        self.assertIn("Licenciatura en Trabajo Social", query)
        self.assertIn(question, query)
        self.assertNotIn("Carreras de la UADY relacionadas", query)

    def test_artistic_recommendation_follow_up_keeps_recent_context_and_career_intent(self):
        history = [
            {"role": "user", "content": "Me gustan los animales y la naturaleza."},
            {"role": "assistant", "content": "Podrías explorar biología."},
            {
                "role": "user",
                "content": "Disfruto crear cosas y trabajar con mis manos.",
            },
            {
                "role": "assistant",
                "content": "¿Prefieres lo artístico o usar herramientas y materiales?",
            },
        ]

        query = build_retrieval_query(
            "Más hacia lo artístico, aunque también me llaman la atención las "
            "herramientas; ¿qué me recomiendas?",
            history,
        )

        self.assertIn("Disfruto crear cosas y trabajar con mis manos.", query)
        self.assertIn("Carreras de la UADY", query)
        self.assertNotIn("animales", query)

    def test_candidate_limit_uses_relevance_instead_of_reserving_a_source(self):
        candidates = [
            {
                "document": "Artes Visuales",
                "metadata": {"source": "carreras_uady.md", "chunk": 2},
                "distance": 0.49,
            },
            {
                "document": "Campo artístico",
                "metadata": {"source": "carreras_uady.md", "chunk": 3},
                "distance": 0.50,
            },
            {
                "document": "Arquitectura",
                "metadata": {"source": "carreras_uady.md", "chunk": 0},
                "distance": 0.51,
            },
            {
                "document": "Tipo Artístico",
                "metadata": {"source": "Holland_types.md", "chunk": 6},
                "distance": 0.67,
            },
        ]

        selected = select_candidates(candidates, top_k=3)

        self.assertEqual(
            [candidate["document"] for candidate in selected],
            ["Artes Visuales", "Campo artístico", "Arquitectura"],
        )


if __name__ == "__main__":
    unittest.main()
