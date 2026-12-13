import os
import re
import certifi
import airportsdata
import pycountry
from dotenv import load_dotenv
import requests
from tavily import TavilyClient

load_dotenv()

os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

API_KEY = os.getenv("AVIATION_API_KEY")

DEFAULT_ORIGIN_IATA="BBS"
BASE_URL = "https://api.aviationstack.com/v1/flights"
AIRPORTS = airportsdata.load('IATA')

COUNTRY_ALIASES = {
    "usa": "US",
    "u.s.a": "US",
    "u.s.": "US",
    "america": "US",
    "united states": "US",
    "uk": "GB",
    "u.k.": "GB",
    "britain": "GB",
    "england": "GB",
    "uae": "AE",
    "dubai": "AE",
    "south korea": "KR",
    "korea": "KR",
    "russia": "RU",
    "vietnam": "VN",
    "bangladesh": "BD",
    "india": "IN",
    "japan": "JP",
    "china": "CN",
    "singapore": "SG",
    "malaysia": "MY",
    "thailand": "TH",
    "indonesia": "ID",
    "nepal": "NP",
    "qatar": "QA",
    "saudi arabia": "SA",
    "turkey": "TR",
    "canada": "CA",
    "australia": "AU",
    "germany": "DE",
    "france": "FR",
    "italy": "IT",
    "spain": "ES",
}


# Preferred main airport for country-level search
COUNTRY_MAIN_AIRPORT = {
    "BD": "DAC",
    "IN": "DEL",
    "JP": "NRT",
    "US": "JFK",
    "GB": "LHR",
    "AE": "DXB",
    "SG": "SIN",
    "MY": "KUL",
    "TH": "BKK",
    "ID": "CGK",
    "CN": "PEK",
    "KR": "ICN",
    "NP": "KTM",
    "QA": "DOH",
    "SA": "JED",
    "TR": "IST",
    "CA": "YYZ",
    "AU": "SYD",
    "DE": "FRA",
    "FR": "CDG",
    "IT": "FCO",
    "ES": "MAD",
}




CITY_MAIN_AIRPORT = {
    "dhaka": "DAC",
    "delhi": "DEL",
    "new delhi": "DEL",
    "mumbai": "BOM",
    "kolkata": "CCU",
    "chennai": "MAA",
    "bangalore": "BLR",
    "bengaluru": "BLR",
    "tokyo": "NRT",
    "osaka": "KIX",
    "kyoto": "KIX",
    "new york": "JFK",
    "london": "LHR",
    "dubai": "DXB",
    "singapore": "SIN",
    "kuala lumpur": "KUL",
    "bangkok": "BKK",
    "doha": "DOH",
    "istanbul": "IST",
    "toronto": "YYZ",
    "sydney": "SYD",
    "paris": "CDG",
    "rome": "FCO",
    "madrid": "MAD",
    "frankfurt": "FRA",
}

def clean_text(text: str) -> str:
    """
    Clean the input text by removing special characters and extra spaces.

    Parameters:
    - text (str): The input text to clean.

    Returns:
    - str: The cleaned text.
    """
    text=text.lower().strip()
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    stop_words=['flight','flights','airport','airports','airline','airlines','plane','planes','departure','arrivals','arriving','departing','sightseeing','tourism','tourist','travel','travelling','trip','journey','voyage','holiday','vacation']
    words=[word for word in text.split() if word not in stop_words]
    return ' '.join(words).strip()

def get_country_name_to_code(text: str) -> str:
    """
    Get the ISO 3166-1 alpha-2 country code for a given country name.

    Parameters:
    - text (str): The name of the country.

    Returns:
    - str: The ISO 3166-1 alpha-2 country code, or None if not found.
    """
    country_name = clean_text(text)
    country_name = country_name.lower().strip()
    if country_name in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[country_name]
    
    try:
        country = pycountry.countries.lookup(country_name)
        return country.alpha_2
    except LookupError:
        pass
    
    for country in pycountry.countries:
        if country_name in country.name.lower():
            return country.alpha_2
    for alias, code in COUNTRY_ALIASES.items():
        if country_name == alias:
            return code
    return None

def airport_country_matches(airport: dict, country_code: str) -> bool:
    airport_country = str(airport.get("country", "")).upper().strip()

    if airport_country == country_code:
        return True

    try:
        country = pycountry.countries.get(alpha_2=country_code)
        if country and airport_country.lower() == country.name.lower():
            return True
    except Exception:
        pass

    return False

def get_best_airport_for_country(country_code: str):
    preferred = COUNTRY_MAIN_AIRPORT.get(country_code)

    if preferred and preferred in AIRPORTS:
        return preferred

    candidates = []

    for iata, airport in AIRPORTS.items():
        if not iata:
            continue

        if airport_country_matches(airport, country_code):
            name = str(airport.get("name", "")).lower()
            city = str(airport.get("city", "")).lower()

            score = 0

            if "international" in name:
                score += 50
            if "intl" in name:
                score += 40
            if "capital" in name:
                score += 20
            if city:
                score += 5

            candidates.append((score, iata))

    if not candidates:
        return None

    candidates.sort(reverse=True)
    return candidates[0][1]
