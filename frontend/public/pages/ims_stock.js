/* 재고 현황: 미달 요약, 품목별 합계, 로트별 재고 */
renderLayout('stock');

let items = [];
let stocks = [];
let page = 1;
const opened = new Set(); // 로트를 펼친 품목번호

const lotsOf = (idx) => stocks.filter((s) => s.i_item_idx === idx);

function lotTable(item) {
  const lots = lotsOf(item.i_item_idx);
  if (!lots.length) return '보유한 로트가 없습니다.';
  return `<table><thead><tr><th>로트 코드 (오래된 순)</th><th class="q">현재고</th><th class="q">예약</th><th class="q">가용수량</th></tr></thead><tbody>${
    lots.map((s) => `<tr><td>${s.i_lot_cd}</td><td class="q">${num(s.i_on_hand)}</td><td class="q">${num(s.i_reserved)}</td><td class="q">${num(s.available_qty)}</td></tr>`).join('')}</tbody></table>`;
}

function draw() {
  const q = $('q').value.trim().toLowerCase();
  const list = items.filter((i) => (!$('low').checked || i.low_yn === 'Y')
    && `${i.i_item_idx} ${i.i_item_nm} ${lotsOf(i.i_item_idx).map((s) => s.i_lot_cd).join(' ')}`.toLowerCase().includes(q));
  const rows = paginate($('pg'), list, page, 10, (p) => { page = p; draw(); });
  $('rows').innerHTML = rows.map((i) => {
    const open = opened.has(i.i_item_idx);
    return `<tr class="${i.low_yn === 'Y' ? 'low' : ''}">
      <td><button type="button" class="fold" data-fold="${i.i_item_idx}" aria-expanded="${open}" aria-label="${esc(i.i_item_nm)} 로트 보기">${open ? '▼' : '▶'}</button></td>
      <td>${i.i_item_idx}</td><td><b>${esc(i.i_item_nm)}</b></td><td>${i.i_unit}</td>
      <td class="q">${num(i.i_on_hand)}</td><td class="q">${num(i.i_reserved)}</td><td class="q avail">${num(i.available_qty)}</td><td class="q">${num(i.i_safety_qty)}</td><td>${statusTag(i)}</td></tr>
      ${open ? `<tr class="lots"><td colspan="9">${lotTable(i)}</td></tr>` : ''}`;
  }).join('') || '<tr><td colspan="9" class="none">조건에 맞는 재고가 없습니다.</td></tr>';
  $('all').textContent = opened.size ? '로트 모두 접기' : '로트 모두 펼치기';
}

$('rows').onclick = (e) => {
  const idx = Number(e.target.dataset.fold);
  if (!idx) return;
  if (!opened.delete(idx)) opened.add(idx);
  draw();
  $('rows').querySelector(`[data-fold="${idx}"]`).focus();
};
$('all').onclick = () => {
  if (opened.size) opened.clear();
  else items.forEach((i) => opened.add(i.i_item_idx));
  draw();
};
$('q').oninput = $('low').onchange = () => { page = 1; draw(); };
// 미달 카드를 누르면 해당 품목만 찾아 로트를 펼친다
$('alerts').onclick = (e) => {
  const btn = e.target.closest('button');
  if (!btn) return;
  $('q').value = btn.dataset.name;
  $('low').checked = false;
  opened.add(Number(btn.dataset.idx));
  page = 1;
  draw();
};

async function init() {
  let alerts;
  [items, stocks, alerts] = await Promise.all([imsApi.getItems(), imsApi.getStocks(), imsApi.getAlerts()]);
  $('lowCnt').innerHTML = `<span class="tag bad">${alerts.length}건</span>`;
  $('alerts').innerHTML = alerts.map((i) => `<button type="button" data-idx="${i.i_item_idx}" data-name="${esc(i.i_item_nm)}"><b>${esc(i.i_item_nm)}</b><small>가용 ${num(i.available_qty)} / 안전 ${num(i.i_safety_qty)} ${i.i_unit}</small></button>`).join('')
    || '<span class="tag ok">미달 품목이 없습니다.</span>';
  $('low').checked = new URLSearchParams(location.search).get('low') === 'Y'; // 메인화면의 "모두 보기"로 들어온 경우
  draw();
}
init();
