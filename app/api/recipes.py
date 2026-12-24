from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import (
    Allergen,
    Cuisine,
    Ingredient,
    MeasurementEnum,
    Recipe,
    RecipeIngredient,
    db_helper,
    recipe_allergens,
)

router = APIRouter(
    tags=["Recipes"],
    prefix=settings.url.recipes,
)


class RecipeIngredientCreate(BaseModel):
    ingredient_id: int
    quantity: int = Field(gt=0)
    measurement: MeasurementEnum


class RecipeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    cooking_time: int = Field(gt=0)
    difficulty: int = Field(default=1, ge=1, le=5)
    cuisine_id: int
    allergen_ids: list[int] = []
    ingredients: list[RecipeIngredientCreate] = []


class RecipeUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    cooking_time: int = Field(gt=0)
    difficulty: int = Field(ge=1, le=5)


class CuisineShort(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class AllergenShort(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class RecipeIngredientRead(BaseModel):
    id: int
    quantity: int
    measurement: int
    name: str


class RecipeRead(BaseModel):
    id: int
    title: str
    description: str
    cooking_time: int
    difficulty: int
    cuisine_id: int
    cuisine: CuisineShort
    allergens: list[AllergenShort]
    ingredients: list[RecipeIngredientRead]


async def get_recipe_or_404(session: AsyncSession, recipe_id: int) -> Recipe:
    recipe = await session.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recipe with id {recipe_id} not found",
        )
    return recipe


async def get_cuisine_or_404(session: AsyncSession, cuisine_id: int) -> Cuisine:
    cuisine = await session.get(Cuisine, cuisine_id)
    if cuisine is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cuisine with id {cuisine_id} not found",
        )
    return cuisine


async def load_allergens_by_ids(
    session: AsyncSession,
    allergen_ids: list[int],
) -> list[Allergen]:
    if not allergen_ids:
        return []
    unique_ids = list(dict.fromkeys(allergen_ids))
    allergens = (
        await session.scalars(select(Allergen).where(Allergen.id.in_(unique_ids)))
    ).all()
    found_ids = {allergen.id for allergen in allergens}
    missing_ids = [
        allergen_id for allergen_id in unique_ids if allergen_id not in found_ids
    ]
    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergens not found: {missing_ids}",
        )
    allergens_by_id = {allergen.id: allergen for allergen in allergens}
    return [allergens_by_id[allergen_id] for allergen_id in unique_ids]


async def load_ingredients_by_ids(
    session: AsyncSession,
    ingredient_ids: list[int],
) -> dict[int, Ingredient]:
    if not ingredient_ids:
        return {}
    unique_ids = list(dict.fromkeys(ingredient_ids))
    ingredients = (
        await session.scalars(select(Ingredient).where(Ingredient.id.in_(unique_ids)))
    ).all()
    ingredients_by_id = {ingredient.id: ingredient for ingredient in ingredients}
    missing_ids = [
        ingredient_id
        for ingredient_id in unique_ids
        if ingredient_id not in ingredients_by_id
    ]
    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingredients not found: {missing_ids}",
        )
    return ingredients_by_id


