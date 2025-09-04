#!/usr/bin/env python3
"""
Keyword-based filtering utility for events
Filters events based on tech/startup/business keywords
"""

import sqlite3
import os
from typing import Dict, List, Tuple

class EventKeywordFilter:
    def __init__(self):
        # Primary keywords (must include) - +3 points for title, +2 for description
        self.primary_keywords = [
            # AI/ML
            'ai', 'artificial intelligence', 'artificial', 'machine learning', 'ml', 'llm', 'gpt', 'chatgpt',
            'deep learning', 'neural network', 'data science', 'automation', 'intelligence',
            
            # Startup/Entrepreneurship
            'startup', 'startup', 'entrepreneur', 'entrepreneurship', 'founder', 'founders',
            'scaleup', 'growth', 'launch', 'incubator', 'accelerator',
            
            # Fintech/Finance
            'fintech', 'financial technology', 'blockchain', 'crypto', 'cryptocurrency',
            'defi', 'payments', 'banking', 'investment', 'finance',
            
            # Innovation/Technology
            'innovation', 'technology', 'tech', 'digital transformation', 'digital',
            'software', 'saas', 'platform', 'product', 'development',
            
            # Pitch/Competition
            'pitch', 'pitch competition', 'demo day', 'startup pitch', 'pitch night',
            'competition', 'contest', 'hackathon',
            
            # Venture Capital/Investment
            'venture capital', 'vc', 'investment', 'funding', 'accelerator', 'angel',
            'investor', 'capital', 'fundraising',
            
            # Professional/Business
            'business', 'business networking', 'professional development', 'networking',
            'conference', 'summit', 'workshop', 'seminar', 'meetup', 'event',
            
            # Location
            'toronto', 'canada', 'canadian', 'gta', 'ontario'
        ]
        
        # Exclusion keywords (must NOT include) - -5 points
        # Made more specific to avoid excluding legitimate tech terms
        self.exclusion_keywords = [
            # Non-relevant categories - made more specific
            'yoga', 'meditation', 'wellness', 'health', 'fitness', 'workout',
            'art gallery', 'art class', 'art workshop', 'art exhibition', 'art show', 'art sale',
            'music concert', 'music festival', 'music performance', 'entertainment show',
            'party', 'social gathering', 'celebration', 'birthday party', 'wedding',
            'cooking class', 'food tasting', 'restaurant opening', 'dining experience', 'culinary workshop', 'chef demo',
            'travel tour', 'tourism package', 'vacation package', 'trip planning', 'adventure tour',
            'dating event', 'relationship workshop', 'personal development', 'romance', 'love',
            'spiritual workshop', 'religious service', 'faith gathering', 'church service', 'temple ceremony',
            'sports game', 'athletics competition', 'recreation class', 'game night', 'tournament',
            'education course', 'school event', 'university lecture', 'college class', 'course registration', 'class enrollment',
            'charity event', 'fundraising gala', 'donation drive', 'volunteer day', 'community service',
            'children event', 'kids workshop', 'family day', 'parenting class', 'baby care',
            'pet event', 'dog training', 'cat show', 'animal adoption', 'veterinary clinic'
        ]
        
        # Professional venues (bonus +1 point)
        self.professional_venues = [
            'coworking', 'tech hub', 'business center', 'innovation center',
            'accelerator', 'incubator', 'startup hub', 'tech space',
            'conference center', 'convention center', 'business district',
            'downtown', 'financial district', 'bay street', 'king west'
        ]
    
    def calculate_keyword_score(self, title: str, location: str = "", platform: str = "") -> Tuple[int, List[str], List[str]]:
        """
        Calculate keyword score for an event with safeguards for legitimate tech terms
        Returns: (score, matched_keywords, exclusion_found)
        """
        if not title:
            return -10, [], []  # Heavy penalty for no title
        
        title_lower = title.lower()
        location_lower = location.lower() if location else ""
        platform_lower = platform.lower() if platform else ""
        
        score = 0
        matched_keywords = []
        exclusion_found = []
        
        # Check primary keywords first (must include at least one)
        primary_matches = 0
        for keyword in self.primary_keywords:
            if keyword in title_lower:
                score += 3
                primary_matches += 1
                matched_keywords.append(f"title:{keyword}")
            elif keyword in location_lower:
                score += 2
                primary_matches += 1
                matched_keywords.append(f"location:{keyword}")
            elif keyword in platform_lower:
                score += 1
                primary_matches += 1
                matched_keywords.append(f"platform:{keyword}")
        
        # Check professional venues (bonus +1 point)
        for venue in self.professional_venues:
            if venue in location_lower:
                score += 1
                matched_keywords.append(f"venue:{venue}")
        
        # Check exclusion keywords with safeguards for legitimate tech terms
        # Only apply heavy penalties for clear non-tech events
        exclusion_penalty = 0
        for keyword in self.exclusion_keywords:
            if keyword in title_lower:
                # Check if this might be a legitimate tech term (e.g., "artificial intelligence")
                if self._is_legitimate_tech_term(title_lower, keyword):
                    continue  # Skip this exclusion for legitimate tech terms
                exclusion_penalty -= 10  # Reduced penalty
                exclusion_found.append(keyword)
            elif keyword in location_lower and primary_matches == 0:
                # Only penalize location-based exclusions if no primary keywords found
                exclusion_penalty -= 5
                exclusion_found.append(f"location:{keyword}")
        
        score += exclusion_penalty
        
        # Apply primary keyword requirement penalty
        if primary_matches == 0:
            score -= 10  # Reduced penalty for no primary keywords
        
        return score, matched_keywords, exclusion_found
    
    def _is_legitimate_tech_term(self, title_lower: str, exclusion_keyword: str) -> bool:
        """
        Check if an exclusion keyword might be part of a legitimate tech term
        This prevents excluding events like "Artificial Intelligence" due to "art"
        """
        # Common tech terms that contain exclusion keywords
        tech_term_patterns = {
            'art': ['artificial intelligence', 'artificial', 'smart', 'smart contract'],
            'party': ['startup party', 'tech party', 'networking party', 'launch party'],
            'social': ['social media', 'social network', 'social commerce', 'social enterprise'],
            'game': ['game theory', 'game development', 'gaming', 'serious games'],
            'class': ['class', 'classification', 'machine learning class', 'ai class'],
            'workshop': ['workshop', 'tech workshop', 'startup workshop'],
            'show': ['showcase', 'demo show', 'product show'],
            'exhibition': ['tech exhibition', 'innovation exhibition', 'startup exhibition']
        }
        
        # Check if the exclusion keyword has tech term patterns
        if exclusion_keyword in tech_term_patterns:
            for tech_term in tech_term_patterns[exclusion_keyword]:
                if tech_term in title_lower:
                    return True
        
        # Additional checks for common tech contexts
        tech_contexts = ['ai', 'artificial', 'machine learning', 'ml', 'tech', 'technology', 
                        'startup', 'business', 'innovation', 'digital', 'software', 'data']
        
        for context in tech_contexts:
            if context in title_lower:
                return True
        
        return False
    
    def filter_events(self, threshold: int = 2) -> Dict | None:
        """
        Filter events in temp database based on keyword scoring
        Returns: summary of filtering results
        """
        db_path = "crew_core/data/temp_events.db"
        
        if not os.path.exists(db_path):
            print(f"❌ Temp database not found: {db_path}")
            return None
        
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Get all events
            cursor.execute("SELECT id, title, location, platform FROM events ORDER BY id")
            events = cursor.fetchall()
            
            print(f"🔍 Filtering {len(events)} events with balanced keyword scoring...")
            
            passed_events = []
            failed_events = []
            
            for event_id, title, location, platform in events:
                score, matched_keywords, exclusion_found = self.calculate_keyword_score(title, location, platform)
                
                event_info = {
                    'id': event_id,
                    'title': title,
                    'location': location,
                    'platform': platform,
                    'score': score,
                    'matched_keywords': matched_keywords,
                    'exclusion_found': exclusion_found
                }
                
                if score >= threshold:
                    passed_events.append(event_info)
                else:
                    failed_events.append(event_info)
            
            # Show results
            print(f"✅ Passed: {len(passed_events)} events (score >= {threshold})")
            print(f"❌ Failed: {len(failed_events)} events (score < {threshold})")
            
            # Show some examples
            if passed_events:
                print(f"\n📋 TOP SCORING EVENTS:")
                top_events = sorted(passed_events, key=lambda x: x['score'], reverse=True)[:5]
                for event in top_events:
                    print(f"  Score {event['score']}: {event['title']} ({event['platform']})")
                    if event['matched_keywords']:
                        print(f"    Keywords: {', '.join(event['matched_keywords'][:3])}")
            
            if failed_events:
                print(f"\n🚫 LOW SCORING EVENTS:")
                low_events = sorted(failed_events, key=lambda x: x['score'])[:5]
                for event in low_events:
                    print(f"  Score {event['score']}: {event['title']} ({event['platform']})")
                    if event['exclusion_found']:
                        print(f"    Excluded by: {', '.join(event['exclusion_found'][:3])}")
                    elif not event['matched_keywords']:
                        print(f"    No relevant keywords found")
            
            return {
                'total_events': len(events),
                'passed_events': len(passed_events),
                'failed_events': len(failed_events),
                'threshold': threshold,
                'passed_details': passed_events,
                'failed_details': failed_events
            }
    
    def apply_filter_to_database(self, threshold: int = 2) -> bool:
        """
        Apply keyword filter to temp database - remove low-scoring events
        Returns: True if successful
        """
        db_path = "crew_core/data/temp_events.db"
        
        if not os.path.exists(db_path):
            print(f"❌ Temp database not found: {db_path}")
            return False
        
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Get all events
            cursor.execute("SELECT id, title, location, platform FROM events ORDER BY id")
            events = cursor.fetchall()
            
            events_to_remove = []
            
            for event_id, title, location, platform in events:
                score, _, _ = self.calculate_keyword_score(title, location, platform)
                
                if score < threshold:
                    events_to_remove.append(event_id)
            
            # Remove low-scoring events
            removed_count = 0
            for event_id in events_to_remove:
                cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
                removed_count += 1
            
            conn.commit()
            
            print(f"🗑️  Removed {removed_count} low-scoring events")
            
            # Show final count
            cursor.execute("SELECT COUNT(*) FROM events")
            final_count = cursor.fetchone()[0]
            print(f"📊 Final count: {final_count} events")
            
            return True
    
    def auto_filter_database(self) -> Dict | None:
        """
        Automatically filter database with aggressive rules:
        - Remove events with exclusion keywords
        - Remove events with no primary keywords
        - Keep only high-quality events
        Returns: summary of filtering results
        """
        db_path = "crew_core/data/temp_events.db"
        
        if not os.path.exists(db_path):
            print(f"❌ Temp database not found: {db_path}")
            return None
        
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Get all events
            cursor.execute("SELECT id, title, location, platform FROM events ORDER BY id")
            events = cursor.fetchall()
            
            print(f"🔍 Auto-filtering {len(events)} events with aggressive rules...")
            
            events_to_remove = []
            events_to_keep = []
            
            for event_id, title, location, platform in events:
                score, matched_keywords, exclusion_found = self.calculate_keyword_score(title, location, platform)
                
                # Aggressive filtering rules
                should_remove = False
                reason = ""
                
                if exclusion_found and score < 0:
                    should_remove = True
                    reason = f"exclusion keywords + no relevant keywords: {', '.join(exclusion_found[:2])}"
                elif score < -10:  # Only remove if very negative score (no primary keywords)
                    should_remove = True
                    reason = "no relevant keywords found"
                elif score < 0:  # Keep events with some relevance even if low
                    should_remove = False
                    reason = "low score but has some relevance"
                
                if should_remove:
                    events_to_remove.append((event_id, title, score, reason))
                else:
                    events_to_keep.append((event_id, title, score))
            
            # Show what will be removed
            if events_to_remove:
                print(f"\n🚫 Removing {len(events_to_remove)} non-relevant events:")
                for event_id, title, score, reason in events_to_remove[:8]:  # Show first 8
                    print(f"  Score {score}: {title[:50]}... ({reason})")
                
                if len(events_to_remove) > 8:
                    print(f"    ... and {len(events_to_remove) - 8} more")
                
                # Remove non-relevant events
                removed_count = 0
                for event_id, _, _, _ in events_to_remove:
                    cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
                    removed_count += 1
                
                print(f"🗑️  Removed {removed_count} non-relevant events")
            else:
                print("✅ All events passed the aggressive filtering rules")
            
            # Show final results
            cursor.execute("SELECT COUNT(*) FROM events")
            final_count = cursor.fetchone()[0]
            print(f"📊 Final count: {final_count} high-quality events remaining")
            
            # Show some examples of kept events
            if events_to_keep:
                print(f"\n📋 SAMPLE KEPT EVENTS:")
                top_kept = sorted(events_to_keep, key=lambda x: x[2], reverse=True)[:3]
                for event_id, title, score in top_kept:
                    print(f"  Score {score}: {title[:60]}...")
            
            conn.commit()
            
            return {
                'total_events': len(events),
                'removed_events': len(events_to_remove),
                'kept_events': len(events_to_keep),
                'final_count': final_count,
                'removed_details': events_to_remove,
                'kept_details': events_to_keep
            }

def run_keyword_filtering():
    """
    Run the complete keyword filtering pipeline
    """
    print("🔍 KEYWORD FILTERING PIPELINE")
    print("=" * 50)
    
    filter_util = EventKeywordFilter()
    
    # Step 1: Analyze without removing
    print("📊 STEP 1: Analyzing events with keyword scoring...")
    results = filter_util.filter_events(threshold=5)
    
    if not results:
        print("❌ Filtering failed")
        return None
    
    # Step 2: Apply filter
    print(f"\n🔄 STEP 2: Applying filter (threshold: 5)...")
    success = filter_util.apply_filter_to_database(threshold=5)
    
    if success:
        print("✅ Keyword filtering complete!")
        return results
    else:
        print("❌ Failed to apply filter")
        return None

if __name__ == "__main__":
    run_keyword_filtering() 