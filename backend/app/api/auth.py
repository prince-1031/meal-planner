"""登录接口，以及对应用 API、文档和媒体文件的访问控制。"""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import Field, SecretStr
from starlette.middleware.base import RequestResponseEndpoint

from app.config import Settings
from app.domain.errors import MealWeekError
from app.schemas import CamelModel
from app.services.auth_service import COOKIE_NAME, SESSION_SECONDS, LoginService, UnauthorizedError

router = APIRouter(prefix="/api/auth", tags=["登录"])
PUBLIC_PATHS = frozenset(("/api/health", "/api/auth/status", "/api/auth/login", "/api/auth/logout"))
SAFE_METHODS = frozenset(("GET", "HEAD", "OPTIONS"))


class RequestOriginError(MealWeekError):
    code = "E_AUTH_ORIGIN"
    status_code = 403


class LoginIn(CamelModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr = Field(min_length=1, max_length=1024)


class LoginStatus(CamelModel):
    enabled: bool
    authenticated: bool
    username: str | None = None


def status_out(auth: LoginService, authenticated: bool = False) -> LoginStatus:
    return LoginStatus(
        enabled=auth.enabled, authenticated=authenticated,
        username=auth.username if authenticated else None,
    )


@router.get("/status", response_model=LoginStatus)
def status(request: Request, response: Response) -> LoginStatus:
    auth: LoginService = request.app.state.auth
    response.headers["Cache-Control"] = "no-store"
    return status_out(auth, auth.authenticated(request.cookies.get(COOKIE_NAME)))


@router.post("/login", response_model=LoginStatus)
def login(payload: LoginIn, request: Request, response: Response) -> LoginStatus:
    auth: LoginService = request.app.state.auth
    if not auth.enabled:
        return status_out(auth)
    token = auth.login(
        request.client.host if request.client else "unknown",
        payload.username, payload.password.get_secret_value(), request.cookies.get(COOKIE_NAME),
    )
    response.set_cookie(
        COOKIE_NAME, token, max_age=SESSION_SECONDS, httponly=True,
        secure=auth.secure_cookie, samesite="strict",
    )
    return status_out(auth, authenticated=True)


@router.post("/logout", response_model=LoginStatus)
def logout(request: Request, response: Response) -> LoginStatus:
    auth: LoginService = request.app.state.auth
    auth.logout(request.cookies.get(COOKIE_NAME))
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=auth.secure_cookie, samesite="strict")
    return status_out(auth)


def auth_error(error: MealWeekError) -> JSONResponse:
    return JSONResponse(error.to_payload(), status_code=error.status_code, headers={"Cache-Control": "no-store"})


def install_auth(app: FastAPI, settings: Settings) -> None:
    auth = LoginService(settings)
    app.state.auth = auth
    app.include_router(router)
    if not auth.enabled:
        return

    @app.middleware("http")
    async def require_login(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method == "OPTIONS" or request.url.path == "/api/health":
            return await call_next(request)
        if request.url.path not in PUBLIC_PATHS:
            authenticated = await run_in_threadpool(auth.authenticated, request.cookies.get(COOKIE_NAME))
            if not authenticated:
                return auth_error(UnauthorizedError("请先登录"))
        if request.method not in SAFE_METHODS and request.headers.get("X-MealWeek-Request") != "1":
            return auth_error(RequestOriginError("请从一周食单页面发起操作"))
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response
