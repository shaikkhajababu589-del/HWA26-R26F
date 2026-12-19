"""
WorkConnect Village/Pincode Geocoding & Telugu Voice Parsing Helpers.
Provides offline-ready pincode/village lookup when GPS is turned off,
and Telugu/English/Hindi voice command parsing for registration & job search.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

# Offline village / pincode lookup (lat, lng, village, city, district, state)
PINCODE_LOOKUP: Dict[str, Tuple[float, float, str, str, str, str]] = {
    # Andhra Pradesh - Guntur / Mangalagiri / Tenali
    "522001": (16.3067, 80.4365, "Kothapet", "Guntur", "Guntur", "Andhra Pradesh"),
    "522002": (16.3086, 80.4398, "Brodipet", "Guntur", "Guntur", "Andhra Pradesh"),
    "522003": (16.3142, 80.4350, "Arundelpet", "Guntur", "Guntur", "Andhra Pradesh"),
    "522004": (16.3005, 80.4511, "Pattabhipuram", "Guntur", "Guntur", "Andhra Pradesh"),
    "522006": (16.3220, 80.4220, "Lakshmipuram", "Guntur", "Guntur", "Andhra Pradesh"),
    "522503": (16.4307, 80.5681, "Mangalagiri", "Mangalagiri", "Guntur", "Andhra Pradesh"),
    "522201": (16.2437, 80.6400, "Tenali", "Tenali", "Guntur", "Andhra Pradesh"),
    "522124": (16.0667, 80.5667, "Ponnur", "Ponnur", "Guntur", "Andhra Pradesh"),
    # Vijayawada / Krishna
    "520001": (16.5062, 80.6480, "Governorpet", "Vijayawada", "Krishna", "Andhra Pradesh"),
    "520002": (16.5150, 80.6320, "One Town", "Vijayawada", "Krishna", "Andhra Pradesh"),
    "520008": (16.4980, 80.6650, "Benz Circle", "Vijayawada", "Krishna", "Andhra Pradesh"),
    "520010": (16.5015, 80.6510, "Labbipet", "Vijayawada", "Krishna", "Andhra Pradesh"),
    "521001": (16.1875, 81.1389, "Machilipatnam", "Machilipatnam", "Krishna", "Andhra Pradesh"),
    "521301": (16.4345, 80.9939, "Gudivada", "Gudivada", "Krishna", "Andhra Pradesh"),
    # Visakhapatnam & Tirupati
    "530001": (17.6868, 83.2185, "Town Hall", "Visakhapatnam", "Visakhapatnam", "Andhra Pradesh"),
    "530016": (17.7285, 83.3075, "MVP Colony", "Visakhapatnam", "Visakhapatnam", "Andhra Pradesh"),
    "517501": (13.6288, 79.4192, "Tirupati", "Tirupati", "Chittoor", "Andhra Pradesh"),
    # Telangana
    "500001": (17.3850, 78.4867, "Abids", "Hyderabad", "Hyderabad", "Telangana"),
    "500003": (17.4399, 78.4983, "Secunderabad", "Secunderabad", "Hyderabad", "Telangana"),
    "500032": (17.4401, 78.3489, "Gachibowli", "Gachibowli", "Hyderabad", "Telangana"),
    "500081": (17.4483, 78.3915, "Madhapur", "Madhapur", "Hyderabad", "Telangana"),
    "506001": (17.9689, 79.5941, "Warangal", "Warangal", "Warangal", "Telangana"),
    "505001": (18.4386, 79.1288, "Karimnagar", "Karimnagar", "Karimnagar", "Telangana"),
    # Tamil Nadu
    "600001": (13.0827, 80.2707, "George Town", "Chennai", "Chennai", "Tamil Nadu"),
    "600017": (13.0418, 80.2341, "T Nagar", "T Nagar", "Chennai", "Tamil Nadu"),
    "600040": (13.0850, 80.2101, "Anna Nagar", "Anna Nagar", "Chennai", "Tamil Nadu"),
    "600042": (12.9815, 80.2180, "Velachery", "Velachery", "Chennai", "Tamil Nadu"),
    # Karnataka
    "560001": (12.9716, 77.5946, "MG Road", "Bangalore", "Bangalore", "Karnataka"),
    "560034": (12.9352, 77.6245, "Koramangala", "Koramangala", "Bangalore", "Karnataka"),
    "560038": (12.9784, 77.6408, "Indiranagar", "Indiranagar", "Bangalore", "Karnataka"),
    "560066": (12.9698, 77.7500, "Whitefield", "Whitefield", "Bangalore", "Karnataka"),
    # Maharashtra
    "400001": (18.9388, 72.8354, "Fort", "Mumbai", "Mumbai", "Maharashtra"),
    "400050": (19.0596, 72.8295, "Bandra", "Bandra", "Mumbai", "Maharashtra"),
    "400053": (19.1136, 72.8697, "Andheri", "Andheri", "Mumbai", "Maharashtra"),
    "411001": (18.5204, 73.8567, "Camp", "Pune", "Pune", "Maharashtra"),
    # Delhi
    "110001": (28.6315, 77.2167, "Connaught Place", "New Delhi", "New Delhi", "Delhi"),
    "110005": (28.6514, 77.1907, "Karol Bagh", "Karol Bagh", "New Delhi", "Delhi"),
    "110017": (28.5245, 77.2066, "Saket", "Saket", "South Delhi", "Delhi"),
}

# Build lowercase village/locality index
VILLAGE_LOOKUP: Dict[str, Tuple[str, float, float, str, str, str, str]] = {}
for _pin, (_lat, _lng, _vill, _city, _dist, _st) in PINCODE_LOOKUP.items():
    VILLAGE_LOOKUP[_vill.lower()] = (_pin, _lat, _lng, _vill, _city, _dist, _st)

# Telugu & English voice keyword mapping for roles & cities
TELUGU_ROLE_KEYWORDS: Dict[str, List[str]] = {
    "Electrician": ["ఎలక్ట్రీషియన్", "ఎలక్ట్రిక్", "కరెంట్", "వైరింగ్", "electrician", "current", "wiring", "electric"],
    "Plumber": ["ప్లంబర్", "పైప్", "నీరు", "కుళాయి", "plumber", "pipe", "water", "plumbing"],
    "Carpenter": ["కార్పెంటర్", "వడ్రంగి", "చెక్క", "ఫర్నీచర్", "carpenter", "wood", "furniture"],
    "Painter": ["పెయింటర్", "పెయింటింగ్", "రంగు", "painter", "paint", "painting"],
    "Mason": ["మేసన్", "మేస్త్రి", "తాపీ", "ఇటుక", "సిమెంట్", "mason", "mestri", "brick", "construction"],
    "Welder": ["వెల్డర్", "వెల్డింగ్", "ఇనుము", "welder", "welding", "iron"],
    "Driver": ["డ్రైవర్", "కారు", "ఆటో", "లారీ", "driver", "driving", "auto"],
    "Security Guard": ["సెక్యూరిటీ", "వాచ్‌మ్యాన్", "గార్డ్", "security", "watchman", "guard"],
    "Cleaner": ["క్లీనర్", "శుభ్రం", "పనిమనిషి", "cleaner", "cleaning", "housekeeping"],
    "Gardener": ["తోటమాలి", "గార్డనర్", "మొక్కలు", "gardener", "garden"],
    "Cook": ["వంట", "వంటమనిషి", "కుక్", "cook", "cooking", "chef"],
    "Helper": ["హెల్పర్", "సహాయకుడు", "కూలీ", "helper", "coolie", "labour"],
    "Mechanic": ["మెకానిక్", "రిపేర్", "బండి", "mechanic", "repair"],
    "AC Technician": ["ఏసీ", "ఎసి", "ac", "air conditioner", "cooling"],
    "Tailor": ["టైలర్", "కుట్టు", "బట్టలు", "tailor", "stitching"],
}

TELUGU_CITY_KEYWORDS: Dict[str, List[str]] = {
    "Guntur": ["గుంటూరు", "guntur", "brodipet", "బ్రోడిపేట", "arundelpet"],
    "Mangalagiri": ["మంగళగిరి", "mangalagiri"],
    "Tenali": ["తెనాలి", "tenali"],
    "Vijayawada": ["విజయవాడ", "vijayawada", "bezawada"],
    "Visakhapatnam": ["విశాఖపట్నం", "వైజాగ్", "visakhapatnam", "vizag"],
    "Tirupati": ["తిరుపతి", "tirupati"],
    "Hyderabad": ["హైదరాబాద్", "hyderabad", "secunderabad", "సికింద్రాబాద్"],
    "Chennai": ["చెన్నై", "chennai"],
    "Bangalore": ["బెంగళూరు", "bangalore", "bengaluru"],
    "Mumbai": ["ముంబై", "mumbai"],
    "Pune": ["పూణే", "pune"],
    "New Delhi": ["ఢిల్లీ", "delhi", "new delhi"],
}


def lookup_pincode_or_village(pincode: str = "", village: str = "") -> Optional[Dict[str, Any]]:
    pin = re.sub(r"\D", "", pincode or "")
    if pin and pin in PINCODE_LOOKUP:
        lat, lng, vill, city, dist, state = PINCODE_LOOKUP[pin]
        return {
            "pincode": pin,
            "village": vill,
            "city": city,
            "district": dist,
            "state": state,
            "latitude": lat,
            "longitude": lng,
            "source": "pincode",
        }
    v_key = (village or "").strip().lower()
    if v_key:
        if v_key in VILLAGE_LOOKUP:
            p, lat, lng, vill, city, dist, state = VILLAGE_LOOKUP[v_key]
            return {
                "pincode": p,
                "village": vill,
                "city": city,
                "district": dist,
                "state": state,
                "latitude": lat,
                "longitude": lng,
                "source": "village",
            }
        for name_key, info in VILLAGE_LOOKUP.items():
            if v_key in name_key or name_key in v_key:
                p, lat, lng, vill, city, dist, state = info
                return {
                    "pincode": p,
                    "village": vill,
                    "city": city,
                    "district": dist,
                    "state": state,
                    "latitude": lat,
                    "longitude": lng,
                    "source": "village",
                }
    return None


def parse_voice_query(transcript: str) -> Dict[str, Any]:
    text = (transcript or "").strip()
    low = text.lower()
    matched_role = ""
    for role, kws in TELUGU_ROLE_KEYWORDS.items():
        if any(kw.lower() in low for kw in kws):
            matched_role = role
            break

    matched_city = ""
    for city, kws in TELUGU_CITY_KEYWORDS.items():
        if any(kw.lower() in low for kw in kws):
            matched_city = city
            break

    pin_match = re.search(r"\b(\d{6})\b", text)
    matched_pin = pin_match.group(1) if pin_match else ""
    pin_info = lookup_pincode_or_village(pincode=matched_pin, village=matched_city) if (matched_pin or matched_city) else None

    phone_match = re.search(r"\b([6-9]\d{9})\b", re.sub(r"[\s\-]", "", text))
    matched_phone = phone_match.group(1) if phone_match else ""

    # Telugu summary text to read aloud
    if matched_role and matched_city:
        te_summary = f"{matched_city} లో {matched_role} ఉద్యోగాలు వెతుకుతున్నాము."
    elif matched_role:
        te_summary = f"{matched_role} ఉద్యోగాలు వెతుకుతున్నాము."
    elif matched_city:
        te_summary = f"{matched_city} లో ఉద్యోగాలు వెతుకుతున్నాము."
    else:
        te_summary = f'"{text}" కోసం ఉద్యోగాలు వెతుకుతున్నాము.'

    return {
        "transcript": text,
        "role": matched_role,
        "city": matched_city or (pin_info["city"] if pin_info else ""),
        "pincode": matched_pin or (pin_info["pincode"] if pin_info else ""),
        "phone": matched_phone,
        "locationInfo": pin_info,
        "searchQuery": matched_role or matched_city or text,
        "teluguSummary": te_summary,
    }


def build_telugu_job_alert(job: Dict[str, Any], distance_km: Optional[float] = None) -> str:
    role = job.get("role") or "పని"
    loc = job.get("location") or job.get("city") or ""
    wage = job.get("wageDisplay") or ""
    dist_part = f" మీకు {distance_km:.1f} కిలోమీటర్ల దూరంలో" if distance_km is not None else ""
    return f"కొత్త {role} ఉద్యోగం{dist_part} {loc} లో ఉంది. వేతనం {wage}. దరఖాస్తు చేయడానికి WorkConnect తెరవండి."
