from datetime import date
from typing import Optional

from pydantic import BaseModel


class SprintCreate(BaseModel):
    name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
