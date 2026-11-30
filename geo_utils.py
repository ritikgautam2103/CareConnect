"""
Geographic utilities for CareConnect India:
- Built-in Indian city, locality, and pincode coordinate resolver
- Haversine distance computation in kilometers
"""

import math
import re
from typing import Optional, Tuple

# Coordinates (lat, lon) for major Indian cities and popular localities
INDIA_LOCATIONS = {
    # Lucknow & Uttar Pradesh
    "gomti nagar": (26.8500, 81.0050, "Lucknow, UP"),
    "hazratganj": (26.8467, 80.9462, "Lucknow, UP"),
    "aliganj": (26.8962, 80.9446, "Lucknow, UP"),
    "indira nagar lucknow": (26.8768, 80.9968, "Lucknow, UP"),
    "indira nagar": (26.8768, 80.9968, "Lucknow, UP"),
    "alambagh": (26.8124, 80.9030, "Lucknow, UP"),
    "chowk lucknow": (26.8662, 80.9102, "Lucknow, UP"),
    "mahanagar": (26.8765, 80.9588, "Lucknow, UP"),
    "ashiyana": (26.7875, 80.9189, "Lucknow, UP"),
    "lucknow": (26.8467, 80.9462, "Lucknow, UP"),
    "kanpur": (26.4499, 80.3319, "Kanpur, UP"),
    "varanasi": (25.3176, 82.9739, "Varanasi, UP"),
    "agra": (27.1767, 78.0081, "Agra, UP"),
    "prayagraj": (25.4358, 81.8463, "Prayagraj, UP"),
    "noida": (28.5355, 77.3910, "Noida, UP"),
    "greater noida": (28.4744, 77.5040, "Greater Noida, UP"),
    "ghaziabad": (28.6692, 77.4538, "Ghaziabad, UP"),

    # Delhi NCR
    "connaught place": (28.6315, 77.2167, "New Delhi, DL"),
    "saket": (28.5245, 77.2066, "New Delhi, DL"),
    "dwarka": (28.5921, 77.0460, "New Delhi, DL"),
    "rohini": (28.7495, 77.0565, "New Delhi, DL"),
    "lajpat nagar": (28.5677, 77.2433, "New Delhi, DL"),
    "south delhi": (28.5355, 77.2410, "New Delhi, DL"),
    "delhi": (28.6139, 77.2090, "New Delhi, DL"),
    "new delhi": (28.6139, 77.2090, "New Delhi, DL"),
    "gurugram": (28.4595, 77.0266, "Gurugram, HR"),
    "gurgaon": (28.4595, 77.0266, "Gurugram, HR"),
    "faridabad": (28.4089, 77.3178, "Faridabad, HR"),

    # Mumbai & Maharashtra
    "bandra": (19.0596, 72.8295, "Mumbai, MH"),
    "andheri": (19.1136, 72.8697, "Mumbai, MH"),
    "dadar": (19.0178, 72.8478, "Mumbai, MH"),
    "powai": (19.1176, 72.9060, "Mumbai, MH"),
    "colaba": (18.9067, 72.8147, "Mumbai, MH"),
    "mumbai": (19.0760, 72.8777, "Mumbai, MH"),
    "thane": (19.2183, 72.9781, "Thane, MH"),
    "koregaon park": (18.5362, 73.8939, "Pune, MH"),
    "shivajinagar": (18.5308, 73.8475, "Pune, MH"),
    "kothrud": (18.5074, 73.8077, "Pune, MH"),
    "pune": (18.5204, 73.8567, "Pune, MH"),
    "nagpur": (21.1458, 79.0882, "Nagpur, MH"),

    # Bengaluru & Karnataka
    "koramangala": (12.9352, 77.6245, "Bengaluru, KA"),
    "indiranagar": (12.9784, 77.6408, "Bengaluru, KA"),
    "whitefield": (12.9698, 77.7500, "Bengaluru, KA"),
    "jayanagar": (12.9308, 77.5838, "Bengaluru, KA"),
    "bengaluru": (12.9716, 77.5946, "Bengaluru, KA"),
    "bangalore": (12.9716, 77.5946, "Bengaluru, KA"),
    "mysuru": (12.2958, 76.6394, "Mysuru, KA"),

    # Hyderabad & Telangana
    "banjara hills": (17.4156, 78.4347, "Hyderabad, TS"),
    "madhapur": (17.4486, 78.3908, "Hyderabad, TS"),
    "secunderabad": (17.4399, 78.4983, "Hyderabad, TS"),
    "hyderabad": (17.3850, 78.4867, "Hyderabad, TS"),

    # Chennai & Tamil Nadu
    "t nagar": (13.0418, 80.2341, "Chennai, TN"),
    "adyar": (13.0012, 80.2565, "Chennai, TN"),
    "anna nagar": (13.0850, 80.2101, "Chennai, TN"),
    "chennai": (13.0827, 80.2707, "Chennai, TN"),
    "coimbatore": (11.0168, 76.9558, "Coimbatore, TN"),

    # Kolkata & West Bengal
    "salt lake": (22.5867, 88.4171, "Kolkata, WB"),
    "park street": (22.5513, 88.3526, "Kolkata, WB"),
    "ballygunge": (22.5280, 88.3659, "Kolkata, WB"),
    "kolkata": (22.5726, 88.3639, "Kolkata, WB"),

    # Other major Indian cities
    "jaipur": (26.9124, 75.7873, "Jaipur, RJ"),
    "malviya nagar jaipur": (26.8549, 75.8243, "Jaipur, RJ"),
    "vaishali nagar": (26.9116, 75.7438, "Jaipur, RJ"),
    "ahmedabad": (23.0225, 72.5714, "Ahmedabad, GJ"),
    "surat": (21.1702, 72.8311, "Surat, GJ"),
    "chandigarh": (30.7333, 76.7794, "Chandigarh, CH"),
    "patna": (25.5941, 85.1376, "Patna, BR"),
    "bhopal": (23.2599, 77.4126, "Bhopal, MP"),
    "indore": (22.7196, 75.8577, "Indore, MP"),
    "kochi": (9.9312, 76.2673, "Kochi, KL"),
    "thiruvananthapuram": (8.5241, 76.9366, "Thiruvananthapuram, KL"),
    "bhubaneswar": (20.2961, 85.8245, "Bhubaneswar, OD"),
    "guwahati": (26.1445, 91.7362, "Guwahati, AS"),
    "dehradun": (30.3165, 78.0322, "Dehradun, UK"),
    "ranchi": (23.3441, 85.3096, "Ranchi, JH"),
}

