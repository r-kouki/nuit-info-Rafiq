import json
import os
import math
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

# Load environment variables
load_dotenv()

# Configuration
JSON_FILE_PATH = os.path.join(os.path.dirname(__file__), "final_combined_data.json")
COLLECTION_NAME = "finalDB"
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# Control flags
FORCE_RECREATE = os.getenv("FORCE_RECREATE", "true").lower() in ("1", "true", "yes")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "100"))

# Check for OpenRouter key
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY is not set in .env file")

if not QDRANT_URL:
    print("Warning: QDRANT_URL not set, defaulting to localhost.")
    QDRANT_URL = "http://localhost:6333"

# Set OpenAI key env var to OpenRouter key for compatibility if needed by some libs
os.environ["OPENAI_API_KEY"] = OPENROUTER_API_KEY

def ingest_llm_chunks():
    print(f"Loading LLM chunks from {JSON_FILE_PATH}...")
    
    if not os.path.exists(JSON_FILE_PATH):
        print(f"Error: {JSON_FILE_PATH} not found.")
        return

    with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # The LLM chunks JSON has a "sections" key
    sections = data.get("sections", [])
    
    if not sections:
        print("No sections found in JSON file.")
        return

    print(f"Loaded {len(sections)} sections.")

    documents = []
    for section in sections:
        content = section.get("content", "")
        title = section.get("title", "")
        page_start = section.get("page_start", 0)
        source = section.get("source", "Unknown")  # Use source from JSON
        
        # Create metadata
        doc_metadata = {
            "source": source,
            "page": page_start,
            "title": title
        }
        
        doc = Document(page_content=content, metadata=doc_metadata)
        documents.append(doc)

    print(f"Prepared {len(documents)} documents for ingestion.")

    print("Initializing Embedding Model (OpenRouter)...")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    embeddings = OpenAIEmbeddings(
        model="qwen/qwen3-embedding-4b",
        openai_api_base="https://openrouter.ai/api/v1",
        openai_api_key=OPENROUTER_API_KEY,
        check_embedding_ctx_length=False
    )

    print(f"Connecting to Qdrant at {QDRANT_URL}...")

    total = len(documents)
    if total == 0:
        print("No documents to ingest. Exiting.")
        return

    num_batches = math.ceil(total / BATCH_SIZE)
    print(f"Ingesting into Qdrant in {num_batches} batch(es) (batch size = {BATCH_SIZE})...")

    for idx in range(0, total, BATCH_SIZE):
        batch = documents[idx : idx + BATCH_SIZE]
        batch_num = idx // BATCH_SIZE + 1
        # Only force recreate on the very first batch if requested
        recreate_flag = FORCE_RECREATE and (idx == 0)
        
        print(f"  Batch {batch_num}/{num_batches}: uploading {len(batch)} document(s) (force_recreate={recreate_flag})...")

        QdrantVectorStore.from_documents(
            batch,
            embeddings,
            url=QDRANT_URL,
            api_key=QDRANT_API_KEY,
            collection_name=COLLECTION_NAME,
            force_recreate=recreate_flag
        )

        print(f"  Batch {batch_num} done.")

    print("Ingestion complete!")
    print(f"Collection '{COLLECTION_NAME}' now contains {total} LLM-generated chunks.")

if __name__ == "__main__":
    ingest_llm_chunks()
