async def ask_ai(history: list[tuple[str, str]], message: str) -> str:
    # 임시: 고정 문장을 돌려준다. Gemini 호출은 AI 담당(이슈 #3)이 교체한다
    # 처음부터 async def로 둬서, 교체한 뒤에도 부르는 쪽(await ask_ai)은 고칠 게 없다
    return "아직 AI가 연결되지 않았습니다. (임시 답변)"