# Pincode prefix fallback mapping (India Post 2-3 digit prefixes)
PINCODE_PREFIXES = {
    "226": (26.8467, 80.9462, "Lucknow, UP"),
    "208": (26.4499, 80.3319, "Kanpur, UP"),
    "221": (25.3176, 82.9739, "Varanasi, UP"),
    "201": (28.5355, 77.3910, "Noida / Ghaziabad, UP"),
    "110": (28.6139, 77.2090, "New Delhi, DL"),
    "122": (28.4595, 77.0266, "Gurugram, HR"),
    "400": (19.0760, 72.8777, "Mumbai, MH"),
    "411": (18.5204, 73.8567, "Pune, MH"),
    "560": (12.9716, 77.5946, "Bengaluru, KA"),
    "500": (17.3850, 78.4867, "Hyderabad, TS"),
    "600": (13.0827, 80.2707, "Chennai, TN"),
    "700": (22.5726, 88.3639, "Kolkata, WB"),
    "302": (26.9124, 75.7873, "Jaipur, RJ"),
    "380": (23.0225, 72.5714, "Ahmedabad, GJ"),
    "160": (30.7333, 76.7794, "Chandigarh, CH"),
    "800": (25.5941, 85.1376, "Patna, BR"),
    "462": (23.2599, 77.4126, "Bhopal, MP"),
    "452": (22.7196, 75.8577, "Indore, MP"),
    "682": (9.9312, 76.2673, "Kochi, KL"),
}


def resolve_location(
    address: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> Tuple[float, float, str]:
    """
    Resolve a user's or doctor's address/city/pincode into (lat, lon, label).
    Defaults to Lucknow, UP if nothing matches.
    """
    if lat is not None and lon is not None:
        label = address.strip() if address and address.strip() else f"{lat:.3f}, {lon:.3f}"
        return float(lat), float(lon), label

    if not address or not address.strip():
        return 26.8467, 80.9462, "Lucknow, UP"

    cleaned = re.sub(r"[,.\-]+", " ", address.lower()).strip()

    # Check longest matching location keys first (e.g., "indira nagar lucknow" before "lucknow")
    sorted_keys = sorted(INDIA_LOCATIONS.keys(), key=len, reverse=True)
    for key in sorted_keys:
        if key in cleaned:
            la, lo, city_label = INDIA_LOCATIONS[key]
            # Special disambiguation: Indira Nagar in Bengaluru vs Lucknow
            if key == "indira nagar" and ("bengaluru" in cleaned or "bangalore" in cleaned):
                return 12.9784, 77.6408, "Indiranagar, Bengaluru"
            return la, lo, city_label

    # Check 6-digit Indian pincode
    pin_match = re.search(r"\b([1-8]\d{5})\b", cleaned)
    if pin_match:
        prefix = pin_match.group(1)[:3]
        if prefix in PINCODE_PREFIXES:
            return PINCODE_PREFIXES[prefix]

    # Fallback default (Lucknow, UP) while preserving user-entered label
    return 26.8467, 80.9462, address.strip()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)