# if not loc return none
# loc.strip() if loc else None
# if it is alr IATA return it if it is in airports
# clear text to get location
# if clean city in CITY_MAIN_AIRPORT return that
# if clean country in COUNTRY_MAIN_AIRPORT return that

def resolve_location_to_iata(loc: str) -> str:
    """
    Resolve a location string to its corresponding IATA airport code.

    Parameters:
    - loc (str): The location string (city, country, or IATA code).

    Returns:
    - str: The resolved IATA airport code, or None if not found.
    """
    if not loc:
        return None
    raw_loc = loc.strip()
    if re.fullmatch(r'^[A-Z]{3}$', raw_loc) and raw_loc.upper() in AIRPORTS:
        return raw_loc
    location_clean = clean_text(raw_loc)
    
    if not location_clean:
        return None
    if location_clean in CITY_MAIN_AIRPORT:
        return CITY_MAIN_AIRPORT[location_clean]
    country_code = get_country_name_to_code(location_clean)
    if country_code:
        airport_code =get_best_airport_for_country(country_code)
        if airport_code:
            return airport_code
    city_matches=[]
    for iata, airport in AIRPORTS.items():
        city = str(airport.get("city", "")).lower()
        name = str(airport.get("name", "")).lower()
        
        score = 0
        if city==location_clean:
            score += 100
        elif location_clean in city:
            score += 70
        if location_clean in name:
            score += 50
        if "international" in name:
            score += 10
        if score > 0:
            city_matches.append((score, iata))
    if city_matches:
        city_matches.sort(reverse=True)
        return city_matches[0][1]
    return None
def find_location_matches(query:str)->str:
    """
    Find matching locations based on a query string.

    Parameters:
    - query (str): The query string to search for.

    Returns:
    - list: A list of matching location strings.
    """
    q=query.lower().strip()
    mentions=[]
    
    for alias in COUNTRY_ALIASES.keys():
        if re.search(r'\b' + re.escape(alias) + r'\b', q):
            mentions.append(alias)
    for country in pycountry.countries:
        if len(country.name) > 4 and re.search(r'\b' + re.escape(country.name.lower()) + r'\b', q):
            mentions.append(country.name)
    for city in CITY_MAIN_AIRPORT.keys():
        if re.search(r'\b' + re.escape(city) + r'\b', q):
            mentions.append(city)
            
    unique_mentions = []
    for mention in mentions:
        if mention not in unique_mentions:
            unique_mentions.append(mention)
    return unique_mentions

def parse_route(query: str):
    """
    Returns:
    dep_iata, arr_iata

    Can return:
    None, None  -> global live flights
    DAC, NRT    -> filtered route
    DAC, None   -> all flights from DAC
    None, NRT   -> all flights to NRT
    """

    q = query.strip()
    q_lower = q.lower()

    # Global / all-country query
    global_keywords = [
        "all country",
        "all countries",
        "global flight",
        "global flights",
        "all flight",
        "all flights",
        "worldwide flight",
        "worldwide flights",
    ]

    if any(keyword in q_lower for keyword in global_keywords):
        return None, None

    # Direct IATA code route: DAC to NRT
    codes = re.findall(r"\b[A-Z]{3}\b", q)

    if len(codes) >= 2:
        dep = codes[0].upper()
        arr = codes[1].upper()
        return dep, arr

    # Pattern: from X to Y
    match = re.search(
        r"\bfrom\s+(.+?)\s+\bto\s+(.+?)(?:\s+(?:on|for|under|including|with|in|at)\b|[.!?]|$)",
        q_lower,
    )

    if match:
        origin_text = match.group(1)
        dest_text = match.group(2)

        dep_iata = resolve_location_to_iata(origin_text)
        arr_iata = resolve_location_to_iata(dest_text)

        return dep_iata, arr_iata

    # Pattern: to Y from X
    match = re.search(
        r"\bto\s+(.+?)\s+\bfrom\s+(.+?)(?:\s+(?:on|for|under|including|with|in|at)\b|[.!?]|$)",
        q_lower,
    )

    if match:
        dest_text = match.group(1)
        origin_text = match.group(2)

        dep_iata = resolve_location_to_iata(origin_text)
        arr_iata = resolve_location_to_iata(dest_text)

        return dep_iata, arr_iata

    # Pattern: flights from X
    match = re.search(r"\bfrom\s+(.+?)(?:[.!?]|$)", q_lower)

    if match:
        origin_text = match.group(1)
        dep_iata = resolve_location_to_iata(origin_text)
        return dep_iata, None

    # Pattern: flights to X
    match = re.search(r"\bto\s+(.+?)(?:[.!?]|$)", q_lower)

    if match:
        dest_text = match.group(1)
        arr_iata = resolve_location_to_iata(dest_text)
        return None, arr_iata

    # Fallback: find country/city mentions
    mentions = find_location_mentions(q)

    if len(mentions) >= 2:
        dep_iata = resolve_location_to_iata(mentions[0])
        arr_iata = resolve_location_to_iata(mentions[1])
        return dep_iata, arr_iata

    if len(mentions) == 1:
        arr_iata = resolve_location_to_iata(mentions[0])
        return DEFAULT_ORIGIN_IATA, arr_iata

    return None, None
