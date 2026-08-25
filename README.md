Hi, This is Basit Zahoor
------------------------------------------
-------------------------------------------
# Enterprise AI Data Analyst & Retention Suite

An interactive web dashboard built with Streamlit that processes e-commerce customer data, runs plain-English database queries, answers corporate policy questions using vector search, and generates executive summaries.

## Key Capabilities

- Natural language querying: Translates plain English questions into SQLite queries to inspect active customer records.
- Automated chart generation: Automatically displays Plotly charts whenever a query returns numerical trends.
- Query security: Includes basic validation to block destructive operations like DROP or DELETE.
- Policy knowledge base: Uses ChromaDB vector search to answer questions grounded directly in company refund and retention documents.
- Executive briefings: Generates structured Markdown reports summarizing overall portfolio health, churn risks, and at-risk revenue.
- Interactive filtering: Filters customer segments and churn status dynamically across all metrics and views.

## Architecture & Data Flow

```text
                        ┌──────────────────────────┐
                        │    Streamlit Interface   │
                        └────────────┬─────────────┘
                                     │
           ┌─────────────────────────┼─────────────────────────┐
           ▼                         ▼                         ▼
   Text-to-SQL Engine       Executive Summaries         Policy RAG Hub
           │                         │                         │
           ▼                         ▼                         ▼
   SQLite (In-Memory)        Gemini 3.5 Model          ChromaDB Vector DB
#THANK YOU
