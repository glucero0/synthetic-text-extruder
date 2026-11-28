"""Gemini image and video generation helpers."""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable

from .creation_utils import build_media_creation, title_from_prompt
from .media_store import write_media_bytes
from .modality import classify_model_modality

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[Any], None]


def _emit(
    progress: ProgressCallback | None,
    message: str,
    *,
    percent: float | None = None,
    title: str = "Generating",
) -> None:
    if not progress:
        return
    from .cancellation import GenerationCancelled

    payload: dict[str, Any] = {
        "message": message,
        "phase": "generate",
        "title": title,
    }
    if percent is not None:
        payload["percent"] = percent
    try:
        progress(payload)
    except GenerationCancelled:
        raise
    except Exception:  # noqa: BLE001
        logger.debug("progress callback failed", exc_info=True)


def generate_image_with_gemini(
    prompt: str,
    *,
    gemini_cfg: dict[str, Any],
    resolve_api_key: Callable[[dict[str, Any] | None], str | None] | None = None,
    normalize_model: Callable[[str | None], str] | None = None,
    progress: ProgressCallback | None = None,
    basis_media: dict[str, Any] | None = None,
    cancel_event: Any = None,
) -> dict[str, Any]:
    """Generate an image via Gemini image models and store under media/."""
    from .cancellation import run_cancellable
    from .gemini_provider import normalize_gemini_model as _ngm
    from .gemini_provider import resolve_api_key as _rak

    resolve_api_key = resolve_api_key or _rak
    normalize_model = normalize_model or _ngm

    api_key = resolve_api_key(gemini_cfg)
    if not api_key:
        raise RuntimeError(
            "Gemini API key missing. Paste your key in Settings → AI Model (Gemini)."
        )
    prompt = (prompt or "").strip()
    if not prompt:
        raise RuntimeError("Enter a prompt to generate an image.")

    model_name = normalize_model(gemini_cfg.get("image_model"))
    if not model_name:
        from .gemini_provider import ensure_gemini_model_for_modality

        model_name = ensure_gemini_model_for_modality(gemini_cfg, "image")

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError(
            "google-genai is not installed. Run:\n  python -m pip install google-genai"
        ) from exc

    _emit(progress, f"Contacting Gemini image model ({model_name})…", percent=15, title="Generating image")
    client = genai.Client(api_key=api_key)

    image_bytes: bytes | None = None
    mime_type = "image/png"
    basis_bytes = (basis_media or {}).get("bytes") if basis_media else None
    basis_mime = str((basis_media or {}).get("mime_type") or "image/png")
    reference_parts: list[tuple[bytes, str]] = []
    raw_refs = (basis_media or {}).get("reference_media") if basis_media else None
    if isinstance(raw_refs, list):
        for item in raw_refs:
            if not isinstance(item, dict):
                continue
            data = item.get("bytes")
            if not data:
                continue
            mime = str(item.get("mime_type") or "image/png")
            reference_parts.append((bytes(data), mime))

    try:
        if "imagen" not in model_name.lower():
            has_refs = bool(basis_bytes or reference_parts)
            _emit(
                progress,
                "Generating image from basis…" if has_refs else "Generating image…",
                percent=40,
                title="Generating image",
            )
            contents: list[Any]
            if has_refs:
                if reference_parts and basis_bytes:
                    edit_prompt = (
                        "Using the provided reference images as lineage context. "
                        "The last image is the current basis to edit; earlier images "
                        "are ancestors from the same chain. Create a new image. "
                        "Follow this instruction:\n" + prompt
                    )
                else:
                    edit_prompt = (
                        "Using the provided reference image as the basis, create a new image. "
                        "Follow this instruction:\n" + prompt
                    )
                contents = [
                    types.Part.from_bytes(data=data, mime_type=mime)
                    for data, mime in reference_parts
                ]
                if basis_bytes:
                    contents.append(
                        types.Part.from_bytes(
                            data=bytes(basis_bytes), mime_type=basis_mime
                        )
                    )
                contents.append(edit_prompt)
            else:
                contents = [prompt]
            response = run_cancellable(
                lambda: client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["TEXT", "IMAGE"],
                    ),
                ),
                cancel_event,
            )
            for cand in getattr(response, "candidates", None) or []:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        data = inline.data
                        if isinstance(data, str):
                            import base64

                            image_bytes = base64.b64decode(data)
                        else:
                            image_bytes = bytes(data)
                        mime_type = getattr(inline, "mime_type", None) or "image/png"
                        break
                if image_bytes:
                    break
        else:
            if basis_bytes or reference_parts:
                raise RuntimeError(
                    "Imagen models in this app do not accept a Studio media basis. "
                    "Switch the Gemini Image model to a Flash Image model, or Clear basis."
                )
            _emit(progress, "Generating image (Imagen)…", percent=40, title="Generating image")
            response = run_cancellable(
                lambda: client.models.generate_images(
                    model=model_name,
                    prompt=prompt,
                    config=types.GenerateImagesConfig(number_of_images=1),
                ),
                cancel_event,
            )
            for generated in getattr(response, "generated_images", None) or []:
                img = getattr(generated, "image", None)
                if img is None:
                    continue
                data = getattr(img, "image_bytes", None) or getattr(img, "data", None)
                if data:
                    image_bytes = bytes(data)
                    mime_type = getattr(img, "mime_type", None) or "image/png"
                    break
    except Exception as exc:
        from .cancellation import GenerationCancelled

        if isinstance(exc, GenerationCancelled):
            raise
        raise RuntimeError(f"Gemini image generation error: {exc}") from exc

    if not image_bytes:
        raise RuntimeError("Gemini returned no image data.")

    _emit(progress, "Saving image…", percent=85, title="Generating image")
    creation_id = f"doc_{uuid.uuid4().hex[:10]}"
    stored = write_media_bytes(creation_id, image_bytes, mime_type=mime_type)
    return build_media_creation(
        modality="image",
        prompt=prompt,
        media_path=stored["mediaPath"],
        mime_type=stored["mimeType"],
        title=title_from_prompt(prompt),
        model_info={
            "provider": "gemini",
            "repo_id": model_name,
            "modality": "image",
            "basis": bool(basis_bytes),
        },
        creation_id=creation_id,
    )


