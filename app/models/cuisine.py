from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Cuisine(Base):
    __tablename__ = "cuisines"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)

    recipes: Mapped[list["Recipe"]] = relationship(
        back_populates="cuisine",
        lazy="raise",
    )

    def __repr__(self):
        return f"Cuisine(id={self.id}, name={self.name})"
