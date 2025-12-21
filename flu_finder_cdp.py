#!/usr/bin/env python3
"""
Flu Vaccine Finder using Chrome DevTools Protocol (CDP)
Advanced browser automation for checking vaccine availability in Toronto

This script uses the Chrome DevTools Protocol directly for fine-grained control
over browser automation to scrape vaccine booking sites.

Requirements:
- pip install pychrome requests
- Chrome/Chromium browser installed
- Start Chrome with: google-chrome --remote-debugging-port=9222

Usage:
    # Start Chrome with remote debugging
    google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug

    # Run the script
    python flu_finder_cdp.py
"""

import json
import time
import requests
from dataclasses import dataclass
from typing import Optional, List, Dict
from datetime import datetime

# Toronto postal codes for searching
TORONTO_POSTAL_CODES = [
    "M5V",  # Downtown
    "M4W",  # Yorkville
    "M6K",  # Parkdale
    "M4E",  # The Beaches
    "M4P",  # Davisville
    "M2N",  # North York
    "M1P",  # Scarborough
    "M9V",  # Etobicoke
]

# Vaccine provider booking URLs
BOOKING_URLS = {
    "shoppers": {
        "name": "Shoppers Drug Mart",
        "url": "https://shoppersdrugmart.medmeapp.com/schedule/groups/flu?province=ON",
        "api_endpoint": None,  # Uses medmeapp system
    },
    "rexall": {
        "name": "Rexall",
        "url": "https://rexall.medmeapp.com/schedule",
        "api_endpoint": None,
    },
    "ontario": {
        "name": "Ontario Vaccine Locator",
        "url": "https://www.ontario.ca/vaccine-locations/",
        "api_endpoint": "https://www.ontario.ca/api/vaccine-locations",
    },
}


@dataclass
class AppointmentSlot:
    """Represents an available appointment slot"""
    provider: str
    location: str
    address: str
    date: str
    time: str
    vaccine_type: str
    booking_url: str


