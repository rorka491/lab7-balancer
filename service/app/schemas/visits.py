from pydantic import BaseModel


class VisitsResponse(BaseModel):
    instance_id: str
    value: int