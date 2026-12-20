from pydantic import BaseModel

class ConfigSchema(BaseModel):
    database_url: str
