"""ModelRouter — selects the right LLM per organisation.

The router supports:

* Nemotron 3 Ultra           (NVIDIA NIM endpoint, OpenAI-compatible)
* Gemini                     (Google, langchain-google-genai)
* Claude                     (Anthropic, langchain-anthropic)
* OpenAI                     (GPT family via langchain-openai)
* Local Models               (Ollama / vLLM, OpenAI-compatible endpoint)

Per-tenant preferences are resolved through a
:class:`TenantModelConfigProvider` Protocol. The default in-memory provider
reads from settings; production implementations read from the
``organizations`` row or a dedicated ``tenant_model_config`` table.

The router never imports a provider SDK at module import time — every LangChain
integration is imported lazily so a missing optional dependency degrades to an
explicit, typed error rather than crashing the whole process.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable
from uuid import UUID

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.exceptions import LLMError

logger = get_logger(__name__)

# Canonical provider ids used across the system.
ProviderId = Literal["nemotron", "gemini", "claude", "openai", "local"]


# --------------------------------------------------------------------------- #
# Tenant config
# --------------------------------------------------------------------------- #


@dataclass
class TenantModelConfig:
    """What the Supervisor needs to know to pick an LLM for a tenant."""

    organization_id: UUID
    provider: ProviderId
    model_name: str
    temperature: float = 0.0
    max_tokens: int = 4096
    extra_kwargs: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class TenantModelConfigProvider(Protocol):
    """Pluggable source of per-tenant model preferences."""

    async def get(self, organization_id: UUID) -> TenantModelConfig | None: ...


class DefaultTenantConfigProvider:
    """Fallback provider that always returns settings values.

    Real tenants should be served by a Postgres-backed provider; this default
    keeps the router operational without a database round-trip and is the one
    used when the DI container does not wire a richer provider.
    """

    def __init__(self) -> None:
        self._settings = get_settings()

    async def get(self, organization_id: UUID) -> TenantModelConfig | None:
        enabled = self._settings.enabled_providers_list
        provider: ProviderId = enabled[0] if enabled else "openai"
        model_name = {
            "openai": self._settings.llm_model,
            "local": self._settings.local_model_name,
            "nemotron": self._settings.nemotron_model,
            "gemini": "gemini-2.0-flash",
            "claude": "claude-3-5-sonnet-latest",
        }.get(provider, self._settings.llm_model)
        return TenantModelConfig(
            organization_id=organization_id,
            provider=provider,
            model_name=model_name,
            temperature=self._settings.llm_temperature,
        )


# --------------------------------------------------------------------------- #
# Builders — one per provider
# --------------------------------------------------------------------------- #


def _build_openai(model_name: str, temperature: float, **kw: Any) -> Any:
    from langchain_openai import ChatOpenAI  # noqa: PLC0415
    settings = get_settings()
    return ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base,
        **kw,
    )


def _build_local(model_name: str, temperature: float, **kw: Any) -> Any:
    # Ollama / vLLM speak the OpenAI Chat Completions API — reuse ChatOpenAI.
    from langchain_openai import ChatOpenAI  # noqa: PLC0415
    settings = get_settings()
    return ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key="local",
        base_url=settings.local_model_base,
        **kw,
    )


def _build_nemotron(model_name: str, temperature: float, **kw: Any) -> Any:
    # NVIDIA NIM endpoints are OpenAI-compatible.
    from langchain_openai import ChatOpenAI  # noqa: PLC0415
    settings = get_settings()
    return ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key=settings.nemotron_api_key,
        base_url=settings.nemotron_api_base,
        **kw,
    )


def _build_gemini(model_name: str, temperature: float, **kw: Any) -> Any:
    from langchain_google_genai import ChatGoogleGenerativeAI  # noqa: PLC0415
    settings = get_settings()
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature,
        google_api_key=settings.gemini_api_key,
        **kw,
    )


def _build_claude(model_name: str, temperature: float, **kw: Any) -> Any:
    from langchain_anthropic import ChatAnthropic  # noqa: PLC0415
    settings = get_settings()
    return ChatAnthropic(
        model=model_name,
        temperature=temperature,
        api_key=settings.anthropic_api_key,
        api_url=settings.anthropic_api_base,
        **kw,
    )


_BUILDERS: dict[ProviderId, Any] = {
    "openai": _build_openai,
    "local": _build_local,
    "nemotron": _build_nemotron,
    "gemini": _build_gemini,
    "claude": _build_claude,
}


# --------------------------------------------------------------------------- #
# Router
# --------------------------------------------------------------------------- #


class ModelRouter:
    """Routes LLM selection per organisation.

    The router caches both tenant configs and constructed chat-models by
    ``(provider, model_name, temperature)`` so we hand LangChain a single
    reusable client per process.
    """

    def __init__(
        self,
        *,
        config_provider: TenantModelConfigProvider | None = None,
    ) -> None:
        self._provider = config_provider or DefaultTenantConfigProvider()
        self._model_cache: dict[tuple[str, str, float], Any] = {}

    # ------------------------------------------------------------------ #
    # Public surface used by the Supervisor
    # ------------------------------------------------------------------ #

    async def resolve_config(self, organization_id: UUID) -> TenantModelConfig:
        """Return the active :class:`TenantModelConfig` for a tenant."""
        cfg = await self._provider.get(organization_id)
        if cfg is not None:
            return cfg
        # Hard fallback to avoid None propagation.
        return await DefaultTenantConfigProvider().get(organization_id)  # type: ignore[no-any-return]

    async def get_model(self, organization_id: UUID) -> Any:
        """Return a LangChain chat model for the tenant.

        Raises :class:`LLMError` if no provider can be built (e.g. missing
        credentials) so the supervisor can route to error recovery.
        """
        cfg = await self.resolve_config(organization_id)
        cache_key = (cfg.provider, cfg.model_name, cfg.temperature)
        if cache_key in self._model_cache:
            return self._model_cache[cache_key]

        builder = _BUILDERS.get(cfg.provider)
        if builder is None:
            raise LLMError(
                f"Unknown LLM provider '{cfg.provider}'",
                details={"provider": cfg.provider, "model": cfg.model_name},
            )

        try:
            model = builder(
                cfg.model_name,
                cfg.temperature,
                max_tokens=cfg.max_tokens,
                **cfg.extra_kwargs,
            )
        except Exception as exc:  # noqa: BLE001
            # Try a sane fallback chain before giving up.
            logger.warning(
                "llm.build_failed",
                provider=cfg.provider, model=cfg.model_name, error=str(exc),
            )
            model = self._fallback_model(cfg)
            if model is None:
                raise LLMError(
                    "Could not build any LLM for this tenant",
                    details={
                        "requested_provider": cfg.provider,
                        "requested_model": cfg.model_name,
                        "error": str(exc),
                    },
                ) from exc

        self._model_cache[cache_key] = model
        logger.info(
            "llm.ready",
            provider=cfg.provider, model=cfg.model_name,
            tenant=str(organization_id),
        )
        return model

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #

    def _fallback_model(self, failed: TenantModelConfig) -> Any | None:
        """Walk ``enabled_providers`` looking for any provider that builds."""
        settings = get_settings()
        for provider in settings.enabled_providers_list:
            if provider == failed.provider:
                continue
            builder = _BUILDERS.get(provider)  # type: ignore[assignment]
            if builder is None:
                continue
            model_name = {
                "openai": settings.llm_model,
                "local": settings.local_model_name,
                "nemotron": settings.nemotron_model,
                "gemini": "gemini-2.0-flash",
                "claude": "claude-3-5-sonnet-latest",
            }.get(provider, settings.llm_model)
            try:
                model = builder(model_name, settings.llm_temperature)
                self._model_cache[(provider, model_name, settings.llm_temperature)] = model
                logger.warning(
                    "llm.fallback_used",
                    fallback_provider=provider, fallback_model=model_name,
                    failed_provider=failed.provider,
                )
                return model
            except Exception as exc:  # noqa: BLE001
                logger.warning("llm.fallback_failed", provider=provider, error=str(exc))
                continue
        return None


# Module-level router (single instance).
model_router = ModelRouter()
