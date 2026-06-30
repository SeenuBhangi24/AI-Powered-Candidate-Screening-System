import os
import json
import uuid
import datetime
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from fastapi.responses import FileResponse, StreamingResponse
from typing import Dict, Any, List
from io import BytesIO

from backend.app.config import settings
from backend.app.utils.logger import logger
from backend.app.database import get_db
from backend.app.models.schemas import (
    CandidateCreate,
    StartSessionRequest,
    SubmitAnswerRequest,
    AnswerSubmissionResponse,
    QuestionResponse,
    QuestionMetadata,
    AnswerFeedback,
    InterviewSummary,
    SkillRating,
    TopicCoverage
)
from backend.app.utils.resume import parse_resume_to_candidate_info
from backend.app.ai.rag import retrieve_context
from backend.app.ai.models import generate_completion

router = APIRouter(prefix="/api")

@router.post("/resume/upload")
async def upload_resume(file: UploadFile = File(...)):
    """
    Uploads a resume PDF or TXT file, parses it, and returns the candidate details.
    """
    logger.info(f"Received resume upload request: {file.filename}")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.pdf', '.txt']:
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported.")

    os.makedirs(settings.upload_folder, exist_ok=True)
    file_id = str(uuid.uuid4())
    save_path = os.path.join(settings.upload_folder, f"{file_id}{ext}")

    try:
        with open(save_path, "wb") as f:
            content = await file.read()
            f.write(content)
        logger.info(f"Saved resume to {save_path}")

        # Parse the resume
        candidate_info = await parse_resume_to_candidate_info(save_path)
        candidate_info["resume_path"] = save_path
        
        return {"file_id": file_id, "candidate_info": candidate_info}
    except Exception as e:
        logger.error(f"Error processing resume upload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process resume: {str(e)}")

@router.post("/candidate")
async def create_candidate(payload: CandidateCreate, db=Depends(get_db)):
    """
    Registers candidate details in database.
    """
    logger.info(f"Registering candidate: {payload.name}")
    candidate_id = str(uuid.uuid4())
    candidate_data = payload.dict()
    candidate_data["_id"] = candidate_id
    candidate_data["created_at"] = datetime.datetime.utcnow().isoformat()
    
    await db["candidates"].insert_one(candidate_data)
    logger.info(f"Registered candidate profile with ID {candidate_id}")
    return {"candidate_id": candidate_id}

