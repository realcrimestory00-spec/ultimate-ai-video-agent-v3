
"""
Ultimate AI Video Agent V3
Country and cultural localization engine.
"""

from typing import Any


class CountryLocalization:
    """Provide country-specific video production context."""

    COUNTRIES = {
        "USA": {
            "name": "United States",
            "language": "American English",
            "accent": "General American",
            "currency": "USD",
            "distance_unit": "miles",
            "temperature_unit": "Fahrenheit",
            "driving_side": "right",
            "visual_context": "American cities, suburbs, homes and architecture",
            "cultural_context": "Contemporary American lifestyle and social context",
        },
        "UK": {
            "name": "United Kingdom",
            "language": "British English",
            "accent": "Modern British English",
            "currency": "GBP",
            "distance_unit": "miles",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "British streets, homes, architecture and landscapes",
            "cultural_context": "Contemporary British lifestyle and social context",
        },
        "Canada": {
            "name": "Canada",
            "language": "Canadian English",
            "accent": "Canadian English",
            "currency": "CAD",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Canadian cities, suburbs, homes and landscapes",
            "cultural_context": "Contemporary Canadian lifestyle",
        },
        "Australia": {
            "name": "Australia",
            "language": "Australian English",
            "accent": "General Australian",
            "currency": "AUD",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "Australian cities, coastal areas and architecture",
            "cultural_context": "Contemporary Australian lifestyle",
        },
        "Germany": {
            "name": "Germany",
            "language": "German",
            "accent": "Standard German",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "German cities, buildings and streets",
            "cultural_context": "Contemporary German lifestyle",
        },
        "France": {
            "name": "France",
            "language": "French",
            "accent": "Standard French",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "French streets, architecture and landscapes",
            "cultural_context": "Contemporary French lifestyle",
        },
        "Spain": {
            "name": "Spain",
            "language": "Spanish",
            "accent": "European Spanish",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Spanish cities, buildings and streets",
            "cultural_context": "Contemporary Spanish lifestyle",
        },
        "Italy": {
            "name": "Italy",
            "language": "Italian",
            "accent": "Standard Italian",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Italian cities, historic buildings and streets",
            "cultural_context": "Contemporary Italian lifestyle",
        },
        "Netherlands": {
            "name": "Netherlands",
            "language": "Dutch",
            "accent": "Standard Dutch",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Dutch canals, homes and urban architecture",
            "cultural_context": "Contemporary Dutch lifestyle",
        },
        "Switzerland": {
            "name": "Switzerland",
            "language": "German, French or Italian",
            "accent": "Regional Swiss language varieties",
            "currency": "CHF",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Swiss towns, Alpine landscapes and architecture",
            "cultural_context": "Contemporary Swiss lifestyle",
        },
        "Sweden": {
            "name": "Sweden",
            "language": "Swedish",
            "accent": "Standard Swedish",
            "currency": "SEK",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Swedish cities, homes and Nordic landscapes",
            "cultural_context": "Contemporary Swedish lifestyle",
        },
        "Norway": {
            "name": "Norway",
            "language": "Norwegian",
            "accent": "Standard Norwegian",
            "currency": "NOK",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Norwegian towns, fjords and Nordic landscapes",
            "cultural_context": "Contemporary Norwegian lifestyle",
        },
        "Denmark": {
            "name": "Denmark",
            "language": "Danish",
            "accent": "Standard Danish",
            "currency": "DKK",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "Danish cities, homes and coastal settings",
            "cultural_context": "Contemporary Danish lifestyle",
        },
        "Ireland": {
            "name": "Ireland",
            "language": "English or Irish",
            "accent": "Irish English",
            "currency": "EUR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "Irish towns, countryside and architecture",
            "cultural_context": "Contemporary Irish lifestyle",
        },
        "New Zealand": {
            "name": "New Zealand",
            "language": "New Zealand English",
            "accent": "General New Zealand",
            "currency": "NZD",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "New Zealand cities and natural landscapes",
            "cultural_context": "Contemporary New Zealand lifestyle",
        },
        "Japan": {
            "name": "Japan",
            "language": "Japanese",
            "accent": "Standard Japanese",
            "currency": "JPY",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "Japanese streets, homes and architecture",
            "cultural_context": "Contemporary Japanese lifestyle",
        },
        "South Korea": {
            "name": "South Korea",
            "language": "Korean",
            "accent": "Standard South Korean Korean",
            "currency": "KRW",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "South Korean cities and architecture",
            "cultural_context": "Contemporary South Korean lifestyle",
        },
        "Singapore": {
            "name": "Singapore",
            "language": "English, Mandarin, Malay or Tamil",
            "accent": "Singapore English",
            "currency": "SGD",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "Singaporean urban architecture and streets",
            "cultural_context": "Contemporary multicultural Singaporean lifestyle",
        },
        "UAE": {
            "name": "United Arab Emirates",
            "language": "Arabic or English",
            "accent": "Modern Standard Arabic or regional English",
            "currency": "AED",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "right",
            "visual_context": "UAE cities, desert landscapes and architecture",
            "cultural_context": "Contemporary Emirati and multicultural lifestyle",
        },
        "India": {
            "name": "India",
            "language": "Hindi, English or regional languages",
            "accent": "Indian English or selected regional accent",
            "currency": "INR",
            "distance_unit": "kilometres",
            "temperature_unit": "Celsius",
            "driving_side": "left",
            "visual_context": "Indian cities, towns, homes and architecture",
            "cultural_context": "Contemporary Indian regional and social context",
        },
    }

    def get_available_countries(self) -> list[str]:
        """Return all predefined country options."""
        return list(self.COUNTRIES.keys()) + ["Custom"]

    def get_country_profile(self, country: str) -> dict[str, Any]:
        """Return localization settings for a country."""

        profile = self.COUNTRIES.get(country)

        if not profile:
            raise ValueError(
                f"Country '{country}' is not configured. "
                "Use Custom with a user-provided profile."
            )

        return profile.copy()

    def create_custom_profile(
        self,
        country_name: str,
        language: str,
        accent: str = "User specified",
        currency: str = "User specified",
        distance_unit: str = "User specified",
        temperature_unit: str = "User specified",
        visual_context: str = "User specified",
        cultural_context: str = "User specified",
    ) -> dict[str, Any]:
        """Create localization settings for a custom country or region."""

        if not country_name.strip():
            raise ValueError("Country or region name is required.")

        if not language.strip():
            raise ValueError("Language is required.")

        return {
            "name": country_name,
            "language": language,
            "accent": accent,
            "currency": currency,
            "distance_unit": distance_unit,
            "temperature_unit": temperature_unit,
            "visual_context": visual_context,
            "cultural_context": cultural_context,
        }

    def build_localization_prompt(
        self,
        country: str,
        city: str | None = None,
        custom_profile: dict[str, Any] | None = None,
        additional_details: str = "",
    ) -> str:
        """Build a country-aware production prompt."""

        if country == "Custom":
            if not custom_profile:
                raise ValueError(
                    "Custom country profile is required."
                )
            profile = custom_profile
        else:
            profile = self.get_country_profile(country)

        return f"""
TARGET COUNTRY:
{profile.get('name', country)}

CITY OR REGION:
{city or 'Choose an appropriate location'}

LANGUAGE:
{profile.get('language', 'User selected')}

ACCENT:
{profile.get('accent', 'User selected')}

CURRENCY:
{profile.get('currency', 'User selected')}

DISTANCE UNIT:
{profile.get('distance_unit', 'User selected')}

TEMPERATURE UNIT:
{profile.get('temperature_unit', 'User selected')}

VISUAL CONTEXT:
{profile.get('visual_context', 'User specified')}

CULTURAL CONTEXT:
{profile.get('cultural_context', 'User specified')}

LOCALIZATION RULES:
- Use authentic locations and architecture appropriate to the selected region.
- Adapt clothing, homes, streets, vehicles and environmental details.
- Use culturally appropriate examples and everyday objects.
- Match spoken language and accent to the selected audience.
- Use the correct local currency and measurement units.
- Avoid mixing unrelated countries or cultural settings.
- Do not invent specific local facts or traditions.

ADDITIONAL DETAILS:
{additional_details}
""".strip()
