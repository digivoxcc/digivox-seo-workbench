"""Workspace files shared by the local web process and worker."""

import json
import os
import time
import uuid


class Store:
    def __init__(self, path):
        self.W = path

    @staticmethod
    def readj(path, default=None):
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return default

    @staticmethod
    def putj(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(uuid.uuid4().hex + ".tmp")
        try:
            with tmp.open("w", encoding="utf-8") as stream:
                json.dump(value, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            for attempt in range(6):
                try:
                    os.replace(tmp, path)
                    return
                except PermissionError:
                    if attempt == 5:
                        raise
                    time.sleep(0.05)
        finally:
            tmp.unlink(missing_ok=True)
