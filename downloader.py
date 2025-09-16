import os
import httpx
import aiofiles
import time
from tqdm import tqdm
from typing import Any


class MultiDownloader:
    def __init__(self, headers):
        self.HEADERS = headers
        self.client = httpx.AsyncClient(follow_redirects=True, timeout=60)


    async def _download_single(
        self,
        url: str,
        filename: str,
        total_size: int,
        progress_func: Any | None,
        progress_kwargs: dict | None,
    ):
        """Download using a single stream (used for small files or when server doesn't support ranges)."""
        tqdm_params = {
            "desc": f"Dl {os.path.basename(filename)[:30]}",
            "total": total_size,
            "miniters": 1,
            "unit": "B",
            "unit_scale": True,
            "unit_divisor": 1024,
            "dynamic_ncols": True,
            "position": 0,
            "leave": True,
        }

        interval = (progress_kwargs or {}).get("interval", 1.0)
        last_update = [time.perf_counter()]

        async with self.client.stream("GET", url, headers=self.HEADERS) as r:
            r.raise_for_status()
            async with aiofiles.open(filename, "wb") as f:
                with tqdm(**tqdm_params) as pbar:
                    async for chunk in r.aiter_bytes(self._stream_chunk_bytes):
                        await f.write(chunk)
                        pbar.update(len(chunk))

                        if progress_func and progress_kwargs:
                            now = time.perf_counter()
                            if now - last_update[0] >= interval:
                                await progress_func(
                                    pbar.n,
                                    pbar.total,
                                    progress_kwargs["chat_id"],
                                    progress_kwargs["message_id"],
                                    progress_kwargs.get("prefix", ""),
                                )
                                last_update[0] = now

        # final callback
        if progress_func and progress_kwargs:
            await progress_func(
                total_size,
                total_size,
                progress_kwargs["chat_id"],
                progress_kwargs["message_id"],
                progress_kwargs.get("prefix", ""),
            )
        return filename

    async def download_large_file(
        self,
        url: str,
        filename: str,
        progress_func: Any | None = None,
        progress_kwargs: dict | None = None,
    ):
        filename = os.path.normpath(f"./downloads/{filename}")
        os.makedirs(os.path.dirname(filename), exist_ok=True)

        # ---- Discover size
        head = await self.client.head(url, headers=self.HEADERS)
        total_size = int(head.headers.get("content-length", 0))

        if total_size == 0:
            raise RuntimeError("Could not determine file size (no content-length / content-range).")

        return await self._download_single(url, filename, total_size, progress_func, progress_kwargs)


    async def close(self):
        await self.client.aclose()