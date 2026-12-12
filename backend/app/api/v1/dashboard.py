from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.alerts import list_alerts, list_notifications
from app.api.v1.wishlist import list_wishlist
from app.db.session import get_db
from app.models.engagement import SearchHistory
from app.models.user import User
from app.schemas.user_features import DashboardSummaryResponse, SearchHistoryResponse

router = APIRouter(tags=["Dashboard & History"])


@router.get("/history/searches", response_model=list[SearchHistoryResponse])
async def get_search_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(SearchHistory)
        .where(SearchHistory.user_id == current_user.id)
        .order_by(desc(SearchHistory.created_at))
        .limit(limit)
    )
    return list(res.scalars().all())


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wishlists = await list_wishlist(page=1, page_size=20, db=db, current_user=current_user)
    alerts = await list_alerts(db=db, current_user=current_user)
    notifications = await list_notifications(db=db, current_user=current_user)
    recent_searches = await get_search_history(limit=15, db=db, current_user=current_user)

    return DashboardSummaryResponse(
        wishlist_count=len(wishlists),
        active_alerts_count=sum(1 for a in alerts if a.is_active),
        unread_notifications_count=sum(1 for n in notifications if not n.is_read),
        recent_searches_count=len(recent_searches),
        wishlists=wishlists,
        alerts=alerts,
        notifications=notifications,
        recent_searches=recent_searches,
    )
