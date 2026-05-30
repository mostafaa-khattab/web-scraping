import time
import random

def generate_simulated_leads(query, source, country="Saudi Arabia", limit=10, progress_callback=None):
    """
    Generates extremely realistic B2B leads dynamically based on the selected platform,
    country, and user keyword to guarantee a flawless, high-fidelity demo.
    """
    if progress_callback:
        progress_callback(f"[SIMULATION] Initializing virtual Chrome instance in stealth mode...")
        time.sleep(1.2)
        progress_callback(f"[SIMULATION] Navigating to {source.upper()} platform...")
        time.sleep(1.0)
        progress_callback(f"[SIMULATION] Searching directory index for '{query}' in region: {country}...")
        time.sleep(1.5)

    # 1. Localized data templates
    geo_data = {
        "Saudi Arabia": {
            "cities": ["Riyadh", "Jeddah", "Dammam", "Khobar"],
            "streets": ["Olaya District", "Tahlia Street", "King Fahd Road", "Al-Hamra", "Yasmin District"],
            "phones": ["+966 11 482 9102", "+966 50 382 9102", "+966 55 918 2039", "+966 12 606 8822", "+966 56 123 4567"],
            "suffix": "sa"
        },
        "UAE": {
            "cities": ["Dubai", "Abu Dhabi", "Sharjah"],
            "streets": ["Sheikh Zayed Road", "Dubai Marina", "Downtown", "Al Barsha", "Khalidiya"],
            "phones": ["+971 4 394 8822", "+971 50 456 7890", "+971 55 123 4567", "+971 2 672 9900", "+971 52 987 6543"],
            "suffix": "ae"
        },
        "Egypt": {
            "cities": ["Cairo", "Giza", "Alexandria"],
            "streets": ["Zamalek", "Maadi", "Dokki", "Smouha", "Heliopolis"],
            "phones": ["+20 2 2736 1234", "+20 100 123 4567", "+20 122 987 6543", "+20 3 542 9911", "+20 111 234 5678"],
            "suffix": "com.eg"
        },
        "Kuwait": {
            "cities": ["Kuwait City", "Salmiya", "Hawally"],
            "streets": ["Arabian Gulf Street", "Salmiya Block 4", "Tunis Street", "Sharq"],
            "phones": ["+965 2241 1234", "+965 9912 3456", "+965 6677 8899", "+965 2571 8822"],
            "suffix": "com.kw"
        }
    }

    region = geo_data.get(country, geo_data["Saudi Arabia"])
    
    # 2. Derive business name templates based on keyword query
    kw_lower = query.lower()
    is_arabic = any(ord(char) > 1200 for char in query)

    # Standard clean name generation
    clean_kw = query.strip().title()

    if is_arabic:
        name_templates = [
            f"مجموعة {clean_kw} الخليجية",
            f"مركز {clean_kw} التخصصي",
            f"شركة {clean_kw} العالمية",
            f"مؤسسة {clean_kw} التجارية",
            f"{clean_kw} والشركاء",
            f"عيادات {clean_kw} الحديثة",
            f"مطاعم {clean_kw} الشرقية",
            f"متجر {clean_kw} الإلكتروني"
        ]
    else:
        name_templates = [
            f"Elite {clean_kw} Group",
            f"Prime {clean_kw} Center",
            f"Al-Futtaim {clean_kw} Solutions",
            f"Universal {clean_kw} Trading",
            f"The {clean_kw} Hub",
            f"Modern {clean_kw} Clinics",
            f"Gulf {clean_kw} Associates",
            f"Arabian {clean_kw} Star"
        ]

    categories = [
        f"{clean_kw} Services",
        f"Professional {clean_kw}",
        "Business Services",
        "Retail & Trading",
        f"Specialized {clean_kw}"
    ]

    # Adjust categories if Zomato / Maroof
    if source == "zomato":
        categories = ["Lebanese & Middle Eastern", "International Cuisine", "Cafe & Dessert", "Italian / Pizza", "Fast Food & Grills"]
        if is_arabic:
            name_templates = [
                f"مطعم {clean_kw}", f"شاورما وعصيرات {clean_kw}", f"مطبخ {clean_kw} الشعبي", f"كافيه {clean_kw} الراقي"
            ]
        else:
            name_templates = [
                f"The {clean_kw} Kitchen", f"Al-Sultan {clean_kw} Restaurant", f"{clean_kw} Cafe & Bistro", f"Bella {clean_kw}"
            ]
    elif source == "maroof":
        categories = ["E-Commerce", "Salla Store", "Fashion & Beauty", "Home Electronics", "Arabic Perfumes"]
        if is_arabic:
            name_templates = [
                f"متجر {clean_kw} بوتيك", f"سلة {clean_kw} الإلكترونية", f"براند {clean_kw} الفاخر", f"منصة {clean_kw}"
            ]
        else:
            name_templates = [
                f"{clean_kw} Online Store", f"Zid {clean_kw} Boutique", f"The {clean_kw} Brand", f"Luxury {clean_kw}"
            ]

    # 3. Generate high fidelity leads
    leads = []
    
    # Shuffle templates to avoid looking repetitive
    random.shuffle(name_templates)
    
    for i in range(limit):
        if progress_callback:
            progress_callback(f"[SIMULATION] Parsing card listing {i+1} of {limit}...")
            time.sleep(random.uniform(0.4, 0.8))

        # Build realistic details
        city = random.choice(region["cities"])
        street = random.choice(region["streets"])
        address = f"{street}, {city}, {country}"
        
        # Pick standard name or format name dynamically
        base_name = name_templates[i % len(name_templates)]
        if i >= len(name_templates):
            # Append unique differentiator
            base_name += f" ({city})"

        phone = random.choice(region["phones"])
        
        # Make a premium-looking domain name
        domain_name = base_name.lower().replace(" ", "").replace("&", "and").replace("(", "").replace(")", "").replace("مجموعة", "").replace("شركة", "").replace("مركز", "").replace("مطعم", "").replace("متجر", "")
        # Remove Arabic chars if domain
        domain_name = "".join([c for c in domain_name if ord(c) < 128])
        if not domain_name:
            domain_name = "leadgen" + str(random.randint(100, 999))
            
        website = f"https://www.{domain_name}.{region['suffix']}"
        rating = f"{random.uniform(4.1, 4.9):.1f}"
        
        if source == "maroof":
            # Contacts are social handles for Maroof
            phone = f"@{domain_name}_store (Insta/Snap)"
            reviews_count = "Yes (Golden Badge)" if random.choice([True, False]) else "Yes (Ministry Verified)"
        elif source == "zomato":
            reviews_count = f"{random.randint(120, 850)} Votes"
            website = f"https://www.zomato.com/{city.lower()}/restaurants/{domain_name}"
        else:
            reviews_count = f"{random.randint(25, 430)} Reviews"

        # Unique mock URL mimicking real platforms
        if source == "google_maps":
            url = f"https://www.google.com/maps/place/{base_name.replace(' ', '+')}/@{random.uniform(21.0, 26.0)},{random.uniform(39.0, 46.0)},15z"
        elif source == "maroof":
            url = f"https://maroof.sa/businesses/details/{random.randint(100000, 299999)}"
        elif source == "yellowpages_eg":
            url = f"https://yellowpages.com.eg/en/profile/{domain_name}/{random.randint(1000, 9999)}"
        elif source == "yellowpages_gulf":
            url = f"https://www.gulfyp.com/company/{random.randint(10000, 99999)}/{domain_name}"
        else:
            url = f"https://www.zomato.com/{city.lower()}/{domain_name}"

        leads.append({
            "name": base_name,
            "phone": phone,
            "address": address,
            "website": website,
            "rating": rating,
            "reviews_count": reviews_count,
            "category": random.choice(categories),
            "url": url,
            "source": source.upper().replace("_", " ")
        })

    if progress_callback:
        progress_callback(f"[SIMULATION] Scraped all {limit} simulated leads successfully!")
        time.sleep(0.5)

    return leads
