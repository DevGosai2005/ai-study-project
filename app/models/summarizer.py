import logging
import warnings
import re

# Suppress warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

# Try to import transformers
try:
    from transformers import pipeline
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

class TextSummarizer:
    def __init__(self):
        self.summarizer = None
        if TRANSFORMERS_AVAILABLE:
            try:
                self.summarizer = pipeline("summarization", model="facebook/bart-large-cnn", device=-1)
                logger.info("Summarization model loaded")
            except:
                try:
                    self.summarizer = pipeline("summarization", model="t5-small", device=-1)
                    logger.info("T5-small model loaded")
                except:
                    logger.warning("No summarization model available")
    
    def summarize(self, text: str, max_length: int = 500, min_length: int = 200) -> str:
        """Generate summary based ONLY on the PDF text provided"""
        try:
            # Clean the text
            text = self._clean_text(text)
            
            if not text or len(text.split()) < 50:
                return "The PDF content is too short to generate a meaningful summary."
            
            # If transformer is available, use it
            if self.summarizer is not None:
                # Truncate if too long
                words = text.split()
                if len(words) > 1024:
                    text = ' '.join(words[:1024])
                
                # Generate summary
                summary = self.summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
                summary_text = summary[0]['summary_text']
                
                # Format based on actual content
                return self._format_summary(summary_text, text)
            else:
                # Extract key sentences from the text
                return self._extractive_summary(text)
                
        except Exception as e:
            logger.error(f"Summarization error: {e}")
            return self._extractive_summary(text)
    
    def _clean_text(self, text: str) -> str:
        """Clean the extracted PDF text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep sentences
        text = re.sub(r'[^\w\s\.\,\-\:\;\(\)]', '', text)
        return text.strip()
    
    def _format_summary(self, summary: str, original_text: str) -> str:
        """Format the summary with sections"""
        sentences = summary.split('. ')
        
        if len(sentences) <= 3:
            return f"**📌 Summary of Your PDF**\n\n{summary}"
        
        # Create sections
        section_size = len(sentences) // 3
        part1 = '. '.join(sentences[:section_size])
        part2 = '. '.join(sentences[section_size:section_size*2])
        part3 = '. '.join(sentences[section_size*2:])
        
        return f"**📌 Key Points from Your PDF**\n{part1}.\n\n**🔍 Main Concepts**\n{part2}.\n\n**💡 Important Details**\n{part3}."
    
    def _extractive_summary(self, text: str, num_sentences: int = 8) -> str:
        """Extract key sentences directly from the PDF text"""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip().split()) > 5]
        
        if len(sentences) <= num_sentences:
            return f"**📌 PDF Content Summary**\n\n{text}"
        
        # Score sentences
        scored = []
        important_words = ['important', 'key', 'main', 'significant', 'conclusion', 'result', 'finding']
        
        for i, s in enumerate(sentences):
            score = 0
            if i < 3: score += 3
            if i >= len(sentences) - 2: score += 2
            for word in important_words:
                if word in s.lower():
                    score += 1
            scored.append((score, s))
        
        scored.sort(reverse=True)
        selected = [s for score, s in scored[:num_sentences]]
        selected.sort(key=lambda x: sentences.index(x))
        
        summary = '. '.join(selected) + '.'
        return f"**📌 Summary Based on Your PDF**\n\n{summary}"