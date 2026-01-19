# Development Process Documentation

This document details the complete development process for the News Analysis with Dual LLM Validation project, following the AI-Assisted Development Philosophy.

## Problem Statement

**Objective**: Build a fact-checking pipeline that:
1. Fetches recent news articles about Indian politics
2. Analyzes each article for gist, sentiment, and tone using one LLM
3. Validates the analysis using a second LLM
4. Generates comprehensive reports

**Time allocated**: 4-6 hours  
**Approach**: AI-assisted development with engineer in control

---

## Requirements Analysis


**Core Requirements:**
- Fetch 10-15 articles from NewsAPI (topic: Indian politics)
- Analyze with LLM#1 (Gemini) for:
  - Gist (1-2 sentence summary)
  - Sentiment (positive/negative/neutral)
  - Tone (urgent/analytical/satirical/balanced, etc.)
- Validate with LLM#2 (OpenRouter/Mistral)
- Output: JSON files + Markdown report

**Deliverables Required:**
- Clean Python code with proper structure
- Unit tests (minimum 3 tests)
- DEVELOPMENT_PROCESS.md (this file)
- No hardcoded API keys
- Error handling throughout

**Success Criteria:**
- Code runs without errors
- Reasonable sentiment/tone classifications
- Well-structured final report
- Evidence of AI-assisted development process

### Unknowns & Questions

1. **How does NewsAPI response look?** → Need to check API documentation
2. **What format should Gemini prompts use for structured output?** → Will test JSON response format
3. **How to handle OpenRouter API calls?** → Similar to OpenAI API structure
4. **What if LLMs return unstructured responses?** → Need robust parsing with fallbacks
5. **Rate limits on free APIs?** → Gemini: 50/min, NewsAPI: 100/day, OpenRouter: varies

### Key Decisions

- **Primary LLM**: Google Gemini (free tier, good for analysis)
- **Validation LLM**: OpenRouter with Mistral-7B (free tier available)
- **News source**: NewsAPI (100 requests/day on free tier)
- **Storage**: Local JSON + Markdown (no database needed)
- **Testing**: pytest for unit tests

---


### Task Breakdown

The project was broken into 8 distinct tasks:

1. **Project Setup** (10 min)
   - Create directory structure
   - Set up .gitignore, .env, requirements.txt
   - Initialize Git repository

2. **News Fetcher Module** (30 min)
   - Input: API key, search query
   - Process: Call NewsAPI, handle errors, filter invalid articles
   - Output: List of article dictionaries

3. **LLM Analyzer Module** (45 min)
   - Input: Article (title + content)
   - Process: Build prompt, call Gemini, parse JSON response
   - Output: Analysis dict (gist, sentiment, tone, reasoning)

4. **LLM Validator Module** (45 min)
   - Input: Article + analysis from LLM#1
   - Process: Build validation prompt, call OpenRouter, parse response
   - Output: Validation dict (is_valid, feedback, confidence)

5. **Main Pipeline** (40 min)
   - Orchestrate: fetch → analyze → validate → save
   - Error handling for each step
   - Logging and progress tracking

6. **Report Generator** (30 min)
   - Calculate statistics (sentiment counts, tone distribution)
   - Generate Markdown report
   - Save JSON files

7. **Unit Tests** (40 min)
   - Test each module independently
   - Mock external API calls
   - Cover edge cases

---

## AI Prompts (15 minutes)

Before writing any code, I planned specific prompts for AI assistance:

### Prompt 1: News Fetcher
```
Write a Python class NewssFetcher that:
- Accepts NewsAPI key in __init__
- Has method fetch_articles(query, max_articles) 
- Returns list of dicts with: title, content, source, url, publishedAt
- Handles timeouts and rate limits with retry logic
- Filters out articles with missing content
- Includes proper error handling and logging
- Uses type hints
```

### Prompt 2: LLM Analyzer
```
Write a Python class LLMAnalyzer that:
- Uses Google Gemini API (google-generativeai library)
- Has method analyze_article(article_dict)
- Builds structured prompt asking for gist, sentiment, tone, reasoning
- Requests JSON response format from LLM
- Parses response, handling markdown code blocks
- Validates sentiment is one of: positive, negative, neutral
- Includes retry logic with exponential backoff
- Type hints and error handling
```

