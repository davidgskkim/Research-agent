# Deep Research Agent (Hybrid n8n + Python)

This project implements a Deep Research Agent (G3) using **n8n** for visual orchestration and memory routing, alongside a **custom Python backend** to enforce strict token limitations via a "Summarization Cascade."

## Why this Architecture? (The "Forward Deployed Engineer" Approach)
While n8n is fantastic for rapidly wiring up chat interfaces and basic routing, its default tools (like "Web Search") lack the granular control required to enforce strict constraints (like a <2,500 token limit). If you dump a raw website's HTML into an n8n Agent, the LLM will crash or rapidly exhaust context windows.

This hybrid approach demonstrates pragmatism:
1. **n8n** handles the "glue": The chat interface, the agent looping logic, and the rolling memory buffer.
2. **Python (FastAPI)** handles the complex constraint logic: It scrapes the target website and immediately uses an LLM to condense the article into a strict `<300 token` Insight *before* returning it to n8n.

## Initial Setup

1. Copy `.env.example` to a new file named `.env`
2. Insert your Google Gemini API Key inside `.env`:
   ```text
   GEMINI_API_KEY=your_real_key_here
   ```

## Running the Python Compression API
This local server acts as a custom "Tool" for n8n to call.
1. Make sure you have python installed.
2. Install the requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the server:
   ```bash
   python research_api.py
   ```
   *The server will start on `http://localhost:8000`*

## Running n8n (Locally & Free)
1. Ensure you have Docker installed and running.
2. Open a new terminal in this folder and run:
   ```bash
   docker-compose up -d
   ```
3. Open your browser to `http://localhost:5678` 
4. Set up your local admin account (it is completely free and isolated to your machine).

## Building the n8n Agent
Once inside n8n, create a new workflow. It takes 2 minutes to click together:

1. **Add Node**: Select `Chat Trigger`.
2. **Add Node**: Select `AI Agent`. Connect `Chat Trigger` to `AI Agent`.
3. **Configure Agent**: 
   - Under **Model**, attach the `Google Gemini Chat Model` node (you will need to paste your Gemini API key in the n8n credentials panel here too).
   - Under **Memory**, attach a `Window Buffer Memory` node. Set the session limit to store only the last ~5 interactions to ensure we stay under the 2,500 token limit.
   - Under **Tools**, attach an `HTTP Request` tool.
4. **Configure HTTP Request Tool**:
   - **Name**: `Deep_Search_Compressor`
   - **Description**: `Use this tool to search the web for any live information. Pass the search query in the body.`
   - **Method**: `POST`
   - **URL**: `http://host.docker.internal:8000/search_and_compress` (Use `host.docker.internal` so the docker container can talk to your local python server).
   - **Send Body**: Switch to true, select JSON.
   - **Body format**: 
     ```json
     {
       "query": "{{$fromAI('query')}}"
     }
     ```

## Usage
Click "Test Workflow" or "Chat" inside n8n.
Ask it a complex question like: *"Research the Q4 2023 revenue growth of Nvidia compared to AMD. Search for each and compare."*

Watch as n8n decides to call your Python API. Your python terminal will show it scraping sites and compressing the knowledge dynamically, safely feeding it back into the n8n visual flow!
