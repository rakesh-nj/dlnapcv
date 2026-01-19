# module for llm validation 
import requests
from typing import Dict
import logging
import json
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMValidator:
    """Validates analysis using OpenRouter API with Mistral model."""
    
    def __init__(self, api_key: str, model: str = "mistralai/mistral-7b-instruct"):
        """
        Initialize LLM Validator.
        
        Args:
            api_key: OpenRouter API key
            model: Model to use for validation
            
        Raises:
            ValueError: If API key is empty
        """
        if not api_key or api_key == "your_openrouter_api_key_here":
            raise ValueError("Valid OpenRouter API key is required")
        
        self.api_key = api_key
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        logger.info(f"Initialized LLM Validator with model: {model}")
    
    def validate_analysis(
        self, 
        article: Dict, 
        analysis: Dict
    ) -> Dict:
        """
        Validate the analysis of an article using a second LLM.
        
        Args:
            article: Dictionary with 'title' and 'content'
            analysis: Dictionary with analysis results from LLM#1
            
        Returns:
            Dictionary with validation results: is_valid, feedback, confidence
            
        Raises:
            ValueError: If inputs are invalid
            Exception: If validation fails
        """
        if not article.get("title") or not article.get("content"):
            raise ValueError("Article must have 'title' and 'content'")
        
        if not all(k in analysis for k in ["gist", "sentiment", "tone"]):
            raise ValueError("Analysis must contain 'gist', 'sentiment', and 'tone'")
        
        prompt = self._build_validation_prompt(article, analysis)
        
        try:
            logger.info(f"Validating analysis for: '{article['title'][:50]}...'")
            
            # Call OpenRouter API with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self._call_openrouter(prompt)
                    result = self._parse_validation_response(response)
                    
                    logger.info(f"Validation complete: Valid={result['is_valid']}")
                    return result
                    
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"Retry {attempt + 1}/{max_retries} after error: {e}")
                        time.sleep(2 ** attempt)
                    else:
                        raise
            
        except Exception as e:
            logger.error(f"Failed to validate analysis: {e}")
            raise Exception(f"Validation failed: {e}")
    
    def _build_validation_prompt(self, article: Dict, analysis: Dict) -> str:
        """
        Build prompt for validation.
        
        Args:
            article: Original article
            analysis: Analysis from LLM#1
            
        Returns:
            Formatted validation prompt
        """
        prompt = f"""You are validating an AI's analysis of a news article. Review the analysis and determine if it's accurate.

Article Title: {article['title']}
Article Content: {article['content'][:500]}...

Analysis to Validate:
- Gist: {analysis['gist']}
- Sentiment: {analysis['sentiment']}
- Tone: {analysis['tone']}
- Reasoning: {analysis.get('reasoning', 'Not provided')}

Validate this analysis by answering:
1. Is the sentiment classification (positive/negative/neutral) correct based on the article?
2. Is the tone identification accurate?
3. Does the gist accurately summarize the article?
4. Are there any errors or misinterpretations?

Respond in JSON format with these keys:
- is_valid: true or false (overall validity)
- feedback: Detailed explanation of your validation
- confidence: high, medium, or low
- corrections: Any suggested corrections (or empty string if none)

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _call_openrouter(self, prompt: str) -> str:
        """
        Call OpenRouter API.
        
        Args:
            prompt: Validation prompt
            
        Returns:
            Response text from API
            
        Raises:
            requests.RequestException: If API call fails
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            
            if "choices" not in data or len(data["choices"]) == 0:
                raise ValueError("Invalid response format from OpenRouter")
            
            return data["choices"][0]["message"]["content"]
            
        except requests.Timeout:
            raise requests.RequestException("OpenRouter API request timed out")
        except requests.RequestException as e:
            raise requests.RequestException(f"OpenRouter API call failed: {e}")
    
    def _parse_validation_response(self, response_text: str) -> Dict:
        """
        Parse validation response.
        
        Args:
            response_text: Raw response from validator LLM
            
        Returns:
            Dictionary with validation results
            
        Raises:
            ValueError: If response cannot be parsed
        """
        try:
            # Clean response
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
            required_fields = ["is_valid", "feedback", "confidence"]
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")
            
            # Ensure is_valid is boolean
            if isinstance(result["is_valid"], str):
                result["is_valid"] = result["is_valid"].lower() == "true"
            
            # Add corrections field if missing
            if "corrections" not in result:
                result["corrections"] = ""
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse validation JSON: {e}")
            logger.error(f"Response: {response_text}")
            raise ValueError(f"Invalid JSON from validator: {e}")
        except Exception as e:
            logger.error(f"Error parsing validation response: {e}")
            raise ValueError(f"Failed to parse validation response: {e}")