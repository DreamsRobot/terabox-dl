import asyncio
import os
import time
from typing import Any
import httpx
from icecream import ic
from tqdm.asyncio import tqdm
from config import HEADERS



class TeraboxDownloader:
    def __init__(self, url: str):
        self.tb_hostname = "https://www.1024tera.com"
        self.url = url
        self.surl = self._shorturl(url)
        self.headers = HEADERS
        self.client = httpx.AsyncClient(timeout=30, follow_redirects=True,headers=self.headers)

    def _shorturl(self, url: str) -> str:
        return url.rstrip("/").split("/")[-1].lstrip("1")

    def get_shorturl(self) -> str:
        return self.surl

    def _find_between(self, s: str, start: str, end: str):
        try:
            start_index = s.find(start) + len(start)
            end_index = s.find(end, start_index)
            return s[start_index:end_index]
        except Exception:
            return None

    async def get_jstoken_and_logid(self):
        print("getting jstoken...")
        main_page_url = f"{self.tb_hostname}/sharing/link?surl={self.surl}"

        resp = await self.client.get(main_page_url, follow_redirects=True)

        if resp.status_code == 200:
            data_js_logid = resp.text
            js_token = self._find_between(data_js_logid, "fn%28%22", "%22%29")
            if js_token and len(js_token) == 256:
                return js_token
            return js_token
        return None

    async def getinfo(self, shorturl: str, jstoken: str):
        print("Getting info...")
        url = (
            f"{self.tb_hostname}/share/list?"
            f"app_id=250528&web=1&channel=dubox&clienttype=0"
            f"&jsToken={jstoken}&page=1&num=20&by=name&order=asc"
            f"&site_referer=&shorturl={shorturl}&root=1"
        )
        resp = await self.client.get(url)

        resp_js = resp.json()
        ic(resp_js)
        shareid = resp_js["share_id"]
        uk = resp_js["uk"]

        records = resp_js["list"]
        record = records[0]
        fsid = record["fs_id"]
        fname = record["server_filename"]
        fsize = record["size"]
        dlink = record.get("dlink")
        thumbs = record.get("thumbs")
        thumb3 = thumbs.get("url3") if thumbs else None

        return uk, shareid, fsid, fname, fsize, dlink, thumb3
    
    async def get_thumbnail_content(self, url: str):
        resp = await self.client.get(url)
        return resp.content

    async def download_large_file(self,
        url: str,
        filename: str,
        progress_func: Any | None = None,
        progress_kwargs: dict | None = None,
    ):
        """
        Downloads a large file from a given URL using httpx with streaming,
        and displays a progress bar.
        """

        filename = os.path.normpath(f"./downloads/{filename}")
        print("Downloading File:", filename)
        with open(filename, "wb") as f:
            async with httpx.AsyncClient() as client:
                async with client.stream(
                    "GET", url, headers=HEADERS, follow_redirects=True, timeout=60
                ) as response:
                    response.raise_for_status()  # Raise an exception for bad status codes

                    total_size = int(response.headers.get("content-length", 0))

                    tqdm_params = {
                        "desc": f"Dl {filename[:30]}",
                        "total": total_size,
                        "miniters": 1,
                        "unit": "B",
                        "unit_scale": True,
                        "unit_divisor": 1024,
                    }
                    time_interval = 1
                    if progress_kwargs is not None and progress_kwargs.get("interval"):
                        time_interval = progress_kwargs["interval"]

                    ptime = time.perf_counter()
                    with tqdm(**tqdm_params) as pbar:
                        downloaded_bytes = 0
                        async for chunk in response.aiter_bytes(1024):
                            f.write(chunk)
                            downloaded_bytes += len(chunk)
                            pbar.update(len(chunk))
                            ctime = time.perf_counter()
                            if ctime - ptime > time_interval:
                                if (
                                    progress_func is not None
                                    and progress_kwargs is not None
                                ):
                                    await progress_func(
                                        pbar.n,
                                        total_size,
                                        progress_kwargs["chat_id"],
                                        progress_kwargs["message_id"],
                                        progress_kwargs["prefix"],
                                    )
                                ptime = time.perf_counter()
        return filename


async def main():

    sample1 = "https://1024terabox.com/s/1zenhxt9OqXeeQAet1n-gMg"
    sample2 = "https://terabox.com/s/1sqA_viuTq29g1nBijqLuOw"
    # sample1 = input("url: ").strip()
    obj = TeraboxDownloader(sample1)

    surl = obj.get_shorturl()
    jstoken = await obj.get_jstoken_and_logid()
    uk, shareid, fsid, fname, fsize, dlink, thumbnail = await obj.getinfo(surl, jstoken)

    print(uk, shareid, fsid, fname, fsize, dlink)
    ic(dlink)
    # from downloader import MultiDownloader
    # md = MultiDownloader(HEADERS)
    # print(await md.download_large_file(dlink, fname))
    stime = time.perf_counter()
    import parfive
    downloader = parfive.Downloader()
    downloader.enqueue_file(dlink, path=fname, cookies={"ndus": "YVk256pteHui0Xlst6cHZCJyxlihzXLbgbS56quc"})
    result = downloader.download()
    print(result)
    etime = time.perf_counter()
    print(f"{etime-stime:.3f}")


if __name__ == "__main__":
    asyncio.run(main())
