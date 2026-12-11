from typing import Literal

from pydantic import BaseModel, Field


class ModelTrainingRequest(BaseModel):
    dataset_id: str = Field(min_length=1)
    target_column: str = Field(min_length=1)
    task_type: Literal["classification", "regression"]
    model_name: str | None = None


class ModelPredictionRequest(BaseModel):
    records: list[dict] = Field(min_length=1, max_length=10000)
