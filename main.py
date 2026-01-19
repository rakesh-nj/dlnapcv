"""
Main Entry Point
Orchestrates the news analysis pipeline: fetch → analyze → validate → save
"""
import os
import json
from datetime import datetime
from dotenv import load_dotenv
import logging
from typing import List, Dict

from news_fetcher import NewsFetcher
from llm_analyzer import LLMAnalyzer
from llm_validator import LLMValidator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class NewsAnalysisPipeline:
    """Main pipeline for news analysis with dual LLM validation."""
    
    def __init__(self):
        """Initialize pipeline with API keys from environment."""
        load_dotenv()
        
        # Load API keys
        self.newsapi_key = os.getenv("NEWSAPI_API_KEY")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        
        # Validate API keys
        if not all([self.newsapi_key, self.gemini_key, self.openrouter_key]):
            raise ValueError("Missing required API keys in .env file")
        
        # Initialize components
        self.news_fetcher = NewsFetcher(self.newsapi_key)
        self.analyzer = LLMAnalyzer(self.gemini_key)
        self.validator = LLMValidator(self.openrouter_key)
        
        # Create output directory
        os.makedirs("output", exist_ok=True)
        
        logger.info("Pipeline initialized successfully")
    
    def run(self, query: str = "India politics", max_articles: int = 12) -> Dict:
        """
        Run the complete analysis pipeline.
        
        Args:
            query: Search query for news articles
            max_articles: Maximum number of articles to process
            
        Returns:
            Dictionary with pipeline results and statistics
        """
        logger.info("=" * 60)
        logger.info("Starting News Analysis Pipeline")
        logger.info("=" * 60)
        
        # 1. fetch articles
        logger.info(f"\n[Step 1/4] Fetching articles with query: '{query}'")
        articles = self.news_fetcher.fetch_articles(query, max_articles)
        logger.info(f" Fetched {len(articles)} articles")
        
        # 2. sSave raw articles
        self._save_json(articles, "output/raw_articles.json")
        
        # Step 2: Analyze each article
        logger.info(f"\n[Step 2/4] Analyzing articles with Gemini...")
        analysis_results = []
        
        for i, article in enumerate(articles, 1):
            logger.info(f"\nProcessing article {i}/{len(articles)}")
            try:
                analysis = self.analyzer.analyze_article(article)
                
                result = {
                    "article": article,
                    "analysis": analysis,
                    "validation": None
                }
                analysis_results.append(result)
                
            except Exception as e:
                logger.error(f"Failed to analyze article {i}: {e}")
                continue
        
        logger.info(f" Analyzed {len(analysis_results)} articles")
        
        # 3. validate analyses
        logger.info(f"\n[Step 3/4] Validating analyses with OpenRouter/Mistral...")
        
        for i, result in enumerate(analysis_results, 1):
            logger.info(f"\nValidating article {i}/{len(analysis_results)}")
            try:
                validation = self.validator.validate_analysis(
                    result["article"],
                    result["analysis"]
                )
                result["validation"] = validation
                
            except Exception as e:
                logger.error(f"Failed to validate article {i}: {e}")
                result["validation"] = {
                    "is_valid": None,
                    "feedback": f"Validation failed: {e}",
                    "confidence": "low"
                }
        
        logger.info(f" Validated {len(analysis_results)} analyses")
        
        # Save analysis results
        self._save_json(analysis_results, "output/analysis_results.json")
        
        # Step 4: Generate report
        logger.info(f"\n[Step 4/4] Generating final report...")
        stats = self._generate_report(analysis_results)
        
        logger.info("\n" + "=" * 60)
        logger.info("Pipeline completed successfully!")
        logger.info("=" * 60)
        logger.info(f"\nFiles created:")
        logger.info(f"  - output/raw_articles.json")
        logger.info(f"  - output/analysis_results.json")
        logger.info(f"  - output/final_report.md")
        logger.info(f"\nSummary:")
        logger.info(f"  - Total articles: {stats['total_articles']}")
        logger.info(f"  - Positive: {stats['sentiment_counts']['positive']}")
        logger.info(f"  - Negative: {stats['sentiment_counts']['negative']}")
        logger.info(f"  - Neutral: {stats['sentiment_counts']['neutral']}")
        
        return stats
    
    def _save_json(self, data: any, filepath: str):
        """Save data as JSON file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved: {filepath}")
    
    def _generate_report(self, results: List[Dict]) -> Dict:
        """
        Generate human-readable markdown report.
        
        Args:
            results: List of analysis results
            
        Returns:
            Statistics dictionary
        """
        # Calculate statistics
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        tone_counts = {}
        
        for result in results:
            sentiment = result["analysis"]["sentiment"]
            tone = result["analysis"]["tone"]
            
            if sentiment in sentiment_counts:
                sentiment_counts[sentiment] += 1
            
            tone_counts[tone] = tone_counts.get(tone, 0) + 1
        
        # Generate markdown report
        report_lines = []
        report_lines.append("# News Analysis Report")
        report_lines.append("")
        report_lines.append(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"**Articles Analyzed:** {len(results)}")
        report_lines.append(f"**Source:** NewsAPI")
        report_lines.append("")
        report_lines.append("## Summary")
        report_lines.append("")
        report_lines.append(f"- **Positive:** {sentiment_counts['positive']} articles")
        report_lines.append(f"- **Negative:** {sentiment_counts['negative']} articles")
        report_lines.append(f"- **Neutral:** {sentiment_counts['neutral']} articles")
        report_lines.append("")
        report_lines.append("### Tone Distribution")
        for tone, count in sorted(tone_counts.items(), key=lambda x: x[1], reverse=True):
            report_lines.append(f"- **{tone.capitalize()}:** {count} articles")
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        report_lines.append("## Detailed Analysis")
        report_lines.append("")
        
        # Add detailed analysis for each article
        for i, result in enumerate(results, 1):
            article = result["article"]
            analysis = result["analysis"]
            validation = result["validation"]
            
            report_lines.append(f"### Article {i}: \"{article['title']}\"")
            report_lines.append("")
            report_lines.append(f"- **Source:** {article['source']}")
            report_lines.append(f"- **URL:** {article['url']}")
            report_lines.append(f"- **Published:** {article['publishedAt']}")
            report_lines.append("")
            report_lines.append(f"**Gist:** {analysis['gist']}")
            report_lines.append("")
            report_lines.append(f"**LLM#1 Analysis (Gemini):**")
            report_lines.append(f"- Sentiment: `{analysis['sentiment'].upper()}`")
            report_lines.append(f"- Tone: `{analysis['tone'].capitalize()}`")
            report_lines.append(f"- Reasoning: {analysis['reasoning']}")
            report_lines.append("")
            
            if validation and validation.get("is_valid") is not None:
                status = " Correct" if validation["is_valid"] else "✗ Issues Found"
                report_lines.append(f"**LLM#2 Validation (Mistral):** {status}")
                report_lines.append(f"- Confidence: `{validation['confidence'].upper()}`")
                report_lines.append(f"- Feedback: {validation['feedback']}")
                if validation.get("corrections"):
                    report_lines.append(f"- Corrections: {validation['corrections']}")
            else:
                report_lines.append(f"**LLM#2 Validation:** Failed")
                report_lines.append(f"- Feedback: {validation.get('feedback', 'Unknown error')}")
            
            report_lines.append("")
            report_lines.append("---")
            report_lines.append("")
        
        # Save report
        report_content = "\n".join(report_lines)
        with open("output/final_report.md", 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(" Generated final_report.md")
        
        return {
            "total_articles": len(results),
            "sentiment_counts": sentiment_counts,
            "tone_counts": tone_counts
        }


def main():
    """Main entry point."""
    try:
        # Initialize and run pipeline
        pipeline = NewsAnalysisPipeline()
        stats = pipeline.run(query="India politics", max_articles=12)
        
        print("\nAnalysis complete! Check the output/ directory for results.")
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        print(f"\nError: {e}")
        print("\nPlease ensure your .env file contains valid API keys:")
        print("  - GEMINI_API_KEY")
        print("  - NEWSAPI_API_KEY")
        print("  - OPENROUTER_API_KEY")
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        print(f"\nPipeline failed: {e}")


if __name__ == "__main__":
    main()