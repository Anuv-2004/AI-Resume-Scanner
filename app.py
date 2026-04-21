from pypdf import PdfReader
import streamlit as st
import json
from openai import OpenAI

# Initialize OpenAI client with your API key
client = None
try:
    api_key = st.secrets.get("openai_api_key")
    if api_key and not api_key.startswith("sk-"):
        st.warning("⚠️ Please add a valid OpenAI API key to .streamlit/secrets.toml")
    else:
        client = OpenAI(api_key=api_key) if api_key else None
except Exception as e:
    st.warning(f"⚠️ Could not initialize OpenAI client: {str(e)}")

# Mock response for testing (when API key is invalid)
MOCK_RESPONSE = {
    "ats_score": 78,
    "overall_rating": "Good Match",
    "strengths": ["Strong technical background", "Relevant experience in field", "Clear communication skills"],
    "weaknesses": ["Limited leadership experience", "Could improve project management", "Technical skills could be broader"],
    "missing_keywords": ["Agile", "Cloud Computing", "Machine Learning", "DevOps", "Python"],
    "improvement_tips": ["Add cloud certifications to resume", "Highlight leadership projects", "Include specific metrics and achievements"],
    "summary": "Your resume is a good match for the role with strong technical foundation. Adding more project-specific metrics and cloud technologies would significantly improve your ATS score."
}

def ask_ai(prompt):
    if client is None:
        st.info("📝 Using demo mode (no valid API key). Showing sample analysis.")
        return json.dumps(MOCK_RESPONSE)
    
    try:
        r = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        return r.choices[0].message.content
    except Exception as e:
        st.info("📝 Using demo mode due to API error. Showing sample analysis.")
        return json.dumps(MOCK_RESPONSE)

def extract_pdf(file):
    reader = PdfReader(file)
    return ''.join(p.extract_text() or '' for p in reader.pages)

left, right = st.columns([1,1])
with left:
    st.subheader('Upload Resume')
    resume_file = st.file_uploader('PDF resume', type=['pdf'])
    job_role = st.text_input(
        'Target job role:',
        placeholder='e.g. Data Scientist'
    )
    job_desc = st.text_area(
        'Paste Job Description (optional):',
        height=130
    )
    scan_btn = st.button('Scan Resume', use_container_width=True)

with right:
    if scan_btn:
        if not resume_file:
            st.error("Please upload a PDF resume.")
        elif not job_role:
            st.error('Please enter the target job role!')
        else:
            with st.spinner('Scanning resume...'):
                resume_text = extract_pdf(resume_file)
                prompt = (
                    'You are an ATS and HR expert. '
                    'Analyze resume for role: ' + job_role +
                    ' Resume text: ' + resume_text[:3000] +  # First 3000 chars
                    ' Return ONLY valid JSON with keys: '
                    ' ats_score (0-100), overall_rating, '
                    ' strengths (list of 3), weaknesses (list of 3), '
                    ' missing_keywords (list of 5), '
                    ' improvement_tips (list of 3), summary (2 sentences)'
                )

                raw = ask_ai(prompt).strip()
                if '```' in raw:
                    raw = raw.split('```')[1]
                    if raw.startswith('json'):
                        raw = raw[4:]
                result = json.loads(raw)

                score = result['ats_score']
                if score >= 75:
                    color = 'green'
                elif score >= 50:
                    color = 'orange'
                else:
                    color = 'red'

                st.markdown(
                    "<div style='text-align:center;padding:20px;"
                    "background:#1a1a2e;border-radius:12px;"
                    "border:2px solid " + color + "'>"
                    "<h1 style='color:" + color + ";font-size:64px'>" +
                    str(score) + "</h1>"
                    "<p>ATS Score / 100</p>"
                    "<p>" + result['overall_rating'] + "</p></div>",
                    unsafe_allow_html=True
                )

                st.info(result['summary'])

                c1, c2 = st.columns(2)
                with c1:
                    st.subheader('Strengths')
                    for s in result['strengths']:
                        st.markdown("- " + s)

                    st.error('Weaknesses')
                    for w in result['weaknesses']:
                        st.markdown("- " + w)

                with c2:
                    st.warning('Missing Keywords')
                    for k in result['missing_keywords']:
                        st.write("- " + k)

                    st.info('Improvement Tips')
                    for t in result['improvement_tips']:
                        st.write("- " + t)
