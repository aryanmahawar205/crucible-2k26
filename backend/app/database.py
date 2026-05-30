from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=(settings.ENVIRONMENT == "development"))
async_session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()

# Import models so Alembic autogenerate sees them
from app.models import Contestant, Submission, Benchmark, Metric, RunScore

async def get_db():
    async with async_session_factory() as session:
        yield session
