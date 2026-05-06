from __future__ import annotations
import json
from pathlib import Path
from coldcapital.models import VideoJob


class StateStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("{}", encoding="utf-8")

    def _read(self) -> dict[str, dict]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data: dict[str, dict]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        tmp.replace(self.path)

    def get(self, slug: str) -> VideoJob:
        data = self._read()
        if slug not in data:
            raise KeyError(slug)
        return VideoJob.model_validate(data[slug])

    def put(self, job: VideoJob) -> None:
        data = self._read()
        data[job.slug] = json.loads(job.model_dump_json())
        self._write(data)

    def list_jobs(self) -> list[VideoJob]:
        data = self._read()
        return [VideoJob.model_validate(v) for v in data.values()]