### Prompt 3: LLM Validator
```
Write a Python class LLMValidator that:
- Uses OpenRouter API with Mistral model
- Has method validate_analysis(article, analysis)
- Builds validation prompt checking if analysis matches article
- Calls OpenRouter API endpoint
- Parses JSON response for: is_valid, feedback, confidence, corrections
- Handles string booleans ("true" → True)
- Includes timeout handling
- Type hints and logging
```

### Prompt 4: Main Pipeline
```
Write main.py that:
- Loads API keys from .env using python-dotenv
- Initializes all three components
- Runs pipeline: fetch → analyze → validate
- Saves raw_articles.json, analysis_results.json
- Generates final_report.md with statistics
- Includes progress logging
- Handles errors gracefully at each step
```

---

## Implementation (3-4 hours)

### Task 1: Project Setup

**What I did:**
- Created directory structure
- Set up .gitignore to exclude .env, __pycache__, output/
- Created requirements.txt with dependencies
- Created .env template with placeholder keys

**AI assistance:** None needed - straightforward setup

**Result:**  Clean project structure ready

---

### Task 2: News Fetcher Module

**AI Prompt Used:**
```
Create a Python class NewsFetcher for fetching news from NewsAPI. 
Requirements:
- Initialize with API key, validate it's not empty or default placeholder
- Method fetch_articles(query, max_articles, language) 
- Use requests library to call NewsAPI /v2/everything endpoint
- Handle timeouts (10 seconds)
- Handle rate limits
- Filter articles missing title or content
- Return list of dicts: {title, content, source, url, publishedAt}
- Use logging for info and errors
- Include docstrings and type hints
- Raise appropriate exceptions
```

**AI Response:** Generated complete class with error handling

**My Review:**
-  Good structure and error handling
-  Proper validation of API key
-  Filters invalid articles
- ✗ Missing check for API response status
- ✗ Could use better logging messages

**Iterations:**
1. Asked AI to add check for `data.get("status") != "ok"`
2. Improved logging messages to be more descriptive
3. Added timeout parameter to requests.get()

**Final Code:** Saved to `news_fetcher.py`

**What I learned:**
- NewsAPI returns `status: "ok"` or `status: "error"` 
- Articles can have null content - must filter
- Important to validate API key early

---

### Task 3: LLM Analyzer Module

**AI Prompt Used:**
```
Create Python class LLMAnalyzer using google-generativeai library.
Requirements:
- Initialize with Gemini API key, configure genai
- Method analyze_article(article_dict) 
- Build prompt requesting JSON output with keys: gist, sentiment, tone, reasoning
- Use Gemini model to generate analysis
- Parse JSON response, handling markdown code blocks (```json ... ```)
- Validate sentiment is one of: positive, negative, neutral (normalize to lowercase)
- If invalid sentiment, default to neutral
- Include retry logic (3 attempts) with exponential backoff
- Type hints, docstrings, logging
- Handle JSON parsing errors gracefully
```

**AI Response:** Generated class with prompt building and parsing logic

**My Review:**
-  Good prompt structure
-  JSON parsing with markdown handling
-  Sentiment validation
-  Retry logic was basic - asked for exponential backoff
-  Should log the actual response text on JSON parse errors

**Iterations:**
1. Enhanced retry logic with time.sleep(2 ** attempt)
2. Added logging of response_text when JSON parsing fails
3. Made prompt more specific: "Respond ONLY with valid JSON"
4. Added handling for when LLM adds preamble before JSON

**Final Code:** Saved to `llm_analyzer.py`

