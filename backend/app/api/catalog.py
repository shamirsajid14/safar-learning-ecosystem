from fastapi import APIRouter, Depends, HTTPException

from app.auth.access import Principal
from app.auth.deps import current_principal
from app.catalog import get_manifest, list_current_manifests
from app.schemas.catalog import ActivityManifestOut

router = APIRouter(tags=["catalog"])


@router.get("/catalog/activities", response_model=list[ActivityManifestOut])
def list_activity_manifests(
    _principal: Principal = Depends(current_principal),
) -> list[ActivityManifestOut]:
    """Return the latest published manifest for every catalogued activity."""
    return list_current_manifests()


@router.get("/catalog/activities/{activity}", response_model=ActivityManifestOut)
def read_activity_manifest(
    activity: str,
    content_version: str | None = None,
    _principal: Principal = Depends(current_principal),
) -> ActivityManifestOut:
    """Return the latest manifest for `activity`, or a pinned historical `content_version`."""
    manifest = get_manifest(activity, content_version=content_version)
    if manifest is None:
        raise HTTPException(status_code=404, detail="Activity manifest not found")
    return manifest
