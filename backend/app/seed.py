import asyncio
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from app.models.contestant import Contestant
from app.config import settings

async def main():
    print("Starting database seeding...")
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async with async_session() as session:
        # Create 3 test contestants
        for i in range(1, 4):
            # Try to handle duplicate if we run multiple times
            handle = f"contestant_{i}"
            api_key = f"test_api_key_{i}"

            contestant = Contestant(
                id=uuid.uuid4(),
                handle=handle,
                api_key=api_key
            )
            session.add(contestant)
            print(f"Created contestant: handle='{handle}', api_key='{api_key}'")

        await session.commit()
        print("Seeding completed successfully.")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
