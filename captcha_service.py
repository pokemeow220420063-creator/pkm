import os
import asyncio
import aiohttp
from logger import Logger
from dotenv import load_dotenv
from datetime import datetime
from settings import Settings

logger = Logger().get_logger()
load_dotenv()
settings = Settings()

class CaptchaService:
    def __init__(self):
        self.token = (os.getenv("DISCORD_TOKEN", "") or "").strip()
        if not self.token:
            logger.error("DISCORD_TOKEN not found in .env")

        self.predict_captcha_url = (settings.predict_captcha_url or "").strip()

        if self.predict_captcha_url:
            if not self.predict_captcha_url.endswith("/predict"):
                self.predict_captcha_url = self.predict_captcha_url.rstrip("/") + "/predict"
            self._url_fetched = True
            logger.info(f"Predict API loaded: {self.predict_captcha_url}")
        else:
            self.predict_captcha_url = None
            self._url_fetched = False

    async def _fetch_api_url(self):
        from helpers.proxy_manager import ProxyManager
        from helpers.server_link import get_base_url, join

        proxy_url = ProxyManager().get_proxy()
        base = await get_base_url(proxy_url=proxy_url, timeout_s=10.0)
        self.predict_captcha_url = join(base, "/predict")
        self._url_fetched = True

    async def _ensure_api_url(self):
        if self._url_fetched and self.predict_captcha_url:
            return True
        await self._fetch_api_url()
        return bool(self.predict_captcha_url)

    async def download_captcha(self, href):
        from helpers.proxy_manager import ProxyManager
        proxy_url = ProxyManager().get_proxy()

        if not os.path.exists("captchas"):
            os.makedirs("captchas")

        image_id = datetime.now().strftime("%d%m%Y%H%M%S%f")
        file_path = f"captchas/{image_id}.png"

        async with aiohttp.ClientSession() as session:
            for attempt in range(5):
                try:
                    headers = {"User-Agent": "Mozilla/5.0"}
                    async with session.get(href, headers=headers, timeout=10, proxy=proxy_url) as response:
                        if response.status == 200:
                            data = await response.read()
                            with open(file_path, "wb") as f:
                                f.write(data)
                            return file_path
                except Exception as e:
                    logger.error(f"Error downloading captcha (Attempt {attempt + 1}): {e}")
                await asyncio.sleep(1)

        return None

    async def send_image(self, image_path):
        from helpers.proxy_manager import ProxyManager
        proxy_url = ProxyManager().get_proxy()

        if not self.predict_captcha_url:
            await self._ensure_api_url()

        if not self.predict_captcha_url:
            logger.error("Cannot send image: No API URL available")
            return None

        async with aiohttp.ClientSession() as session:
            for attempt in range(5):
                try:
                    data = aiohttp.FormData()
                    data.add_field("token", self.token)
                    data.add_field(
                        "file",
                        open(image_path, "rb"),
                        filename=os.path.basename(image_path),
                        content_type="image/png",
                    )

                    async with session.post(self.predict_captcha_url, data=data, timeout=35, proxy=proxy_url) as response:
                        if response.status != 200:
                            text = await response.text()
                            logger.error(f"API Error: {response.status} - {text}")
                            await asyncio.sleep(5)
                            continue

                        response_json = await response.json()
                        if response_json.get("status") == "success":
                            result = response_json.get("number")
                            remaining = response_json.get("remaining", "?")
                            logger.info(f"Result: {result} | Remaining: {remaining}")
                            return result

                        error_msg = response_json.get("message", "Unknown error")
                        logger.error(f"API Error: {error_msg}")
                        if "Out of predictions" in error_msg:
                            return None

                except Exception as e:
                    logger.error(f"Exception: {e}")

                if attempt < 4:
                    await asyncio.sleep(5)

        logger.info("Failed to send image after 5 attempts")
        return None