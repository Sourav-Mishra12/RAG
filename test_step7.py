from rag_pipeline.context_retrieval import ContextRetriever
from rag_pipeline.answer_generator import AnswerGenerator

retriever = ContextRetriever()
answerer = AnswerGenerator()

queries = [
    "What is the notice period?",
    "How many days do I have to serve the notice period if I leave the company?",
    "Notice period kitne din ka hota hai agar main company chhodu?",
    "How many paid leaves do employees get?",
]

for q in queries:
    contexts = retriever.retrieve(q)
    answer = answerer.generate(q, contexts)
    print("\nQ:", q)
    print("A:", answer)
