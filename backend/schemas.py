from pydantic import BaseModel, Field


class Credentials(BaseModel):
    nickname: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=1, max_length=128)
