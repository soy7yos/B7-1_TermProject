import unittest

from app.ai import NOTICE, put_notice_on_own_line


class NoticeOnOwnLineTests(unittest.TestCase):
    def test_notice_glued_to_body_moves_to_its_own_line(self):
        # 서버에서 실제로 나온 모양: 본문 마지막 문장 뒤에 띄어쓰기 한 칸만 두고 이어 붙음
        answer = "시간 간격을 두기도 합니다. " + NOTICE
        self.assertEqual(put_notice_on_own_line(answer), "시간 간격을 두기도 합니다.\n" + NOTICE)

    def test_notice_with_trailing_period_also_moves(self):
        # 모델이 고정 문장 끝에 마침표를 붙여도 알아보고, 정한 문구(마침표 없음) 그대로 따로 한 줄에 둔다
        answer = "시간 간격을 두기도 합니다. " + NOTICE + "."
        self.assertEqual(put_notice_on_own_line(answer), "시간 간격을 두기도 합니다.\n" + NOTICE)

    def test_notice_already_on_own_line_stays(self):
        answer = "시간 간격을 두기도 합니다.\n" + NOTICE
        self.assertEqual(put_notice_on_own_line(answer), answer)

    def test_blank_line_before_notice_becomes_one_line_break(self):
        answer = "시간 간격을 두기도 합니다.\n\n" + NOTICE + "\n"
        self.assertEqual(put_notice_on_own_line(answer), "시간 간격을 두기도 합니다.\n" + NOTICE)

    def test_medical_answer_keeps_two_lines(self):
        answer = "의사·약사와 상담해 주세요\n" + NOTICE
        self.assertEqual(put_notice_on_own_line(answer), answer)

    def test_answers_without_notice_are_unchanged(self):
        # 무관한 질문 안내·앞 질문을 되짚는 답에는 고정 문장이 없다 — 손대지 않는다
        for answer in [
            "저는 영양제 정보를 안내하는 챗봇이에요. 영양제 성분, 섭취 시점, 함께 먹을 때의 주의점을 물어봐 주세요.",
            "마그네슘과 칼슘을 같이 먹어도 되는지 물어보셨어요.",
        ]:
            self.assertEqual(put_notice_on_own_line(answer), answer)


if __name__ == "__main__":
    unittest.main()
