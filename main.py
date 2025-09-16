import io
import os
import time
import asyncio
from pyrogram import Client, filters
from pyrogram.errors import FloodWait
from downloader import MultiDownloader
from config import HEADERS

from tools import fmt_size, get_urls_from_string
from tb4 import TeraboxDownloader


bot = Client("superfasttb_bot")



# global dict to store last update times per (chat_id, message_id)
_last_edit_time = {}
_last_progress_data = {}  # to calculate speed



async def progress(
    current: int,
    total: int,
    chat_id: int,
    message_id: int,
    prefix: str = "",
    min_interval: int = 3,  # seconds between updates
):
    now = time.time()
    key = (chat_id, message_id)

    # throttle updates
    last_time = _last_edit_time.get(key, 0)
    if now - last_time < min_interval and current < total:
        return
    _last_edit_time[key] = now

    # speed calculation
    last_curr, last_time_val = _last_progress_data.get(key, (0, now))
    elapsed = now - last_time_val
    speed = (current - last_curr) / elapsed if elapsed > 0 else 0
    _last_progress_data[key] = (current, now)

    # ETA
    eta = (total - current) / speed if speed > 0 else 0
    eta_str = time.strftime("%H:%M:%S", time.gmtime(eta))

    # progress bar
    percent = current * 100 / total
    filled = int(percent // 5)  # 20 chars wide bar
    bar = "█" * filled + "░" * (20 - filled)

    # template
    template = (
        f"{prefix}"
        f"`[{bar}] {percent:.2f}%`\n"
        f"**Size:** {fmt_size(current)}/{fmt_size(total)}\n"
        f"**Speed:** {fmt_size(speed)}/s\n"
        f"**ETA:** {eta_str}\n"
    )

    try:
        await bot.edit_message_text(
            chat_id=chat_id,
            text=template,
            message_id=message_id,
        )
    except FloodWait as e:
        await asyncio.sleep(e.value + 1)


@bot.on_message(filters.forwarded | filters.text)
async def message_handler(client, message):
    """
    Handler for messages.
    Extract link from the message, download it and upload it.
    """

    chat_id = message.chat.id
    msg_id = message.id

    if message.forward_origin is None:
        msg_text = message.text
    else:
        msg_text = message.caption

    urls = get_urls_from_string(msg_text)

    if not urls:
        await client.send_message(
            chat_id=chat_id,
            text="No urls found.",
            reply_to_message_id=msg_id,
        )
        return
    url = urls[0]

    print("URL: ", url)

    # Create Terabox object
    obj = TeraboxDownloader(url)

    # Get tokens
    jstoken = await obj.get_jstoken_and_logid()
    if not jstoken:
        await client.send_message(
            chat_id=chat_id,
            text="Failed to get jsToken.",
            reply_to_message_id=msg_id,
        )
        return

    # Get file info
    uk, share_id, fid, fname, fsize, dlink, thumbnail = await obj.getinfo(obj.get_shorturl(), jstoken)

    rep_message = await client.send_photo(
        chat_id=chat_id,
        photo=thumbnail,
        caption=f"**Filename:** {fname}\nSize: {fmt_size(fsize)}\n",
        reply_to_message_id=msg_id,
    )
    msg_id = rep_message.id


    if dlink is None:
        await client.edit_message_text(
            chat_id=chat_id,
            text=f"No Dlink found.",
            message_id=msg_id,
        )
        return

    # Download file
    md = MultiDownloader(HEADERS)
    outputfile = await md.download_large_file(
        dlink,
        fname,
        progress_func=progress,
        progress_kwargs={
            "chat_id": chat_id,
            "message_id": msg_id,
            "interval": 3,
            "prefix": "**Downloading: **\n",
        },
    )
    md.close()

    thumbnail_content = await obj.get_thumbnail_content(thumbnail)
    # Upload to Telegram
    await client.send_video(
        message.from_user.id,
        outputfile,
        thumb=io.BytesIO(thumbnail_content),
        caption=f"**Filename:** {fname}\n**Size:** {fmt_size(fsize)}\n",
        progress=progress,
        progress_args=(chat_id, msg_id, "**Uploading: **\n"),
    )
    print("Done uploading...")
    try:
        os.remove(outputfile)
    except:
        print("!! ", f"{outputfile} not removed")

    await client.delete_messages(
        chat_id=chat_id,
        message_ids=msg_id,
    )


print("Starting bot.")
bot.run()

