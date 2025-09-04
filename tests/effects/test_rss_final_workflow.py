#!/usr/bin/env python3
"""
Unit test for rss_final workflow with dummy articles
Tests the complete flow: RSS fetching → cleaning → parsing → filtering → summarization
"""

import asyncio
import json
import sys
import os
import tempfile
from datetime import datetime, timezone
from typing import Dict, Any, List
from unittest.mock import patch, MagicMock

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.frameworks.langgraph.core.runner.runner_v2 import LGRunnerV2


def create_dummy_rss_articles() -> List[Dict[str, Any]]:
    """Create 5 dummy RSS articles with AI/tech content for testing"""
    
    articles = [
        {
            "title": "Breakthrough in Large Language Models: GPT-5 Shows Unprecedented Reasoning Capabilities",
            "link": "https://example.com/ai-breakthrough-1",
            "description": "Researchers at OpenAI have announced significant improvements in reasoning and problem-solving capabilities in their latest language model. The new model demonstrates enhanced ability to understand complex queries and provide more accurate responses.",
            "published": datetime.now(timezone.utc).isoformat(),
            "source": "arxiv_cs_ai",
            "feed_name": "arXiv Computer Science - AI",
            "guid": "ai-breakthrough-1",
            "content": "The latest developments in large language models have shown remarkable progress in reasoning capabilities. GPT-5 demonstrates improved performance on complex mathematical problems and logical reasoning tasks."
        },
        {
            "title": "Machine Learning Revolutionizes Drug Discovery Process",
            "link": "https://example.com/ml-drug-discovery",
            "description": "A new machine learning algorithm has accelerated the drug discovery process by 10x, reducing the time needed to identify potential therapeutic compounds. This breakthrough could lead to faster development of treatments for various diseases.",
            "published": datetime.now(timezone.utc).isoformat(),
            "source": "nature_news",
            "feed_name": "Nature - Scientific Research",
            "guid": "ml-drug-discovery-1",
            "content": "Machine learning algorithms are transforming the pharmaceutical industry by predicting molecular interactions and identifying promising drug candidates with unprecedented accuracy."
        },
        {
            "title": "Automation in Manufacturing: AI-Powered Robots Increase Production Efficiency",
            "link": "https://example.com/automation-manufacturing",
            "description": "Factories worldwide are adopting AI-powered robotic systems that can learn and adapt to new tasks. This automation trend is expected to increase manufacturing efficiency by 40% while reducing human error.",
            "published": datetime.now(timezone.utc).isoformat(),
            "source": "ieee_spectrum",
            "feed_name": "IEEE Spectrum - Technology",
            "guid": "automation-manufacturing-1",
            "content": "The integration of artificial intelligence in manufacturing processes is creating a new era of smart factories where robots can perform complex tasks with minimal human supervision."
        },
        {
            "title": "Quantum Computing Breakthrough: Error Correction Achieved in Multi-Qubit Systems",
            "link": "https://example.com/quantum-breakthrough",
            "description": "Scientists have successfully implemented error correction in quantum computing systems with multiple qubits, bringing us closer to practical quantum computers. This development could revolutionize cryptography and complex simulations.",
            "published": datetime.now(timezone.utc).isoformat(),
            "source": "science_magazine",
            "feed_name": "Science Magazine - Research",
            "guid": "quantum-breakthrough-1",
            "content": "Quantum error correction has been a major hurdle in developing practical quantum computers. This breakthrough represents a significant step toward scalable quantum computing systems."
        },
        {
            "title": "AI Ethics and Governance: New Framework Proposed for Responsible AI Development",
            "link": "https://example.com/ai-ethics-framework",
            "description": "A comprehensive framework for AI ethics and governance has been proposed by leading researchers. The framework addresses bias, transparency, and accountability in AI systems to ensure responsible development.",
            "published": datetime.now(timezone.utc).isoformat(),
            "source": "mit_tech_review",
            "feed_name": "MIT Technology Review",
            "guid": "ai-ethics-framework-1",
            "content": "As AI systems become more sophisticated, the need for robust ethical frameworks and governance structures becomes increasingly critical for ensuring beneficial outcomes."
        }
    ]
    
    return articles


