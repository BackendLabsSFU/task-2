from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import Allergen, db_helper

router = APIRouter(
    tags=["Allergens"],
    prefix=settings.url.allergens,
)


class AllergenCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class AllergenUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class AllergenRead(BaseModel):
    id: int
    name: str


async def get_allergen_or_404(session: AsyncSession, allergen_id: int) -> Allergen:
    allergen = await session.get(Allergen, allergen_id)
    if allergen is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergen with id {allergen_id} not found",
        )
    return allergen


@router.get("", response_model=list[AllergenRead])
async def list_allergens(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
):
    stmt = select(Allergen).order_by(Allergen.id)
    allergens = await session.scalars(stmt)
    return allergens.all()


@router.post("", response_model=AllergenRead, status_code=status.HTTP_201_CREATED)
async def create_allergen(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    allergen_create: AllergenCreate,
):
    allergen = Allergen(name=allergen_create.name)
    session.add(allergen)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Allergen with name '{allergen_create.name}' already exists",
        )
    await session.refresh(allergen)
    return allergen


@router.get("/{id}", response_model=AllergenRead)
async def get_allergen(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    return await get_allergen_or_404(session, id)


@router.put("/{id}", response_model=AllergenRead)
async def update_allergen(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
    allergen_update: AllergenUpdate,
):
    allergen = await get_allergen_or_404(session, id)
    allergen.name = allergen_update.name
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Allergen with name '{allergen_update.name}' already exists",
        )
    await session.refresh(allergen)
    return allergen


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_allergen(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    allergen = await get_allergen_or_404(session, id)
    try:
        await session.delete(allergen)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Allergen with id {id} is used by recipes",
        )
