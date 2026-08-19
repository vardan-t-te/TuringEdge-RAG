import unittest

from app.voice_agent import VoiceAgent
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

    def test_voice_agent_builds_outbound_product_intro(self):
        script = VoiceAgent.build_product_call_intro([
            "DrMate",
            "AI Recruiter",
            "InstaScope",
        ])
        self.assertIn("TuringEdge", script)
        self.assertIn("DrMate", script)
        self.assertIn("AI Recruiter", script)
        self.assertIn("products", script.lower())

    def test_voice_agent_builds_phone_call_followup(self):
        reply = VoiceAgent.build_phone_call_followup("I want to automate clinic paperwork")
        self.assertIn("I heard you say", reply)
        self.assertIn("clinic paperwork", reply.lower())
        self.assertIn("TuringEdge", reply)
        self.assertIn("Would you like to hear more", reply)

    def test_answer_question_prefers_exact_medimentor_match(self):
        answer = __import__('rag').answer_question("MediMentor")
        self.assertIn("MediMentor", answer)
        self.assertNotIn("DrMate", answer)

    def test_answer_question_prefers_groq_ai_answer_over_rag_text(self):
        import rag
        with unittest.mock.patch("rag.ask_groq", return_value="This is the AI answer for MediMentor."):
            answer = rag.answer_question("MediMentor")
        self.assertIn("AI answer", answer)
        self.assertNotIn("medical education product built", answer.lower())

    def test_answer_question_returns_local_ai_summary_when_groq_unavailable(self):
        import rag
        with unittest.mock.patch("rag.ask_groq", return_value=None):
            answer = rag.answer_question("MediMentor")
        self.assertIn("MediMentor", answer)
        self.assertIn("medical education", answer.lower())
        self.assertNotIn("It is relevant for students, institutions, and learners seeking constant support during medical exam preparation.", answer)


if __name__ == "__main__":
    unittest.main()
