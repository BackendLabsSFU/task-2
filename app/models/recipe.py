from sqlalchemy import Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

recipe_allergens = Table(
    "recipe_allergens",
    Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("allergen_id", ForeignKey("allergens.id"), primary_key=True),
)


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    cooking_time: Mapped[int] = mapped_column(Integer)
    difficulty: Mapped[int] = mapped_column(Integer, default=1)
    cuisine_id: Mapped[int] = mapped_column(ForeignKey("cuisines.id"))

    cuisine: Mapped["Cuisine"] = relationship(
        back_populates="recipes",
        lazy="raise",
    )
    allergens: Mapped[list["Allergen"]] = relationship(
        secondary=recipe_allergens,
        back_populates="recipes",
        lazy="raise",
    )
    recipe_ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe",
        lazy="raise",
    )

    def __repr__(self):
        return f"Recipe(id={self.id}, title={self.title})"