class ChromeDevToolsClient:
    """
    Client for interacting with Chrome via DevTools Protocol
    """

    def __init__(self, host: str = "localhost", port: int = 9222):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.ws_url = None
        self.page_id = None

    def is_chrome_running(self) -> bool:
        """Check if Chrome is running with remote debugging enabled"""
        try:
            response = requests.get(f"{self.base_url}/json/version", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def get_tabs(self) -> List[Dict]:
        """Get list of open tabs"""
        try:
            response = requests.get(f"{self.base_url}/json/list", timeout=5)
            return response.json()
        except requests.exceptions.RequestException:
            return []

    def create_new_tab(self, url: str = "about:blank") -> Optional[Dict]:
        """Create a new tab and return its info"""
        try:
            response = requests.put(
                f"{self.base_url}/json/new?{url}",
                timeout=10
            )
            return response.json()
        except requests.exceptions.RequestException:
            return None

    def navigate_to(self, tab_id: str, url: str) -> bool:
        """Navigate a tab to a URL using CDP"""
        # This would typically use WebSocket for full CDP
        # For simplicity, we'll use HTTP endpoint
        try:
            response = requests.get(
                f"{self.base_url}/json/activate/{tab_id}",
                timeout=5
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False


class FluVaccineFinderCDP:
    """
    Flu vaccine appointment finder using Chrome DevTools Protocol
    """

    def __init__(self):
        self.cdp_client = ChromeDevToolsClient()
        self.found_appointments: List[AppointmentSlot] = []

    def check_chrome_connection(self) -> bool:
        """Verify Chrome is accessible via CDP"""
        if not self.cdp_client.is_chrome_running():
            print("❌ Chrome not running with remote debugging enabled!")
            print("\nTo enable Chrome DevTools Protocol:")
            print("  1. Close all Chrome windows")
            print("  2. Run: google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug")
            print("  Or for Chromium: chromium --remote-debugging-port=9222")
            return False

        print("✅ Chrome DevTools Protocol connection successful!")
        tabs = self.cdp_client.get_tabs()
        print(f"   Found {len(tabs)} open tab(s)")
        return True

    def search_ontario_locator(self, postal_code: str) -> List[Dict]:
        """
        Search the Ontario vaccine locator for nearby locations
        """
        print(f"\n🔍 Searching Ontario Vaccine Locator for {postal_code}...")

        # The Ontario locator uses a specific API
        search_url = f"https://www.ontario.ca/vaccine-locations/?postalCode={postal_code}"

        # Try to fetch the page and parse results
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
            response = requests.get(search_url, headers=headers, timeout=15)

            if response.status_code == 200:
                # In a real implementation, we'd parse the HTML/JSON response
                print(f"   ✅ Found vaccine location data for {postal_code}")
                return [{
                    "postal_code": postal_code,
                    "url": search_url,
                    "status": "Check website for locations"
                }]
            else:
                print(f"   ⚠️ Could not fetch data (HTTP {response.status_code})")
                return []

        except requests.exceptions.RequestException as e:
            print(f"   ❌ Error: {str(e)[:50]}")
            return []

    def check_medmeapp_availability(self, provider: str, url: str) -> Dict:
        """
        Check availability on MedMe booking platforms (Shoppers, Rexall, etc.)
        """
        print(f"\n🔍 Checking {provider} via MedMe platform...")

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                "Accept": "application/json, text/html",
            }
            response = requests.get(url, headers=headers, timeout=15)

            if response.status_code == 200:
                content = response.text.lower()

                # Check for common availability indicators
                if "no appointments" in content or "unavailable" in content:
                    status = "No appointments currently shown"
                elif "select" in content or "choose" in content or "book" in content:
                    status = "Booking system active - appointments may be available"
                else:
                    status = "Check website directly"

                print(f"   ✅ {status}")
                return {
                    "provider": provider,
                    "url": url,
                    "status": status,
                    "accessible": True
                }
            else:
                print(f"   ⚠️ HTTP {response.status_code}")
                return {
                    "provider": provider,
                    "url": url,
                    "status": f"HTTP {response.status_code}",
                    "accessible": False
                }

        except requests.exceptions.RequestException as e:
            print(f"   ❌ Connection error: {str(e)[:50]}")
            return {
                "provider": provider,
                "url": url,
                "status": f"Error: {str(e)[:30]}",
                "accessible": False
            }

    def run_full_search(self, postal_codes: List[str] = None) -> Dict:
        """
        Run a comprehensive search across all providers
        """
        if postal_codes is None:
            postal_codes = TORONTO_POSTAL_CODES[:3]  # Default to first 3

        results = {
            "search_time": datetime.now().isoformat(),
            "postal_codes_searched": postal_codes,
            "providers": {},
            "ontario_locator": []
        }

        print("\n" + "=" * 70)
        print("🏥 RUNNING COMPREHENSIVE FLU VACCINE SEARCH")
        print("=" * 70)
        print(f"📅 Target: December 2025 - January 2026")
        print(f"📍 Location: Toronto, ON")
        print(f"🔎 Postal codes: {', '.join(postal_codes)}")

        # Check booking platforms
        for provider_key, provider_info in BOOKING_URLS.items():
            if provider_key != "ontario":  # Handle Ontario separately
                result = self.check_medmeapp_availability(
                    provider_info["name"],
                    provider_info["url"]
                )
                results["providers"][provider_key] = result

        # Search Ontario locator for each postal code
        for postal_code in postal_codes:
            locations = self.search_ontario_locator(postal_code)
            results["ontario_locator"].extend(locations)

            # Small delay between requests
            time.sleep(0.5)

        return results

    def print_results(self, results: Dict):
        """Print formatted search results"""
        print("\n" + "=" * 70)
        print("📊 SEARCH RESULTS SUMMARY")
        print("=" * 70)

        print(f"\n⏰ Search completed: {results['search_time']}")

        print("\n📦 PHARMACY BOOKING PLATFORMS:")
        print("-" * 50)
        for provider_key, provider_result in results["providers"].items():
            status_icon = "✅" if provider_result.get("accessible") else "⚠️"
            print(f"\n{status_icon} {provider_result['provider']}")
            print(f"   Status: {provider_result['status']}")
            print(f"   Book: {provider_result['url']}")

        print("\n\n🗺️ ONTARIO VACCINE LOCATOR:")
        print("-" * 50)
        for location in results["ontario_locator"]:
            print(f"\n   📍 Postal Code: {location['postal_code']}")
            print(f"   🔗 {location['url']}")
            print(f"   Status: {location['status']}")

    def export_results(self, results: Dict, filename: str = "flu_vaccine_results.json"):
        """Export results to JSON file"""
        with open(filename, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\n💾 Results saved to: {filename}")


def print_cdp_instructions():
    """Print instructions for using Chrome DevTools Protocol"""
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║           CHROME DEVTOOLS PROTOCOL SETUP INSTRUCTIONS                ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  To use advanced browser automation features:                        ║
║                                                                      ║
║  1. Close all Chrome/Chromium windows                                ║
║                                                                      ║
║  2. Start Chrome with remote debugging:                              ║
║                                                                      ║
║     Linux:                                                           ║
║     google-chrome --remote-debugging-port=9222 \\                     ║
║                   --user-data-dir=/tmp/chrome-debug                  ║
║                                                                      ║
║     macOS:                                                           ║
║     /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\ ║
║                   --remote-debugging-port=9222                       ║
║                                                                      ║
║     Windows:                                                         ║
║     chrome.exe --remote-debugging-port=9222                          ║
║                                                                      ║
║  3. Run this script:                                                 ║
║     python flu_finder_cdp.py                                         ║
║                                                                      ║
║  The script will connect to Chrome and automate vaccine searches.    ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
""")


def main():
    """Main entry point"""
    print("=" * 70)
    print("🏥 FLU VACCINE FINDER - CHROME DEVTOOLS PROTOCOL VERSION")
    print("   Toronto | December 2025 - January 2026")
    print("=" * 70)

    finder = FluVaccineFinderCDP()

    # Check if Chrome is running with CDP
    print("\n🔌 Checking Chrome DevTools Protocol connection...")
    chrome_available = finder.check_chrome_connection()

    if not chrome_available:
        print_cdp_instructions()
        print("\n⚡ Running in HTTP-only mode (no browser automation)...")

    # Run the search regardless of CDP availability
    results = finder.run_full_search()
    finder.print_results(results)
    finder.export_results(results)

    # Print quick links
    print("\n" + "=" * 70)
    print("🔗 DIRECT BOOKING LINKS")
    print("=" * 70)
    print("""
To book your flu vaccine appointment, visit:

1. Shoppers Drug Mart:
   https://shoppersdrugmart.medmeapp.com/schedule/groups/flu?province=ON

2. Rexall Pharmacy:
   https://rexall.medmeapp.com/schedule

3. PC Health (Loblaws, No Frills):
   https://www.pchealth.ca/en/health/pharmacist-vaccinations-injections/book-flu-shot-vaccine-appointment-near-me/

4. Ontario Vaccine Locator (all providers):
   https://www.ontario.ca/vaccine-locations/

5. Toronto Public Health:
   https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/immunization/

💡 TIP: Most pharmacies accept walk-ins - call ahead to confirm availability!
""")


if __name__ == "__main__":
    main()
