
"""
Ultimate AI Video Agent V3
Universal Visual Style Engine.

Supports realistic, cinematic, animation, illustration,
stop-motion, experimental and custom visual styles.
"""

from typing import Any


class StyleEngine:
    """Manage visual styles and their production requirements."""

    STYLE_CATEGORIES = {
        "realistic": [
            "Ultra Realistic Live Action",
            "Photorealistic Cinematic",
            "Hyperrealistic CGI",
            "Realistic Live Action",
            "Documentary Style",
            "Smartphone Footage",
            "Photographic",
        ],
        "animation_2d": [
            "2D Animation",
            "Japanese Anime",
            "Manga Animation",
            "Western Cartoon",
            "Hand Drawn Animation",
            "Sketch Animation",
            "Pencil Drawing",
            "Ink Illustration",
            "Watercolor Animation",
            "Oil Painting Animation",
            "Motion Comics",
        ],
        "animation_3d": [
            "3D Animation",
            "3D Cartoon",
            "Realistic 3D CGI",
            "Low Poly 3D",
            "High Poly 3D",
            "Voxel Animation",
            "Game Cinematic",
        ],
        "paper_and_craft": [
            "Paper Board Animation",
            "Cardboard Animation",
            "Paper Craft Animation",
            "Paper Cutout Animation",
            "Paper Stop Motion",
            "Cardboard Stop Motion",
            "Cutout Animation",
            "Collage Animation",
            "Origami Animation",
        ],
        "stop_motion": [
            "Claymation",
            "Plasticine Animation",
            "Puppet Animation",
            "Marionette Animation",
            "Stop Motion",
            "Brick Figure Animation",
            "Toy Animation",
            "Miniature Set Animation",
            "Diorama Animation",
            "Silhouette Animation",
            "Shadow Puppet Animation",
        ],
        "educational": [
            "Whiteboard Animation",
            "Blackboard Animation",
            "Chalkboard Animation",
            "Motion Graphics",
            "Kinetic Typography",
            "Infographic Animation",
            "Explainer Animation",
            "Whiteboard Explainer",
            "Isometric Animation",
        ],
        "artistic": [
            "Watercolor Painting",
            "Oil Painting",
            "Hand Drawn Illustration",
            "Abstract Animation",
            "Experimental Animation",
            "Mixed Media",
            "Graphic Novel",
            "Comic Book Style",
            "Pixel Art",
        ],
        "genre_and_atmosphere": [
            "Fantasy",
            "Sci-Fi",
            "Horror",
            "Creepy",
            "Dark Surreal",
            "Gothic",
            "Glitch Art",
            "Retro",
            "Vintage Film",
            "Minimalist",
        ],
        "custom": [
            "Hybrid Style",
            "Custom User Defined",
        ],
    }

    STYLE_RULES = {
        "Ultra Realistic Live Action": {
            "rendering": "Natural photographic realism",
            "lighting": "Physically plausible natural lighting",
            "texture": "Detailed skin, fabric and environment textures",
            "motion": "Natural human and object movement",
            "camera": "Real-world cinematography",
        },
        "Photorealistic Cinematic": {
            "rendering": "High-end cinematic photorealism",
            "lighting": "Controlled cinematic lighting",
            "texture": "Detailed realistic materials",
            "motion": "Natural cinematic motion",
            "camera": "Professional film camera language",
        },
        "Documentary Style": {
            "rendering": "Authentic documentary visuals",
            "lighting": "Natural and practical lighting",
            "texture": "Real-world environmental details",
            "motion": "Observational camera movement",
            "camera": "Documentary camera language",
        },
        "Smartphone Footage": {
            "rendering": "Natural mobile-camera appearance",
            "lighting": "Realistic available light",
            "texture": "Authentic everyday details",
            "motion": "Subtle handheld camera movement",
            "camera": "Smartphone perspective",
        },
        "Japanese Anime": {
            "rendering": "Japanese anime visual language",
            "lighting": "Anime-style cinematic shading",
            "texture": "Consistent illustrated surfaces",
            "motion": "Expressive animated movement",
            "camera": "Anime-inspired composition",
        },
        "3D Animation": {
            "rendering": "Three-dimensional animated imagery",
            "lighting": "Consistent 3D scene lighting",
            "texture": "Defined 3D materials",
            "motion": "Smooth animated movement",
            "camera": "Three-dimensional camera staging",
        },
        "Paper Cutout Animation": {
            "rendering": "Layered paper cutout appearance",
            "lighting": "Soft physical craft shadows",
            "texture": "Visible paper fibers and edges",
            "motion": "Layered cutout movement",
            "camera": "Flat or dimensional craft staging",
        },
        "Claymation": {
            "rendering": "Handcrafted clay animation",
            "lighting": "Miniature studio lighting",
            "texture": "Visible clay fingerprints and surfaces",
            "motion": "Frame-by-frame stop motion",
            "camera": "Miniature set cinematography",
        },
        "Whiteboard Animation": {
            "rendering": "Hand-drawn whiteboard illustrations",
            "lighting": "Clean even lighting",
            "texture": "Marker and paper appearance",
            "motion": "Progressive drawing and revealing",
            "camera": "Clear instructional framing",
        },
        "Pixel Art": {
            "rendering": "Pixel-based digital artwork",
            "lighting": "Pixel-art shading and highlights",
            "texture": "Consistent pixel grid",
            "motion": "Sprite-based animation",
            "camera": "Pixel-art scene composition",
        },
    }

    def list_styles(self) -> dict[str, list[str]]:
        """Return all available visual style categories."""
        return self.STYLE_CATEGORIES.copy()

    def get_all_styles(self) -> list[str]:
        """Return a flat list of supported styles."""
        return [
            style
            for styles in self.STYLE_CATEGORIES.values()
            for style in styles
        ]

    def validate_style(self, visual_style: str) -> bool:
        """Check whether a visual style is supported."""
        return visual_style in self.get_all_styles()

    def get_style_category(self, visual_style: str) -> str | None:
        """Identify the category of a visual style."""
        for category, styles in self.STYLE_CATEGORIES.items():
            if visual_style in styles:
                return category
        return None

    def get_style_rules(self, visual_style: str) -> dict[str, str]:
        """Return style-specific production rules."""

        if not self.validate_style(visual_style):
            raise ValueError(
                f"Unsupported visual style: {visual_style}"
            )

        return self.STYLE_RULES.get(
            visual_style,
            {
                "rendering": visual_style,
                "lighting": "Adapt lighting to the selected style",
                "texture": "Maintain style-appropriate textures",
                "motion": "Use style-compatible motion",
                "camera": "Use suitable camera language",
            },
        )

    def build_style_prompt(
        self,
        visual_style: str,
        additional_details: str = "",
    ) -> str:
        """Build a visual generation prompt for a selected style."""

        rules = self.get_style_rules(visual_style)

        return f"""
VISUAL STYLE: {visual_style}

RENDERING:
{rules['rendering']}

LIGHTING:
{rules['lighting']}

TEXTURES:
{rules['texture']}

MOTION:
{rules['motion']}

CAMERA LANGUAGE:
{rules['camera']}

CONSISTENCY REQUIREMENTS:
- Maintain the selected visual style in every scene.
- Keep characters and environments visually consistent.
- Do not unexpectedly switch to another visual style.
- Follow the selected aspect ratio and composition.
- Adapt all visual details to the selected style.

ADDITIONAL DETAILS:
{additional_details}
""".strip()

    def create_style_profile(
        self,
        visual_style: str,
        reference_description: str = "",
        custom_style_name: str | None = None,
    ) -> dict[str, Any]:
        """Create a reusable style profile for a video project."""

        if visual_style == "Custom User Defined":
            if not custom_style_name and not reference_description:
                raise ValueError(
                    "A custom style name or reference description is required."
                )

            category = "custom"
            rules = {
                "rendering": "Follow the user's custom visual reference",
                "lighting": "Match the supplied visual reference",
                "texture": "Match the supplied visual reference",
                "motion": "Follow user-defined motion requirements",
                "camera": "Follow user-defined camera requirements",
            }
        else:
            if not self.validate_style(visual_style):
                raise ValueError(
                    f"Unsupported visual style: {visual_style}"
                )

            category = self.get_style_category(visual_style)
            rules = self.get_style_rules(visual_style)

        return {
            "visual_style": visual_style,
            "custom_style_name": custom_style_name,
            "category": category,
            "reference_description": reference_description,
            "production_rules": rules,
            "consistency_required": True,
            "status": "style_profile_created",
        }
        
