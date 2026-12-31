
"""
Ultimate AI Video Agent V3
Character and visual continuity management.
"""

from typing import Any


class CharacterConsistency:
    """Maintain consistent character identities across scenes."""

    def __init__(self):
        self.characters: dict[str, dict[str, Any]] = {}

    def create_character(
        self,
        character_id: str,
        name: str,
        age_appearance: str = "User specified",
        face_description: str = "",
        hairstyle: str = "",
        body_type: str = "",
        clothing: str = "",
        voice_description: str = "",
        reference_image: str | None = None,
        additional_details: str = "",
    ) -> dict[str, Any]:
        """Create a reusable character identity profile."""

        if not character_id.strip():
            raise ValueError("Character ID is required.")

        if not name.strip():
            raise ValueError("Character name is required.")

        profile = {
            "character_id": character_id,
            "name": name,
            "age_appearance": age_appearance,
            "face_description": face_description,
            "hairstyle": hairstyle,
            "body_type": body_type,
            "clothing": clothing,
            "voice_description": voice_description,
            "reference_image": reference_image,
            "additional_details": additional_details,
            "identity_locked": True,
            "created": True,
        }

        self.characters[character_id] = profile
        return profile.copy()

    def get_character(
        self,
        character_id: str,
    ) -> dict[str, Any]:
        """Retrieve a character identity profile."""

        if character_id not in self.characters:
            raise KeyError(
                f"Character not found: {character_id}"
            )

        return self.characters[character_id].copy()

    def update_character(
        self,
        character_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        """Update permitted character properties."""

        if character_id not in self.characters:
            raise KeyError(
                f"Character not found: {character_id}"
            )

        protected_fields = {
            "character_id",
            "created",
            "identity_locked",
        }

        for key, value in updates.items():
            if key not in protected_fields:
                self.characters[character_id][key] = value

        return self.get_character(character_id)

    def build_character_prompt(
        self,
        character_id: str,
        scene_action: str,
        scene_expression: str = "",
        scene_clothing: str | None = None,
        allow_clothing_change: bool = False,
    ) -> str:
        """Build a scene prompt using the saved character identity."""

        character = self.get_character(character_id)

        clothing = character.get("clothing", "")

        if allow_clothing_change and scene_clothing:
            clothing = scene_clothing

        return f"""
CHARACTER IDENTITY:
{character['name']}

IDENTITY CONSISTENCY - MANDATORY:
- Preserve the same facial identity in every scene.
- Preserve facial structure and distinguishing features.
- Preserve the hairstyle unless explicitly changed by the user.
- Preserve the defined body type and proportions.
- Do not randomly change the character's apparent age.
- Do not create duplicate versions of the character.
- Do not substitute another person or face.

AGE APPEARANCE:
{character['age_appearance']}

FACE:
{character['face_description']}

HAIRSTYLE:
{character['hairstyle']}

BODY TYPE:
{character['body_type']}

CLOTHING:
{clothing}

VOICE:
{character['voice_description']}

SCENE ACTION:
{scene_action}

FACIAL EXPRESSION:
{scene_expression}

ADDITIONAL DETAILS:
{character['additional_details']}
""".strip()

    def validate_scene_continuity(
        self,
        character_id: str,
        scene_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Check whether a scene includes required identity information."""

        character = self.get_character(character_id)

        required_fields = [
            "face_description",
            "hairstyle",
            "body_type",
        ]

        missing_fields = [
            field
            for field in required_fields
            if not character.get(field)
        ]

        scene_character = scene_data.get("character", {})

        return {
            "character_id": character_id,
            "character_name": character["name"],
            "identity_locked": True,
            "missing_profile_fields": missing_fields,
            "scene_has_character_data": bool(scene_character),
            "ready_for_review": (
                not missing_fields and bool(scene_character)
            ),
        }

    def list_characters(self) -> list[dict[str, Any]]:
        """List all saved character profiles."""

        return [
            {
                "character_id": profile["character_id"],
                "name": profile["name"],
                "identity_locked": profile["identity_locked"],
            }
            for profile in self.characters.values()
        ]
        
