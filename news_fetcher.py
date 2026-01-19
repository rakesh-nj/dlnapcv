#  module for fetching news articles from NewsAPI
import requests
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NewsFetcher:
    def __init__(self, api_key: str):
        if not api_key or api_key == "your_newsapi_api_key_here":
            raise ValueError("Valid NewsAPI API key is required")
        
        self.api_key = api_key
        self.base_url = "https://newsapi.org/v2/everything"
    
    def fetch_articles(
        self, 
        query: str = "India politics", 
        max_articles: int = 15,
        language: str = "en"
    ) -> List[Dict]:
        """
        Fetch news articles from NewsAPI.
        
        Args:
            query: Search query for news articles
            max_articles: Maximum number of articles to fetch
            language: Language code (default: en)
            
        Returns:
            List of article dictionaries with keys: title, content, source, url, publishedAt
            
        Raises:
            requests.RequestException: If API request fails
            ValueError: If response is invalid
        """
        try:
            params = {
                "q": query,
                "language": language,
                "pageSize": max_articles,
                "apiKey": self.api_key,
                "sortBy": "publishedAt"
            }
            
            logger.info(f"Fetching articles with query: '{query}'")
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("status") != "ok":
                raise ValueError(f"NewsAPI returned error: {data.get('message', 'Unknown error')}")
            
            articles = data.get("articles", [])
            
            # Filter out articles with missing content
            valid_articles = []
            for article in articles:
                if article.get("content") and article.get("title"):
                    valid_articles.append({
                        "title": article["title"],
                        "content": article["content"],
                        "source": article.get("source", {}).get("name", "Unknown"),
                        "url": article.get("url", ""),
                        "publishedAt": article.get("publishedAt", "")
                    })
            
            logger.info(f"Successfully fetched {len(valid_articles)} valid articles")
            return valid_articles
            
        except requests.Timeout:
            logger.error("Request timed out")
            raise requests.RequestException("NewsAPI request timed out")
        except requests.RequestException as e:
            logger.error(f"Failed to fetch articles: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise ValueError(f"Failed to process NewsAPI response: {e}")