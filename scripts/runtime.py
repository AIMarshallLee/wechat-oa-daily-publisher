"""运行时安全设施：日志、锁、内容指纹与失败报告。"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import socket
import traceback
import uuid
from pathlib import Path


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path: Path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    tmp.replace(path)


class RunContext:
    def __init__(self, runtime_dir: Path, command: str):
        self.runtime_dir = runtime_dir
        self.command = command
        self.run_id = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}"
        self.log_path = runtime_dir / "runs" / f"{self.run_id}.jsonl"
        self.report_path = runtime_dir / "reports" / f"{self.run_id}.json"
        self.runtime_dir.mkdir(parents=True, exist_ok=True)

    def event(self, level: str, event: str, **details) -> None:
        payload = {"time": utc_now(), "run_id": self.run_id, "command": self.command,
                   "level": level, "event": event, **details}
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
        print(f"[{level}] {event}" + (f" | {details}" if details else ""))

    def failure(self, exc: BaseException, **details) -> Path:
        report = {"time": utc_now(), "run_id": self.run_id, "command": self.command,
                  "status": "failed", "error": str(exc), "details": details,
                  "traceback": traceback.format_exc()}
        write_json(self.report_path, report)
        self.event("ERROR", "run_failed", report=str(self.report_path), error=str(exc))
        return self.report_path


class RunLock:
    """跨进程锁：仅回收同机且确认已退出的旧进程锁。"""
    def __init__(self, runtime_dir: Path, name: str, stale_seconds: int = 7200):
        self.path = runtime_dir / "locks" / f"{name}.lock"
        self.stale_seconds = stale_seconds
        self.token = uuid.uuid4().hex
        self.acquired = False

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            existing = read_json(self.path, {})
            same_host = existing.get("host") == socket.gethostname()
            active = False
            if same_host and isinstance(existing.get("pid"), int):
                try:
                    os.kill(existing["pid"], 0)
                    active = True
                except ProcessLookupError:
                    pass
                except PermissionError:
                    active = True
            if active or not same_host:
                raise RuntimeError(f"已有运行中的任务锁：{self.path}；请确认原任务结束后再重试")
            self.path.unlink()
        payload = {"pid": os.getpid(), "host": socket.gethostname(), "token": self.token, "created_at": utc_now()}
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RuntimeError(f"已有运行中的任务锁：{self.path}") from exc
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
        self.acquired = True
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.acquired and self.path.exists() and read_json(self.path, {}).get("token") == self.token:
            self.path.unlink()
