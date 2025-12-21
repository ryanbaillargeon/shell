#!/usr/bin/env python3
"""
Flu Vaccine Appointment Finder for Toronto
Searches pharmacies and clinics for flu vaccine availability
December 2025 - January 2026

Uses browser automation (Playwright) to check booking systems
"""

import asyncio
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

# Pharmacy and clinic booking information
TORONTO_FLU_VACCINE_PROVIDERS = {
    "shoppers_drug_mart": {
        "name": "Shoppers Drug Mart",
        "booking_url": "https://shoppersdrugmart.medmeapp.com/schedule/groups/flu?province=ON",
        "info_url": "https://www.shoppersdrugmart.ca/en/health-and-wellness/pharmacy-services/flu-shot",
        "walk_in": True,
        "min_age": 2,
        "free_in_ontario": True,
        "notes": "Online booking for up to 6 people at once"
    },
    "rexall": {
        "name": "Rexall Pharmacy",
        "booking_url": "https://rexall.medmeapp.com/schedule",
        "info_url": "https://www.rexall.ca/pharmacy-flu-shots",
        "walk_in": True,
        "min_age": 2,
        "free_in_ontario": True,
        "notes": "Walk-in or appointment, digital records via Be Well App"
    },
    "costco": {
        "name": "Costco Pharmacy",
        "booking_url": "https://www.costcopharmacy.ca/appointment",
        "info_url": "https://www.costco.ca/pharmacy.html",
        "walk_in": True,
        "min_age": 5,
        "free_in_ontario": True,
        "notes": "No membership required for pharmacy services"
    },
    "walmart": {
        "name": "Walmart Pharmacy",
        "booking_url": "https://www.walmart.ca/cp/shop/health-wellness/pharmacy/immunization-services/6000202696527",
        "info_url": "https://www.walmart.ca/en/health-wellness/pharmacy",
        "walk_in": True,
        "min_age": 5,
        "free_in_ontario": True,
        "notes": "Walk-in available at most locations"
    },
    "pc_health": {
        "name": "PC Health (Loblaws, No Frills, etc.)",
        "booking_url": "https://www.pchealth.ca/en/health/pharmacist-vaccinations-injections/book-flu-shot-vaccine-appointment-near-me/",
        "info_url": "https://www.pchealth.ca/en/health/pharmacist-vaccinations-injections/",
        "walk_in": True,
        "min_age": 2,
        "free_in_ontario": True,
        "notes": "Book for up to 6 people, available at Loblaws, No Frills, Zehrs, etc."
    },
    "toronto_public_health": {
        "name": "Toronto Public Health Clinics",
        "booking_url": "https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/immunization/toronto-public-health-appointment-booking-system/",
        "info_url": "https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/immunization/flu-influenza-vaccines/",
        "walk_in": False,
        "min_age": 0.5,  # 6 months
        "free_in_ontario": True,
        "notes": "Best for children 6 months - 4 years; clinics run until end of December"
    },
    "ontario_vaccine_locator": {
        "name": "Ontario Government Vaccine Locator",
        "booking_url": "https://www.ontario.ca/vaccine-locations/",
        "info_url": "https://www.ontario.ca/vaccine-locations/",
        "walk_in": None,
        "min_age": None,
        "free_in_ontario": True,
        "notes": "Search by postal code to find all nearby vaccine locations"
    }
}

@dataclass
class VaccineLocation:
    """Represents a vaccine location with availability info"""
    name: str
    address: str
    phone: Optional[str]
    booking_url: str
    walk_in_available: bool
    next_available: Optional[str]
    notes: str


def print_header():
    """Print the agent header"""
    print("=" * 70)
    print("🏥 FLU VACCINE APPOINTMENT FINDER - TORONTO")
    print("   Season: December 2025 - January 2026")
    print("=" * 70)
    print()


