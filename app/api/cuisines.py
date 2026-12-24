from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import Cuisine, db_helper

router = APIRouter(
    tags=["Cuisines"],
    prefix=settings.url.cuisines,
)


class CuisineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class CuisineUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class CuisineRead(BaseModel):
    id: int
    name: str


async def get_cuisine_or_404(session: AsyncSession, cuisine_id: int) -> Cuisine:
    cuisine = await session.get(Cuisine, cuisine_id)
    if cuisine is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cuisine with id {cuisine_id} not found",
        )
    return cuisine


@router.get("", response_model=list[CuisineRead])
async def list_cuisines(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
):
    stmt = select(Cuisine).order_by(Cuisine.id)
    cuisines = await session.scalars(stmt)
    return cuisines.all()


@router.post("", response_model=CuisineRead, status_code=status.HTTP_201_CREATED)
async def create_cuisine(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    cuisine_create: CuisineCreate,
):
    cuisine = Cuisine(name=cuisine_create.name)
    session.add(cuisine)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cuisine with name '{cuisine_create.name}' already exists",
        )
    await session.refresh(cuisine)
    return cuisine


@router.get("/{id}", response_model=CuisineRead)
async def get_cuisine(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    return await get_cuisine_or_404(session, id)


@router.put("/{id}", response_model=CuisineRead)
async def update_cuisine(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
    cuisine_update: CuisineUpdate,
):
    cuisine = await get_cuisine_or_404(session, id)
    cuisine.name = cuisine_update.name
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cuisine with name '{cuisine_update.name}' already exists",
        )
    await session.refresh(cuisine)
    return cuisine


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cuisine(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
    id: int,
):
    cuisine = await get_cuisine_or_404(session, id)
    try:
        await session.delete(cuisine)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cuisine with id {id} is used by recipes",
        )
