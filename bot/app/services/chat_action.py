import asyncio
from contextlib import asynccontextmanager

from aiogram.enums import ChatAction
from aiogram.types import Message


async def _typing_loop(message: Message, interval: float) -> None:
    while True:
        await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)
        await asyncio.sleep(interval)


@asynccontextmanager
async def show_typing(message: Message, interval: float = 4.0):
    task = asyncio.create_task(_typing_loop(message, interval))
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