@router.post("/interview/start")
async def start_interview(payload: StartSessionRequest, db=Depends(get_db)):
    """
    Initializes a new interview session for a candidate and target role.
    Generates the first question.
    """
    candidate_id = payload.candidate_id
    role = payload.target_role
    logger.info(f"Starting interview session for candidate {candidate_id}, role: {role}")

    # Fetch candidate
    candidate = await db["candidates"].find_one({"_id": candidate_id})
    if not candidate:
        # Check fallback in case candidate_id was created but not stored (e.g. if started without parsing)
        raise HTTPException(status_code=404, detail="Candidate not found.")

    session_id = str(uuid.uuid4())
    
    # Construct a search query based on candidate's skills and the target role
    skills_query = ", ".join(candidate["skills"][:4])
    retrieval_query = f"Core fundamentals of {role} and topics relating to {skills_query}"
    
    # Retrieve relevant context from RAG vector database
    retrieved_contexts = retrieve_context(role, retrieval_query, k=settings.retrieval_k)
    if not retrieved_contexts:
        # Create a basic fallback context if vector store search returns nothing
        retrieved_contexts = [{
            "content": f"Concepts in {role} covering software engineering foundations.",
            "book_name": "Standard Core Syllabus",
            "chapter": "Chapter 1: Foundations",
            "page_number": 1,
            "similarity_score": 0.5
        }]

    # Generate first question using the retrieved context
    context_str = "\n---\n".join([c["content"] for c in retrieved_contexts])
    
    system_prompt = (
        "You are an elite technical interviewer. Generate a technical question for a candidate. "
        "You MUST base the question directly on the provided Reference Context. "
        "Start with an easier conceptual question. The question must test the candidate's understanding "
        "of concepts mentioned in the context and match their background. "
        "Do not use templates or say greetings. Ask the question directly."
    )
    
    prompt = f"""
Candidate Name: {candidate['name']}
Selected Role: {role}
Skills: {', '.join(candidate['skills'])}
Experience Level: {candidate['experience_level']}

Reference Context from Textbook:
{context_str}

Please generate the first question. Also, return a JSON string with keys 'question' and 'topic' and 'expected_concepts'.
Output MUST be a JSON object:
{{
  "question": "The generated question",
  "topic": "The main topic being tested",
  "expected_concepts": ["concept1", "concept2"]
}}
"""
    try:
        completion = await generate_completion(prompt, system_prompt, temperature=0.6, json_mode=True)
        q_data = json.loads(completion)
    except Exception as e:
        logger.error(f"Error generating question: {e}")
        q_data = {
            "question": f"Can you explain the basic principles and objectives of a {role} role?",
            "topic": "Introductory",
            "expected_concepts": ["Role Responsibilities", "Core Skills"]
        }

    # Record first question metadata
    first_context = retrieved_contexts[0]
    first_question = {
        "question_id": str(uuid.uuid4()),
        "content": q_data["question"],
        "metadata": {
            "topic": q_data["topic"],
            "difficulty_level": "Easy",
            "expected_concepts": q_data["expected_concepts"],
            "retrieved_source_chunk": first_context["content"],
            "similarity_score": first_context["similarity_score"],
            "reference_book": first_context["book_name"],
            "chapter": first_context["chapter"],
            "page_number": first_context["page_number"]
        }
    }

    # Create interview session record
    session_data = {
        "_id": session_id,
        "candidate_id": candidate_id,
        "target_role": role,
        "current_question_index": 0,
        "questions": [first_question],
        "answers": [],
        "retrieved_contexts": retrieved_contexts,
        "status": "ongoing",
        "created_at": datetime.datetime.utcnow().isoformat()
    }
    
    await db["sessions"].insert_one(session_data)
    logger.info(f"Interview session {session_id} successfully created.")

    return {
        "session_id": session_id,
        "first_question": {
            "question_id": first_question["question_id"],
            "content": first_question["content"],
            "metadata": first_question["metadata"],
            "question_index": 1,
            "total_questions": settings.max_questions
        }
    }

@router.get("/interview/session/{session_id}")
async def get_session(session_id: str, db=Depends(get_db)):
    """
    Retrieves the current state of an ongoing or completed session.
    """
    logger.info(f"Retrieving state for session {session_id}")
    session = await db["sessions"].find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    current_idx = session["current_question_index"]
    is_completed = session["status"] == "completed"
    
    current_question = None
    if not is_completed and current_idx < len(session["questions"]):
        q = session["questions"][current_idx]
        current_question = {
            "question_id": q["question_id"],
            "content": q["content"],
            "metadata": q["metadata"],
            "question_index": current_idx + 1,
            "total_questions": settings.max_questions
        }
        
    return {
        "session_id": session_id,
        "target_role": session["target_role"],
        "status": session["status"],
        "question_index": current_idx + 1,
        "total_questions": settings.max_questions,
        "current_question": current_question,
        "is_completed": is_completed
    }

