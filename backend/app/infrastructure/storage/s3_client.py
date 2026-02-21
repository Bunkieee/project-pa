from __future__ import annotations

from dataclasses import dataclass

from app.core.settings import get_settings


@dataclass
class StoredObjectRef:
    bucket: str
    key: str
    url: str


class S3StorageClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.bucket = settings.minio_bucket
        self.endpoint = settings.minio_endpoint

    def build_object_ref(self, key: str) -> StoredObjectRef:
        return StoredObjectRef(
            bucket=self.bucket,
            key=key,
            url=f"http://{self.endpoint}/{self.bucket}/{key}",
        )
