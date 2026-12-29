/* 구매 입고: SRM이 요청해 처리된 입고 내역을 보여준다 (조회 전용) */
renderLayout('inbound');

let inbounds = [];
let page = 1;

const poNo = (idx) => (idx ? `PO-${idx}` : '-');

function draw() {
  const q = $('q').value.trim().toLowerCase();
  const list = inbounds.filter((r) => `${poNo(r.s_po_idx)} ${r.i_item_idx} ${r.i_item_nm} ${r.i_lot_cd}`.toLowerCase().includes(q));
  const rows = paginate($('pg'), list, page, 10, (p) => { page = p; draw(); });
  $('rows').innerHTML = rows.map((r) => `
    <tr><td>${r.i_log_regi_dt.slice(0, 10)}</td><td>${poNo(r.s_po_idx)}</td><td>${r.i_item_idx}</td><td><b>${esc(r.i_item_nm)}</b></td><td>${esc(r.i_lot_cd)}</td>
    <td class="q"><b>${num(r.i_log_qty)}</b> ${r.i_unit}</td><td class="q">${r.i_on_hand ? `${num(r.i_on_hand)} ${r.i_unit}` : '<small>모두 출고</small>'}</td><td>${esc(r.i_log_regi_id ?? '-')}</td></tr>`).join('')
    || '<tr><td colspan="8" class="none">조건에 맞는 입고 내역이 없습니다.</td></tr>';
}

async function reload() {
  const days = $('days').value;
  const list = await imsApi.getInbounds(Number(days) || null);
  if (days !== $('days').value) return; // 기다리는 동안 기간을 다시 바꾼 경우
  inbounds = list;
  page = 1;
  draw();
}

$('q').oninput = () => { page = 1; draw(); };
$('days').onchange = reload;

reload();
