import os
import json
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import List

# Load environment variables
load_dotenv()

# Configuration
PDF_DIRECTORY = "Knowledge base"
OUTPUT_FILE = "llm_chunks_all.json"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is not set in .env file")

# Define the output structure
class Section(BaseModel):
    title: str = Field(description="The title of the section")
    content: str = Field(description="The full text content of the section")
    page_start: int = Field(description="The page number where this section starts")
    source: str = Field(description="The source PDF filename")

class SectionsList(BaseModel):
    sections: List[Section]

def process_single_pdf(pdf_path, source_filename):
    """Process a single PDF and return sections with source metadata"""
    print(f"\n  Processing {source_filename}...")
    
    loader = PyPDFLoader(pdf_path)
    pages = loader.load()
    
    # Combine text but keep track of pages
    full_text_context = ""
    for page in pages:
        full_text_context += f"\n--- PAGE {page.metadata.get('page', 0)} ---\n"
        full_text_context += page.page_content

    print(f"  Loaded {len(pages)} pages. Total characters: {len(full_text_context)}")

    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    parser = JsonOutputParser(pydantic_object=SectionsList)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert document analyzer. Your task is to split the provided document text into logical sections based on its HEADERS and TITLES.\n\n"
                   "Rules:\n"
                   "1. Identify the main sections of the document.\n"
                   "2. Extract the 'title' of the section.\n"
                   "3. Extract the full 'content' belonging to that section. Do not summarize; include the actual text.\n"
                   "4. Note the 'page_start' based on the '--- PAGE X ---' markers in the text.\n"
                   "5. Return the result as a JSON list of sections.\n\n"
                   "{format_instructions}"),
        ("user", "{text}")
    ])

    chain = prompt | llm | parser

    print(f"  Sending to LLM for chunking...")
    result = chain.invoke({
        "text": full_text_context,
        "format_instructions": parser.get_format_instructions()
    })
    
    # Add source to each section
    for section in result.get('sections', []):
        section['source'] = source_filename
    
    return result.get('sections', [])

def chunk_all_pdfs():
    print(f"Scanning directory: {PDF_DIRECTORY}")
    
    if not os.path.exists(PDF_DIRECTORY):
        print(f"Error: {PDF_DIRECTORY} not found.")
        return

    # Find all PDF files
    pdf_files = [f for f in os.listdir(PDF_DIRECTORY) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        print(f"No PDF files found in {PDF_DIRECTORY}")
        return
    
    print(f"Found {len(pdf_files)} PDF file(s): {', '.join(pdf_files)}")
    
    all_sections = []
    
    for pdf_file in pdf_files:
        pdf_path = os.path.join(PDF_DIRECTORY, pdf_file)
        try:
            sections = process_single_pdf(pdf_path, pdf_file)
            all_sections.extend(sections)
            print(f"  ✓ Extracted {len(sections)} sections from {pdf_file}")
        except Exception as e:
            print(f"  ✗ Error processing {pdf_file}: {e}")
    
    # Save combined result
    output_data = {"sections": all_sections}
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=4, ensure_ascii=False)
    
    print(f"\n✓ Successfully saved {len(all_sections)} total sections to {OUTPUT_FILE}")

if __name__ == "__main__":
    chunk_all_pdfs()
