from fastapi import FastAPI, Request, File, UploadFile, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import uvicorn
import logging
import PyPDF2
import io

# Import models
from app.models.summarizer import TextSummarizer
from app.models.quiz_generator import QuizGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="AI Study Buddy", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates and static files
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Initialize ML models
summarizer = TextSummarizer()
quiz_generator = QuizGenerator()

class StudyMaterialResponse(BaseModel):
    summary: str
    quiz_questions: List[dict]

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Render the main page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/upload", response_model=StudyMaterialResponse)
async def upload_notes(file: UploadFile = File(...)):
    """
    Upload PDF and generate study materials based ONLY on the PDF content
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        logger.info(f"Processing PDF: {file.filename}")
        
        # Read PDF content
        content = await file.read()
        text = extract_text_from_pdf(content)
        
        if not text or len(text.strip()) < 50:
            raise HTTPException(status_code=400, detail="PDF contains no readable text")
        
        logger.info(f"Extracted {len(text)} characters from PDF")
        
        # Generate study materials from PDF text ONLY
        summary = summarizer.summarize(text)
        quiz_questions = quiz_generator.generate_quiz(text, num_questions=10)
        
        return StudyMaterialResponse(
            summary=summary,
            quiz_questions=quiz_questions
        )
    
    except Exception as e:
        logger.error(f"Error processing PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def extract_text_from_pdf(pdf_content: bytes) -> str:
    """Extract text from PDF file"""
    text = ""
    pdf_file = io.BytesIO(pdf_content)
    pdf_reader = PyPDF2.PdfReader(pdf_file)
    
    for page_num, page in enumerate(pdf_reader.pages):
        page_text = page.extract_text()
        if page_text:
            text += f"Page {page_num + 1}: {page_text}\n\n"
    
    return text

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)