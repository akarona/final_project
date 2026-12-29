/* 품목 관리: 조회, 검색, 등록, 수정 */
renderLayout('item');

let items = [];
let page = 1;
let funcs = []; // 내가 쓸 수 있는 기능 (CREATE 등록, UPDATE 수정)
let editIdx = null; // 수정 중인 품목번호. 등록일 때는 null

function draw() {
  const q = $('q').value.trim().toLowerCase();
  const unit = $('unit').value;
  const list = items.filter((i) => (!unit || i.i_unit === unit) && `${i.i_item_idx} ${i.i_item_nm}`.toLowerCase().includes(q));
  const rows = paginate($('pg'), list, page, 10, (p) => { page = p; draw(); });
  $('rows').innerHTML = rows.map((i) => `
    <tr><td>${i.i_item_idx}</td><td><b>${esc(i.i_item_nm)}</b></td><td>${i.i_unit}</td>
    <td class="q">${num(i.i_safety_qty)}</td><td class="q">${num(i.available_qty)}</td><td>${statusTag(i)}</td>
    <td class="q">${funcs.includes('UPDATE') ? `<button type="button" class="btn sm" data-edit="${i.i_item_idx}" aria-label="${esc(i.i_item_nm)} 수정">수정</button>` : ''}</td></tr>`).join('')
    || '<tr><td colspan="7" class="none">조건에 맞는 품목이 없습니다.</td></tr>';
}

async function reload() {
  // 권한이 없으면 버튼을 숨긴다. 실제 차단은 백엔드가 한다
  funcs = (await mePromise).itemFuncs;
  $('add').hidden = !funcs.includes('CREATE');
  items = await imsApi.getItems();
  draw();
}

function openForm(item) {
  editIdx = item ? item.i_item_idx : null;
  $('dlgTitle').textContent = item ? `품목 수정 (${item.i_item_idx})` : '품목 등록';
  $('fName').value = item ? item.i_item_nm : '';
  $('fUnit').value = item ? item.i_unit : 'EA';
  $('fSafety').value = item ? item.i_safety_qty : 0;
  $('err').textContent = '';
  $('dlg').showModal();
}

$('add').onclick = () => openForm(null);
$('rows').onclick = (e) => {
  const idx = Number(e.target.dataset.edit);
  if (idx) openForm(items.find((i) => i.i_item_idx === idx));
};
$('cancel').onclick = () => $('dlg').close();
$('q').oninput = $('unit').onchange = () => { page = 1; draw(); };

$('form').onsubmit = async (e) => {
  e.preventDefault();
  const data = { i_item_nm: $('fName').value, i_unit: $('fUnit').value, i_safety_qty: $('fSafety').value };
  const isNew = editIdx === null;
  try {
    if (isNew) await imsApi.createItem(data);
    else await imsApi.updateItem(editIdx, data);
  } catch (error) {
    $('err').textContent = error.message;
    return;
  }
  $('dlg').close();
  // 새 품목은 목록 끝에 추가되므로 검색을 풀고 마지막 쪽을 보여준다
  if (isNew) { $('q').value = ''; $('unit').value = ''; page = Infinity; }
  await reload();
  toast(isNew ? '품목을 등록했습니다.' : '품목을 수정했습니다.');
};

reload();