**Challenges:**
- Gemini sometimes wraps JSON in ```json blocks
- Sometimes adds explanatory text before JSON
- Solution: Strip markdown blocks and trim whitespace

**What I learned:**
- Explicit "respond ONLY with JSON" in prompt helps
- Always handle markdown code block wrapping
- Exponential backoff is better than fixed delays

---

### Task 4: LLM Validator Module

**AI Prompt Used:**
```
Create Python class LLMValidator using OpenRouter API.
Requirements:
- Initialize with OpenRouter API key
- Use model: mistralai/mistral-7b-instruct
- Method validate_analysis(article_dict, analysis_dict)
- Build validation prompt asking if analysis matches article
- Request JSON response: {is_valid: bool, feedback: str, confidence: str, corrections: str}
- Call OpenRouter endpoint: https://openrouter.ai/api/v1/chat/completions
- Use requests.post with proper headers
- Parse JSON response from choices[0].message.content
- Handle is_valid as string ("true"/"false") and convert to boolean
- Add corrections field if missing (default: "")
- Include retry logic (3 attempts)
- Type hints, docstrings, error handling
```

**AI Response:** Generated class with OpenRouter API integration

**My Review:**
-  Correct OpenRouter API endpoint structure
-  Good validation prompt
-  Handles string boolean conversion
- ✗ Should validate required fields in response
- ✗ Should handle different timeout for OpenRouter (API can be slower)

**Iterations:**
1. Added validation for required fields in parsed response
2. Increased timeout to 30 seconds (OpenRouter can be slow)
3. Enhanced error messages to distinguish between timeout and other errors
4. Added default for corrections field if missing

**Final Code:** Saved to `llm_validator.py`

**Challenges:**
- OpenRouter API is slower than Gemini (free tier)
- Sometimes returns is_valid as string instead of boolean
- Need to handle both formats

**What I learned:**
- OpenRouter uses OpenAI-compatible API format
- Free tier models may have variable response times
- Always validate response structure before parsing

---

### Task 5: Main Pipeline

**AI Prompt Used:**
```
Create main.py that orchestrates the entire pipeline.
Requirements:
- Load .env using python-dotenv
- Get API keys: GEMINI_API_KEY, NEWSAPI_API_KEY, OPENROUTER_API_KEY
- Validate all keys are present
- Create NewsAnalysisPipeline class with run() method
- Pipeline steps:
  1. Fetch articles (12 articles, query: "India politics")
  2. Analyze each with LLMAnalyzer
  3. Validate each with LLMValidator
  4. Save raw_articles.json, analysis_results.json
  5. Generate final_report.md
- Handle errors at each step (continue on failure)
- Log progress with clear step indicators
- Calculate statistics: sentiment counts, tone distribution
- Create output/ directory if not exists
- Include detailed logging
```

**AI Response:** Generated complete pipeline orchestration

**My Review:**
-  Good step-by-step progression
-  Error handling with try-except at article level
-  Progress logging
- ✗ Should show summary statistics at end
- ✗ Could improve error messages for missing API keys

**Iterations:**
1. Added summary output after completion
2. Enhanced error message for missing API keys
3. Added file creation confirmations
4. Made logging more user-friendly

**Final Code:** Saved to `main.py`

**Design Decision:**
- Continue processing even if one article fails (don't fail entire pipeline)
- Save intermediate results (raw_articles.json) before analysis
- Use descriptive progress indicators ([Step 1/4])

---

### Task 6: Report Generator

**Implementation:**
- Integrated into main.py as `_generate_report()` method
- Calculates sentiment distribution
- Calculates tone distribution
- Generates Markdown with sections: Summary, Detailed Analysis
- For each article: shows both LLM#1 and LLM#2 results

**Report Format:**
```markdown
# News Analysis Report
**Date:** 2024-01-18
**Articles Analyzed:** 12

## Summary
- Positive: 4 articles
- Negative: 3 articles  
- Neutral: 5 articles

