from fastapi import APIRouter, Depends, HTTPException

from app.auth.access import Principal
from app.auth.deps import current_principal
from app.catalog.week1 import get_catalog_entry, list_catalog_entries
from app.schemas.catalog import CatalogEntryOut

router = APIRouter(tags=["catalog"])


@router.get("/catalog/activities", response_model=list[CatalogEntryOut])
def list_activity_manifests(
    _principal: Principal = Depends(current_principal),
) -> list[CatalogEntryOut]:
    """Return the Week 1 catalog with the latest published manifests where available."""
    return list_catalog_entries()


@router.get("/catalog/activities/{activity}", response_model=CatalogEntryOut)
def read_activity_manifest(
    activity: str,
    content_version: str | None = None,
    _principal: Principal = Depends(current_principal),
) -> CatalogEntryOut:
    """Return a catalog entry, or a specific published manifest when a version is given."""
    entry = get_catalog_entry(activity, content_version)
    if entry is None:
        raise HTTPException(status_code=404, detail="Activity manifest not found")
    return entry
