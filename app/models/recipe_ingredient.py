from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .measurement import CastIntEnum, MeasurementEnum


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id"))
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    measurement: Mapped[MeasurementEnum] = mapped_column(CastIntEnum(MeasurementEnum))

    recipe: Mapped["Recipe"] = relationship(
        back_populates="recipe_ingredients",
        lazy="raise",
    )
    ingredient: Mapped["Ingredient"] = relationship(
        back_populates="recipe_ingredients",
        lazy="raise",
    )

    def __repr__(self):
        return (
            f"RecipeIngredient(id={self.id}, recipe_id={self.recipe_id}, "
            f"ingredient_id={self.ingredient_id})"
        )
