#!/usr/bin/env python3
"""
Digest Generator - Creates email-ready digest from scored events
"""

import sqlite3
import os
from datetime import datetime

class DigestGenerator:
    def __init__(self):
        # Get absolute paths from project root to match migration utility
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        
        # Use production database locations
        self.weekly_db_path = os.path.join(project_root, "DBs", "Databases", "events", "weekly_events.db")
        self.conferences_db_path = os.path.join(project_root, "DBs", "Databases", "events", "events_conferences.db")
        self.temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
        
        # Debug: print actual paths
        print(f"🔍 Digest Generator Paths:")
        print(f"  Weekly DB: {self.weekly_db_path}")
        print(f"  Temp DB: {self.temp_db_path}")
        print(f"  Weekly DB exists: {os.path.exists(self.weekly_db_path)}")
        print(f"  Temp DB exists: {os.path.exists(self.temp_db_path)}")
    
    def get_crewai_output_from_db(self):
        """Get the raw CrewAI output from the database"""
        if not os.path.exists(self.weekly_db_path):
            print(f"❌ Weekly events database not found: {self.weekly_db_path}")
            return ""
        
        with sqlite3.connect(self.weekly_db_path) as conn:
            cursor = conn.cursor()
            
            # Get the reasoning field which should contain CrewAI's output
            cursor.execute("""
                SELECT reasoning FROM events 
                WHERE reasoning IS NOT NULL AND reasoning != '' 
                AND reasoning LIKE '%TOP EVENTS%'
                ORDER BY scoring DESC
                LIMIT 1
            """)
            
            result = cursor.fetchone()
            if result and result[0]:
                print(f"🔍 Found CrewAI output in database")
                return result[0]
            else:
                print(f"⚠️  No CrewAI output found in database")
                return ""
    
    def parse_crewai_output(self, crewai_output):
        """Parse the CrewAI output to extract top and backup events"""
        if not crewai_output:
            return [], []
        
        print(f"📝 Parsing CrewAI output...")
        
        # Split into sections
        sections = crewai_output.split('- ')
        
        top_events = []
        backup_events = []
        
        for section in sections:
            if section.startswith('TOP EVENTS:'):
                # Parse top events
                event_blocks = section.replace('TOP EVENTS:', '').strip().split('\n\n')
                for block in event_blocks:
                    if '**Title:**' in block:
                        top_events.append(block.strip())
            
            elif section.startswith('BACKUP EVENTS:'):
                # Parse backup events
                event_blocks = section.replace('BACKUP EVENTS:', '').strip().split('\n\n')
                for block in event_blocks:
                    if '**Title:**' in block:
                        backup_events.append(block.strip())
        
        print(f"🔍 Parsed {len(top_events)} top events, {len(backup_events)} backup events")
        return top_events, backup_events
    
    def get_conference_events(self):
        """Get conference events for the next 2 quarters (180 days)"""
        if not os.path.exists(self.weekly_db_path):
            return []
        
        # Calculate date range for next 2 quarters (180 days)
        from datetime import datetime, timedelta
        today = datetime.now()
        future_cutoff = today + timedelta(days=180)
        future_cutoff_str = future_cutoff.strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.weekly_db_path) as conn:
            cursor = conn.cursor()
            
            # Get conference events within next 2 quarters
            cursor.execute("""
                SELECT title, event_date, NULL as time, snippet as location, url as event_url, NULL as price, scoring as score, reasoning
                FROM events 
                WHERE (event_type = 'conference' OR title LIKE '%conference%' OR title LIKE '%summit%') 
                AND title IS NOT NULL AND title != ''
                AND event_date >= ? AND event_date <= ?
                ORDER BY event_date ASC
            """, (today.strftime('%Y-%m-%d'), future_cutoff_str))
            
            conference_events = cursor.fetchall()
            return conference_events
    
    def format_crewai_event(self, event_block):
        """Format a CrewAI event block for the digest"""
        # Clean up the event block and format it nicely
        formatted = event_block.strip()
        
        # Remove extra whitespace and clean up formatting
        lines = formatted.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                # Clean up the markdown formatting
                if line.startswith('**Title:**'):
                    title = line.replace('**Title:**', '').strip()
                    cleaned_lines.append(f"### {title}")
                elif line.startswith('**Date:**'):
                    date = line.replace('**Date:**', '').strip()
                    cleaned_lines.append(f"📅 **Date:** {date}")
                elif line.startswith('**Score:**'):
                    score = line.replace('**Score:**', '').strip()
                    cleaned_lines.append(f"⭐ **Score:** {score}/10")
                elif line.startswith('**Reasoning:**'):
                    reasoning = line.replace('**Reasoning:**', '').strip()
                    # Truncate long reasoning
                    if len(reasoning) > 150:
                        reasoning = reasoning[:150] + "..."
                    cleaned_lines.append(f"💭 **Reasoning:** {reasoning}")
                elif line.startswith('**URL:**'):
                    url = line.replace('**URL:**', '').strip()
                    cleaned_lines.append(f"🔗 **Link:** {url}")
                else:
                    cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def format_event(self, event):
        """Format a single event for email (used for conference events)"""
        title, date, time, location, event_url, price, score, reasoning = event
        
        # Skip events with empty titles
        if not title or title.strip() == '':
            return ""
        
        formatted = f"**{title}**\n"
        if date and date != 'None' and date.strip():
            formatted += f"📅 **Date:** {date}\n"
        if time and time != 'None' and time.strip():
            formatted += f"🕐 **Time:** {time}\n"
        if location and location != 'None' and location.strip():
            # Truncate long location text
            location_text = location[:200] + "..." if len(location) > 200 else location
            formatted += f"📍 **Location:** {location_text}\n"
        if price and price != 'None' and price.strip():
            formatted += f"💰 **Price:** {price}\n"
        if event_url and event_url != 'None' and event_url.strip():
            formatted += f"🔗 **Link:** {event_url}\n"
        if score and score != 'None':
            formatted += f"⭐ **Score:** {score}/10\n"
        if reasoning and reasoning != 'None' and reasoning.strip():
            # Truncate long reasoning text
            reasoning_text = reasoning[:150] + "..." if len(reasoning) > 150 else reasoning
            formatted += f"💭 **Reasoning:** {reasoning_text}\n"
        
        return formatted
    
    def generate_digest(self):
        """Generate the complete email digest using CrewAI output"""
        print("📧 GENERATING EMAIL DIGEST FROM CREWAI OUTPUT")
        print("=" * 50)
        
        # Get CrewAI output directly
        crewai_output = self.get_crewai_output_from_db()
        if not crewai_output:
            print("❌ No CrewAI output found - cannot generate digest")
            return "## ❌ Error: No CrewAI output found\n\nCannot generate digest without CrewAI analysis."
        
        # Parse CrewAI output
        top_events, backup_events = self.parse_crewai_output(crewai_output)
        
        # Get conference events (existing logic works great)
        conference_events = self.get_conference_events()
        
        print(f"📋 Found {len(top_events)} top events, {len(backup_events)} backup events, {len(conference_events)} conference events")
        
        # Generate digest
        digest = f"""# 🎯 Toronto Tech & Business Events Digest
*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*

## 🏆 Top Events (CrewAI Selected)

"""
        
        if top_events:
            for i, event_block in enumerate(top_events, 1):
                digest += f"{i}. {self.format_crewai_event(event_block)}\n\n"
        else:
            digest += "*No top events found this week*\n\n"
        
        digest += "## 🔄 Backup Events (CrewAI Selected)\n\n"
        
        if backup_events:
            for i, event_block in enumerate(backup_events, 1):
                digest += f"{i}. {self.format_crewai_event(event_block)}\n\n"
        else:
            digest += "*No backup events found this week*\n\n"
        
        digest += "## 🎪 Conferences & Major Events\n\n"
        
        if conference_events:
            for i, event in enumerate(conference_events, 1):
                digest += f"### {i}. {event[0]}\n"
                digest += self.format_event(event)
                digest += "\n"
        else:
            digest += "*No conference events found this week*\n\n"
        
        digest += f"""
---
*This digest is automatically generated by the Unified Events System*
*Top and backup events are directly from CrewAI agent analysis*
*Conference events are automatically identified from the database*
"""
        
        return digest
    
    def save_digest(self, digest, filename=None):
        """Save digest to file"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"events_digest_{timestamp}.md"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(digest)
        
        print(f"💾 Digest saved to: {filename}")
        return filename

def main():
    """Main entry point for digest generation"""
    generator = DigestGenerator()
    
    try:
        digest = generator.generate_digest()
        filename = generator.save_digest(digest)
        
        print(f"\n✅ Digest generated successfully!")
        print(f"📄 File: {filename}")
        
        # Show preview
        print(f"\n📋 DIGEST PREVIEW:")
        print("=" * 40)
        print(digest[:1000] + "..." if len(digest) > 1000 else digest)
        
    except Exception as e:
        print(f"❌ Digest generation failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main() 