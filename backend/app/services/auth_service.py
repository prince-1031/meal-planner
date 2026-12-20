"""单管理员密码校验与服务端会话。"""

from __future__ import annotations

from collections import OrderedDict
from hmac import compare_digest, digest
from secrets import token_urlsafe
from threading import Lock
from time import monotonic, time

from sqlalchemy import delete

from app.config import Settings
from app.db import session_scope
from app.domain.errors import MealWeekError
from app.models import LoginSession

COOKIE_NAME = "mealweek_session"
SESSION_SECONDS = 7 * 24 * 60 * 60
LOGIN_WINDOW_SECONDS = 60
MAX_LOGIN_FAILURES = 8
MAX_TRACKED_CLIENTS = 512


class UnauthorizedError(MealWeekError):
    code = "E_AUTH_REQUIRED"
    status_code = 401


class InvalidCredentialsError(MealWeekError):
    code = "E_LOGIN_INVALID"
    status_code = 401


class LoginRateLimitError(MealWeekError):
    code = "E_LOGIN_RATE_LIMITED"
    status_code = 429


class LoginService:
    def __init__(self, settings: Settings) -> None:
        self.username = settings.login_username
        self.password = settings.login_password.encode("utf-8")
        self.secure_cookie = settings.secure_cookie
        self._attempts: OrderedDict[str, tuple[float, int]] = OrderedDict()
        self._attempt_lock = Lock()

    @property
    def enabled(self) -> bool:
        return bool(self.password)

    def _digest(self, token: str) -> str:
        # 更换账号或密码也会让旧 Cookie 无法再匹配有效会话。
        message = f"mealweek-session:{self.username}\0{token}".encode("utf-8")
        return digest(self.password, message, "sha256").hex()

    @staticmethod
    def _valid_token(token: str) -> bool:
        return len(token) == 43 and token.isascii()

    def authenticated(self, token: str | None) -> bool:
        if not self.enabled or token is None or not self._valid_token(token):
            return False
        with session_scope() as session:
            login = session.get(LoginSession, self._digest(token))
            return login is not None and login.expires_at > int(time())

    def _check_credentials(self, client: str, username: str, password: str) -> None:
        with self._attempt_lock:
            now = monotonic()
            expires, failures = self._attempts.get(client, (0.0, 0))
            if now >= expires:
                expires, failures = now + LOGIN_WINDOW_SECONDS, 0
            if failures >= MAX_LOGIN_FAILURES:
                raise LoginRateLimitError("登录尝试过多，请稍后再试")

            password_matches = compare_digest(password.encode("utf-8"), self.password)
            username_matches = compare_digest(username.encode("utf-8"), self.username.encode("utf-8"))
            if username_matches and password_matches:
                self._attempts.pop(client, None)
                return

            self._attempts[client] = (expires, failures + 1)
            self._attempts.move_to_end(client)
            if len(self._attempts) > MAX_TRACKED_CLIENTS:
                self._attempts.popitem(last=False)
            raise InvalidCredentialsError("用户名或密码不正确")

    def login(self, client: str, username: str, password: str, old_token: str | None) -> str:
        self._check_credentials(client, username, password)
        token = token_urlsafe(32)
        now = int(time())
        with session_scope() as session:
            session.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
            if old_token is not None and self._valid_token(old_token):
                session.execute(delete(LoginSession).where(LoginSession.token_digest == self._digest(old_token)))
            session.add(LoginSession(token_digest=self._digest(token), expires_at=now + SESSION_SECONDS))
        return token

    def logout(self, token: str | None) -> None:
        if self.enabled and token is not None and self._valid_token(token):
            with session_scope() as session:
                session.execute(delete(LoginSession).where(LoginSession.token_digest == self._digest(token)))
