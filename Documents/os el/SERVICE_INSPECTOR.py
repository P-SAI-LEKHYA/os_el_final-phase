#!/usr/bin/env python3
"""
Service Inspector & Cleanup Tool
Analyzes all launch services and categorizes them for safe removal.
"""

import os
import json
import plistlib
import subprocess
from datetime import datetime
from pathlib import Path

class ServiceInspector:
    """
    Inspects and categorizes all launch services on your Mac.
    """
    
    def __init__(self):
        self.services = []
        self.categories = {
            'essential': [],      # Critical system services
            'apple': [],          # Apple services (usually needed)
            'third_party': [],    # Third-party apps
            'updaters': [],       # Auto-updaters (often removable)
            'bloat': [],          # Known bloatware
            'unknown': []         # Need manual review
        }
        
        # Known bloatware patterns
        self.bloat_patterns = [
            'adobe', 'creative.cloud', 'acrobat',
            'microsoft.autoupdate', 'office',
            'google.keystone', 'google.updateagent',
            'dropbox', 'spotify.webhelper',
            'java.updater', 'oracle',
            'avg', 'mcafee', 'norton',
            'backup', 'sync.helper'
        ]
        
        # Essential Apple services (don't touch!)
        self.essential_patterns = [
            'kernel', 'launchd', 'mds', 'spotlight',
            'windowserver', 'loginwindow', 'dock',
            'finder', 'systemuiserver', 'notificationcenter',
            'wifi', 'bluetooth', 'network', 'coreservices'
        ]
    
    def scan_services(self):
        """
        Scan all launch daemon and agent directories.
        """
        print("🔍 Scanning all services on your Mac...")
        print("   This may take a moment...\n")
        
        locations = [
            ('/System/Library/LaunchDaemons', 'system_daemon', 'System Daemon'),
            ('/Library/LaunchDaemons', 'library_daemon', 'Library Daemon'),
            ('/System/Library/LaunchAgents', 'system_agent', 'System Agent'),
            ('/Library/LaunchAgents', 'library_agent', 'Library Agent'),
            (os.path.expanduser('~/Library/LaunchAgents'), 'user_agent', 'User Agent')
        ]
        
        total_scanned = 0
        
        for path, location_type, location_name in locations:
            if not os.path.exists(path):
                continue
            
            print(f"   📂 Scanning {location_name}...")
            
            try:
                files = [f for f in os.listdir(path) if f.endswith('.plist')]
                
                for filename in files:
                    filepath = os.path.join(path, filename)
                    service_info = self.analyze_service(filepath, location_type, location_name)
                    if service_info:
                        self.services.append(service_info)
                        total_scanned += 1
                
                print(f"      Found: {len(files)} services")
                
            except PermissionError:
                print(f"      ⚠️  Permission denied (this is normal for system folders)")
            except Exception as e:
                print(f"      ⚠️  Error: {e}")
        
        print(f"\n✅ Scanned {total_scanned} services total")
        return total_scanned
    
    def analyze_service(self, filepath, location_type, location_name):
        """
        Analyze a single service file and extract information.
        """
        try:
            filename = os.path.basename(filepath)
            filename_lower = filename.lower()
            
            # Try to read plist for more info
            metadata = {}
            try:
                with open(filepath, 'rb') as f:
                    plist = plistlib.load(f)
                    metadata = {
                        'label': plist.get('Label', 'Unknown'),
                        'program': plist.get('Program', plist.get('ProgramArguments', ['Unknown'])[0] if plist.get('ProgramArguments') else 'Unknown'),
                        'run_at_load': plist.get('RunAtLoad', False),
                        'keep_alive': plist.get('KeepAlive', False)
                    }
            except:
                pass
            
            # Categorize the service
            category = self.categorize_service(filename_lower, location_type)
            
            # Calculate risk level
            risk = self.calculate_risk(filename_lower, location_type, category)
            
            service_info = {
                'filename': filename,
                'filepath': filepath,
                'location_type': location_type,
                'location_name': location_name,
                'category': category,
                'risk': risk,
                'metadata': metadata,
                'size': os.path.getsize(filepath)
            }
            
            return service_info
            
        except Exception as e:
            return None
    
    def categorize_service(self, filename_lower, location_type):
        """
        Categorize a service based on its name and location.
        """
        # Check if essential
        for pattern in self.essential_patterns:
            if pattern in filename_lower:
                return 'essential'
        
        # Check if bloatware
        for pattern in self.bloat_patterns:
            if pattern in filename_lower:
                return 'bloat'
        
        # Check if updater
        if 'update' in filename_lower or 'upgrade' in filename_lower:
            return 'updaters'
        
        # Apple services
        if filename_lower.startswith('com.apple.'):
            return 'apple'
        
        # Third party
        if location_type in ['library_daemon', 'library_agent', 'user_agent']:
            return 'third_party'
        
        return 'unknown'
    
    def calculate_risk(self, filename_lower, location_type, category):
        """
        Calculate risk level of disabling this service.
        """
        if category == 'essential':
            return 'critical'  # Don't touch!
        
        if category == 'bloat' or category == 'updaters':
            return 'safe'  # Usually safe to disable
        
        if category == 'apple' and location_type.startswith('system'):
            return 'high'  # Be careful with system Apple services
        
        if category == 'apple':
            return 'medium'  # User-level Apple services
        
        if category == 'third_party':
            return 'low'  # Third-party apps, usually safe
        
        return 'medium'  # Unknown, be cautious
    
    def organize_by_category(self):
        """
        Organize all services into categories.
        """
        print("\n📊 Organizing services by category...")
        
        for service in self.services:
            category = service['category']
            if category in self.categories:
                self.categories[category].append(service)
        
        # Sort each category by risk
        risk_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3, 'safe': 4}
        for category in self.categories:
            self.categories[category].sort(
                key=lambda x: risk_order.get(x['risk'], 5)
            )
    
    def generate_report(self):
        """
        Generate a detailed report of findings.
        """
        print("\n" + "=" * 70)
        print("📋 SERVICE INSPECTION REPORT")
        print("=" * 70)
        
        total = len(self.services)
        
        print(f"\n📊 OVERVIEW")
        print(f"   Total Services Found: {total}")
        print(f"   Essential (Don't Touch): {len(self.categories['essential'])}")
        print(f"   Apple Services: {len(self.categories['apple'])}")
        print(f"   Third-Party Apps: {len(self.categories['third_party'])}")
        print(f"   Auto-Updaters: {len(self.categories['updaters'])}")
        print(f"   Known Bloatware: {len(self.categories['bloat'])}")
        print(f"   Unknown/Review Needed: {len(self.categories['unknown'])}")
        
        # Show potential cleanup targets
        removable_count = len(self.categories['bloat']) + len(self.categories['updaters'])
        print(f"\n🎯 CLEANUP POTENTIAL")
        print(f"   Services You Can Likely Remove: {removable_count}")
        print(f"   Estimated Boot Time Savings: {removable_count * 0.5:.1f} - {removable_count * 1.5:.1f} seconds")
        
        # Show bloatware details
        if self.categories['bloat']:
            print(f"\n🔴 BLOATWARE DETECTED ({len(self.categories['bloat'])} services)")
            print("   These services are known to slow down boot and can usually be removed:")
            for i, service in enumerate(self.categories['bloat'][:10], 1):
                print(f"   {i}. {service['filename']}")
                print(f"      Location: {service['location_name']}")
                print(f"      Path: {service['filepath']}")
                if service['metadata'].get('label'):
                    print(f"      Label: {service['metadata']['label']}")
                print()
            
            if len(self.categories['bloat']) > 10:
                print(f"   ... and {len(self.categories['bloat']) - 10} more")
        
        # Show updaters
        if self.categories['updaters']:
            print(f"\n🟡 AUTO-UPDATERS FOUND ({len(self.categories['updaters'])} services)")
            print("   These auto-update services often run unnecessarily:")
            for i, service in enumerate(self.categories['updaters'][:10], 1):
                print(f"   {i}. {service['filename']}")
                print(f"      Location: {service['location_name']}")
                print(f"      Path: {service['filepath']}")
                print()
            
            if len(self.categories['updaters']) > 10:
                print(f"   ... and {len(self.categories['updaters']) - 10} more")
        
        # Show third party
        if self.categories['third_party']:
            print(f"\n🔵 THIRD-PARTY SERVICES ({len(self.categories['third_party'])} services)")
            print("   Review these and remove apps you don't use:")
            for i, service in enumerate(self.categories['third_party'][:15], 1):
                print(f"   {i}. {service['filename']}")
            
            if len(self.categories['third_party']) > 15:
                print(f"   ... and {len(self.categories['third_party']) - 15} more")
        
        print("\n" + "=" * 70)
        print("💡 RECOMMENDATIONS")
        print("=" * 70)
        
        if removable_count > 0:
            print("\n🎯 HIGH PRIORITY ACTIONS:")
            print("   1. Review the bloatware list above")
            print("   2. Uninstall apps you no longer use")
            print("   3. Disable auto-updaters (check manually instead)")
            print("   4. Run this tool again after cleanup to see improvement")
        
        print("\n⚠️  SAFETY TIPS:")
        print("   • Never remove 'essential' or system Apple services")
        print("   • If unsure about a service, leave it alone")
        print("   • Make a backup before removing services")
        print("   • You can always reinstall apps if needed")
        
        print("\n📝 HOW TO REMOVE A SERVICE:")
        print("   Option 1: Uninstall the parent app (recommended)")
        print("   Option 2: Disable the service:")
        print("   $ launchctl unload -w /path/to/service.plist")
        print("   Option 3: Delete the .plist file (be careful!)")
        
        print("\n" + "=" * 70)
    
    def save_detailed_report(self):
        """
        Save a detailed JSON report for further analysis.
        """
        os.makedirs('reports', exist_ok=True)
        filename = f"reports/service_inspection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_services': len(self.services),
            'categories': {
                category: [
                    {
                        'filename': s['filename'],
                        'filepath': s['filepath'],
                        'location': s['location_name'],
                        'risk': s['risk'],
                        'metadata': s['metadata']
                    }
                    for s in services
                ]
                for category, services in self.categories.items()
            },
            'summary': {
                'essential': len(self.categories['essential']),
                'apple': len(self.categories['apple']),
                'third_party': len(self.categories['third_party']),
                'updaters': len(self.categories['updaters']),
                'bloat': len(self.categories['bloat']),
                'unknown': len(self.categories['unknown'])
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n💾 Detailed report saved to: {filename}")
        return filename
    
    def run(self):
        """
        Run the complete service inspection.
        """
        print("🚀 Service Inspector & Cleanup Tool")
        print("=" * 70)
        print("This tool will scan ALL services on your Mac and help you identify")
        print("what can be safely removed to speed up boot time.")
        print("=" * 70)
        
        # Scan all services
        if self.scan_services() == 0:
            print("❌ No services found. Something went wrong.")
            return
        
        # Organize by category
        self.organize_by_category()
        
        # Generate report
        self.generate_report()
        
        # Save detailed report
        self.save_detailed_report()
        
        print("\n✨ Service inspection complete!")
        print("💡 Review the bloatware and updaters lists above")
        print("🎯 Start by uninstalling apps you don't use")

def main():
    inspector = ServiceInspector()
    inspector.run()

if __name__ == "__main__":
    main()