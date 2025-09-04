#!/usr/bin/env python3
"""
Analyze Scraping Results with DeepSeek
Comprehensive analysis of scraping results in batches using DeepSeek LLM.
Checks: 1) Actual events 2) Future events 3) Scoring against metrics 4) Keyword analysis
"""

import json
import time
import os
from typing import Dict, List, Any
from datetime import datetime, timedelta

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env")
except ImportError:
    print("⚠️ python-dotenv not available, using system environment")

class ScrapingResultsAnalyzer:
    def __init__(self):
        # Get DeepSeek configuration
        self.llm_config = self._get_deepseek_config()
        if not self.llm_config:
            print("❌ Cannot proceed without DeepSeek configuration")
            return
        
        print("✅ Scraping Results Analyzer initialized with DeepSeek")
    
    def _get_deepseek_config(self) -> Dict[str, Any]:
        """Get DeepSeek configuration"""
        try:
            from config.config import get_config
            from config.model_registry import DEEPSEEK_MODEL
            
            deepseek_config = get_config(provider="deepseek")
            if deepseek_config.get("api_key"):
                print("✅ Using DeepSeek LLM (via system config)")
                return {
                    "api_key": deepseek_config["api_key"],
                    "model": DEEPSEEK_MODEL,
                    "base_url": "https://api.deepseek.com/v1"
                }
        except ImportError:
            print("⚠️ System config not available, falling back to direct env vars")
        
        # Fallback to direct environment variables
        deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        if deepseek_key:
            print("✅ Using DeepSeek LLM (direct env)")
            return {
                "api_key": deepseek_key,
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/v1"
            }
        
        print("❌ No DeepSeek API key found")
        return {}
    
    def load_scraping_results(self, filename: str = ""):
        """Load scraping results from file"""
        if not filename:
            # Find the most recent results file
            import glob
            result_files = glob.glob("scrape_71_events_results_*.json")
            if not result_files:
                print("❌ No scraping results files found")
                return None
            
            filename = max(result_files, key=os.path.getctime)
            print(f"📁 Using most recent results file: {filename}")
        
        try:
            with open(filename, 'r') as f:
                results = json.load(f)
            print(f"✅ Loaded {len(results)} scraping results from {filename}")
            return results
        except Exception as e:
            print(f"❌ Error loading results: {e}")
            return None
    
    def create_analysis_prompt(self, batch_data: List[Dict], batch_num: int) -> str:
        """Create comprehensive analysis prompt for a batch"""
        
        current_date = datetime.now().strftime("%Y-%m-%d")
        
        prompt = f"""You are an expert event analyst. Analyze the following {len(batch_data)} scraped event results and provide a comprehensive assessment.

CURRENT DATE: {current_date}

ANALYSIS REQUIREMENTS:
1. **Actual Events Check**: Determine if each result represents a real, legitimate event (not a blog post, news article, or general page)
2. **Future Events Check**: Identify events that are scheduled for the future (after {current_date})
3. **Quality Scoring**: Score each event on a scale of 1-10 based on:
   - Relevance to business networking/startup ecosystem
   - Data completeness (date, time, location, description)
   - Professional quality of the event
   - Target audience alignment (founders, entrepreneurs, investors)
4. **Keyword Analysis**: Identify key themes, industries, and topics

SCORING CRITERIA:
- Score 1-3: Low relevance, poor data, or not an actual event
- Score 4-6: Medium relevance, some missing data, basic event
- Score 7-8: High relevance, good data, professional event
- Score 9-10: Excellent relevance, complete data, premium event

EVENT DATA TO ANALYZE:
"""
        
        for i, result in enumerate(batch_data, 1):
            url = result.get('url', '')
            platform = result.get('platform', '')
            content = result.get('extracted_content', '')
            success = result.get('success', False)
            
            prompt += f"""
EVENT {i}:
- URL: {url}
- Platform: {platform}
- Success: {success}
- Content: {content[:500]}{'...' if len(content) > 500 else ''}
"""
        
        prompt += """

Please provide your analysis in the following JSON format:
{
  "batch_summary": {
    "total_events": number,
    "actual_events": number,
    "future_events": number,
    "average_score": number,
    "top_keywords": ["keyword1", "keyword2", "keyword3"]
  },
  "event_analysis": [
    {
      "event_number": number,
      "url": "url",
      "is_actual_event": boolean,
      "is_future_event": boolean,
      "score": number,
      "score_reasoning": "explanation",
      "keywords": ["keyword1", "keyword2"],
      "data_quality": "poor|medium|good|excellent",
      "recommendation": "skip|consider|high_priority"
    }
  ]
}

Focus on identifying high-quality, future business networking events that would be valuable for entrepreneurs and startup founders in the Toronto/GTA area."""

        return prompt
    
    def analyze_batch_with_deepseek(self, batch_data: List[Dict], batch_num: int) -> Dict[str, Any]:
        """Analyze a batch of results using DeepSeek"""
        
        try:
            import openai
            
            # Configure OpenAI client for DeepSeek
            client = openai.OpenAI(
                api_key=self.llm_config["api_key"],
                base_url=self.llm_config["base_url"]
            )
            
            # Create analysis prompt
            prompt = self.create_analysis_prompt(batch_data, batch_num)
            
            print(f"🤖 Analyzing batch {batch_num} with DeepSeek...")
            
            # Make API call
            response = client.chat.completions.create(
                model=self.llm_config["model"],
                messages=[
                    {"role": "system", "content": "You are an expert event analyst specializing in business networking and startup ecosystem events. Provide detailed, accurate analysis in JSON format."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=4000
            )
            
            # Extract response
            analysis_text = response.choices[0].message.content
            
            # Parse JSON response
            try:
                analysis = json.loads(analysis_text or "{}")
                print(f"   ✅ Batch {batch_num} analysis complete")
                return analysis
            except json.JSONDecodeError as e:
                print(f"   ⚠️ JSON parsing error for batch {batch_num}: {e}")
                return {
                    "batch_summary": {"error": "JSON parsing failed"},
                    "event_analysis": [],
                    "raw_response": analysis_text
                }
                
        except Exception as e:
            print(f"   ❌ Error analyzing batch {batch_num}: {e}")
            return {
                "batch_summary": {"error": str(e)},
                "event_analysis": [],
                "raw_response": None
            }
    
    def analyze_results_in_batches(self, results: List[Dict], batch_size: int = 5) -> Dict[str, Any]:
        """Analyze all results in batches"""
        
        print(f"📊 ANALYZING {len(results)} RESULTS IN BATCHES OF {batch_size}")
        print("=" * 60)
        
        all_analysis = []
        batch_analyses = []
        
        # Process in batches
        for i in range(0, len(results), batch_size):
            batch_num = (i // batch_size) + 1
            batch_data = results[i:i + batch_size]
            
            print(f"\n📦 Processing batch {batch_num} ({len(batch_data)} events)...")
            
            # Analyze batch
            batch_analysis = self.analyze_batch_with_deepseek(batch_data, batch_num)
            batch_analyses.append(batch_analysis)
            
            # Extract event analysis
            if "event_analysis" in batch_analysis:
                all_analysis.extend(batch_analysis["event_analysis"])
            
            # Add delay between batches
            time.sleep(2)
        
        # Compile comprehensive results
        comprehensive_analysis = self.compile_comprehensive_analysis(batch_analyses, all_analysis)
        
        return comprehensive_analysis
    
    def compile_comprehensive_analysis(self, batch_analyses: List[Dict], all_analysis: List[Dict]) -> Dict[str, Any]:
        """Compile comprehensive analysis from all batches"""
        
        # Calculate overall statistics
        total_events = len(all_analysis)
        actual_events = sum(1 for event in all_analysis if event.get('is_actual_event', False))
        future_events = sum(1 for event in all_analysis if event.get('is_future_event', False))
        
        # Score distribution
        scores = [event.get('score', 0) for event in all_analysis if event.get('score', 0) > 0]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        score_distribution = {
            "1-3": sum(1 for score in scores if 1 <= score <= 3),
            "4-6": sum(1 for score in scores if 4 <= score <= 6),
            "7-8": sum(1 for score in scores if 7 <= score <= 8),
            "9-10": sum(1 for score in scores if 9 <= score <= 10)
        }
        
        # Collect all keywords
        all_keywords = []
        for event in all_analysis:
            keywords = event.get('keywords', [])
            if isinstance(keywords, list):
                all_keywords.extend(keywords)
        
        # Count keyword frequency
        keyword_counts = {}
        for keyword in all_keywords:
            keyword_lower = keyword.lower().strip()
            if keyword_lower:
                keyword_counts[keyword_lower] = keyword_counts.get(keyword_lower, 0) + 1
        
        # Top keywords
        top_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Recommendations
        high_priority = [event for event in all_analysis if event.get('recommendation') == 'high_priority']
        consider = [event for event in all_analysis if event.get('recommendation') == 'consider']
        skip = [event for event in all_analysis if event.get('recommendation') == 'skip']
        
        return {
            "comprehensive_summary": {
                "total_events_analyzed": total_events,
                "actual_events": actual_events,
                "future_events": future_events,
                "actual_event_rate": (actual_events / total_events * 100) if total_events > 0 else 0,
                "future_event_rate": (future_events / total_events * 100) if total_events > 0 else 0,
                "average_score": round(avg_score, 2),
                "score_distribution": score_distribution,
                "top_keywords": [{"keyword": k, "count": c} for k, c in top_keywords],
                "recommendations": {
                    "high_priority": len(high_priority),
                    "consider": len(consider),
                    "skip": len(skip)
                }
            },
            "high_priority_events": high_priority,
            "consider_events": consider,
            "skip_events": skip,
            "all_event_analysis": all_analysis,
            "batch_analyses": batch_analyses
        }
    
    def save_analysis_results(self, analysis: Dict[str, Any], filename: str = ""):
        """Save analysis results to file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"scraping_analysis_results_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2)
        
        print(f"💾 Analysis results saved to: {filename}")
        return filename
    
    def print_analysis_summary(self, analysis: Dict[str, Any]):
        """Print comprehensive analysis summary"""
        
        summary = analysis["comprehensive_summary"]
        
        print("\n📊 COMPREHENSIVE ANALYSIS RESULTS")
        print("=" * 60)
        print(f"Total Events Analyzed: {summary['total_events_analyzed']}")
        print(f"Actual Events: {summary['actual_events']} ({summary['actual_event_rate']:.1f}%)")
        print(f"Future Events: {summary['future_events']} ({summary['future_event_rate']:.1f}%)")
        print(f"Average Score: {summary['average_score']}/10")
        print()
        
        print("📈 SCORE DISTRIBUTION")
        print("-" * 30)
        for range_name, count in summary['score_distribution'].items():
            percentage = (count / summary['total_events_analyzed'] * 100) if summary['total_events_analyzed'] > 0 else 0
            print(f"Score {range_name}: {count} events ({percentage:.1f}%)")
        print()
        
        print("🏷️ TOP KEYWORDS")
        print("-" * 30)
        for keyword_data in summary['top_keywords'][:10]:
            print(f"{keyword_data['keyword']}: {keyword_data['count']} mentions")
        print()
        
        print("🎯 RECOMMENDATIONS")
        print("-" * 30)
        print(f"High Priority: {summary['recommendations']['high_priority']} events")
        print(f"Consider: {summary['recommendations']['consider']} events")
        print(f"Skip: {summary['recommendations']['skip']} events")
        print()
        
        if analysis["high_priority_events"]:
            print("⭐ HIGH PRIORITY EVENTS")
            print("-" * 30)
            for event in analysis["high_priority_events"][:5]:  # Show first 5
                print(f"Score: {event.get('score', 'N/A')}/10 - {event.get('url', 'No URL')}")
                if event.get('score_reasoning'):
                    print(f"  Reason: {event['score_reasoning'][:100]}...")
                print()

def main():
    """Run the scraping results analysis"""
    
    analyzer = ScrapingResultsAnalyzer()
    
    if not analyzer.llm_config:
        print("❌ Cannot proceed without DeepSeek configuration")
        return
    
    # Load scraping results
    results = analyzer.load_scraping_results()
    if not results:
        print("❌ No results to analyze")
        return
    
    # Filter for successful scrapes only
    successful_results = [r for r in results if r.get('success', False)]
    print(f"📊 Analyzing {len(successful_results)} successful scrapes out of {len(results)} total")
    
    if not successful_results:
        print("❌ No successful scrapes to analyze")
        return
    
    print("Press Enter to start analysis or Ctrl+C to cancel...")
    input()
    
    # Analyze in batches
    analysis = analyzer.analyze_results_in_batches(successful_results, batch_size=5)
    
    # Print summary
    analyzer.print_analysis_summary(analysis)
    
    # Save results
    filename = analyzer.save_analysis_results(analysis)
    
    print(f"✅ Analysis complete! Results saved to: {filename}")
    
    return analysis

if __name__ == "__main__":
    main() 