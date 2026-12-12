from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.github import (
    GitHubConnectRequest,
    GitHubConnectResponse,
    GitHubImportOptionsRequest,
    GitHubImportOptionsResponse,
)
from app.services.github_integration import (
    GitHubIntegrationError,
    connect_github_account,
    save_github_import_options,
)

router = APIRouter(prefix="/github", tags=["github"])


@router.post("/connect", response_model=GitHubConnectResponse, status_code=status.HTTP_200_OK)
async def connect_github(
    payload: GitHubConnectRequest,
    db: Session = Depends(get_db),
) -> GitHubConnectResponse:
    try:
        return await connect_github_account(db=db, payload=payload)
    except GitHubIntegrationError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GitHub connect failed",
        ) from exc


@router.post("/import-options", response_model=GitHubImportOptionsResponse, status_code=status.HTTP_200_OK)
async def save_import_options(
    payload: GitHubImportOptionsRequest,
    db: Session = Depends(get_db),
) -> GitHubImportOptionsResponse:
    try:
        return await save_github_import_options(db=db, payload=payload)
    except GitHubIntegrationError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GitHub import options save failed",
        ) from exc
