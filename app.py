import os
import re
import streamlit as st
import requests
from bs4 import BeautifulSoup
from google import genai

@st.cache_resource
def get_gemini_client():
    try:
        return genai.Client()
    except Exception as e:
        st.error(f"Failed to initialize Gemini Client: {e}")
        return None

def extract_text_from_url(url: str) -> str:
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()
            
        text = soup.get_text(separator=" ")
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    except Exception as e:
        raise Exception(f"Error fetching the webpage: {str(e)}")

def generate_summary(text: str, client) -> str:
    max_chars = 40000 
    truncated_text = text[:max_chars]
    
    prompt = f"""
    You are an expert research assistant. Analyze the following scraped webpage content and provide a concise, well-structured summary.
    
    Guidelines:
    - Provide a 1-2 sentence high-level overview.
    - Bullet point the key takeaways, arguments, or facts.
    - Keep it objective and easy to read.
    
    Webpage Content:
    {truncated_text}
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text

# UI Config optimized for mobile
st.set_page_config(page_title="Gemini Summarizer", page_icon="🔗", layout="centered")

st.title("🔗 Link Summarizer")
st.write("Paste any link below for an instant AI summary.")

# Secure API Key input if not set in environment secrets
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    api_key = st.sidebar.text_input("Enter your Gemini API Key:", type="password")
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key

client = get_gemini_client()
url_input = st.text_input("Paste URL here:", placeholder="https://example.com/article")

if st.button("Summarize", type="primary", use_container_width=True):
    if not api_key:
        st.warning("Please provide a Gemini API Key to proceed.")
    elif not url_input:
        st.warning("Please enter a valid URL.")
    else:
        with st.spinner("Analyzing webpage..."):
            try:
                scraped_text = extract_text_from_url(url_input)
                if len(scraped_text) < 100:
                    st.error("Could not extract enough text. The site might be protected by a paywall or cookie block.")
                else:
                    summary = generate_summary(scraped_text, client)
                    st.success("Done!")
                    st.markdown("### 📋 Summary")
                    st.write(summary)
            except Exception as e:
                st.error(f"An error occurred: {e}")
