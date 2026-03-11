import random
import re
import logging
import warnings

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)

class QuizGenerator:
    def __init__(self):
        logger.info("Quiz generator initialized")
    
    def generate_quiz(self, text: str, num_questions: int = 10) -> list:
        """Generate 10 quiz questions based ENTIRELY on the PDF content"""
        questions = []
        
        # Clean and split text
        text = self._clean_text(text)
        sentences = self._get_all_sentences(text)
        
        if len(sentences) < 10:
            # If PDF has very little text, use what's available
            return self._generate_from_limited_text(sentences, text)
        
        # Find sentences that contain definitions or key concepts
        candidate_sentences = self._find_definition_sentences(sentences)
        
        if len(candidate_sentences) < num_questions:
            candidate_sentences = sentences[:num_questions * 2]
        
        # Generate questions from actual sentences
        used_sentences = set()
        for sentence in candidate_sentences:
            if len(questions) >= num_questions:
                break
            
            # Skip if sentence too short or already used
            if len(sentence.split()) < 5 or sentence in used_sentences:
                continue
            
            question_data = self._create_question_from_sentence(sentence, sentences)
            if question_data:
                questions.append(question_data)
                used_sentences.add(sentence)
        
        # Shuffle and return
        random.shuffle(questions)
        return questions[:num_questions]
    
    def _clean_text(self, text: str) -> str:
        """Clean the PDF text"""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def _get_all_sentences(self, text: str) -> list:
        """Get all sentences from the PDF"""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip().split()) > 3]
        return sentences
    
    def _find_definition_sentences(self, sentences: list) -> list:
        """Find sentences that look like definitions or key concepts"""
        definition_patterns = [
            r'\b(?:is|are)\s+(?:a|an|the)\s+\w+',
            r'\b(?:refers to|means|defined as|known as|called)\b',
            r'\b(?:consists of|comprises|includes|contains)\b',
            r'\b(?:for example|such as|like|including)\b',
            r'\b(?:important|key|main|primary|significant)\b',
            r'\b(?:because|therefore|thus|hence)\b',
            r'\b[A-Z][a-z]+\b'  # Contains capital words
        ]
        
        scored_sentences = []
        for s in sentences:
            score = 0
            lower_s = s.lower()
            
            # Check each pattern
            for pattern in definition_patterns:
                if re.search(pattern, lower_s):
                    score += 2
            
            # Prefer medium-length sentences
            word_count = len(s.split())
            if 8 <= word_count <= 25:
                score += 3
            
            scored_sentences.append((score, s))
        
        # Sort by score and return
        scored_sentences.sort(reverse=True)
        return [s for score, s in scored_sentences if score > 0]
    
    def _create_question_from_sentence(self, sentence: str, all_sentences: list) -> dict:
        """Create a question directly from a sentence in the PDF"""
        
        # Extract the main subject/topic of the sentence
        subject = self._extract_subject(sentence)
        if not subject:
            return None
        
        # Create question based on sentence structure
        question = self._generate_question_text(sentence, subject)
        
        # The correct answer is the original sentence
        correct_answer = self._format_answer(sentence)
        
        # Get 3 other DISTINCT sentences as distractors
        other_sentences = [s for s in all_sentences if s != sentence and len(s.split()) > 5]
        
        if len(other_sentences) < 3:
            return None
        
        # Select 3 random sentences as distractors
        distractors = random.sample(other_sentences, min(3, len(other_sentences)))
        distractor_texts = [self._format_answer(s) for s in distractors]
        
        # Ensure all options are different
        all_options = [correct_answer] + distractor_texts
        all_options = list(set(all_options))  # Remove duplicates
        
        # If we lost options due to duplicates, add more
        while len(all_options) < 4 and len(other_sentences) > len(distractors):
            more_distractors = [s for s in other_sentences if self._format_answer(s) not in all_options]
            if more_distractors:
                all_options.append(self._format_answer(random.choice(more_distractors)))
        
        # If still not enough, duplicate one (shouldn't happen often)
        while len(all_options) < 4:
            all_options.append(all_options[-1])
        
        random.shuffle(all_options)
        
        return {
            "question": question,
            "options": all_options[:4],  # Ensure exactly 4 options
            "answer": correct_answer
        }
    
    def _extract_subject(self, sentence: str) -> str:
        """Extract the main subject/topic from a sentence"""
        words = sentence.split()
        if not words:
            return None
        
        # Look for the first noun or important term
        for i, w in enumerate(words[:5]):  # Check first few words
            clean_w = re.sub(r'[^\w\s]', '', w)
            
            # Capitalized words are likely important
            if len(clean_w) > 2 and clean_w[0].isupper():
                return clean_w
            
            # Technical terms
            if clean_w.lower() in ['algorithm', 'method', 'process', 'system', 'model', 
                                  'data', 'analysis', 'function', 'technique', 'approach',
                                  'learning', 'network', 'classification', 'regression']:
                return clean_w
        
        # If no good subject found, use the first significant word
        for w in words[:3]:
            clean_w = re.sub(r'[^\w\s]', '', w)
            if len(clean_w) > 3:
                return clean_w
        
        return None
    
    def _generate_question_text(self, sentence: str, subject: str) -> str:
        """Generate question text based on the sentence content"""
        sentence_lower = sentence.lower()
        
        # Check for different sentence patterns
        if re.search(rf'{re.escape(subject.lower())}\s+is\s+a', sentence_lower):
            return f"According to the PDF, what is {subject}?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+refers to', sentence_lower):
            return f"What does {subject} refer to in the document?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+is\s+used (?:for|to)', sentence_lower):
            return f"How is {subject} used according to the PDF?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+is\s+important', sentence_lower):
            return f"Why is {subject} important?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+consists of', sentence_lower):
            return f"What does {subject} consist of?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+includes?', sentence_lower):
            return f"What does {subject} include?"
        
        elif re.search(rf'{re.escape(subject.lower())}\s+is\s+a type of', sentence_lower):
            return f"What type of concept is {subject}?"
        
        else:
            return f"Based on the PDF, what can you learn about {subject}?"
    
    def _format_answer(self, sentence: str) -> str:
        """Format a sentence as an answer option"""
        # Clean up the sentence
        sentence = re.sub(r'\s+', ' ', sentence).strip()
        
        # Truncate if too long
        if len(sentence) > 200:
            return sentence[:200] + "..."
        
        return sentence
    
    def _generate_from_limited_text(self, sentences: list, full_text: str) -> list:
        """Generate questions when PDF has limited text"""
        questions = []
        
        if not sentences:
            return []
        
        # Use available sentences to create questions
        for i, sentence in enumerate(sentences[:10]):
            if len(questions) >= 10:
                break
            
            # Create a question from this sentence
            subject = self._extract_subject(sentence)
            if not subject:
                subject = f"topic {i+1}"
            
            # Get other sentences as options
            other_sentences = [s for s in sentences if s != sentence]
            
            # If we don't have enough sentences, repeat some (but try to avoid)
            while len(other_sentences) < 3:
                other_sentences.extend(sentences[:3])
            
            options = [self._format_answer(sentence)]
            for s in other_sentences[:3]:
                options.append(self._format_answer(s))
            
            random.shuffle(options)
            
            questions.append({
                "question": f"According to the PDF, what is {subject}?",
                "options": options[:4],
                "answer": self._format_answer(sentence)
            })
        
        return questions