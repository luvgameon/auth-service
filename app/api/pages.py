import secrets
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(include_in_schema=False)

RESET_PASSWORD_PAGE = (
    Path(__file__).resolve().parent.parent / "templates" / "reset_password.html"
).read_text(encoding="utf-8")


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page():

    nonce = secrets.token_urlsafe(16)

    content_security_policy = (
        "default-src 'none'; "
        f"script-src 'nonce-{nonce}'; "
        f"style-src 'nonce-{nonce}'; "
        "connect-src 'self'; "
        "base-uri 'none'; "
        "form-action 'none'; "
        "frame-ancestors 'none'"
    )

    return HTMLResponse(
        RESET_PASSWORD_PAGE.replace("__CSP_NONCE__", nonce),
        headers={
            "Content-Security-Policy": content_security_policy,
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )
