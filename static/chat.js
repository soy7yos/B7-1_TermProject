// 채팅 화면 동작: 대화방을 고르고, 질문을 POST /chat으로 보내고 답을 화면에 붙인다
// 규칙: 사용자 입력·챗봇 답·방 제목은 textContent로만 넣는다 (innerHTML 금지 — XSS)

const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const button = document.getElementById("send-button");
const messages = document.getElementById("messages");
const roomList = document.getElementById("rooms");
const newChatButton = document.getElementById("new-chat");
const searchForm = document.getElementById("search-form");
const searchInput = document.getElementById("search-input");
const roomsToggle = document.getElementById("rooms-toggle");
const app = document.querySelector(".app");

let sending = false; // 답을 기다리는 동안 true — 연타해도 한 번만 보낸다
let currentRoom = null; // 지금 보고 있는 대화방 번호 — null이면 아직 질문하지 않은 새 대화

// AI 답 마지막 줄의 고정 문장 — 첫째가 지금 문구(app/ai.py NOTICE), 둘째는 #50 전에 저장된 지난 답의 문구
const NOTES = ["참고용 정보예요. 복용 전에 약사와 상담해 주세요", "참고용이며 정확한 판단은 약사 상담이 필요해요"];

// 답을 넣는다 — 끝이 고정 문장이면 따로 떼어 .note 줄로 보여 준다(본문에 붙어 온 예전 답도 같이)
function setAnswer(div, text) {
  const body = text.trimEnd();
  const notice = NOTES.find((n) => body.endsWith(n) || body.endsWith(n + "."));
  if (!notice) {
    div.textContent = text;
    return;
  }
  div.textContent = body.slice(0, body.lastIndexOf(notice)).trimEnd();
  const note = document.createElement("span");
  note.className = "note";
  note.textContent = notice;
  div.appendChild(note);
}