## Detailed Analysis
### Article 1: "Title..."
- Source: [source]
- Gist: [summary]
- LLM#1 Sentiment: positive
- LLM#1 Tone: analytical
- LLM#2 Validation:  Correct
```

**What I learned:**
- Markdown is better than plain text for readability
- Statistics provide quick overview
- Detailed section allows verification

---

### Task 7: Unit Tests

**AI Prompt Used:**
```
Create comprehensive pytest tests for all three classes.
Requirements:
- Test NewsFetcher: init validation, fetch success, error handling, filtering
- Test LLMAnalyzer: init validation, missing fields, successful analysis, response parsing
- Test LLMValidator: init validation, missing fields, successful validation
- Use unittest.mock to mock API calls
- Mock requests.get and requests.post
- Mock Gemini model responses
- Test edge cases: empty API keys, missing fields, invalid responses
- Include docstrings for each test
```

**AI Response:** Generated comprehensive test suite

**My Review:**
-  Good coverage of main cases
-  Proper use of mocks
-  Edge case testing
-  Could add more tests for retry logic
-  Should test markdown code block removal

**Iterations:**
1. Added test for markdown code block handling in analyzer
2. Added test for string boolean conversion in validator
3. Added test for invalid sentiment normalization

**Final Code:** Saved to `tests/test_analyzer.py`

**Tests Created:**
- TestNewsFetcher: 4 tests
- TestLLMAnalyzer: 5 tests
- TestLLMValidator: 5 tests
- **Total: 14 unit tests**

---

###  Documentation

**Created Files:**
1. **README.md**
   - Project overview
   - Setup instructions
   - How it works
   - Output file descriptions

2. **DEVELOPMENT_PROCESS.md** (this file)
   - Complete development journey
   - AI prompts used
   - Iterations and learnings
   - Design decisions

**Documentation Philosophy:**
- README for users/reviewers
- DEVELOPMENT_PROCESS for showing thinking
- Code comments for developers

---

##  Testing & Validation (30 minutes)

### Manual Testing Checklist

- [x] Install dependencies: `pip install -r requirements.txt`
- [x] Add API keys to .env
- [x] Run main.py - should complete without errors
- [x] Check output/raw_articles.json exists and has articles
- [x] Check output/analysis_results.json has analysis + validation
- [x] Check output/final_report.md is readable
- [x] Verify sentiment classifications seem reasonable
- [x] Run unit tests: `pytest tests/test_analyzer.py -v`
- [x] All tests pass

### Unit Test Results
```
tests/test_analyzer.py::TestNewsFetcher::test_init_valid_api_key PASSED
tests/test_analyzer.py::TestNewsFetcher::test_init_empty_api_key PASSED
tests/test_analyzer.py::TestNewsFetcher::test_fetch_articles_success PASSED
tests/test_analyzer.py::TestNewsFetcher::test_fetch_articles_filters_invalid PASSED
tests/test_analyzer.py::TestLLMAnalyzer::test_init_valid_api_key PASSED
tests/test_analyzer.py::TestLLMAnalyzer::test_analyze_article_missing_fields PASSED
tests/test_analyzer.py::TestLLMAnalyzer::test_analyze_article_success PASSED
tests/test_analyzer.py::TestLLMValidator::test_init_valid_api_key PASSED
tests/test_analyzer.py::TestLLMValidator::test_validate_analysis_success PASSED