def list_providers():
    """List all known flu vaccine providers in Toronto"""
    print("\n📋 AVAILABLE FLU VACCINE PROVIDERS IN TORONTO\n")
    print("-" * 70)

    for key, provider in TORONTO_FLU_VACCINE_PROVIDERS.items():
        print(f"\n🏪 {provider['name']}")
        print(f"   📅 Booking: {provider['booking_url']}")
        print(f"   ℹ️  Info: {provider['info_url']}")
        if provider['walk_in'] is not None:
            walk_in_status = "✅ Yes" if provider['walk_in'] else "❌ No (appointment required)"
            print(f"   🚶 Walk-in: {walk_in_status}")
        if provider['min_age'] is not None:
            age_str = f"{provider['min_age']} years" if provider['min_age'] >= 1 else f"{int(provider['min_age'] * 12)} months"
            print(f"   👤 Min Age: {age_str}")
        print(f"   💰 Free in Ontario: {'✅ Yes' if provider['free_in_ontario'] else '❌ No'}")
        print(f"   📝 Notes: {provider['notes']}")

    print("\n" + "-" * 70)


def generate_search_urls(postal_code: str = "M5V") -> dict:
    """Generate search URLs for finding vaccine locations near a postal code"""
    return {
        "ontario_locator": f"https://www.ontario.ca/vaccine-locations/?postalCode={postal_code}",
        "google_maps": f"https://www.google.com/maps/search/flu+vaccine+pharmacy+{postal_code}+Toronto",
    }


async def check_availability_with_playwright():
    """
    Use Playwright to check vaccine availability on booking sites.
    Requires: pip install playwright && playwright install chromium
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("❌ Playwright not installed. Install with:")
        print("   pip install playwright")
        print("   playwright install chromium")
        return None

    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        # Check Shoppers Drug Mart
        print("\n🔍 Checking Shoppers Drug Mart...")
        try:
            await page.goto(TORONTO_FLU_VACCINE_PROVIDERS["shoppers_drug_mart"]["booking_url"], timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=10000)

            # Take screenshot for debugging
            await page.screenshot(path="shoppers_screenshot.png")

            # Try to find availability info
            content = await page.content()
            if "no appointments" in content.lower() or "unavailable" in content.lower():
                results.append({
                    "provider": "Shoppers Drug Mart",
                    "status": "No appointments currently available",
                    "url": TORONTO_FLU_VACCINE_PROVIDERS["shoppers_drug_mart"]["booking_url"]
                })
            else:
                results.append({
                    "provider": "Shoppers Drug Mart",
                    "status": "Appointments may be available - check website",
                    "url": TORONTO_FLU_VACCINE_PROVIDERS["shoppers_drug_mart"]["booking_url"]
                })
        except Exception as e:
            results.append({
                "provider": "Shoppers Drug Mart",
                "status": f"Could not check: {str(e)[:50]}",
                "url": TORONTO_FLU_VACCINE_PROVIDERS["shoppers_drug_mart"]["booking_url"]
            })

        # Check Rexall
        print("🔍 Checking Rexall...")
        try:
            await page.goto(TORONTO_FLU_VACCINE_PROVIDERS["rexall"]["booking_url"], timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=10000)

            await page.screenshot(path="rexall_screenshot.png")

            content = await page.content()
            if "no appointments" in content.lower() or "unavailable" in content.lower():
                results.append({
                    "provider": "Rexall",
                    "status": "No appointments currently available",
                    "url": TORONTO_FLU_VACCINE_PROVIDERS["rexall"]["booking_url"]
                })
            else:
                results.append({
                    "provider": "Rexall",
                    "status": "Appointments may be available - check website",
                    "url": TORONTO_FLU_VACCINE_PROVIDERS["rexall"]["booking_url"]
                })
        except Exception as e:
            results.append({
                "provider": "Rexall",
                "status": f"Could not check: {str(e)[:50]}",
                "url": TORONTO_FLU_VACCINE_PROVIDERS["rexall"]["booking_url"]
            })

        await browser.close()

    return results


def print_availability_results(results: list):
    """Print the availability check results"""
    print("\n" + "=" * 70)
    print("📊 AVAILABILITY CHECK RESULTS")
    print("=" * 70)

    for result in results:
        status_icon = "✅" if "available" in result["status"].lower() and "no" not in result["status"].lower() else "⚠️"
        print(f"\n{status_icon} {result['provider']}")
        print(f"   Status: {result['status']}")
        print(f"   Book at: {result['url']}")


def print_recommendations():
    """Print recommendations for finding flu vaccine appointments"""
    print("\n" + "=" * 70)
    print("💡 RECOMMENDATIONS FOR FINDING APPOINTMENTS")
    print("=" * 70)

    print("""
