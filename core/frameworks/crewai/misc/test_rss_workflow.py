#!/usr/bin/env python3
"""
Test RSS Workflow - Demonstrate CrewAI RSS processing
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from crew_rss_workflow import CrewRSSParserAgent, CrewArticleSummarizerAgent

async def test_rss_workflow():
    """Test the RSS workflow with sample data"""
    
    print("🚀 Testing RSS Workflow with CrewAI")
    print("=" * 60)
    
    # Sample RSS data
    sample_rss_entries = [
        {
            "title": "OpenAI Releases GPT-5 with Revolutionary Capabilities",
            "summary": "OpenAI has announced the release of GPT-5, featuring unprecedented reasoning abilities and multimodal understanding. The new model shows significant improvements in complex problem-solving and creative tasks.",
            "link": "https://example.com/openai-gpt5-release",
            "published": "2025-01-15T10:00:00Z"
        },
        {
            "title": "Google's Gemini Ultra Surpasses Human Performance in Benchmark Tests",
            "summary": "Google's latest AI model, Gemini Ultra, has achieved remarkable results in standardized tests, outperforming human experts in multiple domains including mathematics, coding, and creative writing.",
            "link": "https://example.com/google-gemini-ultra-benchmarks",
            "published": "2025-01-14T15:30:00Z"
        },
        {
            "title": "Anthropic's Claude 4 Shows Breakthrough in Constitutional AI",
            "summary": "Anthropic has released Claude 4, demonstrating significant advances in constitutional AI principles. The model shows improved safety and alignment while maintaining high performance across various tasks.",
            "link": "https://example.com/anthropic-claude4-constitutional-ai",
            "published": "2025-01-13T09:15:00Z"
        },
        {
            "title": "Microsoft Integrates AI Copilot Across All Office Applications",
            "summary": "Microsoft has announced comprehensive AI integration across its Office suite, bringing Copilot capabilities to Word, Excel, PowerPoint, and other productivity tools with enhanced collaboration features.",
            "link": "https://example.com/microsoft-office-ai-copilot",
            "published": "2025-01-12T14:45:00Z"
        },
        {
            "title": "Meta's Llama 3 Achieves New Milestones in Open Source AI",
            "summary": "Meta's latest open-source language model, Llama 3, has set new benchmarks for community-driven AI development, with improved performance and accessibility for researchers and developers worldwide.",
            "link": "https://example.com/meta-llama3-open-source-milestones",
            "published": "2025-01-11T11:20:00Z"
        }
    ]
    
    # Sample search clusters
    search_clusters = {
        "clusters": {
            "ai_tech": ["AI", "artificial intelligence", "machine learning", "GPT", "Gemini", "Claude", "Llama"],
            "tech_companies": ["OpenAI", "Google", "Anthropic", "Microsoft", "Meta", "technology companies"],
            "ai_development": ["model development", "benchmarks", "performance", "capabilities", "breakthroughs"]
        }
    }
    
    print(f"📰 Processing {len(sample_rss_entries)} RSS entries")
    print(f"🔍 Search clusters: {list(search_clusters['clusters'].keys())}")
    print("=" * 60)
    
    try:
        # Step 1: RSS Parsing with CrewRSSParserAgent
        print("\n🔍 Step 1: RSS Parsing and Tagging")
        print("-" * 40)
        
        rss_parser = CrewRSSParserAgent()
        parser_inputs = {
            "rss_entries": sample_rss_entries,
            "search_clusters": search_clusters
        }
        
        parser_result = await rss_parser._run(parser_inputs)
        
        print(f"✅ RSS Parsing Complete!")
        print(f"📊 Articles processed: {parser_result.get('total_articles_processed', 0)}")
        print(f"🎯 Relevant articles found: {parser_result.get('total_relevant_articles', 0)}")
        
        tagged_article_ids = parser_result.get("tagged_article_ids", [])
        print(f"🏷️ Tagged article IDs: {len(tagged_article_ids)}")
        
        # Initialize summary_result
        summary_result = None
        
        # Step 2: Article Summarization with CrewArticleSummarizerAgent
        if tagged_article_ids:
            print("\n📝 Step 2: Article Summarization")
            print("-" * 40)
            
            # Get articles for the first cluster
            cluster_name = "ai_tech"
            articles = sample_rss_entries[:3]  # Use first 3 articles for demo
            
            summarizer = CrewArticleSummarizerAgent()
            summarizer_inputs = {
                "articles": articles,
                "current_cluster_name": cluster_name
            }
            
            summary_result = await summarizer._run(summarizer_inputs)
            
            print(f"✅ Summarization Complete!")
            print(f"📋 Cluster: {summary_result.get('current_cluster_name', 'unknown')}")
            
            # Display the summary
            summary_md = summary_result.get("summary_md", "")
            if summary_md:
                print("\n📄 Generated Summary:")
                print("=" * 60)
                print(summary_md)
                print("=" * 60)
            else:
                print("⚠️ No summary generated")
        else:
            print("⚠️ No tagged articles found for summarization")
        
        print("\n✅ RSS Workflow Test Complete!")
        return {
            "parser_result": parser_result,
            "summary_result": summary_result,
            "success": True
        }
        
    except Exception as e:
        print(f"❌ Error in RSS workflow: {e}")
        import traceback
        traceback.print_exc()
        return {
            "error": str(e),
            "success": False
        }

if __name__ == "__main__":
    # Run the test
    result = asyncio.run(test_rss_workflow())
    
    if result["success"]:
        print("\n🎉 RSS Workflow Test Successful!")
        print(f"📊 Parser processed {result['parser_result'].get('total_articles_processed', 0)} articles")
        if result["summary_result"]:
            print(f"📝 Generated summary for cluster: {result['summary_result'].get('current_cluster_name', 'unknown')}")
    else:
        print(f"\n❌ RSS Workflow Test Failed: {result['error']}") 