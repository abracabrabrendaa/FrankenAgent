"""
Article Store for managing article data with ID-based access.

This module provides a simple in-memory store for articles that allows
workflow nodes to pass lightweight IDs instead of full article data.
"""

from typing import Dict, Any, List, Optional
from core.tools.logging.core.decorators import log_tool_use
from core.tools.logging.core.manager import get_logger
from datetime import datetime


class ArticleStore:
    """
    In-memory store for articles with ID-based access.
    
    This class provides a simple way to store article data and retrieve
    it by unique IDs, allowing workflow state to be lightweight while
    maintaining access to full article data.
    """
    
    _instance = None
    
    def __new__(cls):
        """Singleton pattern to ensure only one store instance exists."""
        if cls._instance is None:
            cls._instance = super(ArticleStore, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize an empty article store."""
        if self._initialized:
            return
            
        self.store: Dict[str, Dict[str, Any]] = {}
        self.counter: int = 0
        self.created_at: datetime = datetime.now()
        self._initialized = True
    
    @log_tool_use("article_store")
    def add_article(self, article_data: Dict[str, Any]) -> str:
        """
        Add an article to the store and return its unique ID.
        
        Args:
            article_data: Dictionary containing article information
                         (title, summary, link, etc.)
        
        Returns:
            str: Unique article ID (format: article_XXXX)
        """
        article_id = f"article_{self.counter:04d}"
        self.store[article_id] = article_data
        self.counter += 1
        
        get_logger().emit("debug", message="Article added to store", category="article_store", 
                  article_id=article_id, title=article_data.get("title", "Unknown"))
        
        return article_id
    
    @log_tool_use("article_store")
    def add_articles(self, articles: List[Dict[str, Any]]) -> List[str]:
        """
        Add multiple articles to the store and return their IDs.
        
        Args:
            articles: List of article dictionaries
        
        Returns:
            List[str]: List of unique article IDs
        """
        get_logger().emit("debug", message="Adding multiple articles to store", category="article_store", 
                  article_count=len(articles))
        
        article_ids = []
        for article in articles:
            article_id = self.add_article(article)
            article_ids.append(article_id)
        
        get_logger().emit("debug", message="Multiple articles added to store", category="article_store", 
                  added_count=len(article_ids), total_articles=len(self.store))
        
        return article_ids
    
    def get_article(self, article_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve an article by its ID.
        
        Args:
            article_id: The unique ID of the article
        
        Returns:
            Optional[Dict[str, Any]]: Article data or None if not found
        """
        article = self.store.get(article_id)
        if article is None:
            get_logger().emit("debug", message="Article not found", category="article_store", article_id=article_id)
        return article
    
    @log_tool_use("article_store")
    def get_articles(self, article_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Retrieve multiple articles by their IDs.
        
        Args:
            article_ids: List of article IDs
        
        Returns:
            List[Dict[str, Any]]: List of article data (None for missing IDs)
        """
        get_logger().emit("debug", message="Retrieving multiple articles", category="article_store", 
                  requested_count=len(article_ids))
        
        articles = []
        for article_id in article_ids:
            article = self.get_article(article_id)
            articles.append(article)
        
        found_count = len([a for a in articles if a is not None])
        get_logger().emit("debug", message="Articles retrieved", category="article_store", 
                  requested_count=len(article_ids), found_count=found_count)
        
        return articles
    
    def get_valid_articles(self, article_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Retrieve multiple articles by their IDs, filtering out None values.
        
        Args:
            article_ids: List of article IDs
        
        Returns:
            List[Dict[str, Any]]: List of valid article data (no None values)
        """
        articles = []
        for article_id in article_ids:
            article = self.get_article(article_id)
            if article is not None:
                articles.append(article)
        return articles
    
    def has_article(self, article_id: str) -> bool:
        """
        Check if an article exists in the store.
        
        Args:
            article_id: The unique ID of the article
        
        Returns:
            bool: True if article exists, False otherwise
        """
        return article_id in self.store
    
    def get_all_article_ids(self) -> List[str]:
        """
        Get all article IDs in the store.
        
        Returns:
            List[str]: List of all article IDs
        """
        return list(self.store.keys())
    
    @log_tool_use("article_store")
    def get_store_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the article store.
        
        Returns:
            Dict[str, Any]: Statistics including count, created_at, etc.
        """
        stats = {
            "total_articles": len(self.store),
            "counter": self.counter,
            "created_at": self.created_at.isoformat(),
            "store_size_bytes": len(str(self.store))
        }
        
        get_logger().emit("debug", message="Store statistics retrieved", category="article_store", stats=stats)
        
        return stats
    
    @log_tool_use("article_store")
    def clear(self) -> None:
        """Clear all articles from the store and reset the counter."""
        previous_count = len(self.store)
        self.store.clear()
        self.counter = 0
        self.created_at = datetime.now()
        
        get_logger().emit("debug", message="Store cleared", category="article_store", 
                  previous_count=previous_count, current_count=0)
    
    def __len__(self) -> int:
        """Return the number of articles in the store."""
        return len(self.store)
    
    def __contains__(self, article_id: str) -> bool:
        """Check if an article ID exists in the store."""
        return article_id in self.store 