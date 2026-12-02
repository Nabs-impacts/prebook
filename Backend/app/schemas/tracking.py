from pydantic import BaseModel, Field, field_validator


class PageViewCreate(BaseModel):
    path: str = Field(min_length=1, max_length=2048)
    referrer: str | None = Field(default=None, max_length=2048)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped.startswith("/"):
            raise ValueError("Le chemin doit commencer par /.")
        if any(ord(character) < 32 for character in stripped):
            raise ValueError("Le chemin contient des caractères invalides.")
        return stripped

    @field_validator("referrer")
    @classmethod
    def validate_referrer(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None