// 말풍선 하나를 만들어 목록 끝에 붙이고 돌려준다
function addMessage(text, className) {
  const div = document.createElement("div");
  div.className = "msg " + className;
  if (className === "bot") {
    setAnswer(div, text);
  } else {
    div.textContent = text;
  }
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

// "답변 생성 중…" 말풍선을 결과(답 또는 오류 안내)로 바꾼다
function showResult(bubble, text, isError) {
  if (isError) {
    bubble.textContent = text;
  } else {
    setAnswer(bubble, text);
  }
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

// 좁은 화면에서 사이드바를 펼치고 접는다 (넓은 화면에선 늘 보이므로 영향이 없다)
function setSidebarOpen(open) {
  app.classList.toggle("sidebar-open", open);
  roomsToggle.setAttribute("aria-expanded", String(open));
}

// 목록에서 지금 방만 강조한다
function markActiveRoom() {
  for (const item of roomList.children) {
    item.classList.toggle("active", Number(item.dataset.id) === currentRoom);
  }
}

// 내 대화방 목록을 사이드바에 그린다 — 서버가 마지막 질문이 최근인 방부터 준다
async function loadRooms() {
  try {
    const res = await fetch("/api/me/conversations");
    if (res.status === 401) { // 로그인이 풀렸다(만료·로그아웃) — 로그인 화면으로
      location.href = "/login";
      return [];
    }
    const rooms = await res.json().catch(() => []);
    if (!res.ok) return [];
    searchInput.value = ""; // 목록을 다시 그리면 검색 결과 보기는 끝낸다
    roomList.replaceChildren();
    for (const room of rooms) {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "room";
      item.dataset.id = room.id;
      item.textContent = room.title;
      item.title = room.title; // 잘린 제목은 마우스를 올리면 전체가 보인다
      item.addEventListener("click", () => openRoom(room.id));
      roomList.appendChild(item);
    }
    markActiveRoom();
    return rooms;
  } catch (err) {
    addMessage("네트워크 오류: 대화 목록을 불러오지 못했습니다.", "bot error");
    return [];
  }
}

// 빈 방 안내 — 무엇을 물어볼 수 있는지 소개하고, 예시 질문을 누르면 입력창에 채운다(바로 보내지는 않는다)
const EXAMPLE_QUESTIONS = [
  "요즘 눈이 자주 피로한데 어떤 영양제를 먹어 보면 좋을까요?",
  "비타민D는 아침에 먹는 게 좋아요, 저녁에 먹는 게 좋아요?",
  "마그네슘이랑 칼슘을 같이 먹어도 되나요?",
];

function showIntro() {
  const intro = document.createElement("div");
  intro.className = "intro";
  const line1 = document.createElement("p");
  line1.textContent = "영양제 성분, 섭취 시점, 함께 먹을 때의 주의점을 안내해 드려요.";
  const line2 = document.createElement("p");
  line2.textContent = "참고용 정보이니 정확한 판단은 의사·약사와 상담해 주세요.";
  // 무엇이 저장·전송되는지 알리고, 개인 건강정보는 적지 않게 한다
  const privacy = document.createElement("p");
  privacy.textContent =
    "대화는 지난 기록을 보여 주려고 저장돼요. 질문은 Google Gemini로 전송돼요. 이름·진단명 같은 개인 건강정보는 적지 말아 주세요.";
  const examples = document.createElement("div");
  examples.className = "examples";
  for (const question of EXAMPLE_QUESTIONS) {
    const example = document.createElement("button");
    example.type = "button";
    example.className = "example";
    example.textContent = question;
    example.addEventListener("click", () => {
      input.value = question;
      input.focus();
    });
    examples.appendChild(example);
  }
  intro.append(line1, line2, privacy, examples);
  messages.appendChild(intro);
}

// 사이드바에 짧은 안내 한 줄을 넣는다 (검색 결과 없음 등)
function addSideNote(text) {
  const p = document.createElement("p");
  p.className = "side-note";
  p.textContent = text;
  roomList.appendChild(p);
}

// 모든 방에서 검색 — GET /api/me/chats?q=단어 (최신순, 최대 50개). 결과를 누르면 그 방을 연다
async function search(word) {
  try {
    const res = await fetch("/api/me/chats?q=" + encodeURIComponent(word));
    if (res.status === 401) {
      location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({}));
    roomList.replaceChildren();
    if (!res.ok) {
      addSideNote(data.message || "검색하지 못했습니다.");
      return;
    }
    if (data.length === 0) {
      addSideNote("찾는 대화가 없어요.");
      return;
    }
    for (const chat of data) {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "room search-result";
      const question = document.createElement("span");
      question.textContent = chat.question;
      const time = document.createElement("span");
      time.className = "search-time";
      time.textContent = new Date(chat.created_at).toLocaleString("ko-KR");
      item.append(question, time);
      item.addEventListener("click", async () => {
        await openRoom(chat.conversation_id);
        loadRooms(); // 검색을 끝내고 방 목록으로 돌아간다
      });
      roomList.appendChild(item);
    }
  } catch (err) {
    roomList.replaceChildren();
    addSideNote("네트워크 오류: 검색하지 못했습니다.");
  }
}

// 새 대화 — 방은 첫 질문을 보낼 때 서버가 만든다(빈 방이 쌓이지 않게)
function newChat() {
  if (sending) return;
  setSidebarOpen(false);
  currentRoom = null;
  messages.replaceChildren();
  showIntro();
  markActiveRoom();
  input.focus();
}

// 방 하나의 기록을 불러온다 — GET /api/me/chats?conversation_id=N은 최신순이라 뒤집어서 오래된 것부터 붙인다
async function openRoom(id) {
  if (sending) return;
  setSidebarOpen(false); // 방을 고르면 좁은 화면에선 사이드바를 접고 채팅을 보여 준다
  setSending(true); // 불러오는 동안 전송을 막아 새 대화가 지난 대화보다 위에 끼지 않게 한다
  currentRoom = id;
  messages.replaceChildren();
  markActiveRoom();
  try {
    const res = await fetch("/api/me/chats?conversation_id=" + id);
    if (res.status === 401) {
      location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      addMessage(data.message || "지난 대화를 불러오지 못했습니다.", "bot error");
      if (res.status === 404) { // 없는 방 — 새 대화로 두고 목록을 다시 받는다
        currentRoom = null;
        loadRooms();
      }
      return;
    }
    if (data.length === 0) showIntro();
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

// 화면을 열면 가장 최근 방을 연다 — 방이 없으면 새 대화
async function start() {
  const rooms = await loadRooms();
  if (rooms.length > 0) {
    openRoom(rooms[0].id);
  } else {
    newChat();
  }
}

newChatButton.addEventListener("click", newChat);
roomsToggle.addEventListener("click", () => setSidebarOpen(!app.classList.contains("sidebar-open")));
// 펼친 사이드바 바깥(채팅 쪽)을 누르면 접는다 — 펼치면 "목록" 버튼이 가려지기 때문
document.querySelector(".wrap").addEventListener("click", (event) => {
  if (event.target !== roomsToggle) setSidebarOpen(false);
});
searchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const word = searchInput.value.trim();
  if (word) {
    search(word);
  } else {
    loadRooms();
  }
});
searchInput.addEventListener("input", () => {
  if (!searchInput.value) loadRooms(); // 검색어를 지우면 방 목록으로 돌아간다
});
start();

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // 폼 기본 동작(페이지 새로고침)을 막는다
  if (sending) return;

  const message = input.value;
  // 빈 입력 검사는 서버(입력 검증)가 한다 — 화면은 서버가 준 안내를 보여 준다
  setSending(true);
  messages.querySelector(".intro")?.remove(); // 첫 질문을 보내면 빈 방 안내를 치운다
  addMessage(message, "user");
  input.value = "";
  const bubble = addMessage("답변 생성 중…", "bot pending");

  // 방 번호를 같이 보내야 AI가 같은 방의 앞 대화를 기억한다. 새 대화면 빼서 서버가 방을 만들게 한다
  const body = currentRoom === null ? { message } : { message, conversation_id: currentRoom };

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (res.status === 401) { // 로그인이 풀렸다 — 질문은 저장되지 않았으니 로그인 화면으로 보낸다
      location.href = "/login";
      return;
    }
    const data = await res.json().catch(() => ({})); // 본문이 JSON이 아니어도 멈추지 않게

    if (res.ok) {
      showResult(bubble, data.answer, false);
      addTime(new Date()); // 방금 저장된 대화 — 지난 대화와 같은 모양으로 지금 시간을 붙인다
      currentRoom = data.conversation_id; // 새 대화였으면 서버가 만든 방 번호를 기억한다
      loadRooms(); // 새 방이 생겼거나 방 순서가 바뀌었다
    } else {
      // 실패 응답은 {"error", "message"} 모양 — message를 보여 준다
      // 1분에 10번 넘게 보내면 서버가 429 TOO_MANY_REQUESTS를 준다 — 잠시 뒤 다시 보내면 된다고 알려 준다
      const text = data.error === "TOO_MANY_REQUESTS"
        ? "질문을 너무 자주 보냈어요. 잠시 뒤 다시 보내 주세요."
        : data.message || "요청을 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.";
      showResult(bubble, text, true);
      input.value = message; // 실패한 질문은 저장되지 않으니 다시 보낼 수 있게 돌려 둔다
      if (data.error === "NOT_FOUND") { // 그 사이 방이 없어졌다 — 다시 보내면 새 방으로 가게
        currentRoom = null;
        loadRooms();
      }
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
