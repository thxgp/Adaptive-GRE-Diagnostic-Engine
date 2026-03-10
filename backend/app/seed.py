"""
Seed script: Populates MongoDB with GRE-style questions.
Run with: python -m app.seed
"""

import asyncio
from app.core.database import questions_collection, init_db
from app.core.seed_data import SEED_QUESTIONS


async def seed():
    """Drop existing questions and insert seed data."""
    await init_db()

    existing = await questions_collection.count_documents({})
    if existing > 0:
        print(f"Found {existing} existing questions. Dropping collection...")
        await questions_collection.drop()

    result = await questions_collection.insert_many(SEED_QUESTIONS)
    print(f"Seeded {len(result.inserted_ids)} questions successfully.")

    # Re-create indexes after drop
    await init_db()
    print("Indexes created.")


if __name__ == "__main__":
    asyncio.run(seed())
