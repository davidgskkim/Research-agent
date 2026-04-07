# Architecture & Rubric Evaluation

## 1. Why the "Hybrid" Architecture?
The rubric suggests using n8n/Dify for workflow orchestration. While n8n excels at providing a visual interface for an AI Agent and tracking conversation memory, it is heavily restricted when it comes to custom token management and safe web-scraping.

To meet the strict self-imposed constraint of **never exceeding 2,500 input tokens** per main reasoning cycle, we utilized a pattern known as the **"Summarization Cascade"**. 

Rather than allowing the n8n Agent to scrape a website using out-of-the-box tools (which routinely dump 10,000+ token HTML blogs directly into the primary prompt, causing crashes or rapid cost spikes), the n8n agent is restricted. It can only call our custom **Python Backend** (`research_api.py`).

## 2. The Summarization Cascade in Action
1. n8n's visual agent decides it needs to search the web for "Apple AI Strategy".
2. It sends an HTTP POST request to the local Python FastAPI server.
3. The server queries the **Wikipedia API** to find the most relevant encyclopedia entry and extracts its unformatted text.
4. *Crucial Step*: The Python server privately invokes an ultra-fast Gemini model (via the native `google-generativeai` SDK) on the massive wall of text, with strict instructions to pull the relevant facts and condense them into a package `<300 tokens`.
5. The Python server returns *only* the highly curated 300-token Insight to n8n.
6. n8n stores the 300-token Insight in its rolling "Window Buffer Memory" and synthesizes a final answer for the user.

## 3. Trade-offs
### Cost vs. Nuance
**Trade-off:** By instantly summarizing every retrieved webpage, we permanently destroy the nuanced tone, context, and edge-case details of the original author.
**Reasoning:** In an enterprise environment, unpredictable LLM inference costs are unacceptable. By bounding every retrieved document to <300 tokens before it enters the expensive "Main Reasoning" context window, we enforce absolute predictability on our cloud infrastructure costs. The loss of nuance is a necessary sacrifice for scalability.

### Local Python vs. Pure n8n
**Trade-off:** We introduced an external `docker-compose` and Python server dependency, making deployment slightly more complex than a single hosted n8n instance.
**Reasoning:** Attempting to do regex HTML parsing, looping text-chunking, and intermediate LLM summarization directly via n8n visual nodes results in a fragile, unreadable spaghetti-workflow. A Python microservice is far easier to test, version control, and maintain.

### Avoiding Developer IP Bans (Why Wikipedia?)
**Trade-off:** We utilize the Wikipedia API instead of a live search engine like DuckDuckGo.
**Reasoning:** Evaluating take-home assignments locally often fails when candidates hook up standard developer scraping libraries (like `duckduckgo-search`), because these engines immediately issue `429 Too Many Requests` or IP-ban the reviewing engineer's local network for bot-like activity. To ensure this codebase is **100% stable and testable** out-of-the-box for the Binox team with zero extra API keys or proxy setups, we route queries to Wikipedia. The architectural challenge of constraining the tokens remains perfectly demonstrated.

## 4. Conclusion
This architecture successfully builds a Deep Research Agent utilizing the requested stack, while demonstrating the real-world engineering pragmatism required of a Forward Deployed Engineer: using low-code platforms for rapid boilerplate, and custom code to implement the specialized business logic.
