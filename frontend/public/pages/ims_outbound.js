/* 판매 출고: CRM이 요청한 출고의 처리 현황을 보여준다 (조회 전용)
   실제 출고 처리는 CRM 요청을 받은 IMS 백엔드가 한다. */
renderLayout('outbound');

let orders = [];
let items = new Map();
let tab = '출고대기';
let selected = null; // 선택한 주문번호

const itemOf = (idx) => items.get(idx);
const orderTag = (o) => (o.status === '출고완료' ? '<span class="tag ok">출고 완료</span>'
  : o.reserved_yn === 'Y' ? '<span class="tag">출고 가능</span>' : '<span class="tag bad">⚠ 재고 부족</span>');

function visibleOrders() {
  const q = $('q').value.trim().toLowerCase();
  const list = orders.filter((o) => o.status === tab && `${orderNo(o.c_order_idx)} ${o.customer}`.toLowerCase().includes(q));
  return tab === '출고완료' ? list.sort((a, b) => b.ship_date.localeCompare(a.ship_date) || b.c_order_idx - a.c_order_idx) : list; // 완료는 최근 순
}

function drawOrders() {
  $('tabs').querySelectorAll('button').forEach((b) => {
    b.classList.toggle('on', b.dataset.s === tab);
    b.setAttribute('aria-pressed', b.dataset.s === tab);
    b.textContent = `${b.dataset.s.replace('출고', '출고 ')} ${orders.filter((o) => o.status === b.dataset.s).length}`;
  });
  $('orders').innerHTML = visibleOrders().map((o) => `
    <button type="button" data-no="${o.c_order_idx}" class="${o.c_order_idx === selected ? 'on' : ''}">
      <span class="l"><b>${orderNo(o.c_order_idx)}</b>${orderTag(o)}</span>
      <span class="l"><span>${esc(o.customer)}</span><small>${o.ship_date ? `출고 ${o.ship_date}` : `주문 ${o.order_date}`}</small></span>
      <small>${esc(itemOf(o.lines[0].i_item_idx).i_item_nm)}${o.lines.length > 1 ? ` 외 ${o.lines.length - 1}건` : ''}</small>
    </button>`).join('') || '<p class="none">해당하는 주문이 없습니다.</p>';
}

async function drawDetail() {
  const o = orders.find((x) => x.c_order_idx === selected);
  if (!o) { $('detail').innerHTML = '<p class="none">왼쪽 목록에서 주문을 선택해 주세요.</p>'; return; }
  const done = o.status === '출고완료';
  const ready = !done && o.reserved_yn === 'Y';
  const picks = done ? o.picks : await imsApi.previewOutbound(o.c_order_idx);
  if (selected !== o.c_order_idx) return; // 기다리는 동안 다른 주문을 선택한 경우

  $('detail').innerHTML = `
    <div class="hd"><h2>${orderNo(o.c_order_idx)} · ${esc(o.customer)}</h2>${orderTag(o)}</div>
    <small style="color:var(--sub)">주문일 ${o.order_date}${done ? ` · 출고일 ${o.ship_date}` : ''}</small>
    <h3 class="sec">주문 품목</h3>
    <div class="scroll"><table><thead><tr><th>품목</th><th class="q">주문수량</th>${ready || done ? '' : '<th class="q">가용수량</th>'}</tr></thead><tbody>${
      o.lines.map((l) => { const i = itemOf(l.i_item_idx); return `<tr><td>${esc(i.i_item_nm)}</td><td class="q">${num(l.qty)} ${i.i_unit}</td>${ready || done ? '' : `<td class="q">${num(i.available_qty)} ${i.i_unit}</td>`}</tr>`; }).join('')}</tbody></table></div>
    ${ready || done ? `
      <h3 class="sec">${done ? '로트별 차감 결과' : '차감 예정 로트'} <small style="color:var(--sub);font-weight:400">오래된 로트부터 (선입선출)</small></h3>
      <div class="scroll"><table><thead><tr><th>품목</th><th>로트 코드</th><th class="q">출고 전</th><th class="q">차감</th><th class="q">출고 후</th></tr></thead><tbody>${
        picks.map((p) => `<tr><td>${esc(itemOf(p.i_item_idx).i_item_nm)}</td><td>${p.i_lot_cd}</td><td class="q">${num(p.before)}</td><td class="q"><b>−${num(p.qty)}</b></td><td class="q">${num(p.after)}</td></tr>`).join('')}</tbody></table></div>`
      : '<div class="box">⚠ 가용수량이 부족해 재고가 예약되지 않은 주문입니다. 입고된 뒤 처리할 수 있습니다.</div>'}`;
}

async function reload() {
  const [orderList, itemList] = await Promise.all([imsApi.getOrders(), imsApi.getItems()]);
  orders = orderList;
  items = new Map(itemList.map((i) => [i.i_item_idx, i]));
  selected = selected ?? visibleOrders()[0]?.c_order_idx ?? null;
  drawOrders();
  await drawDetail();
}

$('orders').onclick = (e) => {
  const btn = e.target.closest('button');
  if (!btn) return;
  selected = Number(btn.dataset.no);
  drawOrders();
  drawDetail();
};
$('tabs').onclick = (e) => {
  if (!e.target.dataset.s) return;
  tab = e.target.dataset.s;
  selected = visibleOrders()[0]?.c_order_idx ?? null;
  drawOrders();
  drawDetail();
};
$('q').oninput = drawOrders;

reload();