class MockRSSFetcher:
    """Mock RSS fetcher that returns our dummy articles"""
    
    def __init__(self, dummy_articles: List[Dict[str, Any]]):
        self.dummy_articles = dummy_articles
    
    async def fetch_all(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock fetch_all that returns dummy articles"""
        print("🔍 [RSS FETCHER] INPUTS:")
        print(f"   {data}")
        print()
        
        # Add some metadata to simulate real RSS fetching
        for i, article in enumerate(self.dummy_articles):
            article["article_id"] = f"article_{i:04d}"
            article["fetch_timestamp"] = datetime.now(timezone.utc).isoformat()
        
        result = {"rss_entries": self.dummy_articles}
        print("🔍 [RSS FETCHER] OUTPUTS:")
        print(f"   {result}")
        print()
        return result


class MockRSSCleaner:
    """Mock RSS cleaner that simulates cleaning operations"""
    
    async def clean_entries(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock clean_entries that simulates cleaning"""
        print("🧹 [RSS CLEANER] INPUTS:")
        print(f"   {data}")
        print()
        
        rss_entries = data.get("rss_entries", [])
        
        # Simulate cleaning by removing any entries with empty titles
        cleaned_entries = [entry for entry in rss_entries if entry.get("title", "").strip()]
        
        result = {
            "rss_entries": cleaned_entries,
            "cleaned_count": len(cleaned_entries),
            "original_count": len(rss_entries)
        }
        print("🧹 [RSS CLEANER] OUTPUTS:")
        print(f"   {result}")
        print()
        return result


class MockRSSParser:
    """Mock RSS parser that simulates parsing and scoring"""
    
    async def process_with_clusters(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock process_with_clusters that simulates parsing and clustering"""
        print("🔍 [RSS PARSER] INPUTS:")
        print(f"   {data}")
        print()
        
        rss_entries = data.get("rss_entries", [])
        search_clusters = data.get("search_clusters", {})
        
        # Simulate tagging articles with clusters
        tagged_articles = []
        filtered_entries = []
        
        for i, entry in enumerate(rss_entries):
            # Simulate relevance scoring (all our dummy articles are AI/tech related)
            relevance_score = 4.5  # High relevance for AI/tech content
            
            # Tag with ai_tech cluster
            cluster_tags = ["ai_tech"]
            
            tagged_article = {
                "article_id": entry.get("article_id", f"article_{i:04d}"),
                "title": entry.get("title"),
                "link": entry.get("link"),
                "description": entry.get("description"),
                "relevance_score": relevance_score,
                "cluster_tags": cluster_tags,
                "source": entry.get("source"),
                "published": entry.get("published")
            }
            
            tagged_articles.append(tagged_article)
            filtered_entries.append(entry)
        
        result = {
            "tagged_articles": tagged_articles,
            "total_entries": len(rss_entries),
            "tagged_count": len(tagged_articles),
            "clusters_processed": list(search_clusters.get("clusters", {}).keys()),
            "current_cluster_name": "ai_tech",
            "filtered_entries": filtered_entries
        }
        print("🔍 [RSS PARSER] OUTPUTS:")
        print(f"   {result}")
        print()
        return result





class MockFilterTool:
    """Mock filter tool that simulates filtering operations"""
    
    async def filter_by_criteria(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock filter_by_criteria that simulates filtering"""
        print("🔍 [FILTER TOOL] INPUTS:")
        print(f"   {data}")
        print()
        
        tagged_articles = data.get("tagged_articles", [])
        current_cluster_name = data.get("current_cluster_name", "ai_tech")
        
        # Filter articles that contain the current cluster name
        filtered_article_ids = []
        excluded_article_ids = []
        
        for article in tagged_articles:
            if current_cluster_name in article.get("cluster_tags", []):
                filtered_article_ids.append(article["article_id"])
            else:
                excluded_article_ids.append(article["article_id"])
        
        result = {
            "filtered_article_ids": filtered_article_ids,
            "excluded_article_ids": excluded_article_ids,
            "current_cluster_name": current_cluster_name,
            "filter_stats": {
                "total": len(tagged_articles),
                "filtered": len(filtered_article_ids),
                "excluded": len(excluded_article_ids)
            }
        }
        print("🔍 [FILTER TOOL] OUTPUTS:")
        print(f"   {result}")
        print()
        return result
    
    async def extract_by_ids(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock extract_by_ids that simulates article extraction"""
        print("📋 [FILTER TOOL] INPUTS:")
        print(f"   {data}")
        print()
        
        tagged_articles = data.get("tagged_articles", [])
        filtered_article_ids = data.get("filtered_article_ids", [])
        filtered_entries = data.get("filtered_entries", [])
        
        # Extract articles based on IDs
        articles = []
        for article_id in filtered_article_ids:
            # Find the corresponding entry in filtered_entries
            for entry in filtered_entries:
                if entry.get("article_id") == article_id:
                    articles.append(entry)
                    break
        
        result = {
            "articles": articles,
            "current_cluster_name": data.get("current_cluster_name", "ai_tech"),
            "requested_count": len(filtered_article_ids),
            "retrieved_count": len(articles)
        }
        print("📋 [FILTER TOOL] OUTPUTS:")
        print(f"   {result}")
        print()
        return result


async def test_rss_final_workflow():
    """Main test function that executes the rss_final workflow with dummy data"""
    
    print("🚀 Starting RSS Final Workflow Test")
    print("=" * 60)
    
    # Create dummy articles
    dummy_articles = create_dummy_rss_articles()
    print(f"📰 Created {len(dummy_articles)} dummy articles for testing")
    print()
    
    # Create mock instances
    mock_fetcher = MockRSSFetcher(dummy_articles)
    mock_cleaner = MockRSSCleaner()
    mock_parser = MockRSSParser()
    mock_filter = MockFilterTool()
    
    # Prepare workflow inputs
    inputs = {
        "search_clusters": {
            "clusters": {
                "ai_tech": ["AI", "machine learning", "automation"]
            }
        },
        "current_cluster_name": "ai_tech"
    }
    
    print("🔧 Setting up workflow execution...")
    print(f"   🎯 Target cluster: {inputs['current_cluster_name']}")
    print(f"   🏷️  Search terms: {inputs['search_clusters']['clusters']['ai_tech']}")
    print()
    
    # Mock the tool builders to return our mock instances
    with patch('core.frameworks.langgraph.node_types.tool_nodes.wrappers.rss_fetcher_tool.RSSParserTool', return_value=mock_fetcher), \
         patch('core.frameworks.langgraph.node_types.tool_nodes.wrappers.rss_cleaner_tool.RSSCleanerTool', return_value=mock_cleaner), \
         patch('core.frameworks.langgraph.node_types.tool_nodes.wrappers.rss_parser_tool.RSSParserTool', return_value=mock_parser), \
         patch('core.frameworks.langgraph.node_types.tool_nodes.wrappers.filter_tool.GenericFilterTool', return_value=mock_filter):
        
        # Initialize the workflow runner with temporary database
        db_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as tmp_db:
                db_path = tmp_db.name
            
            runner = LGRunnerV2(db_path=db_path)
            
            print("🔄 Executing workflow...")
            print("-" * 60)
            
            # Execute the workflow
            final_state = await runner.run(
                workflow_name="rss_final",
                inputs=inputs,
                thread_id="test-rss-final-001"
            )
            
            print("-" * 60)
            print("✅ Workflow execution completed!")
            print()
            
            # Extract and show exactly what the summarizer outputs
            print("🔍 [SUMMARIZER OUTPUT]:")
            print("=" * 60)
            
            # Check the scratch section where agent outputs are stored
            if "scratch" in final_state and "summarize_articles" in final_state["scratch"]:
                summarizer_result = final_state["scratch"]["summarize_articles"]["result"]
                print("✅ SUMMARIZER RESULT FOUND:")
                print()
                
                # Show the actual summary content
                if "articleclustersummarizer_v2_output" in summarizer_result:
                    summary = summarizer_result["articleclustersummarizer_v2_output"]
                    print("📝 SUMMARY CONTENT:")
                    print("-" * 40)
                    print(summary)
                    print("-" * 40)
                else:
                    print("❌ No summary content found in summarizer output")
                    print(f"Available keys: {list(summarizer_result.keys())}")
                
                # Show metadata
                if "articleclustersummarizer_v2_metadata" in summarizer_result:
                    metadata = summarizer_result["articleclustersummarizer_v2_metadata"]
                    print(f"\n📊 METADATA: {metadata}")
                
                # Show artifacts
                if "articleclustersummarizer_v2_artifacts" in summarizer_result:
                    artifacts = summarizer_result["articleclustersummarizer_v2_artifacts"]
                    print(f"\n🎨 ARTIFACTS: {list(artifacts.keys())}")
                    if "summary_md" in artifacts:
                        print("✅ Summary also found in artifacts")
                
            else:
                print("❌ NO SUMMARIZER OUTPUT FOUND")
                print("Available keys in final_state:")
                for key in final_state.keys():
                    print(f"   - {key}")
            
            print()
            
            return final_state
            
        except Exception as e:
            print(f"❌ Workflow execution failed: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            # Clean up temporary database file
            try:
                if db_path:
                    os.unlink(db_path)
            except:
                pass


if __name__ == "__main__":
    # Run the test
    result = asyncio.run(test_rss_final_workflow())
    
    if result:
        print("\n🎉 Test completed successfully!")
    else:
        print("\n💥 Test failed!")
        sys.exit(1)
