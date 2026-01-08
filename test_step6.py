from rag_pipeline.context_retrieval import ContextRetriever

retriever = ContextRetriever()

query = "What is the notice period?"
contexts = retriever.retrieve(query)

print("QUERY :" ,  query)
print("\n--- RETRIEVED CONTEXTS ---\n")
for idx , ctx in enumerate(contexts,start=1):
    print(f"[{idx}]" , ctx)