@router.post("/interview/answer")
async def submit_answer(payload: SubmitAnswerRequest, db=Depends(get_db)):
    """
    Submits a candidate's answer, evaluates it using Groq, and returns
    feedback plus the next question (or triggers completion).
    """
    session_id = payload.session_id
    candidate_answer = payload.answer
    logger.info(f"Submitting answer for session {session_id}")

    session = await db["sessions"].find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    if session["status"] == "completed":
         raise HTTPException(status_code=400, detail="Interview already completed.")

    current_idx = session["current_question_index"]
    current_q = session["questions"][current_idx]
    
    # 1. Evaluate the answer
    system_prompt = (
        "You are an expert technical evaluator. Review the candidate's answer against the interview question and expected concepts. "
        "Provide a score out of 10, brief feedback, and identify which concepts were covered and which were missing. "
        "Output MUST be a JSON object matching this schema:\n"
        "{\n"
        "  \"score\": 8, // int from 1 to 10\n"
        "  \"feedback\": \"Your response is correct but missing detail on ...\",\n"
        "  \"concepts_covered\": [\"conceptA\"],\n"
        "  \"missing_concepts\": [\"conceptB\"]\n"
        "}"
    )

    prompt = f"""
Question: {current_q['content']}
Expected Concepts: {', '.join(current_q['metadata']['expected_concepts'])}
Retrieved Textbook Source Context: {current_q['metadata']['retrieved_source_chunk']}
Candidate Answer: {candidate_answer}

Evaluate the response objectively.
"""
    try:
        eval_str = await generate_completion(prompt, system_prompt, temperature=0.2, json_mode=True)
        feedback_data = json.loads(eval_str)
    except Exception as e:
        logger.error(f"Error evaluating answer: {e}")
        feedback_data = {
            "score": 5,
            "feedback": "Answer recorded. Evaluation fallback applied.",
            "concepts_covered": [],
            "missing_concepts": current_q['metadata']['expected_concepts']
        }

    # Store candidate's answer and feedback
    answer_record = {
        "question_id": current_q["question_id"],
        "answer": candidate_answer,
        "feedback": feedback_data,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }
    
    # 2. Prepare next question if we haven't hit max questions
    next_question_response = None
    is_completed = False
    new_idx = current_idx + 1

    if new_idx < settings.max_questions:
        # Dynamic adaptation: formulate next question query
        # Let's adjust topic based on previous score
        difficulty = "Medium" if feedback_data["score"] >= 7 else "Easy"
        if feedback_data["score"] >= 9 and current_idx >= 2:
            difficulty = "Hard"

        # Generate a query for retrieval
        role = session["target_role"]
        # retrieve from RAG using previous feedback to see what needs coverage
        missing_str = ", ".join(feedback_data["missing_concepts"]) if feedback_data["missing_concepts"] else ""
        retrieval_query = f"Concepts on {current_q['metadata']['topic']}. Focus on: {missing_str}" if missing_str else f"Advanced concepts in {role}"
        
        retrieved_contexts = retrieve_context(role, retrieval_query, k=settings.retrieval_k)
        if not retrieved_contexts:
             retrieved_contexts = session["retrieved_contexts"] # fallback to starting chunks
             
        context_str = "\n---\n".join([c["content"] for c in retrieved_contexts])
        
        system_prompt = (
            "You are an elite technical interviewer. Generate the next technical question for a candidate. "
            "You MUST base the question directly on the provided Reference Context. "
            "Formulate the question to match the difficulty requested. Do not say greetings. Ask the question directly."
        )
        
        prompt = f"""
Selected Role: {role}
Difficulty requested: {difficulty}
Current Question: {current_q['content']}
Candidate's Previous Answer score: {feedback_data['score']}/10
Missing concepts: {missing_str}

Reference Context from Textbook:
{context_str}

Please generate the next question. Return a JSON string with keys 'question' and 'topic' and 'expected_concepts'.
Output MUST be a JSON object:
{{
  "question": "The generated question",
  "topic": "The main topic being tested",
  "expected_concepts": ["concept1", "concept2"]
}}
"""
        try:
            completion = await generate_completion(prompt, system_prompt, temperature=0.6, json_mode=True)
            q_data = json.loads(completion)
        except Exception as e:
            logger.error(f"Error generating next question: {e}")
            q_data = {
                "question": f"Could you dive deeper into another aspect of {role} engineering?",
                "topic": "General Technical",
                "expected_concepts": ["Applied Engineering"]
            }

        first_context = retrieved_contexts[0] if retrieved_contexts else session["retrieved_contexts"][0]
        next_question = {
            "question_id": str(uuid.uuid4()),
            "content": q_data["question"],
            "metadata": {
                "topic": q_data["topic"],
                "difficulty_level": difficulty,
                "expected_concepts": q_data["expected_concepts"],
                "retrieved_source_chunk": first_context["content"],
                "similarity_score": first_context.get("similarity_score", 0.6),
                "reference_book": first_context.get("book_name", "Textbook"),
                "chapter": first_context.get("chapter", "Chapter"),
                "page_number": first_context.get("page_number", 1)
            }
        }

        # Update session document by appending the next question
        await db["sessions"].update_one(
            {"_id": session_id},
            {
                "$set": {"current_question_index": new_idx},
                "$push": {
                    "answers": answer_record,
                    "questions": next_question
                }
            }
        )

        next_question_response = {
            "question_id": next_question["question_id"],
            "content": next_question["content"],
            "metadata": next_question["metadata"],
            "question_index": new_idx + 1,
            "total_questions": settings.max_questions
        }
    else:
        # Interview completed
        is_completed = True
        await db["sessions"].update_one(
            {"_id": session_id},
            {
                "$set": {"status": "completed"},
                "$push": {"answers": answer_record}
            }
        )
        logger.info(f"Session {session_id} marked as completed.")

    return {
        "feedback": feedback_data,
        "next_question": next_question_response,
        "is_completed": is_completed
    }

