
import json
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from fastapi import HTTPException

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor
)
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from backend.app.services.dataset_service import UPLOAD_DIR


# ==========================================
# MODEL STORAGE
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_DIR = PROJECT_ROOT / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_DATA_LIMIT = 200_000
MAX_PREDICTION_RECORDS = 10_000


# ==========================================
# HELPERS
# ==========================================

def _read_metadata(metadata_path: Path):
    try:
        with open(metadata_path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        if not isinstance(metadata, dict):
            raise ValueError("Invalid metadata format.")

        return metadata

    except (OSError, ValueError, TypeError):
        raise HTTPException(
            status_code=500,
            detail="Could not read valid model metadata."
        )


def _json_safe(value):
    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


# ==========================================
# MODEL TRAINING
# ==========================================

def train_model(
    dataset_id: str,
    target_column: str,
    task_type: str,
    model_name: str = None
):

    dataset_path = UPLOAD_DIR / f"{dataset_id}.csv"

    if not dataset_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    if task_type not in {"classification", "regression"}:
        raise HTTPException(
            status_code=400,
            detail="Task type must be classification or regression."
        )

    if not target_column or not target_column.strip():
        raise HTTPException(
            status_code=400,
            detail="Target column is required."
        )

    try:
        dataframe = pd.read_csv(
            dataset_path,
            nrows=MODEL_DATA_LIMIT,
            low_memory=True
        )

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read dataset: {error}"
        ) from error

    if not dataframe.columns.is_unique:
        raise HTTPException(
            status_code=400,
            detail="Dataset contains duplicate column names."
        )

    if target_column not in dataframe.columns:
        raise HTTPException(
            status_code=400,
            detail="Target column does not exist in the dataset."
        )

    dataframe = dataframe.dropna(subset=[target_column])

    if len(dataframe) < 10:
        raise HTTPException(
            status_code=400,
            detail="At least 10 valid rows are required for training."
        )

    y = dataframe[target_column]
    X = dataframe.drop(columns=[target_column])

    X = X.select_dtypes(
        include=["number", "object", "category", "bool"]
    )

    X = X.dropna(axis=1, how="all")

    if X.empty:
        raise HTTPException(
            status_code=400,
            detail="No usable feature columns were found."
        )

    numeric_columns = X.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = [
        column for column in X.columns
        if column not in numeric_columns
    ]

    transformers = []

    if numeric_columns:
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median"))
            ]
        )

        transformers.append(
            ("numeric", numeric_pipeline, numeric_columns)
        )

    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(strategy="most_frequent")
                ),
                (
                    "encoder",
                    OneHotEncoder(
                        handle_unknown="ignore",
                        max_categories=100
                    )
                )
            ]
        )

        transformers.append(
            ("categorical", categorical_pipeline, categorical_columns)
        )

    preprocessor = ColumnTransformer(
        transformers=transformers
    )

    # ======================================
    # SELECT MODEL
    # ======================================

    if task_type == "classification":

        if y.nunique() < 2:
            raise HTTPException(
                status_code=400,
                detail="Classification requires at least two target classes."
            )

        estimator = RandomForestClassifier(
            n_estimators=150,
            random_state=42,
            n_jobs=-1,
            class_weight="balanced"
        )

    else:

        if not pd.api.types.is_numeric_dtype(y):
            raise HTTPException(
                status_code=400,
                detail="Regression requires a numeric target column."
            )

        estimator = RandomForestRegressor(
            n_estimators=150,
            random_state=42,
            n_jobs=-1
        )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", estimator)
        ]
    )

    # ======================================
    # TRAIN / TEST SPLIT
    # ======================================

    stratify_values = None

    if task_type == "classification":

        class_counts = y.value_counts()

        test_rows = max(1, int(len(dataframe) * 0.2))
        train_rows = len(dataframe) - test_rows

        if (
            class_counts.min() >= 2
            and test_rows >= len(class_counts)
            and train_rows >= len(class_counts)
        ):
            stratify_values = y

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=stratify_values
        )

        pipeline.fit(X_train, y_train)

        predictions = pipeline.predict(X_test)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Model training failed: {error}"
        ) from error

    # ======================================
    # MODEL EVALUATION
    # ======================================

    if task_type == "classification":

        metrics = {
            "accuracy": round(
                float(accuracy_score(y_test, predictions)), 4
            ),
            "precision_weighted": round(
                float(
                    precision_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            ),
            "recall_weighted": round(
                float(
                    recall_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            ),
            "f1_weighted": round(
                float(
                    f1_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            )
        }

    else:

        mse = mean_squared_error(y_test, predictions)
        r2 = r2_score(y_test, predictions)

        metrics = {
            "mae": round(
                float(mean_absolute_error(y_test, predictions)), 4
            ),
            "rmse": round(float(mse ** 0.5), 4),
            "r2": round(float(r2), 4) if math.isfinite(r2) else None
        }

    # ======================================
    # SAVE TRAINED MODEL
    # ======================================

    model_id = str(uuid.uuid4())

    artifact_path = MODEL_DIR / f"{model_id}.joblib"
    metadata_path = MODEL_DIR / f"{model_id}.json"

    metadata = {
        "model_id": model_id,
        "model_name": (
            model_name.strip()
            if model_name and model_name.strip()
            else f"ORION_{task_type.title()}_Model"
        ),
        "algorithm": (
            "RandomForestClassifier"
            if task_type == "classification"
            else "RandomForestRegressor"
        ),
        "dataset_id": dataset_id,
        "target_column": target_column,
        "task_type": task_type,
        "feature_columns": X.columns.tolist(),
        "training_rows": int(len(X_train)),
        "testing_rows": int(len(X_test)),
        "total_rows_used": int(len(dataframe)),
        "metrics": metrics,
        "artifact": artifact_path.name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    try:
        joblib.dump(pipeline, artifact_path)

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as metadata_file:

            json.dump(
                metadata,
                metadata_file,
                indent=4,
                default=str,
                allow_nan=False
            )

    except Exception as error:

        artifact_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"Could not save trained model: {error}"
        ) from error

    return {
        **metadata,
        "message": "Model trained and saved successfully."
    }


# ==========================================
# LIST SAVED MODELS
# ==========================================

def list_models():

    models = []

    for metadata_path in MODEL_DIR.glob("*.json"):

        try:
            with open(
                metadata_path,
                "r",
                encoding="utf-8"
            ) as metadata_file:

                metadata = json.load(metadata_file)

            if not isinstance(metadata, dict):
                continue

            model_id = metadata.get("model_id")
            artifact = metadata.get("artifact")

            if not model_id or not artifact:
                continue

            try:
                uuid.UUID(model_id)
            except (ValueError, TypeError, AttributeError):
                continue

            if artifact != f"{model_id}.joblib":
                continue

            artifact_path = MODEL_DIR / artifact

            if artifact_path.is_file():
                models.append(metadata)

        except (OSError, ValueError, TypeError):
            continue

    models.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )

    return models


# ==========================================
# DELETE SAVED MODEL
# ==========================================

def delete_model(model_id: str):

    try:
        uuid.UUID(model_id)
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid model ID."
        )

    metadata_path = MODEL_DIR / f"{model_id}.json"
    artifact_path = MODEL_DIR / f"{model_id}.joblib"

    if not metadata_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Model not found."
        )

    metadata_path.unlink(missing_ok=True)
    artifact_path.unlink(missing_ok=True)

    return {
        "model_id": model_id,
        "message": "Model deleted successfully."
    }


