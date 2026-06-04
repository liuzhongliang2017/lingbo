"""Pydantic 数据校验 schemas。"""

from app.schemas.account import (
    AccountCreate,
    AccountOut,
    AccountUpdate,
    BilibiliCallbackIn,
    BilibiliLoginOut,
)
from app.schemas.common import (
    ErrorResponse,
    HealthResponse,
    MessageResponse,
    PageResponse,
    Pagination,
)
from app.schemas.publish import (
    PublishTaskCreate,
    PublishTaskOut,
    PublishTaskUpdate,
)
from app.schemas.script import ScriptCreate, ScriptOut
from app.schemas.user import (
    TokenPayload,
    UserCreate,
    UserLogin,
    UserOut,
    UserUpdate,
)
from app.schemas.video import VideoCreate, VideoOut

__all__ = [
    # common
    "ErrorResponse",
    "HealthResponse",
    "MessageResponse",
    "PageResponse",
    "Pagination",
    # user
    "UserCreate",
    "UserLogin",
    "UserOut",
    "UserUpdate",
    "TokenPayload",
    # account
    "AccountCreate",
    "AccountOut",
    "AccountUpdate",
    "BilibiliLoginOut",
    "BilibiliCallbackIn",
    # publish
    "PublishTaskCreate",
    "PublishTaskOut",
    "PublishTaskUpdate",
    # script
    "ScriptCreate",
    "ScriptOut",
    # video
    "VideoCreate",
    "VideoOut",
]
