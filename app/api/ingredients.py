from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from api.recipes import RecipeRead, build_recipes_read
from config import settings
from models import Ingredient, Recipe, RecipeIngredient, db_helper

router = APIRouter(
    tags=["Ingredients"],
    prefix=settings.url.ingredients,
)


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class IngredientUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class IngredientRead(BaseModel):
    id: int
    name: str


async def get_ingredient_or_404(
    session: AsyncSession, ingredient_id: int
) -> Ingredient:
    ingredient = await session.get(Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingredient with id {ingredient_id} not found",
        )
    return ingredient


@router.get("", response_model=list[IngredientRead])
async def list_ingredients(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
):
    stmt = select(Ingredient).order_by(Ingredient.id)
    ingredients = await session.scalars(stmt)
    return ingredients.all()


@router.post("", response_model=IngredientRead, status_code=status.HTTP_201_CREATED)
async def create_ingredient(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    ingredient_create: IngredientCreate,
):
    ingredient = Ingredient(name=ingredient_create.name)
    session.add(ingredient)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ingredient with name '{ingredient_create.name}' already exists",
        )
    await session.refresh(ingredient)
    return ingredient


@router.get("/{id}/recipes", response_model=list[RecipeRead])
async def list_ingredient_recipes(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    await get_ingredient_or_404(session, id)
    stmt = (
        select(Recipe)
        .join(RecipeIngredient, RecipeIngredient.recipe_id == Recipe.id)
        .where(RecipeIngredient.ingredient_id == id)
        .order_by(Recipe.id)
        .distinct()
    )
    recipes = await session.scalars(stmt)
    return await build_recipes_read(session, list(recipes.all()))


@router.get("/{id}", response_model=IngredientRead)
async def get_ingredient(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    return await get_ingredient_or_404(session, id)


@router.put("/{id}", response_model=IngredientRead)
async def update_ingredient(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
    ingredient_update: IngredientUpdate,
):
    ingredient = await get_ingredient_or_404(session, id)
    ingredient.name = ingredient_update.name
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ingredient with name '{ingredient_update.name}' already exists",
        )
    await session.refresh(ingredient)
    return ingredient


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ingredient(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    ingredient = await get_ingredient_or_404(session, id)
    try:
        await session.delete(ingredient)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ingredient with id {id} is used by recipes",
        )
