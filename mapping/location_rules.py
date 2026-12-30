"""Parsing lokasi mentah menjadi kota, negara, benua, dan kelompok wilayah.

Data portal sangat beragam: nama negara, daftar puluhan negara, nama kota,
"Worldwide", "Remote", sampai string kosong. Modul ini sengaja deterministik
dan dapat diaudit — tidak ada model/statistik, hanya kamus + aturan.

Kelompok wilayah (`region_group`) dipakai untuk analisis geografis D2/G4.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Kamus negara: nama kanonik | kode | benua | kelompok wilayah
# Alias dipisah dengan "~".
# ---------------------------------------------------------------------------

_COUNTRY_TABLE = """
United States|US|NA|North America~USA~US~U.S.~U.S.A.~United States of America~America
Canada|CA|NA|North America
Mexico|MX|NA|Latin America~México
Brazil|BR|SA|Latin America~Brasil
Argentina|AR|SA|Latin America
Chile|CL|SA|Latin America
Colombia|CO|SA|Latin America
Peru|PE|SA|Latin America~Perú
Uruguay|UY|SA|Latin America
Paraguay|PY|SA|Latin America
Bolivia|BO|SA|Latin America
Ecuador|EC|SA|Latin America
Venezuela|VE|SA|Latin America
Costa Rica|CR|NA|Latin America
Panama|PA|NA|Latin America
Guatemala|GT|NA|Latin America
Honduras|HN|NA|Latin America
El Salvador|SV|NA|Latin America
Nicaragua|NI|NA|Latin America
Dominican Republic|DO|NA|Latin America
Jamaica|JM|NA|Latin America
Trinidad and Tobago|TT|NA|Latin America
Barbados|BB|NA|Latin America
Bahamas|BS|NA|Latin America
Puerto Rico|PR|NA|Latin America
Saint Kitts and Nevis|KN|NA|Latin America
Antigua and Barbuda|AG|NA|Latin America
United Kingdom|GB|EU|Europe~UK~U.K.~Britain~Great Britain~England~Scotland~Wales~Northern Ireland
Ireland|IE|EU|Europe~Republic of Ireland
France|FR|EU|Europe
Germany|DE|EU|Europe~Deutschland
Netherlands|NL|EU|Europe~Nederland~Holland
Belgium|BE|EU|Europe
Luxembourg|LU|EU|Europe
Switzerland|CH|EU|Europe~Schweiz~Suisse
Austria|AT|EU|Europe~Österreich
Spain|ES|EU|Europe~España
Portugal|PT|EU|Europe
Italy|IT|EU|Europe~Italia
Greece|GR|EU|Europe~Hellas
Malta|MT|EU|Europe
Cyprus|CY|EU|Europe
Poland|PL|EU|Europe~Polska
Czechia|CZ|EU|Europe~Czech Republic
Slovakia|SK|EU|Europe
Hungary|HU|EU|Europe
Romania|RO|EU|Europe
Bulgaria|BG|EU|Europe
Serbia|RS|EU|Europe
Croatia|HR|EU|Europe
Slovenia|SI|EU|Europe
Bosnia and Herzegovina|BA|EU|Europe
Albania|AL|EU|Europe
North Macedonia|MK|EU|Europe
Montenegro|ME|EU|Europe
Kosovo|XK|EU|Europe
Moldova|MD|EU|Europe
Ukraine|UA|EU|Europe
Belarus|BY|EU|Europe
Lithuania|LT|EU|Europe
Latvia|LV|EU|Europe
Estonia|EE|EU|Europe
Finland|FI|EU|Europe
Sweden|SE|EU|Europe
Norway|NO|EU|Europe
Denmark|DK|EU|Europe
Iceland|IS|EU|Europe
Turkey|TR|EU|Europe~Türkiye
Russia|RU|EU|Europe~Russian Federation
Georgia|GE|EU|Europe
Armenia|AM|EU|Europe
Azerbaijan|AZ|EU|Europe
Kazakhstan|KZ|AS|Europe
Uzbekistan|UZ|AS|Europe
Israel|IL|AS|Middle East
United Arab Emirates|AE|AS|Middle East~UAE~Emirates
Saudi Arabia|SA|AS|Middle East
Qatar|QA|AS|Middle East
Kuwait|KW|AS|Middle East
Bahrain|BH|AS|Middle East
Oman|OM|AS|Middle East
Jordan|JO|AS|Middle East
Lebanon|LB|AS|Middle East
Egypt|EG|AF|Middle East
Morocco|MA|AF|Middle East
Tunisia|TN|AF|Middle East
Algeria|DZ|AF|Middle East
Nigeria|NG|AF|Sub-Saharan Africa
Ghana|GH|AF|Sub-Saharan Africa
Kenya|KE|AF|Sub-Saharan Africa
South Africa|ZA|AF|Sub-Saharan Africa
Tanzania|TZ|AF|Sub-Saharan Africa
Uganda|UG|AF|Sub-Saharan Africa
Zambia|ZM|AF|Sub-Saharan Africa
Zimbabwe|ZW|AF|Sub-Saharan Africa
Botswana|BW|AF|Sub-Saharan Africa
Namibia|NA|AF|Sub-Saharan Africa
Mozambique|MZ|AF|Sub-Saharan Africa
Angola|AO|AF|Sub-Saharan Africa
Cameroon|CM|AF|Sub-Saharan Africa
Cote d'Ivoire|CI|AF|Sub-Saharan Africa~Ivory Coast
Senegal|SN|AF|Sub-Saharan Africa
Mauritius|MU|AF|Sub-Saharan Africa
India|IN|AS|South Asia~Bharat
Pakistan|PK|AS|South Asia
Bangladesh|BD|AS|South Asia
Sri Lanka|LK|AS|South Asia
Nepal|NP|AS|South Asia
Bhutan|BT|AS|South Asia
Maldives|MV|AS|South Asia
China|CN|AS|East Asia
Hong Kong|HK|AS|East Asia
Taiwan|TW|AS|East Asia
Japan|JP|AS|East Asia
South Korea|KR|AS|East Asia~Korea
Mongolia|MN|AS|East Asia
Singapore|SG|AS|Southeast Asia
Malaysia|MY|AS|Southeast Asia
Indonesia|ID|AS|Southeast Asia
Philippines|PH|AS|Southeast Asia
Vietnam|VN|AS|Southeast Asia~Viet Nam
Thailand|TH|AS|Southeast Asia
Cambodia|KH|AS|Southeast Asia
Laos|LA|AS|Southeast Asia
Myanmar|MM|AS|Southeast Asia
Brunei|BN|AS|Southeast Asia
Timor-Leste|TL|AS|Southeast Asia
Australia|AU|OC|Oceania
New Zealand|NZ|OC|Oceania
Fiji|FJ|OC|Oceania
Papua New Guinea|PG|OC|Oceania
"""

# Kota -> (negara kanonik, kode). Hanya kota yang benar-benar muncul di data
# ditambah beberapa kota besar sebagai cadangan.
_CITY_TABLE = """
london|United Kingdom|GB~london shoreditch~uk london~london office
birmingham|United Kingdom|GB
manchester|United Kingdom|GB
leeds|United Kingdom|GB
bristol|United Kingdom|GB
cardiff|United Kingdom|GB
hatfield|United Kingdom|GB
leamington spa|United Kingdom|GB
berlin|Germany|DE~berlin office
munich|Germany|DE~munchen~munich bayern
hamburg|Germany|DE
cologne|Germany|DE~koln
frankfurt am main|Germany|DE~frankfurt
dresden|Germany|DE
heidelberg|Germany|DE
leipzig|Germany|DE
offenbach|Germany|DE
kassel|Germany|DE
bonn|Germany|DE
dortmund|Germany|DE
norderstedt|Germany|DE
wuppertal|Germany|DE
grunwald|Germany|DE
karlsruhe|Germany|DE
duisburg|Germany|DE
paris|France|FR
lyon|France|FR
bordeaux|France|FR
ivry sur seine|France|FR
saint denis|France|FR
carquefou|France|FR
chaponost|France|FR
amsterdam|Netherlands|NL
utrecht|Netherlands|NL
de meern|Netherlands|NL
almere|Netherlands|NL
rotterdam|Netherlands|NL
zurich|Switzerland|CH~zurich zurich
geneva|Switzerland|CH
bern|Switzerland|CH
liebefeld|Switzerland|CH
new york|United States|US~nyc
san francisco|United States|US
austin|United States|US
seattle|United States|US
boston|United States|US
chicago|United States|US
denver|United States|US
atlanta|United States|US
miami|United States|US
los angeles|United States|US
washington|United States|US
toronto|Canada|CA
vancouver|Canada|CA
montreal|Canada|CA
sydney|Australia|AU
melbourne|Australia|AU
singapore|Singapore|SG
bengaluru|India|IN~bangalore
mumbai|India|IN
delhi|India|IN~new delhi
hyderabad|India|IN
pune|India|IN
chennai|India|IN
manila|Philippines|PH
jakarta|Indonesia|ID
kuala lumpur|Malaysia|MY
bangkok|Thailand|TH
hanoi|Vietnam|VN
ho chi minh city|Vietnam|VN
tokyo|Japan|JP
seoul|South Korea|KR
shanghai|China|CN
beijing|China|CN
shenzhen|China|CN
taipei|Taiwan|TW
dubai|United Arab Emirates|AE
tel aviv|Israel|IL
cairo|Egypt|EG
lagos|Nigeria|NG
nairobi|Kenya|KE
cape town|South Africa|ZA
johannesburg|South Africa|ZA
sao paulo|Brazil|BR
rio de janeiro|Brazil|BR
buenos aires|Argentina|AR
santiago|Chile|CL
bogota|Colombia|CO
mexico city|Mexico|MX
lima|Peru|PE
"""

REGION_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\beurope\b|\bemea\b", "Europe"),
    (r"\blatam\b|latin america", "Latin America"),
    (r"\bapac\b|asia pacific", "Asia-Pacific"),
    (r"\bmena\b", "Middle East"),
    (r"\bnorth america\b", "North America"),
    (r"\bafrica\b", "Sub-Saharan Africa"),
)

GLOBAL_TOKENS = {"worldwide", "global", "anywhere", "remote", "remote job", "all locations"}


def _ascii_lower(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _build_countries() -> dict[str, tuple[str, str, str, str]]:
    table: dict[str, tuple[str, str, str, str]] = {}
    for line in _COUNTRY_TABLE.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        canonical, code, continent, region_field = line.split("|")
        region, *aliases = region_field.split("~")
        for alias in [canonical, *aliases]:
            table[_ascii_lower(alias)] = (canonical, code, continent, region)
    return table


def _build_cities() -> dict[str, tuple[str, str]]:
    table: dict[str, tuple[str, str]] = {}
    for line in _CITY_TABLE.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        city, country, code = line.split("|")
        for alias in city.split("~"):
            table[_ascii_lower(alias)] = (country, code)
    return table


COUNTRIES = _build_countries()
CITIES = _build_cities()


@dataclass(frozen=True)
class LocationAssignment:
    city: str | None
    country: str | None
    country_code: str | None
    continent: str | None
    region_group: str
    is_multi_country: bool
    matched: bool


def _region_for(countries: set[str]) -> str:
    regions = {COUNTRIES[_ascii_lower(c)][3] for c in countries if _ascii_lower(c) in COUNTRIES}
    if len(regions) == 1:
        return regions.pop()
    return "Global"


def parse_location(raw: str | None) -> LocationAssignment:
    """Petakan satu string lokasi mentah menjadi komponen analitis."""
    text = _ascii_lower(raw)
    if not text:
        return LocationAssignment(None, None, None, None, "Unknown", False, False)
    if text in GLOBAL_TOKENS:
        return LocationAssignment(None, None, None, None, "Global", False, True)

    if "worldwide" in text:
        return LocationAssignment(None, None, None, None, "Global", True, True)

    # Pisah per koma SEBELUM normalisasi (normalisasi mengubah koma jadi spasi).
    parts = [_ascii_lower(p) for p in str(raw or "").split(",") if p.strip()]
    city: str | None = None
    found: dict[str, tuple[str, str, str, str]] = {}

    for part in parts:
        # cocokkan kota (paling spesifik) lalu negara
        for alias, (country, code) in CITIES.items():
            if part == alias or part.startswith(alias + " ") or part.endswith(" " + alias):
                city = city or alias.title()
                found[_ascii_lower(country)] = COUNTRIES[_ascii_lower(country)]
                break
        else:
            for alias, info in COUNTRIES.items():
                if re.search(rf"\b{re.escape(alias)}\b", part):
                    found[_ascii_lower(info[0])] = info
                    break

    if not found:
        for pattern, region in REGION_PATTERNS:
            if re.search(pattern, text):
                return LocationAssignment(None, None, None, None, region, False, True)
        return LocationAssignment(None, None, None, None, "Unknown", False, False)

    if len(found) > 1:
        return LocationAssignment(
            city, "Multiple countries", None, "Multiple",
            _region_for(set(found)), True, True,
        )

    country_key, (country, code, continent, region) = next(iter(found.items()))
    return LocationAssignment(city, country, code, continent, region, False, True)