import asyncio
import sys
sys.path.insert(0, r'c:\Users\USER\Desktop\Lumina Data Specialist\Backend')
from app.database.clients import get_pg_engine

async def test():
    try:
        engine = await get_pg_engine()
        print('Engine created', flush=True)
        async with asyncio.timeout(10):
            async with engine.begin() as conn:
                print('Connection established', flush=True)
                result = await conn.execute('SELECT 1 as test')
                row = result.fetchone()
                print('Query result:', row, flush=True)
        await engine.dispose()
        print('Done', flush=True)
    except Exception as e:
        print('Error:', type(e).__name__, str(e)[:200], flush=True)
        import traceback
        traceback.print_exc()

asyncio.run(test())
