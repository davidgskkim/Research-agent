import os
import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Deep Research Compressing API")

class SearchQuery(BaseModel):
    query: str

class CompressedInsight(BaseModel):
    original_query: str
    source_url: str
    insight: str
    token_estimate: int

def fetch_page_text(url: str) -> str:
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        
        for script in soup(["script", "style"]):
            script.extract()
            
        text = soup.get_text(separator=' ', strip=True)
        # Cap to 15,000 characters to prevent overloading the Gemini context window during summarization
        return text[:15000] 
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return ""

def compress_text(text: str, query: str) -> str:
    if not text:
        return "Failed to retrieve readable content from this source."
        
    try:
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        print("\n--- AVAILABLE MODELS ---")
        available_models = []
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                available_models.append(m.name)
                print(m.name)
        print("------------------------\n")
        
        # Safely select the best available model
        if 'models/gemini-1.5-flash' in available_models:
            target_model = 'gemini-1.5-flash'
        elif 'models/gemini-1.5-pro' in available_models:
            target_model = 'gemini-1.5-pro'
        elif 'models/gemini-1.0-pro' in available_models:
            target_model = 'gemini-1.0-pro'
        elif 'models/gemini-pro' in available_models:
            target_model = 'gemini-pro'
        else:
            target_model = available_models[0].replace('models/', '') if available_models else 'gemini-1.5-flash'
            
        print(f"USING MODEL: {target_model}")
        model = genai.GenerativeModel(target_model)
        
        prompt = f"""
        You are an expert research analyst enforcing strict token limits.
        A user is researching: "{query}"
        
        Here is the raw text from a relevant webpage:
        ---
        {text}
        ---
        
        Extract the most important facts directly answering the query. 
        You MUST compress these facts into a highly dense summary.
        Your output MUST be under 300 tokens (approx 200 words).
        Do not include pleasantries. Only output the facts.
        """
        
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error calling Gemini: {e}")
        return "Error compressing text with LLM."

@app.post("/search_and_compress", response_model=CompressedInsight)
def search_and_compress(body: SearchQuery):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY environment variable not set. Please copy .env.example to .env and insert your key.")
        
    print(f"Received query: {body.query}")
    
    try:
        # Fallback to Wikipedia API since DuckDuckGo blocks IPs aggressively
        import urllib.parse
        safe_query = urllib.parse.quote(body.query)
        search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={safe_query}&utf8=&format=json"
        
        headers = {"User-Agent": "DeepResearchAgent/1.0"}
        search_resp = requests.get(search_url, headers=headers, timeout=10).json()
        
        if not search_resp.get('query', {}).get('search'):
            return CompressedInsight(
                original_query=body.query,
                source_url="Wikipedia",
                insight="No web search results found for this query.",
                token_estimate=10
            )
            
        top_result = search_resp['query']['search'][0]
        page_id = top_result['pageid']
        top_url = f"https://en.wikipedia.org/?curid={page_id}"
        print(f"Top URL found: {top_url}")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"WEB SEARCH FAILED: {e}")
        raise HTTPException(status_code=500, detail=f"Web search failed: {e}")

    try:
        page_url = f"https://en.wikipedia.org/w/api.php?action=query&prop=extracts&pageids={page_id}&explaintext=1&format=json"
        page_content = requests.get(page_url, headers=headers).json()
        raw_text = page_content['query']['pages'][str(page_id)]['extract'][:15000]
    except Exception as e:
        print(f"Error fetching page content: {e}")
        raw_text = "Failed to retrieve page content."
    
    print("Compressing text using Gemini...")
    insight = compress_text(raw_text, body.query)
    
    token_estimate = int(len(insight.split()) * 1.3)
    
    print(f"Compressed Insight generated. Est Token Count: {token_estimate}")
    
    return CompressedInsight(
        original_query=body.query,
        source_url=top_url,
        insight=insight,
        token_estimate=token_estimate
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
