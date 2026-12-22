from sqlalchemy import ColumnElement, false, true

from app.auth.access import Principal
from app.models import School


def school_visible_to(principal: Principal) -> ColumnElement[bool]:
    """Apply the same privacy boundary to search and direct ID selection."""
    if principal.is_system:
        return true()
    if principal.role != "guardian" or principal.guardian_id is None:
        return false()
    return School.submitted_by_guardian_id == principal.guardian_id
