from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import AIServiceException
from app.core.security import require_internal_service_auth
from app.database.repositories.query import QueryRepository
from app.rag.pipeline import RAGPipeline
from app.schemas.common import ApiResponse
from app.schemas.rag import RAGQueryData, RAGQueryRequest
from app.services.providers.base import EmbeddingProvider, LLMProvider, RerankerProvider
from app.services.providers.openai_compatible import (
    HttpRerankerProvider,
    LexicalFallbackReranker,
    OpenAICompatibleEmbeddingProvider,
    OpenAICompatibleLLMProvider,
)

router = APIRouter(
    prefix="/queries",
    tags=["internal-queries"],
    dependencies=[Depends(require_internal_service_auth)],
)


def _build_embedding_provider(settings: Settings) -> EmbeddingProvider:
    return OpenAICompatibleEmbeddingProvider(
        provider=settings.embedding_provider,
        model=settings.embedding_model_name,
        model_version=settings.embedding_model_version,
        dimensions=settings.embedding_dimensions,
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
        timeout_seconds=settings.embedding_timeout_seconds,
        max_retries=settings.embedding_max_retries,
    )


def _build_reranker_provider(settings: Settings) -> RerankerProvider:
    if settings.reranker_provider == "http" and settings.reranker_base_url:
        return HttpRerankerProvider(
            model=settings.reranker_model_name or "rerank-default",
            base_url=settings.reranker_base_url,
            api_key=settings.reranker_api_key,
            timeout_seconds=settings.reranker_timeout_seconds,
            max_retries=settings.reranker_max_retries,
        )
    return LexicalFallbackReranker()


def _build_llm_provider(settings: Settings) -> LLMProvider:
    return OpenAICompatibleLLMProvider(
        provider=settings.llm_provider,
        model=settings.llm_model_name,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )


def get_rag_pipeline(
    request: Request,
    session: AsyncSession = Depends(get_db),  # noqa: B008
) -> RAGPipeline:
    """Build a per-request RAGPipeline resolving configured or overridden providers."""
    settings: Settings = request.app.state.settings
    embedder = getattr(request.app.state, "embedding_provider", None) or _build_embedding_provider(
        settings
    )
    reranker = getattr(request.app.state, "reranker_provider", None) or _build_reranker_provider(
        settings
    )
    llm = getattr(request.app.state, "llm_provider", None) or _build_llm_provider(settings)
    return RAGPipeline(
        settings=settings,
        query_repository=QueryRepository(session),
        embedding_provider=embedder,
        reranker_provider=reranker,
        llm_provider=llm,
    )


@router.post(
    "",
    response_model=ApiResponse[RAGQueryData],
    status_code=status.HTTP_200_OK,
)
async def execute_rag_query(
    payload: RAGQueryRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),  # noqa: B008
    pipeline: RAGPipeline = Depends(get_rag_pipeline),  # noqa: B008
) -> ApiResponse[RAGQueryData]:
    """Execute the grounded RAG query pipeline for an authorized Core request."""
    try:
        result = await pipeline.execute(payload)
        await session.commit()
    except AIServiceException:
        try:
            await session.commit()
        except Exception:
            await session.rollback()
        raise
    except Exception:
        await session.rollback()
        raise

    return ApiResponse[RAGQueryData](
        success=True,
        data=result,
        error=None,
        request_id=getattr(request.state, "request_id", str(payload.request_id)),
    )