def _extract_interaction_video(interaction: Any, client: Any) -> tuple[bytes | None, str]:
    """Extract video bytes and mime_type from a Gemini Interactions response."""
    import base64
    import urllib.request

    def _get(obj: Any, *names: str) -> Any:
        if obj is None:
            return None
        if isinstance(obj, dict):
            for n in names:
                if n in obj and obj[n] is not None:
                    return obj[n]
            return None
        for n in names:
            v = getattr(obj, n, None)
            if v is not None:
                return v
        return None

    def _decode(raw: Any) -> bytes | None:
        if raw is None:
            return None
        if isinstance(raw, (bytes, bytearray)):
            return bytes(raw)
        if isinstance(raw, str):
            try:
                return base64.b64decode(raw)
            except Exception:  # noqa: BLE001
                return None
        return None

    candidates: list[Any] = []
    direct = _get(interaction, "output_video", "outputVideo")
    if direct is not None:
        candidates.append(direct)
    for step in _get(interaction, "steps") or []:
        for block in _get(step, "content") or []:
            candidates.append(block)
    for block in _get(interaction, "outputs", "output") or []:
        candidates.append(block)

    for item in candidates:
        if isinstance(item, (bytes, bytearray)):
            return bytes(item), "video/mp4"
        btype = str(_get(item, "type") or "").strip().lower()
        mime = str(_get(item, "mime_type", "mimeType") or "").strip()
        if btype and btype != "video" and not mime.lower().startswith("video/"):
            continue
        data = _decode(_get(item, "data", "video_bytes", "videoBytes"))
        if data:
            return data, mime or "video/mp4"
        uri = _get(item, "uri", "url", "file_uri", "fileUri")
        if uri:
            files = getattr(client, "files", None)
            if files is not None and hasattr(files, "download"):
                try:
                    dl = files.download(file=item)
                    if isinstance(dl, (bytes, bytearray)):
                        return bytes(dl), mime or "video/mp4"
                except Exception:  # noqa: BLE001
                    logger.debug("Interactions video files.download failed", exc_info=True)
            req = urllib.request.Request(str(uri))
            with urllib.request.urlopen(req, timeout=300) as resp:
                return resp.read(), resp.headers.get_content_type() or mime or "video/mp4"
    return None, "video/mp4"


