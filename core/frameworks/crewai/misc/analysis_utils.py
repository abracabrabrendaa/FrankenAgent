#!/usr/bin/env python3

from typing import Dict, Any

def analyze_search_effectiveness(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze search term effectiveness from metrics"""
    effectiveness = {}
    
    # Extract search term data if available
    if 'search_term' in metrics:
        search_term = metrics['search_term']
        urls_found = metrics.get('urls_found', 0)
        quality_estimate = metrics.get('quality_estimate', 0)
        final_events = metrics.get('final_events', 0)
        
        effectiveness[search_term] = {
            'urls_found': urls_found,
            'quality_estimate': quality_estimate,
            'final_events': final_events,
            'conversion_rate': round((final_events / urls_found * 100), 1) if urls_found > 0 else 0
        }
    
    return effectiveness

def extract_stage_breakdown(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Extract stage-by-stage breakdown from metrics"""
    breakdown = {}
    
    # Search stage
    if 'urls_found' in metrics:
        breakdown['search_stage'] = {
            'urls_found': metrics.get('urls_found', 0),
            'quality_estimate': metrics.get('quality_estimate', 0)
        }
    
    # Collection stage
    if 'input_urls' in metrics:
        breakdown['collection_stage'] = {
            'input_urls': metrics.get('input_urls', 0),
            'duplicates_removed': metrics.get('duplicates_removed', 0),
            'final_count': metrics.get('final_count', 0)
        }
    
    # Pattern filter stage
    if 'location_filtered' in metrics or 'date_filtered' in metrics:
        breakdown['pattern_filter'] = {
            'location_filtered': metrics.get('location_filtered', 0),
            'date_filtered': metrics.get('date_filtered', 0),
            'location_patterns': metrics.get('location_patterns', ''),
            'date_patterns': metrics.get('date_patterns', '')
        }
    
    # Title filter stage
    if 'networking_events' in metrics:
        breakdown['title_filter'] = {
            'networking_events': metrics.get('networking_events', 0),
            'workshops': metrics.get('workshops', 0),
            'conferences': metrics.get('conferences', 0)
        }
    
    # Review stage
    if 'score_ge_2' in metrics:
        breakdown['review_stage'] = {
            'score_ge_2': metrics.get('score_ge_2', 0),
            'score_ge_3': metrics.get('score_ge_3', 0)
        }
    
    # Final stage
    if 'final_events' in metrics:
        breakdown['final_stage'] = {
            'final_events': metrics.get('final_events', 0),
            'final_networking': metrics.get('final_networking', 0),
            'final_workshops': metrics.get('final_workshops', 0),
            'final_conferences': metrics.get('final_conferences', 0)
        }
    
    return breakdown

def analyze_workflow_performance(metrics: Dict[str, Any], total_duration: float) -> Dict[str, Any]:
    """Analyze overall workflow performance"""
    performance = {
        'total_duration': total_duration,
        'efficiency_metrics': {}
    }
    
    # Calculate efficiency metrics
    if 'final_events' in metrics and 'urls_found' in metrics:
        urls_found = metrics.get('urls_found', 0)
        final_events = metrics.get('final_events', 0)
        
        performance['efficiency_metrics'] = {
            'overall_conversion_rate': round((final_events / urls_found * 100), 1) if urls_found > 0 else 0,
            'events_per_minute': round((final_events / (total_duration / 60)), 2) if total_duration > 0 else 0,
            'quality_score': metrics.get('quality_estimate', 0)
        }
    
    return performance 