from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.models.user import User


from fastapi import Depends

from app.core.authorization import require_permission

require_iam_admin = require_permission("IAM", "RBAC_MANAGE")
