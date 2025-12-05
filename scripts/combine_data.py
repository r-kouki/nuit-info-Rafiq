import json
import os

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON_PATH = os.path.join(SCRIPT_DIR, "data.json")
CHUNKS_JSON_PATH = os.path.join(SCRIPT_DIR, "llm_chunks_all.json")
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "final_combined_data.json")

def load_json(path):
    if not os.path.exists(path):
        print(f"Warning: {path} not found.")
        return {"sections": []}
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def transform_data_json(data):
    """
    Transform data.json format:
    { "page_content": "...", "metadata": { "source": "...", "page": 1, "title": "..." } }
    to llm_chunks_all.json format:
    { "content": "...", "title": "...", "page_start": 1, "source": "..." }
    """
    transformed = []
    sections = data.get("sections", [])
    if isinstance(data, list): # Handle if it's a list at root
        sections = data
        
    for item in sections:
        # Extract fields
        content = item.get("page_content", "")
        metadata = item.get("metadata", {})
        
        title = metadata.get("title", "Untitled")
        page = metadata.get("page", 0)
        source = metadata.get("source", "DeepResearch")
        
        transformed.append({
            "content": content,
            "title": title,
            "page_start": page,
            "source": source
        })
    return transformed

def main():
    print("Loading data files...")
    data_json = load_json(DATA_JSON_PATH)
    chunks_json = load_json(CHUNKS_JSON_PATH)
    
    # Transform data.json
    print("Transforming data.json...")
    data_sections = transform_data_json(data_json)
    print(f"  - {len(data_sections)} sections from data.json")
    
    # Get chunks sections (already in correct format)
    chunks_sections = chunks_json.get("sections", [])
    print(f"  - {len(chunks_sections)} sections from llm_chunks_all.json")
    
    # Combine
    combined_sections = data_sections + chunks_sections
    
    final_data = {
        "sections": combined_sections
    }
    
    print(f"Total sections: {len(combined_sections)}")
    
    # Save
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"Saved combined data to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
