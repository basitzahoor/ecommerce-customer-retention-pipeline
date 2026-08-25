import os
import glob
import pandas as pd
import plotly.express as px
import sqlite3
import streamlit as st
import chromadb
from google import genai
from google.genai import types

# --- 1. PAGE SETUP & CONFIGURATION ---
st.set_page_config(
    page_title="Enterprise AI Data Analyst & Retention Suite",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. GEMINI CLIENT INITIALIZATION ---
@st.cache_resource
def get_gemini_client():
    api_key = st.secrets.get("GEMINI_API_KEY")
    if not api_key:
        st.error("⚠️ GEMINI_API_KEY missing in secrets.toml! Please add it to run AI features.")
        return None
    return genai.Client(api_key=api_key)

ai_client = get_gemini_client()

# --- 3. DYNAMIC DATA LOADING ---
@st.cache_data
def load_data():
    file_path = "processed_customer_data.csv"
    if not os.path.exists(file_path):
        st.error(f"⚠️ Critical Error: '{file_path}' was not found in the project folder!")
        st.stop()
    return pd.read_csv(file_path)

raw_df = load_data()

# --- 4. DYNAMIC VECTOR DB SETUP (RAG) ---
@st.cache_resource
def init_vector_db():
    chroma_client = chromadb.Client()
    collection = chroma_client.get_or_create_collection(name="retention_playbooks")
    
    knowledge_dir = "knowledge_base"
    if os.path.exists(knowledge_dir):
        text_files = glob.glob(os.path.join(knowledge_dir, "*.txt"))
        
        documents_list = []
        ids_list = []
        
        for idx, file_path in enumerate(text_files):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    documents_list.append(content)
                    ids_list.append(f"doc_{idx}_{os.path.basename(file_path)}")
        
        if documents_list and collection.count() == 0:
            collection.add(documents=documents_list, ids=ids_list)
            
    return collection

vector_db = init_vector_db()

# --- 5. SIDEBAR DYNAMIC FILTERS ---
st.sidebar.image("https://img.icons8.com/color/96/000000/dashboard-layout.png", width=60)
st.sidebar.title("Data Controls")
st.sidebar.markdown("Filter customer segment and churn metrics dynamically across the suite.")

# Dynamic segment selection
all_segments = raw_df["Customer_Segment"].dropna().unique().tolist() if "Customer_Segment" in raw_df.columns else []
selected_segments = st.sidebar.multiselect(
    "Select Customer Segments:",
    options=all_segments,
    default=all_segments
)

# Dynamic churn status selection
all_churn_statuses = raw_df["Churn_Status"].dropna().unique().tolist() if "Churn_Status" in raw_df.columns else []
selected_statuses = st.sidebar.multiselect(
    "Select Churn Status:",
    options=all_churn_statuses,
    default=all_churn_statuses
)

# Apply dynamic filters to DataFrame
filtered_df = raw_df.copy()
if selected_segments:
    filtered_df = filtered_df[filtered_df["Customer_Segment"].isin(selected_segments)]
if selected_statuses:
    filtered_df = filtered_df[filtered_df["Churn_Status"].isin(selected_statuses)]

st.sidebar.markdown("---")
st.sidebar.info(f"📊 **Active Records:** {len(filtered_df)} / {len(raw_df)}")

# --- 6. IN-MEMORY SQLITE & SCHEMA EXTRACTION ---
# Uses filtered dataset for SQL queries
conn = sqlite3.connect(":memory:")
filtered_df.to_sql("customers", conn, index=False, if_exists="replace")

def get_dynamic_schema(connection):
    cursor = connection.cursor()
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='customers';")
    schema_tuple = cursor.fetchone()
    return schema_tuple[0] if schema_tuple else ""

db_schema = get_dynamic_schema(conn)

# --- 7. DASHBOARD HEADER & KPI CARDS ---
st.title("⚡ Enterprise AI Intelligence & Retention Suite")
st.caption("Real-Time Analytics | Text-to-SQL Engine | Grounded Policy RAG | Automated Leadership Summaries")

st.markdown("---")

# KPI Summary Scorecards
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
total_cust = len(filtered_df)
total_ltv = filtered_df["LifetimeValue"].sum() if "LifetimeValue" in filtered_df.columns else 0
churned_count = len(filtered_df[filtered_df["Churn_Status"] == "Churned"]) if "Churn_Status" in filtered_df.columns else 0
at_risk_rev = filtered_df[filtered_df["Customer_Segment"] == "At-Risk VIP"]["LifetimeValue"].sum() if "Customer_Segment" in filtered_df.columns and "LifetimeValue" in filtered_df.columns else 0

kpi1.metric("Active Customer Scope", f"{total_cust:,}")
kpi2.metric("Filtered LTV Portfolio", f"${total_ltv:,.2f}")
kpi3.metric("Churned Accounts", f"{churned_count}")
kpi4.metric("At-Risk VIP Revenue", f"${at_risk_rev:,.2f}", delta="-High Risk" if at_risk_rev > 0 else "Clear", delta_color="inverse")

# --- 8. VISUAL DASHBOARD SECTION ---
st.markdown("### 📈 Portfolio Health & Risk Analytics")

c1, c2 = st.columns(2)

with c1:
    if "Customer_Segment" in filtered_df.columns and "LifetimeValue" in filtered_df.columns and not filtered_df.empty:
        fig_pie = px.pie(
            filtered_df, 
            names="Customer_Segment", 
            values="LifetimeValue", 
            title="LTV Revenue Distribution by Segment",
            hole=0.45,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_pie.update_layout(margin=dict(t=40, b=20, l=10, r=10))
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.warning("Insufficient data to display LTV Revenue Distribution.")

with c2:
    if "Recency_Days" in filtered_df.columns and "LifetimeValue" in filtered_df.columns and not filtered_df.empty:
        fig_scatter = px.scatter(
            filtered_df, 
            x="Recency_Days", 
            y="LifetimeValue", 
            color="Churn_Status" if "Churn_Status" in filtered_df.columns else None,
            hover_name="CompanyName" if "CompanyName" in filtered_df.columns else None,
            title="Account Recency vs. Lifetime Value",
            labels={"Recency_Days": "Days Inactive", "LifetimeValue": "LTV ($)"},
            color_discrete_map={"Active": "#2ecc71", "At-Risk": "#f39c12", "Churned": "#e74c3c"}
        )
        fig_scatter.update_layout(margin=dict(t=40, b=20, l=10, r=10))
        st.plotly_chart(fig_scatter, use_container_width=True)
    else:
        st.warning("Insufficient data to display Recency vs LTV scatter plot.")

# --- 9. MULTI-TAB INTERACTION HUB ---
st.markdown("---")
tab1, tab2, tab3 = st.tabs(["💬 Dynamic Text-to-SQL Engine", "📊 Executive Summary AI", "📄 Policy RAG Knowledge Hub"])

# ==========================================
# TAB 1: TEXT-TO-SQL ENGINE + AUTO VISUALS
# ==========================================
with tab1:
    st.subheader("Ask AI to Query Your Active Dataset")
    st.markdown("Write questions in plain English. The AI generates safe SQL queries, fetches data, and automatically plots charts when applicable.")

    user_question = st.text_input(
        "Enter your query:",
        value="Show me top 5 customers by LifetimeValue with their Recency_Days"
    )

    col_btn, col_help = st.columns([1, 4])
    with col_btn:
        run_sql = st.button("🚀 Run AI Query", use_container_width=True)

    if run_sql:
        if ai_client:
            prompt = f"""
            You are an expert SQL translator. Convert the request into a valid SQLite query.
            DATABASE SCHEMA: {db_schema}
            USER REQUEST: {user_question}
            CONSTRAINTS: 
            - Output raw SQL ONLY. Do NOT wrap inside markdown formatting like ```sql.
            - Query the table named 'customers'.
            - Only use SELECT statements.
            """
            try:
                with st.spinner("Translating natural language to SQL..."):
                    response = ai_client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt,
                        config=types.GenerateContentConfig(temperature=0.0)
                    )
                    generated_sql = response.text.strip().replace("```sql", "").replace("```", "").strip()

                # --- ADVANCED FEATURE: SQL SAFETY GUARDRAILS ---
                forbidden_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "REPLACE"]
                if any(kw in generated_sql.upper() for kw in forbidden_keywords):
                    st.error("⚠️ Security Violation: Destructive SQL operations (DROP, DELETE, UPDATE) are blocked.")
                else:
                    st.info(f"**Executed SQL Query:** `{generated_sql}`")
                    
                    # Execute SQL query
                    query_result_df = pd.read_sql_query(generated_sql, conn)
                    
                    if not query_result_df.empty:
                        st.dataframe(query_result_df, use_container_width=True)
                        
                        # --- ADVANCED FEATURE: AUTOMATED CHART GENERATION ---
                        numeric_cols = query_result_df.select_dtypes(include=["number"]).columns.tolist()
                        text_cols = query_result_df.select_dtypes(include=["object", "string"]).columns.tolist()

                        if len(numeric_cols) >= 1 and len(text_cols) >= 1:
                            with st.expander("📈 Visual Data Analysis (Auto-Generated Chart)", expanded=True):
                                category_col = text_cols[0]
                                value_col = numeric_cols[0]
                                
                                auto_fig = px.bar(
                                    query_result_df, 
                                    x=category_col, 
                                    y=value_col,
                                    title=f"{value_col} by {category_col}",
                                    color=value_col,
                                    color_continuous_scale="Blues"
                                )
                                st.plotly_chart(auto_fig, use_container_width=True)
                    else:
                        st.warning("Query returned zero matching records.")
            except Exception as e:
                st.error(f"Execution Error: {e}")
        else:
            st.warning("AI Client not initialized. Check your secrets.toml file.")

