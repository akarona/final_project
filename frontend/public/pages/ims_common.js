/* IMS 공통 틀: 왼쪽 메뉴, 상단 바, AI 비서 자리, 알림, 페이지 이동 */

const $ = (id) => document.getElementById(id);
const num = (v) => Number(v).toLocaleString('ko-KR');
// 사용자가 입력한 글자가 HTML로 실행되지 않도록 바꾼다
const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const orderNo = (idx) => `ORD-${idx}`;

const IMS_PAGES = [
  ['main', '메인화면', 'ims_main.html'],
  ['item', '품목 관리', 'ims_item.html'],
  ['stock', '재고 현황', 'ims_stock.html'],
  ['outbound', '판매 출고', 'ims_outbound.html'],
];

function renderLayout(page) {
  const app = $('app');
  const title = IMS_PAGES.find((p) => p[0] === page)[1];
  const link = ([key, name, href]) => `<a href="${href}" ${key === page ? 'class="on" aria-current="page"' : ''}>${name}</a>`;

  // 왼쪽 메뉴. IMS가 아닌 모듈은 아직 화면이 없어서 누를 수 없게 표시한다.
  const groups = [
    ['고객·주문 (CRM)', '🎧', ['고객 관리', '주문 관리']],
    ['재고 (IMS)', '🏠', null],
    ['구매·협력사 (SRM)', '🏢', ['협력사', '발주', '입고']],
    ['재무 (FMS)', '◎', ['판매대금', '매입대금']],
    ['인사 (HRM)', '👥', ['직원 관리']],
  ];
  $('side').innerHTML = `
    <nav class="menu" aria-label="시스템 메뉴">${groups.map(([name, icon, subs]) => `
      <div class="grp ${subs ? '' : 'open'}">
        <button type="button" class="gh" aria-expanded="${!subs}"><span>${icon}</span><b>${name}</b><em>⌄</em></button>
        <div class="sub">${subs ? subs.map((s) => `<span class="off">${s} <small>준비 중</small></span>`).join('') : IMS_PAGES.map(link).join('')}</div>
      </div>`).join('')}
    </nav>
    <div class="me">
      <div class="h"><div class="av">테</div><div><b>테스트111</b><small>샘플 사용자</small></div></div>
      <div class="r"><span>권한</span><b>HRM 연결 전</b></div>
      <button type="button" class="btn" id="reset">샘플 데이터 초기화</button>
    </div>`;
  $('side').querySelectorAll('.gh').forEach((b) => {
    b.onclick = () => b.setAttribute('aria-expanded', b.parentElement.classList.toggle('open'));
  });
  $('reset').onclick = async () => {
    if (!confirm('등록하거나 수정한 품목을 지우고 처음 샘플 데이터로 되돌릴까요?')) return;
    await imsApi.resetSample();
    location.reload();
  };

  // 상단 바
  $('top').innerHTML = `
    <button type="button" class="tg" id="tg" aria-label="메뉴 열기/닫기" aria-controls="side">☰</button>
    <nav class="bar" aria-label="재고관리 메뉴"><b>IMS 재고관리</b>${IMS_PAGES.map(link).join('')}</nav>`;
  if (innerWidth <= 700) app.classList.add('hide');
  const tg = $('tg');
  tg.setAttribute('aria-expanded', !app.classList.contains('hide'));
  tg.onclick = () => tg.setAttribute('aria-expanded', !app.classList.toggle('hide'));

  // AI 비서: 자리만 잡아 둔다
  $('chat').innerHTML = `
    <div class="hd"><span>AI 비서</span><button type="button" id="aiclose" aria-label="AI 비서 닫기">×</button></div>
    <div class="msgs">
      <div class="ctx"><b>보고 있는 화면</b><br><small>재고 (IMS) · ${title}</small></div>
      <div class="ctx">준비 중입니다.\nHRM 권한이 연결된 뒤 재고 질문에 답할 수 있게 됩니다.</div>
    </div>
    <div class="in"><input disabled placeholder="준비 중" aria-label="질문 입력"><button type="button" disabled>보내기</button></div>`;
  app.insertAdjacentHTML('beforeend', '<button type="button" id="aiopen">AI 비서</button><div id="toast" role="status"></div>');
  const setAi = (open) => {
    app.classList.toggle('noai', !open);
    try { sessionStorage.setItem('ims_ai', open ? 'Y' : 'N'); } catch (e) { /* 저장이 안 되면 기억하지 않는다 */ }
  };
  let ai = null;
  try { ai = sessionStorage.getItem('ims_ai'); } catch (e) { /* 위와 같음 */ }
  if (innerWidth <= 1100 || ai === 'N') app.classList.add('noai');
  $('aiclose').onclick = () => setAi(false);
  $('aiopen').onclick = () => setAi(true);
}

// 화면 아래에 잠깐 나타나는 안내
let toastTimer;
function toast(message) {
  $('toast').textContent = message;
  $('toast').classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $('toast').classList.remove('show'), 3000);
}

// 목록을 size개씩 나누고 이동 버튼을 그린다. 현재 쪽에 보여줄 목록을 돌려준다.
function paginate(box, list, page, size, onMove) {
  const last = Math.max(1, Math.ceil(list.length / size));
  const now = Math.min(page, last);
  const from = (now - 1) * size;
  const btn = (label, p, attr = '') => `<button type="button" data-p="${p}" ${attr}>${label}</button>`;
  box.innerHTML = `<span>${list.length ? `${from + 1}–${Math.min(from + size, list.length)} / 총 ${list.length}건` : '0건'}</span><span>${
    btn('이전', now - 1, now === 1 ? 'disabled' : '')}${
    Array.from({ length: last }, (_, i) => btn(i + 1, i + 1, i + 1 === now ? 'class="on" aria-current="page"' : '')).join('')}${
    btn('다음', now + 1, now === last ? 'disabled' : '')}</span>`;
  box.querySelectorAll('button').forEach((b) => { b.onclick = () => onMove(Number(b.dataset.p)); });
  return list.slice(from, from + size);
}

const statusTag = (item) => (item.low_yn === 'Y' ? '<span class="tag bad">⚠ 미달</span>' : '<span class="tag ok">정상</span>');
