
import json
import logging
import uuid
from pathlib import Path

import pandas as pd

from fastapi import HTTPException, UploadFile


# ==========================================
# CONFIGURATION
# ==========================================

logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".csv"}

MAX_FILE_SIZE = 20 * 1024 * 1024 * 1024

UPLOAD_CHUNK_SIZE = 8 * 1024 * 1024
CSV_CHUNK_SIZE = 100_000

MAX_FILENAME_LENGTH = 255


# ==========================================
# UPLOAD DATASET
# ==========================================

async def upload_dataset(file: UploadFile):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    original_filename = Path(
        file.filename.replace("\\", "/")
    ).name.strip()

    if (
        not original_filename
        or len(original_filename) > MAX_FILENAME_LENGTH
        or any(ord(char) < 32 for char in original_filename)
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename."
        )

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported."
        )

    dataset_id = str(uuid.uuid4())

    temporary_path = UPLOAD_DIR / f"{dataset_id}.part"
    file_path = UPLOAD_DIR / f"{dataset_id}.csv"
    metadata_path = UPLOAD_DIR / f"{dataset_id}.json"
    temporary_metadata_path = UPLOAD_DIR / f"{dataset_id}.json.tmp"

    total_size = 0

    try:

        # ======================================
        # SAVE UPLOAD IN CHUNKS
        # ======================================

        with temporary_path.open("xb") as destination:

            while True:

                chunk = await file.read(UPLOAD_CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Maximum file size is 20 GB."
                    )

                destination.write(chunk)

            destination.flush()

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="File is empty."
            )

        # ======================================
        # PROCESS CSV IN CHUNKS
        # ======================================

        total_rows = 0
        total_columns = 0
        column_names = []
        preview = []

        for dataframe in pd.read_csv(
            temporary_path,
            chunksize=CSV_CHUNK_SIZE,
            low_memory=True,
            on_bad_lines="error"
        ):

            if not column_names:

                column_names = [
                    str(column)
                    for column in dataframe.columns
                ]

                total_columns = len(column_names)

                if total_columns == 0:
                    raise HTTPException(
                        status_code=400,
                        detail="CSV has no valid columns."
                    )

            total_rows += len(dataframe)

            if len(preview) < 5:

                remaining = 5 - len(preview)

                preview.extend(
                    dataframe.head(remaining)
                    .fillna("")
                    .to_dict(orient="records")
                )

        if total_columns == 0:
            raise HTTPException(
                status_code=400,
                detail="CSV file does not contain valid columns."
            )

        # ======================================
        # PREPARE METADATA
        # ======================================

        metadata = {
            "dataset_id": dataset_id,
            "filename": original_filename,
            "file_size_bytes": total_size,
            "file_size_mb": round(
                total_size / (1024 * 1024), 2
            ),
            "rows": int(total_rows),
            "columns": int(total_columns),
            "column_names": column_names,
            "preview": preview
        }

        # ======================================
        # ATOMIC FILE FINALIZATION
        # ======================================

        temporary_path.replace(file_path)

        with temporary_metadata_path.open(
            "x",
            encoding="utf-8"
        ) as metadata_file:

            json.dump(
                metadata,
                metadata_file,
                indent=4,
                ensure_ascii=False,
                default=str
            )

            metadata_file.flush()

        temporary_metadata_path.replace(metadata_path)

        return {
            **metadata,
            "message": "Dataset uploaded successfully."
        }

    except HTTPException:
        raise

    except (pd.errors.ParserError, pd.errors.EmptyDataError):

        raise HTTPException(
            status_code=400,
            detail="Invalid or malformed CSV file."
        )

    except Exception:

        logger.exception(
            "Dataset upload failed. Dataset ID: %s",
            dataset_id
        )

        raise HTTPException(
            status_code=400,
            detail="Could not process the uploaded CSV file."
        )

    finally:

        temporary_path.unlink(missing_ok=True)

        # Remove incomplete files only.
        if not metadata_path.exists():
            file_path.unlink(missing_ok=True)
            temporary_metadata_path.unlink(missing_ok=True)

        await file.close()


# ==========================================
# LIST DATASETS
# ==========================================

def list_datasets():

    datasets = []

    for file_path in UPLOAD_DIR.glob("*.csv"):

        dataset_id = file_path.stem

        metadata_path = UPLOAD_DIR / f"{dataset_id}.json"

        try:

            if metadata_path.exists():

                with metadata_path.open(
                    "r",
                    encoding="utf-8"
                ) as metadata_file:

                    metadata = json.load(metadata_file)

                if metadata.get("dataset_id") != dataset_id:
                    continue

                datasets.append(metadata)

            else:

                dataframe = pd.read_csv(
                    file_path,
                    nrows=5
                )

                datasets.append({
                    "dataset_id": dataset_id,
                    "filename": file_path.name,
                    "columns": int(len(dataframe.columns)),
                    "file_size_bytes": file_path.stat().st_size
                })

        except Exception:

            logger.exception(
                "Could not read dataset metadata: %s",
                dataset_id
            )

            continue

    return datasets