1. 🥇 BEST OPTION - Use Ontario's Official Vaccine Locator:
   https://www.ontario.ca/vaccine-locations/
   Enter your postal code to find all nearby locations with availability.

2. 🏪 TRY MAJOR PHARMACY CHAINS:
   - Shoppers Drug Mart: High availability, online booking
   - Rexall: Walk-ins accepted, good availability
   - Costco/Walmart: Often less busy, walk-ins welcome

3. 👶 FOR CHILDREN UNDER 2 YEARS:
   - Must go to a doctor, nurse practitioner, or Toronto Public Health
   - TPH Booking: https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/immunization/toronto-public-health-appointment-booking-system/

4. ⏰ BEST TIMES TO GET VACCINATED:
   - October to December is ideal (before flu season peaks)
   - Flu season runs November to April in Canada

5. 📞 CALL AHEAD:
   - Vaccine supply varies by location
   - Call to confirm availability before visiting

6. 💉 COMBINE VACCINES:
   - Safe to get flu shot with COVID-19 vaccine at same appointment
   - Ask about RSV vaccine if eligible
""")


def create_booking_checklist():
    """Create a checklist for booking a flu shot"""
    print("\n" + "=" * 70)
    print("✅ BOOKING CHECKLIST")
    print("=" * 70)

    print("""
Before your appointment, have ready:

□ Ontario Health Card (OHIP) - for free vaccine
□ Photo ID (if no health card)
□ List of allergies (especially egg allergies)
□ Current medications list
□ Previous vaccination records (if available)

Questions to ask:
□ Is regular or high-dose flu vaccine available?
□ Can I get COVID-19 vaccine at same time?
□ Any current supply issues?
□ Walk-in or appointment needed?
""")


async def main():
    """Main function to run the flu vaccine finder"""
    print_header()

    print("🔎 Searching for flu vaccine appointments in Toronto...")
    print(f"📅 Target period: December 2025 - January 2026")
    print(f"🕐 Search time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # List all providers
    list_providers()

    # Print recommendations
    print_recommendations()

    # Create booking checklist
    create_booking_checklist()

    # Check if user wants to run browser automation
    print("\n" + "=" * 70)
    print("🤖 BROWSER AUTOMATION")
    print("=" * 70)

    if "--check" in sys.argv:
        print("\nRunning automated availability check with Playwright...")
        results = await check_availability_with_playwright()
        if results:
            print_availability_results(results)
    else:
        print("""
To run automated availability checking (requires Playwright):

1. Install dependencies:
   pip install playwright
   playwright install chromium

2. Run with --check flag:
   python flu_vaccine_finder_toronto.py --check

This will open booking websites and check for available appointments.
""")

    # Print quick links summary
    print("\n" + "=" * 70)
    print("🔗 QUICK BOOKING LINKS")
    print("=" * 70)
    print("""
PHARMACIES:
• Shoppers Drug Mart: https://shoppersdrugmart.medmeapp.com/schedule/groups/flu?province=ON
• Rexall: https://rexall.medmeapp.com/schedule
• PC Health (Loblaws): https://www.pchealth.ca/en/health/pharmacist-vaccinations-injections/book-flu-shot-vaccine-appointment-near-me/

GOVERNMENT:
• Ontario Vaccine Locator: https://www.ontario.ca/vaccine-locations/
• Toronto Public Health: https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/immunization/toronto-public-health-appointment-booking-system/
""")

    print("\n✨ Good luck finding your flu vaccine appointment!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
