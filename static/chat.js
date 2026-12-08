// 채팅 화면 동작: 질문을 POST /chat으로 보내고 답을 화면에 붙인다
// 규칙: 사용자 입력·챗봇 답은 textContent로만 넣는다 (innerHTML 금지 — XSS)

const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const button = document.getElementById("send-button");
const messages = document.getElementById("messages");

let sending = false; // 답을 기다리는 동안 true — 연타해도 한 번만 보낸다

// 말풍선 하나를 만들어 목록 끝에 붙이고 돌려준다
function addMessage(text, className) {
  const div = document.createElement("div");
  div.className = "msg " + className;
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

// "답변 생성 중…" 말풍선을 결과(답 또는 오류 안내)로 바꾼다
function showResult(bubble, text, isError) {
  bubble.textContent = text;
  bubble.className = isError ? "msg bot error" : "msg bot";
  messages.scrollTop = messages.scrollHeight;
}

// 답 말풍선 아래에 시간을 붙인다 — 한국식 표기(예: 2026. 12. 8. 오후 12:11:02)
function addTime(date) {
  const div = document.createElement("div");
  div.className = "time";
  div.textContent = date.toLocaleString("ko-KR");
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function setSending(on) {
  sending = on;
  button.disabled = on;
}

// 화면을 열면 내 지난 대화를 불러온다 — GET /api/me/chats는 최신순이라 뒤집어서 오래된 것부터 붙인다
async function loadHistory() {
  setSending(true); // 불러오는 동안 전송을 막아 새 대화가 지난 대화보다 위에 끼지 않게 한다
  try {
    const res = await fetch("/api/me/chats");
    if (res.status === 401) { // 로그인이 풀렸다(만료·로그아웃) — 로그인 화면으로
      location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      addMessage(data.message || "지난 대화를 불러오지 못했습니다.", "bot error");
      return;
    }
    for (const chat of data.reverse()) {
      addMessage(chat.question, "user");
      addMessage(chat.answer, "bot");
      addTime(new Date(chat.created_at)); // created_at은 UTC(…Z) — new Date가 내 PC 시간대로 바꿔 준다
    }
  } catch (err) {
    addMessage("네트워크 오류: 지난 대화를 불러오지 못했습니다.", "bot error");
  } finally {
    setSending(false);
  }
}

loadHistory();

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // 폼 기본 동작(페이지 새로고침)을 막는다
  if (sending) return;

  const message = input.value;
  // 빈 입력 검사는 서버(입력 검증)가 한다 — 화면은 서버가 준 안내를 보여 준다
  setSending(true);
  addMessage(message, "user");
  input.value = "";
  const bubble = addMessage("답변 생성 중…", "bot pending");

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: message }),
    });
    if (res.status === 401) { // 로그인이 풀렸다 — 질문은 저장되지 않았으니 로그인 화면으로 보낸다
      location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({})); // 본문이 JSON이 아니어도 멈추지 않게

    if (res.ok) {
      showResult(bubble, data.answer, false);
      addTime(new Date()); // 방금 저장된 대화 — 지난 대화와 같은 모양으로 지금 시간을 붙인다
    } else {
      // 실패 응답은 {"error", "message"} 모양 — message를 보여 준다
      showResult(bubble, data.message || "요청을 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.", true);
      input.value = message; // 실패한 질문은 저장되지 않으니 다시 보낼 수 있게 돌려 둔다
    }
  } catch (err) {
    // 서버에 닿지 못함 (서버 꺼짐·인터넷 끊김)
    showResult(bubble, "네트워크 오류: 서버에 연결하지 못했습니다.", true);
    input.value = message;
  } finally {
    setSending(false);
    input.focus();
  }
});