# ==========================================
# MODEL PREDICTION
# ==========================================

def predict_model(
    model_id: str,
    records: list[dict]
):

    # --------------------------------------
    # VALIDATE MODEL ID
    # --------------------------------------

    try:
        uuid.UUID(model_id)

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid model ID."
        )

    metadata_path = MODEL_DIR / f"{model_id}.json"

    if not metadata_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Model not found."
        )

    # --------------------------------------
    # LOAD MODEL METADATA
    # --------------------------------------

    metadata = _read_metadata(metadata_path)

    # --------------------------------------
    # VALIDATE INPUT RECORDS
    # --------------------------------------

    if not isinstance(records, list) or not records:
        raise HTTPException(
            status_code=400,
            detail="At least one prediction record is required."
        )

    if len(records) > MAX_PREDICTION_RECORDS:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10000 prediction records are allowed per request."
        )

    if not all(isinstance(record, dict) for record in records):
        raise HTTPException(
            status_code=400,
            detail="Every prediction record must be a JSON object."
        )

    feature_columns = metadata.get("feature_columns")

    if (
        not isinstance(feature_columns, list)
        or not feature_columns
        or not all(isinstance(column, str) for column in feature_columns)
        or len(feature_columns) != len(set(feature_columns))
    ):
        raise HTTPException(
            status_code=500,
            detail="Model feature information is missing or invalid."
        )

    # --------------------------------------
    # CHECK REQUIRED FEATURES
    # --------------------------------------

    input_dataframe = pd.DataFrame(records)

    missing_columns = [
        column
        for column in feature_columns
        if column not in input_dataframe.columns
    ]

    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Required feature columns are missing.",
                "missing_columns": missing_columns
            }
        )

    input_dataframe = input_dataframe[feature_columns]

    # --------------------------------------
    # VALIDATE MODEL ARTIFACT
    # --------------------------------------

    artifact_name = metadata.get("artifact")

    if artifact_name != f"{model_id}.joblib":
        raise HTTPException(
            status_code=500,
            detail="Invalid model artifact reference."
        )

    artifact_path = MODEL_DIR / artifact_name

    if not artifact_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Trained model artifact not found."
        )

    # --------------------------------------
    # LOAD PIPELINE AND PREDICT
    # --------------------------------------

    try:
        pipeline = joblib.load(artifact_path)

        predictions = pipeline.predict(input_dataframe)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Prediction failed: {error}"
        ) from error

    # --------------------------------------
    # FORMAT PREDICTIONS
    # --------------------------------------

    formatted_predictions = [
        _json_safe(value)
        for value in predictions
    ]

    result = {
        "model_id": model_id,
        "model_name": metadata.get("model_name"),
        "task_type": metadata.get("task_type"),
        "total_predictions": len(formatted_predictions),
        "predictions": formatted_predictions
    }

    # --------------------------------------
    # CLASSIFICATION PROBABILITIES
    # --------------------------------------

    if metadata.get("task_type") == "classification":

        if hasattr(pipeline, "predict_proba"):

            try:
                probabilities = pipeline.predict_proba(
                    input_dataframe
                )

                classes = pipeline.named_steps["model"].classes_

                result["probabilities"] = [
                    {
                        str(_json_safe(label)): round(
                            float(probability), 6
                        )
                        for label, probability in zip(classes, row)
                    }
                    for row in probabilities
                ]

            except Exception:
                result["probabilities"] = None

    return result
