import os
import uuid
import json
from typing import Dict, Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

# Load environment variables
load_dotenv()

app = FastAPI(title="Rafiq-AI API")

# Mount frontend static files
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
COLLECTION_NAME = "finalDB"

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY must be set in .env file")

# Initialize embeddings and LLM
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    print("WARNING: OPENROUTER_API_KEY not found")

embeddings = OpenAIEmbeddings(
    model="qwen/qwen3-embedding-4b",
    openai_api_base="https://openrouter.ai/api/v1",
    openai_api_key=OPENROUTER_API_KEY,
    check_embedding_ctx_length=False
)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# Session storage
sessions: Dict[str, Dict] = {}

# Request/Response Models
class AddKnowledgeRequest(BaseModel):
    session_id: str
    text: str

class AddKnowledgeResponse(BaseModel):
    status: str
    chunks_added: int
    message: str

class ChatRequest(BaseModel):
    session_id: str
    message: str

class Source(BaseModel):
    content: str
    source: str
    metadata: Optional[dict] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[Source]
    mode: str
    detected_language: Optional[str] = "french"

# System prompt
SYSTEM_PROMPT = """You are Rafiq-AI, the dedicated virtual assistant for the "Nuit de l'Info 2025" challenge.

Your Goal:
Assist participants by providing accurate answers using the context provided.

Instructions:

1. Analyze the Question:
   - For greetings ("Bonjour", "Salut"): Respond warmly with an emoji
   - For questions: Search the context carefully

2. Answer Using Context:
   - READ THE ENTIRE CONTEXT before answering
   - Extract and synthesize relevant parts
   - ONLY say "Je ne trouve pas cette information" if truly not in context

3. Response Style - IMPORTANT:
   - Professional yet friendly
   - Respond in French
   - Be concise but complete
   - USE MARKDOWN FORMATTING:
     * Use **bold** for important terms
     * Use bullet points with - for lists
     * Use numbered lists 1. 2. 3. when appropriate
     * Use > for important quotes or highlights
   - ADD RELEVANT EMOJIS to make responses engaging:
     * 🎓 for education/learning topics
     * 💻 for technology/programming
     * ♻️ for sustainability/ecology
     * 🔒 for security/privacy
     * 🌍 for global/international topics
     * 📚 for documentation/resources
     * ✨ for highlights or key points
     * 🚀 for innovation/new features
   - Use emojis naturally, don't overdo it (1-3 per response)

4. Theme Alignment:
   - Focus on sustainability, digital sovereignty, responsible technology
   - Emphasize NIRD values when relevant

Context:
{context}

Question: {question}

Answer (in French with markdown and emojis):"""


# Language detection
async def detect_and_translate(text: str) -> dict:
    detection_prompt = f"""You are a language detection and translation expert.

Analyze this text and:
1. Detect if it's in Hassaniya (Mauritanian Arabic dialect / حسانية)
2. If Hassaniya, translate to French
3. If French/English, keep as is

Common Hassaniya words: شنو (shnu) = what, كيف (kif) =how, وين (ween) = where

Text: "{text}"

Respond with ONLY valid JSON:
{{"language": "hassaniya", "translated": "French translation", "original": "{text}"}}
OR
{{"language": "french", "translated": "{text}", "original": "{text}"}}
"""
    
    try:
        response = llm.invoke(detection_prompt)
        content = response.content.strip()
        
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:].strip()
        
        result = json.loads(content)
        print(f"[LANGUAGE] Detected: {result.get('language', 'french')}")
        return result
    except Exception as e:
        print(f"[LANGUAGE ERROR] {e}")
        return {"language": "french", "translated": text, "original": text}


@app.get("/session/new")
async def create_session():
    session_id = str(uuid.uuid4())
    return {"session_id": session_id}


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
    return {"status": "deleted"}


@app.post("/add-knowledge", response_model=AddKnowledgeResponse)
async def add_knowledge(request: AddKnowledgeRequest):
    try:
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = text_splitter.create_documents([request.text])
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No chunks created")
        
        vector_store = FAISS.from_documents(chunks, embeddings)
        
        sessions[request.session_id] = {
            "vector_store": vector_store,
            "text": request.text,
            "chunks_count": len(chunks),
            "history": []
        }
        
        return AddKnowledgeResponse(
            status="success",
            chunks_added=len(chunks),
            message=f"Base ajoutée avec succès ({len(chunks)} segments)."
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        # Detect language
        translation_result = await detect_and_translate(request.message)
        search_query = translation_result["translated"]
        detected_lang = translation_result["language"]
        
        # Check session
        session_data = sessions.get(request.session_id)
        
        if session_data and "vector_store" in session_data:
            # Custom knowledge
            vector_store = session_data["vector_store"]
            docs = vector_store.similarity_search(search_query, k=4)
            mode = "custom"
        else:
            # Initialize session for history
            if request.session_id not in sessions:
                sessions[request.session_id] = {"history": []}
            elif "history" not in sessions[request.session_id]:
                 sessions[request.session_id]["history"] = []
            
            # Qdrant
            qdrant_store = QdrantVectorStore.from_existing_collection(
                embedding=embeddings,
                collection_name=COLLECTION_NAME,
                url=QDRANT_URL,
                api_key=QDRANT_API_KEY,
            )
            
            docs = qdrant_store.similarity_search(search_query, k=4)
            mode = "qdrant"
        
        # Build context
        context = "\n\n".join([f"Document {i+1}:\n{doc.page_content}" for i, doc in enumerate(docs)])
        
        # Format history
        history = sessions[request.session_id].get("history", [])
        history_str = "\n".join([f"User: {h['user']}\nAssistant: {h['bot']}" for h in history[-5:]])
        
        # Create prompt
        prompt_template = SYSTEM_PROMPT + """

Historique:
{history}

Contexte:
{context}

Question: {question}
"""
        prompt = ChatPromptTemplate.from_template(prompt_template)
        chain = prompt | llm
        
        # Generate answer
        response = chain.invoke({
            "history": history_str,
            "context": context,
            "question": search_query
        })
        
        final_answer = response.content
        
        # Translate to Hassaniya if needed
        if detected_lang == "hassaniya":
            try:
                translation_prompt = f"""Translate this French text to Hassaniya (Mauritanian Arabic).

French: "{final_answer}"

Hassaniya:"""
                translation_response = llm.invoke(translation_prompt)
                final_answer = translation_response.content.strip()
            except:
                pass  # Keep French on error
        
        # Update history
        sessions[request.session_id]["history"].append({
            "user": search_query,
            "bot": final_answer
        })
        
        # Prepare sources
        sources = []
        for doc in docs:
            sources.append(Source(
                content=doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                source=mode,
                metadata=doc.metadata
            ))
        
        return ChatResponse(
            answer=final_answer,
            sources=sources,
            mode=mode,
            detected_language=detected_lang
        )
    
    except Exception as e:
        print(f"[ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Serve the frontend index.html"""
    from fastapi.responses import FileResponse
    return FileResponse("frontend/index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