# ==========================================
# TAB 2: EXECUTIVE BRIEFING & EXPORT
# ==========================================
with tab2:
    st.subheader("Generate Strategic Leadership Briefing")
    st.markdown("AI scans your active filtered portfolio data and produces a Chief Revenue Officer summary report.")

    if st.button("📝 Generate Executive Briefing", use_container_width=False):
        if ai_client:
            at_risk_df = filtered_df[filtered_df["Customer_Segment"] == "At-Risk VIP"] if "Customer_Segment" in filtered_df.columns else pd.DataFrame()
            
            at_risk_text = "None"
            if not at_risk_df.empty:
                at_risk_text = "\n".join([f"- {row.get('CompanyName', 'Unknown')}: ${row.get('LifetimeValue', 0):,.2f} LTV, {row.get('Recency_Days', 0)} days inactive" for _, row in at_risk_df.iterrows()])

            summary_prompt = f"""
            You are a Chief Revenue Officer. Write a concise executive summary based on these active metrics:
            
            PORTFOLIO SNAPSHOT:
            - Total Scope Customers: {total_cust}
            - Total Filtered LTV: ${total_ltv:,.2f}
            - Churned Count: {churned_count}
            - Revenue At Risk: ${at_risk_rev:,.2f}
            
            AT-RISK ACCOUNTS DETAILED:
            {at_risk_text}

            STRUCTURE INSTRUCTIONS:
            1. Executive Portfolio Health (2 bullet points)
            2. Financial & Churn Risk Analysis (2 bullet points)
            3. Tactical Retention Action Plan (2 concrete steps)

            STRICT FORMATTING RULE: Clean Markdown plain text ONLY. DO NOT use LaTeX symbols, equation blocks, or math notation ($ for variables).
            """

            with st.spinner("Generating C-level analysis with Gemini 3.5 Flash-Lite..."):
                summary_response = ai_client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=summary_prompt,
                    config=types.GenerateContentConfig(temperature=0.3)
                )
                
                briefing_text = summary_response.text
                st.success("Briefing Generated Successfully!")
                st.markdown("---")
                st.markdown(briefing_text)
                st.markdown("---")

                # --- ADVANCED FEATURE: BRIEFING DOWNLOAD BUTTON ---
                st.download_button(
                    label="📥 Export Briefing as Markdown (.md)",
                    data=briefing_text,
                    file_name="executive_retention_briefing.md",
                    mime="text/markdown"
                )
        else:
            st.warning("AI Client not initialized.")

