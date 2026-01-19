#  llm analyzer module
import google.generativeai as genai
from typing import Dict, Optional
import logging
import json
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMAnalyzer:
    def __init__(self, api_key: str, model_name: str = "gemini-3-flash-preview"):
        if not api_key :
            raise ValueError("Valid Gemini API key is required")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        logger.info(f"Initialized LLM Analyzer with model: {model_name}")
    
    def analyze_article(self, article: Dict) -> Dict:
        """
        Analyze a news article for gist, sentiment, and tone.
        
        Args:
            article: Dictionary with 'title' and 'content' keys
            
        Returns:
            Dictionary with analysis results: gist, sentiment, tone, reasoning
            
        Raises:
            ValueError: If article is invalid
            Exception: If LLM call fails
        """
        if not article.get("title") or not article.get("content"):
            raise ValueError("Article must have 'title' and 'content'")
        
        title = article["title"]
        content = article["content"]
        
        # Build prompt for analysis
        prompt = self._build_analysis_prompt(title, content)
        
        try:
            logger.info(f"Analyzing article: '{title[:50]}...'")
            
            # Call Gemini API with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self.model.generate_content(prompt)
                    result = self._parse_response(response.text)
                    
                    logger.info(f"Analysis complete: Sentiment={result['sentiment']}, Tone={result['tone']}")
                    return result
                    
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"Retry {attempt + 1}/{max_retries} after error: {e}")
                        time.sleep(2 ** attempt)  # Exponential backoff
                    else:
                        raise
            
        except Exception as e:
            logger.error(f"Failed to analyze article: {e}")
            raise Exception(f"LLM analysis failed: {e}")
    
    def _build_analysis_prompt(self, title: str, content: str) -> str:
        """
        Build a structured prompt for article analysis.
        
        Args:
            title: Article title
            content: Article content
            
        Returns:
            Formatted prompt string
        """
        prompt = f"""Analyze the following news article and provide:
1. GIST: A concise 1-2 sentence summary
2. SENTIMENT: Classify as positive, negative, or neutral
3. TONE: Identify the tone (e.g., urgent, analytical, satirical, balanced, critical, optimistic)
4. REASONING: Brief explanation for your sentiment and tone choices

Format your response as JSON with these exact keys: gist, sentiment, tone, reasoning

Article Title: {title}

Article Content: {content}

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _parse_response(self, response_text: str) -> Dict:
        """
        Parse LLM response into structured format.
        
        Args:
            response_text: Raw text response from LLM
            
        Returns:
            Dictionary with gist, sentiment, tone, reasoning
            
        Raises:
            ValueError: If response cannot be parsed
        """
        try:
            # Clean the response - remove markdown code blocks if present
            cleaned = response_text.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
            
            # Parse JSON
            result = json.loads(cleaned)
            
            # Validate required fields
            required_fields = ["gist", "sentiment", "tone", "reasoning"]
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")
            
            # Normalize sentiment to lowercase
            result["sentiment"] = result["sentiment"].lower()
            
            # Validate sentiment values
            valid_sentiments = ["positive", "negative", "neutral"]
            if result["sentiment"] not in valid_sentiments:
                logger.warning(f"Invalid sentiment '{result['sentiment']}', defaulting to 'neutral'")
                result["sentiment"] = "neutral"
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response text: {response_text}")
            raise ValueError(f"Invalid JSON response from LLM: {e}")
        except Exception as e:
            logger.error(f"Error parsing response: {e}")
            raise ValueError(f"Failed to parse LLM response: {e}")