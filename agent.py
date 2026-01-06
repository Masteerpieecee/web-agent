import asyncio
import os
from dotenv import load_dotenv

# используем встроенную поддержку OpenAI-совместимых моделей в browser-use
from browser_use import Agent
from browser_use.llm.base import BaseLLMClient
from browser_use.llm.openai import OpenAIClient

load_dotenv()

async def main():
    # 1. Спрашиваем у тебя задачу
    task = input("💬 Введи задачу для агента (например: 'найди Python вакансии на hh.ru'): ")

    # 2. Получаем ключ из окружения
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ Ошибка: OPENAI_API_KEY не найден в .env файле!")
        return

    print(f"✅ Ключ найден: {api_key[:10]}...")

    # 3. Используем OpenAIClient с Z.ai
    llm = OpenAIClient(
        api_key=api_key,
        model="glm-4",
        base_url="https://api.z.ai/api/paas/v4",
    )

    # 4. Создаём агента
    agent = Agent(
        task=task,
        llm=llm,
    )

    # 5. Запускаем работу агента
    print("🤖 Запускаем агента...\n")
    history = await agent.run()
    print("\n✅ Агент завершил работу.")
    print("📜 История шагов:")
    for i, result in enumerate(history.all_results, 1):
        content = result.extracted_content or result.error or "..."
        print(f"  Шаг {i}: {content[:100]}")

if __name__ == "__main__":
    asyncio.run(main())