@router.get("/interview/summary/{session_id}")
async def get_interview_summary(session_id: str, db=Depends(get_db)):
    """
    Compiles candidate answers, scores, covers, and triggers Groq to generate a final summary report.
    """
    logger.info(f"Compiling summary for session {session_id}")
    
    # Check if a report already exists to avoid re-running Groq API (saving tokens and time)
    existing_report = await db["reports"].find_one({"session_id": session_id})
    if existing_report:
        logger.info("Found existing report in database, returning it directly.")
        return existing_report["summary"]

    session = await db["sessions"].find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers have been submitted for this session.")

    # Fetch candidate info
    candidate = await db["candidates"].find_one({"_id": session["candidate_id"]})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate details not found.")

    # Build evaluation prompt
    transcript_lines = []
    total_score = 0
    topic_map = {}
    
    for i, ans in enumerate(session["answers"]):
        q = session["questions"][i]
        score = ans["feedback"]["score"]
        total_score += score
        transcript_lines.append(
            f"Q{i+1}: {q['content']}\n"
            f"A{i+1}: {ans['answer']}\n"
            f"Score: {score}/10. Feedback: {ans['feedback']['feedback']}\n"
            f"Covered: {', '.join(ans['feedback']['concepts_covered'])}. Missing: {', '.join(ans['feedback']['missing_concepts'])}\n"
        )
        topic = q["metadata"]["topic"]
        if topic not in topic_map:
            topic_map[topic] = {"scores": [], "covered": True}
        topic_map[topic]["scores"].append(score)
        if ans["feedback"]["missing_concepts"]:
            topic_map[topic]["covered"] = False

    avg_score = int((total_score / len(session["answers"])) * 10)
    
    # Compile a timelines record
    timeline = []
    start_time = datetime.datetime.fromisoformat(session["created_at"])
    for idx, ans in enumerate(session["answers"]):
        ans_time = datetime.datetime.fromisoformat(ans["timestamp"])
        time_diff = int((ans_time - start_time).total_seconds())
        timeline.append({
            "event": f"Question {idx+1} Answered",
            "time_elapsed_sec": time_diff,
            "score": ans["feedback"]["score"]
        })

    system_prompt = (
        "You are an expert technical recruiter and architect. Review the technical interview transcript and output a structured assessment. "
        "You MUST output a valid JSON object matching the requested schema. Do not write any explanations or Markdown wrapper blocks."
    )

    prompt = f"""
Candidate: {candidate['name']}
Target Role: {session['target_role']}
Candidate Stack: {candidate['primary_stack']}
Average Score: {avg_score}/100

Interview Transcript:
{chr(10).join(transcript_lines)}

Based on the transcript, compile the final summary assessment.
Output MUST be a JSON object with this schema:
{{
  "overall_score": {avg_score},
  "readiness_level": "Ready | Needs Improvement | Not Ready",
  "strengths": ["list of 3 major technical strengths demonstrated"],
  "weaknesses": ["list of 2-3 specific technical gaps identified"],
  "confidence_level": 85, // estimate candidate's confidence level as percentage (50-100) based on answer depth
  "skills_analysis": [
     {{ "skill": "Skill Name (e.g. System Design)", "rating": 80 }}
  ],
  "learning_recommendations": ["list of 3 specific textbooks, chapters, or concepts to read based on missing items"]
}}
"""
    try:
        summary_str = await generate_completion(prompt, system_prompt, temperature=0.3, json_mode=True)
        summary_data = json.loads(summary_str)
    except Exception as e:
        logger.error(f"Error compiling interview summary: {e}")
        # Fallback summary
        summary_data = {
            "overall_score": avg_score,
            "readiness_level": "Needs Improvement" if avg_score >= 50 else "Not Ready",
            "strengths": ["Capable of answering core conceptual questions."],
            "weaknesses": ["Needs more depth in specialized topic coverage."],
            "confidence_level": 70,
            "skills_analysis": [{"skill": "Core Concepts", "rating": avg_score}],
            "learning_recommendations": ["Revise standard handbook chapters for " + session["target_role"]]
        }

    # Complete topic coverage schema
    topic_coverage = []
    for topic, info in topic_map.items():
        topic_coverage.append({
            "topic": topic,
            "covered": info["covered"]
        })
    summary_data["topic_coverage"] = topic_coverage
    summary_data["timeline"] = timeline

    # Save report
    report_record = {
        "session_id": session_id,
        "candidate": candidate,
        "target_role": session["target_role"],
        "summary": summary_data,
        "transcript": [{
            "question": q["content"],
            "answer": ans["answer"],
            "score": ans["feedback"]["score"],
            "feedback": ans["feedback"]["feedback"],
            "metadata": q["metadata"]
        } for q, ans in zip(session["questions"], session["answers"])],
        "created_at": datetime.datetime.utcnow().isoformat()
    }
    
    await db["reports"].insert_one(report_record)
    logger.info(f"Saved evaluation report to database for session {session_id}")
    return summary_data

