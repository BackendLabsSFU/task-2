from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Path as PathParam,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, HttpUrl

from config import settings

router = APIRouter(
    tags=["Test"],
    prefix=settings.url.test,
)

BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = BASE_DIR / "static" / "images"
ALLOWED_IMAGE_TYPES = {
    "image/png": {".png"},
    "image/jpeg": {".jpg", ".jpeg"},
    "image/webp": {".webp"},
}


class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None


class FilterParams(BaseModel):
    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []


class Image(BaseModel):
    url: HttpUrl
    name: str


class NestedItem(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    images: list[Image] | None = None


class Offer(BaseModel):
    name: str
    description: str | None = None
    price: float
    items: list[NestedItem]


class LoginForm(BaseModel):
    username: str
    password: str


@router.get("")
def index():
    return {"message": "Hello, World!"}


@router.post("/items")
async def create_demo_item(item: Item):
    item_data = item.model_dump()
    if item.tax is not None:
        item_data["price_with_tax"] = item.price + item.tax
    return item_data


@router.get("/search")
async def search_demo_items(
    q: Annotated[str | None, Query(min_length=3, max_length=50)] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results["q"] = q
    return results


@router.get("/items/{item_id}")
async def read_demo_item(
    item_id: Annotated[int, PathParam(title="The ID of the item to get", ge=1)],
    q: Annotated[str | None, Query(alias="item-query")] = None,
    size: Annotated[float | None, Query(gt=0, lt=10.5)] = None,
):
    results = {"item_id": item_id}
    if q:
        results["q"] = q
    if size:
        results["size"] = size
    return results


@router.get("/filter")
async def filter_demo_items(filter_query: Annotated[FilterParams, Query()]):
    return filter_query


@router.post("/offers")
async def create_demo_offer(offer: Offer):
    return offer


@router.post("/login")
async def login_with_form(
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
):
    return {"username": username}


@router.post("/login-form")
async def login_with_form_model(data: Annotated[LoginForm, Form()]):
    return data


@router.get("/content")
async def get_formatted_content(
    format: Annotated[str, Query()] = "json",
):
    payload = {
        "title": "Demo content",
        "message": "This payload can be returned as JSON or HTML.",
    }
    if format not in {"json", "html"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="format must be json or html",
        )
    if format == "html":
        html = f"""
        <html>
            <head><title>{payload["title"]}</title></head>
            <body>
                <h1>{payload["title"]}</h1>
                <p>{payload["message"]}</p>
            </body>
        </html>
        """
        return HTMLResponse(content=html)
    return JSONResponse(content=payload)


@router.post("/images")
async def upload_demo_image(file: Annotated[UploadFile, File()]):
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "").suffix.lower()
    allowed_suffixes = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
    if not allowed_suffixes or suffix not in allowed_suffixes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PNG, JPG and WEBP images are supported",
        )

    filename = f"{uuid4().hex}{suffix}"
    destination = IMAGES_DIR / filename
    contents = await file.read()
    destination.write_bytes(contents)

    return {"url": f"/static/images/{filename}"}
