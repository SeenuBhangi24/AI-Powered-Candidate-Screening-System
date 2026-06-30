import os
import re
import json
from pypdf import PdfReader
from typing import Dict, Any
from backend.app.utils.logger import logger
from backend.app.ai.models import generate_completion

def extract_text_from_pdf(filepath: str) -> str:
    """
    Extracts raw text from a PDF file using pypdf.
    """
    text = ""
    try:
        reader = PdfReader(filepath)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        logger.error(f"Failed to parse PDF {filepath} using pypdf: {str(e)}")
        raise e
    return text

def extract_text_from_txt(filepath: str) -> str:
    """
    Extracts text from a raw TXT file.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to parse TXT {filepath}: {str(e)}")
        raise e

async def parse_resume_to_candidate_info(filepath: str) -> Dict[str, Any]:
    """
    Reads the resume from the file path, extracts the raw text,
    and calls the Groq API to parse it into structured candidate info.
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.pdf':
        raw_text = extract_text_from_pdf(filepath)
    elif ext == '.txt':
        raw_text = extract_text_from_txt(filepath)
    else:
        raise ValueError("Unsupported file format. Please upload a PDF or TXT file.")

    if not raw_text.strip():
        raise ValueError("Resume file appears to be empty or unreadable.")

    # Call Groq to extract details structured as JSON
    system_prompt = (
        "You are an expert ATS (Applicant Tracking System) parser. "
        "Your task is to analyze the candidate's resume text and return a structured JSON object. "
        "You MUST return ONLY a valid JSON object matching the requested schema. Do not write any explanations."
    )
    
    prompt = f"""
Analyze the following candidate resume text and extract their details.
Return a JSON object with the following schema:
{{
  "name": "Candidate Full Name (default to 'Unknown' if not found)",
  "email": "Email Address (default to 'Unknown' if not found)",
  "phone": "Phone Number (default to 'Unknown' if not found)",
  "skills": ["List of core technical skills, programming languages, and frameworks"],
  "primary_stack": "The primary stack / field, e.g., 'React & Python', 'AI/ML', 'MERN Stack', 'C++ Backend'",
  "experience_level": "One of: 'Entry-level' (0-2 years), 'Mid-level' (2-5 years), 'Senior' (5+ years). Deduce from experience.",
  "domain_exposure": ["Industries or specific domains exposed to, e.g., 'Web Development', 'FinTech', 'Computer Vision', 'Data Science', 'SaaS'"]
}}

Resume text:
{raw_text[:4000]}  # Limit to first 4000 chars to avoid token constraints
"""

    logger.info("Sending resume text to Groq for parsing...")
    try:
        response_str = await generate_completion(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.1,
            json_mode=True
        )
        candidate_info = json.loads(response_str)
        # Ensure lists are list types
        if not isinstance(candidate_info.get("skills"), list):
            candidate_info["skills"] = []
        if not isinstance(candidate_info.get("domain_exposure"), list):
            candidate_info["domain_exposure"] = []
            
        logger.info(f"Successfully parsed resume using pypdf + Groq. Extracted name: {candidate_info.get('name')}")
        return candidate_info
    except Exception as e:
        logger.error(f"Error parsing resume via Groq: {str(e)}")
        # Simple regex-based fallback if LLM fails
        name = "Unknown"
        email = "Unknown"
        phone = "Unknown"
        
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', raw_text)
        if email_match:
            email = email_match.group(0)
            
        phone_match = re.search(r'\+?\d[\d -]{8,12}\d', raw_text)
        if phone_match:
            phone = phone_match.group(0)
            
        return {
            "name": name,
            "email": email,
            "phone": phone,
            "skills": ["Python", "JavaScript"] if "python" in raw_text.lower() else ["Software Engineering"],
            "primary_stack": "Backend Developer" if "backend" in raw_text.lower() else "Software Engineer",
            "experience_level": "Entry-level",
            "domain_exposure": ["Software Engineering"]
        }
