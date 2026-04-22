from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime


class ConfigBase(BaseModel):
    name: str
    config: Dict


class ConfigCreate(ConfigBase):
    pass


class ConfigUpdate(BaseModel):
    config: Dict
    updated_at: datetime = datetime.now()


class ConfigResponse(ConfigBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
