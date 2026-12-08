from fastapi import APIRouter, Request

router = APIRouter()  # 가입·로그인·로그아웃 주소는 로그인 담당(이슈 #4)이 여기에 붙인다


def get_current_user(request: Request) -> int:
    # 임시: 로그인 기능이 붙기 전까지 모든 요청을 사용자 1로 본다. 로그인 담당이 세션 확인으로 교체한다
    return 1
