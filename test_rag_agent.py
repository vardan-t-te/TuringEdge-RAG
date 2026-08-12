import unittest

from rag_agent import build_retriever, extract_product_context, fetch_web_text, generate_answer


class RagAgentTests(unittest.TestCase):
    def test_build_retriever_returns_relevant_chunks(self):
        chunks = [
            "DrMate automates clinic paperwork and appointment management.",
            "AI Recruiter runs voice-first interviews for hiring teams.",
        ]
        retriever = build_retriever(chunks)
        results = retriever("Find the clinic paperwork product")
        self.assertGreaterEqual(len(results), 1)
        self.assertIn("DrMate", results[0]["text"])

    def test_extract_product_context_uses_semantic_matching(self):
        text = (
            "DrMate is an AI clinic operations platform that removes paperwork and helps doctors focus on care. "
            "AI Recruiter runs voice-first interviews for hiring teams."
        )
        context = extract_product_context(text, "show me the clinic paperwork product")
        self.assertTrue(context)
        self.assertIn("DrMate", context[0])

    def test_dr_mate_query_returns_only_dr_mate_context(self):
        text = (
            "DrMate is an AI clinic operations platform that removes paperwork and helps doctors focus on care. "
            "AI Recruiter runs voice-first interviews for hiring teams."
        )
        context = extract_product_context(text, "Dr Mate")
        self.assertTrue(context)
        self.assertIn("DrMate", context[0])
        self.assertNotIn("AI Recruiter", context[0])

    def test_generate_answer_uses_retrieved_context(self):
        context = [
            "Turingedge offers AI-driven products for healthcare and recruiting.",
            "Its services include implementation and deployment support.",
        ]
        answer = generate_answer("What services does Turingedge provide?", context)
        self.assertTrue(answer.lower())
        self.assertIn("products", answer.lower())

    def test_fetch_web_text_returns_content(self):
        text = fetch_web_text("https://www.turingedge.ai/")
        self.assertIn("TuringEdge", text)
        self.assertIn("products", text.lower())


if __name__ == "__main__":
    unittest.main()
