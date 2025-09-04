#!/usr/bin/env python3
"""
Validate Scraping Value Analysis
Compare Serper snippet data vs. ScrapeGraph extracted data to determine actual value gained.
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Any, Set
from collections import defaultdict

class ScrapingValueAnalyzer:
    def __init__(self):
        self.serper_files = [
            "crew_core/serper_test_results_20250722_113857.json",
            "crew_core/serper_test_results_20250722_113939.json", 
            "crew_core/serper_test_results_20250722_114750.json",
            "crew_core/serper_test_results_20250722_114907.json"
        ]
        self.scrapegraph_files = [
            "comprehensive_scrapegraph_results_20250722_143424.json",
            "comprehensive_scrapegraph_results_20250722_143500.json"
        ]
    
    def load_serper_data(self) -> Dict[str, Any]:
        """Load and combine all Serper results"""
        all_serper_data = {}
        
        for filename in self.serper_files:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                    all_serper_data.update(data)
                print(f"✅ Loaded {filename}")
            except Exception as e:
                print(f"❌ Error loading {filename}: {e}")
        
        return all_serper_data
    
    def load_scrapegraph_data(self) -> Dict[str, Any]:
        """Load ScrapeGraph results"""
        all_scrapegraph_data = {}
        
        for filename in self.scrapegraph_files:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                    all_scrapegraph_data[filename] = data
                print(f"✅ Loaded {filename}")
            except Exception as e:
                print(f"❌ Error loading {filename}: {e}")
        
        return all_scrapegraph_data
    
    def extract_serper_events(self, serper_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract event information from Serper snippets"""
        events = []
        
        for search_term, result_data in serper_data.items():
            if 'raw_result' not in result_data or 'organic' not in result_data['raw_result']:
                continue
                
            organic_results = result_data['raw_result']['organic']
            
            for result in organic_results:
                url = result.get('link', '')
                title = result.get('title', '')
                snippet = result.get('snippet', '')
                
                # Only process event platform URLs
                if not any(platform in url for platform in ['eventbrite', 'meetup', 'lu.ma']):
                    continue
                
                # Extract date/time/location from snippet
                snippet_data = self._extract_from_snippet(snippet, title)
                
                events.append({
                    "url": url,
                    "title": title,
                    "snippet": snippet,
                    "search_term": search_term,
                    "platform": self._get_platform(url),
                    "date_from_snippet": snippet_data.get('date'),
                    "time_from_snippet": snippet_data.get('time'),
                    "location_from_snippet": snippet_data.get('location'),
                    "has_date_in_snippet": snippet_data.get('date') is not None,
                    "has_time_in_snippet": snippet_data.get('time') is not None,
                    "has_location_in_snippet": snippet_data.get('location') is not None
                })
        
        return events
    
    def extract_scrapegraph_events(self, scrapegraph_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract event information from ScrapeGraph results"""
        events = []
        
        for filename, data in scrapegraph_data.items():
            if 'detailed_results' not in data:
                continue
                
            for result in data['detailed_results']:
                url = result.get('url', '')
                success = result.get('success', False)
                
                if not success:
                    continue
                
                extracted_data = result.get('extracted_data', {})
                raw_result = result.get('raw_result', {})
                
                # Extract data from ScrapeGraph results
                scrapegraph_data = self._extract_from_scrapegraph_result(raw_result, extracted_data)
                
                events.append({
                    "url": url,
                    "platform": result.get('platform', ''),
                    "category": result.get('category', ''),
                    "date_from_scrapegraph": scrapegraph_data.get('date'),
                    "time_from_scrapegraph": scrapegraph_data.get('time'),
                    "location_from_scrapegraph": scrapegraph_data.get('location'),
                    "description_from_scrapegraph": scrapegraph_data.get('description'),
                    "has_date_from_scrapegraph": scrapegraph_data.get('date') is not None,
                    "has_time_from_scrapegraph": scrapegraph_data.get('time') is not None,
                    "has_location_from_scrapegraph": scrapegraph_data.get('location') is not None,
                    "has_description_from_scrapegraph": scrapegraph_data.get('description') is not None
                })
        
        return events
    
    def _extract_from_snippet(self, snippet: str, title: str) -> Dict[str, str | None]:
        """Extract date, time, location from snippet"""
        text = f"{title} {snippet}".lower()
        
        # Date patterns
        date_patterns = [
            r'(\w+ \d{1,2},? \d{4})',  # January 16, 2025
            r'(\w+ \d{1,2})',  # January 16
            r'(\d{1,2}/\d{1,2}/\d{4})',  # 1/16/2025
            r'(\d{4}-\d{2}-\d{2})',  # 2025-01-16
            r'(january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}',  # Month day
        ]
        
        # Time patterns
        time_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:am|pm))',  # 2:30pm
            r'(\d{1,2}\s*(?:am|pm))',  # 2pm
            r'(\d{1,2}:\d{2})',  # 14:30
        ]
        
        # Location patterns
        location_patterns = [
            r'(toronto|mississauga|oakville|gta)',
            r'(\w+ \w+ (?:street|avenue|road|drive))',
            r'(\w+ (?:centre|center|hall|building))',
        ]
        
        # Extract matches
        date = None
        time = None
        location = None
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date = match.group(1)
                break
        
        for pattern in time_patterns:
            match = re.search(pattern, text)
            if match:
                time = match.group(1)
                break
        
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                location = match.group(1)
                break
        
        return {
            "date": date,
            "time": time,
            "location": location
        }
    
    def _extract_from_scrapegraph_result(self, raw_result: Dict, extracted_data: Dict) -> Dict[str, str | None]:
        """Extract data from ScrapeGraph result"""
        # Handle different result structures
        if isinstance(raw_result, dict) and 'content' in raw_result:
            content = raw_result['content']
            
            # Single event
            if isinstance(content, dict):
                return {
                    "date": content.get('date'),
                    "time": content.get('time'),
                    "location": content.get('location'),
                    "description": content.get('description')
                }
            
            # Multiple events
            elif isinstance(content, list):
                if content and isinstance(content[0], dict):
                    return {
                        "date": content[0].get('date'),
                        "time": content[0].get('time'),
                        "location": content[0].get('location'),
                        "description": content[0].get('description')
                    }
        
        return {}
    
    def _get_platform(self, url: str) -> str:
        """Get platform from URL"""
        if 'eventbrite' in url:
            return 'eventbrite'
        elif 'meetup' in url:
            return 'meetup'
        elif 'lu.ma' in url:
            return 'luma'
        else:
            return 'other'
    
    def compare_data_quality(self, serper_events: List[Dict], scrapegraph_events: List[Dict]) -> Dict[str, Any]:
        """Compare data quality between Serper and ScrapeGraph"""
        
        # Create URL mapping for comparison
        serper_by_url = {event['url']: event for event in serper_events}
        scrapegraph_by_url = {event['url']: event for event in scrapegraph_events}
        
        # Find overlapping URLs
        overlapping_urls = set(serper_by_url.keys()) & set(scrapegraph_by_url.keys())
        
        print(f"\n📊 COMPARISON ANALYSIS")
        print("=" * 60)
        print(f"Total Serper events: {len(serper_events)}")
        print(f"Total ScrapeGraph events: {len(scrapegraph_events)}")
        print(f"Overlapping URLs: {len(overlapping_urls)}")
        
        # Analyze overlapping events
        comparison_results = []
        value_gained = 0
        
        for url in overlapping_urls:
            serper_event = serper_by_url[url]
            scrapegraph_event = scrapegraph_by_url[url]
            
            # Compare data availability
            serper_has_date = serper_event.get('has_date_in_snippet', False)
            serper_has_time = serper_event.get('has_time_in_snippet', False)
            serper_has_location = serper_event.get('has_location_in_snippet', False)
            
            scrapegraph_has_date = scrapegraph_event.get('has_date_from_scrapegraph', False)
            scrapegraph_has_time = scrapegraph_event.get('has_time_from_scrapegraph', False)
            scrapegraph_has_location = scrapegraph_event.get('has_location_from_scrapegraph', False)
            scrapegraph_has_description = scrapegraph_event.get('has_description_from_scrapegraph', False)
            
            # Calculate value gained
            date_gained = scrapegraph_has_date and not serper_has_date
            time_gained = scrapegraph_has_time and not serper_has_time
            location_gained = scrapegraph_has_location and not serper_has_location
            description_gained = scrapegraph_has_description
            
            total_gained = sum([date_gained, time_gained, location_gained, description_gained])
            
            if total_gained > 0:
                value_gained += 1
            
            comparison_results.append({
                "url": url,
                "platform": serper_event.get('platform'),
                "title": serper_event.get('title', '')[:50] + "...",
                "serper_has_date": serper_has_date,
                "serper_has_time": serper_has_time,
                "serper_has_location": serper_has_location,
                "scrapegraph_has_date": scrapegraph_has_date,
                "scrapegraph_has_time": scrapegraph_has_time,
                "scrapegraph_has_location": scrapegraph_has_location,
                "scrapegraph_has_description": scrapegraph_has_description,
                "date_gained": date_gained,
                "time_gained": time_gained,
                "location_gained": location_gained,
                "description_gained": description_gained,
                "total_gained": total_gained
            })
        
        # Summary statistics
        total_comparisons = len(comparison_results)
        events_with_value_gained = sum(1 for r in comparison_results if r['total_gained'] > 0)
        
        print(f"\n🎯 VALUE ANALYSIS")
        print(f"Events with value gained from scraping: {events_with_value_gained}/{total_comparisons} ({events_with_value_gained/total_comparisons*100:.1f}%)")
        
        # Platform-specific analysis
        platform_analysis = defaultdict(lambda: {"total": 0, "value_gained": 0})
        for result in comparison_results:
            platform = result['platform']
            platform_analysis[platform]["total"] += 1
            if result['total_gained'] > 0:
                platform_analysis[platform]["value_gained"] += 1
        
        print(f"\n📱 PLATFORM ANALYSIS")
        for platform, stats in platform_analysis.items():
            if stats["total"] > 0:
                percentage = stats["value_gained"] / stats["total"] * 100
                print(f"{platform}: {stats['value_gained']}/{stats['total']} ({percentage:.1f}%)")
        
        # Show high-value examples
        high_value_events = [r for r in comparison_results if r['total_gained'] >= 2]
        print(f"\n💎 HIGH-VALUE EXAMPLES (gained 2+ data points)")
        for event in high_value_events[:5]:
            print(f"  {event['title']}")
            print(f"    Platform: {event['platform']}")
            print(f"    Gained: {event['total_gained']} data points")
            print(f"    URL: {event['url']}")
            print()
        
        return {
            "total_comparisons": total_comparisons,
            "events_with_value_gained": events_with_value_gained,
            "value_gained_percentage": events_with_value_gained/total_comparisons*100 if total_comparisons > 0 else 0,
            "platform_analysis": dict(platform_analysis),
            "high_value_events": high_value_events,
            "detailed_comparison": comparison_results
        }
    
    def analyze_search_term_effectiveness(self, serper_events: List[Dict]) -> Dict[str, Any]:
        """Analyze which search terms are most effective"""
        search_term_stats = defaultdict(lambda: {
            "total_events": 0,
            "events_with_dates": 0,
            "events_with_times": 0,
            "events_with_locations": 0,
            "platforms": defaultdict(int)
        })
        
        for event in serper_events:
            search_term = event['search_term']
            stats = search_term_stats[search_term]
            
            stats["total_events"] += 1
            stats["platforms"][event['platform']] += 1
            
            if event.get('has_date_in_snippet'):
                stats["events_with_dates"] += 1
            if event.get('has_time_in_snippet'):
                stats["events_with_times"] += 1
            if event.get('has_location_in_snippet'):
                stats["events_with_locations"] += 1
        
        # Rank search terms by effectiveness
        ranked_terms = []
        for term, stats in search_term_stats.items():
            if stats["total_events"] > 0:
                date_rate = stats["events_with_dates"] / stats["total_events"]
                time_rate = stats["events_with_times"] / stats["total_events"]
                location_rate = stats["events_with_locations"] / stats["total_events"]
                
                ranked_terms.append({
                    "term": term,
                    "total_events": stats["total_events"],
                    "date_rate": date_rate,
                    "time_rate": time_rate,
                    "location_rate": location_rate,
                    "overall_score": (date_rate + time_rate + location_rate) / 3,
                    "platforms": dict(stats["platforms"])
                })
        
        ranked_terms.sort(key=lambda x: x["overall_score"], reverse=True)
        
        print(f"\n🔍 SEARCH TERM EFFECTIVENESS")
        print("=" * 60)
        for i, term_data in enumerate(ranked_terms[:10], 1):
            print(f"{i}. {term_data['term']}")
            print(f"   Events: {term_data['total_events']}, Score: {term_data['overall_score']:.2f}")
            print(f"   Date: {term_data['date_rate']:.1%}, Time: {term_data['time_rate']:.1%}, Location: {term_data['location_rate']:.1%}")
            print(f"   Platforms: {term_data['platforms']}")
            print()
        
        return {
            "ranked_terms": ranked_terms,
            "search_term_stats": dict(search_term_stats)
        }
    
    def generate_recommendations(self, comparison_results: Dict, search_term_results: Dict) -> Dict[str, Any]:
        """Generate recommendations based on analysis"""
        
        value_gained_pct = comparison_results["value_gained_percentage"]
        
        recommendations = {
            "scraping_strategy": "",
            "search_term_optimization": "",
            "platform_prioritization": "",
            "next_steps": []
        }
        
        # Scraping strategy recommendation
        if value_gained_pct < 30:
            recommendations["scraping_strategy"] = "LIMITED - Most value already in snippets"
        elif value_gained_pct < 60:
            recommendations["scraping_strategy"] = "SELECTIVE - Scrape only high-value platforms/URLs"
        else:
            recommendations["scraping_strategy"] = "COMPREHENSIVE - High value from scraping"
        
        # Search term optimization
        top_terms = search_term_results["ranked_terms"][:5]
        recommendations["search_term_optimization"] = f"Focus on: {', '.join([t['term'] for t in top_terms])}"
        
        # Platform prioritization
        platform_stats = comparison_results["platform_analysis"]
        high_value_platforms = [p for p, stats in platform_stats.items() 
                              if stats["total"] > 0 and stats["value_gained"]/stats["total"] > 0.5]
        recommendations["platform_prioritization"] = f"Prioritize scraping: {', '.join(high_value_platforms)}"
        
        # Next steps
        if value_gained_pct < 40:
            recommendations["next_steps"].append("Focus on snippet optimization rather than scraping")
            recommendations["next_steps"].append("Use scraping only for directory pages and high-value platforms")
        else:
            recommendations["next_steps"].append("Continue with selective scraping strategy")
            recommendations["next_steps"].append("Optimize search terms based on effectiveness analysis")
        
        recommendations["next_steps"].append("Build URL whitelist for high-value sites")
        recommendations["next_steps"].append("Implement event deduplication system")
        
        return recommendations
    
    def save_analysis(self, comparison_results: Dict, search_term_results: Dict, recommendations: Dict):
        """Save analysis results"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/scraping_value_analysis_{timestamp}.json"
        
        output = {
            "timestamp": timestamp,
            "comparison_results": comparison_results,
            "search_term_analysis": search_term_results,
            "recommendations": recommendations
        }
        
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\n💾 Analysis saved to {filename}")
        return filename

def main():
    """Run the complete analysis"""
    print("🔍 SCRAPING VALUE ANALYSIS")
    print("=" * 60)
    
    analyzer = ScrapingValueAnalyzer()
    
    # Load data
    print("📂 Loading data...")
    serper_data = analyzer.load_serper_data()
    scrapegraph_data = analyzer.load_scrapegraph_data()
    
    # Extract events
    print("🔍 Extracting events...")
    serper_events = analyzer.extract_serper_events(serper_data)
    scrapegraph_events = analyzer.extract_scrapegraph_events(scrapegraph_data)
    
    # Compare data quality
    print("⚖️ Comparing data quality...")
    comparison_results = analyzer.compare_data_quality(serper_events, scrapegraph_events)
    
    # Analyze search term effectiveness
    print("🎯 Analyzing search terms...")
    search_term_results = analyzer.analyze_search_term_effectiveness(serper_events)
    
    # Generate recommendations
    print("💡 Generating recommendations...")
    recommendations = analyzer.generate_recommendations(comparison_results, search_term_results)
    
    # Display recommendations
    print(f"\n📋 RECOMMENDATIONS")
    print("=" * 60)
    print(f"Scraping Strategy: {recommendations['scraping_strategy']}")
    print(f"Search Term Focus: {recommendations['search_term_optimization']}")
    print(f"Platform Priority: {recommendations['platform_prioritization']}")
    print(f"\nNext Steps:")
    for i, step in enumerate(recommendations['next_steps'], 1):
        print(f"  {i}. {step}")
    
    # Save results
    analyzer.save_analysis(comparison_results, search_term_results, recommendations)
    
    print(f"\n✅ Analysis complete!")

if __name__ == "__main__":
    main() 