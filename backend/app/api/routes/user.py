"""用户偏好管理 API 路由"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List
from loguru import logger

from ...core.user_preferences import (
    get_user_preferences,
    set_user_preferences,
    delete_user_preferences,
    VALID_PREFERENCES,
)

router = APIRouter(prefix="/user", tags=["用户偏好"])


class UserPreferencesResponse(BaseModel):
    """用户偏好响应"""
    user_id: str = Field(..., description="用户ID")
    preferences: List[str] = Field(..., description="当前偏好标签列表")
    valid_options: List[str] = Field(
        default=VALID_PREFERENCES,
        description="所有有效的偏好选项"
    )


class UpdatePreferencesRequest(BaseModel):
    """更新偏好请求"""
    preferences: List[str] = Field(..., description="偏好标签列表", examples=[["历史文化", "美食"]])


@router.get(
    "/preferences/{user_id}",
    response_model=UserPreferencesResponse,
    summary="获取用户偏好",
    description="获取指定用户的旅行偏好标签。同时返回所有有效的偏好选项供前端展示。",
)
async def get_preferences(user_id: str):
    """获取用户的旅行偏好"""
    prefs = await get_user_preferences(user_id)
    logger.info(f"获取用户 {user_id[:8]}... 偏好: {prefs}")
    return UserPreferencesResponse(
        user_id=user_id,
        preferences=prefs,
    )


@router.post(
    "/preferences/{user_id}",
    response_model=UserPreferencesResponse,
    summary="更新用户偏好",
    description="覆盖设置用户的旅行偏好标签。偏好必须是有效选项之一。",
)
async def update_preferences(user_id: str, req: UpdatePreferencesRequest):
    """更新（覆盖）用户的旅行偏好"""
    prefs = await set_user_preferences(user_id, req.preferences)
    return UserPreferencesResponse(
        user_id=user_id,
        preferences=prefs,
    )


@router.delete(
    "/preferences/{user_id}",
    summary="清除用户偏好",
    description="删除指定用户的所有偏好记录。",
)
async def delete_preferences(user_id: str):
    """清除用户的旅行偏好"""
    deleted = await delete_user_preferences(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="该用户没有偏好记录")
    return {"success": True, "message": "用户偏好已清除"}
