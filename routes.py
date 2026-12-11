
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db

from backend.app.schemas.user import (
    UserCreate,
    UserResponse
)
from backend.app.schemas.auth import TokenResponse
from backend.app.schemas.model import (
    ModelTrainingRequest,
    ModelPredictionRequest
)

from backend.app.services.user_service import (
    create_user,
    authenticate_user
)
from backend.app.services.dataset_service import (
    upload_dataset,
    list_datasets
)
from backend.app.services.data_analysis_service import (
    analyze_dataset
)
from backend.app.services.model_service import (
    train_model,
    list_models,
    delete_model,
    predict_model
)

from backend.app.core.security import (
    create_access_token,
    get_current_user,
    require_role
)

from backend.app.models.user import User


router = APIRouter()


# ==========================================
# HOME
# ==========================================

@router.get("/")
def home():
    return {
        "message": "ORION AI API",
        "platform": "Intelligent Enterprise Data Science & AI Platform",
        "status": "Running"
    }


# ==========================================
# HEALTH
# ==========================================

@router.get("/health")
def health():
    return {
        "status": "healthy",
        "platform": "ORION AI"
    }


# ==========================================
# USER REGISTRATION
# ==========================================

@router.post(
    "/users/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        return create_user(db, user_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ==========================================
# USER LOGIN
# ==========================================

@router.post(
    "/users/login",
    response_model=TokenResponse
)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    if (
        not form_data.username.strip()
        or not form_data.password
        or len(form_data.password) > 1024
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = authenticate_user(
        db,
        form_data.username,
        form_data.password
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(
        data={"sub": user.username}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ==========================================
# CURRENT USER PROFILE
# ==========================================

@router.get(
    "/users/me",
    response_model=UserResponse
)
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# ==========================================
# DATASET UPLOAD
# ==========================================

@router.post("/datasets/upload")
async def upload_dataset_route(
    file: UploadFile = File(...),
    current_user: User = Depends(
        require_role("analyst", "admin")
    )
):
    return await upload_dataset(file)


# ==========================================
# LIST DATASETS
# ==========================================

@router.get("/datasets")
def get_datasets(
    current_user: User = Depends(get_current_user)
):
    datasets = list_datasets()

    return {
        "datasets": datasets,
        "total": len(datasets)
    }


# ==========================================
# DATASET ANALYSIS
# ==========================================

@router.get("/datasets/{dataset_id}/analysis")
def dataset_analysis(
    dataset_id: str,
    current_user: User = Depends(
        require_role("analyst", "admin")
    )
):
    return analyze_dataset(dataset_id)


# ==========================================
# TRAIN MACHINE LEARNING MODEL
# ==========================================

@router.post("/models/train")
def train_model_route(
    request: ModelTrainingRequest,
    current_user: User = Depends(
        require_role("analyst", "admin")
    )
):
    return train_model(
        dataset_id=request.dataset_id,
        target_column=request.target_column,
        task_type=request.task_type,
        model_name=request.model_name
    )


# ==========================================
# LIST TRAINED MODELS
# ==========================================

@router.get("/models")
def get_models(
    current_user: User = Depends(get_current_user)
):
    models = list_models()

    return {
        "models": models,
        "total": len(models)
    }


# ==========================================
# DELETE TRAINED MODEL
# ==========================================

@router.delete("/models/{model_id}")
def delete_model_route(
    model_id: str,
    current_user: User = Depends(
        require_role("admin")
    )
):
    return delete_model(model_id)


# ==========================================
# MODEL PREDICTION
# ==========================================

@router.post("/models/{model_id}/predict")
def predict_model_route(
    model_id: str,
    request: ModelPredictionRequest,
    current_user: User = Depends(
        require_role("analyst", "admin")
    )
):
    return predict_model(
        model_id=model_id,
        records=request.records
    )


# ==========================================
# VIEWER ACCESS
# ==========================================

@router.get("/rbac/viewer")
def viewer_access(
    current_user: User = Depends(
        require_role("viewer", "analyst", "admin")
    )
):
    return {
        "message": "Viewer access granted."
    }


# ==========================================
# ANALYST ACCESS
# ==========================================

@router.get("/rbac/analyst")
def analyst_access(
    current_user: User = Depends(
        require_role("analyst", "admin")
    )
):
    return {
        "message": "Analyst access granted."
    }


# ==========================================
# ADMIN ACCESS
# ==========================================

@router.get("/rbac/admin")
def admin_access(
    current_user: User = Depends(
        require_role("admin")
    )
):
    return {
        "message": "Administrator access granted."
    }

