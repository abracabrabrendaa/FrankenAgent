#!/usr/bin/env python3
"""
RSS Parser Tool - Enhanced RSS feed processing with clustering and filtering
EXACT replica of RSSParserAgent_v2 logic
"""

import asyncio
import json
import aiohttp
import feedparser
import urllib.parse
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)
from core.memory.enhanced_memory import EnhancedMemory


def build_rss_parser_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the RSS parser tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "fetch_all")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """RSS parser tool execution"""
        try:
            # Create RSS parser tool instance
            tool = RSSParserTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "fetch_all":
                result = await tool.fetch_all(inputs)
            elif operation == "fetch_specific":
                result = await tool.fetch_specific(inputs)
            elif operation == "process_with_clusters":
                result = await tool.process_with_clusters(inputs)
            elif operation == "clear_memory":
                tool.clear_memory()
                result = {"status": "success", "message": "Memory cleared"}
            elif operation == "get_memory_stats":
                result = tool.get_memory_stats()
            else:
                result = {"status": "error", "message": f"Unknown operation: {operation}"}
            
            return result
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "operation": operation
            }
    
    return run


class RSSParserTool:
    """Enhanced RSS feed processing tool with clustering and filtering capabilities
    EXACT replica of RSSParserAgent_v2 logic"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        if config is not None:
            self.relevance_threshold = config.get("relevance_threshold", 3.0)
            self.max_articles_per_cluster = config.get("max_articles_per_cluster", 30)
            self.max_total_articles = config.get("max_total_articles", 8)
        else:
            self.relevance_threshold = 3.0
            self.max_articles_per_cluster = 30
            self.max_total_articles = 8
        
        # Initialize memory system for deduplication
        self.memory = self._initialize_memory()
    
    def _initialize_memory(self) -> EnhancedMemory:
        """Initialize memory system for article deduplication"""
        try:
            # Use the RSS parser agent's memory directory for consistency
            # This ensures the tool can access the same memory as the old agent
            memory = EnhancedMemory("rssparseragent_v2")
            return memory
        except Exception as e:
            raise
    
    async def fetch_all(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch all RSS feeds - simple implementation"""
        config_path = data.get("config_path", "config/rss_feeds.json")
        
        try:
            # Load RSS config
            with open(config_path, 'r') as f:
                rss_config = json.load(f)
            
            # Get enabled feeds
            enabled_feeds = [feed for feed in rss_config["rss_feeds"] if feed.get("enabled", True)]
            
            if not enabled_feeds:
                return {"rss_entries": []}
            
            # Fetch feeds concurrently
            async with aiohttp.ClientSession() as session:
                tasks = [self._fetch_feed(session, feed) for feed in enabled_feeds]
                results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine all entries
            all_entries = []
            for result in results:
                if isinstance(result, list):
                    all_entries.extend(result)
            
            return {"rss_entries": all_entries}
            
        except Exception as e:
            return {"rss_entries": [], "error": str(e)}
    
    async def fetch_specific(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch a specific RSS feed"""
        feed_name = data.get("feed_name")
        if not feed_name:
            raise ValueError("feed_name is required")
        
        # For now, just return empty - can implement if needed
        return {"rss_entries": []}
    
    async def process_with_clusters(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process RSS entries with search clusters for relevance scoring
        EXACT replica of RSSParserAgent_v2._run method"""

        
        # Check for pre-parsed entries first (support both rss_entries and articles)
        rss_entries = data.get("rss_entries")
        articles = data.get("articles")
        feed_url = data.get("feed_url")
        

        
        # Extract all clusters and their keywords
        clusters = {}
        if "search_clusters" in data:
            search_clusters = data.get("search_clusters", {})
            clusters = search_clusters.get("clusters", {})
        else:
            return {"tagged_articles": [], "error": "No search_clusters provided"}

        if rss_entries:
            # Use pre-parsed entries (already cleaned by adapter)
            entries = rss_entries
            source_url = data.get("source_url", "unknown")




        elif articles:
            # Use articles from article store
            entries = articles
            source_url = data.get("source_url", "article_store")


        elif feed_url and self._validate_url(feed_url):
            # Fetch and parse RSS feed (existing behavior)

            parsed_feed = feedparser.parse(feed_url)
            if parsed_feed.bozo:
                print(f"❌ RSS parse error: {parsed_feed.bozo_exception}")
                return {"tagged_articles": [], "error": f"Parse error: {parsed_feed.bozo_exception}"}
            entries = parsed_feed.entries
            source_url = feed_url

        else:

            return {"tagged_articles": [], "error": "Invalid or missing feed_url, rss_entries, or articles"}



        # FIRST PASS: Filter out entries with empty summaries to prevent downstream crashes
        filtered_entries = []
        skipped_count = 0
        
        for i, entry in enumerate(entries):
            
            # Check for required fields
            if not entry.get("title") or not entry.get("link"):
                skipped_count += 1
                continue
            
            # Check for empty summary - handle various formats
            summary = entry.get("summary", "")
            
            # Handle case where summary might be a list or None
            if isinstance(summary, list):
                # Convert list elements to strings and join
                summary_parts = []
                for item in summary:
                    if isinstance(item, str):
                        summary_parts.append(item)
                    else:
                        summary_parts.append(str(item))
                summary = " ".join(summary_parts) if summary_parts else ""
            elif summary is None:
                summary = ""
            
            # Check if summary is empty or only whitespace
            if not summary or not summary.strip():
                skipped_count += 1
                continue
                
            # Additional validation: check if summary has meaningful content
            if len(summary.strip()) < 10:  # Very short summaries might be ads
                skipped_count += 1
                continue
                
            filtered_entries.append(entry)
        
        print(f"   - Valid entries remaining: {len(filtered_entries)}")
        
        if len(filtered_entries) == 0:
            return {
                "tagged_articles": [],
                "relevance_log": [],
                "feed_url": source_url,
                "total_articles_processed": 0,
                "articles_per_cluster": {},
                "total_relevant_articles": 0
            }

        # SECOND PASS: Score the filtered entries
        top_articles_per_cluster = {cluster_name: [] for cluster_name in clusters.keys()}
        relevance_log = []

        # Process each filtered entry against all clusters

        
        for i, entry in enumerate(filtered_entries):

            # Score against each cluster
            for cluster_name, keywords in clusters.items():
                score = self._calculate_score(entry, keywords)
                
                # Log relevance for debugging
                relevance_log.append({
                    "cluster": cluster_name,
                    "title": entry["title"],
                    "score": score,
                    "link": entry["link"]
                })

                if score >= self.relevance_threshold:
                    article_data = {
                        "title": entry["title"],
                        "summary": entry.get("summary", ""),
                        "link": entry["link"],
                        "published": entry.get("published", ""),
                        "cluster": cluster_name,
                        "score": score,
                        "index": i  # Store the index for ID mapping
                    }
                    
                    # Add to cluster's top articles
                    top_articles_per_cluster[cluster_name].append(article_data)

        # Limit to top 30 per cluster
        for cluster_name in top_articles_per_cluster:
            top_articles_per_cluster[cluster_name] = sorted(
                top_articles_per_cluster[cluster_name], 
                key=lambda x: x["score"], 
                reverse=True
            )[:self.max_articles_per_cluster]
        
        # Add scoring summary
        for cluster_name in clusters.keys():
            pass  # Summary calculation removed as it was unused

        # THIRD PASS: Memory check on scored articles
        print(f"🧠 Checking memory for scored articles...")
        for cluster_name, articles in top_articles_per_cluster.items():
            fresh_articles = []
            for article in articles:
                # Enhanced duplicate detection: check title, link, and partial title
                is_seen = self._check_if_article_seen(article)
                if not is_seen:
                    fresh_articles.append(article)
                else:
                    print(f"⏭️  Already seen: {article['title'][:50]}...")
            top_articles_per_cluster[cluster_name] = fresh_articles
            print(f"🧠 {cluster_name}: {len(fresh_articles)} fresh articles from {len(articles)} scored")

        # FOURTH PASS: Select top N total from all fresh articles
        all_fresh_articles = []
        for cluster_name, articles in top_articles_per_cluster.items():
            all_fresh_articles.extend(articles)

        if all_fresh_articles:
            for i, article in enumerate(all_fresh_articles):
                print(f"   {i+1}. Score: {article.get('score', 'NO_SCORE')} | Title: {article.get('title', 'NO_TITLE')[:60]}...")

        # Sort by score and take top N
        top_articles = sorted(all_fresh_articles, key=lambda x: x["score"], reverse=True)[:self.max_total_articles]
        print(f"🔍 Selected top {self.max_total_articles} articles from {len(all_fresh_articles)} fresh articles")
        
        print(f"🔍 DEBUG: Final top {self.max_total_articles} articles selected:")
        for i, article in enumerate(top_articles):
            print(f"   {i+1}. Score: {article.get('score', 'NO_SCORE')} | Cluster: {article.get('cluster', 'NO_CLUSTER')} | Title: {article.get('title', 'NO_TITLE')[:60]}...")

        # FIFTH PASS: Create tagged article IDs from top N
        tagged_article_ids = []
        articles_per_cluster = {}
        
        for article in top_articles:
            # Use the index to create the sequential article ID
            article_id = f"article_{article['index']:04d}"
            cluster_name = article["cluster"]
            
            tagged_article_ids.append({
                "article_id": article_id,
                "cluster_tags": [cluster_name],  # Single cluster tag
                "cluster_scores": {cluster_name: article["score"]}
            })
            
            # Count articles per cluster
            articles_per_cluster[cluster_name] = articles_per_cluster.get(cluster_name, 0) + 1

        print("📊 Processing complete:")
        print(f"   - Total articles processed: {len(filtered_entries)} (filtered from {len(entries)} total)")
        print(f"   - Total relevant article IDs found: {len(tagged_article_ids)}")
        for cluster_name, count in articles_per_cluster.items():
            print(f"   - {cluster_name}: {count} articles")

        # SIXTH PASS: Mark selected articles as seen in memory
        print("🧠 Marking articles as seen in memory...")
        for article in top_articles:
            # Mark as seen in memory
            self.memory.store("seen_articles", {
                "title": article["title"],
                "link": article["link"],
                "seen_at": datetime.now().isoformat()
            })

        # Build result - only emit declared outputs (no pass-through)
        result = {
            "tagged_articles": tagged_article_ids,
            "total_entries": len(entries),
            "tagged_count": len(tagged_article_ids),
            "clusters_processed": list(clusters.keys()),
            "current_cluster_name": data.get("current_cluster_name", "ai_tech"),
            "filtered_entries": filtered_entries,
            "total_relevant_articles": len(tagged_article_ids),
            "rss_entries": data.get("rss_entries", []),  # Pass through from input
            "total_articles_processed": len(filtered_entries),
            "feed_url": source_url,
            "relevance_log": relevance_log,
            "articles_per_cluster": articles_per_cluster,
            "search_clusters": data.get("search_clusters", {})  # Pass through from input
        }
        
        
        return result
    
    def _validate_url(self, url: str) -> bool:
        """EXACT replica of RSSParserAgent_v2._validate_url"""
        try:
            parsed = urllib.parse.urlparse(url)
            return all([parsed.scheme, parsed.netloc])
        except:
            return False

    def _calculate_score(self, entry: Dict[str, Any], keywords: List[str]) -> float:
        """EXACT replica of RSSParserAgent_v2._calculate_score - Calculate absolute relevance score"""
        if not keywords:
            print("⚠️  No keywords provided for scoring")
            return 0.0
        
        # Extract title and summary from the entry
        title = entry.get('title', '')
        summary = entry.get('summary', '')
        
        title_lower = title.lower()
        summary_lower = summary.lower()
        
        title_matches = 0
        summary_matches = 0
        matched_keywords = []
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            
            # Use word boundary matching to avoid substring false positives
            import re
            
            # Create word boundary pattern for the keyword
            # This ensures we match whole words, not substrings
            word_pattern = r'\b' + re.escape(keyword_lower) + r'\b'
            
            # Title matches worth 3x summary matches
            if re.search(word_pattern, title_lower):
                title_matches += 1
                matched_keywords.append(f"title:{keyword}")
            elif re.search(word_pattern, summary_lower):
                summary_matches += 1
                matched_keywords.append(f"summary:{keyword}")
        
        # Calculate absolute score (no division by keyword count)
        total_score = (title_matches * 3.0) + summary_matches
        
        # Research article bonus: Give +2 points to research sources
        research_bonus = self._get_research_bonus(entry)
        if research_bonus > 0:
            total_score += research_bonus
            matched_keywords.append(f"research_bonus:+{research_bonus}")
        
        # Fluff content penalty: Subtract points for low-quality content
        fluff_penalty = self._get_fluff_penalty(entry)
        if fluff_penalty > 0:
            total_score -= fluff_penalty
            matched_keywords.append(f"fluff_penalty:-{fluff_penalty}")
        
        # Debug logging removed for cleaner output
        
        return total_score

    def _get_research_bonus(self, entry: Dict[str, Any]) -> float:
        """Give bonus points to research articles from academic sources"""
        feed_name = entry.get('feed_name', '').lower()
        link = entry.get('link', '').lower()
        title = entry.get('title', '').lower()
        
        # ARXIV GETS MAXIMUM PRIORITY - +5 points
        if 'arxiv' in feed_name or 'arxiv.org' in link or 'arxiv:' in title:
            return 5.0
        
        # High-priority research sources get +3 points
        high_priority_research = [
            'nature', 'science', 'quantamagazine', 'ieee_spectrum'
        ]
        
        # Medium-priority research sources get +2 points
        medium_priority_research = [
            'mit_tech_review'  # High-quality but not pure research
        ]
        
        # Check feed name
        for source in high_priority_research:
            if source in feed_name:
                return 3.0
        
        for source in medium_priority_research:
            if source in feed_name:
                return 2.0
        
        # Check URL patterns for research indicators
        research_url_patterns = [
            'nature.com', 'science.org', 'quantamagazine.org', 
            'spectrum.ieee.org', 'pubmed.ncbi.nlm.nih.gov', 'scholar.google.com',
            'researchgate.net', 'academia.edu', 'springer.com', 'elsevier.com'
        ]
        
        for pattern in research_url_patterns:
            if pattern in link:
                return 3.0
        
        # Check title patterns for research indicators
        research_title_patterns = [
            'doi:', 'preprint', 'peer review', 'journal', 'conference',
            'proceedings', 'abstract', 'methodology', 'experiment', 'study',
            'research', 'analysis', 'findings', 'results', 'conclusion'
        ]
        
        for pattern in research_title_patterns:
            if pattern in title:
                return 2.0
        
        return 0.0

    def _get_fluff_penalty(self, entry: Dict[str, Any]) -> float:
        """Subtract points for fluff content and low-quality articles"""
        title = entry.get('title', '').lower()
        summary = entry.get('summary', '').lower()
        feed_name = entry.get('feed_name', '').lower()
        
        # High penalty fluff indicators (subtract 3-5 points)
        high_penalty_patterns = [
            'video friday', 'spot\'s got talent', 'teens\' innovations', 'career growth',
            'book review', 'movie review', 'game review', 'product review',
            'lifestyle', 'entertainment', 'celebrity', 'gossip', 'rumor',
            'clickbait', 'you won\'t believe', 'shocking', 'amazing trick',
            'sponsored', 'advertisement', 'promoted', 'paid content'
        ]
        
        # Medium penalty fluff indicators (subtract 1-2 points)
        medium_penalty_patterns = [
            'how to', 'tips', 'tricks', 'hacks', 'life hack', 'quick fix',
            'beginner\'s guide', 'getting started', 'introduction to',
            'opinion', 'editorial', 'commentary', 'think piece',
            'roundup', 'weekly roundup', 'monthly roundup', 'best of',
            'top 10', 'top 5', 'list of', 'ranking', 'comparison'
        ]
        
        # Check title and summary for fluff patterns
        text_to_check = f"{title} {summary}"
        
        for pattern in high_penalty_patterns:
            if pattern in text_to_check:
                return 4.0  # High penalty
        
        for pattern in medium_penalty_patterns:
            if pattern in text_to_check:
                return 2.0  # Medium penalty
        
        # Penalty for very short titles (likely clickbait)
        if len(title.strip()) < 20:
            return 1.0
        
        # Penalty for titles with excessive punctuation (clickbait indicator)
        import re
        if re.search(r'[!?]{2,}', title):
            return 1.0
        
        # Penalty for titles with numbers that aren't technical (likely listicles)
        if re.search(r'\b(top|best|worst|amazing|incredible|shocking)\s+\d+', title):
            return 2.0
        
        return 0.0

    def _check_if_article_seen(self, article: Dict[str, Any]) -> bool:
        """EXACT replica of RSSParserAgent_v2._check_if_article_seen - Enhanced duplicate detection"""
        title = article.get("title", "")
        link = article.get("link", "")
        
        # 1. Exact title match (primary check)
        title_results = self.memory.search("seen_articles", title)
        if title_results:
            return True
        
        # 2. Exact link match (backup check)
        link_results = self.memory.search("seen_articles", link)
        if link_results:
            return True
        
        # 3. Partial title match for edge cases (more generous)
        # Take first 3 significant words from title
        title_words = [word for word in title.split() if len(word) > 3][:3]
        for word in title_words:
            partial_results = self.memory.search("seen_articles", word)
            if partial_results:
                # Additional check: verify it's actually the same article
                for result in partial_results:
                    result_title = result.get("data", {}).get("title", "")
                    if title.lower() in result_title.lower() or result_title.lower() in title.lower():
                        return True
        
        return False

    def clear_memory(self):
        """Clear the memory cache (useful for testing or resetting)"""
        try:
            # Clear the seen_articles data by overwriting with empty data
            # Note: This is a simple approach - in production you might want more sophisticated clearing
            self.memory.store("seen_articles", {"cleared": True, "cleared_at": datetime.now().isoformat()})
        except Exception:
            pass
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics for debugging"""
        try:
            # Get seen articles count
            seen_articles = self.memory.search_data("seen_articles")
            
            # Get memory directory info
            memory_dir = Path("data/rssparseragent_v2")
            
            return {
                "seen_articles_count": len(seen_articles),
                "memory_dir": str(memory_dir),
                "memory_exists": memory_dir.exists()
            }
        except Exception as e:
            return {
                "error": str(e),
                "memory_dir": "data/rssparseragent_v2"
            }
    
    async def _fetch_feed(self, session: aiohttp.ClientSession, feed: Dict[str, Any]) -> list:
        """Fetch a single RSS feed"""
        try:
            async with session.get(feed["url"]) as response:
                if response.status == 200:
                    content = await response.text()
                    feed_data = feedparser.parse(content)
                    
                    entries = []
                    for entry in feed_data.entries[:50]:  # Limit to 50 entries
                        entries.append({
                            "title": entry.get("title", ""),
                            "link": entry.get("link", ""),
                            "summary": entry.get("summary", ""),
                            "published": entry.get("published", ""),
                            "feed_name": feed["name"],
                            "fetched_at": datetime.now().isoformat()
                        })
                    
                    return entries
                else:
                    return []
        except Exception:
            return []


# Module-level registration (executes on import)
get_workflow_task_registry().register("rss_parser_tool", build_rss_parser_tool)