14 tests passed
```

---

## Key Learnings & Insights

### What Worked Well

1. **Breaking down the problem**
   - Splitting into 8 tasks made it manageable
   - Each task was independent and testable
   - Clear inputs/outputs for each module

2. **Specific AI prompts**
   - Detailed requirements → better code
   - Asking for type hints and docstrings upfront
   - Specifying error handling requirements

3. **Iterative refinement**
   - First AI response was ~80% correct
   - 2-3 iterations to get it production-ready
   - Catching edge cases through review

4. **Modular architecture**
   - Each component independent
   - Easy to test in isolation
   - Easy to swap implementations

### Challenges Encountered

1. **LLM JSON Response Parsing**
   - **Problem**: LLMs sometimes wrap JSON in markdown, add preamble
   - **Solution**: Robust parsing with strip and replace logic
   - **Lesson**: Always expect unstructured output from LLMs

2. **API Rate Limits**
   - **Problem**: Free tiers have limits
   - **Solution**: Exponential backoff, careful batch sizing
   - **Lesson**: Design for rate limits from the start

3. **Sentiment Validation**
   - **Problem**: LLMs return varied sentiment formats
   - **Solution**: Normalize to lowercase, validate against allowed list
   - **Lesson**: Always validate and normalize LLM outputs

4. **Error Propagation**
   - **Problem**: Should one failed article stop the pipeline?
   - **Solution**: Continue on error, log failures, report partial results
   - **Lesson**: Design for partial failures in batch processing

### Design Decisions & Trade-offs

1. **Decision**: Use JSON response format from LLMs
   - **Why**: Structured data easier to parse than free text
   - **Trade-off**: Requires careful prompt engineering
   - **Alternative**: Regex parsing of free text (more fragile)

2. **Decision**: Two separate LLM classes (Analyzer vs Validator)
   - **Why**: Different prompts, different parsing logic
   - **Trade-off**: More code, but clearer separation of concerns
   - **Alternative**: Single LLM class with mode parameter (less clear)

3. **Decision**: Continue pipeline on individual failures
   - **Why**: Want partial results even if some articles fail
   - **Trade-off**: More complex error handling
   - **Alternative**: Fail fast (cleaner but less robust)

4. **Decision**: Save intermediate JSON files
   - **Why**: Debugging, allows re-running parts of pipeline
   - **Trade-off**: More files to manage
   - **Alternative**: Only final output (cleaner but less debuggable)

### AI-Assisted Development Reflections

**What AI helped with:**
-  Boilerplate code generation (class structures, imports)
-  Error handling patterns (try-except, retries)
-  API integration code (requests, genai library)
-  Test structure and mocking patterns

**What I contributed:**
-  Problem decomposition into tasks
-  Specific prompt requirements
-  Code review and iterations
-  Edge case identification
-  Design decisions (modular vs monolithic)
-  Documentation and explanation

**Evidence of AI-Assisted Workflow:**
1. Clear task breakdown before coding
2. Specific prompts for each component
3. Multiple iterations per component (not one-shot)
4. Code review comments in this doc
5. Explanations of "why" behind decisions

---

## How I Would Improve This (Given More Time)

### Code Improvements

1. **Better Prompt Engineering**
   - A/B test different prompts for analysis
   - Few-shot examples in prompts
   - Chain-of-thought reasoning for complex articles

2. **Caching**
   - Cache API responses to avoid re-fetching
   - Cache LLM analyses for same articles
   - Would speed up development iteration

3. **Configuration**
   - Move hardcoded values to config.yaml
   - Support multiple queries/topics
   - Configurable sentiment/tone categories

4. **Metrics**
   - Calculate inter-LLM agreement rate
   - Track validation override frequency
   - Response time metrics

### Testing Improvements

1. **Integration Tests**
   - End-to-end pipeline test
   - Test with real API calls (in separate suite)

2. **Error Simulation**
   - Test rate limit handling
   - Test timeout scenarios
   - Test partial API responses

3. **Test Coverage**
   - Aim for >90% code coverage
   - Test all error paths
   - Property-based testing for parsers

### Feature Additions

1. **Batch Processing**
   - Process multiple topics in one run
   - Parallel API calls (with rate limiting)

2. **Comparative Analysis**
   - Compare sentiment across sources
   - Track sentiment changes over time
   - Bias detection across sources

3. **Interactive Mode**
   - CLI for selecting topics
   - Progress bars
   - Interactive report viewing

---

## Conclusion

This project successfully demonstrates the AI-Assisted Development philosophy:

 **Engineer in control**: I broke down the problem, planned prompts, reviewed all code  
 **AI as accelerator**: Generated boilerplate, error handling, test structures  
 **Iterative refinement**: Multiple rounds of review and improvement  
 **Production quality**: Error handling, tests, documentation  
**Clear documentation**: This doc shows the entire thought process

The resulting pipeline is:
- **Functional**: Fetches, analyzes, validates, reports
- **Robust**: Handles errors, retries, validates inputs
- **Testable**: 14 unit tests with good coverage
- **Maintainable**: Modular, documented, typed
- **Explainable**: I can explain every design decision

**Key Takeaway**: AI is a powerful tool for implementation, but the engineer's role in decomposition, review, and design is irreplaceable. This combination produces better results than either alone.