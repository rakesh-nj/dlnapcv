"""
Unit Tests for News Analyzer
Tests for news fetcher, analyzer, and validator components.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json

from news_fetcher import NewsFetcher
from llm_analyzer import LLMAnalyzer
from llm_validator import LLMValidator


class TestNewsFetcher:
    """Tests for NewsFetcher class."""
    
    def test_init_valid_api_key(self):
        """Test initialization with valid API key."""
        fetcher = NewsFetcher("test_api_key_123")
        assert fetcher.api_key == "test_api_key_123"
        assert fetcher.base_url == "https://newsapi.org/v2/everything"
    
    def test_init_empty_api_key(self):
        """Test initialization fails with empty API key."""
        with pytest.raises(ValueError, match="Valid NewsAPI API key is required"):
            NewsFetcher("")
    
    def test_init_default_api_key(self):
        """Test initialization fails with default placeholder API key."""
        with pytest.raises(ValueError, match="Valid NewsAPI API key is required"):
            NewsFetcher("your_newsapi_api_key_here")
    
    @patch('news_fetcher.requests.get')
    def test_fetch_articles_success(self, mock_get):
        """Test successful article fetching."""
        # Mock response
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [
                {
                    "title": "Test Article 1",
                    "content": "Test content 1",
                    "source": {"name": "Test Source"},
                    "url": "https://test.com/1",
                    "publishedAt": "2024-01-01"
                },
                {
                    "title": "Test Article 2",
                    "content": "Test content 2",
                    "source": {"name": "Test Source 2"},
                    "url": "https://test.com/2",
                    "publishedAt": "2024-01-02"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        fetcher = NewsFetcher("test_key")
        articles = fetcher.fetch_articles("India politics", max_articles=2)
        
        assert len(articles) == 2
        assert articles[0]["title"] == "Test Article 1"
        assert articles[1]["content"] == "Test content 2"
    
    @patch('news_fetcher.requests.get')
    def test_fetch_articles_filters_invalid(self, mock_get):
        """Test that articles without content are filtered out."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "ok",
            "articles": [
                {
                    "title": "Valid Article",
                    "content": "Valid content",
                    "source": {"name": "Source"},
                    "url": "https://test.com",
                    "publishedAt": "2024-01-01"
                },
                {
                    "title": "Invalid Article",
                    "content": None,  # Missing content
                    "source": {"name": "Source"},
                    "url": "https://test.com/2",
                    "publishedAt": "2024-01-02"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        fetcher = NewsFetcher("test_key")
        articles = fetcher.fetch_articles()
        
        # Should only return valid article
        assert len(articles) == 1
        assert articles[0]["title"] == "Valid Article"
    
    @patch('news_fetcher.requests.get')
    def test_fetch_articles_api_error(self, mock_get):
        """Test handling of API errors."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "status": "error",
            "message": "API key invalid"
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        fetcher = NewsFetcher("test_key")
        
        with pytest.raises(ValueError, match="NewsAPI returned error"):
            fetcher.fetch_articles()


class TestLLMAnalyzer:
    """Tests for LLMAnalyzer class."""
    
    def test_init_valid_api_key(self):
        """Test initialization with valid API key."""
        with patch('llm_analyzer.genai.configure'):
            with patch('llm_analyzer.genai.GenerativeModel'):
                analyzer = LLMAnalyzer("test_gemini_key")
                assert analyzer is not None
    
    def test_init_empty_api_key(self):
        """Test initialization fails with empty API key."""
        with pytest.raises(ValueError, match="Valid Gemini API key is required"):
            LLMAnalyzer("")
    
    def test_analyze_article_missing_fields(self):
        """Test that analysis fails with incomplete article."""
        with patch('llm_analyzer.genai.configure'):
            with patch('llm_analyzer.genai.GenerativeModel'):
                analyzer = LLMAnalyzer("test_key")
                
                # Missing content
                with pytest.raises(ValueError, match="Article must have 'title' and 'content'"):
                    analyzer.analyze_article({"title": "Test"})
                
                # Missing title
                with pytest.raises(ValueError, match="Article must have 'title' and 'content'"):
                    analyzer.analyze_article({"content": "Test content"})
    
    @patch('llm_analyzer.genai.GenerativeModel')
    @patch('llm_analyzer.genai.configure')
    def test_analyze_article_success(self, mock_configure, mock_model_class):
        """Test successful article analysis."""
        # Mock Gemini response
        mock_response = Mock()
        mock_response.text = json.dumps({
            "gist": "Test summary of the article",
            "sentiment": "positive",
            "tone": "analytical",
            "reasoning": "The article uses positive language"
        })
        
        mock_model = Mock()
        mock_model.generate_content.return_value = mock_response
        mock_model_class.return_value = mock_model
        
        analyzer = LLMAnalyzer("test_key")
        
        article = {
            "title": "Test Article",
            "content": "Test content about positive developments"
        }
        
        result = analyzer.analyze_article(article)
        
        assert result["sentiment"] == "positive"
        assert result["tone"] == "analytical"
        assert "gist" in result
        assert "reasoning" in result
    
    def test_parse_response_invalid_sentiment(self):
        """Test that invalid sentiment values are normalized."""
        with patch('llm_analyzer.genai.configure'):
            with patch('llm_analyzer.genai.GenerativeModel'):
                analyzer = LLMAnalyzer("test_key")
                
                # Invalid sentiment should default to neutral
                response_text = json.dumps({
                    "gist": "Test",
                    "sentiment": "somewhat_positive",  # Invalid
                    "tone": "analytical",
                    "reasoning": "Test"
                })
                
                result = analyzer._parse_response(response_text)
                assert result["sentiment"] == "neutral"
    
    def test_parse_response_with_markdown(self):
        """Test parsing JSON wrapped in markdown code blocks."""
        with patch('llm_analyzer.genai.configure'):
            with patch('llm_analyzer.genai.GenerativeModel'):
                analyzer = LLMAnalyzer("test_key")
                
                response_text = """```json
{
    "gist": "Test summary",
    "sentiment": "neutral",
    "tone": "balanced",
    "reasoning": "Test reasoning"
}
```"""
                
                result = analyzer._parse_response(response_text)
                assert result["sentiment"] == "neutral"
                assert result["tone"] == "balanced"


class TestLLMValidator:
    """Tests for LLMValidator class."""
    
    def test_init_valid_api_key(self):
        """Test initialization with valid API key."""
        validator = LLMValidator("test_openrouter_key")
        assert validator.api_key == "test_openrouter_key"
        assert validator.model == "mistralai/mistral-7b-instruct"
    
    def test_init_empty_api_key(self):
        """Test initialization fails with empty API key."""
        with pytest.raises(ValueError, match="Valid OpenRouter API key is required"):
            LLMValidator("")
    
    def test_validate_analysis_missing_article_fields(self):
        """Test validation fails with incomplete article."""
        validator = LLMValidator("test_key")
        
        analysis = {
            "gist": "Test",
            "sentiment": "positive",
            "tone": "analytical"
        }
        
        with pytest.raises(ValueError, match="Article must have 'title' and 'content'"):
            validator.validate_analysis({"title": "Test"}, analysis)
    
    def test_validate_analysis_missing_analysis_fields(self):
        """Test validation fails with incomplete analysis."""
        validator = LLMValidator("test_key")
        
        article = {
            "title": "Test",
            "content": "Test content"
        }
        
        # Missing tone
        with pytest.raises(ValueError, match="Analysis must contain"):
            validator.validate_analysis(article, {"gist": "Test", "sentiment": "positive"})
    
    @patch('llm_validator.requests.post')
    def test_validate_analysis_success(self, mock_post):
        """Test successful validation."""
        # Mock OpenRouter response
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({
                            "is_valid": True,
                            "feedback": "Analysis is accurate",
                            "confidence": "high",
                            "corrections": ""
                        })
                    }
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response
        
        validator = LLMValidator("test_key")
        
        article = {
            "title": "Test Article",
            "content": "Test content"
        }
        
        analysis = {
            "gist": "Test summary",
            "sentiment": "positive",
            "tone": "analytical"
        }
        
        result = validator.validate_analysis(article, analysis)
        
        assert result["is_valid"] is True
        assert result["confidence"] == "high"
        assert "feedback" in result
    
    def test_parse_validation_response_string_boolean(self):
        """Test parsing when is_valid is returned as string."""
        validator = LLMValidator("test_key")
        
        response_text = json.dumps({
            "is_valid": "true",  # String instead of boolean
            "feedback": "Test feedback",
            "confidence": "medium"
        })
        
        result = validator._parse_validation_response(response_text)
        assert result["is_valid"] is True
        assert isinstance(result["is_valid"], bool)


# Run tests with: pytest tests/test_analyzer.py -v