async def build_recipes_read(
    session: AsyncSession,
    recipes: list[Recipe],
) -> list[RecipeRead]:
    if not recipes:
        return []

    recipe_ids = [recipe.id for recipe in recipes]
    cuisine_ids = {recipe.cuisine_id for recipe in recipes}

    cuisines = (
        await session.scalars(select(Cuisine).where(Cuisine.id.in_(cuisine_ids)))
    ).all()
    cuisines_by_id = {cuisine.id: cuisine for cuisine in cuisines}

    allergen_rows = (
        await session.execute(
            select(recipe_allergens.c.recipe_id, Allergen)
            .join(Allergen, Allergen.id == recipe_allergens.c.allergen_id)
            .where(recipe_allergens.c.recipe_id.in_(recipe_ids))
            .order_by(Allergen.id)
        )
    ).all()
    allergens_by_recipe: dict[int, list[Allergen]] = defaultdict(list)
    for recipe_id, allergen in allergen_rows:
        allergens_by_recipe[recipe_id].append(allergen)

    ingredient_rows = (
        await session.execute(
            select(RecipeIngredient, Ingredient)
            .join(Ingredient, Ingredient.id == RecipeIngredient.ingredient_id)
            .where(RecipeIngredient.recipe_id.in_(recipe_ids))
            .order_by(RecipeIngredient.id)
        )
    ).all()
    ingredients_by_recipe: dict[int, list[RecipeIngredientRead]] = defaultdict(list)
    for recipe_ingredient, ingredient in ingredient_rows:
        ingredients_by_recipe[recipe_ingredient.recipe_id].append(
            RecipeIngredientRead(
                id=ingredient.id,
                quantity=recipe_ingredient.quantity,
                measurement=int(recipe_ingredient.measurement),
                name=ingredient.name,
            )
        )

    result: list[RecipeRead] = []
    for recipe in recipes:
        cuisine = cuisines_by_id[recipe.cuisine_id]
        result.append(
            RecipeRead(
                id=recipe.id,
                title=recipe.title,
                description=recipe.description,
                cooking_time=recipe.cooking_time,
                difficulty=recipe.difficulty,
                cuisine_id=recipe.cuisine_id,
                cuisine=CuisineShort.model_validate(cuisine),
                allergens=[
                    AllergenShort.model_validate(allergen)
                    for allergen in allergens_by_recipe[recipe.id]
                ],
                ingredients=ingredients_by_recipe[recipe.id],
            )
        )
    return result


async def build_recipe_read(session: AsyncSession, recipe: Recipe) -> RecipeRead:
    recipes_read = await build_recipes_read(session, [recipe])
    return recipes_read[0]


@router.get("", response_model=list[RecipeRead])
async def list_recipes(
    session: Annotated[
        AsyncSession,
        Depends(db_helper.session_getter),
    ],
):
    stmt = select(Recipe).order_by(Recipe.id)
    recipes = await session.scalars(stmt)
    return await build_recipes_read(session, list(recipes.all()))


@router.post("", response_model=RecipeRead, status_code=status.HTTP_201_CREATED)
async def create_recipe(
    session: Annotated[
        AsyncSession,
        Depends(db_helper.session_getter),
    ],
    recipe_create: RecipeCreate,
):
    cuisine = await get_cuisine_or_404(session, recipe_create.cuisine_id)
    allergens = await load_allergens_by_ids(session, recipe_create.allergen_ids)
    ingredients_by_id = await load_ingredients_by_ids(
        session,
        [item.ingredient_id for item in recipe_create.ingredients],
    )

    recipe = Recipe(
        title=recipe_create.title,
        description=recipe_create.description,
        cooking_time=recipe_create.cooking_time,
        difficulty=recipe_create.difficulty,
        cuisine=cuisine,
        allergens=allergens,
    )
    session.add(recipe)

    for item in recipe_create.ingredients:
        recipe_ingredient = RecipeIngredient(
            ingredient=ingredients_by_id[item.ingredient_id],
            quantity=item.quantity,
            measurement=item.measurement,
        )
        recipe_ingredient.recipe = recipe
        session.add(recipe_ingredient)

    await session.commit()
    await session.refresh(recipe)
    return await build_recipe_read(session, recipe)


@router.get("/{id}", response_model=RecipeRead)
async def get_recipe(
    session: Annotated[
        AsyncSession,
        Depends(db_helper.session_getter),
    ],
    id: int,
):
    recipe = await get_recipe_or_404(session, id)
    return await build_recipe_read(session, recipe)


@router.put("/{id}", response_model=RecipeRead)
async def update_recipe(
    session: Annotated[
        AsyncSession,
        Depends(db_helper.session_getter),
    ],
    id: int,
    recipe_update: RecipeUpdate,
):
    recipe = await get_recipe_or_404(session, id)
    recipe.title = recipe_update.title
    recipe.description = recipe_update.description
    recipe.cooking_time = recipe_update.cooking_time
    recipe.difficulty = recipe_update.difficulty
    await session.commit()
    await session.refresh(recipe)
    return await build_recipe_read(session, recipe)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_recipe(
    session: Annotated[
        AsyncSession,
        Depends(db_helper.session_getter),
    ],
    id: int,
):
    recipe = await get_recipe_or_404(session, id)
    await session.execute(
        delete(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe.id)
    )
    await session.execute(
        delete(recipe_allergens).where(recipe_allergens.c.recipe_id == recipe.id)
    )
    await session.delete(recipe)
    await session.commit()
