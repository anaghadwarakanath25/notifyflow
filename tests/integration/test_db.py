import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from notify_flow.db.models import TenantRow


@pytest.mark.asyncio
async def test_commit_persists(session: AsyncSession) -> None:
    session.add(TenantRow(name="acme"))
    await session.commit()
    rows = (await session.scalars(select(TenantRow))).all()
    assert [r.name for r in rows] == ["acme"]


@pytest.mark.asyncio
async def test_rollback_discards(session: AsyncSession) -> None:
    session.add(TenantRow(name="ghost"))
    await session.rollback()
    rows = (await session.scalars(select(TenantRow))).all()
    assert list(rows) == []


async def test_migrations_applied(session: AsyncSession) -> None:
    version = await session.execute(text("select version_num from alembic_version"))
    assert version.scalar_one()
    exists = await session.execute(text("select to_regclass('public.tenants') is not null"))
    assert exists.scalar_one() is True