def format_flight(flight: dict):
    airline = flight.get("airline", {}).get("name") or "Unknown airline"
    flight_number = flight.get("flight", {}).get("iata") or "Unknown flight number"
    status = flight.get("flight_status") or "Unknown"

    dep = flight.get("departure", {}) or {}
    arr = flight.get("arrival", {}) or {}

    dep_airport = dep.get("airport") or "Unknown departure airport"
    dep_iata = dep.get("iata") or "Unknown"
    dep_terminal = dep.get("terminal") or "N/A"
    dep_gate = dep.get("gate") or "N/A"
    dep_scheduled = dep.get("scheduled") or "Unknown"
    dep_delay = dep.get("delay")
    dep_delay_text = f"{dep_delay} minutes" if dep_delay is not None else "N/A"

    arr_airport = arr.get("airport") or "Unknown arrival airport"
    arr_iata = arr.get("iata") or "Unknown"
    arr_terminal = arr.get("terminal") or "N/A"
    arr_gate = arr.get("gate") or "N/A"
    arr_scheduled = arr.get("scheduled") or "Unknown"
    arr_delay = arr.get("delay")
    arr_delay_text = f"{arr_delay} minutes" if arr_delay is not None else "N/A"

    return f"""
         Airline: {airline}
         Flight: {flight_number}
         Status: {status}
         
         Departure:
         - Airport: {dep_airport}
         - IATA: {dep_iata}
         - Terminal: {dep_terminal}
         - Gate: {dep_gate}
         - Scheduled: {dep_scheduled}
         - Delay: {dep_delay_text}
         
         Arrival:
         - Airport: {arr_airport}
         - IATA: {arr_iata}
         - Terminal: {arr_terminal}
         - Gate: {arr_gate}
         - Scheduled: {arr_scheduled}
         - Delay: {arr_delay_text}
         """.strip()
         
def search_flights(query: str, limit: int = 10):
    if not API_KEY:
        return (
            "Flight API error: AVIATIONSTACK_API_KEY is missing.\n"
            "Please add this in your .env file:\n"
            "AVIATIONSTACK_API_KEY=your_api_key_here"
        )

    dep_iata, arr_iata = parse_route(query)

    params = {
        "access_key": API_KEY,
        "limit": min(limit, 100),
    }

    if dep_iata:
        params["dep_iata"] = dep_iata

    if arr_iata:
        params["arr_iata"] = arr_iata

    try:
        response = requests.get(BASE_URL, params=params, timeout=30)
        data = response.json()
    except requests.exceptions.RequestException as e:
        return f"Flight API request failed: {e}"
    except ValueError:
        return "Flight API returned invalid JSON."

    if "error" in data:
        error = data["error"]
        return (
            "Flight API error:\n"
            f"Code: {error.get('code', 'Unknown')}\n"
            f"Message: {error.get('message', 'Unknown error')}"
        )

    flight_data = data.get("data", [])

    if not flight_data:
        route_text = ""

        if dep_iata and arr_iata:
            route_text = f" for route {dep_iata} to {arr_iata}"
        elif dep_iata:
            route_text = f" from {dep_iata}"
        elif arr_iata:
            route_text = f" to {arr_iata}"

        return (
            f"No live flight data found{route_text}.\n\n"
            "Note: AviationStack provides live/status flight data, not ticket prices. "
            "For actual fare prices, use a flight-pricing API such as Amadeus."
        )

    route_info = "Global live flights"

    if dep_iata and arr_iata:
        route_info = f"Live flights from {dep_iata} to {arr_iata}"
    elif dep_iata:
        route_info = f"Live flights from {dep_iata}"
    elif arr_iata:
        route_info = f"Live flights to {arr_iata}"

    formatted_flights = [format_flight(flight) for flight in flight_data[:limit]]

    return f"{route_info}\n\n" + "\n\n---\n\n".join(formatted_flights)


if __name__ == "__main__":
    print(search_flights("Plan a 7 days Japan trip from Bangladesh"))
    print("\n" + "=" * 80 + "\n")
    print(search_flights("all country flight info")) 

    
            
        