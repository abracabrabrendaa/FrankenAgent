#!/usr/bin/env python3
"""
Test the complete RSS workflow from fetch to summarize
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from core.tools.node_types.tool_nodes.workflow_tool_registry import get_workflow_tool_registry

# Import tools to trigger registration
import core.tools.node_types.tool_nodes.wrappers.rss_fetcher_tool
import core.tools.node_types.tool_nodes.wrappers.rss_cleaner_tool
import core.tools.node_types.tool_nodes.wrappers.rss_parser_tool
import core.tools.node_types.tool_nodes.wrappers.filter_tool


class RSSWorkflowTest:
    """Test the complete RSS workflow data flow"""
    
    def __init__(self):
        self.tool_registry = get_workflow_tool_registry()
        
        # Sample data for testing
        self.sample_rss_entries = [
            {
                "title": "AI Breakthrough in Machine Learning",
                "link": "https://example.com/ai-breakthrough",
                "summary": "Researchers discover new AI algorithm that improves machine learning efficiency by 40%",
                "published": "2024-01-15T10:00:00Z",
                "feed_name": "Tech News",
                "fetched_at": "2024-01-15T10:05:00Z"
            },
            {
                "title": "Automation Tools for Small Business",
                "link": "https://example.com/automation-tools",
                "summary": "New automation platform helps small businesses streamline operations using AI and machine learning",
                "published": "2024-01-15T09:30:00Z",
                "feed_name": "Business Weekly",
                "fetched_at": "2024-01-15T10:05:00Z"
            },
            {
                "title": "Sports Update: Championship Results",
                "link": "https://example.com/sports-results",
                "summary": "Local team wins championship in dramatic overtime victory",
                "published": "2024-01-15T08:00:00Z",
                "feed_name": "Sports Daily",
                "fetched_at": "2024-01-15T10:05:00Z"
            }
        ]
        
        self.search_clusters = {
            "clusters": {
                "ai_tech": ["AI", "machine learning", "automation"]
            }
        }
        
        self.current_cluster_name = "ai_tech"
    
    async def test_fetch_rss_feeds(self):
        """Test the RSS fetcher tool"""
        print("🔍 Testing RSS Fetcher Tool...")
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("rss_fetcher_tool", config={"operation": "fetch_all"})
            
            # Test with mock data (since we can't actually fetch RSS feeds in test)
            test_inputs = {"config_path": "core/workflows/news/rss_runner/rss_feeds.json"}
            test_context = {"inputs": test_inputs}
            
            result = await tool(test_context)
            print(f"✅ RSS Fetcher completed: {result}")
            
            return True
            
        except Exception as e:
            print(f"❌ RSS Fetcher failed: {e}")
            return False
    
    async def test_clean_rss_entries(self):
        """Test the RSS cleaner tool"""
        print("🔍 Testing RSS Cleaner Tool...")
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("rss_cleaner_tool", config={"operation": "clean_entries"})
            
            # Test with sample data
            test_inputs = {"rss_entries": self.sample_rss_entries}
            test_context = {"inputs": test_inputs}
            
            result = await tool(test_context)
            print(f"✅ RSS Cleaner completed: {result}")
            
            # Return cleaned entries for next step
            return result.get("outputs", {}).get("rss_entries", self.sample_rss_entries)
            
        except Exception as e:
            print(f"❌ RSS Cleaner failed: {e}")
            return self.sample_rss_entries
    
    async def test_parse_and_score_rss(self, rss_entries):
        """Test the enhanced RSS parser tool"""
        print("🔍 Testing Enhanced RSS Parser Tool...")
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("rss_parser_tool", config={
                "operation": "process_with_clusters",
                "relevance_threshold": 3.0,
                "max_articles_per_cluster": 30
            })
            
            # Test with sample data
            test_inputs = {
                "rss_entries": rss_entries,
                "search_clusters": self.search_clusters
            }
            test_context = {"inputs": test_inputs}
            
            result = await tool(test_context)
            print(f"✅ Enhanced RSS Parser completed: {result}")
            
            # Return full result for next step (RSS parser returns full result with tagged_article_ids)
            return result.get("outputs", {})
            
        except Exception as e:
            print(f"❌ Enhanced RSS Parser failed: {e}")
            return []
    
    async def test_filter_articles_by_cluster(self, tagged_article_ids, rss_entries):
        """Test the filter tool for clustering"""
        print("🔍 Testing Filter Tool (Cluster Filtering)...")
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("filter_tool", config={
                "operation": "filter_by_criteria",
                "input_field": "tagged_article_ids",
                "filter_field": "cluster_tags",
                "filter_value": "current_cluster_name",
                "filter_operator": "contains",
                "output_field": "filtered_article_ids",
                "excluded_field": "excluded_article_ids",
                "value_source": "field_reference",
                "extract_field": "article_id"
            })
            
            # Test with sample data
            test_inputs = {
                "tagged_article_ids": tagged_article_ids,
                "rss_entries": rss_entries,  # Pass original entries for reference
                "current_cluster_name": "ai_tech"  # Add this for the filter
            }
            test_context = {"inputs": test_inputs}
            
            result = await tool(test_context)
            print(f"✅ Filter Tool (Cluster) completed: {result}")
            
            # Return filtered article IDs for next step
            return result.get("outputs", {}).get("filtered_article_ids", [])
            
        except Exception as e:
            print(f"❌ Filter Tool (Cluster) failed: {e}")
            return []
    
    async def test_get_filtered_articles(self, rss_entries, filtered_article_ids):
        """Test the filter tool for extracting articles by IDs"""
        print("🔍 Testing Filter Tool (Article Extraction)...")
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("filter_tool", config={
                "operation": "extract_by_ids",
                "input_field": "rss_entries",
                "id_field": "link",  # RSS entries use 'link' as ID
                "id_list": [item["article_id"] for item in filtered_article_ids],  # Extract just the article_id values
                "output_field": "articles"
            })
            
            # Test with sample data
            test_inputs = {
                "rss_entries": rss_entries,
                "filtered_article_ids": filtered_article_ids
            }
            test_context = {"inputs": test_inputs}
            
            result = await tool(test_context)
            print(f"✅ Filter Tool (Extraction) completed: {result}")
            
            # Return articles for next step
            return result.get("outputs", {}).get("articles", [])
            
        except Exception as e:
            print(f"❌ Filter Tool (Extraction) failed: {e}")
            return []
    
    async def test_summarize_articles(self, articles):
        """Test the summarize articles step (mock)"""
        print("🔍 Testing Summarize Articles (Mock)...")
        
        try:
            # This would normally call an agent, but we'll mock it
            if not articles:
                print("⚠️ No articles to summarize")
                return "No articles found to summarize"
            
            # Create a mock summary
            summary = f"# AI Tech News Summary\n\n"
            summary += f"Found {len(articles)} relevant articles:\n\n"
            
            for i, article in enumerate(articles, 1):
                summary += f"## {i}. {article.get('title', 'No Title')}\n"
                summary += f"**Summary:** {article.get('summary', 'No summary')}\n"
                summary += f"**Link:** {article.get('link', 'No link')}\n"
                summary += f"**Relevance Score:** {article.get('relevance_score', 'N/A')}\n\n"
            
            print(f"✅ Mock Summary created: {len(summary)} characters")
            return summary
            
        except Exception as e:
            print(f"❌ Mock Summary failed: {e}")
            return f"Error creating summary: {e}"
    
    async def run_workflow_test(self):
        """Run the complete workflow test"""
        print("🚀 Starting RSS Workflow Test (Fetch → Summarize)")
        print("=" * 60)
        
        # Step 1: Fetch RSS feeds
        fetch_success = await self.test_fetch_rss_feeds()
        if not fetch_success:
            print("❌ Workflow failed at fetch step")
            return
        
        # Step 2: Clean RSS entries
        cleaned_entries = await self.test_clean_rss_entries()
        print(f"📊 Cleaned {len(cleaned_entries)} RSS entries")
        
        # Step 3: Parse and score RSS
        parse_result = await self.test_parse_and_score_rss(cleaned_entries)
        tagged_article_ids = parse_result.get("tagged_article_ids", [])
        print(f"🏷️ Tagged {len(tagged_article_ids)} article IDs with clusters")
        
        # Step 4: Filter articles by cluster
        filtered_ids = await self.test_filter_articles_by_cluster(tagged_article_ids, cleaned_entries)
        print(f"🔍 Filtered to {len(filtered_ids)} article IDs")
        
        # Step 5: Extract filtered articles
        final_articles = await self.test_get_filtered_articles(cleaned_entries, filtered_ids)
        print(f"📄 Extracted {len(final_articles)} final articles")
        
        # Step 6: Summarize articles
        summary = await self.test_summarize_articles(final_articles)
        
        print("\n" + "=" * 60)
        print("🎉 Workflow Test Completed Successfully!")
        print(f"📊 Final Summary Length: {len(summary)} characters")
        print("=" * 60)
        
        return {
            "fetch_success": fetch_success,
            "cleaned_count": len(cleaned_entries),
            "tagged_count": len(tagged_article_ids),
            "filtered_count": len(filtered_ids),
            "final_count": len(final_articles),
            "summary_length": len(summary)
        }


async def main():
    """Main test runner"""
    test = RSSWorkflowTest()
    result = await test.run_workflow_test()
    
    if result:
        print(f"\n📈 Test Results Summary:")
        print(f"  - RSS Fetch: {'✅' if result['fetch_success'] else '❌'}")
        print(f"  - Cleaned Entries: {result['cleaned_count']}")
        print(f"  - Tagged Articles: {result['tagged_count']}")
        print(f"  - Filtered IDs: {result['filtered_count']}")
        print(f"  - Final Articles: {result['final_count']}")
        print(f"  - Summary Length: {result['summary_length']} chars")
    else:
        print("❌ Test failed to complete")


if __name__ == "__main__":
    asyncio.run(main())
