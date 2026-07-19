import streamlit as st
import requests
import networkx as nx
import chromadb
from sentence_transformers import SentenceTransformer

st.set_page_config(page_title="Federated GraphRAG", page_icon="🌐", layout="wide")
st.title("🌐 Federated Multi-Agent GraphRAG Network")
st.write("Decentralized Knowledge Systems Engineering with Hierarchical Orchestration.")

# --- IN-MEMORY EXPERT DATA PLATFORMS (FEDERATED NODE SYSTEM) ---
@st.cache_resource
def bootstrap_federated_nodes():
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    chroma_client = chromadb.Client()
    
    # Node A: Academic Repository Graph Setup
    G_academic = nx.Graph()
    G_academic.add_node("BSCS Degree", desc="Bachelor of Science in Computer Science requires 130+ credit hours and 3.44+ honors tier standards.")
    G_academic.add_node("FYP Project", desc="Final Year Project tracking deep learning models and custom data simulation frameworks.")
    G_academic.add_edge("BSCS Degree", "FYP Project", relation="capstone_requirement")
    
    ac_collection = chroma_client.create_collection(name="academic_federated_db")
    ac_nodes = list(G_academic.nodes)
    ac_embeddings = embedding_model.encode([G_academic.nodes[n]['desc'] for n in ac_nodes]).tolist()
    ac_collection.add(documents=[G_academic.nodes[n]['desc'] for n in ac_nodes], embeddings=ac_embeddings, metadatas=[{"entity": n} for n in ac_nodes], ids=[f"ac_{i}" for i in range(len(ac_nodes))])
    
    # Node B: Financial Operations Graph Setup
    G_finance = nx.Graph()
    G_finance.add_node("Scholarship", desc="Academic excellence fee waivers applied automatically to students tracking above 3.50 CGPA.")
    G_finance.add_node("Late Fine", desc="Operational late transaction penalties incurred on delayed institution fees.")
    G_finance.add_edge("Scholarship", "Late Fine", relation="billing_modifiers")
    
    fin_collection = chroma_client.create_collection(name="finance_federated_db")
    fin_nodes = list(G_finance.nodes)
    fin_embeddings = embedding_model.encode([G_finance.nodes[n]['desc'] for n in fin_nodes]).tolist()
    fin_collection.add(documents=[G_finance.nodes[n]['desc'] for n in fin_nodes], embeddings=fin_embeddings, metadatas=[{"entity": n} for n in fin_nodes], ids=[f"fin_{i}" for i in range(len(fin_nodes))])
    
    return embedding_model, G_academic, ac_collection, G_finance, fin_collection

embedder, G_ac, db_ac, G_fin, db_fin = bootstrap_federated_nodes()

# --- LOCAL LLM BRIDGE COMPONENT ---
def run_agent_inference(system_rules, payload_prompt):
    try:
        res = requests.post("http://localhost:11434/api/generate", json={
            "model": "llama3", "system": system_rules, "prompt": payload_prompt, "stream": False, "options": {"temperature": 0.1}
        })
        return res.json().get("response", "").strip()
    except:
        return "ERROR_NODE_OFFLINE"

# --- APPLICATION DESK WORKFLOW ---
user_query = st.text_input("Deploy Cross-Border System Query:", placeholder="e.g., Explain graduation parameters and if top honors grant fee waivers.")

if user_query:
    st.markdown("---")
    
    # STAGE 1: COGNITIVE ORCHESTRATION LAYER (PLANNING AGENT)
    planner_system = (
        "You are the Core Cognitive Orchestrator. Decompose the request into destination paths. "
        "Respond with EXACTLY one or both of these keywords: 'ACADEMIC', 'FINANCE'. Separation by commas only."
    )
    routing_plan = run_agent_inference(planner_system, f"Evaluate Route: {user_query}")
    
    st.subheader("🎯 Orchestrator Task Execution Allocation Maps")
    st.info(f"**Planner Target Execution Strategy Selected:** {routing_plan}")
    
    aggregated_context = []
    
    # STAGE 2: FEDERATED ISOLATED DATA PASSES (WORKER AGENTS)
    q_vec = embedder.encode([user_query]).tolist()
    
    if "ACADEMIC" in routing_plan.upper():
        ac_res = db_ac.query(query_embeddings=q_vec, n_results=1)
        if ac_res['documents'][0]:
            ac_anchor = ac_res['metadatas'][0][0]['entity']
            ac_neighbors = list(G_ac.neighbors(ac_anchor))
            aggregated_context.append(f"Academic Sub-Graph Node: {ac_anchor} -> Neighbors: {ac_neighbors} -> System Facts: {ac_res['documents'][0][0]}")
            
    if "FINANCE" in routing_plan.upper():
        fin_res = db_fin.query(query_embeddings=q_vec, n_results=1)
        if fin_res['documents'][0]:
            fin_anchor = fin_res['metadatas'][0][0]['entity']
            fin_neighbors = list(G_fin.neighbors(fin_anchor))
            aggregated_context.append(f"Financial Sub-Graph Node: {fin_anchor} -> Neighbors: {fin_neighbors} -> System Facts: {fin_res['documents'][0][0]}")
            
    context_payload = "\n".join(aggregated_context)
    
    # STAGE 3: SYNTHESIS CORE & CRITIC EVALUATION LOOP
    if context_payload:
        col_logs, col_final = st.columns(2)
        
        with col_logs:
            st.subheader("🕸️ Federated Graph Context Payload")
            st.code(context_payload, language="markdown")
            
        with col_final:
            st.subheader("🤖 Synthesized Expert Resolution")
            
            draft_system = "Synthesize cross-border data structures cleanly. Answer formal questions using only provided data payloads."
            draft_answer = run_agent_inference(draft_system, f"Payload:\n{context_payload}\n\nQuestion: {user_query}")
            
            # Critic Inspection Layer (Self-Correction Step)
            critic_system = (
                "You are the Chief Auditor Agent. Check if the generated answer contains ungrounded assumptions or hallucinations outside the payload data. "
                "Respond with 'PASSED' if safe, or rewrite the answer completely to strip out speculative assumptions."
            )
            final_audit_response = run_agent_inference(critic_system, f"Data Payload:\n{context_payload}\n\nGenerated Draft:\n{draft_answer}")
            
            if "PASSED" in final_audit_response.upper():
                st.success(draft_answer)
                st.caption("🛡️ **System Auditor Metric:** Verification Loop Checked. Zero speculative anomalies isolated.")
            else:
                st.warning("⚠️ Draft flagged by Critic. Injecting audited alignment output:")
                st.success(final_audit_response)
    else:
        st.error("Decentralized data routes refused context resolution maps.")