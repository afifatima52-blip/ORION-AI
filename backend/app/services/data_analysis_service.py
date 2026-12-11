
import pandas as pd
from pathlib import Path
from fastapi import HTTPException

UPLOAD_DIR = Path(__file__).parent / "uploads"


def analyze_dataset(dataset_id: str):
    """Generate exploratory data analysis for an uploaded CSV dataset."""

    if not dataset_id or any(char not in "0123456789abcdef-" for char in dataset_id.lower()):
        raise HTTPException(status_code=400, detail="Invalid dataset ID.")

    file_path = UPLOAD_DIR / f"{dataset_id}.csv"

    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Dataset not found.")

    try:
        dataframe = pd.read_csv(file_path)

        if dataframe.empty:
            raise HTTPException(
                status_code=400,
                detail="Dataset contains no rows."
            )

        missing_values = dataframe.isnull().sum()

        numeric_columns = dataframe.select_dtypes(
            include="number"
        ).columns.tolist()

        categorical_columns = dataframe.select_dtypes(
            include=["object", "category", "bool"]
        ).columns.tolist()

        statistics = dataframe.describe(
            include="all"
        ).fillna("").to_dict()

        column_details = []

        for column in dataframe.columns:
            column_details.append({
                "column": str(column),
                "data_type": str(dataframe[column].dtype),
                "missing_values": int(missing_values[column]),
                "missing_percentage": round(
                    float(missing_values[column] / len(dataframe) * 100),
                    2
                ),
                "unique_values": int(dataframe[column].nunique())
            })

        return {
            "dataset_id": dataset_id,
            "rows": int(dataframe.shape[0]),
            "columns": int(dataframe.shape[1]),
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "missing_values": {
                str(column): int(value)
                for column, value in missing_values.items()
            },
            "column_details": column_details,
            "statistics": statistics,
            "message": "Data analysis completed successfully."
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Data analysis failed: {error}"
        ) from error
