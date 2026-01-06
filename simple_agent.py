import asyncio
import os
import json
from dotenv import load_dotenv
from playwright.async_api import async_playwright
import aiohttp

load_dotenv()

class WebAgent:
    def __init__(self):
        self.api_key = os.getenv("PERPLEXITY_API_KEY")
        self.base_url = "https://api.perplexity.ai"
        self.model = "sonar"  # ← ИСПРАВЛЕНО: правильное имя модели
        self.browser = None
        self.page = None

    async def call_perplexity(self, messages: list, max_tokens: int = 1500) -> str:
        """Отправить запрос к LLM (Perplexity)"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.3,
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=60),
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        print(f"❌ Perplexity ошибка: {resp.status} - {text[:300]}")
                        return ""
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"]
            except Exception as e:
                print(f"❌ Ошибка запроса к Perplexity: {e}")
                return ""

    async def get_page_info(self) -> str:
        """Получить информацию о текущей странице"""
        try:
            text_content = await self.page.evaluate(
                """() => {
                    return {
                        url: window.location.href,
                        title: document.title,
                        text: document.body.innerText.slice(0, 3000),
                    }
                }"""
            )
            return json.dumps(text_content, ensure_ascii=False, indent=2)
        except Exception as e:
            return f"Ошибка при чтении страницы: {e}"

    async def click_element(self, selector: str) -> str:
        """Кликнуть по элементу"""
        try:
            await self.page.click(selector, timeout=5000)
            await self.page.wait_for_load_state("networkidle", timeout=3000)
            return "✅ Клик выполнен"
        except Exception as e:
            return f"❌ Ошибка при клике: {e}"

    async def type_text(self, selector: str, text: str) -> str:
        """Ввести текст в поле"""
        try:
            await self.page.fill(selector, text)
            return "✅ Текст введён"
        except Exception as e:
            return f"❌ Ошибка при вводе: {e}"

    async def goto(self, url: str) -> str:
        """Перейти по URL"""
        try:
            await self.page.goto(url, wait_until="load", timeout=10000)
            return f"✅ Перешли на {url}"
        except Exception as e:
            return f"❌ Ошибка при навигации: {e}"

    async def run_agent(self, task: str):
        """Основной цикл агента"""
        print("🤖 Запускаем агента...\n")

        # ИСПРАВЛЕНО: история сообщений правильного формата
        messages = [
            {
                "role": "system",
                "content": "Ты — веб-агент. Помогаешь управлять браузером. Отвечай коротко и конкретно.",
            },
        ]

        async with async_playwright() as p:
            self.browser = await p.chromium.launch(headless=False)
            self.page = await self.browser.new_page()

            step = 0
            max_steps = 5  # Максимум 5 шагов для безопасности

            while step < max_steps:
                step += 1
                print(f"📍 Шаг {step}:")

                # 1. Читаем страницу
                page_info = await self.get_page_info()
                print(f"  📄 Информация получена")

                # 2. Формируем правильный запрос к Perplexity
                user_message = f"Текущая страница:\n{page_info}\n\nЗадача: {task}\n\nЧто делать дальше? Ответь одним действием: goto URL, click SELECTOR, или type SELECTOR TEXT. Или скажи DONE если задача выполнена."
                
                messages.append({"role": "user", "content": user_message})

                response = await self.call_perplexity(messages)
                if not response:
                    print("  ❌ Перплексити не ответила")
                    break

                print(f"  🧠 Ответ: {response[:100]}...")
                messages.append({"role": "assistant", "content": response})

                # 3. Парсим ответ и выполняем действие
                if "done" in response.lower() or "DONE" in response:
                    print("\n✅ Задача завершена!")
                    break

                if response.startswith("goto "):
                    url = response.replace("goto ", "").strip().split('\n')[0]
                    result = await self.goto(url)
                    print(f"  {result}")

                elif response.startswith("click "):
                    selector = response.replace("click ", "").strip().split('\n')[0]
                    result = await self.click_element(selector)
                    print(f"  {result}")

                elif response.startswith("type "):
                    parts = response.replace("type ", "").strip().split(" ", 1)
                    if len(parts) == 2:
                        selector, text = parts
                        result = await self.type_text(selector, text)
                        print(f"  {result}")

                await asyncio.sleep(1)

            await self.browser.close()

async def main():
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        print("❌ Ошибка: PERPLEXITY_API_KEY не найден в .env!")
        return

    print(f"✅ Ключ Perplexity найден\n")

    task = input("💬 Введи задачу для агента: ") or "Открой hh.ru и найди Python вакансии"

    agent = WebAgent()
    await agent.run_agent(task)

if __name__ == "__main__":
    asyncio.run(main())
