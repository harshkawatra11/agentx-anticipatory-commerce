"""Configuration from environment variables. Every key is optional: without voice keys the demo
still runs typed requests, replays and the benchmark, and the browser's own speech recognition
stays available."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv() -> None:
    for p in (Path(__file__).resolve().parents[1] / ".env", Path(__file__).resolve().parents[2] / ".env"):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass
class Settings:
    gnani_api_key: str = field(default_factory=lambda: os.environ.get("GNANI_API_KEY", ""))
    gnani_model: str = field(default_factory=lambda: os.environ.get("GNANI_STT_MODEL", "prisma-v3.0"))
    gnani_min_silence_ms: int = field(default_factory=lambda: int(os.environ.get("GNANI_MIN_SILENCE_MS", "250")))
    eleven_api_key: str = field(default_factory=lambda: os.environ.get("ELEVENLABS_API_KEY", ""))
    eleven_model: str = field(default_factory=lambda: os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2_realtime"))
    provider_order: list[str] = field(default_factory=lambda: [
        p.strip() for p in os.environ.get("VOICE_PROVIDER_ORDER", "elevenlabs,gnani").split(",") if p.strip()])
    allowed_origins: list[str] = field(default_factory=lambda: [
        o.strip() for o in os.environ.get(
            "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()])
    allow_vercel_previews: bool = field(default_factory=lambda: os.environ.get("ALLOW_VERCEL_PREVIEWS", "1") == "1")

    def key_for(self, provider: str) -> str:
        return {"gnani": self.gnani_api_key, "elevenlabs": self.eleven_api_key}.get(provider, "")

    def configured(self) -> dict[str, bool]:
        return {"gnani": bool(self.gnani_api_key), "elevenlabs": bool(self.eleven_api_key)}

    def origin_ok(self, origin: str | None) -> bool:
        if not origin:
            return True  # non-browser clients (tests, probes)
        if origin in self.allowed_origins or "*" in self.allowed_origins:
            return True
        return self.allow_vercel_previews and origin.startswith("https://") and origin.endswith(".vercel.app")


settings = Settings()