def generate_video_with_gemini(
    prompt: str,
    *,
    gemini_cfg: dict[str, Any],
    resolve_api_key: Callable[[dict[str, Any] | None], str | None] | None = None,
    normalize_model: Callable[[str | None], str] | None = None,
    progress: ProgressCallback | None = None,
    basis_media: dict[str, Any] | None = None,
    cancel_event: Any = None,
) -> dict[str, Any]:
    """Generate a video via Gemini video models (Veo or Gemini Omni / Interactions) and store as MP4."""
    from .cancellation import run_cancellable
    from .gemini_provider import normalize_gemini_model as _ngm
    from .gemini_provider import resolve_api_key as _rak

    resolve_api_key = resolve_api_key or _rak
    normalize_model = normalize_model or _ngm

    api_key = resolve_api_key(gemini_cfg)
    if not api_key:
        raise RuntimeError(
            "Gemini API key missing. Paste your key in Settings → AI Model (Gemini)."
        )
    prompt = (prompt or "").strip()
    if not prompt:
        raise RuntimeError("Enter a prompt to generate a video.")

    model_name = normalize_model(gemini_cfg.get("video_model"))
    if not model_name:
        from .gemini_provider import ensure_gemini_model_for_modality

        model_name = ensure_gemini_model_for_modality(gemini_cfg, "video")

    try:
        import time

        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError(
            "google-genai is not installed. Run:\n  python -m pip install google-genai"
        ) from exc

    _emit(progress, f"Contacting Gemini video model ({model_name})…", percent=10, title="Generating video")
    client = genai.Client(api_key=api_key)

    basis_bytes = (basis_media or {}).get("bytes") if basis_media else None
    basis_mime = str((basis_media or {}).get("mime_type") or "image/png")
    low_model = model_name.lower()
    use_interactions = (
        ("omni" in low_model or "genie" in low_model)
        and "veo" not in low_model
        and hasattr(client, "interactions")
    )

    try:
        _emit(
            progress,
            "Starting video generation from basis…"
            if basis_bytes
            else "Starting video generation (this can take a few minutes)…",
            percent=25,
            title="Generating video",
        )
        video_bytes: bytes | None = None
        mime_type = "video/mp4"

        if use_interactions:
            import base64

            if basis_bytes:
                b64 = base64.b64encode(bytes(basis_bytes)).decode("ascii")
                interaction_input: Any = [
                    {"type": "text", "text": f"Generate a video: {prompt}"},
                    {"type": "image", "data": b64, "mime_type": basis_mime},
                ]
            else:
                interaction_input = f"Generate a video: {prompt}"
            interaction = run_cancellable(
                lambda: client.interactions.create(
                    model=model_name,
                    input=interaction_input,
                ),
                cancel_event,
            )
            video_bytes, mime_type = _extract_interaction_video(interaction, client)
            if not video_bytes:
                raise RuntimeError(
                    f'Model "{model_name}" returned no video clip bytes '
                    "(interactive/streaming-only or text-only response)."
                )
        else:
            gen_kwargs: dict[str, Any] = {
                "model": model_name,
                "prompt": prompt,
                "config": types.GenerateVideosConfig(number_of_videos=1),
            }
            if basis_bytes:
                # Image-to-video (video basis is reduced to a reference frame upstream)
                gen_kwargs["image"] = types.Image(
                    image_bytes=bytes(basis_bytes),
                    mime_type=basis_mime,
                )

            def _start_videos() -> Any:
                try:
                    return client.models.generate_videos(**gen_kwargs)
                except TypeError:
                    if not basis_bytes:
                        raise
                    # Older SDKs: retry without typed Image kwargs
                    return client.models.generate_videos(
                        model=model_name,
                        prompt=prompt,
                        image=bytes(basis_bytes),
                        config=types.GenerateVideosConfig(number_of_videos=1),
                    )

            operation = run_cancellable(_start_videos, cancel_event)
            waited = 0
            while not getattr(operation, "done", False):
                # 1s ticks so Cancel is noticed quickly (progress raises GenerationCancelled).
                time.sleep(1)
                waited += 1
                pct = min(85, 25 + waited // 4)
                _emit(
                    progress,
                    f"Rendering video… ({waited}s)",
                    percent=pct,
                    title="Generating video",
                )
                if waited % 8 == 0:
                    operation = client.operations.get(operation)
                elif getattr(operation, "done", False):
                    break
            if not getattr(operation, "done", False):
                operation = client.operations.get(operation)

            result = getattr(operation, "response", None) or getattr(operation, "result", None)
            generated = None
            if result is not None:
                videos = getattr(result, "generated_videos", None) or []
                if videos:
                    generated = videos[0]
            if generated is None:
                raise RuntimeError("Gemini returned no video.")

            video_obj = getattr(generated, "video", None) or generated

            uri = getattr(video_obj, "uri", None)
            files = getattr(client, "files", None)
            if uri and files is not None and hasattr(files, "download"):
                _emit(progress, "Downloading video…", percent=90, title="Generating video")
                try:
                    downloaded = files.download(file=video_obj)
                    if isinstance(downloaded, (bytes, bytearray)):
                        video_bytes = bytes(downloaded)
                except Exception:  # noqa: BLE001
                    logger.debug("client.files.download failed", exc_info=True)

            if video_bytes is None:
                data = getattr(video_obj, "video_bytes", None) or getattr(video_obj, "data", None)
                if data:
                    video_bytes = bytes(data)

            if video_bytes is None and uri:
                import urllib.request

                _emit(progress, "Fetching video file…", percent=90, title="Generating video")
                req = urllib.request.Request(str(uri))
                with urllib.request.urlopen(req, timeout=300) as resp:
                    video_bytes = resp.read()
                    mime_type = resp.headers.get_content_type() or "video/mp4"

            if not video_bytes:
                raise RuntimeError("Could not download generated video bytes.")
    except Exception as exc:
        from .cancellation import GenerationCancelled

        if isinstance(exc, GenerationCancelled):
            raise
        raise RuntimeError(f"Gemini video generation error: {exc}") from exc

    _emit(progress, "Saving video…", percent=95, title="Generating video")
    creation_id = f"doc_{uuid.uuid4().hex[:10]}"
    stored = write_media_bytes(creation_id, video_bytes, mime_type=mime_type or "video/mp4")
    return build_media_creation(
        modality="video",
        prompt=prompt,
        media_path=stored["mediaPath"],
        mime_type=stored["mimeType"],
        title=title_from_prompt(prompt),
        model_info={
            "provider": "gemini",
            "repo_id": model_name,
            "modality": "video",
        },
        creation_id=creation_id,
    )