@router.get("/interview/report/download/{session_id}")
async def download_pdf_report(session_id: str, db=Depends(get_db)):
    """
    Generates a professional PDF report using ReportLab and sends it as a download.
    """
    logger.info(f"Generating PDF report for session {session_id}")
    
    report = await db["reports"].find_one({"session_id": session_id})
    if not report:
        # Try compiling summary first
        try:
            await get_interview_summary(session_id, db)
            report = await db["reports"].find_one({"session_id": session_id})
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Report details not found and could not be compiled: {e}")

    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            textColor=colors.HexColor('#0F172A'),
            spaceAfter=15
        )
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=16,
            textColor=colors.HexColor('#1E293B'),
            spaceAfter=10
        )
        h3_style = ParagraphStyle(
            'SectionH3',
            parent=styles['Heading3'],
            fontName='Helvetica-Bold',
            fontSize=12,
            textColor=colors.HexColor('#334155'),
            spaceAfter=5
        )
        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=colors.HexColor('#475569'),
            leading=14,
            spaceAfter=8
        )
        bold_body = ParagraphStyle(
            'ReportBodyBold',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        story = []

        # Header Title
        story.append(Paragraph("AI Candidate Screening Report", title_style))
        story.append(Paragraph(f"Compiled on: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}", body_style))
        story.append(Spacer(1, 15))

        # Candidate Details Table
        cand = report["candidate"]
        summary = report["summary"]
        
        cand_data = [
            [Paragraph("Candidate Name:", bold_body), Paragraph(cand["name"], body_style),
             Paragraph("Target Role:", bold_body), Paragraph(report["target_role"], body_style)],
            [Paragraph("Email:", bold_body), Paragraph(cand["email"], body_style),
             Paragraph("Experience Level:", bold_body), Paragraph(cand["experience_level"], body_style)],
            [Paragraph("Phone:", bold_body), Paragraph(cand["phone"], body_style),
             Paragraph("Overall Score:", bold_body), Paragraph(f"{summary['overall_score']}/100 ({summary['readiness_level']})", bold_body)]
        ]
        
        t_cand = Table(cand_data, colWidths=[1.5*inch, 2*inch, 1.5*inch, 2*inch])
        t_cand.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(t_cand)
        story.append(Spacer(1, 20))

        # Strengths & Weaknesses
        story.append(Paragraph("Executive Summary & Core Analysis", subtitle_style))
        story.append(Spacer(1, 5))
        
        story.append(Paragraph("Key Strengths", h3_style))
        for strength in summary["strengths"]:
            story.append(Paragraph(f"• {strength}", body_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Areas for Improvement / Gaps", h3_style))
        for weakness in summary["weaknesses"]:
            story.append(Paragraph(f"• {weakness}", body_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Learning & Study Recommendations", h3_style))
        for rec in summary["learning_recommendations"]:
            story.append(Paragraph(f"• {rec}", body_style))
        story.append(Spacer(1, 20))

        # Skill breakdown table
        story.append(Paragraph("Skill-wise Competency Breakdown", h3_style))
        skill_headers = [Paragraph("Skill/Topic", bold_body), Paragraph("Rating", bold_body)]
        skill_rows = [skill_headers]
        for skill_rating in summary["skills_analysis"]:
            skill_rows.append([
                Paragraph(skill_rating["skill"], body_style),
                Paragraph(f"{skill_rating['rating']}%", body_style)
            ])
            
        t_skills = Table(skill_rows, colWidths=[4*inch, 2.5*inch])
        t_skills.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#E2E8F0')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(t_skills)
        
        story.append(PageBreak()) # Move transcript to page 2

        # Interview Transcript Section
        story.append(Paragraph("Interview Transcript & Q&A Traceability", subtitle_style))
        story.append(Spacer(1, 10))

        for idx, item in enumerate(report["transcript"]):
            story.append(Paragraph(f"Question {idx+1} (Score: {item['score']}/10)", h3_style))
            story.append(Paragraph(f"<b>Q:</b> {item['question']}", body_style))
            story.append(Paragraph(f"<b>A:</b> {item['answer']}", body_style))
            story.append(Paragraph(f"<i>Feedback:</i> {item['feedback']}", body_style))
            
            # Traceability footer
            meta = item["metadata"]
            meta_str = (
                f"<b>Traceability Source:</b> {meta.get('reference_book', 'N/A')} "
                f"| Chapter: {meta.get('chapter', 'N/A')} "
                f"| Page: {meta.get('page_number', 'N/A')} "
                f"| Relevance Score: {int(meta.get('similarity_score', 0) * 100)}%"
            )
            story.append(Paragraph(meta_str, ParagraphStyle('MetaFoot', parent=body_style, fontSize=8, textColor=colors.HexColor('#64748B'))))
            story.append(Spacer(1, 10))
            story.append(Table([[colors.HexColor('#CBD5E1')]], colWidths=[6.5*inch], rowHeights=[1])) # horizontal line
            story.append(Spacer(1, 10))

        doc.build(story)
        buffer.seek(0)
        
        filename = f"Screening_Report_{cand['name'].replace(' ', '_')}_{session_id[:8]}.pdf"
        
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"Error compiling PDF file download: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF download: {e}")
