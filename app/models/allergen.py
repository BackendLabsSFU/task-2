from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Allergen(Base):
    __tablename__ = "allergens"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)

    recipes: Mapped[list["Recipe"]] = relationship(
        secondary="recipe_allergens",
        back_populates="allergens",
        lazy="raise",
    )

    def __repr__(self):
        return f"Allergen(id={self.id}, name={self.name})"