# ==========================================
# TAB 3: RETENTION PLAYBOOK RAG SEARCH
# ==========================================
with tab3:
    st.subheader("Grounded Search in Corporate Playbooks & Policies")
    st.markdown("Query company policy documents stored in vector storage (ChromaDB) to retrieve exact operational guidelines.")

    rag_query = st.text_input(
        "Ask a policy or playbook question:",
        value="What is our exact protocol for At-Risk VIP accounts?"
    )

    if st.button("🔍 Search Playbooks", use_container_width=False):
        if ai_client:
            with st.spinner("Retrieving vector embeddings from knowledge base..."):
                retrieved_results = vector_db.query(query_texts=[rag_query], n_results=2)
            
            if retrieved_results and retrieved_results.get("documents") and retrieved_results["documents"][0]:
                context_docs = "\n\n".join(retrieved_results["documents"][0])

                with st.expander("🔎 View Raw Vector Context Documents", expanded=False):
                    st.write(context_docs)

                rag_prompt = f"""
                CONTEXT DOCUMENTS FROM KNOWLEDGE BASE:
                {context_docs}

                USER QUESTION:
                {rag_query}

                INSTRUCTIONS:
                Answer accurately using ONLY the context documents provided above.
                If the answer cannot be found in the context, explicitly state: "The requested information is not available in the corporate playbooks."
                """

                with st.spinner("Formulating grounded response..."):
                    rag_response = ai_client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=rag_prompt,
                        config=types.GenerateContentConfig(temperature=0.1)
                    )
                    st.success("**Grounded Policy Answer:**")
                    st.write(rag_response.text)
            else:
                st.error("No relevant documents found in the vector database!")
        else:
            st.warning("AI Client not initialized.")