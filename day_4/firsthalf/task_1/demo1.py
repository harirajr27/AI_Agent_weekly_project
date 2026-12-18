import asyncio
import os
import weekly_project.day_4.Part_1.task_1.research as research

if os.path.exists("outreach_research.db"):
    os.remove("outreach_research.db")

PROSPECTS = [
    "Acme Corp",
    "Globex",
    "Initech",
    "Umbrella Tech",
    "Hooli",
    "Stark Systems",
    "Wayne Logistics",
    "Soylent Foods",
    "Cyberdyne",
    "Unknown Co",
]

async def main():
    summary = await research.run_research_batch("run_2026_001", PROSPECTS, delay=0.1)
    print(f"Researched {summary['found']}/{summary['total']} prospects ({summary['missing']} no result)")
    print(f"Run id: {summary['run_id']}")

asyncio.run(main())
